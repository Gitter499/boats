"""Relay behaviour in simulated time over real localhost UDP: dropouts, restarts, one-way property, schema recipe."""
import ast
import json
import re
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from helm.comms import BoatLink, LocalFrame, backends, load_config
from helm.comms.reliable import Endpoint
from helm.comms.wire import TASKING_FIELDS, TASKING_KINDS
from helm.types import Report, Tasking
from ocs import relay as relay_module
from ocs.relay import Relay, ntp_offset, serve_status

FRAME = LocalFrame(27.3747, -82.4528)
ROOT = Path(relay_module.__file__).parents[1]


class SimClock:
    t = 0.0

    def now(self):
        return self.t


class FlakyUdp(socket.socket):
    """UDP socket with a switch: while `down`, everything sent or waiting is lost."""
    down = False

    def __new__(cls):
        return super().__new__(cls, socket.AF_INET, socket.SOCK_DGRAM)

    def __init__(self):
        super().__init__(socket.AF_INET, socket.SOCK_DGRAM)

    def sendto(self, data, addr):
        return len(data) if self.down else super().sendto(data, addr)

    def recvfrom(self, n):
        got = super().recvfrom(n)
        while self.down:
            got = super().recvfrom(n)
        return got


class World:
    def __init__(self, tmp, **cfg):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        self.cfg = load_config(**{'backend': 'loopback', **cfg}, boat_link={'relay_host': '127.0.0.1', 'port': port, 'resend_s': 0.25, 'key': 'k'},
                               relay={'journal': str(tmp / 'j.jsonl'), 'status_http': '', 'ntp_host': ''})
        self.clock, self.wifi, self.tasks = SimClock(), FlakyUdp(), []
        self.boat = BoatLink(self.cfg, FRAME, self.clock, self.wifi)
        self.relay = Relay(self.cfg, self.clock)

    def run(self, seconds, each=lambda i: None):
        for i in range(round(seconds / 0.05)):
            each(i)
            if i % 10 == 0:
                self.boat.send(Report('heartbeat', self.clock.t, {'mode': 'auto', 'x': 0, 'y': 0}))
            self.tasks += self.boat.poll()
            self.relay.step()
            self.tasks += self.boat.poll()
            self.clock.t = round(self.clock.t + 0.05, 6)

    def server_push(self, **d):
        self.relay.rc.transport.push(json.dumps(d).encode())

    def at_server(self, kind):
        return [json.loads(b) for _, b in self.relay.rc.transport.sent if json.loads(b)['body']['kind'] == kind]


def test_ten_second_wifi_dropout(tmp_path):
    w = World(tmp_path)
    w.run(2)
    w.wifi.down = True
    n = [0]

    def busy(i):
        if i % 10 == 0:
            w.boat.send(Report('gate', w.clock.t, {'event': 'entry', 'n': n[0], 'x': 1, 'y': 1}))
            n[0] += 1
        if i == 60:
            w.server_push(seq=1, kind='rally', lat=27.3748, lon=-82.4528, ack=True)
    w.run(10, busy)
    assert not w.tasks and not w.at_server('gate') and not w.boat.connected()
    w.wifi.down = False
    t0 = w.clock.t
    while not w.tasks:
        w.run(0.05)
    delay = w.clock.t - t0
    w.run(10)
    print(f'tasking delivered {delay:.2f} s after Wi-Fi returned; {n[0]} events queued during the outage all delivered')
    assert delay < 0.6 and [t.kind for t in w.tasks] == ['rally'] and w.boat.connected()
    assert [m['body']['n'] for m in w.at_server('gate')] == list(range(n[0]))
    assert len(w.at_server('ack')) == 1
    seqs = [json.loads(b)['seq'] for _, b in w.relay.rc.transport.sent]
    assert seqs == list(range(1, len(seqs) + 1))


def test_relay_crash_keeps_unsent_events_and_seq(tmp_path):
    w = World(tmp_path)
    w.relay.rc.transport.connected = False                    # RoboCommand unreachable
    for i in range(5):
        w.boat.send(Report('gate', 0, {'event': 'exit', 'n': i, 'x': 0, 'y': 0}))
    w.run(1)
    assert w.boat.ep.pending() == 0                           # the boat has handed them over and forgotten them
    w.relay.rc.transport.connected = True
    w.run(0.6)
    before = [json.loads(b)['seq'] for _, b in w.relay.rc.transport.sent]
    done = len(w.at_server('gate'))
    w.relay.close()                                           # crash with the rest still waiting
    with open(tmp_path / 'j.jsonl', 'a') as f:
        f.write('{"id": 99, "rep')                            # torn write
    w.relay = Relay(w.cfg, w.clock)
    w.run(3)
    got = [m['body']['n'] for m in w.at_server('gate')]
    assert 0 < done < 5 and got == list(range(done, 5))
    assert min(json.loads(b)['seq'] for _, b in w.relay.rc.transport.sent) > max(before)


def test_relay_source_has_one_downlink_and_no_operator_input():
    tree = ast.parse(Path(relay_module.__file__).read_text())
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
    dotted = [ast.unparse(c.func) for c in calls]
    assert [d for d in dotted if d.endswith('ep.queue') or d.endswith('ep.latest')] == ['self.ep.queue']
    fn = {f.name: f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)}
    assert 'self.ep.queue' in ast.unparse(fn['_forward'])
    forwards = [d for d in dotted if d.endswith('._forward')]
    assert forwards == ['self._forward']                      # fed only by what the server socket returned
    assert re.search(r'for \(?channel, data\)? in self\.rc\.step\(\):\s+self\._forward\(channel, data\)', ast.unparse(fn['step']))
    assert [f for f in fn if f.startswith('do_')] == ['do_GET']
    assert not {'input', 'eval', 'exec', 'sys.stdin.readline'} & set(dotted)
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not {i for i in imported if 'mavlink' in i or 'serial' in i or 'pynput' in i}
    adds = [c for c in calls if ast.unparse(c.func).endswith('add_argument')]
    assert [c.args[0].value for c in adds] == ['--config']


def test_hostile_relay_cannot_express_control(tmp_path):
    """Even a rewritten relay holding the right key gets nothing but whitelisted tasking through the boat's parser."""
    w = World(tmp_path)
    w.run(1)
    for d in ({'seq': 1, 'kind': 'set_mode', 'mode': 'manual'}, {'seq': 2, 'kind': 'rc_override', 'ch1': 1900},
              {'seq': 3, 'kind': 'rally', 'lat': 27.3747, 'lon': -82.4528, 'surge': 1.0, 'mode': 'manual', 'heading': 90},
              ['rally'], 'rally', 7):
        w.relay._forward('', json.dumps(d).encode())
    w.relay._forward('', b'\xff\x00 not json')
    w.run(1)
    assert [t.kind for t in w.tasks] == ['rally'] and w.boat.inbound.rejected == 6
    t = w.tasks[0]
    assert isinstance(t, Tasking) and set(t.raw) == {'seq', 'kind', 'lat', 'lon'} and set(t.raw) <= set(TASKING_FIELDS)
    assert t.kind in TASKING_KINDS


def test_unauthenticated_sender_does_not_move_the_relay(tmp_path):
    w = World(tmp_path)
    w.run(1)
    home = w.relay.boat_addr
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        for data in (b'hello', Endpoint('boat', 'guess').pump(0), bytes(500)):
            s.sendto(data, ('127.0.0.1', w.cfg['boat_link']['port']))
    w.run(1)
    assert w.relay.boat_addr == home


def test_status_page_is_read_only(tmp_path):
    w = World(tmp_path)
    w.run(2)
    srv = serve_status(w.relay, '127.0.0.1:0')
    url = f'http://127.0.0.1:{srv.server_address[1]}/'
    s = json.load(urllib.request.urlopen(url + 'status.json'))
    assert s['robocommand_up'] and s['heartbeat']['mode'] == 'auto' and s['boat_age_s'] < 1
    assert b'From RoboCommand' in urllib.request.urlopen(url).read()
    for method in ('POST', 'PUT', 'DELETE'):
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(urllib.request.Request(url, data=b'mode=manual', method=method))
        assert e.value.code == 501
    srv.shutdown()


def test_ntp_offset():
    srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    srv.bind(('127.0.0.1', 0))

    def answer():
        _, addr = srv.recvfrom(100)
        t = time.time() + 12.5 + 2208988800
        stamp = struct.pack('!II', int(t), int(t % 1 * 2**32))
        srv.sendto(b'\x24' + bytes(31) + stamp + stamp, addr)
    threading.Thread(target=answer, daemon=True).start()
    assert abs(ntp_offset('127.0.0.1', srv.getsockname()[1]) - 12.5) < 0.05


SCHEMA_2027 = '''
"""Stand-in for the unpublished 2027 schema: one file, nothing else touched."""
import json
from ..transport import Loopback

class Backend:
    def __init__(self, cfg): self.team = cfg['team_id']
    def transport(self): return Loopback()
    def encode(self, r): return [{'Beat': r['mode']}] if r['kind'] == 'heartbeat' else [{'Ack': r['seq']}] if r['kind'] == 'ack' else []
    def wrap(self, body, seq, utc): return '', json.dumps({'team': self.team, 'n': seq, 'at': utc, **body}).encode()
    def hello(self, utc): return []
    def decode(self, channel, data):
        m = json.loads(data)
        w = m['WaterRequest']
        return {'seq': m['n'], 'kind': 'deliver_water', 'shapes': [s.lower() for s in w['sails']], 'ack': True}
'''


def test_new_season_schema_is_one_file(tmp_path, monkeypatch):
    (tmp_path / 'roboboat2027_demo.py').write_text(SCHEMA_2027)
    monkeypatch.setattr(backends, '__path__', [*backends.__path__, str(tmp_path)])
    w = World(tmp_path, backend='roboboat2027_demo')
    w.run(1)
    w.relay.rc.transport.push(json.dumps({'n': 5, 'WaterRequest': {'sails': ['CRUCIFORM', 'CIRCLE']}}).encode())
    w.run(2)
    assert [(t.kind, [s.value for s in t.shapes]) for t in w.tasks] == [('deliver_water', ['cruciform', 'circle'])]
    out = [json.loads(b) for _, b in w.relay.rc.transport.sent]
    assert {'Beat', 'Ack'} <= {k for m in out for k in m} and [m['Ack'] for m in out if 'Ack' in m] == [5]


def test_relay_program_starts(tmp_path):
    cfg = (ROOT / 'config/comms.yaml').read_text().replace('10.10.10.1', '127.0.0.1').replace('127.0.0.1:8080', '127.0.0.1:0') \
        .replace('port: 47600', 'port: 0').replace('logs/relay_journal.jsonl', str(tmp_path / 'j.jsonl'))
    (tmp_path / 'c.yaml').write_text(cfg)
    p = subprocess.Popen([sys.executable, '-m', 'ocs.relay', '--config', str(tmp_path / 'c.yaml')], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(2.5)
    p.terminate()
    out = p.communicate()[0].decode()
    assert 'status page' in out and 'RoboCommand DOWN' in out and 'Traceback' not in out
