"""Task 2, Emergency Response Sprint, all tiers: START float, around the coloured ball, out of the field.

Core      START is the float with the green light; leave the field anywhere.
Advanced  same, but leave past the float that carries the active pinger.
Disruptive START and END are both known only from the pinger, one at a time.
"""
from __future__ import annotations
import math
from typing import Optional

import numpy as np

from helm.control import wrap
from helm.mission.pinger import PingerMap
from helm.mission.planner import FREE, OPEN
from helm.mission.skills import LAMPS, NO_PAYLOAD, Circler, LookAround, Point, Skills, dist, refind
from helm.types import Color, Command, Context, Kind, Landmark, PayloadCommand, Report, Status, TaskId, Tier


class Sprint:
    task = TaskId.SPRINT
    SIGMA_FIELD = 2.0                            # m, survey of the field and GNSS together

    def __init__(self, cfg: dict, skills: Skills, brief: dict, tier=Tier.CORE):
        self.c, self.k, self.brief, self.tier = cfg, skills, brief, Tier(tier)
        self.m, self.v = cfg['mission']['sprint'], cfg['mission']['speed']
        self.target_color = Color(brief['target_color'])
        self.reset()

    def reset(self) -> None:
        self.state = 'find_start'
        self.start: Optional[Landmark] = None
        self.target: Optional[Landmark] = None
        self.circler = self._circler()
        self.pings = PingerMap()
        self._leg = 0
        self._shift = (0.0, 0.0)                 # correction of the surveyed field position, in field axes
        self.look: Optional[LookAround] = LookAround(self.k)
        self._close_looks = 0                    # frames that showed START green from within 8 m
        self._stare = 0.0                        # s spent facing START because of too few of them
        self._refuted: list = []                 # places where a green float was mapped but is not
        self._out: list = []                     # points still to pass on the way out, not yet clipped to the fence
        self._gate: Optional[Landmark] = None    # END float
        self._t0 = None
        self._first = 0                          # number of pings heard before START
        self._judged: tuple = (None, ([], None, None))

    def _circler(self) -> Circler:
        """Direction 0: decided when the target is known."""
        return Circler(self.k, 0, self.m['loop_radius'], self.m['loop_sweep_deg'], self.v['transit'], 1.4)

    @property
    def busy(self) -> bool:
        """The clock runs from START to the edge of the field."""
        return self.state in ('to_target', 'loop', 'exit')

    def resume(self) -> None:
        """Start over at START: the old choice of buoys no longer fits a map that GNSS drift has moved."""
        self.reset()

    def step(self, ctx: Context) -> tuple[Command, PayloadCommand, Status]:
        if self.tier != Tier.CORE:
            self.pings.add(ctx)
        self._locate_field(ctx)
        if self.tier == Tier.DISRUPTIVE and self.state in ('to_target', 'loop'):
            posts, _, sure = self._judge(ctx)
            if sure is not None and dist(posts[sure], self.start) > 1.5:     # later pings prove that START was another float
                self.start, self.circler, self._t0, self._gate, self.state = posts[sure], self._circler(), None, None, 'to_start'
        cmd, done = getattr(self, '_' + self.state)(ctx)
        return cmd, NO_PAYLOAD, Status.DONE if done else Status.RUNNING

    # -- the field -------------------------------------------------------------------------------------------------
    def _local(self, p) -> tuple[float, float]:
        (x, y), psi = self.brief['field_hint'], self.brief['field_psi']
        dx, dy = p.x - x, p.y - y
        return math.cos(psi) * dx + math.sin(psi) * dy - self._shift[0], -math.sin(psi) * dx + math.cos(psi) * dy - self._shift[1]

    def _world(self, a: float, b: float) -> Point:
        (x, y), psi = self.brief['field_hint'], self.brief['field_psi']
        a, b = a + self._shift[0], b + self._shift[1]
        return Point(x + math.cos(psi) * a - math.sin(psi) * b, y + math.sin(psi) * a + math.cos(psi) * b)

    def _locate_field(self, ctx: Context) -> None:
        """The survey and GNSS are each off by metres, but all floats are inside the field or on its edge. Take the likeliest
        shift of the field that puts them there. A single float far outside is more likely not real than the survey that wrong."""
        self._shift = (0.0, 0.0)
        s = np.arange(-8.0, 8.05, 0.1)
        for _ in range(3):                                       # a corrected field can take in floats that were too far out
            own = [m for m in ctx.landmarks if m.kind in LAMPS and m.slip is None and m.hits >= 15 and self._here(m)]
            if own:
                old, new = self._shift, []
                for c, h, s0 in zip(zip(*map(self._local, own)), (0.5 * k for k in self.brief['field_size']), old):
                    outside = np.maximum(np.abs(np.array(c)[:, None] + s0 - s) - h, 0.0)
                    new.append(float(s[np.argmin((s / self.SIGMA_FIELD) ** 2 / 2 + np.minimum((outside / 0.4) ** 2 / 2, 3.0).sum(axis=0))]))
                self._shift = tuple(new)

    def _here(self, m) -> bool:
        """In or at the edge of this field, allowing for the survey error? Other tasks nearby have coloured floats too."""
        a, b = self._local(m)
        A, B = self.brief['field_size']
        return abs(a) < A / 2 + 5 and abs(b) < B / 2 + 5

    def _discs(self, ctx: Context) -> list:
        """Obstacles; a search or a detour must not end up going around one of the other balls."""
        own = self.target.id if self.target else None
        return self.k.discs(ctx, lambda m: OPEN if m.kind == Kind.BUOY and m.id != own else FREE, stale=True)

    def _posts(self, ctx: Context) -> list[Landmark]:
        """Numbered floats. An unlit one is often taken for the black ball, so at Disruptive every black object is a candidate."""
        out = [m for m in ctx.landmarks if m.kind == Kind.BEACON and m.slip is None and m.hits >= 6 and self._here(m)]
        if self.tier == Tier.DISRUPTIVE:
            out += [m for m in ctx.landmarks if m.kind == Kind.BUOY and m.color == Color.BLACK and m.hits >= 6 and self._here(m)]
        return out

    def _tour(self, ctx: Context) -> Command:
        """Something is missing from the map: look around here, then from the middle and from points around it. Turning on the spot
        never counts as going around a ball; a search pattern might."""
        a, b = (0.3 * s for s in self.brief['field_size'])
        legs = [(0, 0), (a, 0), (0, b), (-a, 0), (0, -b)]
        p = self._world(*legs[self._leg % len(legs)])
        if self.look is None:
            cmd, there = self.k.goto(ctx, p.x, p.y, self.v['transit'], tol=1.5, discs=self._discs(ctx))
            if there:
                self.look, self._leg = LookAround(self.k), self._leg + 1
            return cmd
        cmd, done = self.look.step(ctx)
        self.look = None if done else self.look
        return cmd

    def _judge(self, ctx: Context) -> tuple[list, Optional[int], Optional[int]]:
        """Which float is it? Before START (Disruptive only) the START float, after it END.
        Returns (candidates, the most likely one, the one that is beyond doubt); the last two are None while no float fits."""
        posts = self._posts(ctx)
        if self.state == 'exit':
            posts = [m for m in posts if dist(m, self.start) > 2.0]
        key = (len(self.pings.pings), len(posts), self.state)
        if key != self._judged[0]:                               # the evidence changes once per ping, not once per tick
            self._judged = (key, (posts, *self._weigh(posts)))
        return self._judged[1]

    def _weigh(self, posts: list) -> tuple[Optional[int], Optional[int]]:
        end = self.state == 'exit'
        if not posts or len(self.pings.pings) < 4 + (self._first if end else 0):
            return None, None
        if end:
            return self.pings.pick(self.pings.fixed(posts, self._world(0, 0), self._first), 10.0)
        # Under way, "the pinger moved on to END when we passed START" and "it is still at a START we have not reached" explain the
        # new pings equally well. Only the few pings from before tell them apart, so a small error of the map must not decide it.
        ratio = 500.0 if self.state in ('to_target', 'loop') else 20.0
        return self.pings.pick(self.pings.hop(posts, self._world(0, 0), self.c['assume']['sprint_start_radius_m']), ratio)

    def _seek(self, ctx: Context) -> Command:
        """The pings fit no float on the map: go where they point and look around there."""
        p = self.pings.locate(self._world(0, 0), self._first if self.state == 'exit' else 0)
        if self.look is None:
            if p is None:
                return self.k.stop(ctx)
            a, b = self._local(Point(*p))                        # stay in the field: leaving it ends the run
            A, B = (0.5 * s - 1.0 for s in self.brief['field_size'])
            p = self._world(min(max(a, -A), A), min(max(b, -B), B))
            cmd, there = self.k.goto(ctx, p.x, p.y, self.v['transit'], tol=2.0, discs=self._discs(ctx))
            self.look = LookAround(self.k) if there else None
            return cmd
        cmd, done = self.look.step(ctx)
        self.look = None if done else self.look
        return cmd

    # -- START -----------------------------------------------------------------------------------------------------
    def _is_green(self, m) -> bool:
        """By the vote of the last 4 s. The map follows a light that changes, so half a second of misreads turns it black there."""
        return self.k.looks.share(m, Color.GREEN, 40, 12) >= 0.4

    def _find_start(self, ctx: Context):
        if self.look is not None and self.look.turned == 0:      # begin the look around towards the field
            c = self._world(0, 0)
            self.look.rate = math.copysign(self.look.rate, wrap(math.atan2(c.y - ctx.nav.y, c.x - ctx.nav.x) - ctx.nav.psi))
        if self.tier == Tier.DISRUPTIVE:
            posts, i, _ = self._judge(ctx)
            if i is None:
                return self._seek(ctx), False
            self.start = posts[i]                                # act on the best guess; _to_start and step() correct it
        else:
            green = [m for m in self._posts(ctx) if self._is_green(m) and all(dist(m, p) > 1.5 for p in self._refuted)]
            if not green:                                        # look before driving: START is close, but maybe not in view
                return self._tour(ctx), False
            # the numbered floats stand at the edge of the field; a misread ball stands inside it
            A, B = (0.5 * s for s in self.brief['field_size'])
            inside = lambda m: min(A - abs(self._local(m)[0]), B - abs(self._local(m)[1]))
            self.start = max(green, key=lambda m: min(m.hits, 40) - 6 * max(0.0, inside(m) - 3))
            self._close_looks, self._stare = 0, 0.0
        self.state = 'to_start'
        return self._to_start(ctx)

    def _to_start(self, ctx: Context):
        s = refind(ctx.landmarks, self.start, LAMPS)
        if self.tier == Tier.DISRUPTIVE:                         # keep checking the choice while driving there
            posts, _, sure = self._judge(ctx)
            if sure is not None and s is not None and dist(posts[sure], s) > 1.5:
                s = posts[sure]
        elif s is not None and s.t_last > ctx.t - 1.0 and not self._is_green(s) and len(self.k.looks.of.get(s.id, ())) >= 12:
            s = None
        elif s is not None:
            self._close_looks += ctx.t - s.t_last < 0.6 and dist(s, ctx.nav) < 8.0
        if s is None:
            self.state = 'find_start'
            return self.k.stop(ctx), False
        self.start = s
        # pass beside it on the way to the target (or the middle of the field) instead of stopping at it
        t = self._find_target(ctx) or self._world(0, 0)
        d = max(dist(t, s), 1e-6)
        off = self.m['start_pass_m']
        side = 1 if (ctx.nav.x - s.x) * -(t.y - s.y) + (ctx.nav.y - s.y) * (t.x - s.x) > 0 else -1
        gx, gy = s.x - side * off * (t.y - s.y) / d, s.y + side * off * (t.x - s.x) / d
        cmd, there = self.k.goto(ctx, gx, gy, self.v['transit'], end_speed=self.v['transit'], tol=0.7)
        if (there or self._stare) and self.tier != Tier.DISRUPTIVE and self._close_looks < 10:
            brg = math.atan2(s.y - ctx.nav.y, s.x - ctx.nav.x)   # hardly seen on the way here: face it before judging
            self._stare += ctx.dt if abs(wrap(brg - ctx.nav.psi)) < 0.4 else 0.2 * ctx.dt
            if self._stare < 2.0:
                return self.k.motion.hold(ctx.nav, ctx.nav.x, ctx.nav.y, brg, ctx.dt), False
            self._refuted.append(Point(s.x, s.y))                # a reflection on the map: nothing green there from close by
            self.state = 'find_start'
        elif there:
            self._t0 = ctx.t
            self.k.turns.restart()
            ctx.report(Report('gate', ctx.t, {'event': 'start', 'x': s.x, 'y': s.y}))
            self._first = len(self.pings.pings) if self.tier == Tier.DISRUPTIVE else 0
            self.state, self.look = 'to_target', None
        return cmd, False

    # -- target ----------------------------------------------------------------------------------------------------
    def _find_target(self, ctx: Context) -> Optional[Landmark]:
        """The ball that shows our colour in most frames. Half is enough at long range, where many frames cannot tell, but it
        must be half of a second or more: misreads come in bursts, and once circling the ball is out of view."""
        t = [(self.k.looks.share(m, self.target_color, 40, 12), m) for m in ctx.landmarks if m.kind == Kind.BUOY and m.hits >= 6 and self._here(m)]
        return max((k for k in t if k[0] >= 0.5), key=lambda k: k[0], default=(0, None))[1]

    def _to_target(self, ctx: Context):
        t = self._find_target(ctx)
        if t is None:
            return self._tour(ctx), False
        if self.circler.dir == 0 or dist(ctx.nav, t) > self.m['loop_radius'] + 2.5:
            self.circler.dir = self._direction(ctx, t)
        self.target = t
        discs = self._discs(ctx)
        self.circler.radius = self.circler.fit_radius(t, discs)
        gx, gy = self.circler.join(t, ctx.nav)
        cmd, there = self.k.goto(ctx, gx, gy, self.v['sprint'], end_speed=self.v['transit'], tol=0.8, discs=discs)
        if there or dist(ctx.nav, t) < self.circler.radius + 0.3:
            self.state = 'loop'
            ctx.report(Report('object', ctx.t, {'color': t.color.value, 'x': t.x, 'y': t.y, 'id': t.id}))
        return cmd, False

    def _direction(self, ctx: Context, t: Landmark) -> int:
        """Either way round will do. Take the one whose last quarter lies further from the edge of the field: with a ball next to
        the edge the other one has the boat outside just when the loop is complete, which a judge can take for leaving there."""
        phi = math.atan2(ctx.nav.y - t.y, ctx.nav.x - t.x)
        def depth(way: int) -> float:
            ends = [phi + way * math.radians(k) for k in (240, 270, 300, 330)]       # the loop begins up to 60 deg after the line of approach
            local = [self._local(Point(t.x + self.m['loop_radius'] * math.cos(a), t.y + self.m['loop_radius'] * math.sin(a))) for a in ends]
            return min(4.0, *(h / 2 - abs(c) for ab in local for c, h in zip(ab, self.brief['field_size'])))
        way = self.circler.dir or self.m['loop_dir']
        return -way if depth(-way) > depth(way) + 0.4 else way

    def _loop(self, ctx: Context):
        t = refind(ctx.landmarks, self.target, LAMPS) or self.target
        # Same window as in _find_target: with two windows both tests can hold at once, for ever, as the ball is out of view here.
        if len(self.k.looks.of.get(t.id, ())) >= 12 and self.k.looks.share(t, self.target_color, 40, 12) < 0.35 and self.circler.swept < math.pi:
            self.circler, self.state = self._circler(), 'to_target'      # the first look was wrong
            return self.k.stop(ctx), False
        if self.circler.lost(ctx, t):
            self.circler, self.state = self._circler(), 'to_target'
            return self._to_target(ctx)
        self.target = t
        self.circler.radius = self.circler.fit_radius(t, self.k.discs(ctx))
        cmd, done = self.circler.step(ctx, t)
        if done:
            self.state, self.look = 'exit', None
        return cmd, False

    # -- way out ---------------------------------------------------------------------------------------------------
    def _exit(self, ctx: Context):
        """Leave at speed. The survey of the field and GNSS are both off by a metre or two, so go well past the edge."""
        n = ctx.nav
        a, b = self._local(n)
        A, B = (0.5 * s for s in self.brief['field_size'])
        over = self.m['exit_overrun_m']
        if self._out and (abs(a) > A + over or abs(b) > B + over or dist(n, self._inside(self._out[-1])) < 1.0):
            ctx.report(Report('gate', ctx.t, {'event': 'finish', 'elapsed': ctx.t - (self._t0 or ctx.t)}))
            return self.k.stop(ctx), True
        if self.tier == Tier.CORE:
            if not self._out:                                    # nearest edge, but not back past the target
                edge = [self._world(sa * (A + over + 1), f * B) for sa in (-1, 1) for f in (-0.7, 0, 0.7)] + \
                       [self._world(f * A, sb * (B + over + 1)) for sb in (-1, 1) for f in (-0.7, 0, 0.7)]
                self._out = [min(map(self._inside, edge), key=lambda p: dist(p, n) - 0.3 * dist(p, self.target) + 4 * self._short(p))]
        elif self._gate is None or abs(a) < A and abs(b) < B:    # until we are out, keep checking which float it is and where
            posts, best, i = self._judge(ctx)
            if best is None:                                     # by now the pings fit none of the floats on the map
                self._gate, self._out = None, []
            if i is None and self._gate is None:                 # not sure yet: close in, bearings from new places help
                return self._seek(ctx), False
            e = posts[i] if i is not None else refind(posts, self._gate, LAMPS) or self._gate
            if self._gate is not None and dist(e, self._gate) < 2.0:       # the same float, better known from close by
                dx, dy = e.x - self._gate.x, e.y - self._gate.y
                self._gate, self._out = e, [Point(p.x + dx, p.y + dy) for p in self._out]
            else:                                                # a new answer: plan the way out
                self._gate = e
                ea, eb = self._local(e)
                # leave straight across the nearest edge, passing END on the side we come from
                side = self.m['end_pass_m']
                la, lb = ea + math.copysign(side, a - ea), eb + math.copysign(side, b - eb)
                # END stands at the edge: if it is further out than we believe the edge to be, the survey is wrong, not END
                oa, ob = math.copysign(max(A, abs(ea)) + over + 1, ea), math.copysign(max(B, abs(eb)) + over + 1, eb)
                ways = [(A - abs(ea), (ea, lb), (oa, lb)), (B - abs(eb), (la, eb), (la, ob))]
                ways = [(d + 2 * self._short(self._inside(self._world(*q))), self._world(*p), self._world(*q)) for d, p, q in ways]
                self._out = list(min(ways, key=lambda w: w[0])[1:])
        if len(self._out) > 1 and dist(n, self._inside(self._out[0])) < 1.2:
            self._out = self._out[1:]
        p = self._inside(self._out[0])
        corner = len(self._out) > 1                              # the way out turns there, right next to END
        return self.k.goto(ctx, p.x, p.y, self.v['sprint'], end_speed=self.v['circle' if corner else 'transit'], tol=0.8, discs=self._discs(ctx))[0], False

    def _short(self, p: Point) -> float:
        """How far a point of the way out falls short of the intended distance past the edge of the field."""
        a, b = self._local(p)
        A, B = self.brief['field_size']
        return max(0.0, self.m['exit_overrun_m'] - max(abs(a) - A / 2, abs(b) - B / 2))

    def _inside(self, p: Point) -> Point:
        """Clip to the course fence."""
        f = self.k.fence
        return p if f is None else Point(min(max(p.x, f[0]), f[1]), min(max(p.y, f[2]), f[3]))
