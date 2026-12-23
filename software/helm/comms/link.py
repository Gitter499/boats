"""The two implementations of helm.types.RoboCommandLink.

  BoatLink            runs on the boat, talks to ocs/relay.py over UDP. This is what the helm process uses.
  RoboCommandClient   talks to RoboCommand itself. The relay is built on it; with the loopback backend it is also
                      the simulator's link, with the same rate limit, ordering and acknowledgement behaviour.
"""
from __future__ import annotations
import base64
import socket
import time
from typing import Callable, Optional

from ..types import Clock, Report, Tasking
from . import backends
from .geo import LocalFrame
from .outbox import Outbox
from .reliable import Endpoint
from .wire import clean_tasking, report_to_wire, wire_to_tasking


class MonotonicClock:
    def now(self) -> float:
        return time.monotonic()


def default_key(r: dict):
    return ('object', r['id']) if r['kind'] == 'object' and r.get('id') is not None else None


class Inbound:
    """Server bytes -> Tasking: decode, whitelist, drop repeats, acknowledge. Also applies the acknowledgement policy to
    outgoing reports, because it knows which command they answer."""
    REPEAT_S = 60.0                                           # after this the same command counts as a new one

    def __init__(self, backend, frame: Optional[LocalFrame], auto_ack: bool, ack: Callable[[int, float], None]):
        self.backend, self.frame, self.auto_ack, self.ack = backend, frame, auto_ack, ack
        self.seen: dict[str, float] = {}
        self.rejected = 0
        self.rally_seq = 0

    def outgoing(self, report: Report) -> Optional[dict]:
        r = report_to_wire(report, self.frame)
        if (r['kind'] == 'ack' and self.auto_ack) or (r['kind'] == 'heartbeat' and r.get('lat') is None):
            return None
        if r['kind'] == 'ready':
            r.setdefault('seq', self.rally_seq)
        return r

    def take(self, channel: str, data: bytes, t: float) -> Optional[Tasking]:
        try:
            d = self.backend.decode(channel, data)
        except Exception:                                     # malformed server message: count it, keep running
            self.rejected += 1
            return None
        if d is None:
            return None
        if (d := clean_tasking(d)) is None:
            self.rejected += 1
            return None
        if d['kind'] == 'rally':
            self.rally_seq = d['seq']
        if d.get('ack') and self.auto_ack:
            self.ack(d['seq'], t)
        key = repr(sorted(d.items()))                         # content without sent_at: a repeat from RoboCommand
        repeat = t - self.seen.get(key, float('-inf')) < self.REPEAT_S
        self.seen[key] = t
        return None if repeat else wire_to_tasking(d, t, self.frame)


class RoboCommandClient:
    def __init__(self, cfg: dict, frame: Optional[LocalFrame] = None, clock: Optional[Clock] = None,
                 utc: Callable[[], float] = time.time, first_seq: int = 1):
        self.clock, self.utc, self.frame = clock or MonotonicClock(), utc, frame
        self.backend = backends.load(cfg['backend'], cfg)
        self.transport = self.backend.transport()
        self.outbox = Outbox(cfg['rate']['max_hz'], cfg['rate']['heartbeat_s'])
        self.inbound = Inbound(self.backend, frame, cfg.get('auto_ack', True), self._ack)
        self.seq = first_seq
        self.sent = self.unsupported = 0
        self.on_done: Callable[[dict], None] = lambda report: None    # report fully sent (relay journal)
        self._greeted = False

    def _ack(self, seq: int, t: float) -> None:
        self.put({'kind': 'ack', 't': t, 'seq': seq})

    def send(self, report: Report) -> None:
        if r := self.inbound.outgoing(report):
            self.put(r)

    def put(self, r: dict) -> None:
        try:
            bodies = self.backend.encode(r)
        except Exception as e:                                # a malformed report must not stop the others
            print(f'report not encodable: {r}: {e!r}')
            bodies = []
        if bodies:
            self.outbox.put(r, bodies, self.backend.key(r) if hasattr(self.backend, 'key') else default_key(r))
        else:                                                 # this season has no message for it
            self.unsupported += 1
            self.on_done(r)

    def step(self) -> list[tuple[str, bytes]]:
        """Drive the connection and the queue. Returns raw server messages (the relay forwards these untouched)."""
        t = self.clock.now()
        got = self.transport.poll(t)
        self.outbox.requeue(self.transport.unconfirmed())
        if self.transport.up():
            if not self._greeted:
                self._greeted = True
                for channel, data in self.backend.hello(self.utc()):
                    self.transport.send(channel, data, None, t)
            if e := self.outbox.pop(t):
                channel, data = self.backend.wrap(e.body, self.seq, self.utc())
                if not self.transport.send(channel, data, e, t):
                    self.outbox.requeue([e])
                    return got
                if e.last:
                    self.on_done(e.report)
                self.sent += 1
                self.seq += 1
        return got

    def poll(self) -> list[Tasking]:
        t = self.clock.now()
        return [x for ch, data in self.step() if (x := self.inbound.take(ch, data, t))]


class BoatLink:
    """Boat side of the relay link. poll() does the network work, so call it every control step."""

    def __init__(self, cfg: dict, frame: LocalFrame, clock: Optional[Clock] = None, sock: Optional[socket.socket] = None):
        self.clock, self.frame = clock or MonotonicClock(), frame
        net = cfg['boat_link']
        self.addr = (net['relay_host'], net['port'])
        self.ep = Endpoint('boat', net['key'], net['resend_s'])
        self.sock = sock or socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.inbound = Inbound(backends.load(cfg['backend'], cfg), frame, cfg.get('auto_ack', True), self._ack)
        self._t_beat = float('-inf')

    def _ack(self, seq: int, t: float) -> None:
        self.ep.queue({'kind': 'ack', 't': t, 'seq': seq})

    def send(self, report: Report) -> None:
        if (r := self.inbound.outgoing(report)) is None:
            return
        if r['kind'] != 'heartbeat':
            self.ep.queue(r)
        elif self.clock.now() - self._t_beat >= 0.4:          # the relay thins this to 1 Hz with a fresh one always at hand
            self._t_beat = self.clock.now()
            self.ep.latest(r)

    def connected(self) -> bool:
        return self.clock.now() - self.ep.t_heard < 2.0

    def poll(self) -> list[Tasking]:
        t, out = self.clock.now(), []
        while (data := recv(self.sock)) is not None:
            for item in self.ep.feed(data[0], t):
                raw = base64.b64decode(item['raw'])           # original server bytes, decoded here on the boat
                if x := self.inbound.take(item['ch'], raw, t):
                    out.append(x)
        while (pkt := self.ep.pump(t)) is not None:
            try:
                self.sock.sendto(pkt, self.addr)
            except OSError:                                   # Wi-Fi down: the queue keeps everything
                break
        return out


def recv(sock: socket.socket):
    try:
        return sock.recvfrom(65535)
    except (BlockingIOError, InterruptedError):
        return None
    except OSError:                                           # ICMP port unreachable from a peer that is not up yet
        return None
