"""RobotX 2026: protobuf over MQTT, two-way. The best available predictor of the RoboBoat 2027 tasking interface."""
from __future__ import annotations
from google.protobuf.timestamp_pb2 import Timestamp

from ..transport import Mqtt
from ..vendor.robocommand.robotx2026 import (common_pb2 as c, rx_commands_pb2, rx_common_pb2 as e, rx_course_pb2,
                                             rx_reports_pb2 as pb, rx_requests_pb2)

ROOT = 'robocommand/robotx'
STATE = {'killed': c.STATE_KILLED, 'manual': c.STATE_MANUAL, 'auto': c.STATE_AUTO}
# no RobotX task resembles the sprint: it is reported as TASK_UNKNOWN
TASK = {'none': e.TASK_NONE, 'safe_passage': e.TASK_SAFE_PASSAGE, 'marina': e.TASK_COORDINATED_LOGISTICS,
        'delivery': e.TASK_COORDINATED_LOGISTICS, 'dynamic_response': e.TASK_DYNAMIC_INCIDENT}
COLOR = {'red': e.COLOR_RED, 'green': e.COLOR_GREEN, 'blue': e.COLOR_BLUE}
TIER = {'none': c.TIER_NONE, 'core': c.TIER_CORE, 'advanced': c.TIER_ADVANCED, 'disruptive': c.TIER_DISRUPTIVE}
BEACON = {'red': e.BEACON_STATE_FLASHING_RED, 'green': e.BEACON_STATE_FLASHING_GREEN, 'black': e.BEACON_STATE_OFF}


def _pos(d):
    return c.LatLng(latitude=d['lat'], longitude=d['lon']) if d and d.get('lat') is not None else None


def _stamp(utc: float) -> Timestamp:
    ns = round(utc * 1e9)
    return Timestamp(seconds=ns // 10**9, nanos=ns % 10**9)


class Backend:
    def __init__(self, cfg: dict):
        self.team, self.vehicle, self.net = cfg['team_id'], cfg['vehicle_id'], cfg['robotx2026']
        self.map: dict = {}                                   # RobotX wants the whole buoy field in one message, resent on change

    def key(self, r: dict):
        return 'map' if r['kind'] in ('object', 'passage') else None

    def transport(self):
        return Mqtt(self.net['host'], self.net['port'], [f'{ROOT}/{self.team}/command', f'{ROOT}/course'])

    def encode(self, r: dict) -> list[dict]:
        k = r['kind']
        if k == 'heartbeat':
            return [dict(heartbeat=pb.Heartbeat(
                state=STATE.get(r.get('mode'), 0), position=_pos(r), spd_mps=r.get('spd_mps', 0.0),
                heading_deg=r.get('heading_deg', 0.0), current_task=TASK.get(r.get('task'), 0), vehicle_type=e.TYPE_USV))]
        if k in ('object', 'passage'):
            if r.get('event') == 'entry' and 'exit' in self.map:
                self.map = {}                                 # a new run through the field
            self.map[r['event'] if k == 'passage' else ('buoy', r.get('id'))] = r
            return [dict(safe_passage=pb.SafePassageReport(
                entry_position=_pos(self.map.get('entry')), exit_position=_pos(self.map.get('exit')),
                buoys=[pb.BuoyDetection(position=_pos(b), state=BEACON.get(b.get('color'), 0))
                       for b in self.map.values() if b['kind'] == 'object']))]
        if k == 'delivery' and r.get('color') in COLOR:
            return [dict(resource_delivery=pb.ResourceDeliveryRequest(
                task=e.TASK_COORDINATED_LOGISTICS, resource_color=e.COLOR_ANY, delivery_circle_color=COLOR[r['color']]))]
        if k == 'docking':
            return [dict(docking=pb.DockingReport(bay_id=int(r.get('slip') or 0)))]
        if k == 'fire':
            return [dict(firefighting=pb.FirefightingReport(window_id=int(r.get('window') or 1)))]
        if k == 'ack':
            return [dict(incident_ack=pb.IncidentAck(command_seq=int(r['seq'])))]
        if k == 'ready':
            return [dict(readiness=pb.ReadinessReport(command_seq=int(r['seq'])))]
        return []

    def wrap(self, body: dict, seq: int, utc: float) -> tuple[str, bytes]:
        msg = pb.RxReport(team_id=self.team, vehicle_id=self.vehicle, seq=seq, sent_at=_stamp(utc), **body)
        return f'{ROOT}/{self.team}/{self.vehicle}/report', msg.SerializeToString()

    def hello(self, utc: float) -> list:
        tiers = self.net.get('declaration')
        if not tiers:
            return []
        decl = rx_requests_pb2.RunDeclaration(vehicle_ids=[self.vehicle], **{f'{t}_tier': TIER[v] for t, v in tiers.items()})
        msg = rx_requests_pb2.RxRequest(team_id=self.team, seq=1, sent_at=_stamp(utc), run_declaration=decl)
        return [(f'{ROOT}/{self.team}/request', msg.SerializeToString())]

    def decode(self, channel: str, data: bytes):
        if channel == f'{ROOT}/course':
            m = rx_course_pb2.RxCourse.FromString(data)
            return {'seq': 0, 'kind': 'course', 'course_id': m.course_id, 'pinger_freq_hz': m.pinger_freq_hz,
                    'corners': [[p.latitude, p.longitude] for p in m.corners]}
        m = rx_commands_pb2.RxCommand.FromString(data)
        kind = m.WhichOneof('body')
        if m.team_id != self.team or m.vehicle_id not in ('', self.vehicle) or kind is None:
            return None
        b = getattr(m, kind)
        types = getattr(b, 'affected_vehicle_types', None) or [getattr(b, 'vehicle_type', e.TYPE_USV)]
        if not {e.TYPE_USV, e.TYPE_UNKNOWN} & set(types):
            return None                                       # addressed to another class of vehicle
        d = {'seq': m.seq}
        if kind == 'run_start':
            return {**d, 'kind': 'run_start', 'run_id': b.run_id}
        if kind == 'readiness_confirm':
            return {**d, 'kind': 'ready_confirm', 'report_seq': b.report_seq} if b.vehicle_id in ('', self.vehicle) else None
        d['ack'] = True
        if kind == 'all_clear':
            return {**d, 'kind': 'all_clear'}
        p = b.center if kind == 'keep_out_zone' else b.position
        d.update(lat=p.latitude, lon=p.longitude)
        if kind == 'assistance_request':
            return {**d, 'kind': 'rally'}
        if kind == 'keep_out_zone':
            return {**d, 'kind': 'keep_out', 'radius': b.radius_m}
        if kind == 'moving_object_alert':
            return {**d, 'kind': 'keep_out', 'radius': b.keep_out_radius_m, 'object_heading_deg': b.heading_deg,
                    'object_speed_mps': b.speed_mps}
        return None
