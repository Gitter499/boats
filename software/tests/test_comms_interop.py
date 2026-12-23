"""Interoperability with RoboNation's own programs, run unmodified as subprocesses.

Needs the official repository (ROBOCOMMAND_REPO, default /home/user/robonation/robocommand) and, for MQTT, mosquitto.
"""
import contextlib
import json
import os
import random
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from helm.comms import BoatLink, LocalFrame, load_config
from helm.comms.transport import Deframer
from helm.comms.vendor.robocommand.roboboat2026 import report_pb2
from helm.types import Report
from ocs.relay import Relay

REPO = Path(os.environ.get('ROBOCOMMAND_REPO', '/home/user/robonation/robocommand'))
pytestmark = pytest.mark.skipif(not REPO.exists(), reason='official robocommand repository not present')
FRAME = LocalFrame(1.2810202, 103.8550097)
MOSQUITTO = shutil.which('mosquitto') or (os.path.exists('/usr/sbin/mosquitto') and '/usr/sbin/mosquitto')


def free_port(kind=socket.SOCK_STREAM):
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def wait(cond, timeout=10.0, step=lambda: None):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        step()
        if r := cond():
            return r
        time.sleep(0.005)
    return cond()


@contextlib.contextmanager
def program(cmd, cwd, **env):
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         env={**os.environ, 'PYTHONUNBUFFERED': '1', 'PYTHONDONTWRITEBYTECODE': '1', **env})
    p.lines = []
    threading.Thread(target=lambda: [p.lines.append(x) for x in p.stdout], daemon=True).start()
    try:
        yield p
    finally:
        p.kill()
        p.wait()


def rb_server(tmp, port):
    return program([sys.executable, '-m', 'examples.test_server', '-p', str(port)], tmp, PYTHONPATH=str(REPO / 'RoboBoat_2026'))


def rb_log(tmp):
    """Rows the official server logged: [rx_time, team, vehicle, seq, sent_at, body, ...]."""
    return [r.split(',') for f in sorted(tmp.glob('Boat_*.csv')) for r in f.read_text().splitlines()]


class Shore:
    """The complete chain in one test process: boat link -> UDP -> relay -> backend -> network."""
    def __init__(self, tmp, **cfg):
        port = free_port(socket.SOCK_DGRAM)
        self.cfg = load_config(boat_link={'relay_host': '127.0.0.1', 'port': port, 'resend_s': 0.1, 'key': 'test'},
                               relay={'status_http': '', 'journal': str(tmp / 'journal.jsonl'), 'ntp_host': ''}, **cfg)
        self.boat, self.relay, self.tasks = BoatLink(self.cfg, FRAME), Relay(self.cfg), []
        self.beat = True
        self._t_beat = 0.0

    def step(self):
        t = time.monotonic()
        if self.beat and t - self._t_beat > 0.2:
            self._t_beat = t
            self.boat.send(Report('heartbeat', t, {'mode': 'auto', 'task': 'marina', 'x': 1.0, 'y': 2.0, 'spd_mps': 1.5, 'heading_deg': 90}))
        self.tasks += self.boat.poll()
        self.relay.step()

    def run(self, seconds):
        wait(lambda: False, seconds, self.step)

    def close(self):
        self.relay.close()


# ---------------------------------------------------------------- RoboBoat 2026: TCP, $R len protobuf !!

def test_roboboat_every_message_type(tmp_path):
    port = free_port()
    with rb_server(tmp_path, port):
        s = Shore(tmp_path, backend='roboboat2026', roboboat2026={'host': '127.0.0.1', 'port': port})
        lat, lon = FRAME.to_latlon(30, 40)
        for r in (Report('passage', 0, {'event': 'entry', 'x': 30, 'y': 40}),
                  Report('object', 0, {'object': 'beacon', 'color': 'red', 'id': 9, 'x': 30, 'y': 40, 'task': 'safe_passage'}),
                  Report('delivery', 0, {'what': 'ball', 'shape': 'circle', 'color': 'yellow', 'x': 30, 'y': 40}),
                  Report('docking', 0, {'slip': 2, 'dock': 'N'}),
                  Report('fire', 0, {'slip': 1, 'out': True}),    # no such message in 2026: counted, not sent
                  Report('gate', 0, {'event': 'finish', 'elapsed': 41.0})):
            s.boat.send(r)
        bodies = lambda: {r[5] for r in rb_log(tmp_path)}
        wait(lambda: len(rb_log(tmp_path)) >= 8, 15, s.step)
        rows = rb_log(tmp_path)
        s.close()
    assert bodies() == {'heartbeat', 'gate_pass', 'object_detected', 'object_delivery', 'docking'}
    assert [int(r[3]) for r in rows] == list(range(1, len(rows) + 1))
    gate = next(r for r in rows if r[5] == 'gate_pass')
    assert gate[1:3] == ['TEAM', 'S1'] and gate[6] == '1'
    assert abs(float(gate[7]) - lat) < 1e-9 and abs(float(gate[8]) - lon) < 1e-9
    assert abs(float(gate[0]) - float(gate[4])) < 0.5         # sent_at is the time of transmission
    beat = next(r for r in rows if r[5] == 'heartbeat')
    assert beat[6] == '3' and beat[11] == '6' and float(beat[10]) == 90     # AUTO, docking, heading
    assert s.relay.rc.unsupported == 1


def test_roboboat_rate_and_heartbeat_at_the_official_server(tmp_path):
    port = free_port()
    with rb_server(tmp_path, port):
        s = Shore(tmp_path, backend='roboboat2026', roboboat2026={'host': '127.0.0.1', 'port': port})
        for i in range(25):
            s.boat.send(Report('gate', 0, {'event': 'start', 'x': i, 'y': 0}))
        s.run(9.0)
        rows = rb_log(tmp_path)
        s.close()
    t = [float(r[0]) for r in rows]
    worst = max(sum(1 for b in t if a <= b < a + 1) for a in t)
    beats = [float(r[0]) for r in rows if r[5] == 'heartbeat']
    gaps = [b - a for a, b in zip(beats, beats[1:])]
    print(f'arrivals: worst 1 s window {worst}, heartbeat interval {min(gaps):.2f}..{max(gaps):.2f} s, {len(rows)} messages')
    assert worst <= 5 and 0.7 < min(gaps) and max(gaps) < 1.3
    assert sum(r[5] == 'gate_pass' for r in rows) == 25


class Chaos(threading.Thread):
    """TCP proxy that delivers our stream in random pieces, inserts garbage between frames and cuts connections."""
    def __init__(self, upstream, cut_after):
        super().__init__(daemon=True)
        self.upstream, self.cut_after, self.cuts, self.garbage = upstream, cut_after, 0, 0
        self.srv = socket.create_server(('127.0.0.1', 0))
        self.port = self.srv.getsockname()[1]
        self.rng = random.Random(5)
        self.start()

    def run(self):
        while True:
            a, _ = self.srv.accept()
            b = socket.create_connection(('127.0.0.1', self.upstream))
            b.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            frames = 0
            while data := a.recv(4096):
                for i in range(0, len(data), k := self.rng.randrange(1, 9)):
                    b.sendall(data[i:i + k])
                    time.sleep(0.0005)
                junk = self.rng.randbytes(20).replace(b'$', b'.') + self.rng.choice([b'', b'$', b'!!'])
                self.garbage += len(junk)
                b.sendall(junk)
                frames += 1
                if self.cuts < 4 and frames >= self.cut_after:
                    self.cuts += 1
                    break
            a.close()
            b.close()


def test_roboboat_through_garbage_fragments_and_disconnects(tmp_path):
    port = free_port()
    with rb_server(tmp_path, port):
        assert wait(lambda: socket.socket().connect_ex(('127.0.0.1', port)) == 0)
        px = Chaos(port, cut_after=6)
        s = Shore(tmp_path, backend='roboboat2026', roboboat2026={'host': '127.0.0.1', 'port': px.port})
        for i in range(30):
            s.boat.send(Report('object', 0, {'object': 'buoy', 'color': 'green', 'id': i + 1, 'x': i, 'y': 0}))
        ids = lambda: [int(r[10]) for r in rb_log(tmp_path) if r[5] == 'object_detected']
        wait(lambda: len(set(ids())) == 30, 30, s.step)
        s.close()
        got = ids()
        print(f'{px.cuts} disconnects, {px.garbage} garbage bytes, {len(set(got))}/30 events, {len(got) - 30} repeated')
    assert px.cuts == 4 and s.relay.rc.transport.connects >= 5
    assert set(got) == set(range(1, 31))


def test_roboboat_server_absent_then_killed_and_restarted(tmp_path):
    port = free_port()
    s = Shore(tmp_path, backend='roboboat2026', roboboat2026={'host': '127.0.0.1', 'port': port})
    send = lambda i: s.boat.send(Report('object', 0, {'object': 'buoy', 'id': i, 'x': i, 'y': 0}))
    ids = lambda: {int(r[10]) for r in rb_log(tmp_path) if r[5] == 'object_detected'}
    send(1)
    s.run(1.0)
    assert not s.relay.rc.transport.up() and len(s.relay.rc.outbox) == 1
    with rb_server(tmp_path, port):
        assert wait(lambda: 1 in ids(), 10, s.step)
    for i in (2, 3, 4):
        send(i)
    s.run(1.5)
    (tmp_path / 'second').mkdir()
    with rb_server(tmp_path / 'second', port):
        got = lambda: {int(r[10]) for r in rb_log(tmp_path / 'second') if r[5] == 'object_detected'}
        assert wait(lambda: got() == {2, 3, 4}, 10, s.step)
    s.close()


def test_official_roboboat_client_decodes_with_our_deframer():
    try:
        srv = socket.create_server(('127.0.0.1', 50000))      # port is fixed in the official client
    except OSError:
        pytest.skip('port 50000 is in use')
    with srv, program([sys.executable, '-m', 'examples.test_client'], REPO / 'RoboBoat_2026'):
        srv.settimeout(10)
        conn, _ = srv.accept()
        data = b''
        while chunk := conn.recv(4096):
            data += chunk
    msgs = Deframer().feed(b'noise$R' + bytes([200]) + data)[:1] or Deframer().feed(data)
    m = report_pb2.Report.FromString(msgs[0])
    assert (m.team_id, m.seq, m.WhichOneof('body')) == ('GOAT', 42, 'gate_pass')


# ---------------------------------------------------------------- RobotX 2026: MQTT, two-way

@contextlib.contextmanager
def rx_field(tmp, port):
    conf = tmp / 'mosquitto.conf'
    conf.write_text(f'listener {port} 127.0.0.1\nallow_anonymous true\n')
    env = dict(BROKER_HOST='127.0.0.1', BROKER_PORT=str(port), LOG_DIR=str(tmp / 'rc'),
               PYTHONPATH=str(REPO / 'RobotX_2026/gen/python'))
    with program([MOSQUITTO, '-c', str(conf)], tmp):
        assert wait(lambda: socket.socket().connect_ex(('127.0.0.1', port)) == 0)
        with program([sys.executable, str(REPO / 'RobotX_2026/rc_test/test_server.py')], tmp, **env) as srv:
            def client(*args):
                r = subprocess.run([sys.executable, str(REPO / 'RobotX_2026/rc_test/test_client.py'), *args], cwd=tmp,
                                   env={**os.environ, **env, 'PYTHONDONTWRITEBYTECODE': '1'}, capture_output=True, text=True, timeout=20)
                assert r.returncode == 0, r.stderr
            yield srv, client


@pytest.mark.skipif(not MOSQUITTO, reason='mosquitto not installed')
def test_robotx_run_start_tasking_acks_and_reports(tmp_path):
    port = free_port()
    with rx_field(tmp_path, port) as (srv, client):
        assert wait(lambda: any('[RxCourse]' in x for x in srv.lines))                # subscribed and listening
        s = Shore(tmp_path, backend='robotx2026', team_id='RNRX', vehicle_id='USV1', robotx2026={
            'host': '127.0.0.1', 'port': port, 'declaration': {'task1': 'core', 'task4': 'advanced'}})
        kinds = lambda: [t.kind for t in s.tasks]
        # Official auto-start: our RunDeclaration plus our AUTO heartbeat makes the server issue RunStart.
        assert wait(lambda: {'run_start', 'course'} <= set(kinds()), 10, s.step), srv.lines
        course = next(t for t in s.tasks if t.kind == 'course')
        assert course.raw['pinger_freq_hz'] == 25000 and len(course.raw['corners_xy']) == 5

        bg = threading.Thread(target=lambda: [
            client('assistance-request', '--lat', '1.2811', '--lng', '103.8551'),
            client('assistance-request', '--vehicle-type', 'uav'),           # not for us
            client('keep-out-zone', '--radius-m', '12'),
            client('moving-object-alert', '--heading', '45', '--speed', '1.5'),
            client('all-clear'), client('readiness-confirm', '--report-seq', '3'),
            client('run-start', '--team', 'SOMEONE')])                       # another team's topic
        bg.start()
        wait(lambda: not bg.is_alive(), 40, s.step)
        s.run(1.0)
        assert kinds()[-5:] == ['rally', 'keep_out', 'keep_out', 'all_clear', 'ready_confirm'], kinds()
        rally = next(t for t in s.tasks if t.kind == 'rally')
        x, y = FRAME.to_local(1.2811, 103.8551)
        assert abs(rally.x - x) < 0.01 and abs(rally.y - y) < 0.01
        zone, moving = [t for t in s.tasks if t.kind == 'keep_out']
        assert zone.radius == 12 and moving.raw['object_heading_deg'] == 45 and moving.raw['object_speed_mps'] == 1.5

        s.boat.send(Report('ready', 0, {'x': rally.x, 'y': rally.y}))    # the link knows which rally this answers
        s.boat.send(Report('docking', 0, {'slip': 3}))
        for i, color in enumerate(('red', 'green', 'black')):
            s.boat.send(Report('object', 0, {'id': i, 'color': color, 'x': i, 'y': 5}))
        s.boat.send(Report('passage', 0, {'event': 'entry', 'x': 0, 'y': 0}))
        s.boat.send(Report('passage', 0, {'event': 'exit', 'x': 9, 'y': 9}))
        log = lambda: ''.join(srv.lines)
        assert wait(lambda: 'readiness' in log() and 'docking' in log() and 'exit_position' in log(), 10, s.step)
        assert log().count('incident_ack') == 4               # rally, two keep-outs, all-clear; not the UAV's request
        field = log().split('safe_passage {')[-1]
        assert all(field.count(f'BEACON_STATE_{x}') == 1 for x in ('FLASHING_RED', 'FLASHING_GREEN', 'OFF')) and 'entry_position' in field
        assert f'readiness {{\n  command_seq: {rally.seq}\n' in log()
        assert 'bay_id: 3' in log() and 'current_task: TASK_COORDINATED_LOGISTICS' in log()
        assert '[ERROR]' not in log()
        s.close()


@pytest.mark.skipif(not MOSQUITTO, reason='mosquitto not installed')
def test_robotx_broker_restart_keeps_reports(tmp_path):
    port = free_port()
    s = Shore(tmp_path, backend='robotx2026', team_id='RNRX', vehicle_id='USV1', robotx2026={'host': '127.0.0.1', 'port': port})
    s.boat.send(Report('docking', 0, {'slip': 1}))
    s.run(1.0)                                                # nothing to talk to yet
    with rx_field(tmp_path, port) as (srv, _):
        assert wait(lambda: 'bay_id: 1' in ''.join(srv.lines), 10, s.step)
    s.boat.send(Report('docking', 0, {'slip': 2}))
    s.run(1.5)
    with rx_field(tmp_path, port) as (srv, _):
        assert wait(lambda: 'bay_id: 2' in ''.join(srv.lines), 15, s.step)
    s.close()
