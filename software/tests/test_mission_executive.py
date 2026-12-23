"""Priorities, preemption, time budgets and safety, with stand-in behaviours."""
import math
import re
from pathlib import Path

import pytest

from helm.mission import registry
from helm.mission.config import load
from helm.mission.executive import MissionExecutive
from helm.mission.safety import SafetySupervisor, Verdict
from helm.types import Command, Context, Mode, NavState, PayloadCommand, Shape, Status, TaskId, Tasking, Tier

CFG = load()


class Fake:
    log: list = []

    def __init__(self, name, steps, task=TaskId.SPRINT, end=Status.DONE):
        self.name, self.left, self.task, self.end, self.state = name, steps, task, end, 'x'

    def step(self, ctx):
        Fake.log.append(self.name)
        self.left -= 1
        return Command(surge=0.1), PayloadCommand(), self.end if self.left <= 0 else Status.RUNNING


class Slip(Fake):
    """Something that must be left with care."""
    out = 2

    def release(self, ctx):
        Fake.log.append('release')
        self.out -= 1
        return Command(surge=-0.1), PayloadCommand(), Status.DONE if self.out <= 0 else Status.RUNNING


@pytest.fixture
def rig(monkeypatch):
    Fake.log = []
    made = {}
    monkeypatch.setattr(registry, 'make_task', lambda c, s, task, tier, brief: made[TaskId(task)])
    monkeypatch.setattr(registry, 'make_urgent', lambda c, s, k, b: Fake(k.kind, 3, TaskId.DELIVERY) if k.kind != 'keep_out' else None)
    reports = []

    def build(plan):
        for t, b in plan:
            made[t] = b
        ex = MissionExecutive(CFG, [(t, Tier.CORE, {}) for t, _ in plan], fence=(-50, 50, -50, 50))
        clock = {'t': 0.0}

        def tick(*tasks, nav=None, x=0.0, v=15.0, **kw):
            clock['t'] += 0.1
            n = nav or NavState(clock['t'], x, 0, 0, battery_v=v)
            return ex.step(Context(clock['t'], 0.1, n, [], CFG, reports.append), tasks, **kw)
        return ex, tick, reports
    return build


class Field(Fake):
    """Something that cannot be picked up half way."""
    busy, resumed = True, 0

    def resume(self):
        self.resumed += 1


def names(log):
    return [n for i, n in enumerate(log) if i == 0 or log[i - 1] != n]


def test_tasking_preempts_and_the_task_resumes(rig):
    ex, tick, reports = rig([(TaskId.SPRINT, Fake('sprint', 6)), (TaskId.MARINA, Fake('marina', 2, TaskId.MARINA))])
    tick(); tick()
    tick(Tasking(7, 'deliver_water', 0.3, shapes=(Shape.CIRCLE,)))
    assert Fake.log[-1] == 'deliver_water'                        # the very same step
    while not ex.done:
        tick()
    assert names(Fake.log) == ['sprint', 'deliver_water', 'sprint', 'marina']
    assert Fake.log.count('sprint') == 6                          # nothing was restarted
    assert any(r.kind == 'ack' and r.fields['seq'] == 7 for r in reports)


def test_leaves_the_slip_before_obeying(rig):
    ex, tick, _ = rig([(TaskId.MARINA, Slip('marina', 9, TaskId.MARINA))])
    tick(); tick(Tasking(1, 'rally', 0.2, x=1, y=1))
    while not ex.done:
        tick()
    assert names(Fake.log) == ['marina', 'release', 'rally', 'marina']


def test_repeated_and_queued_taskings(rig):
    ex, tick, reports = rig([(TaskId.SPRINT, Fake('sprint', 4))])
    k = Tasking(1, 'deliver_water', 0.1)
    tick(k); tick(k); tick(k, Tasking(2, 'rally', 0.3, x=0, y=0))
    while not ex.done:
        tick()
    assert names(Fake.log) == ['deliver_water', 'rally', 'sprint'] and Fake.log.count('deliver_water') == 3
    assert sum(r.kind == 'ack' for r in reports) == 4


def test_failure_and_timeout_fall_through(rig):
    cfg_budget = CFG['mission']['timeouts_s']['marina']
    ex, tick, _ = rig([(TaskId.SPRINT, Fake('sprint', 2, end=Status.FAILED)), (TaskId.MARINA, Fake('stuck', 10 ** 9, TaskId.MARINA)),
                       (TaskId.SAFE_PASSAGE, Fake('last', 1, TaskId.SAFE_PASSAGE))])
    ex.queue[1].budget = 2.0
    for _ in range(40):
        tick()
    assert names(Fake.log)[:3] == ['sprint', 'stuck', 'last'] and 19 <= Fake.log.count('stuck') <= 21
    assert [j.result for j in ex.finished] == [Status.FAILED, Status.FAILED, Status.DONE] and cfg_budget > 2


def test_keep_out_becomes_an_obstacle(rig):
    ex, tick, _ = rig([(TaskId.SPRINT, Fake('sprint', 9))])
    tick(Tasking(3, 'keep_out', 0.1, x=10, y=0, radius=4))
    ctx = Context(1.0, 0.1, NavState(1.0, 0, 0, 0, battery_v=15), [], CFG, lambda r: None)
    ex.step(ctx)
    assert ctx.obstacles[0].radius == 4 and ex.skills.discs(ctx)[0].r == 4
    tick(Tasking(4, 'all_clear', 0.3))
    assert not ex.keep_out


def test_stale_or_bad_navigation_means_zero_thrust(rig):
    ex, tick, _ = rig([(TaskId.SPRINT, Fake('sprint', 99))])
    tick()
    for bad in (NavState(0.2, 0, 0, 0, nav_ok=False), NavState(-5.0, 0, 0, 0), NavState(0.2, math.nan, 0, 0)):
        n = len(Fake.log)
        cmd, pay = tick(nav=bad)
        assert cmd == Command() and not pay.pump and len(Fake.log) == n and ex.verdict == Verdict.STOP
    tick()
    assert ex.verdict == Verdict.OK and Fake.log[-1] == 'sprint'  # carries on by itself once navigation is back


def ctx(t, **kw):
    n = NavState(kw.pop('nt', t), kw.pop('x', 0), kw.pop('y', 0), 0, battery_v=kw.pop('v', 15), mode=kw.pop('mode', Mode.AUTO))
    return Context(t, 0.1, n, [], CFG, lambda r: None)


def test_safety_verdicts():
    s = SafetySupervisor(CFG, (-20, 20, -20, 20))
    assert s.check(ctx(0)) == Verdict.OK
    assert s.check(ctx(0.1, mode=Mode.MANUAL)) == Verdict.STOP
    assert s.check(ctx(0.2, x=10)) == Verdict.HOLD                # leapt 10 m in 0.1 s
    assert s.check(ctx(8, x=19.5)) == Verdict.RETURN
    assert s.check(ctx(9, x=17)) == Verdict.OK
    assert s.check(ctx(10, x=17), t_frame=1.0) == Verdict.HOLD    # camera silent
    assert s.check(ctx(18, x=17), t_frame=None) == Verdict.OK     # detector without a frame clock
    assert s.check(ctx(CFG['mission']['run_time_s'] + 1)) == Verdict.HOME


def test_battery():
    s, lim = SafetySupervisor(CFG), CFG['mission']['safety']
    low, empty, sag = lim['battery_home_v'] - 0.1, lim['battery_min_v'] - 0.1, lim['battery_sag_s']
    t = 0.0

    def run(v, sec):
        nonlocal t
        for _ in range(int(sec * 10)):
            t += 0.1
            out = s.check(ctx(t, v=v))
        return out
    assert run(15.0, 1) == Verdict.OK
    assert run(empty, sag - 1) == Verdict.OK and run(15.0, 1) == Verdict.OK      # a sag under load is not an empty battery
    assert run(low, sag + 1) == Verdict.HOME
    assert run(15.0, 20) == Verdict.HOME                                         # it recovers when the motors rest: no second start
    assert run(empty, sag + 1) == Verdict.HOLD == run(15.0, 5)


def test_goes_home_for_good(rig):
    """Low battery inside a slip: leave it with care, drop everything planned or ordered, drive to where the pilot handed over."""
    ex, tick, reports = rig([(TaskId.MARINA, Slip('marina', 999, TaskId.MARINA)), (TaskId.SPRINT, Fake('sprint', 9))])
    tick()
    low = CFG['mission']['safety']['battery_home_v'] - 0.1
    for k in range(40):                                                          # drives 4 m north, by then the battery is low
        tick(x=0.1 * k)
    for k in range(int(10 * CFG['mission']['safety']['battery_sag_s']) + 30):
        cmd, _ = tick(x=4.0, v=low)
    assert names(Fake.log) == ['marina', 'release'] and ex.label == 'home' and ex.home == (0, 0)
    assert cmd.surge < -0.1 or abs(cmd.yaw) > 0.1                                # home is behind us
    n = len(Fake.log)
    tick(Tasking(5, 'deliver_water', 0), x=4.0); tick(x=4.0)
    assert len(Fake.log) == n and ex.label == 'home'


def test_behaviours_cannot_reach_the_simulator():
    """No module of the boat's own code may import sim: ground truth has no way in."""
    root = Path(registry.__file__).parents[1]
    bad = [p for p in root.rglob('*.py') if re.search(r'^\s*(from|import)\s+sim\b', p.read_text(), re.M)]
    assert not bad


def ctx_at(t, x=0.0, y=0.0, reports=None):
    return Context(t, 0.1, NavState(t, x, y, 0, battery_v=15), [], CFG, (reports if reports is not None else []).append)


@pytest.mark.parametrize('kind', ['ready_confirm', 'course', 'run_start', 'something_new'])
def test_information_messages_never_move_the_boat(kind):
    ex = MissionExecutive(CFG, fence=(-50, 50, -50, 50))
    ref = MissionExecutive(CFG, fence=(-50, 50, -50, 50))
    k = Tasking(4, kind, 0.0, x=20.0, y=5.0, raw={'pinger_freq_hz': 30000, 'corners_xy': [(0, 0), (1, 1)], 'report_seq': 9})
    cmd, _ = ex.step(ctx_at(0.0), [k])
    assert ex.done and not ex.keep_out and not ex.queue
    assert cmd == ref.step(ctx_at(0.0))[0]                         # holds exactly as if nothing had arrived


def test_repeat_is_ignored_but_reused_number_with_new_content_is_not():
    ex = MissionExecutive(CFG, fence=(-50, 50, -50, 50))
    a = Tasking(1, 'rally', 0.0, x=5.0, y=0.0)
    ex.tasking(a, ctx_at(0)); ex.tasking(a, ctx_at(1))
    assert len(ex.queue) == 1
    ex.tasking(Tasking(1, 'rally', 2.0, x=9.0, y=3.0), ctx_at(2))      # RoboCommand restarted and counts from 1 again
    assert len(ex.queue) == 2


def moving(seq, t, x, y, course=90.0, speed=1.0):
    return Tasking(seq, 'keep_out', t, x=x, y=y, radius=3.0, raw={'object_heading_deg': course, 'object_speed_mps': speed})


def test_moving_keep_out_moves_is_replaced_and_expires():
    ex = MissionExecutive(CFG, fence=(-50, 50, -50, 50))
    ex.tasking(Tasking(1, 'keep_out', 0.0, x=-30.0, y=-30.0, radius=4.0), ctx_at(0))
    ex.tasking(moving(2, 0, 10, -10), ctx_at(0))
    c = ctx_at(5.0); ex.step(c)
    now = [o for o in c.obstacles if o.radius == 3.0]
    assert now[0].x == pytest.approx(10) and now[0].y == pytest.approx(-5)      # course 90 = east = +y, 1 m/s for 5 s
    assert max(o.y for o in now) == pytest.approx(3)                            # 8 s ahead
    ex.tasking(moving(3, 5, 10.5, -4.5), ctx_at(5))                 # next report of the same object
    assert sorted(ex.keep_out) == [1, 3]
    ex.tasking(moving(4, 5, 30, 30), ctx_at(5))                     # another object, far away
    assert sorted(ex.keep_out) == [1, 3, 4]
    c = ctx_at(70.0); ex.step(c)
    assert sorted(ex.keep_out) == [1] and len(c.obstacles) == 1    # fixed zones stay until all_clear
    ex.tasking(Tasking(9, 'all_clear', 71.0), ctx_at(71))
    assert not ex.keep_out


def test_drives_out_of_a_zone_that_appears_around_it_and_not_through_one():
    from helm.control import MotionController       # noqa: F401  (documents which module pushes back)
    ex = MissionExecutive(CFG, fence=(-50, 50, -50, 50))
    ex.tasking(Tasking(1, 'keep_out', 0.0, x=0.0, y=0.5, radius=4.0), ctx_at(0))
    ex.tasking(Tasking(2, 'rally', 0.0, x=20.0, y=0.0), ctx_at(0))
    for i in range(3):
        cmd, _ = ex.step(ctx_at(0.1 * i))
    assert ex.current is not None and ex.skills.plan is not None
    path = ex.skills.plan.path
    r = [math.hypot(x, y - 0.5) for x, y in path]
    out = next(i for i, d in enumerate(r) if d > 4.0)
    assert all(d > 3.9 for d in r[out:])                            # once out it does not come back in
    assert abs(cmd.surge) + abs(cmd.sway) > 0.05


def test_goal_inside_a_zone_does_not_crash():
    ex = MissionExecutive(CFG, fence=(-50, 50, -50, 50))
    ex.tasking(Tasking(1, 'keep_out', 0.0, x=20.0, y=0.0, radius=5.0), ctx_at(0))
    ex.tasking(Tasking(2, 'rally', 0.0, x=20.0, y=0.0), ctx_at(0))
    for i in range(5):
        ex.step(ctx_at(0.1 * i))


def test_briefs_of_different_tasks_do_not_mix():
    """Both urgent tasks have an area: a delivery must search its own."""
    areas = {TaskId.DELIVERY: (10.0, 45.0), TaskId.DYNAMIC_RESPONSE: (30.0, 20.0)}
    ex = MissionExecutive(CFG)
    ex.survey.update({k: {'area_hint': a, 'area_size': (12.0, 12.0), 'area_psi': 0.0} for k, a in areas.items()})
    ctx = Context(0.0, 0.1, NavState(0.0, 0.0, 0.0, 0.0), [], CFG, lambda r: None)
    ex.tasking(Tasking(1, 'deliver_water', 0.0, shapes=[Shape.CIRCLE]), ctx)
    assert ex.queue[0].make().brief['area_hint'] == areas[TaskId.DELIVERY]


def test_tasking_waits_for_a_busy_task_but_is_acknowledged_at_once(rig):
    ex, tick, reports = rig([(TaskId.SPRINT, Field('field', 20))])
    tick(); tick(Tasking(7, 'deliver_water', 0.2, shapes=(Shape.CIRCLE,)))
    assert any(r.kind == 'ack' for r in reports)
    while not ex.done:
        tick()
    assert names(Fake.log) == ['field', 'deliver_water']


def test_a_ball_tasking_is_acknowledged_reported_as_skipped_and_moves_nothing(rig):
    ex, tick, reports = rig([(TaskId.SPRINT, Field('field', 20))])
    tick(); tick(Tasking(7, 'deliver_ball', 0.2, shapes=(Shape.CIRCLE,)))
    assert [(r.kind, r.fields.get('what')) for r in reports if r.kind in ('ack', 'skipped')] == [('ack', None), ('skipped', 'ball')]
    while not ex.done:
        tick()
    assert names(Fake.log) == ['field']


def test_the_wait_is_bounded_and_the_task_is_told_when_it_resumes(rig):
    f = Field('field', 5000)
    ex, tick, _ = rig([(TaskId.SPRINT, f)])
    tick(); tick(Tasking(7, 'deliver_water', 0.2, shapes=(Shape.CIRCLE,)))
    n = 0
    while Fake.log[-1] == 'field':
        tick(); n += 1
    assert n * 0.1 == pytest.approx(CFG['mission']['defer_s'], abs=0.3)
    for _ in range(5):
        tick()
    assert Fake.log[-1] == 'field' and f.resumed == 1
