"""Decides which behaviour drives. Priority: safety, then RoboCommand tasking, then the planned sequence.

A tasking that arrives in the middle of a task suspends it. If the behaviour says it is `busy` with something that cannot be
picked up again half way (a buoy field, a timed loop, a docking), the tasking is acknowledged at once but waits up to `defer_s`
for it to finish. A behaviour in a place that has to be left with care (a dock slip) offers release(ctx), which is run to
completion first. Suspended behaviours keep their state and carry on afterwards, unless their resume() decides to start over. A
task that fails or exceeds its time budget is dropped and the next one starts: one stuck task must not cost the rest of the run.

When the battery is low or the run time is used up, the mission ends for good: the boat leaves the slip if it is in one, drives to the
home point (`home` in course.yaml, else where the pilot first handed over) and holds there.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

from helm.mission.safety import SafetySupervisor, Verdict
from helm.mission.skills import NO_PAYLOAD, Skills
from helm.types import Command, Context, Landmark, Kind, PayloadCommand, Report, Status, TaskId, Tasking, Tier

MOVES = ('deliver_water', 'rally')                          # the only tasking kinds that may start a behaviour


@dataclass
class Job:
    task: TaskId
    make: Callable[[], object]
    budget: float
    name: str = ''
    used: float = 0.0
    urgent: bool = False
    since: float = 0.0            # when the tasking arrived
    behavior: object = None
    result: Optional[Status] = None


@dataclass
class KeepOut:
    """Water RoboCommand told us to avoid: a fixed zone, or a moving object with its last known course and speed."""
    x: float
    y: float
    radius: float
    t: float
    vx: float = 0.0
    vy: float = 0.0
    LOST_S = 60.0                         # a moving object not reported for this long is somewhere else

    def at(self, t: float) -> tuple[float, float]:
        return self.x + self.vx * (t - self.t), self.y + self.vy * (t - self.t)

    @property
    def moving(self) -> bool:
        return math.hypot(self.vx, self.vy) > 0.05

    def obstacles(self, key: int, t: float) -> list[Landmark]:
        """Where it is now, and for a moving object also where it will be, so that a route does not end up under its bow."""
        out = [Landmark(-10 * key - i - 1, Kind.UNKNOWN, *self.at(t + lead), 0.0, radius=self.radius)
               for i, lead in enumerate((0.0, 4.0, 8.0) if self.moving else (0.0,))]
        return out


class MissionExecutive:
    def __init__(self, cfg: dict, plan: Sequence[tuple] = (), fence: Optional[tuple] = None, idle=None, home: Optional[tuple] = None):
        """plan = [(TaskId, Tier, brief dict), ...]. idle = behaviour that runs when nothing else does (default: hold).
        Briefs of tasks that only come as taskings go into `survey`; briefs stay apart because tasks use the same keys."""
        from helm.mission.registry import make_task, make_urgent
        self.cfg, self.skills = cfg, Skills(cfg)
        self.safety = SafetySupervisor(cfg, fence)
        self.skills.fence = self.safety.inner_fence()
        self._urgent = make_urgent
        t = cfg['mission']['timeouts_s']
        self.queue = [Job(TaskId(k), (lambda k=k, tier=tier, brief=brief: make_task(cfg, self.skills, k, tier, brief)), t[TaskId(k).value],
                          f'{TaskId(k).value}/{Tier(tier).value}') for k, tier, brief in plan]
        self.survey = {TaskId(k): brief for k, _, brief in plan}
        self.skills.dock_near = self.survey.get(TaskId.MARINA, {}).get('dock_hint')
        self.idle = idle(cfg, self.skills) if idle else None
        self.current: Optional[Job] = None
        self.suspended: list[Job] = []
        self.finished: list[Job] = []
        self.keep_out: dict[int, KeepOut] = {}
        self._releasing: Optional[Job] = None
        self._seen: set = set()
        self.verdict, self.home, self.at_home = Verdict.OK, home, False

    # -- tasking ---------------------------------------------------------------------------------------------------
    def tasking(self, k: Tasking, ctx: Context) -> None:
        """Accept one instruction. A repeat is acknowledged but not queued again; the same number with other content is a new
        instruction, because RoboCommand may start counting afresh after a restart."""
        ctx.report(Report('ack', ctx.t, {'seq': k.seq, 'kind': k.kind}))
        key = (k.seq, k.kind, k.x, k.y, tuple(k.shapes))
        if key in self._seen:
            return
        self._seen.add(key)
        if k.kind == 'keep_out' and k.x is not None:
            self._avoid(k, ctx.t)
        elif k.kind == 'all_clear':
            self.keep_out.clear()
        elif k.kind in MOVES:
            made = self._urgent(self.cfg, self.skills, k, self.survey)
            if made is not None:
                behavior = made
                job = Job(behavior.task, lambda b=behavior: b, self.cfg['mission']['timeouts_s'][behavior.task.value], f'{k.kind}#{k.seq}',
                          urgent=True, since=ctx.t)
                # urgent jobs run in order of arrival, ahead of anything planned
                self.queue.insert(sum(j.urgent for j in self.queue), job)
        elif k.kind == 'deliver_ball':
            ctx.report(Report('skipped', ctx.t, {'seq': k.seq, 'what': 'ball'}))       # the boat has nothing to deliver one with
        # everything else is information (run_start, ready_confirm, course) or unknown: it never moves the boat

    def _avoid(self, k: Tasking, t: float) -> None:
        raw = k.raw if isinstance(k.raw, dict) else {}
        speed, course = raw.get('object_speed_mps') or 0.0, math.radians(raw.get('object_heading_deg') or 0.0)
        new = KeepOut(k.x, k.y, k.radius, t, speed * math.cos(course), speed * math.sin(course))
        # a moving object is reported again and again under new numbers: the new report replaces the old one
        for key, old in list(self.keep_out.items()):
            x, y = old.at(t)
            if (old.moving or new.moving) and math.hypot(x - new.x, y - new.y) < max(5.0, new.radius):
                del self.keep_out[key]
        self.keep_out[k.seq] = new

    # -- step ------------------------------------------------------------------------------------------------------
    def step(self, ctx: Context, taskings: Sequence[Tasking] = (), t_frame: Optional[float] = None) -> tuple[Command, PayloadCommand]:
        for k in taskings:
            self.tasking(k, ctx)
        self.keep_out = {q: z for q, z in self.keep_out.items() if not z.moving or ctx.t - z.t < z.LOST_S}
        if self.keep_out:
            ctx.obstacles = [*ctx.obstacles, *(o for q, z in self.keep_out.items() for o in z.obstacles(q, ctx.t))]
        self.skills.sense(ctx)
        was, self.verdict = self.verdict, self.safety.check(ctx, t_frame)
        if self.verdict != was:
            ctx.report(Report('heartbeat', ctx.t, {'safety': self.verdict.value, 'reason': self.safety.reason}))
        if self.verdict == Verdict.STOP:
            self.skills.motion.reset()                           # its estimate is stale by the time control comes back
            self.skills.follower = None
            return Command(), NO_PAYLOAD
        if self.verdict == Verdict.HOLD:
            return self.skills.stop(ctx), NO_PAYLOAD
        if self.verdict == Verdict.RETURN:
            f = self.skills.fence
            x, y = min(max(ctx.nav.x, f[0]), f[1]), min(max(ctx.nav.y, f[2]), f[3])
            return self.skills.motion.hold(ctx.nav, x, y, ctx.nav.psi, ctx.dt), NO_PAYLOAD
        self.home = self.home or (ctx.nav.x, ctx.nav.y)
        if self.verdict == Verdict.HOME:
            self._end_mission(ctx)
        else:
            self._schedule(ctx)
        job = self._releasing or self.current
        if job is None and self.verdict == Verdict.HOME:
            cmd, self.at_home = self.skills.goto(ctx, *self.home, self.cfg['mission']['speed']['transit'], tol=1.0)
            return cmd, NO_PAYLOAD
        if job is None:
            if self.idle is not None:
                cmd, pay, _ = self.idle.step(ctx)
                return cmd, pay
            return self.skills.stop(ctx), NO_PAYLOAD
        job.used += ctx.dt
        cmd, pay, status = (job.behavior.release if self._releasing else job.behavior.step)(ctx)
        if self._releasing:
            if status != Status.RUNNING or job.used > job.budget + 60:
                self._releasing = None
                if job.result is None:
                    self.suspended.append(job)
        elif status != Status.RUNNING or job.used > job.budget:
            late = status == Status.RUNNING
            self._finish(job, Status.FAILED if late else status, ctx, 'time budget used' if late else '')
        return cmd, pay

    def _schedule(self, ctx: Context) -> None:
        if self._releasing:
            return
        waiting = self.queue[0] if self.queue else None
        if self.current is not None and waiting is not None and waiting.urgent and not self.current.urgent:
            if getattr(self.current.behavior, 'busy', False) and ctx.t - waiting.since < self.cfg['mission']['defer_s']:
                return
            job, self.current = self.current, None
            if hasattr(job.behavior, 'release'):
                self._releasing = job
                return
            self.suspended.append(job)
        if self.current is None:
            if waiting is not None and (waiting.urgent or not self.suspended):
                self.current = self.queue.pop(0)
                self.current.behavior = self.current.make()
            elif self.suspended:
                self.current = self.suspended.pop()
                getattr(self.current.behavior, 'resume', lambda: None)()
            self.skills.follower = None

    def _end_mission(self, ctx: Context) -> None:
        self.queue.clear()
        self.suspended.clear()
        if self.current is not None:
            self._finish(self.current, Status.FAILED, ctx, self.safety.reason)

    def _finish(self, job: Job, status: Status, ctx: Context, why: str) -> None:
        job.result, self.current = status, None
        self.finished.append(job)
        ctx.report(Report('heartbeat', ctx.t, {'task': job.name, 'status': status.value, 'reason': why}))
        if status == Status.FAILED and hasattr(job.behavior, 'release'):
            self._releasing = job                                # leave the slip before starting something else

    def abort(self) -> None:
        """Drop the running behaviour without asking it anything: it has just raised an exception."""
        job = self._releasing or self.current
        self._releasing = self.current = None
        self.skills.follower = None
        if job is not None and job.result is None:
            job.result = Status.FAILED
            self.finished.append(job)

    @property
    def done(self) -> bool:
        return self.current is None and self._releasing is None and not self.queue and not self.suspended and (self.verdict != Verdict.HOME or self.at_home)

    @property
    def label(self) -> str:
        j = self._releasing or self.current
        if j is None and self.verdict == Verdict.HOME:
            return 'home'
        return 'idle' if j is None else f"{j.name}:{getattr(j.behavior, 'state', '')}"
