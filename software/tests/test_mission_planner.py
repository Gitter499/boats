"""The side-passing planner: the primer's own drawing, random fields, and re-planning in mid-field."""
import math

import numpy as np
import pytest

from helm.mission.config import load
from helm.mission.planner import FREE, PORT, STARBOARD, Disc, Planner, sweep
from helm.types import Color
from sim.world import World

CFG = load()
P = Planner(CFG)
BEAM = CFG['design']['hull']['overall_beam']


def side_ok(path, d):
    """Independent check: signed angle swept as seen from the buoy, by complex numbers rather than the planner's own code."""
    z = (path[:, 0] - d.x) + 1j * (path[:, 1] - d.y)
    total = np.angle(z[1:] / z[:-1]).sum()                        # x north, y east: positive = clockwise = buoy to starboard
    return abs(total) < math.radians(60) or 0 < total * d.side < 2 * math.pi


def test_primer_diagram():
    """RoboBoat 2027 primer, Task 1 figure: buoy pixels typed in from the page. The planner must find the dashed path:
    left of the first black buoy, over the top of the first red, below the middle green, up its right side."""
    px = lambda x, y: (-(y - 375) / 15, (x - 630) / 15)
    green, red = [(655, 240), (716, 283)], [(630, 285), (787, 290), (764, 330)]
    black = [(637, 330), (703, 350), (768, 243), (629, 375), (715, 200)]
    discs = [Disc(*px(*p), 0.2, PORT) for p in green] + [Disc(*px(*p), 0.2, STARBOARD) for p in red] + [Disc(*px(*p)) for p in black]
    ex, ey = px(715, 200)
    plan = P.plan((-0.5, -2.0), (ex - 0.3, ey + 1.8), discs)
    assert plan.wrong == 0 and all(side_ok(plan.path, d) for d in discs if d.side)
    for x, y in ((605, 300), (640, 262), (735, 303), (752, 240)):   # points read off the dashed line
        assert np.hypot(*(plan.path - px(x, y)).T).min() < 1.0
    assert plan.clearance > BEAM / 2 + 0.3


def field(seed, tier='core'):
    w = World(CFG, seed, 'safe_passage', tier)
    t = w.scenes[0].truth
    discs = [Disc(o.x0, o.y0, o.r, {Color.RED: STARBOARD, Color.GREEN: PORT}.get(o.color, FREE)) for o in w.objs]
    return w, t, discs


@pytest.mark.parametrize('seed', range(60))
def test_random_fields(seed):
    w, t, discs = field(seed)
    a, b = t['ref'][12], t['ref'][-12]
    fence = tuple(w.bounds)
    plan = P.plan(a, b, discs, fence)
    assert plan.wrong == 0 and all(side_ok(plan.path, d) for d in discs if d.side)
    assert plan.clearance > BEAM / 2 + 0.05
    # halfway along, one buoy ahead changes from red to green or back: still solvable, history counted
    i = len(plan.path) // 2
    ahead = [d for d in discs if d.side and math.hypot(d.x - plan.path[i, 0], d.y - plan.path[i, 1]) > 3.0]
    if ahead:
        ahead[seed % len(ahead)].side *= -1
        for d in discs:
            d.turned = sweep(plan.path[:i + 1], d.x, d.y)
        again = P.plan(plan.path[i], b, discs, fence)
        assert again is not None and again.clearance > BEAM / 2
        if again.wrong == 0:
            whole = np.vstack([plan.path[:i + 1], again.path])
            assert all(side_ok(whole, d) for d in discs if d.side)


def test_impossible_rules_give_the_least_bad_route():
    """A buoy already passed on the wrong side cannot be put right by a sane detour: report it, do not freeze."""
    discs = [Disc(5, 1.5, 0.2, PORT, turned=sweep(np.array([(0.0, 0.0), (10.0, 0.0)]), 5, 1.5))]
    c = {**CFG, 'planner': {**CFG['planner'], 'wrong_side_cost': 3.0}}
    plan = Planner(c).plan((10, 0), (20, 0), discs)
    assert plan.wrong == 1 and plan.length < 12


def test_gap_too_narrow_is_not_used():
    wall = [Disc(5, y, 0.3) for y in np.arange(-4, 4.1, 1.0)]
    plan = P.plan((0, 0), (10, 0), wall)
    assert abs(plan.path[:, 1]).max() > 4.5


def test_no_obstacles_is_a_straight_line():
    plan = P.plan((0, 0), (10, 5), [])
    assert plan.length == pytest.approx(math.hypot(10, 5), rel=0.02)
