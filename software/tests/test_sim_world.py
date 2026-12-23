"""The course generator and the sensor models do what their comments say. Success rates mean nothing if these are off."""
import json
import math
from types import SimpleNamespace

import numpy as np
import pytest

from helm.mission.config import ROOT, load
from helm.types import Color, Kind, Light, Shape, TaskId, Tier
from sim.montecarlo import CASES, wilson
from sim.sensors import SimDetector, SimNav, SimPinger
from sim.world import Obj, World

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
    det.d = {**det.d, 'false_per_s': 0.0, 'double': 0.0}
    got = []
    for k in range(1, 400):
        for d in det.poll():
            assert b.t - d.t == pytest.approx(CFG['sim']['detector']['latency_s'], abs=0.11)
            got.append(d)
        b.t = 0.1 * k
    r = np.array([d.range for d in got])
    assert abs(np.median(r) - 6) < 0.7 and r.max() < 8.0            # never the one behind, nor the one hidden by the first
    wrong = np.mean([d.color not in (front.color, Color.UNKNOWN) for d in got])
    assert 0.005 < wrong < 0.25


def test_vessel_is_seen_from_the_side_but_not_end_on_nor_under_the_bow():
    w = World(CFG, 1, 'delivery', 'core')
    v = next(o for o in w.objs if o.kind == Kind.VESSEL)
    w.objs, b = [v], boat()
    quiet = {**CFG, 'sim': {**CFG['sim'], 'detector': {**CFG['sim']['detector'], 'false_per_s': 0, 'double': 0}}}

    def look(x, psi):
        v.x, v.y, v.psi = x, 0.0, psi
        det, shapes = SimDetector(quiet, w, b, np.random.default_rng(0)), []
        for k in range(100):
            b.t = 0.1 * k
            shapes += [d.shape for d in det.poll()]
        return shapes

    assert np.mean([s == v.shape for s in look(7.0, math.pi / 2)]) > 0.8
    assert look(7.0, 0.0) == [] == look(CFG['camera']['mount_x'] + 1.0, math.pi / 2)


def test_simulated_detector_is_no_better_than_the_real_one():
    """Same misses and range errors by distance as measured on rendered scenes (python -m helm.perception.evaluate --write)."""
    real = json.loads((ROOT / 'helm/perception/results/detector.json').read_text())['summary']
    w = World(CFG, 1, 'delivery', 'core')
    for kind in (Kind.BUOY, Kind.BEACON, Kind.VESSEL):
        err = {}
        for seed in range(60):
            rng = np.random.default_rng(seed)
            w.objs = [Obj(kind, 0.0, 0.0, color=Color.RED, light=Light.STEADY, height=0.5)]
            w.objs[0].psi, b = math.pi / 2, boat()
            det = SimDetector(CFG, w, b, rng)
            for k in range(240):                                 # 1.2 s at every distance: misses come in runs
                if k % 12 == 0:
                    w.objs[0].x = R = rng.uniform(2, 16)
                got = [d for d in det._frame(b.t) if d.kind == kind and abs(d.bearing) < 0.05 and abs(d.range - R) < 0.5 * R]
                err.setdefault(next(i for i, z in enumerate((4, 7, 10, 13, 16)) if R <= z), []).append(got[0].range / R - 1 if got else None)
                b.t += 0.1
        for i, row in enumerate(real['by_range'].values()):
            e, m = err[i], row[kind.value]
            if m['n'] < 15:
                continue
            seen = [q for q in e if q is not None]
            assert len(seen) / len(e) < m['recall'] + 0.03, (kind, i)
            assert np.sqrt(np.mean(np.square(seen))) > 0.8 * m['range_rel_rms'], (kind, i)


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
