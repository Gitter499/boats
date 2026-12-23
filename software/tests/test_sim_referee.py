"""The referee against scripted tracks whose correct verdict is known. No autonomy code is involved."""
import math

import numpy as np
import pytest

from helm.mission.config import load
from helm.types import Color, Kind, PayloadCommand, TaskId, Tier
from sim.referee import Referee, box_disc_gap, boxes_touch
from sim.world import World

CFG = load()


def drive(world, points, speed=1.0, payload=None, start_t=0.0, ref=None, heading=None):
    """Move a ghost boat along a polyline and let the referee watch."""
    ref = ref or Referee(CFG, world, np.random.default_rng(0))
    pts = np.asarray(points, float)
    dt = 0.05
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.dist(a, b) / speed / dt))
        psi = math.atan2(b[1] - a[1], b[0] - a[0]) if heading is None else heading
        for i in range(n):
            x, y = a + (b - a) * (i + 1) / n
            world.step(dt, (x, y, psi))
            ref.step(dt, x, y, psi, payload or PayloadCommand())
    return ref


def ring(x, y, r, direction, a0=0.0, turns=1.1, n=80):
    a = a0 + direction * np.linspace(0, turns * 2 * math.pi, n)
    return np.c_[x + r * np.cos(a), y + r * np.sin(a)]


def passage(seed=3, tier='core'):
    w = World(CFG, seed, 'safe_passage', tier, wind=0)
    return w, w.scenes[0].truth


def good_track(w, t, exit_=None):
    e, x = t['entry'], exit_ or t['exit']
    a = t['ref'][12]                                             # leave the ENTRY circle where the hidden safe path does
    ae = math.atan2(a[1] - e.y0, a[0] - e.x0)
    b = t['ref'][-13]
    ax = math.atan2(b[1] - x.y0, b[0] - x.x0)
    a0 = math.atan2(w.start[1] - e.y0, w.start[0] - e.x0)         # join the circle on the near side, not across the buoy
    turns = 1.05 + ((ae - a0 - 0.1 * math.pi) % (2 * math.pi)) / (2 * math.pi)
    return [w.start[:2], *ring(e.x0, e.y0, 1.7, +1, a0, turns), *t['ref'][14:-14], *ring(x.x0, x.y0, 1.7, -1, ax, 1.1)]


def test_safe_path_is_a_success():
    for seed in range(8):
        w, t = passage(seed)
        s = drive(w, good_track(w, t)).score()
        assert s.success, (seed, s.failures)


def test_wrong_circling_direction_fails():
    w, t = passage()
    e = t['entry']
    pts = [w.start[:2], *ring(e.x0, e.y0, 1.7, -1), *t['ref'][14:-14], *ring(t['exit'].x0, t['exit'].y0, 1.7, -1)]
    assert 'ENTRY not circled clockwise' in drive(w, pts).score().failures
    w, t = passage()
    pts = good_track(w, t)[:-80] + list(ring(t['exit'].x0, t['exit'].y0, 1.7, +1))
    assert 'EXIT not circled counterclockwise' in drive(w, pts).score().failures


def test_partial_circle_fails():
    w, t = passage()
    x = t['exit']
    pts = good_track(w, t)[:-80] + list(ring(x.x0, x.y0, 1.7, -1, turns=0.85))
    assert 'EXIT not circled counterclockwise' in drive(w, pts).score().failures


def with_wiggle(path, near, r=0.15):
    """The same track with a tiny loop (position wobble while turning on the spot) at its closest point to `near`."""
    path = np.asarray(path, float)
    i = int(np.hypot(path[:, 0] - near.x0, path[:, 1] - near.y0).argmin())
    x, y = path[i]
    out = [list(ring(x, y, r, d, a0, 1.0, 13)) for d, a0 in ((1, 0.0), (-1, 2.0))]
    return [*path[:i + 1], *out[0], *out[1], *path[i:]]


def with_backup(path, near, back=1.2):
    """The same track, but at its closest point to `near` the boat backs up along it and goes on again."""
    path = np.asarray(path, float)
    i = int(np.hypot(path[:, 0] - near.x0, path[:, 1] - near.y0).argmin())
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(path[:i + 1], axis=0).T))]
    way = [(np.interp(s[-1] - k, s, path[:i + 1, 0]), np.interp(s[-1] - k, s, path[:i + 1, 1])) for k in np.linspace(0, back, 7)]
    return [*path[:i + 1], *way, *way[::-1], *path[i:]]


@pytest.mark.parametrize('with_wiggle', (with_wiggle, with_backup))
@pytest.mark.parametrize('seed', range(4))
def test_stopping_beside_a_buoy_changes_no_verdict(seed, with_wiggle):
    w, t = passage(seed)
    marks = [o for o in w.scenes[0].objs if o.role == 'mark' and o.color in (Color.RED, Color.GREEN)]
    for m in marks[:3]:
        w, t = passage(seed)
        track = good_track(w, t)
        n0, n1 = len(track) - 80 - len(t['ref'][14:-14]), len(track) - 80
        s = drive(w, track[:n0] + with_wiggle(track[n0:n1], m) + track[n1:]).score()
        assert s.success, s.failures
        # detour around the far side of the same buoy, with the same wobble there: still wrong
        w, t = passage(seed)
        mid = np.asarray(track[n0:n1])
        i = int(np.hypot(mid[:, 0] - m.x0, mid[:, 1] - m.y0).argmin())
        away = np.array([m.x0, m.y0]) - mid[i]
        far = np.array([m.x0, m.y0]) + away / np.linalg.norm(away) * 0.9
        j0, j1 = max(i - 6, 0), min(i + 6, len(mid) - 1)
        side = with_wiggle([mid[j0], *np.linspace(mid[j0], far, 5)[1:], *np.linspace(far, mid[j1], 5)[1:]], m)
        s = drive(w, track[:n0] + list(mid[:j0]) + side + list(mid[j1:]) + track[n1:]).score()
        assert any('wrong side' in f for f in s.failures), (seed, m.color)


@pytest.mark.parametrize('seed', range(6))
def test_shortcut_past_a_buoy_on_the_wrong_side_fails(seed):
    """Move one coloured buoy to the other side of the same track."""
    w, t = passage(seed)
    m = next(o for o in w.scenes[0].objs if o.role == 'mark' and o.color in (Color.RED, Color.GREEN))
    i = int(np.hypot(t['ref'][:, 0] - m.x0, t['ref'][:, 1] - m.y0).argmin())
    p = t['ref'][i]
    m.x0, m.y0 = 2 * p[0] - m.x0, 2 * p[1] - m.y0
    s = drive(w, good_track(w, t)).score()
    assert any('wrong side' in f for f in s.failures), s.failures


def test_exit_that_moved_must_be_the_one_circled():
    w, t = passage(4, 'advanced')
    old = t['exit']
    s = drive(w, good_track(w, t)).score()                        # goes to the light that went dark
    assert t['exit'] is not old and not s.success
    w, t = passage(4, 'advanced')
    s = drive(w, good_track(w, t, t['spare'])).score()
    assert 'EXIT not circled counterclockwise' not in s.failures


def test_contact_geometry():
    assert box_disc_gap(0.0, 0.6, 0.8, 0.4, 0.18) == pytest.approx(0.02)
    assert box_disc_gap(1.0, 0.6, 0.8, 0.4, 0.2) == pytest.approx(math.hypot(0.2, 0.2) - 0.2)
    assert boxes_touch((0, 0, 0), (0.8, 0.4), (1.5, 0, math.pi / 2), (0.75, 0.3)) is False
    assert boxes_touch((0, 0, 0), (0.8, 0.4), (1.5, 0, 0), (0.75, 0.3))
    assert boxes_touch((0, 0, math.pi / 4), (0.8, 0.4), (0.85, 0.85, 0), (0.3, 0.3))      # reach along the diagonal: 0.8 + 0.3 * sqrt(2)
    assert not boxes_touch((0, 0, math.pi / 4), (0.8, 0.4), (0.9, 0.9, 0), (0.3, 0.3))


def test_touching_a_buoy_is_recorded_once_per_touch():
    w, t = passage()
    m = next(o for o in w.objs if o.role == 'mark')
    ref = drive(w, [(m.x0 - 3, m.y0), (m.x0 + 3, m.y0), (m.x0 - 3, m.y0)])
    assert sum(o is m for _, o in ref.contacts) == 2


def marina(seed, tier):
    w = World(CFG, seed, 'marina', tier, wind=0)
    t = w.scenes[0].truth
    f, half = t['frame'], CFG['design']['hull']['loa'] / 2
    b = (t['slip'] - 2) * 2.032
    return w, t, f, b, -half - 0.2


def stay(w, ref, p, psi, seconds, pay=None):
    for _ in range(int(seconds / 0.05)):
        w.step(0.05, (*p, psi)); ref.step(0.05, *p, psi, pay or PayloadCommand())


def test_docking():
    w, t, f, b, deep = marina(1, 'core')
    ref = drive(w, [f(-7, b), f(deep, b)], 0.4, heading=f.psi)
    assert 'not docked in the GREEN slip' in ref.score().failures       # arriving is not staying
    stay(w, ref, f(deep, b), f.psi, 6)
    assert ref.score().success
    w, t, f, b, deep = marina(1, 'core')
    ref = drive(w, [f(-7, b), f(deep, b + 0.5)], 0.4, heading=f.psi)
    stay(w, ref, f(deep, b + 0.5), f.psi, 6)
    assert not ref.score().success and ref.score().contacts > 0          # rubbed along a finger
    w, t, f, b, deep = marina(1, 'core')
    other = b + 2.032 if t['slip'] < 3 else b - 2.032
    for o in [o for o in w.objs if o.kind == Kind.VESSEL]:
        w.objs.remove(o)
    ref = drive(w, [f(-7, other), f(deep, other)], 0.4, heading=f.psi)
    stay(w, ref, f(deep, other), f.psi, 6)
    assert 'docked in a RED slip' in ref.score().failures


def test_fire_needs_three_steady_seconds_after_docking():
    w, t, f, b, deep = marina(2, 'advanced')
    p = f(deep, b)
    nose = CFG['design']['payload']['nozzle_x']
    nx, ny = p[0] + nose * math.cos(f.psi), p[1] + nose * math.sin(f.psi)
    pan = math.atan2(t['fire'].y - ny, t['fire'].x - nx) - f.psi
    pan = (pan + math.pi) % (2 * math.pi) - math.pi
    hit = PayloadCommand(pump=True, nozzle_pan=pan)
    ref = Referee(CFG, w, np.random.default_rng(0))
    stay(w, ref, p, f.psi, 2.5)
    stay(w, ref, p, f.psi, 1.5, hit)                              # too early: not docked yet
    stay(w, ref, p, f.psi, 3)
    assert 'fire not put out' in ref.score().failures
    for _ in range(4):                                            # bursts are not a steady stream
        stay(w, ref, p, f.psi, 1.5, hit); stay(w, ref, p, f.psi, 1.0)
    assert 'fire not put out' in ref.score().failures
    stay(w, ref, p, f.psi, 5, PayloadCommand(pump=True, nozzle_pan=pan + 0.7))
    assert 'fire not put out' in ref.score().failures             # a miss is a miss
    stay(w, ref, p, f.psi, 5, hit)
    assert ref.score().success


def test_water_and_ball_on_vessels():
    w = World(CFG, 5, 'delivery', 'core', wind=0)
    v = next(o for o in w.objs if o.role == 'assigned')
    o = next(o for o in w.objs if o.role == 'other')
    v.moored = o.moored = False
    half = CFG['design']['hull']['loa'] / 2

    def beside(k, gap, off=0.0):
        a = k.psi + math.pi / 2 + off
        return (k.x + (half + gap) * math.cos(a), k.y + (half + gap) * math.sin(a)), a + math.pi

    ref = Referee(CFG, w, np.random.default_rng(0))
    p, psi = beside(v, 1.7)
    stay(w, ref, p, psi, 4.5, PayloadCommand(pump=True))
    assert ref.water[id(v)][3] is not None and ref.score().success
    stay(w, ref, *beside(v, 4.5), 1.0)
    q, psi = beside(v, 4.5)
    ref2 = Referee(CFG, w, np.random.default_rng(0))
    stay(w, ref2, q, psi, 5, PayloadCommand(pump=True))
    assert id(v) not in ref2.water                                # out of range
    q, psi = beside(v, 1.7, off=1.45)
    stay(w, ref2, q, psi, 5, PayloadCommand(pump=True))
    assert not ref2.score().success                               # sail is edge-on
    q, psi = beside(o, 1.7)
    stay(w, ref, q, psi, 4, PayloadCommand(pump=True))
    assert 'watered a vessel that was not assigned' in ref.score().failures


def test_ball_ramp():
    """One ball per opening of the gate. It lands on the deck only from a hand's breadth away, and on the port side of our bow."""
    w = World(CFG, 5, 'delivery', 'core', wind=0)
    v = next(o for o in w.objs if o.kind == Kind.VESSEL)
    v.moored, r = False, CFG['ball_ramp']
    a, half = v.psi + math.pi / 2, CFG['design']['hull']['loa'] / 2

    def drops(gap, along=0.0, n=60):
        """Bow `gap` from the side of the vessel, our centre line `along` to the right of its middle -> share of balls on deck"""
        d, hit = half + v.rect[1] / 2 + gap, 0
        p = v.x + d * math.cos(a) + along * math.sin(a), v.y + d * math.sin(a) - along * math.cos(a)
        for i in range(n):
            ref = Referee(CFG, w, np.random.default_rng(i))
            stay(w, ref, p, a + math.pi, r['gate_s'] / 2, PayloadCommand(drop_ball=True))
            assert not ref.balls                                  # still rolling
            stay(w, ref, p, a + math.pi, r['gate_s'], PayloadCommand(drop_ball=True))
            assert len(ref.balls) == 1 and not ref.contacts
            hit += ref.balls[0][1] is v
        return hit / n

    assert drops(0.10) > 0.9 and drops(0.35) == 0.0
    end = v.rect[0] / 2
    assert drops(0.10, along=end + 0.02) > 0.6 and drops(0.10, along=-end - 0.02) == 0.0     # the ramp is beside our centre line


def test_sprint_and_rally():
    w = World(CFG, 2, 'sprint', 'advanced', wind=0)
    t = w.scenes[0].truth
    s, g, e = t['start'], t['target'], t['end']
    f, (A, B) = t['frame'], t['area']
    ea, eb = f.inv(e.x0, e.y0)
    past = f(ea * (1 + 9 / math.hypot(ea, eb)), eb * (1 + 9 / math.hypot(ea, eb)))
    a0 = math.atan2(s.y0 - g.y0, s.x0 - g.x0)
    loop = [w.start[:2], (s.x0 + 1, s.y0), *ring(g.x0, g.y0, 1.8, 1, a0, 0.95)]
    r = drive(w, [*loop, (e.x0 + 0.9, e.y0 + 0.9), past]).score()
    assert not [x for x in r.failures if 'contact' not in x], r.failures
    r = drive(World(CFG, 2, 'sprint', 'advanced', wind=0), [*loop, f(-3 * ea, -3 * eb)]).score()
    assert 'exited away from the END buoy' in r.failures
    r = drive(World(CFG, 2, 'sprint', 'advanced', wind=0), [w.start[:2], (s.x0 + 1, s.y0),      # turns back short of the target
                                                                              (g.x0 + 2 * math.cos(a0), g.y0 + 2 * math.sin(a0)), (e.x0 + 1, e.y0), past]).score()
    assert 'target not looped' in r.failures

    w = World(CFG, 2, 'dynamic_response', 'core', wind=0)
    p, k = w.scenes[0].truth['point'], w.scenes[0].taskings[0]
    ref = Referee(CFG, w, np.random.default_rng(0))
    stay(w, ref, p, 0.0, k.t - 1)
    assert not ref.score().success                                # being there before the order does not count
    stay(w, ref, p, 0.0, 7)
    assert 'rally point not held' not in ref.score().failures


def test_leaving_the_course_fails():
    w, _ = passage()
    ref = drive(w, [w.start[:2], (w.bounds[1] + 1, w.start[1])])
    assert any('left the course' in f for f in ref.score().failures)
