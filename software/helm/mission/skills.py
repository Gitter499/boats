"""Building blocks every task uses: go somewhere around obstacles, circle something, find a landmark again, model the dock."""
from __future__ import annotations
import math
from collections import Counter, deque
from dataclasses import dataclass
from typing import Callable, Iterable, Optional

import numpy as np

from helm.control import MotionController, PathFollower, wrap
from helm.mission.planner import FREE, Disc, Plan, Planner
from helm.types import Color, Command, Context, Kind, Landmark, NavState, PayloadCommand, Tier

LAMPS = (Kind.BUOY, Kind.BEACON)         # a lit float is a BEACON, an unlit one is easily taken for a black BUOY


def dist(a, b) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


@dataclass
class Point:
    x: float
    y: float


class Skills:
    """Motion primitives with shared controller state. One instance lives for the whole mission, so that the wind estimate
    survives every change of behaviour."""
    ROOM = 0.8                    # m from the hull centre to anything solid at a goal without a given heading
    REPLAN_S = 1.0

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.motion = MotionController(cfg)
        self.planner = Planner(cfg)
        self.fence: Optional[tuple] = None
        self.follower: Optional[PathFollower] = None
        self.plan: Optional[Plan] = None
        self._t_plan = -math.inf
        self._goal: Optional[tuple] = None
        self._key = None
        self.looks = Looks()
        self.turns = Turns()
        self.dock: Optional[DockModel] = None
        self.dock_near: Optional[tuple] = None   # surveyed place of the dock, if there is one
        self.half = cfg['design']['hull']['loa'] / 2
        self.vessel_axis: dict = {}              # vessel id -> hull direction, where a behaviour has found it out

    @staticmethod
    def solid(m: Landmark, t: float) -> bool:
        """Does this landmark block the way? Everything new does. After a few seconds it must have been seen in a dozen frames:
        reflections and waves live for less, and one behind the boat would otherwise never be looked at again and cleared."""
        return m.hits >= 12 or t - m.t_first < 3.0

    def sense(self, ctx: Context) -> None:
        """Every step, before any behaviour: log the track and tell the controller what floats nearby. The dock is left out: in a
        slip the gaps are smaller than the guard allows."""
        n = ctx.nav
        self.looks.update(ctx)
        self.turns.update(ctx)
        dock = self.dock = DockModel.fit(ctx.landmarks, self.dock_near)
        # Between the fingers nothing but the dock can touch us, while a boat in the next slip, unseen for half a minute, wanders
        # through the finger on our map as GNSS drifts. The guard would then push us against the other finger.
        a, b = dock.inv(n.x, n.y) if dock else (-math.inf, 0.0)
        if a + self.half > -DockModel.FINGER and abs(b) < 1.5 * DockModel.PITCH:
            self.motion.obstacles = []
            return
        self.motion.obstacles = [(d.x, d.y, d.r + min(m.sigma, 0.3) + self.unseen(n.t - m.t_last)) for m in ctx.landmarks if m.kind in (*LAMPS, Kind.VESSEL) and m.slip is None and
                                 self.solid(m, ctx.t) and not (dock and dock.covers(m)) for d in self._shape(m)] \
            + [(m.x, m.y, m.radius) for m in ctx.obstacles]

    def _shape(self, m: Landmark, side: int = FREE) -> list[Disc]:
        """A float is a disc; a vessel is a row of discs once its direction is known, until then it may point at us."""
        if m.kind != Kind.VESSEL:
            return [Disc(m.x, m.y, m.radius, side, *(self.turns.range(m) if side else ()))]
        psi = self.vessel_axis.get(m.id)
        if psi is None:
            return [Disc(m.x, m.y, 0.75)]
        return [Disc(m.x + a * math.cos(psi), m.y + a * math.sin(psi), 0.3) for a in (-0.5, 0.0, 0.5)]

    # -- map -------------------------------------------------------------------------------------------------------
    def unseen(self, age: float) -> float:
        """How far boat and map may have parted since an object was last seen: GNSS wanders while the map stays put."""
        g = self.cfg['control']['map_drift']
        return min(g['max_m'], g['base_m'] * min(1.0, age) + g['rate_mps'] * age)

    def discs(self, ctx: Context, side: Optional[Callable[[Landmark], int]] = None, ignore: Iterable[int] = (), stale: bool = False) -> list[Disc]:
        """Landmarks as planner obstacles. A recognised dock becomes pier and fingers; its lamps and signs are not floats.
        stale widens what has been out of view, see unseen(), and vessels, whose range is only good to 15 %."""
        dock = self.dock
        out = dock.discs() if dock else []
        for m in ctx.landmarks:
            if m.id in ignore or m.kind == Kind.LIGHT or not self.solid(m, ctx.t) or (dock and dock.covers(m)):
                continue
            if m.kind == Kind.DOCK:
                out.append(Disc(m.x, m.y, 1.2))                  # part of a dock whose direction is not known yet
            else:
                own = self._shape(m, side(m) if side else FREE)
                for d in own if stale else ():
                    d.r += self.unseen(ctx.t - m.t_last) + (min(m.sigma, 0.5) if m.kind == Kind.VESSEL else 0.0)
                out += own
        return out + [Disc(m.x, m.y, m.radius) for m in ctx.obstacles]

    # -- motion ----------------------------------------------------------------------------------------------------
    def _beside(self, x: float, y: float, discs: list) -> tuple[float, float]:
        """A goal on top of an object, or too close for the hull to stop there, is moved to where the boat fits."""
        for _ in range(4):
            gap, d = min(((math.hypot(d.x - x, d.y - y) - d.r, d) for d in discs), key=lambda p: p[0], default=(math.inf, None))
            if gap >= self.ROOM:
                break
            a = math.atan2(y - d.y, x - d.x)
            x, y = d.x + (d.r + self.ROOM + 0.02) * math.cos(a), d.y + (d.r + self.ROOM + 0.02) * math.sin(a)
        return x, y

    def goto(self, ctx: Context, x: float, y: float, speed: float, psi: Optional[float] = None, end_speed: float = 0.0,
             tol: float = 0.35, discs: Optional[list] = None, rules=None) -> tuple[Command, bool]:
        """Drive to a point around everything on the map; within 1.2 m of a goal that has a heading, switch to DP.
        `rules` is any value that forces a new plan when it changes (e.g. the set of buoy colours)."""
        nav = ctx.nav
        discs = self.discs(ctx, stale=True) if discs is None else discs
        if psi is None:
            x, y = self._beside(x, y, discs)
        d = math.hypot(x - nav.x, y - nav.y)
        if psi is not None and d < 1.2:
            self.follower = None
            there = d < tol and abs(wrap(psi - nav.psi)) < 0.15
            return self.motion.hold(nav, x, y, psi, ctx.dt), there
        if d < tol:
            return self.motion.hold(nav, x, y, nav.psi if psi is None else psi, ctx.dt), True
        moved = self._goal is None or math.hypot(x - self._goal[0], y - self._goal[1]) > 0.4
        if self.follower is None or moved or rules != self._key or ctx.t - self._t_plan > self.REPLAN_S:
            keep = self.follower is not None and not moved
            plan = self.planner.plan((nav.x, nav.y), (x, y), discs, self.fence, self.plan.path if keep and self.plan else None)
            self._t_plan, self._goal, self._key = ctx.t, (x, y), rules
            if plan is not None:
                self.plan = plan
                self.follower = PathFollower(plan.path, self.cfg, speed, end_speed)
            elif self.follower is None:                          # boxed in: wait for the map to change
                return self.motion.hold(nav, nav.x, nav.y, nav.psi, ctx.dt), False
        v = speed
        if self.plan and self.plan.clearance < self.cfg['planner']['boat_radius'] + 0.2:
            v = min(v, 0.6)                                      # a tight spot on this route
        return self.follower.step(nav, self.motion, ctx.dt, v), False

    def stop(self, ctx: Context) -> Command:
        """Hold position where the boat comes to rest from its present speed. The first call fixes the spot."""
        if self._key != 'stop':
            n, c, s = ctx.nav, math.cos(ctx.nav.psi), math.sin(ctx.nav.psi)
            k = 0.5 * math.hypot(n.u, n.v) / self.cfg['control']['accel_max']['surge']
            self._key, self._goal = 'stop', (n.x + k * (c * n.u - s * n.v), n.y + k * (s * n.u + c * n.v), n.psi)
            self.follower = None
        return self.motion.hold(ctx.nav, *self._goal, ctx.dt)


class Looks:
    """What the last frames said about each landmark, one entry per frame, assigned from where the boat was at capture time.

    The map's fused colour answers "which colour, if any" but not "how many frames could not tell": a white ball is reported
    as UNKNOWN, and one burst of misreads would then make it, say, blue. Behaviours that commit to a colour count here."""
    KEEP = 60

    def __init__(self):
        self.of: dict = {}                       # landmark id -> deque of (time, colour, light)
        self._pose: deque = deque(maxlen=20)

    def update(self, ctx: Context) -> None:
        n = ctx.nav
        self._pose.append((ctx.t, n.x, n.y, n.psi))
        lamps = [m for m in ctx.landmarks if m.kind in LAMPS and m.slip is None]
        for d in ctx.detections:
            if d.kind not in LAMPS or d.slip is not None or not lamps:
                continue
            _, x, y, psi = self.pose_at(d.t)
            c, s = math.cos(psi + d.bearing), math.sin(psi + d.bearing)
            best, hit = 1.0, None
            for m in lamps:                      # bearing is good, range is not: compare them separately
                dx, dy = m.x - x, m.y - y
                miss = abs(c * dy - s * dx) / 0.6 + abs(math.hypot(dx, dy) - d.range) / (0.6 + 0.2 * d.range)
                if miss < best:
                    best, hit = miss, m
            if hit is not None:
                self.of.setdefault(hit.id, deque(maxlen=self.KEEP)).append((d.t, d.color, d.light))

    def pose_at(self, t: float) -> tuple:
        """(time, x, y, psi) of the boat when a frame was taken."""
        return min(self._pose, key=lambda p: abs(p[0] - t))

    def share(self, m: Landmark, color: Color, n: int = 20, least: int = 6) -> float:
        """Fraction of the last n frames of this object that showed `color`; 0 with fewer than `least` frames."""
        r = [c for _, c, _ in self.of.get(m.id, ())][-n:]
        return r.count(color) / len(r) if len(r) >= least else 0.0


class Turns:
    """How far the line of sight from each float to the boat has turned (clockwise, rad) since restart(): the measure of having
    gone round it, or by it on one side. Counted step by step from relative positions, also while another task is driving.
    Working it out afterwards from the sailed track would go wrong: within minutes GNSS drifts by more than the distance at which
    buoys are passed, so an old track does not fit the present map."""

    def __init__(self):
        self.track: list = []                    # x, y every 0.25 m since restart()
        self._at: dict = {}                      # landmark id -> [x, y, bearing float to boat, turned, id under which first seen, low, high]

    def restart(self) -> None:
        self.track, self._at = [], {}

    def update(self, ctx: Context) -> None:
        n, now = ctx.nav, {m.id for m in ctx.landmarks}
        for m in ctx.landmarks:
            if m.kind not in LAMPS or m.slip is not None:
                continue
            ang, k = math.atan2(n.y - m.y, n.x - m.x), self._at.get(m.id)
            if k is None:
                # the tracker may drop a float while we are away and find it again under a new id
                old = min((i for i in self._at if i not in now), key=lambda i: math.hypot(self._at[i][0] - m.x, self._at[i][1] - m.y), default=None)
                if old is not None and math.hypot(self._at[old][0] - m.x, self._at[old][1] - m.y) < 2.5:
                    k = self._at.pop(old)
                else:                            # new: this once the track is all there is, and it is recent
                    t = np.array(self.track + [(n.x, n.y)])
                    a = np.unwrap(np.arctan2(t[:, 1] - m.y, t[:, 0] - m.x))
                    a -= a[0]
                    k = [m.x, m.y, ang, float(a[-1]), m.id, float(a.min()), float(a.max())]
                self._at[m.id] = k
            k[3] += wrap(ang - k[2])
            k[0], k[1], k[2] = m.x, m.y, ang
            k[5], k[6] = min(k[5], k[3]), max(k[6], k[3])
        if not self.track or math.hypot(n.x - self.track[-1][0], n.y - self.track[-1][1]) > 0.25:
            self.track.append((n.x, n.y))

    def of(self, m) -> float:
        return self._at[m.id][3] if m.id in self._at else 0.0

    def range(self, m) -> tuple:
        """(turned, lowest, highest) since restart()"""
        k = self._at.get(m.id)
        return (k[3], k[5], k[6]) if k else (0.0, 0.0, 0.0)

    def first_id(self, m) -> int:
        return self._at[m.id][4] if m.id in self._at else m.id


class LookAround:
    """Turn a full circle to refresh the map, at the nearest spot where bow and stern can swing without touching anything.

    `undecided` (optional) tells whether something now in view needs a longer look; the turn pauses for it."""
    PAUSE_S = 4.0

    def __init__(self, skills: Skills, rate: float = 0.6, undecided: Optional[Callable[[Context], Optional[Landmark]]] = None):
        self.k, self.rate, self.undecided = skills, rate, undecided      # 0.6 rad/s keeps every object in view for about 23 frames
        self._paused = 0.0
        h = skills.cfg['design']['hull']
        self.room = math.hypot(h['loa'] / 2, h['overall_beam'] / 2) + 0.4
        self.spot: Optional[tuple] = None
        self.turned = 0.0
        self._psi: Optional[float] = None

    def step(self, ctx: Context, discs: Optional[list] = None) -> tuple[Command, bool]:
        """Returns done after a full turn. The caller may stop earlier when it has seen what it needs."""
        n = ctx.nav
        near = self.k.discs(ctx, stale=True)
        discs = near if discs is None else discs
        free = lambda x, y: min((math.hypot(d.x - x, d.y - y) - d.r for d in near), default=9.0)
        if self.spot is None or free(*self.spot) < self.room - 0.25:
            ring = [(n.x, n.y)] + [(n.x + r * math.cos(a), n.y + r * math.sin(a)) for r in (0.5, 1.0, 1.5, 2.2, 3.0) for a in np.arange(0, 6.2, 0.52)]
            self.spot = next((p for p in ring if free(*p) >= self.room), None) or max(ring, key=lambda p: free(*p))
        x, y = self.spot
        if math.hypot(x - n.x, y - n.y) > 0.5 and self._psi is None:
            return self.k.goto(ctx, x, y, 0.6, tol=0.45, discs=discs)[0], False
        if self._psi is not None:
            self.turned += wrap(n.psi - self._psi)
        self._psi = n.psi
        self.k.follower = None
        ex, ey, g = x - n.x, y - n.y, self.k.motion.c['kp_pos']
        rate = self.rate
        if self.undecided and self.undecided(ctx) and self._paused < self.PAUSE_S:
            rate, self._paused = 0.0, self._paused + ctx.dt
        else:
            self._paused = max(0.0, self._paused - ctx.dt)
        return self.k.motion.move(n, g * ex, g * ey, n.psi + rate / self.k.motion.c['kp_psi'], ctx.dt), abs(self.turned) > 2 * math.pi


class ColorLog:
    """Which colour each light shows, decided slowly enough to survive misreads and fast enough to notice a change.

    A burst of misreads can make a dark light look blue for a second, now and then for two or three. Acting on that would mean
    circling the wrong buoy, so a known colour is only replaced after most of a window of frames agree on another one. How long
    the window is depends on what the rules allow: EXIT moves at the Advanced tier, up to two other lights change as well at the
    Disruptive tier, and a change that cannot happen is taken for our own first mistake. The map's own colour is
    not used because it says neither how fresh its evidence is nor whether the last frames contradict it. `undecided` is
    the other half of the design: while recent frames contradict the known colour, the boat keeps the light in view.
    Changes found within EVENT_S of each other are one event: the lights switched together and we notice them one by one. Only a
    light seen switching gives a new time: the earlier "event" was then a mistake of ours."""
    EVENT_S = 25.0
    WINDOW = 24
    EXPECTED, POSSIBLE, IMPOSSIBLE = (19, 24), (28, 34), (34, 40)              # frames that agree, out of the last so many

    def __init__(self, looks: Looks, marker: Color, tier: Tier):
        self.looks, self.marker, self.tier = looks, marker, Tier(tier)
        self.color: dict = {}                    # id -> trusted colour
        self.t_change = -math.inf                # when the first sign of the last event was seen

    def _reads(self, m: Landmark, n: int = WINDOW) -> list:
        return [(t, c) for t, c, _ in self.looks.of.get(m.id, ()) if c != Color.UNKNOWN][-n:]

    def _evidence(self, a: Color, b: Color) -> tuple[int, int]:
        if self.tier == Tier.CORE:
            return self.IMPOSSIBLE
        if self.marker in (a, b):
            return self.EXPECTED
        return self.POSSIBLE if self.tier == Tier.DISRUPTIVE else self.IMPOSSIBLE

    @staticmethod
    def _onset(reads: list, color: Color) -> float:
        """When a light turned `color`: the split after which it is read most consistently. Not simply the first such read, which
        may be an old misread and would date the event before our last look around."""
        lead, best, at = 0, 0, reads[-1][0]
        for t, c in reversed(reads):
            lead += 1 if c == color else -1
            if lead >= best:
                best, at = lead, t
        return at

    def update(self, ctx: Context) -> list[Landmark]:
        """Returns the landmarks whose trusted colour is new or has just changed."""
        news = []
        for m in ctx.landmarks:
            r = self._reads(m)
            if not r:
                continue
            known = self.color.get(m.id)
            if known is None:
                top, k = Counter(c for _, c in r[-11:]).most_common(1)[0]
                if k < 9:
                    continue
            else:
                top = Counter(c for _, c in r).most_common(1)[0][0]
                if top == known:
                    continue
                need, n = self._evidence(known, top)
                r = self._reads(m, n)
                if sum(c == top for _, c in r) < need:
                    continue
                first = self._onset(r, top)
                old = [t for t, c in r if t < first and c == known]
                seen_live = old and first - old[-1] < 1.5        # we were looking when it switched, so this is when the event was
                if first > self.t_change + (3.0 if seen_live else self.EVENT_S) and need < self.IMPOSSIBLE[0]:
                    self.t_change = first
            self.color[m.id] = top
            news.append(m)
        return news

    def verified(self, m: Landmark) -> bool:
        """Seen clearly since the last event, and it looked as we remember it?"""
        r = [c for t, c in self._reads(m) if t >= self.t_change][-6:]
        return len(r) >= 5 and r.count(self.of(m)) >= 4

    def firm(self, m: Landmark) -> bool:
        """Enough evidence to circle it? While circling, a buoy is abeam and out of view, so a mistake would go unnoticed."""
        return [c for _, c in self._reads(m)].count(self.of(m)) >= 14

    def undecided(self, ctx: Context) -> Optional[Landmark]:
        """A light in view whose last frames contradict what we believe: the nearest one, if any."""
        def odd(m):
            r = [c for t, c in self._reads(m) if t > ctx.t - 1.0][-5:]
            return m.id in self.color and len(r) >= 3 and r.count(self.color[m.id]) <= len(r) - 3
        return min(filter(odd, ctx.landmarks), key=lambda m: dist(m, ctx.nav), default=None)

    def of(self, m: Landmark) -> Color:
        return self.color.get(m.id, Color.UNKNOWN)


class Circler:
    """Go to a buoy, drive around it bow-first until `sweep_deg` has been covered, and know when that is done."""

    def __init__(self, skills: Skills, direction: int, radius: float, sweep_deg: float, speed: float, r_min: float = 1.25):
        self.k, self.dir, self.R0, self.need = skills, direction, radius, math.radians(sweep_deg)
        self.speed, self.r_min = speed, r_min
        self.swept = 0.0
        self.radius = radius
        self._ang: Optional[float] = None

    def fit_radius(self, c, discs: list[Disc]) -> float:
        """Half way to the nearest neighbour at most, so the outer bow corner stays clear of it."""
        near = min((math.hypot(d.x - c.x, d.y - c.y) - d.r for d in discs if math.hypot(d.x - c.x, d.y - c.y) > 0.8), default=99.0)
        return max(self.r_min, min(self.R0, 0.5 * near))

    def join(self, c, frm) -> tuple[float, float]:
        """Point where the tangent from `frm` meets the circle on the correct side."""
        D, phi = math.hypot(frm.x - c.x, frm.y - c.y), math.atan2(frm.y - c.y, frm.x - c.x)
        a = phi + self.dir * math.acos(min(1.0, self.radius / max(D, 1e-6)))
        return c.x + self.radius * math.cos(a), c.y + self.radius * math.sin(a)

    def lost(self, ctx: Context, c) -> bool:
        """Too far out to be circling, e.g. after an urgent task elsewhere: approach again with the planner, start afresh."""
        return dist(ctx.nav, c) > self.radius + 2.5

    def step(self, ctx: Context, c, speed: Optional[float] = None) -> tuple[Command, bool]:
        n = ctx.nav
        ang = math.atan2(n.y - c.y, n.x - c.x)
        if self._ang is not None:
            self.swept += self.dir * wrap(ang - self._ang)
        self._ang = ang
        self.k.follower = None
        return self.k.motion.circle(n, c.x, c.y, self.radius, self.dir, speed or self.speed, ctx.dt), self.swept >= self.need


@dataclass
class DockModel:
    """Pose of the floating dock from its numbered signs and lamps: (x, y) on the pier face at slip 2, psi looking in."""
    x: float
    y: float
    psi: float
    n: int                                # numbered features used
    spread: float                         # distance between the outermost ones, 0 = heading comes from a prior only
    PITCH = 2.032; SLIP = 1.524; FINGER = 2.032; WALL = 0.508; PIER = 1.016        # m, 2026 handbook figure
    NEAR = 9.0                                                                   # m: half a dock, plus survey, GNSS and range errors
    SIGN = {Kind.DOCK: 0.55, Kind.BEACON: 0.15}                                  # m behind the pier face

    @classmethod
    def fit(cls, landmarks, near: Optional[tuple], prior: Optional[tuple] = None) -> Optional['DockModel']:
        """Weighted rigid registration. prior = (psi, sigma) from the pre-run survey or an earlier fit. Without a prior,
        two different slips are needed to get a direction. The floats of the sprint carry the numbers 1 to 3 as well: only what is
        close to the surveyed place belongs to the dock, and without a survey there must at least be a real dock sign."""
        pts = [(m, m.slip - 2) for m in landmarks if m.slip in (1, 2, 3) and m.kind in cls.SIGN and
               (near is None or math.hypot(m.x - near[0], m.y - near[1]) < cls.NEAR)]
        if not pts or (near is None and all(m.kind != Kind.DOCK for m, _ in pts)):
            return None
        spread = (max(b for _, b in pts) - min(b for _, b in pts)) * cls.PITCH
        if spread == 0 and prior is None:
            return None
        w = np.array([1.0 / (m.sigma ** 2 + 0.03 ** 2) for m, _ in pts])
        P = np.array([(m.x, m.y) for m, _ in pts])
        M = np.array([(cls.SIGN[m.kind], b * cls.PITCH) for m, b in pts])
        p0, m0 = w @ P / w.sum(), w @ M / w.sum()
        dP, dM = P - p0, M - m0
        cos = float((w * (dM * dP).sum(axis=1)).sum())
        sin = float((w * (dM[:, 0] * dP[:, 1] - dM[:, 1] * dP[:, 0])).sum())
        if prior is not None:
            cos += math.cos(prior[0]) / prior[1] ** 2; sin += math.sin(prior[0]) / prior[1] ** 2
        psi = math.atan2(sin, cos)
        c, s = math.cos(psi), math.sin(psi)
        return cls(float(p0[0] - (c * m0[0] - s * m0[1])), float(p0[1] - (s * m0[0] + c * m0[1])), psi, len(pts), spread)

    def at(self, a: float, b: float) -> tuple[float, float]:
        """Dock coordinates (a = into the dock from the pier face, b = to the right) to local x, y."""
        c, s = math.cos(self.psi), math.sin(self.psi)
        return self.x + c * a - s * b, self.y + s * a + c * b

    def inv(self, x: float, y: float) -> tuple[float, float]:
        c, s = math.cos(self.psi), math.sin(self.psi)
        dx, dy = x - self.x, y - self.y
        return c * dx + s * dy, -s * dx + c * dy

    def slip_b(self, slip: int) -> float:
        return (slip - 2) * self.PITCH

    def berthed(self, m) -> bool:
        a, b = self.inv(m.x, m.y)
        return -self.FINGER < a < 0.3 and abs(b) < 1.5 * self.PITCH

    def covers(self, m) -> bool:
        """Lamps and signs that belong to the dock rather than float next to it."""
        if m.kind == Kind.VESSEL:
            return False
        a, b = self.inv(m.x, m.y)
        return m.slip is not None or (-0.9 < a < 1.6 and abs(b) < 4.6)

    def discs(self) -> list[Disc]:
        out = [Disc(*self.at(0.5, b), 0.6) for b in np.linspace(-4.0, 4.0, 9)]
        for k in (-1.5, -0.5, 0.5, 1.5):
            out += [Disc(*self.at(-a, k * self.PITCH), 0.3) for a in (0.3, 1.1, 1.85)]
        return out


class LiveFix:
    """Where a target is according to the last half second of video, for aiming. The map averages over many seconds, during which
    GNSS drifts by more than the target is wide. A constant heading error cancels, because it enters again when we aim."""

    def __init__(self, looks: Looks, kind: Kind):
        self.looks, self.kind = looks, kind
        self.xy: Optional[tuple] = None
        self._t = -math.inf                      # capture time of the newest look used

    def update(self, ctx: Context, m) -> tuple[float, float]:
        for d in ctx.detections:
            if d.kind != self.kind or d.t <= self._t:
                continue
            _, x, y, psi = self.looks.pose_at(d.t)
            p = (x + d.range * math.cos(psi + d.bearing), y + d.range * math.sin(psi + d.bearing))
            if math.hypot(p[0] - m.x, p[1] - m.y) > 1.2:
                continue
            k = 1.0 if self.xy is None or d.t - self._t > 1.5 else 0.25
            self.xy = p if self.xy is None else (self.xy[0] + k * (p[0] - self.xy[0]), self.xy[1] + k * (p[1] - self.xy[1]))
            self._t = d.t
        return self.xy if self.xy is not None and ctx.t - self._t < 1.5 else (m.x, m.y)


def nozzle_at(x: float, y: float, psi: float, payload: dict) -> tuple[float, float]:
    """Where the nozzle is. design.yaml counts nozzle_y to port, the local frame has starboard on the right of north."""
    a, b, c, s = payload['nozzle_x'], -payload['nozzle_y'], math.cos(psi), math.sin(psi)
    return x + a * c - b * s, y + a * s + b * c


def aim(nav: NavState, x: float, y: float, cfg: dict) -> float:
    """Nozzle pan that points at (x, y), relative to the bow, uncorrected for wind."""
    px, py = nozzle_at(nav.x, nav.y, nav.psi, cfg['design']['payload'])
    return wrap(math.atan2(y - py, x - px) - nav.psi)


def refind(landmarks, last, kinds, reach: float = 1.5) -> Optional[Landmark]:
    """The same object in a newer map: by id, else the nearest of these kinds (the tracker may have re-created it)."""
    for m in landmarks:
        if m.id == last.id:
            return m
    near = [m for m in landmarks if m.kind in kinds and dist(m, last) < reach]
    return min(near, key=lambda m: dist(m, last), default=None)


NO_PAYLOAD = PayloadCommand()
