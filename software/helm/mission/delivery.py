"""Task 4, Delivery Run (all tiers), the shared "put water on that vessel" skill, Task 5 Core rally, and patrol.

RoboCommand names sails by shape. A sail is flat and set along the hull, so its shape can only be read, and only be hit
squarely, from the side. SailAxis learns the direction of each hull from where its sail could and could not be read; that
decides both where to go to read an unknown sail and where to stand when shooting.
"""
from __future__ import annotations
import math
from typing import Optional, Sequence

import numpy as np

from helm.control import wrap
from helm.mission.skills import NO_PAYLOAD, LiveFix, Point, Skills, aim, dist, refind
from helm.types import Color, Command, Context, Kind, Landmark, NavState, PayloadCommand, Report, Shape, Status, TaskId


class SailAxis:
    """Belief over the hull direction (modulo 180 deg) of one vessel. How far from edge-on a sail becomes readable is not known
    either, so that angle (LIMIT) is part of the belief: seen from both sides it drops out, and only the middle counts."""
    AXES = np.linspace(0, math.pi, 36, endpoint=False)
    LIMIT = np.radians((8, 15, 25, 35))

    def __init__(self):
        self.ll = np.zeros((len(self.LIMIT), len(self.AXES)))

    @classmethod
    def readable(cls, view) -> np.ndarray:
        """Would a sail along each axis be readable from direction `view` (vessel to boat)?"""
        return np.abs(np.sin(view - cls.AXES)) > np.sin(cls.LIMIT)[:, None]

    @property
    def p(self) -> np.ndarray:
        q = np.exp(self.ll).sum(axis=0)
        return q / q.sum()

    def update(self, view: float, read: bool) -> None:
        see = self.readable(view)
        p = np.where(see, 0.85, 0.06) if read else np.where(see, 0.15, 0.94)
        self.ll = np.clip(self.ll + 0.25 * np.log(p), self.ll.max() - 12, None)      # consecutive frames are not independent
        self.ll -= self.ll.max()

    def tied_up(self, psi: float) -> None:
        """In a slip a hull can only lie along the fingers."""
        self.ll = np.tile(-0.5 * (np.sin(self.AXES - psi) / 0.10) ** 2, (len(self.LIMIT), 1))

    def known(self, within: float = 0.42) -> Optional[float]:
        """Hull direction once its standard deviation is below `within` [rad], else None."""
        p = self.p
        z = complex((p * np.cos(2 * self.AXES)).sum(), (p * np.sin(2 * self.AXES)).sum())
        return 0.5 * math.atan2(z.imag, z.real) if abs(z) > math.exp(-2 * within ** 2) else None

    def _missing(self, view: float) -> np.ndarray:
        """Chance that well-aimed water misses the sail, per axis: from 60 deg off broadside its apparent width is halved."""
        s = np.abs(np.sin(view - self.AXES))
        return np.where(s < 0.35, 0.95, np.where(s < 0.5, 0.5, 0.03))

    def miss(self, view: float) -> float:
        return float((self.p * self._missing(view)).sum())

    def missed(self, view: float) -> None:
        """What we would believe had the water from `view` missed. The best place under this belief is the best second try."""
        self.ll = self.ll + np.log(self._missing(view))

    def quality(self, view: float) -> float:
        """Expected |sin| of the angle between `view` and the sail: 1 = broadside, 0 = edge-on, 0.64 = no idea."""
        return float((self.p * np.abs(np.sin(view - self.AXES))).sum())


class WaterJet:
    """Stand off a vessel at a clear spot broadside to its sail and spray it."""
    PATIENCE = 45.0                                              # s before another side is tried

    def __init__(self, cfg: dict, skills: Skills):
        self.c, self.k, self.cfg = cfg['mission']['delivery'], skills, cfg
        self.half, self.half_width = cfg['design']['hull']['loa'] / 2, cfg['design']['hull']['overall_beam'] / 2
        self.spot: Optional[tuple] = None                        # view direction, distance
        self.good = 0.0                                          # seconds of uninterrupted, well-aimed water
        self._last_good = -math.inf
        self.fix = LiveFix(skills.looks, Kind.VESSEL)
        self._moves = 0
        self._t0: Optional[float] = None

    @property
    def at_work(self) -> bool:
        """Too late to change our mind about the vessel."""
        return self.good >= 1.0

    def _room(self, ctx: Context, v: Landmark):
        """-> function of (direction, distance): clear water there. 0.75 means 0.75 m around the centre and 0.3 m beside the bow."""
        discs = self.k.discs(ctx, ignore=[m.id for m in ctx.landmarks if m.kind == Kind.VESSEL and dist(m, v) < 0.7])
        free = lambda r, a: min((math.hypot(c.x - v.x - r * math.cos(a), c.y - v.y - r * math.sin(a)) - c.r for c in discs), default=9.0)
        return lambda a, d: min(free(d, a), free(d - self.half, a) - self.half_width + 0.45)

    def _choose(self, ctx: Context, v: Landmark, axis: SailAxis, avoid: Sequence[float]) -> None:
        """Best (direction, distance) to stand at. Normally close and broadside; further out if fingers or buoys are in the way,
        e.g. to look obliquely into the slip where the vessel is tied up."""
        pay, f, room_at = self.cfg['design']['payload'], self.k.fence, self._room(ctx, v)
        best, self.spot = -math.inf, None
        for a in np.arange(-math.pi, math.pi, math.pi / 18):
            if any(abs(wrap(a - b)) < 0.5 for b in avoid):
                continue
            q = axis.quality(a)
            near, far = self.half + self.c['water_gap_m'], pay['nozzle_x'] + pay['water_range_m'] - 0.6
            for d in np.arange(near, max(far, near + 0.01), 0.3):
                x, y = v.x + d * math.cos(a), v.y + d * math.sin(a)
                room = room_at(a, d)
                if room < 0.75 or (f is not None and not (f[0] < x < f[1] and f[2] < y < f[3])):
                    continue
                score = 12 * min(q, 0.9) + 2 * min(room, 1.5) - 1.5 * (d - near) - 0.35 * math.hypot(x - ctx.nav.x, y - ctx.nav.y)
                if score > best:
                    best, self.spot = score, (float(a), float(d))

    def step(self, ctx: Context, v: Landmark, axis: SailAxis, avoid: Sequence[float] = ()) -> tuple[Command, PayloadCommand, bool]:
        n = ctx.nav
        self._t0 = ctx.t if self._t0 is None else self._t0
        tx, ty = self.fix.update(ctx, v)
        # the direction of the sail is often only known from close by: go round if it turns out to be nearly edge-on
        edge_on = self.spot is not None and self._moves < 3 and axis.quality(self.spot[0]) < 0.6
        # and the vessel, with the spot, moves on the map by up to a metre as we come closer: perhaps next to a finger of the dock
        tight = self.spot is not None and not self.at_work and self._room(ctx, v)(*self.spot) < 0.6
        if self.spot is None or edge_on or tight:
            self._moves, self.good = self._moves + edge_on, 0.0
            self._choose(ctx, v, axis, avoid)
            if self.spot is None:
                return self.k.stop(ctx), NO_PAYLOAD, False
        a, d = self.spot
        x, y = v.x + d * math.cos(a), v.y + d * math.sin(a)
        psi = math.atan2(ty - n.y, tx - n.x) if math.hypot(x - n.x, y - n.y) < 1.5 else a + math.pi
        cmd, _ = self.k.goto(ctx, x, y, self.cfg['mission']['speed']['transit'], psi=psi)
        off = math.hypot(x - n.x, y - n.y)
        seen = ctx.t - v.t_last < 1.5
        pan = aim(n, tx, ty, self.cfg) - self._drift(n, a + math.pi)
        ok = off < 0.6 and abs(pan) < math.radians(50) and seen
        if ok:
            self.good += ctx.dt
            self._last_good = ctx.t
        elif ctx.t - self._last_good > 0.4:
            self.good = 0.0
        return cmd, PayloadCommand(pump=ok, nozzle_pan=pan), self.good >= self.c['spray_s']

    def _drift(self, n, heading: float) -> float:
        """Sideways bend of the jet in the wind, from the wind force the controller already estimates."""
        fx, fy = self.k.motion.dist[:2]
        f = math.hypot(fx, fy)
        w = self.cfg['design']['windage']
        speed = math.sqrt(f / (0.5 * 1.225 * w['cd'] * 0.5 * (w['side_area'] + w['front_area'])))
        cross = 0.0 if f < 1e-6 else speed * (-math.sin(heading) * fx + math.cos(heading) * fy) / f
        return math.radians(self.c['jet_bend_deg_per_ms']) * cross


class Delivery:
    """Find the assigned vessels and serve them, nearest first. `shapes` from RoboCommand, or `hull` colour from the marina."""
    task = TaskId.DELIVERY

    def __init__(self, cfg: dict, skills: Skills, brief: dict, shapes: Sequence[Shape] = (), hull: Optional[Color] = None, at: Optional[tuple] = None):
        self.c, self.k, self.brief = cfg, skills, brief
        self.m, self.v = cfg['mission']['delivery'], cfg['mission']['speed']
        self.args = (tuple(shapes), hull, at)
        self.reset()

    def reset(self) -> None:
        shapes, self.hull, self.at = self.args
        self.todo: list = list(shapes) or [self.hull]
        self.state = 'search'
        self.axes: dict = {}
        self.vessel: Optional[Landmark] = None
        self.shooter: Optional[WaterJet] = None
        self._avoid: list = []
        self._again = False                                      # spraying from a second side
        self._leg, self._t_frame = 0, -math.inf
        self._bored: dict = {}                                   # vessel id -> time spent trying to read it

    def _match(self, m: Landmark):
        """The outstanding assignment this vessel fulfils, or None."""
        if self.hull is not None:
            warm = (Color.ORANGE, Color.YELLOW, Color.RED)       # the 2026 hulls were sold as orange and printed as yellow
            return self.hull if m.color == self.hull or (m.color in warm and self.hull in warm) else None
        return m.shape if m.shape in self.todo else None

    def step(self, ctx: Context) -> tuple[Command, PayloadCommand, Status]:
        vessels = [m for m in ctx.landmarks if m.kind == Kind.VESSEL and m.hits >= 6 and self._here(m)]
        self._learn(ctx, vessels)
        if self.vessel is not None:
            v = refind(vessels, self.vessel, (Kind.VESSEL,))
            what = self._match(v) if v is not None else None
            if what is None and not self.shooter.at_work:         # lost it, or a better look says it is another one
                self.vessel = self.shooter = None
            else:
                self.vessel = v or self.vessel
                cmd, pay, done = self.shooter.step(ctx, self.vessel, self._axis(self.vessel), self._avoid)
                if done and not self._again and self._axis(self.vessel).miss(self.shooter.spot[0]) > self.m['unsure']:
                    self._axis(self.vessel).missed(self.shooter.spot[0])         # nobody tells us whether it hit: do it from the other side too
                    self.shooter, self._again = WaterJet(self.c, self.k), True
                elif done:
                    ctx.report(Report('delivery', ctx.t, {'what': 'water', 'x': self.vessel.x, 'y': self.vessel.y,
                                                          'shape': self.vessel.shape.value, 'color': self.vessel.color.value}))
                    self.todo.remove(what if what is not None else self._what)
                    self.vessel = self.shooter = None
                    self._avoid, self._again = [], False
                elif self.shooter.spot and ctx.t - self.shooter._t0 > self.shooter.PATIENCE:      # this side does not work: try another
                    self._avoid.append(self.shooter.spot[0])
                    self.shooter = WaterJet(self.c, self.k)
                self.state = 'deliver' if self.vessel is not None else 'search'
                return cmd, pay, Status.RUNNING if self.todo else Status.DONE
        if not self.todo:
            return self.k.stop(ctx), NO_PAYLOAD, Status.DONE
        fits = [(m, w) for m in vessels if (w := self._match(m)) is not None and m.hits >= 10]
        if fits:
            self.vessel, self._what = min(fits, key=lambda p: dist(p[0], ctx.nav))
            self.shooter, self.state = WaterJet(self.c, self.k), 'deliver'
            self.k.follower = None
            return self.step(ctx)
        self.state = 'search'
        return self._search(ctx, vessels), NO_PAYLOAD, Status.RUNNING

    # -- looking for it --------------------------------------------------------------------------------------------
    def _axis(self, m: Landmark) -> SailAxis:
        return self.axes.setdefault(m.id, SailAxis())

    def _learn(self, ctx: Context, vessels: list) -> None:
        """A sail is readable from most directions; close to edge-on it is not, and then the vessel is often not detected at all."""
        n, seen = ctx.nav, set()
        for d in ctx.detections:
            if d.kind != Kind.VESSEL or d.range > 10.5:          # beyond this an unread sail says nothing about its direction
                continue
            p = Point(n.x + d.range * math.cos(n.psi + d.bearing), n.y + d.range * math.sin(n.psi + d.bearing))
            m = min(vessels, key=lambda q: dist(q, p), default=None)
            if m is not None and dist(m, p) < 1.5 + 0.15 * d.range:
                self._axis(m).update(math.atan2(n.y - m.y, n.x - m.x), d.shape != Shape.NONE)
                seen.add(m.id)
        if ctx.t_frame is not None and ctx.t_frame > self._t_frame:
            self._t_frame, (_, x, y, psi) = ctx.t_frame, self.k.looks.pose_at(ctx.t_frame)
            half = math.radians(self.c['camera']['hfov_deg'] / 2 - 7)
            view = {m.id: (math.hypot(m.x - x, m.y - y), wrap(math.atan2(m.y - y, m.x - x) - psi)) for m in ctx.landmarks}
            for m in vessels:
                r, b = view[m.id]
                if m.id not in seen and 2.0 < r < 10.5 and abs(b) < half and \
                        not any(q < r - 0.3 and abs(wrap(c - b)) < 0.9 / q for i, (q, c) in view.items() if i != m.id):
                    self._axis(m).update(math.atan2(n.y - m.y, n.x - m.x), False)
        for m in vessels:
            if self.k.dock is not None and self.k.dock.berthed(m):
                self._axis(m).tied_up(self.k.dock.psi)
            if m.id in self.axes:
                self.k.vessel_axis[m.id] = self.axes[m.id].known()

    def _here(self, m) -> bool:
        """In the surveyed area, give or take the survey and GNSS errors? Other tasks have look-alike vessels."""
        (x, y), (A, B), psi = self.brief['area_hint'], self.brief['area_size'], self.brief['area_psi']
        dx, dy = m.x - x, m.y - y
        return abs(math.cos(psi) * dx + math.sin(psi) * dy) < A / 2 + 5 and abs(-math.sin(psi) * dx + math.cos(psi) * dy) < B / 2 + 5

    def _search(self, ctx: Context, vessels: list) -> Command:
        n = ctx.nav
        unread = [m for m in vessels if (m.shape == Shape.NONE if self.hull is None else m.color == Color.UNKNOWN) and self._bored.get(m.id, 0) < 40]
        if unread:
            m = min(unread, key=lambda q: dist(q, n))
            self._bored[m.id] = self._bored.get(m.id, 0) + ctx.dt
            ax, look = self._axis(m), self.m['look_m']
            now = math.atan2(n.y - m.y, n.x - m.x)
            # where the sail should be readable, weighed against the way there
            a = max(np.arange(-math.pi, math.pi, math.pi / 12), key=lambda q: 10 * ax.quality(q) - look * abs(wrap(q - now)) * 0.35)
            return self.k.goto(ctx, m.x + look * math.cos(a), m.y + look * math.sin(a), self.v['transit'], psi=a + math.pi, tol=0.5)[0]
        (x, y), (A, B), psi = self.brief['area_hint'], self.brief['area_size'], self.brief['area_psi']
        if self.at is not None and self._leg == 0:
            gx, gy = self.at
        else:
            fa, fb = ((0, 0), (0.28, 0.25), (0.28, -0.25), (-0.28, -0.25), (-0.28, 0.25))[self._leg % 5]
            gx = x + math.cos(psi) * fa * A - math.sin(psi) * fb * B
            gy = y + math.sin(psi) * fa * A + math.cos(psi) * fb * B
        cmd, there = self.k.goto(ctx, gx, gy, self.v['transit'], tol=2.0)
        self._leg += there
        return cmd


class Rally:
    """Task 5, Dynamic Response, Core: break off and hold at a GPS point.

    Advanced and Disruptive are defined for two vessels working in tandem. One boat cannot do them, so they do not exist here.
    """
    task = TaskId.DYNAMIC_RESPONSE

    def __init__(self, cfg: dict, skills: Skills, x: float, y: float, radius: float):
        self.c, self.k, self.goal, self.radius = cfg, skills, (x, y), radius
        self.reset()

    def reset(self) -> None:
        self.state, self.held, self._spot = 'go', 0.0, None

    def _roomy(self, ctx: Context, reach: float) -> tuple[float, float]:
        """Point near the middle to wait at: what floats there leaves the camera's view, and GNSS drifts while we hold."""
        discs = self.k.discs(ctx, stale=True)
        ring = [self.goal] + [(self.goal[0] + r * math.cos(a), self.goal[1] + r * math.sin(a)) for r in (0.5 * reach, reach) for a in np.arange(0, 6.2, 0.4)]
        room = lambda p: min(2.5, *(math.hypot(d.x - p[0], d.y - p[1]) - d.r for d in discs)) if discs else 2.5
        return max(ring, key=lambda p: room(p) - 0.1 * math.hypot(p[0] - self.goal[0], p[1] - self.goal[1]))

    def step(self, ctx: Context) -> tuple[Command, PayloadCommand, Status]:
        r = self.c['mission']['rally']
        n, (x, y) = ctx.nav, self.goal
        reach = max(1.0, r['arrive_frac'] * self.radius)
        if self._spot is None and math.hypot(n.x - x, n.y - y) < reach + 6.0:       # everything around it is in view now
            self._spot = self._roomy(ctx, reach)
        x, y = self._spot or self.goal
        if self.state == 'go' and math.hypot(n.x - x, n.y - y) < 0.8:
            self.state, self._at = 'hold', (n.x, n.y, n.psi)
            ctx.report(Report('ready', ctx.t, {'x': n.x, 'y': n.y}))
        if self.state == 'go':
            return self.k.goto(ctx, x, y, self.c['mission']['speed']['transit'], tol=0.5)[0], NO_PAYLOAD, Status.RUNNING
        self.held += ctx.dt
        return self.k.motion.hold(n, *self._at, ctx.dt), NO_PAYLOAD, Status.DONE if self.held > r['hold_s'] else Status.RUNNING


class Patrol:
    """Something to be interrupted: a slow tour of the area. Runs only when nothing is planned."""
    task = TaskId.NONE
    state = 'patrol'

    def __init__(self, cfg: dict, skills: Skills, brief: dict):
        self.k, self.v, self.brief = skills, cfg['mission']['speed']['field'], brief
        self._leg = 0

    def reset(self) -> None:
        self._leg = 0

    def step(self, ctx: Context) -> tuple[Command, PayloadCommand, Status]:
        (x, y), (A, B) = self.brief['area_hint'], self.brief['area_size']
        a = self._leg * 2 * math.pi / 5
        cmd, there = self.k.goto(ctx, x + 0.18 * A * math.cos(a), y + 0.18 * B * math.sin(a), self.v, tol=1.2)
        self._leg += there
        return cmd, NO_PAYLOAD, Status.RUNNING
