"""Task 1, Safe Passage, all tiers: circle ENTRY clockwise, thread the field, circle EXIT counterclockwise.

The tiers differ only in what the lights do meanwhile, so one behaviour serves all three: it always steers for the blue light
that is lit now and always applies the colours that are lit now. A buoy that has been passed keeps the side it was passed on;
a later colour change of it is irrelevant and must not send the boat back.

The camera sees 80 degrees, so a light can change behind the boat's shoulder. When any light changes at a tier where they do,
or when EXIT is dark, the boat stops where it has room, turns once, and only then goes on with a map it can trust.
"""
from __future__ import annotations
import math
from typing import Optional

import numpy as np

from helm.control import wrap
from helm.mission.planner import FREE, PORT, STARBOARD
from helm.mission.skills import LAMPS, NO_PAYLOAD, Circler, ColorLog, LookAround, Point, Skills, dist, refind
from helm.types import Color, Command, Context, Landmark, PayloadCommand, Report, Status, TaskId, Tier


class SafePassage:
    task = TaskId.SAFE_PASSAGE

    def __init__(self, cfg: dict, skills: Skills, brief: dict, tier=Tier.CORE):
        self.c, self.k, self.brief = cfg, skills, brief
        self.tier = Tier(tier)
        self.m = cfg['mission']['safe_passage']
        self.v = cfg['mission']['speed']
        self.marker = Color(cfg['assume']['passage_marker_color'])
        self.reset()

    def reset(self) -> None:
        self.state = 'find_entry'
        self.entry: Optional[Landmark] = None
        self.exit: Optional[Landmark] = None
        self.circler: Optional[Circler] = None
        self._stared = 0.0                       # s spent looking at lights that seem to have changed
        self.passed: dict = {}                   # buoy -> (side it was passed on, its colour then)
        self._closest: dict = {}                 # buoy -> smallest distance so far
        self.log = ColorLog(self.k.looks, self.marker, self.tier)
        self.look: Optional[LookAround] = None
        self._looked = -math.inf                 # when the last full look ended
        self._view = 0                           # next viewpoint to search from
        self._away: Optional[tuple] = None       # where to go after the EXIT circle

    def _here(self, m) -> bool:
        """Belongs to this field, not to the next task? The surveyed centre can be 5 m out, ENTRY has been measured."""
        return dist(m, Point(*self.brief['field_hint'])) < 18.0 or self.entry is not None and dist(m, self.entry) < 23.0

    @property
    def busy(self) -> bool:
        """Between the two circles a detour would count as part of the route."""
        return self.state in ('transit', 'circle_exit', 'move_on')

    def resume(self) -> None:
        """Start over at ENTRY: the old choice of buoys no longer fits a map that GNSS drift has moved."""
        self.reset()

    # -- step ------------------------------------------------------------------------------------------------------
    def step(self, ctx: Context) -> tuple[Command, PayloadCommand, Status]:
        self._watch(ctx)
        cmd, done = getattr(self, '_' + self.state)(ctx)
        return cmd, NO_PAYLOAD, Status.DONE if done else Status.RUNNING

    def _watch(self, ctx: Context) -> None:
        for m in self.log.update(ctx):
            ctx.report(Report('object', ctx.t, {'color': self.log.of(m).value, 'x': m.x, 'y': m.y, 'id': m.id}))

    def _markers(self, ctx: Context) -> list[Landmark]:
        return [m for m in ctx.landmarks if m.kind in LAMPS and m.slip is None and self.log.of(m) == self.marker and self._here(m)]

    def _circler(self, direction: int) -> Circler:
        return Circler(self.k, direction, self.m['circle_radius'], self.m['circle_sweep_deg'], self.v['circle'], self.m['circle_radius_min'])

    # -- ENTRY -----------------------------------------------------------------------------------------------------
    def _find_entry(self, ctx: Context):
        hint = Point(*self.brief['entry_hint'])
        near = [m for m in self._markers(ctx) if dist(m, hint) < 7.0]
        if near:
            self.entry = min(near, key=lambda m: dist(m, hint))
            self.circler, self.look = self._circler(+1), None
            self.state = 'to_entry'
            return self._to_entry(ctx)
        # stand off from the hint and look towards it, then search around it
        if dist(ctx.nav, hint) > 6.0:
            return self.k.goto(ctx, hint.x, hint.y, self.v['transit'], tol=5.5)[0], False
        self.look = self.look or LookAround(self.k, undecided=self.log.undecided)
        cmd, done = self.look.step(ctx)
        if done:                                                 # nothing blue in sight: look again from the other side of the hint
            self.look = None
            a = math.atan2(ctx.nav.y - hint.y, ctx.nav.x - hint.x) + 2.0
            self.brief = {**self.brief, 'entry_hint': (hint.x + 3 * math.cos(a), hint.y + 3 * math.sin(a))}
        return cmd, False

    def _to_entry(self, ctx: Context):
        e = refind(ctx.landmarks, self.entry, LAMPS)
        if e is None or self.log.of(e) not in (self.marker, Color.UNKNOWN):
            self.state = 'find_entry'                            # it was something else
            return self.k.stop(ctx), False
        # One light can be on the map twice when its first range was poor. No other light of this colour stands so close, so of
        # two take the one that is better known.
        self.entry = e = min((m for m in self._markers(ctx) if dist(m, e) < 3.0), key=lambda m: m.sigma, default=e)
        discs = self.k.discs(ctx)
        self.circler.radius = self.circler.fit_radius(e, discs)
        jx, jy = self.circler.join(e, ctx.nav)
        cmd, there = self.k.goto(ctx, jx, jy, self.v['transit'], end_speed=self.v['circle'], tol=0.7, discs=discs)
        if there or dist(ctx.nav, e) < self.circler.radius + 0.2:
            self.state = 'circle_entry'
        return cmd, False

    def _circle_entry(self, ctx: Context):
        e = self.entry = refind(ctx.landmarks, self.entry, LAMPS) or self.entry
        if self.circler.lost(ctx, e):
            self.circler, self.state = self._circler(+1), 'to_entry'
            return self._to_entry(ctx)
        self.circler.radius = self.circler.fit_radius(e, self.k.discs(ctx))
        cmd, done = self.circler.step(ctx, e)
        if self.circler.swept < 2 * math.pi:
            self.k.turns.restart()                               # the side rule applies from the completed circle on
        if done:
            ctx.report(Report('passage', ctx.t, {'event': 'entry', 'x': e.x, 'y': e.y}))
            self.state, self._looked = 'transit', ctx.t
            self.log.t_change = -math.inf                        # misreads before this point are no event, nor part of the next one
        return cmd, False

    # -- field -----------------------------------------------------------------------------------------------------
    def _side(self, m: Landmark) -> int:
        if self.k.turns.first_id(m) in self.passed:
            return self.passed[self.k.turns.first_id(m)][0]
        if not self._here(m) or (self.entry is not None and dist(m, self.entry) < 1.0):
            return FREE
        return {Color.RED: STARBOARD, Color.GREEN: PORT}.get(self.log.of(m), FREE)

    def _note_passed(self, ctx: Context) -> None:
        """A coloured buoy is behind us once the range has opened by a metre, it lies astern of the direction of travel (not of
        the bow: the boat also turns on the spot), and the line of sight has swung most of the way round."""
        n = ctx.nav
        far = [p for p in self.k.turns.track[-12:] if math.hypot(n.x - p[0], n.y - p[1]) > 1.0]
        if not far:
            return
        course = math.atan2(n.y - far[-1][1], n.x - far[-1][0])
        for m in ctx.landmarks:
            key = self.k.turns.first_id(m)
            if key in self.passed and self.log.of(m) != self.passed[key][1] and self.exit is not None and \
                    dist(m, self.exit) < dist(n, self.exit) - 1.0:
                del self.passed[key]                             # another rule now, and it still lies between us and EXIT
            if m.kind not in LAMPS or key in self.passed:
                continue
            d = dist(m, n)
            self._closest[key] = min(d, self._closest.get(key, math.inf))
            astern = abs(wrap(math.atan2(m.y - n.y, m.x - n.x) - course)) > math.radians(100)
            if self.log.of(m) in (Color.RED, Color.GREEN) and astern and d > self._closest[key] + 1.0:
                total = self.k.turns.of(m)
                side = STARBOARD if total > 0 else PORT
                repaired = self.k.plan is not None and self.k.plan.wrong == 0        # the route comes back and passes it properly
                if abs(total) > math.radians(75) and (side == self._side(m) or not repaired):
                    self.passed[key] = side, self.log.of(m)

    def _pick_exit(self, ctx: Context) -> Optional[Landmark]:
        """The lit marker that is not ENTRY. If two look lit, one is a stale memory: take the one seen most recently."""
        c = [m for m in self._markers(ctx) if dist(m, self.entry) > 6.0]
        if not c:
            return None
        newest = max(m.t_last for m in c)
        fresh = [m for m in c if m.t_last > newest - 1.0]
        old = [m for m in fresh if self.exit is not None and m.id == self.exit.id]
        return old[0] if old else min(fresh, key=lambda m: dist(m, ctx.nav))

    def _must_look(self, ctx: Context) -> bool:
        """Lights ahead may have changed unseen: some light did change, and others nearby have not been looked at since."""
        if self.tier == Tier.CORE or self.log.t_change < self._looked:
            return False
        if self.exit is None:
            return True
        return any(m.kind in LAMPS and self.k.turns.first_id(m) not in self.passed and not self.log.verified(m) and dist(m, ctx.nav) < 12.0 and
                   m.id in self.log.color and self._here(m) and dist(m, self.entry) > 1.0 for m in ctx.landmarks)

    def _viewpoint(self, ctx: Context, discs) -> tuple[float, float]:
        """Places to search for EXIT from: the far end of the field first, then its flanks."""
        e, h = self.entry, Point(*self.brief['field_hint'])
        L, psi = min(max(2 * dist(e, h), 13.0), 20.0), math.atan2(h.y - e.y, h.x - e.x)
        a, b = ((L - 3, 0), (L - 3, 5), (L - 3, -5), (L / 2, 5), (L / 2, -5), (L + 3, 0))[self._view % 6]
        best = [(a + da, b + db) for da in (0, -1.5, 1.5) for db in (0, -1.5, 1.5)]      # shift off any buoy that is in the way
        pts = [(e.x + math.cos(psi) * p - math.sin(psi) * q, e.y + math.sin(psi) * p + math.cos(psi) * q) for p, q in best]
        return next((p for p in pts if all(math.hypot(d.x - p[0], d.y - p[1]) > 1.8 + d.r for d in discs)), pts[0])

    def _transit(self, ctx: Context):
        n = ctx.nav
        self._note_passed(ctx)
        discs = self.k.discs(ctx, self._side)
        rules = tuple(sorted((round(d.x), round(d.y), d.side) for d in discs if d.side))
        had, self.exit = self.exit, self._pick_exit(ctx)
        gone = had is not None and self.exit is None             # it went dark, or the map dropped it: look here before going elsewhere
        if self.look is not None or gone or self._must_look(ctx):
            self.look = self.look or LookAround(self.k, undecided=self.log.undecided)
            cmd, done = self.look.step(ctx, discs)
            if done or (self.exit is not None and not self._must_look(ctx)):
                self.look, self._looked = None, ctx.t
            return cmd, False
        speed, odd = self.v['field'], self.log.undecided(ctx)
        self._stared = self._stared + ctx.dt if odd else max(0.0, self._stared - 0.3 * ctx.dt)
        if odd and self.tier != Tier.CORE and self._stared < self.m['stare_s'] and self.k.turns.first_id(odd) not in self.passed and dist(odd, n) < 10.0:
            return self.k.motion.hold(n, n.x, n.y, math.atan2(odd.y - n.y, odd.x - n.x), ctx.dt), False      # keep it in view until we know
        if odd:
            speed = self.m['speed_changed']
        if self.exit is None:
            gx, gy = self._viewpoint(ctx, discs)
            cmd, there = self.k.goto(ctx, gx, gy, speed, discs=discs, rules=rules, tol=0.8)
            if there:
                self._view += 1
                self.look = LookAround(self.k, undecided=self.log.undecided)
            return cmd, False
        x = self.exit
        if self.circler.dir > 0:
            self.circler = self._circler(-1)
        self.circler.radius = self.circler.fit_radius(x, discs)
        # aim the tangent from where the route really arrives, not from where the boat is now
        frm = Point(n.x, n.y)
        if self.k.plan is not None and self.k.follower is not None:
            out = [p for p in self.k.plan.path if math.hypot(p[0] - x.x, p[1] - x.y) > 4.0]
            if out and dist(n, x) > 4.0:
                frm = Point(*out[-1])
        gx, gy = self.circler.join(x, frm)
        cmd, there = self.k.goto(ctx, gx, gy, speed, end_speed=self.v['circle'], tol=0.6, discs=discs, rules=rules)
        if there and not self.log.firm(x):                       # stop and look at it until we are sure
            return self.k.motion.hold(n, n.x, n.y, math.atan2(x.y - n.y, x.x - n.x), ctx.dt), False
        if there:
            self.state = 'circle_exit'
        return cmd, False

    def _circle_exit(self, ctx: Context):
        x = refind(ctx.landmarks, self.exit, LAMPS) or self.exit
        if self.log.of(x) not in (self.marker, Color.UNKNOWN) and self.circler.swept < math.pi:       # it went out: EXIT has moved
            self.circler, self.state = self._circler(-1), 'transit'
            return self.k.stop(ctx), False
        if self.circler.lost(ctx, x):
            self.circler, self.state = self._circler(-1), 'transit'
            return self._transit(ctx)
        self.exit = x
        self.circler.radius = self.circler.fit_radius(x, self.k.discs(ctx))
        cmd, done = self.circler.step(ctx, x)
        if done:
            ctx.report(Report('passage', ctx.t, {'event': 'exit', 'x': x.x, 'y': x.y}))
            self.state = 'move_on'
        return cmd, False

    def _move_on(self, ctx: Context):
        """Leave EXIT well behind before the next task may stop or turn: it has been out of view for the whole circle."""
        n, x = ctx.nav, refind(ctx.landmarks, self.exit, LAMPS) or self.exit
        if dist(n, x) > 3.5:
            return self.k.stop(ctx), True
        if self._away is None:
            discs = self.k.discs(ctx, stale=True)
            spots = [(n.x + 4.0 * math.cos(n.psi + a), n.y + 4.0 * math.sin(n.psi + a), abs(a)) for a in np.arange(-3.0, 3.1, 0.3)]
            room = lambda p: min((math.hypot(d.x - p[0], d.y - p[1]) - d.r for d in discs), default=9.0)
            self._away = max(spots, key=lambda p: min(room(p), 2.0) - 0.3 * p[2])[:2]
        cmd, there = self.k.goto(ctx, *self._away, self.v['field'], end_speed=self.v['field'], tol=0.5)
        return cmd, there
