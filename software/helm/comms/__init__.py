"""RoboCommand communications. See ADD_A_SCHEMA.md for the season-schema recipe and ocs/relay.py for the shore side."""
from pathlib import Path

import yaml

from .geo import LocalFrame
from .link import BoatLink, RoboCommandClient
from .wire import TASKING_KINDS

__all__ = ['BoatLink', 'LocalFrame', 'LoopbackLink', 'RoboCommandClient', 'TASKING_KINDS', 'load_config']

CONFIG = Path(__file__).parents[2] / 'config' / 'comms.yaml'


def load_config(path=CONFIG, **override) -> dict:
    return {**yaml.safe_load(Path(path).read_text()), **override}


class LoopbackLink(RoboCommandClient):
    """Simulator link. The referee calls push(...) and reads `received`; the helm sees an ordinary RoboCommandLink."""

    def __init__(self, frame: LocalFrame, clock, utc=None, **override):
        cfg = load_config(backend='loopback', **override)
        super().__init__(cfg, frame, clock, utc or clock.now)
        self._push_seq = 0

    def push(self, kind: str, x=None, y=None, *, ack: bool = True, **fields) -> int:
        """Server side: issue a tasking at local x, y. Returns its sequence number."""
        import json
        self._push_seq += 1
        d = {'seq': self._push_seq, 'kind': kind, 'ack': ack, **fields}
        if x is not None:
            d['lat'], d['lon'] = self.frame.to_latlon(x, y)
        self.transport.push(json.dumps(d).encode())
        return self._push_seq

    @property
    def received(self) -> list[dict]:
        """Server side: every message so far as {'t', 'seq', 'body': {'kind', ...}}."""
        import json
        return [{'t': t, **json.loads(b)} for t, b in self.transport.sent]
