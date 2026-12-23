"""Task 4, Delivery Run (all tiers), the shared "put water or a ball on that vessel" skill, Task 5 Core rally, and patrol.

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

    def quality(self, view: float) -> float:
        """Expected |sin| of the angle between `view` and the sail: 1 = broadside, 0 = edge-on, 0.64 = no idea."""
        return float((self.p * np.abs(np.sin(view - self.AXES))).sum())


class WaterJet:
    """Stand off a vessel at a clear spot broadside to its sail and spray it."""
    patience = 45.0                                              # s before another side is tried
    failed = False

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

    def _choose(self, ctx: Context, v: Landmark, axis: SailAxis, avoid: Sequence[float]) -> None:
        """Best (direction, distance) to stand at. Normally close and broadside; further out if fingers or buoys are in the way,
        e.g. to look obliquely into the slip where the vessel is tied up."""
        discs = self.k.discs(ctx, ignore=[m.id for m in ctx.landmarks if m.kind == Kind.VESSEL and dist(m, v) < 0.7])
        pay, f = self.cfg['design']['payload'], self.k.fence
        free = lambda x, y: min((math.hypot(c.x - x, c.y - y) - c.r for c in discs), default=9.0)
        best, self.spot = -math.inf, None
        for a in np.arange(-math.pi, math.pi, math.pi / 18):
            if any(abs(wrap(a - b)) < 0.5 for b in avoid):
                continue
            q = axis.quality(a)
            near, far = self.half + self.c['water_gap_m'], pay['nozzle_x'] + pay['water_range_m'] - 0.6
            for d in np.arange(near, max(far, near + 0.01), 0.3):
                x, y = v.x + d * math.cos(a), v.y + d * math.sin(a)
                bow = free(v.x + (d - self.half) * math.cos(a), v.y + (d - self.half) * math.sin(a))
                room = min(free(x, y), bow - self.half_width + 0.45)     # 0.75 m around the centre, 0.3 m beside the bow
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
        if self.spot is None or edge_on:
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
        return cmd, PayloadCommand(pump=ok, nozzle_pan=max(-1.05, min(1.05, pan))), self.good >= self.c['spray_s']

    def _drift(self, n, heading: float) -> float:
        """Sideways bend of the jet in the wind, from the wind force the controller already estimates."""
        fx, fy = self.k.motion.dist[:2]
        f = math.hypot(fx, fy)
        w = self.cfg['design']['windage']
        speed = math.sqrt(f / (0.5 * 1.225 * w['cd'] * 0.5 * (w['side_area'] + w['front_area'])))
        cross = 0.0 if f < 1e-6 else speed * (-math.sin(heading) * fx + math.cos(heading) * fy) / f
        return math.radians(self.c['jet_bend_deg_per_ms']) * cross


class BallDrop:
    """Nose in square to the side of a vessel until a ball that rolls off the bow lands on its deck, and out again.

    The ramp throws no further than about 0.2 m past the bows, and a vessel that close is under the camera's view. So first go round
    it until its direction is known well enough, then creep in on live video with an exact outline of the target in the hull guard,
    and do the last 0.4 m on measured velocity. Whenever the picture, the gap or the alignment is not as it should be, back out.
    After a few tries give up (`failed`): a ball not delivered costs one task, a collision costs more.
    """
    patience = math.inf                                          # it gives up by itself
    HALF_LEN, HALF_BEAM = 0.75, 0.275                            # of the target vessel, 2026 handbook drawing
    ORBIT_M, GIVE_UP_S = 3.0, 150.0

    def __init__(self, cfg: dict, skills: Skills):
        self.cfg, self.k, self.b, self.ramp = cfg, skills, cfg['mission']['delivery']['ball'], cfg['ball_ramp']
        self.half = cfg['design']['hull']['loa'] / 2
        fall = math.sqrt(max(1 - cfg['assume']['ball_deck_height_m'] / self.ramp['release_height_m'], 0.0))
        self.gap = fall * self.ramp['reach_m'] / 2               # bow to hull at the drop: as far from touching as from missing
        self.fix = LiveFix(skills.looks, Kind.VESSEL, reach=1.0)
        self.state, self.spot, self.failed = 'look', None, False
        self.side: Optional[tuple] = None                        # (direction vessel -> boat, centre of the hull to its surface)
        self.shots: list = []
        self.want, self.tries, self._still, self._near, self._turn, self._flips = 0.0, 0, 0.0, 0.0, 0, 0
        self._t0: Optional[float] = None
        self._last: Optional[NavState] = None

    @property
    def at_work(self) -> bool:
        return self.state in ('creep', 'back')

    def _where(self, ctx: Context, v: Landmark) -> tuple[float, float]:
        """Target from live video. Between and after looks it moves with the error of our own position, which is what remains of a
        change of position when the measured velocity is taken out: GNSS wanders by 3 cm/s, the velocity is good to about 1 cm/s."""
        n, p = ctx.nav, self._last
        if p is not None and self.fix.xy is not None:
            c, s, dt = math.cos(n.psi), math.sin(n.psi), n.t - p.t
            x, y = self.fix.xy
            self.fix.xy = x + n.x - p.x - (c * n.u - s * n.v) * dt, y + n.y - p.y - (s * n.u + c * n.v) * dt
        self._last = n
        self.fix.update(ctx, v)
        return self.fix.xy if self.fix.xy is not None and self.fix.age(ctx.t) < self.b['blind_s'] else (v.x, v.y)

    def step(self, ctx: Context, v: Landmark, axis: SailAxis, avoid: Sequence[float] = ()) -> tuple[Command, PayloadCommand, bool]:
        self._t0 = ctx.t if self._t0 is None else self._t0
        if self.failed:
            return self.k.stop(ctx), NO_PAYLOAD, False
        tx, ty = self._where(ctx, v)
        psi = axis.known(math.radians(7))
        if self.state == 'look' and psi is None:
            return self._orbit(ctx, v), NO_PAYLOAD, False
        if self.state == 'look' or self.side is None:
            self.side = self._choose(ctx, v, psi)
            self.state = 'line_up'
            if self.side is None:
                self.failed = True
                return self.k.stop(ctx), NO_PAYLOAD, False
        n, (a, edge) = ctx.nav, self.side
        if psi is not None and self.state == 'line_up':
            a = min((q for q in (psi + k * math.pi / 2 for k in range(4))), key=lambda q: abs(wrap(q - a)))
            self.side = a, edge
        ca, sa, side = math.cos(a), math.sin(a), self.ramp['side_m']
        gap = ca * (n.x - tx) + sa * (n.y - ty) - edge - self.half
        off = -sa * (n.x - tx) + ca * (n.y - ty) - side          # ramp, not boat, on the middle of the vessel
        skew = wrap(a + math.pi - n.psi)
        square, age = math.radians(self.b['square_deg']), self.fix.age(ctx.t)
        stage, fire = self.b['stage_gap_m'], False
        if self.state == 'line_up':
            r = edge + stage + self.half
            cmd, _ = self.k.goto(ctx, tx + r * ca - side * sa, ty + r * sa + side * ca, self.cfg['mission']['speed']['field'], psi=a + math.pi)
            if abs(gap - stage) < 0.25 and abs(off) < 0.12 and abs(skew) < square and age < 0.5:
                self.state, self.want, self._still, self._near = 'creep', gap, 0.0, 0.0
            elif ctx.t - self._t0 > self.GIVE_UP_S:
                self.failed = True
            return cmd, NO_PAYLOAD, False
        # close work: the outline of the target where we saw it last, instead of the padded one on the map
        ux, uy = (-sa, ca) if edge == self.HALF_BEAM else (ca, sa)
        slim = self.HALF_BEAM - (self.cfg['control']['guard']['gap_min_m'] - self.b['gap_min_m'])      # the guard keeps its own gap to these
        self.k.exact[v.id] = ctx.t, [(tx + q * ux, ty + q * uy, slim) for q in (-0.475, -0.24, 0.0, 0.24, 0.475)]
        if self.state == 'creep':
            fine = abs(off) < 0.12 and abs(skew) < square
            if fine:
                self.want = max(self.want - self.b['creep_mps'] * ctx.dt, self.gap)
            there = fine and self.want == self.gap and abs(gap - self.gap) < 0.04 and math.hypot(n.u, n.v) < 0.10
            self._still = self._still + ctx.dt if there else 0.0
            self._near += ctx.dt * (self.want == self.gap)
            lost = age > (self.b['blind_s'] if gap < 0.65 else 0.8)
            if len(self.shots) >= self.b['drops']:
                if ctx.t - self.shots[-1] > self.ramp['gate_s']:
                    self.state = 'back'
            elif lost or gap < self.b['gap_min_m'] or abs(off) > 0.35 or abs(skew) > 2 * square or self._near > 10:
                self.state = 'back'
            elif self._still > 0.3 and (not self.shots or ctx.t - self.shots[-1] > 1.2):
                self.shots.append(ctx.t)
                fire = True
        if self.state == 'back':
            self.want = max(self.want, gap) + 0.3 * ctx.dt + 0.02
            if gap > 0.8 * stage:
                self.tries += 1
                if self.shots:
                    return self.k.stop(ctx), NO_PAYLOAD, True
                self.failed = self.tries >= self.b['tries']
                self.state, self.side = 'look', None
        r = edge + min(self.want, stage + 0.3) + self.half
        cmd = self.k.motion.hold(n, tx + r * ca - side * sa, ty + r * sa + side * ca, a + math.pi, ctx.dt, v_max=0.35)
        return cmd, PayloadCommand(drop_ball=fire), False

    def _free(self, ctx: Context, v: Landmark):
        discs, f = self.k.discs(ctx, ignore=[v.id]), self.k.fence
        def room(x, y):
            if f is not None and not (f[0] < x < f[1] and f[2] < y < f[3]):
                return -1.0
            return min((math.hypot(c.x - x, c.y - y) - c.r for c in discs), default=9.0)
        return room

    def _choose(self, ctx: Context, v: Landmark, psi: float) -> Optional[tuple]:
        """Side or end of the hull to come from: room for us there, close by, rather a side (1.5 m wide) than an end (0.55 m)."""
        room, best = self._free(ctx, v), None
        for k in range(4):
            a, edge = psi + k * math.pi / 2, self.HALF_BEAM if k % 2 else self.HALF_LEN
            at = lambda r: (v.x + r * math.cos(a), v.y + r * math.sin(a))
            stage, bow = edge + self.b['stage_gap_m'] + self.half, edge + self.gap
            if min(room(*at(stage)), room(*at(stage - 0.5))) < 0.75 or room(*at(bow)) < 0.42:
                continue
            x, y = at(stage)
            cost = math.hypot(x - ctx.nav.x, y - ctx.nav.y) + (0 if k % 2 else 4) + abs(wrap(math.atan2(ctx.nav.y - v.y, ctx.nav.x - v.x) - a))
            if best is None or cost < best[0]:
                best = cost, wrap(a), edge
        return best and best[1:]

    def _orbit(self, ctx: Context, v: Landmark) -> Command:
        """Sideways around the vessel, looking at it: where its sail becomes unreadable gives away its direction."""
        n, R = ctx.nav, self.ORBIT_M
        a, r = math.atan2(n.y - v.y, n.x - v.x), dist(v, n)
        if r > R + 1.2:
            return self.k.goto(ctx, v.x + R * math.cos(a), v.y + R * math.sin(a), self.cfg['mission']['speed']['transit'], psi=a + math.pi, tol=0.3)[0]
        room = self._free(ctx, v)
        ahead = lambda s: min(room(v.x + R * math.cos(a + s * q), v.y + R * math.sin(a + s * q)) for q in (0.35, 0.6))
        if self._turn == 0 or ahead(self._turn) < 0.95:
            self._turn = max((1, -1), key=ahead)
            self._flips += 1
        if ahead(self._turn) < 0.95 or self._flips > 3 or ctx.t - self._t0 > self.GIVE_UP_S:
            self.failed = True                                   # cannot be looked at from enough directions
            return self.k.stop(ctx)
        self.k.follower = None
        s, w = self._turn * 0.45, 0.6 * (R - r)
        return self.k.motion.move(n, -s * math.sin(a) + w * math.cos(a), s * math.cos(a) + w * math.sin(a), a + math.pi, ctx.dt, r_ff=s / R)


class Delivery:
    """Find the assigned vessels and serve them, nearest first. `shapes` from RoboCommand, or `hull` colour from the marina."""
    task = TaskId.DELIVERY

    def __init__(self, cfg: dict, skills: Skills, brief: dict, shapes: Sequence[Shape] = (), payload: str = 'water',
                 hull: Optional[Color] = None, at: Optional[tuple] = None):
        self.c, self.k, self.brief = cfg, skills, brief
        self.m, self.v = cfg['mission']['delivery'], cfg['mission']['speed']
        self.args = (tuple(shapes), payload, hull, at)
        self.reset()

    def reset(self) -> None:
        shapes, self.payload, self.hull, self.at = self.args
        self.todo: list = list(shapes) or [self.hull]
        self.state = 'search'
        self.axes: dict = {}
        self.vessel: Optional[Landmark] = None
        self.shooter = None                                      # WaterJet or BallDrop
        self.failed = False                                      # something was given up
        self._avoid: list = []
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
                if self.shooter.failed:
                    self.failed = True
                    self.todo.remove(what if what is not None else self._what)
                    self.vessel = self.shooter = None
                elif done:
                    ctx.report(Report('delivery', ctx.t, {'what': self.payload, 'x': self.vessel.x, 'y': self.vessel.y,
                                                          'shape': self.vessel.shape.value, 'color': self.vessel.color.value}))
                    self.todo.remove(what if what is not None else self._what)
                    self.vessel = self.shooter = None
                    self._avoid = []
                elif self.shooter.spot and ctx.t - self.shooter._t0 > self.shooter.patience:      # this side does not work: try another
                    self._avoid.append(self.shooter.spot[0])
                    self.shooter = self._tool()
                self.state = 'deliver' if self.vessel is not None else 'search'
                return cmd, pay, Status.RUNNING if self.todo else self._end()
        if not self.todo:
            return self.k.stop(ctx), NO_PAYLOAD, self._end()
        fits = [(m, w) for m in vessels if (w := self._match(m)) is not None and m.hits >= 10]
        if fits:
            self.vessel, self._what = min(fits, key=lambda p: dist(p[0], ctx.nav))
            self.shooter, self.state = self._tool(), 'deliver'
            self.k.follower = None
            return self.step(ctx)
        self.state = 'search'
        return self._search(ctx, vessels), NO_PAYLOAD, Status.RUNNING

    def _tool(self):
        return (WaterJet if self.payload == 'water' else BallDrop)(self.c, self.k)

    def _end(self) -> Status:
        return Status.FAILED if self.failed else Status.DONE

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
