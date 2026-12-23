"""When does the boat believe that a light changed, and where may it stop or go: regression tests for failures seen in simulation."""
import math

import pytest

from helm.mission.config import load
from helm.mission.delivery import Delivery
from helm.mission.marina import Marina
from helm.mission.passage import SafePassage
from helm.mission.planner import Disc
from helm.mission.skills import ColorLog, DockModel, Looks, Skills
from helm.mission.sprint import Sprint
from helm.types import Color, Context, Detection, Kind, Landmark, NavState, Shape, Tier

CFG = load()
R, G, B, K = Color.RED, Color.GREEN, Color.BLUE, Color.BLACK


def watch(colors, tier, rate=10.0):
    """Show one lit float, `colors` = one reading per frame. -> (log, landmark)"""
    looks = Looks()
    log = ColorLog(looks, B, tier)
    m = Landmark(1, Kind.BEACON, 6.0, 0.0, 0.1, hits=50)
    for k, c in enumerate(colors):
        t = k / rate
        ctx = Context(t, 0.1, NavState(t, 0, 0, 0), [m], CFG, print, detections=[Detection(t, Kind.BEACON, 0.0, 6.0, c)])
        looks.update(ctx)
        log.update(ctx)
    return log, m


@pytest.mark.parametrize('tier', list(Tier))
def test_two_second_misread_of_a_mark_is_not_believed(tier):
    log, m = watch([K] * 40 + [G] * 20 + [K] * 10, tier)
    assert log.of(m) == K and log.t_change == -math.inf


def test_exit_that_moves_is_noticed_quickly():
    for a, b in ((B, K), (K, B)):
        log, m = watch([a] * 40 + [b] * 21, Tier.ADVANCED)
        assert log.of(m) == b and log.t_change == pytest.approx(4.0, abs=0.15)


def test_other_lights_change_only_where_the_rules_say_so():
    assert watch([R] * 40 + [K] * 30, Tier.DISRUPTIVE)[0].t_change == pytest.approx(4.0, abs=0.15)
    log, m = watch([R] * 40 + [K] * 38, Tier.ADVANCED)
    assert log.of(m) == K and log.t_change == -math.inf          # corrected as our own mistake, not taken for a change


def test_an_early_misread_does_not_date_the_change_back():
    """Dated back before the last look around, the change would not trigger a new one."""
    log, m = watch([B] * 30 + [K] * 2 + [B] * 6 + [K] * 22, Tier.DISRUPTIVE)
    assert log.t_change == pytest.approx(3.8, abs=0.15)


def test_goal_on_top_of_a_buoy_is_moved_beside_it():
    k = Skills(CFG)
    x, y = k._beside(5.0, 0.1, [Disc(5.0, 0.0, 0.2), Disc(5.0, 3.0, 0.2)])
    assert math.hypot(x - 5.0, y) >= 0.2 + k.ROOM and math.hypot(x - 5.0, y) < 1.3
    assert k._beside(1.0, 0.0, [Disc(5.0, 0.0, 0.2)]) == (1.0, 0.0)


def test_what_is_out_of_view_grows_in_the_guard():
    k = Skills(CFG)
    m = Landmark(1, Kind.BUOY, 3.0, 0.0, 0.1, hits=20, t_last=0.0)
    size = []
    for t in (0.1, 5.0, 20.0, 500.0):
        k.sense(Context(t, 0.1, NavState(t, 0, 0, 0), [m], CFG, print))
        size.append(k.motion.obstacles[0][2])
    assert size == sorted(size) and size[0] < 0.35 and 0.5 < size[2] < 1.1 and size[3] < 1.4


def test_delivery_ignores_look_alikes_of_other_tasks():
    d = Delivery(CFG, Skills(CFG), {'area_hint': (10.0, 45.0), 'area_size': (34.0, 26.0), 'area_psi': 0.3}, (Shape.TRIANGLE,))
    at = lambda x, y: Landmark(1, Kind.VESSEL, x, y, 0.2, hits=20)
    assert d._here(at(22, 61)) and not d._here(at(36.3, 24.9))


@pytest.mark.parametrize('edge', [(8.0, 0.0), (-8.0, 0.0), (0.0, 7.0), (0.0, -7.0)])
@pytest.mark.parametrize('side', [1, -1])
def test_sprint_loop_ends_inside_the_field(edge, side):
    """Ball next to the edge, boat coming along the edge: the last quarter of the loop must be on the inner side."""
    s = Sprint(CFG, Skills(CFG), {'field_hint': (0.0, 0.0), 'field_size': (18.0, 16.0), 'field_psi': 0.0, 'target_color': 'red'})
    n = math.hypot(*edge)
    boat = (edge[0] - side * 6 * edge[1] / n, edge[1] + side * 6 * edge[0] / n)
    way = s._direction(Context(0, 0.1, NavState(0, *boat, 0), [], CFG, print), Landmark(1, Kind.BUOY, *edge, 0.1))
    a = math.atan2(boat[1] - edge[1], boat[0] - edge[0]) + way * math.radians(270)
    assert (edge[0] + math.cos(a)) * edge[0] + (edge[1] + math.sin(a)) * edge[1] < n * n


def test_numbered_sprint_floats_are_not_the_dock():
    """They carry the numbers 1 to 3 as well. A boat that took one for a dock sign waited in front of a dock that was not there."""
    floats = [Landmark(k, Kind.BEACON, x, y, 0.1, hits=50, slip=k) for k, (x, y) in enumerate(((40, 5), (52, 9), (38, -9)), 1)]
    signs = [Landmark(10 + k, Kind.DOCK, 80.0, 2.03 * (k - 2), 0.1, hits=50, slip=k) for k in (1, 2, 3)]
    assert DockModel.fit(floats, near=None) is None and DockModel.fit(floats, (81.0, 1.0)) is None
    d = DockModel.fit(floats + signs, (81.0, 1.0))
    assert abs(d.psi) < 0.02 and math.hypot(d.x - 79.45, d.y) < 0.1 and d.n == 3


def test_boat_goes_back_to_the_survey_when_nothing_confirms_the_dock():
    b = Marina(CFG, Skills(CFG), {'dock_hint': (30.0, 0.0), 'dock_heading': 0.0})
    odd = Landmark(1, Kind.BEACON, 24.0, 5.0, 0.1, hits=50, slip=2)
    see = lambda t, marks: b.step(Context(t, 0.1, NavState(t, 0, 0, 0), marks, CFG, print))
    see(0.0, [odd])
    assert b.dock is not None and b.dock.y > 4
    odd.kind = Kind.BUOY                                         # a better look: no dock lamp
    see(0.1, [odd])
    assert b.dock is None and b.state == 'find'


def test_sprint_field_is_moved_onto_its_floats_but_not_onto_a_single_false_one():
    s = Sprint(CFG, Skills(CFG), {'field_hint': (0.0, 0.0), 'field_size': (18.0, 16.0), 'field_psi': 0.0, 'target_color': 'red'})
    def shift(*xy):
        marks = [Landmark(i, Kind.BUOY, x, y, 0.1, hits=30) for i, (x, y) in enumerate(xy)]
        s._locate_field(Context(0, 0.1, NavState(0, 0, 0, 0), marks, CFG, print))
        return s._shift
    assert shift((8, 0), (-8, 3), (0, 7)) == pytest.approx((0, 0), abs=0.01)
    assert shift((13, 0), (12.5, 3), (0, 7))[0] == pytest.approx(3.7, abs=0.4)      # the survey was off by nearly 4 m
    assert shift((8, 0), (-13.4, 3), (0, 7))[0] == pytest.approx(0, abs=0.3)


def test_of_two_marks_for_one_light_the_better_known_is_circled():
    p = SafePassage(CFG, Skills(CFG), {'entry_hint': (10.0, 0.0), 'field_hint': (18.0, 0.0)})
    marks = [Landmark(1, Kind.BEACON, 12.0, 1.4, 0.27, Color.BLUE, hits=27), Landmark(2, Kind.BEACON, 10.0, 0.0, 0.10, Color.BLUE, hits=50)]
    p.log.color.update({1: B, 2: B})
    p.entry, p.circler, p.state = marks[0], p._circler(1), 'to_entry'
    p._to_entry(Context(0, 0.1, NavState(0, 0, 0, 0), marks, CFG, print))
    assert p.entry.id == 2
