"""The course generator and the sensor models do what their comments say. Success rates mean nothing if these are off."""
import math
from types import SimpleNamespace

import numpy as np
import pytest

from helm.mission.config import load
from helm.types import Color, Kind, Light, Shape, TaskId, Tier
from sim.montecarlo import CASES, wilson
from sim.sensors import SimDetector, SimNav, SimPinger
from sim.world import World

CFG = load()


def boat(x=0.0, y=0.0, psi=0.0, t=0.0):
    return SimpleNamespace(x=x, y=y, psi=psi, u=0.0, v=0.0, r=0.0, t=t)


# -- courses ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize('task,tier', CASES)
def test_courses_are_well_formed(task, tier):
    for seed in range(12):
        w = World(CFG, seed, task, tier)
        again = World(CFG, seed, task, tier)
        assert [(o.x, o.y, o.color) for o in w.objs] == [(o.x, o.y, o.color) for o in again.objs]      # a seed is a course
        for o in w.objs:
            assert isinstance(o.color, Color) and isinstance(o.kind, Kind) and isinstance(o.shape, Shape)
            assert w.bounds[0] < o.x < w.bounds[1] and w.bounds[2] < o.y < w.bounds[3]
            if o.solid:
                assert math.hypot(o.x - w.start[0], o.y - w.start[1]) > 2.0       # not born touching something
        loose = [o for o in w.objs if o.solid and o.moored]
        gaps = [math.hypot(a.x - b.x, a.y - b.y) for i, a in enumerate(loose) for b in loose[:i]]
        assert not gaps or min(gaps) > 2.9


@pytest.mark.parametrize('seed', range(20))
def test_passage_has_a_legal_route(seed):
    """Greens left, reds right of the hidden path, with room for the boat."""
    w = World(CFG, seed, 'safe_passage', 'core')
    ref = w.scenes[0].truth['ref']
    tan = np.gradient(ref, axis=0)
    n = {c: 0 for c in Color}
    for o in w.objs:
        if o.role != 'mark':
            continue
        n[o.color] += 1
        d = np.hypot(ref[:, 0] - o.x, ref[:, 1] - o.y)
        i = int(d.argmin())
        assert d[i] > 1.35
        right = tan[i, 0] * (o.y - ref[i, 1]) - tan[i, 1] * (o.x - ref[i, 0]) > 0
        assert o.color == Color.BLACK or right == (o.color == Color.RED)
    assert n[Color.RED] >= 2 and n[Color.GREEN] >= 2 and n[Color.BLACK] >= 1


@pytest.mark.parametrize('tier,flips', [('core', False), ('advanced', False), ('disruptive', True)])
def test_lights_change_at_the_right_tier_and_not_in_front_of_the_boat(tier, flips):
    seen = 0
    for seed in range(15):
        w = World(CFG, seed, 'safe_passage', tier)
        t, before = w.scenes[0].truth, {id(o): o.color for o in w.objs}
        exit0 = t['exit']
        for x, y in t['ref']:
            w.step(1.0, (x, y, 0.0))
            for o in w.objs:
                if o.color != before[id(o)]:
                    assert math.hypot(o.x - x, o.y - y) > CFG['sim']['world']['safe_passage']['change_min_range_m']
                    seen += o.role == 'mark'
                    before[id(o)] = o.color
        if tier == 'core':
            assert t['exit'] is exit0 and not t['changes']
        elif t['changes']:
            assert t['exit'] is not exit0 and t['exit'].color == Color.BLUE and exit0.color == Color.BLACK and exit0.light == Light.OFF
    assert (seen > 0) == flips


def test_fire_sequence_shows_payload_then_vessel():
    w = World(CFG, 2, 'marina', 'disruptive')
    s = w.scenes[0]
    w.extinguish(s)
    colors = []
    for _ in range(120):
        w.step(0.1, boat())
        if not colors or colors[-1] != s.truth['fire'].color:
            colors.append(s.truth['fire'].color)
    a, b = s.truth['sequence']
    want = [Color.BLACK, a, Color.BLACK, b, Color.BLACK, a]
    assert colors[:6] == want


def test_wind_has_the_requested_mean_and_gusts():
    w = World(CFG, 1, 'delivery', 'core', wind=6)
    v = []
    for _ in range(30000):
        w.step(0.1); v.append(math.hypot(*w.wind))
    assert np.mean(v) == pytest.approx(6, abs=0.25) and np.std(v) == pytest.approx(1.2, abs=0.25)


# -- sensors ----------------------------------------------------------------------------------------------------------
def test_gnss_error_matches_its_name():
    end, drift = [], []
    for seed in range(300):
        nav, b = SimNav(CFG, 'm10', np.random.default_rng(seed)), boat()
        e = []
        for k in range(150):
            b.t = 0.2 * k
            n = nav(b); e.append((n.x, n.y))
        end.append(math.hypot(*e[-1])); drift.append(math.dist(e[-1], e[-51]))
    assert np.median(end) == pytest.approx(1.5, abs=0.25)          # CEP: half of all fixes inside this radius
    assert 0.2 < np.sqrt(np.mean(np.square(drift))) < 0.9          # metres in 10 s


def test_camera_sees_only_what_it_can():
    w = World(CFG, 1, 'safe_passage', 'core')
    w.objs = w.objs[:3]
    front, behind, hidden = w.objs
    (front.x, front.y), (behind.x, behind.y), (hidden.x, hidden.y) = (6, 0), (-6, 0), (9, 0)
    b = boat()
    det = SimDetector(CFG, w, b, np.random.default_rng(0))
    det.d = {**det.d, 'false_per_s': 0.0}
    got = []
    for k in range(1, 400):
        for d in det.poll():
            assert b.t - d.t == pytest.approx(CFG['sim']['detector']['latency_s'], abs=0.11)
            got.append(d)
        b.t = 0.1 * k
    assert 330 < len(got) < 398                                     # frames are missed, but not many at 6 m
    r = np.array([d.range for d in got])
    assert abs(np.median(r) - 6) < 0.7 and r.max() < 8.0            # never the one behind, nor the one hidden by the first
    wrong = np.mean([d.color not in (front.color, Color.UNKNOWN) for d in got])
    assert 0.005 < wrong < 0.25


def test_sail_is_unreadable_end_on():
    w = World(CFG, 1, 'delivery', 'core')
    v = next(o for o in w.objs if o.kind == Kind.VESSEL)
    w.objs = [v]
    v.x, v.y, b = 7.0, 0.0, boat()
    for psi, readable in ((math.pi / 2, True), (0.0, False)):
        v.psi = psi
        det = SimDetector({**CFG, 'sim': {**CFG['sim'], 'detector': {**CFG['sim']['detector'], 'false_per_s': 0}}}, w, b, np.random.default_rng(0))
        shapes = []
        for k in range(100):
            b.t = 0.1 * k
            shapes += [d.shape for d in det.poll()]
        assert (np.mean([s == v.shape for s in shapes]) > 0.8) if readable else all(s == Shape.NONE for s in shapes)


def test_pinger_gives_one_bearing_per_ping():
    w = World(CFG, 1, 'sprint', 'advanced')
    b = boat()
    p = SimPinger(CFG, w, b, np.random.default_rng(0))
    n = 0
    for k in range(200):
        b.t = 0.1 * k
        n += p.bearing()[0] is not None
    assert 18 <= n <= 20


def test_wilson_interval():
    assert wilson(95, 100) == pytest.approx((0.888, 0.978), abs=0.002)
    assert wilson(0, 0) == (0.0, 1.0) and wilson(100, 100)[1] == pytest.approx(1.0)
