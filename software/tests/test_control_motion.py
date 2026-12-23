"""Allocation, velocity/DP loops, circling and path following, on the simulated hull with parameter errors, noise and wind."""
import math

import numpy as np
import pytest
from scipy.optimize import linprog

from helm.control import Allocator, MotionController, PathFollower
from helm.mission.config import load
from helm.types import Command
from sim.vehicle import SimVehicle

CFG = load()


def fraction(al, base, step):
    """Largest s in [0,1] with B f = base + s*step feasible, by an independent LP."""
    n = 4
    a = np.c_[al.B, -np.asarray(step)]
    r = linprog(np.r_[np.zeros(n), -1], A_eq=a, b_eq=base, bounds=[(al.t_min, al.t_max)] * n + [(0, 1)])
    return r.x[-1] if r.success else 0.0


def test_allocation_is_lexicographic_and_exact():
    al, rng = Allocator(CFG['design']), np.random.default_rng(1)
    for _ in range(200):
        c = rng.uniform(-1, 1, 3) * rng.choice([0.3, 1.0])
        f = np.array(al.thrusts(Command(*c)))
        assert f.max() <= al.t_max + 1e-9 and f.min() >= al.t_min - 1e-9
        want = c * al.scale
        base = np.zeros(3)
        for axis in (2, 1, 0):                                    # yaw first, surge last
            step = np.zeros(3); step[axis] = want[axis]
            base = base + fraction(al, base, step) * step
        assert np.allclose(al.B @ f, base, atol=1e-5), (c, al.B @ f, base)


def run(ctrl, seconds, wind=(0.0, 0.0), seed=1, gust=0.2, hydro=1.0):
    rng = np.random.default_rng(seed)
    v, m, out, g = SimVehicle(CFG, (0, 0, 0), rng, hydro=hydro), MotionController(CFG), [], 0.0
    w = math.hypot(*wind)
    for _ in range(int(seconds * 10)):
        s = v.state()
        s.u += rng.normal(0, 0.03); s.v += rng.normal(0, 0.03); s.r += rng.normal(0, 0.01); s.psi += rng.normal(0, 0.008)
        v.command(ctrl(m, s, 0.1))
        for _ in range(5):
            g += -g * 0.02 / 3 + gust * math.sqrt(2 * 0.02 / 3) * rng.normal()
            v.step(0.02, (wind[0] * (1 + g), wind[1] * (1 + g)) if w else wind)
        out.append((v.t, v.x, v.y, v.psi, v.u, v.v, v.r))
    return np.array(out)


@pytest.mark.parametrize('hydro', [0.7, 1.0, 1.3])
@pytest.mark.parametrize('wind', [(0, 0), (6, 0), (0, 6), (-6, 6)])
def test_station_keeping(wind, hydro):
    o = run(lambda m, s, dt: m.hold(s, 1.5, -1.0, 0.6, dt), 60, wind, hydro=hydro)[300:]
    d = np.hypot(o[:, 1] - 1.5, o[:, 2] + 1.0)
    assert math.sqrt((d ** 2).mean()) < 0.12 and d.max() < 0.35
    assert np.degrees(np.abs(o[:, 3] - 0.6)).max() < 4


def test_observer_finds_the_wind_force():
    m = MotionController(CFG)
    v = SimVehicle(CFG, (0, 0, 0.8))
    for _ in range(300):
        v.command(m.hold(v.state(), 0, 0, 0.8, 0.1))
        for _ in range(5):
            v.step(0.02, (0, 6))
    d = CFG['design']['windage']
    lo, hi = (0.5 * 1.225 * d['cd'] * a * 36 for a in (0.6 * d['front_area'], 1.1 * d['side_area']))
    assert lo < m.dist[1] < hi and abs(m.dist[0]) < 0.45 * m.dist[1]      # eastward, a little north because the hull is oblique


@pytest.mark.parametrize('direction', [1, -1])
@pytest.mark.parametrize('radius', [1.3, 2.0])
def test_circle(radius, direction):
    o = run(lambda m, s, dt: m.circle(s, 0, 3, radius, direction, 0.9, dt), 50, (0, 6))[150:]
    rho = np.hypot(o[:, 1], o[:, 2] - 3)
    assert abs(rho - radius).max() < 0.25
    turned = np.unwrap(np.arctan2(o[:, 2] - 3, o[:, 1]))
    assert (turned[-1] - turned[0]) * direction > 2 * math.pi             # clockwise is positive: x north, y east


def test_path_following():
    f = PathFollower([(0, 0), (8, 0), (8, 8), (16, 8)], CFG, 1.2)
    cross = []

    def ctrl(m, s, dt):
        c = f.step(s, m, dt)
        cross.append(f.cross)
        return c

    o = run(ctrl, 45, (4, -4))
    assert math.hypot(o[-1, 1] - 16, o[-1, 2] - 8) < 0.8 and max(map(abs, cross)) < 0.4
