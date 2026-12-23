"""Boat <-> relay datagram protocol (UDP over Wi-Fi). Sans-IO: feed() and pump() take and return bytes.

Queued items are numbered, resent until acknowledged and delivered exactly once in order, so a Wi-Fi dropout of any
length only delays them. State that is worthless when old (the heartbeat) goes in `latest`: sent once, newest wins.
Every datagram is JSON with an 8-byte HMAC. The boat accepts only packets that echo its own random session id, so a
recording of an earlier run is ignored; sessions already seen and replaced are refused by both sides.
"""
from __future__ import annotations
import hashlib
import hmac
import json
import secrets
from collections import OrderedDict
from typing import Any, Optional

MTU, WINDOW = 1200, 64


class Endpoint:
    def __init__(self, role: str, key: str, resend_s: float = 0.25, keepalive_s: float = 0.5):
        self.role, self.key = role, key.encode()              # role 'boat' | 'relay', authenticated: no reflections
        self.resend_s, self.keepalive_s = resend_s, keepalive_s
        self.sid = secrets.randbits(48) | 1
        self.peer: Optional[int] = None
        self.retired: set[int] = set()
        self.t_heard = float('-inf')
        self.resent = 0
        self._q: OrderedDict[int, Any] = OrderedDict()
        self._n = self._n_sent = 0
        self._latest: Any = None
        self._ln = self._peer_ln = 0
        self._expect = 1
        self._ack_owed = False
        self._t_tx = self._t_q = float('-inf')

    def _mac(self, role: str, body: bytes) -> bytes:
        return hmac.new(self.key, role.encode() + body, hashlib.sha256).digest()[:8]

    def queue(self, item: Any) -> None:
        self._n += 1
        self._q[self._n] = item

    def latest(self, item: Any) -> None:
        self._latest = item
        self._ln += 1

    def pending(self) -> int:
        return len(self._q)

    def feed(self, data: bytes, t: float) -> list[Any]:
        """Returns newly delivered items: queued ones in order, then a fresh `latest` if there is one."""
        other = 'relay' if self.role == 'boat' else 'boat'
        if len(data) < 9 or not hmac.compare_digest(data[:8], self._mac(other, data[8:])):
            return []
        p = json.loads(data[8:])
        if p['s'] in self.retired or (self.role == 'boat' and p['e'] != self.sid):
            return []
        if p['s'] != self.peer:                               # peer (re)started: its numbering starts afresh
            if self.peer is not None:
                self.retired.add(self.peer)
            self.peer, self._expect, self._peer_ln = p['s'], p['b'], 0
        self.t_heard = t
        if p['e'] == self.sid:
            while self._q and next(iter(self._q)) <= p['a']:
                self._q.popitem(last=False)
        out = []
        for n, item in p['q']:
            self._ack_owed = True
            if n == self._expect:
                self._expect += 1
                out.append(item)
        if p['l'] is not None and p['n'] > self._peer_ln:
            self._peer_ln = p['n']
            out.append(p['l'])
        return out

    def pump(self, t: float) -> Optional[bytes]:
        """The datagram to send now, or None."""
        again = bool(self._q) and t - self._t_q >= self.resend_s
        in_flight = self._n_sent - next(iter(self._q)) + 1 if self._q else 0
        more = self._n > self._n_sent and in_flight < WINDOW
        if not (again or more or self._latest is not None or self._ack_owed or t - self._t_tx >= self.keepalive_s):
            return None
        items, size = [], 0
        for n, item in self._q.items() if again or more else ():
            if n <= self._n_sent and not again:
                continue
            size += len(json.dumps(item, default=str)) + 12
            if items and size > MTU - 400:                    # 400 bytes kept for the header and a heartbeat
                break
            self.resent += n <= self._n_sent
            items.append([n, item])
        if items:
            self._n_sent, self._t_q = max(self._n_sent, items[-1][0]), t
        body = json.dumps({'s': self.sid, 'e': self.peer or 0, 'a': self._expect - 1, 'b': next(iter(self._q), self._n + 1),
                           'q': items, 'l': self._latest, 'n': self._ln}, separators=(',', ':'), default=str).encode()
        self._latest, self._ack_owed, self._t_tx = None, False, t
        return self._mac(self.role, body) + body
