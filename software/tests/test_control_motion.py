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
    m, psi = MotionController(CFG), 0.8
    v = SimVehicle(CFG, (0, 0, psi))
    for _ in range(300):
        v.command(m.hold(v.state(), 0, 0, psi, 0.1))
        for _ in range(5):
            v.step(0.02, (0, 6))
    # east wind component along and across the hull, on the area it meets there
    d, c, s = CFG['design']['windage'], math.cos(psi), math.sin(psi)
    fx, fy = (0.5 * 1.225 * d['cd'] * a * 6 * w for a, w in ((d['front_area'], 6 * s), (d['side_area'], 6 * c)))
    force = np.array([c * fx - s * fy, s * fx + c * fy])
    assert np.hypot(*(np.array(m.dist[:2]) - force)) < 0.15 * np.hypot(*force)


@pytest.mark.parametrize('off', [0.0, 0.1, 0.4])
@pytest.mark.parametrize('speed', [1.0, 2.0])
def test_guard_keeps_the_hull_off_a_buoy_at_speed(speed, off):
    """Told to run straight over a buoy, the boat may stop or slip past, but must not touch it."""
    m = MotionController(CFG)
    v = SimVehicle(CFG, (0, 0, 0))
    m.obstacles = [(9.0, off, 0.2)]
    hl, hb = CFG['design']['hull']['loa'] / 2, CFG['design']['hull']['overall_beam'] / 2
    gap = 9.0
    for _ in range(200):
        v.command(m.move(v.state(), speed, 0.0, 0.0, 0.1))
        for _ in range(5):
            v.step(0.02, (3, 0))
            c, s = math.cos(v.psi), math.sin(v.psi)
            dx, dy = 9.0 - v.x, off - v.y
            bx, by = c * dx + s * dy, -s * dx + c * dy
            gap = min(gap, math.hypot(max(abs(bx) - hl, 0.0), max(abs(by) - hb, 0.0)) - 0.2)
    assert gap > 0.03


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
