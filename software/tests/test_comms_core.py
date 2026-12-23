"""Queue policy, framing, reliable datagrams and the wire vocabulary. No sockets."""
import json
import random

import numpy as np
import pytest

from helm.comms import LocalFrame, LoopbackLink, RoboCommandClient, load_config
from helm.comms.link import default_key
from helm.comms.outbox import Outbox
from helm.comms.reliable import Endpoint
from helm.comms.transport import Deframer, frame
from helm.comms.wire import TASKING_FIELDS, clean_tasking, report_to_wire
from helm.types import Color, Kind, Mode, NavState, Report, Shape, TaskId


class SimClock:
    def __init__(self, t=0.0):
        self.t = t

    def now(self):
        return self.t


FRAME = LocalFrame(27.3747, -82.4528)


def ev(kind, **f):
    return {'kind': kind, 't': 0.0, **f}


def drain(box, t0, t1, dt=0.01, feed=lambda t: None):
    out, n = [], round((t1 - t0) / dt)
    for i in range(n + 1):
        t = t0 + i * dt
        feed(t)
        if e := box.pop(t):
            out.append((t, e))
    return out


def test_rate_limit_priority_and_no_loss():
    """200 events dumped at once plus 10 Hz heartbeats: never more than 5 msg/s, 1 Hz heartbeat, nothing lost."""
    box = Outbox(max_hz=4.5)
    for i in range(200):
        box.put(ev('gate', n=i), ['b'])
    box.put(ev('ack', seq=7), ['a'])

    def beat(t):
        if round(t * 100) % 10 == 0:
            box.put(ev('heartbeat', at=t), ['h'])
    sent = drain(box, 0, 70, feed=beat)
    times = [t for t, _ in sent]
    worst = max(sum(1 for u in times if t <= u < t + 1.0) for t in times)
    beats = [t for t, e in sent if e.report['kind'] == 'heartbeat']
    gaps = [b - a for a, b in zip(beats, beats[1:])]
    print(f'{len(sent)} sent in 70 s, worst 1 s window {worst}, heartbeat gap {min(gaps):.2f}..{max(gaps):.2f} s')
    assert worst <= 5
    assert 0.75 < min(gaps) and max(gaps) < 1.25 and len(beats) in range(69, 73)
    assert [e.report['n'] for _, e in sent if e.report['kind'] == 'gate'] == list(range(200))
    assert [e.report['kind'] for _, e in sent[:2]] == ['heartbeat', 'ack']      # ack overtakes 200 waiting events
    assert all(e.report['at'] >= t - 0.1 for t, e in sent if e.report['kind'] == 'heartbeat')   # never stale


def test_updates_replace_waiting_copies_only():
    box = Outbox()
    def put(r, body):
        box.put(r, [body], default_key(r))
    put(ev('object', id=1, color='unknown'), 'old')
    put(ev('object', id=2), 'two')
    put(ev('object', id=1, color='red'), 'new')
    put(ev('delivery', what='ball'), 'd1')
    put(ev('delivery', what='ball'), 'd2')
    assert [e.body for _, e in drain(box, 0, 3)] == ['new', 'two', 'd1', 'd2']
    put(ev('object', id=1, color='green'), 'later')                             # already sent: this one goes too
    assert [e.body for _, e in drain(box, 4, 5)] == ['later']


def test_deframer_survives_garbage_splits_and_corruption():
    rng = random.Random(3)
    want, stream = [], b''
    for _ in range(400):
        p = rng.randbytes(rng.choice([0, 1, 40, 80, 255]))
        if rng.random() < 0.3:
            p = (b'$R\x05!!$R' + p)[:255]                     # payload that looks like framing
        noise = rng.randbytes(rng.randrange(12)).replace(b'$', b'#')
        want.append(p)
        stream += noise + frame(p)
    d, got, i = Deframer(), [], 0
    while i < len(stream):
        n = rng.choice([1, 1, 2, 3, 7, 300])
        got += d.feed(stream[i:i + n])
        i += n
    assert got == want
    # A frame with a damaged footer is dropped, the next one is found; a truncated one does not hide its successor.
    good = frame(b'good')
    assert Deframer().feed(frame(b'bad')[:-1] + b'?' + good) == [b'good']
    assert Deframer().feed(b'$R\x04ab' + good + good)[-1] == b'good'
    with pytest.raises(ValueError):
        frame(bytes(256))


def run_link(seed, loss, outage=None, restart=None, seconds=30.0):
    """Two endpoints over a lossy, reordering, duplicating channel. Returns (delivered at relay, at boat, both eps)."""
    rng = random.Random(seed)
    boat, relay = Endpoint('boat', 'k'), Endpoint('relay', 'k')
    air, up, down, sent = [], [], [], 0
    for i in range(int(seconds * 100)):
        t = i / 100
        if i % 10 == 0 and t < seconds - 8:
            boat.queue(sent)
            if i % 50 == 0:
                relay.queue(sent)
            sent += 1
        if restart and i == int(restart * 100):
            relay = Endpoint('relay', 'k')
        for ep, dst in ((boat, 'r'), (relay, 'b')):
            while (p := ep.pump(t)) is not None:
                if not (outage and outage[0] <= t < outage[1]):
                    for _ in range(1 + (rng.random() < 0.1)):
                        if rng.random() > loss:
                            air.append((t + rng.uniform(0.002, 0.08), dst, p))
        for m in sorted(m for m in air if m[0] <= t):
            air.remove(m)
            (up if m[1] == 'r' else down).extend((relay if m[1] == 'r' else boat).feed(m[2], t))
    return up, down, sent, boat, relay


@pytest.mark.parametrize('loss', [0.0, 0.3, 0.6])
def test_reliable_exactly_once_in_order(loss):
    up, down, sent, boat, relay = run_link(1, loss)
    assert up == list(range(sent))
    assert down == list(range(0, sent, 5))
    assert boat.pending() == relay.pending() == 0


def test_reliable_survives_10_s_dropout():
    up, down, sent, boat, _ = run_link(2, 0.2, outage=(5.0, 15.0))
    assert up == list(range(sent)) and down == list(range(0, sent, 5))


def test_relay_restart_loses_nothing():
    up, *_ , sent, boat, relay = run_link(4, 0.2, restart=10.0)
    assert sorted(set(up)) == list(range(sent))
    assert len(up) - sent <= 3                                # at most the few whose acks were in the air come twice


def test_link_rejects_forgery_replay_and_reflection():
    boat, relay = Endpoint('boat', 'k'), Endpoint('relay', 'k')
    relay.feed(boat.pump(0), 0)
    relay.queue('go')
    pkt = relay.pump(0)
    assert boat.feed(pkt[:-1] + b'X', 0) == []                # damaged
    assert boat.feed(boat.pump(1), 1) == []                   # own packet reflected
    assert Endpoint('boat', 'other').feed(pkt, 0) == []       # wrong key
    assert Endpoint('boat', 'k').feed(pkt, 0) == []           # recording from an earlier run of the boat
    assert boat.feed(pkt, 0) == ['go']
    assert boat.feed(pkt, 0) == []                            # duplicate
    for junk in (b'', b'x', bytes(9), bytes(2000)):
        assert boat.feed(junk, 0) == []


def test_tasking_vocabulary_has_no_control_words():
    banned = ('mode', 'arm', 'thrust', 'throttle', 'steer', 'surge', 'sway', 'yaw', 'speed_demand', 'rc', 'servo', 'cmd')
    assert not [f for f in TASKING_FIELDS if any(f == b or f.startswith(b + '_') for b in banned)]
    good = {'seq': 1, 'kind': 'rally', 'lat': 27.0, 'lon': -82.0}
    assert clean_tasking({**good, 'mode': 'manual', 'surge': 1.0, 'arm': True}) == good      # extra words vanish
    for bad in ({**good, 'kind': 'set_mode'}, {**good, 'lat': float('nan')}, {**good, 'lat': 95}, {'kind': 'rally'},
                {**good, 'seq': 'x'}, None, [], 'rally', {'seq': 1, 'kind': 'rally', 'lat': 1.0}):
        assert clean_tasking(bad) is None


def test_report_to_wire():
    w = report_to_wire(Report('heartbeat', 1.0, {'nav': NavState(1.0, 0, 0, 0.5, u=3, v=4, mode=Mode.KILLED),
                                                 'task': TaskId.MARINA}), FRAME)
    assert w['mode'] == 'killed' and w['spd_mps'] == 5 and w['task'] == 'marina' and abs(w['lat'] - 27.3747) < 1e-9
    w = report_to_wire(Report('object', 1.0, {'kind': Kind.BUOY, 'color': Color.RED, 'x': np.float64(1), 'y': np.float64(2), 'id': np.int64(3)}), FRAME)
    assert all(abs(a - b) < 1e-6 for a, b in zip(FRAME.to_local(w['lat'], w['lon']), (1, 2)))
    assert w['kind'] == 'object' and w['object'] == 'buoy' and w['color'] == 'red' and 'x' not in w
    json.dumps(w)


def test_malformed_reports_do_not_stop_the_link():
    cfg = load_config(backend='roboboat2026')
    client = RoboCommandClient(cfg, FRAME, SimClock())
    client.send(Report('docking', 0.0, {'slip': object()}))
    client.send(Report('object', 0.0, {'id': 'seven', 'x': 1, 'y': 2}))
    client.send(Report('no_such_kind', 0.0))
    client.send(Report('gate', 0.0, {'event': 'entry', 'x': 1, 'y': 2}))
    assert len(client.outbox) == 2 and client.unsupported == 2
    ep = Endpoint('boat', 'k')
    ep.queue({'slip': object()})
    assert ep.pump(0.0)


def test_loopback_link_tasks_acks_and_dedupes():
    c = SimClock()
    link, got = LoopbackLink(FRAME, c), []
    n = link.push('deliver_water', 30.0, -12.0, shapes=['circle', 'triangle'])
    again = link.transport.inbox[0]
    for i in range(300):
        c.t = i * 0.05
        if i == 40:
            link.transport.inbox.append(again)                # RoboCommand repeats itself
        got += link.poll()
        if got and i == 60:
            link.send(Report('ack', c.t, {'seq': n, 'kind': 'deliver_water'}))      # the executive acknowledges as well
            link.send(Report('heartbeat', c.t, {'safety': 'ok', 'reason': ''}))    # internal note without a position
    assert len(got) == 1
    assert abs(got[0].x - 30) < 1e-6 and abs(got[0].y + 12) < 1e-6 and list(got[0].shapes) == [Shape.CIRCLE, Shape.TRIANGLE]
    acks = [m for m in link.received if m['body']['kind'] == 'ack']
    assert len(acks) == 2 and all(a['body']['seq'] == n for a in acks)       # one per copy received
    assert acks[0]['t'] < 0.3 and {m['body']['kind'] for m in link.received} == {'ack'}
