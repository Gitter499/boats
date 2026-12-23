"""Byte transports to RoboCommand. Same four calls for each, all non-blocking:

  up()                     connected right now
  send(channel, data, tag) queue one message; False if not connected (caller keeps it)
  poll(t)                  -> [(channel, bytes)] received; also drives connect, reconnect and confirmation
  unconfirmed()            -> tags sent but not known to have reached the peer; empties the list after a disconnect
"""
from __future__ import annotations
import errno
import queue
import socket
import struct
from typing import Any

try:
    import fcntl
    import termios
except ImportError:                                           # Windows: fall back to a confirmation delay
    fcntl = None

HEADER, FOOTER = b'$R', b'!!'


def frame(payload: bytes) -> bytes:
    if len(payload) > 255:
        raise ValueError(f'payload of {len(payload)} bytes does not fit the 1-byte length field')
    return HEADER + bytes([len(payload)]) + payload + FOOTER


class Deframer:
    """Incremental $R len payload !! parser; resynchronises after garbage, truncation and false headers."""
    def __init__(self):
        self.buf = bytearray()

    def feed(self, data: bytes) -> list[bytes]:
        self.buf += data
        out = []
        while True:
            i = self.buf.find(HEADER)
            if i < 0:
                del self.buf[:-1]                             # keep one byte: it may be the '$' of a split header
                return out
            del self.buf[:i]
            if len(self.buf) < 3:
                return out
            end = 3 + self.buf[2]
            if len(self.buf) < end + 2:
                return out
            if self.buf[end:end + 2] == FOOTER:
                out.append(bytes(self.buf[3:end]))
                del self.buf[:end + 2]
            else:
                del self.buf[:2]                              # false header: rescan from just behind it


class TcpFramed:
    CONNECT_TIMEOUT, RETRY, CONFIRM = 3.0, 1.0, 2.0

    def __init__(self, host: str, port: int):
        self.addr = (host, port)
        self._sock = None
        self._state = 'down'                                  # down | connecting | up
        self._t = float('-inf')
        self._sent: list[tuple[float, Any]] = []
        self._lost: list[Any] = []
        self._rx = Deframer()
        self.connects = 0

    def up(self) -> bool:
        return self._state == 'up'

    def _drop(self, t: float) -> None:
        self._settle(t)
        self._lost += [tag for _, tag in self._sent]
        self._sent = []
        if self._sock:
            self._sock.close()
        self._sock, self._state, self._t, self._rx = None, 'down', t, Deframer()

    def _settle(self, t: float) -> None:
        """Forget messages the peer's kernel has acknowledged (Linux SIOCOUTQ == 0), else after CONFIRM seconds."""
        if not self._sent:
            return
        if fcntl:
            try:
                left = struct.unpack('i', fcntl.ioctl(self._sock, termios.TIOCOUTQ, b'\0' * 4))[0]
            except (OSError, ValueError):
                return
            if left == 0:
                self._sent = []
        else:
            self._sent = [s for s in self._sent if t - s[0] < self.CONFIRM]

    def poll(self, t: float) -> list[tuple[str, bytes]]:
        if self._state == 'down':
            if t - self._t < self.RETRY:
                return []
            self._t = t
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._sock.setblocking(False)
            self._sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            if hasattr(socket, 'TCP_USER_TIMEOUT'):           # a pulled Ethernet cable is noticed within 5 s
                self._sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT, 5000)
            self._state = 'connecting'
        if self._state == 'connecting':
            e = self._sock.connect_ex(self.addr)              # repeated connect_ex reports progress
            if e in (0, errno.EISCONN):
                self._state = 'up'
                self.connects += 1
            elif e not in (errno.EINPROGRESS, errno.EALREADY, errno.EWOULDBLOCK) or t - self._t > self.CONNECT_TIMEOUT:
                self._drop(t)
            return []
        out = []
        try:
            while True:
                data = self._sock.recv(4096)
                if not data:                                  # server closed
                    self._drop(t)
                    return out
                out += [('', p) for p in self._rx.feed(data)]
        except (BlockingIOError, InterruptedError):
            pass
        except OSError:
            self._drop(t)
            return out
        self._settle(t)
        return out

    def send(self, channel: str, data: bytes, tag: Any, t: float) -> bool:
        if self._state != 'up':
            return False
        self._sent.append((t, tag))
        try:
            if self._sock.send(f := frame(data)) != len(f):   # buffer full = peer stalled; a torn frame ends the stream
                raise OSError('short write')
        except OSError:
            self._drop(t)
        return True                                           # on failure the tag comes back through unconfirmed()

    def unconfirmed(self) -> list[Any]:
        lost, self._lost = self._lost, []
        return lost

    def close(self) -> None:
        if self._sock:
            self._sock.close()
        self._sock, self._state = None, 'down'


class Mqtt:
    """paho-mqtt client. QoS 1: paho keeps and repeats unacknowledged messages across reconnects by itself."""
    def __init__(self, host: str, port: int, subscribe: list[str], client_id: str = ''):
        import paho.mqtt.client as mqtt
        self._in: queue.SimpleQueue = queue.SimpleQueue()
        self.connects = 0
        self._subs = subscribe
        self._c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
        self._c.reconnect_delay_set(1, 3)
        self._c.on_connect = self._on_connect
        self._c.on_message = lambda c, u, m: self._in.put((m.topic, m.payload))
        self._c.connect_async(host, port, keepalive=5)
        self._c.loop_start()

    def _on_connect(self, c, userdata, flags, reason, props) -> None:
        if not reason.is_failure:
            self.connects += 1
            for topic in self._subs:
                c.subscribe(topic, qos=1)

    def up(self) -> bool:
        return self._c.is_connected()

    def poll(self, t: float) -> list[tuple[str, bytes]]:
        out = []
        while not self._in.empty():
            out.append(self._in.get())
        return out

    def send(self, channel: str, data: bytes, tag: Any, t: float) -> bool:
        if not self.up():
            return False
        self._c.publish(channel, data, qos=1)
        return True

    def unconfirmed(self) -> list[Any]:
        return []

    def close(self) -> None:
        self._c.disconnect()
        self._c.loop_stop()


class Loopback:
    """In-process transport: `sent` collects what would reach RoboCommand, push() delivers server bytes."""
    def __init__(self):
        self.sent: list[tuple[float, bytes]] = []
        self.inbox: list[tuple[str, bytes]] = []
        self.connected, self.connects = True, 1

    def up(self) -> bool:
        return self.connected

    def push(self, data: bytes, channel: str = '') -> None:
        self.inbox.append((channel, data))

    def poll(self, t: float) -> list[tuple[str, bytes]]:
        out, self.inbox = self.inbox, []
        return out

    def send(self, channel: str, data: bytes, tag: Any, t: float) -> bool:
        if self.connected:
            self.sent.append((t, data))
        return self.connected

    def unconfirmed(self) -> list[Any]:
        return []

    def close(self) -> None:
        pass
