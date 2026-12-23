"""PEP course geometry and configuration files. No simulator needed."""
import math, re
from pathlib import Path
import numpy as np
import pytest
from pep.analyze import course_frame, course_from_points, course_metrics
from pep.mission import Course, from_config, ll, ne, qualifying, write_waypoints

AP = Path(__file__).resolve().parents[1] / 'ardupilot'
A = (36.8585, -76.3480)


def course(brg=30.0, **kw): b = math.radians(brg); return Course(A, ll(A, 402.336 * math.cos(b), 402.336 * math.sin(b)), **kw)


@pytest.mark.parametrize('brg', (0, 77, 190, 301))
@pytest.mark.parametrize('turn', ('left', 'right'))
def test_lanes_leave_the_marks_on_the_same_side(brg, turn):
    c = course(brg, turn=turn, radius=12, overrun=5)
    P = [ne(c.a, (q['lat'], q['lon'])) for q in c.items()[1:]]
    assert len(P) == 16                                                         # start, 7 x (turn, exit), finish
    for a, b in list(zip(P, P[1:]))[::2]:                                       # the eight straights
        d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d)
        assert L >= 402
        mark = c.ne(c.length / 2, 0); off = (d[0] * (mark[1] - a[1]) - d[1] * (mark[0] - a[0])) / L    # + = mark line to starboard
        assert off == pytest.approx(-12 if turn == 'left' else 12, abs=.02)


def test_distance_and_count():
    c = course(radius=12); assert c.n_legs == 8 and c.distance() == pytest.approx(8 * 402.336 + 7 * math.pi * 12, abs=.5)


def test_every_point_is_inside_the_fence():
    for name in ('safe', 'fast', 'qualify'):
        c = from_config(name); F = [c_frame(c, q) for q in c.fence()]
        s0, s1, o0, o1 = min(p[0] for p in F), max(p[0] for p in F), min(p[1] for p in F), max(p[1] for p in F)
        for q in [dict(zip(('lat', 'lon'), c.start_pose()))] + c.items():
            s, o = c_frame(c, q); assert s0 + 9 < s < s1 - 9 and o0 + 9 < o < o1 - 9


def c_frame(c, q): return course_frame(c, *ne(c.a, (q['lat'], q['lon'])))


def test_course_is_recovered_from_its_own_mission():
    for c in (course(200, turn='right', radius=14, overrun=6), course(10, radius=12)):
        g = course_from_points([(q['lat'], q['lon']) for q in c.items()[1:]], c)
        assert g.n_legs == 8 and g.sgn == c.sgn and g.radius == pytest.approx(c.radius, abs=.05) and g.length == pytest.approx(c.length, abs=.1)
        assert math.hypot(*ne(c.a, g.a)) < .1


def test_metrics_on_a_perfect_track():
    c, v = course(radius=12), 10.0; S, O = [], []
    for leg in range(8):
        d = 1 if leg % 2 == 0 else -1; x = np.arange(0, c.length, 1.0); S += list(x if d > 0 else c.length - x); O += [-c.sgn * d * 12] * len(x)
        a = np.arange(0, math.pi, 1 / 12)
        S += list((c.length if d > 0 else 0) + d * 12 * np.sin(a)); O += list(-c.sgn * d * 12 * np.cos(a))
    S, O = np.array(S), np.array(O); m = course_metrics(c, np.arange(len(S)) / v, S, O, np.full(len(S), v))
    assert m['finished'] and m['half_miles'] == 4 and m['time_s'] == pytest.approx(c.distance() / v, abs=1.5)
    assert m['xt_max_m'] < .01 and m['overshoot_max_m'] == pytest.approx(12, abs=.1) and m['mark_clearance_min_m'] == pytest.approx(12, abs=.1)


def test_waypoint_file_format(tmp_path):
    f = tmp_path / 'x.waypoints'; write_waypoints(course().items(), f); L = f.read_text().splitlines()
    assert L[0] == 'QGC WPL 110' and all(len(r.split('\t')) == 12 for r in L[1:]) and [int(r.split('\t')[0]) for r in L[1:]] == list(range(17))


@pytest.mark.parametrize('name', ('pep.param', 'pep_fast.param', 'roboboat.param', 'sitl.param'))
def test_parameter_files_are_well_formed(name):
    seen = set()
    for l in (AP / name).read_text().splitlines():
        l = l.split('#')[0].strip()
        if not l: continue
        assert re.fullmatch(r'[A-Z][A-Z0-9_]{1,15}\s+-?\d+(\.\d+)?', l), l
        k = l.split()[0]; assert k not in seen, f'{k} set twice'; seen.add(k)


def test_kill_channel_defaults_to_open():
    from ardupilot.sitl import read_params
    p = read_params(AP / 'pep.param')
    assert p['SERVO9_FUNCTION'] == 94 and p['SERVO9_TRIM'] == p['SERVO9_MIN'] == 1000 and p['ATC_BRAKE'] == 0 and p['ARMING_SKIPCHK'] == 0


def test_simulated_kill_board_uses_the_firmware_numbers():
    import re
    from ardupilot.json_bridge import REPO, Boat
    h = (REPO / 'firmware/estop/include/kill_logic.h').read_text()
    n = {k: int(re.search(rf'{k} = (\d+)', h)[1]) for k in ('link_timeout_ms', 'ap_alive_ms', 'ap_step_us')}
    assert (n['link_timeout_ms'], n['ap_alive_ms'], n['ap_step_us']) == (round(1000 * Boat.LINK_TIMEOUT), round(1000 * Boat.AP_ALIVE), Boat.AP_STEP)


def test_kill_board_model_latches_on_a_still_pulse():
    """Like firmware/estop/include/kill_logic.h: permission lost once it has been there needs a person at the reset button."""
    from ardupilot.json_bridge import Env, PepBoat
    b, dt, pwm = PepBoat(Env()), 1 / 400, [1500] * 16
    def go(t, us):
        for i in range(int(t / dt)): pwm[8] = us(i * dt); b.step(dt, pwm)
        return b.contactor
    alive = lambda t: 1950 + 50 * (int(t / .05) % 2)
    b.contactor = False
    assert go(2, alive) and go(5, alive)
    assert go(.35, lambda t: 2000) and not go(.25, lambda t: 2000)      # still for 0.4 s + 0.06 s filter + 0.05 s release
    assert not go(5, alive), 'must stay open when the pulse comes back'
    b.reset(); assert not go(1.4, alive) and go(.5, alive)              # precharge again
    assert not go(.15, lambda t: 1000 + 50 * (int(t / .05) % 2)) and not go(5, alive)       # moving but too short


def test_wind_table_rule():
    """A wind passes only if every angle does, and all weaker winds of the grid as well."""
    from pep.crosswind import WIND, max_wind
    ok = dict(at_limit=10, off_lane=1, capsized=0); C = {(w, a): dict(ok) for w in WIND for a in (50, 90)}
    assert max_wind(C) == WIND[-1]
    C[7, 50]['at_limit'] = 60; assert max_wind(C) == 6
    C[5, 90]['off_lane'] = 9; assert max_wind(C) is None
