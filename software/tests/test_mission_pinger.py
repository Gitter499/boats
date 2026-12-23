"""Pinger localisation from ambiguous bearings, and the interfaces between the loop and the real sensor modules."""
import inspect
import math

import numpy as np
import pytest

from helm.mission.config import load
from helm.mission.pinger import PingerMap
from helm.mission.skills import Point
from helm.types import Context, NavState

CFG = load()
O = Point(0, 0)


def ping(m, x, y, psi, src, rng, sigma=0.12):
    s = math.sin(math.atan2(src.y - y, src.x - x) - psi) + rng.normal(0, sigma)
    b = math.asin(max(-1, min(1, s)))                              # what a side-by-side pair reports: always the forward solution
    m.add(Context(0.0, 0.1, NavState(0.0, x, y, psi), [], CFG, print, pinger_bearing=b))


def test_a_pinger_astern_is_not_mistaken_for_its_mirror_image_once_the_boat_turns():
    rng = np.random.default_rng(1)
    right, mirror = Point(-8.0, 5.0), Point(8.0, 5.0)              # boat at the origin heading north
    m = PingerMap()
    for _ in range(12):
        ping(m, 0, 0, 0.0, right, rng)
    assert m.pick(m.fixed([mirror, right], O), 20)[1] is None      # truly undecidable, and it says so
    for k in range(6):
        ping(m, 0, 0, 0.15 * (k + 1), right, rng)
    assert m.pick(m.fixed([mirror, right], O), 20) == (1, 1)


def test_choice_among_three_floats_survives_outliers():
    wrong = 0
    for seed in range(60):
        rng = np.random.default_rng(seed)
        floats = [Point(8, -5), Point(2, 8), Point(-7, -6)]
        src, m = floats[seed % 3], PingerMap()
        for k in range(12):                                        # driving across the field
            x, y, psi = -8 + 1.2 * k, 1.0, 0.1 * math.sin(k)
            if rng.random() < 0.08:
                m.add(Context(0.0, 0.1, NavState(0.0, x, y, psi), [], CFG, print, pinger_bearing=float(rng.uniform(-1.5, 1.5))))
            else:
                ping(m, x, y, psi, src, rng)
        i = m.pick(m.fixed(floats, O), 20)[1]
        wrong += i is not None and i != seed % 3
    assert wrong <= 1


def test_loop_reads_what_the_real_modules_provide():
    """The loop finds a dead camera through last_frame_t, so both real detectors and the simulated one must have it."""
    from helm.perception.detector import CameraDetector
    from helm.perception import worker
    from sim.sensors import SimDetector
    for c in (CameraDetector, worker.DetectorProcess, SimDetector):
        assert 'last_frame_t' in inspect.getsource(c), c
    from helm.acoustics.pinger import Ping
    assert {'bearing', 'snr_db'} <= set(Ping.__dataclass_fields__)


def test_start_is_found_although_the_pinger_hops_to_end_when_the_boat_gets_there():
    """The boat drives past START without knowing it, the pinger jumps to END, and most pings come from there."""
    wrong = undecided = 0
    for seed in range(40):
        rng = np.random.default_rng(seed)
        floats = [Point(0, 2.0), Point(9, -7), Point(16, 6)]       # START is passed at 2 m; the third is a decoy
        m, src = PingerMap(), floats[0]
        for k in range(25):
            x = -9 + 0.9 * k
            if math.hypot(x - floats[0].x, floats[0].y) < 3:
                src = floats[1]
            ping(m, x, 0.0, 0.15 * math.sin(k), src, rng)
        i = m.pick(m.hop(floats, O, 3.0), 20)[1]
        undecided += i is None
        wrong += i not in (None, 0)
        # the same with END not seen by the camera yet
        wrong += m.pick(m.hop([floats[0], floats[2]], O, 3.0), 20)[1] not in (None, 0)
    assert wrong == 0 and undecided <= 2


def test_a_start_mapped_just_out_of_reach_may_still_have_made_the_pinger_hop():
    """The boat passes 2.7 m from START, on its map 3.4 m. Later pings must not turn END into START."""
    found = 0
    for seed in range(40):
        rng = np.random.default_rng(seed)
        real, end = Point(0, 2.7), Point(14, -5)
        m, src = PingerMap(), real
        for k in range(30):
            x = -9 + 0.6 * k
            if math.hypot(x, 2.7) < 3:
                src = end
            ping(m, x, 0.0, 0.3 * math.sin(k), src, rng)
        found += m.pick(m.hop([Point(0, 3.4), end], O, 3.0), 20)[1] == 0
    assert found == 40


def test_a_float_that_is_not_on_the_map_is_missed():
    rng = np.random.default_rng(3)
    m = PingerMap()
    for k in range(14):
        ping(m, -9 + 0.9 * k, 0.0, 0.3 * math.sin(k), Point(5, 7), rng)
    seen = [Point(9, -7), Point(-6, -8)]
    for judge in (lambda c: m.hop(c, O, 3.0), lambda c: m.fixed(c, O)):
        assert m.pick(judge(seen), 20)[0] is None
        assert m.pick(judge(seen + [Point(5, 7)]), 20) == (2, 2)
