"""RoboBoat 2026: protobuf in $R/len/!! frames over TCP to 10.10.10.1:50000. Team -> server only."""
from __future__ import annotations
from google.protobuf.timestamp_pb2 import Timestamp

from ..transport import TcpFramed
from ..vendor.robocommand.roboboat2026 import report_pb2 as pb

STATE = {'killed': pb.STATE_KILLED, 'manual': pb.STATE_MANUAL, 'auto': pb.STATE_AUTO}
# 2027 task ids -> closest 2026 task
TASK = {'none': pb.TASK_NONE, 'safe_passage': pb.TASK_NAV_CHANNEL, 'sprint': pb.TASK_SPEED_CHALLENGE,
        'marina': pb.TASK_DOCKING, 'delivery': pb.TASK_OBJECT_DELIVERY, 'dynamic_response': pb.TASK_SOUND_SIGNAL}
COLOR = {'yellow': pb.COLOR_YELLOW, 'black': pb.COLOR_BLACK, 'red': pb.COLOR_RED, 'green': pb.COLOR_GREEN}
OBJECT = {'buoy': pb.OBJECT_BUOY, 'beacon': pb.OBJECT_LIGHT_BEACON, 'light': pb.OBJECT_LIGHT_BEACON, 'vessel': pb.OBJECT_BOAT}
GATE = {'entry': pb.GATE_ENTRY, 'exit': pb.GATE_EXIT, 'start': pb.GATE_SPEED_START, 'finish': pb.GATE_SPEED_END}
CARGO = {'water': pb.DELIVERY_WATER, 'ball': pb.DELIVERY_BALL}


def _pos(d: dict):
    return pb.LatLng(latitude=d['lat'], longitude=d['lon']) if d.get('lat') is not None else None



class Backend:
    def __init__(self, cfg: dict):
        self.team, self.vehicle, self.net = cfg['team_id'], cfg['vehicle_id'], cfg['roboboat2026']

    def transport(self):
        return TcpFramed(self.net['host'], self.net['port'])

    def encode(self, r: dict) -> list[dict]:
        k = r['kind']
        if k == 'heartbeat':
            return [dict(heartbeat=pb.Heartbeat(
                state=STATE.get(r.get('mode'), 0), position=_pos(r), spd_mps=r.get('spd_mps', 0.0),
                heading_deg=r.get('heading_deg', 0.0), current_task=TASK.get(r.get('task'), 0)))]
        if k == 'object':
            return [dict(object_detected=pb.ObjectDetected(
                object_type=OBJECT.get(r.get('object', 'buoy'), 0), color=COLOR.get(r.get('color'), 0), position=_pos(r),
                object_id=int(r.get('id') or 0), task_context=TASK.get(r.get('task'), 0)))]
        if k in ('gate', 'passage'):                          # 2026 has gates where 2027 has entry and exit buoys
            return [dict(gate_pass=pb.GatePass(type=GATE.get(r.get('event'), 0), position=_pos(r)))]
        if k == 'delivery':
            return [dict(object_delivery=pb.ObjectDelivery(
                vessel_color=COLOR.get(r.get('color'), 0), position=_pos(r), delivery_type=CARGO.get(r.get('what'), 0)))]
        if k == 'docking':
            return [dict(docking=pb.Docking(dock=str(r.get('dock') or ''), slip=str(r.get('slip') or '')))]
        return []

    def wrap(self, body: dict, seq: int, utc: float) -> tuple[str, bytes]:
        ns = round(utc * 1e9)
        return '', pb.Report(team_id=self.team, vehicle_id=self.vehicle, seq=seq,
                             sent_at=Timestamp(seconds=ns // 10**9, nanos=ns % 10**9), **body).SerializeToString()

    def hello(self, utc: float) -> list:
        return []

    def decode(self, channel: str, data: bytes):
        return None
