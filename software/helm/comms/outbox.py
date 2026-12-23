"""Rate-limited, prioritised queue in front of RoboCommand (rule: heartbeat at 1 Hz, at most 5 messages/s).

One entry is one message on the wire. Sends are evenly spaced (1 / max_hz) rather than bursty, so no one-second window
can exceed the limit. Order:
  1. a heartbeat that is due       newest only, so a backlog can never starve it or replay stale positions
  2. ack, ready                    RoboCommand is waiting for these
  3. every other report, FIFO      never dropped; an update of the same object replaces the waiting copy
"""
from __future__ import annotations
from collections import OrderedDict
from typing import Any, NamedTuple, Optional

URGENT = ('ack', 'ready')


class Entry(NamedTuple):
    key: Any
    report: dict                                              # neutral report this message came from
    body: Any                                                 # season-schema body
    last: bool = True                                         # final message of its report


class Outbox:
    def __init__(self, max_hz: float = 4.5, heartbeat_s: float = 1.0):
        self.gap, self.heartbeat_s = 1.0 / max_hz, heartbeat_s
        self._hb: Optional[Entry] = None
        self._urgent: OrderedDict[Any, Entry] = OrderedDict()
        self._events: OrderedDict[Any, Entry] = OrderedDict()
        self._n = 0
        self._t_send = self._t_hb = float('-inf')

    def _queue(self, e: Entry) -> OrderedDict:
        return self._urgent if e.report['kind'] in URGENT else self._events

    def put(self, report: dict, bodies: list, key: Any = None) -> None:
        """Reports with the same key supersede each other while they wait; key None = keep every one."""
        self._n += 1
        if report['kind'] == 'heartbeat':
            self._hb = Entry(None, report, bodies[0])
            return
        for i, body in enumerate(bodies):
            e = Entry((self._n if key is None else key, i), report, body, i == len(bodies) - 1)
            self._queue(e)[e.key] = e

    def requeue(self, entries: list[Entry]) -> None:
        """Put unconfirmed messages back at the head, in order (connection lost). Newer copies win."""
        for e in reversed([e for e in entries if e is not None and e.report['kind'] != 'heartbeat']):
            q = self._queue(e)
            if e.key not in q:
                q[e.key] = e
                q.move_to_end(e.key, last=False)

    def pop(self, t: float) -> Optional[Entry]:
        if t - self._t_send < self.gap - 1e-9:
            return None
        if self._hb is not None and t - self._t_hb >= self.heartbeat_s - 1e-9:
            e, self._hb = self._hb, None
            late = t - self._t_hb - self.heartbeat_s          # keep the 1 Hz phase; do not drift by a slot per beat
            self._t_hb = t - late if late < self.gap else t
        elif self._urgent:
            _, e = self._urgent.popitem(last=False)
        elif self._events:
            _, e = self._events.popitem(last=False)
        else:
            return None
        self._t_send = t
        return e

    def __len__(self) -> int:
        return len(self._urgent) + len(self._events)
