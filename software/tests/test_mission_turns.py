"""Bookkeeping of which side every buoy was passed on, under GNSS drift, dropped landmarks and long detours."""
import math

import pytest

from helm.mission.config import load
from helm.mission.skills import Turns
from helm.types import Color, Context, Kind, Landmark, NavState

CFG = load()


def run(track, drift=lambda k: (0.0, 0.0), ids=lambda k: 7, seen=lambda k: True, buoy=(10.0, 1.5)):
    """Sail `track` (true positions) past one buoy; the boat and its map live in a frame that drifts."""
    turns, t = Turns(), 0
    for k, (x, y) in enumerate(track):
        ex, ey = drift(k)
        lm = [Landmark(ids(k), Kind.BEACON, buoy[0] + ex, buoy[1] + ey, 0.1, Color.RED, hits=20, t_last=0.1 * k)] if seen(k) else []
        turns.update(Context(0.1 * k, 0.1, NavState(0.1 * k, x + ex, y + ey, 0.0), lm, CFG, print))
        last = lm[0] if lm else None
    return math.degrees(turns.of(last))


def line(*pts, step=0.2):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    return out + [pts[-1]]


# past the buoy at 1.5 m with the buoy to starboard, a long way out to the east and back, then on
ROUTE = line((0, 0), (20, 0), (30, 40), (22, 0), (24, 0))


def test_pass_to_starboard_is_clockwise():
    assert 150 < run(line((0, 0), (20, 0))) < 180


def test_drift_during_a_detour_does_not_change_the_side():
    still = run(ROUTE)
    assert abs(still) > 90
    for ex, ey in ((0.0, -3.0), (3.0, 3.0), (-2.0, -2.5)):         # more than the 1.5 m at which the buoy was passed
        assert run(ROUTE, lambda k: (ex * k / len(ROUTE), ey * k / len(ROUTE))) == pytest.approx(still, abs=3)


def test_buoy_found_again_under_a_new_id():
    gone = (len(line((0, 0), (20, 0))) + 40, len(ROUTE) - 40)
    total = run(ROUTE, ids=lambda k: 7 if k < gone[0] else 12, seen=lambda k: not gone[0] < k < gone[1])
    assert total == pytest.approx(run(ROUTE), abs=3)


def test_buoy_first_seen_after_it_was_passed():
    track = line((0, 0), (20, 0))
    assert run(track, seen=lambda k: k > 0.8 * len(track)) == pytest.approx(run(track), abs=3)


def test_range_sees_a_loop_that_the_net_turn_hides():
    """Half way round one way, back, and on to the far side the other way: the net turn is small, the sweep is not."""
    turns = Turns()
    b = [Landmark(1, Kind.BUOY, 0.0, 0.0, 0.1, Color.GREEN, hits=20)]
    for k, deg in enumerate([*range(0, 160, 5), *range(160, -150, -5)]):
        a = math.radians(deg)
        turns.update(Context(0.1 * k, 0.1, NavState(0.1 * k, 3 * math.cos(a), 3 * math.sin(a), 0.0), b, CFG, print))
    net, low, high = (math.degrees(q) for q in turns.range(b[0]))
    assert abs(net) < 150 and high - low == pytest.approx(305, abs=6)
