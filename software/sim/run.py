"""Run one simulated task and judge it.

    python -m sim.run --task safe_passage --tier core --seed 3 --wind 6 --plot out.png
"""
from __future__ import annotations
import argparse
import json
import math
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from helm.comms import LocalFrame, LoopbackLink
from helm.mission.config import load, override
from helm.mission.executive import MissionExecutive
from helm.mission.loop import AutonomyLoop
from helm.types import TaskId, Tier
from sim.referee import Referee, Score
from sim.sensors import SimDetector, SimNav, SimPinger
from sim.vehicle import SimVehicle
from sim.world import World

# five areas side by side, x north, y east; the boat starts at the first one
COURSE = [('safe_passage', 0, 0, 0.0), ('sprint', 45, 0, 0.5), ('marina', 60, 45, 0.0), ('delivery', 10, 45, 0.3), ('dynamic_response', 30, 20, 1.0)]
URGENT = (TaskId.DELIVERY, TaskId.DYNAMIC_RESPONSE)      # arrive as RoboCommand tasking, never planned


class SimClock:
    def __init__(self, vehicle):
        self.v = vehicle

    def now(self) -> float:
        return self.v.t


class SimLink:
    """RoboCommand stand-in: delivers each scene's taskings when their time comes and records what the boat reports."""

    def __init__(self, world: World):
        self.w = world
        self.pending = sorted((k for s in world.scenes for k in s.taskings), key=lambda k: k.t)
        self.sent: list = []

    def send(self, report) -> None:
        self.sent.append(report)

    def poll(self):
        out = [k for k in self.pending if k.t <= self.w.t]
        self.pending = self.pending[len(out):]
        return out


class WireLink(LoopbackLink):
    """The same, but through helm.comms: every report and tasking is encoded, rate limited and decoded as on the boat."""

    def __init__(self, world: World, clock):
        super().__init__(LocalFrame(27.375, -82.452), clock)      # Benderson Park, Sarasota
        self.w = world
        self.pending = sorted((k for s in world.scenes for k in s.taskings), key=lambda k: k.t)

    def poll(self):
        while self.pending and self.pending[0].t <= self.w.t:
            k = self.pending.pop(0)
            self.push(k.kind, k.x, k.y, radius=k.radius, shapes=[s.value for s in k.shapes], **(k.raw or {}))
        return super().poll()


@dataclass
class Result:
    scores: list
    world: World
    referee: Referee
    link: SimLink
    executive: MissionExecutive
    states: list = field(default_factory=list)      # (t, label) whenever the active behaviour changes
    landmarks: list = field(default_factory=list)
    energy_wh: float = 0.0

    @property
    def score(self) -> Score:
        return self.scores[0]


def simulate(task=None, tier=Tier.CORE, seed: int = 0, wind: float = 6.0, nav: str = 'm10', cfg: Optional[dict] = None,
             layout=None, order=None, t_max: Optional[float] = None, on_tick=None, hydro: float = 1.0,
             wire: bool = False, task_times=None) -> Result:
    """Same autonomy code as the boat; only vehicle, detector, pinger and link are simulated.
    wire sends every report and tasking through the real helm.comms encoder. hydro scales the simulated boat's drag and added
    mass while the controller keeps believing design.yaml."""
    cfg = cfg or load()
    world = World(cfg, seed, task, tier, wind, layout)
    for i, (k, t) in enumerate(zip([k for s in world.scenes for k in s.taskings], task_times or ())):
        k.t, k.seq = float(t), i + 1
    r_veh, r_nav, r_det, r_ping, r_ref = (np.random.default_rng(s) for s in np.random.SeedSequence([seed, 77]).spawn(5))
    sensor = SimNav(cfg, nav, r_nav)
    veh = SimVehicle(cfg, world.start, r_veh, sensor, hydro)
    ref = Referee(cfg, world, r_ref)
    clock = SimClock(veh)
    link = WireLink(world, clock) if wire else SimLink(world)
    plan = [(s.task, s.tier, s.brief) for s in world.scenes if s.task not in URGENT]
    if order:
        plan.sort(key=lambda p: order.index(p[0].value))
    idle, idle_brief = None, next((s.brief for s in world.scenes if s.task in URGENT), None)
    if idle_brief is not None:
        from helm.mission.delivery import Patrol
        idle = lambda c, k: Patrol(c, k, idle_brief)
    ex = MissionExecutive(cfg, plan, world.bounds, idle)
    ex.survey.update({s.task: s.brief for s in world.scenes})
    loop = AutonomyLoop(cfg, clock, veh, SimDetector(cfg, world, veh, r_det), ex, link, SimPinger(cfg, world, veh, r_ping).bearing)
    res = Result([], world, ref, link, ex)
    dt, n = cfg['sim']['dt'], round(1 / cfg['rate_hz'] / cfg['sim']['dt'])
    limit = t_max or sum(cfg['mission']['timeouts_s'][s.task.value] for s in world.scenes) + 40
    label = None
    while veh.t < limit:
        ctx = loop.tick()
        if ex.label != label:
            label = ex.label
            res.states.append((veh.t, label))
        if on_tick:
            on_tick(veh, world, ctx, ex)
        for i in range(n):
            veh.step(dt, world.wind, world.current)
            world.step(dt, (veh.x, veh.y, veh.psi))
            if i % 2:                                            # contacts and jet at 25 Hz: 4 cm at 1 m/s
                ref.step(2 * dt, veh.x, veh.y, veh.psi, veh.payload_cmd)
        if ex.done and not link.pending and not len(getattr(link, 'outbox', ())) and not any(s.taskings and s.taskings[0].t > veh.t for s in world.scenes):
            break
    res.scores = [ref.score(s) for s in world.scenes]
    res.landmarks = loop.tracker.landmarks()
    res.energy_wh = veh.energy_j / 3600
    return res


def mission(tier=Tier.CORE, seed: int = 0, wind: float = 6.0, task_times=(55, 150), **kw) -> Result:
    """All five tasks in one run over the real comms encoder; delivery and rally interrupt whatever is going on at task_times."""
    layout = [(k, tier if k != 'dynamic_response' else Tier.CORE, x, y, psi) for k, x, y, psi in COURSE]
    return simulate(seed=seed, wind=wind, layout=layout, wire=True, task_times=task_times, **kw)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--task', default='safe_passage', choices=[t.value for t in TaskId if t != TaskId.NONE])
    p.add_argument('--mission', action='store_true', help='all five tasks in one run instead of --task')
    p.add_argument('--tier', default='core', choices=[t.value for t in Tier])
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--wind', type=float, default=6.0, help='mean wind, m/s')
    p.add_argument('--nav', default='m10', choices=['m10', 'rtk'])
    p.add_argument('--set', nargs='+', default=[], metavar='KEY=VALUE', help='config override, e.g. sim.detector.latency_s=0.4')
    p.add_argument('--plot', help='write a picture of the run')
    p.add_argument('-v', '--verbose', action='store_true', help='print behaviour changes')
    a = p.parse_args(argv)
    cfg = override(load(), a.set)
    r = mission(a.tier, a.seed, a.wind, nav=a.nav, cfg=cfg) if a.mission else simulate(a.task, a.tier, a.seed, a.wind, a.nav, cfg=cfg)
    if a.verbose:
        for t, s in r.states:
            print(f'{t:7.1f}  {s}')
    for s in r.scores:
        print(json.dumps({'task': s.task.value, 'tier': s.tier.value, 'seed': a.seed, 'wind': a.wind, 'nav': a.nav, 'success': s.success,
                          'time_s': s.time and round(float(s.time), 1), 'contacts': s.contacts, 'failures': s.failures, 'energy_wh': round(r.energy_wh, 1)}))
    if a.plot:
        from sim.plot import plot
        plot(r, a.plot, f'{"mission" if a.mission else a.task} / {a.tier}, seed {a.seed}, wind {a.wind:g} m/s')


if __name__ == '__main__':
    main()
