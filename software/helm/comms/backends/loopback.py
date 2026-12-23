"""JSON over an in-process transport, for the simulator and unit tests. Carries every neutral kind unchanged."""
from __future__ import annotations
import json

from ..transport import Loopback


class Backend:
    def __init__(self, cfg: dict):
        self.team, self.vehicle = cfg.get('team_id', 'SIM'), cfg.get('vehicle_id', 'S1')

    def transport(self):
        return Loopback()

    def encode(self, r: dict) -> list[dict]:
        return [r]

    def wrap(self, body: dict, seq: int, utc: float) -> tuple[str, bytes]:
        return '', json.dumps({'team_id': self.team, 'vehicle_id': self.vehicle, 'seq': seq, 'sent_at': utc, 'body': body}).encode()

    def hello(self, utc: float) -> list:
        return []

    def decode(self, channel: str, data: bytes):
        return json.loads(data)
