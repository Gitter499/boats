"""Task 3, Navigate the Marina, all tiers.

Core       dock in the slip with the GREEN light, hold, leave again.
Advanced   while docked, spray the RED light until it goes out.
Disruptive read the two-colour flash in the same window, leave, deliver water to the vessel it names.
A ball is not delivered (sim/results/ball.md): that is reported as skipped.

GNSS wanders by more than the 0.36 m of room either side of the hull, so nothing here steers by coordinates from the survey:
the pose of the dock is fitted continuously to what the camera sees of its numbered signs and lamps (DockFix).
"""
from __future__ import annotations
import math
from typing import Optional

import numpy as np

from helm.control import wrap
from helm.mission.delivery import Delivery
from helm.mission.skills import NO_PAYLOAD, DockModel, Skills, aim
from helm.perception.flash import SequenceDecoder
from helm.types import Color, Command, Context, Kind, Landmark, Light, PayloadCommand, Report, Status, TaskId, Tier


class FlashReader:
    """SequenceDecoder for a camera that drops frames: at 10 Hz one missed frame is as long as a short dark gap. A pulse only
    ends when the lamp was seen dark; frames without any sighting in between are filled in."""

    def __init__(self):
        self.dec, self._last = SequenceDecoder(min_gap_s=0.25), None         # 0.25 s: one look misread as dark does not split a pulse

    def push(self, t: float, c: Color) -> Optional[tuple]:
        if self._last and c == self._last[1] != Color.BLACK and t - self._last[0] < 0.6:
            for s in np.arange(self._last[0] + 0.1, t - 0.05, 0.1):
                self.dec.push(float(s), c)
        self._last = (t, c)
        return self.dec.push(t, c)


class DockFix:
    """Pose of the dock from the last seconds of video.

    Bearings to its signs and lamps are good to half a degree. Ranges are off by 5 to 10 %, and the error stays the same for many
    seconds, so the map cannot average it away: two signs with different errors turn the mapped dock by several degrees. So fit
    the known layout to all recent looks at once, along the way sailed by measured velocity, and let the ranges count for little."""
    KEEP_S, EVERY_S, SIGMA_B, SIGMA_DRIFT = 15.0, 0.25, 0.015, 0.05      # s, s, rad, m/s of dead reckoning error
    RANGES = 4                                   # all ranges together count as this many of the best one

    def __init__(self, looks, camera_x: float):
        self.looks, self.mx = looks, camera_x
        self.rows: list = []                     # [capture time, x, y, heading, range, bearing, range sigma, slip or 0, depth of the sign], as seen by the camera
        self.sigma = (math.inf, math.inf)        # 1 sigma: heading [rad], sideways position of the dock [m]
        self._way: list = []                     # (time, x, y) sailed according to the measured velocity
        self._nav = None
        self._t = -math.inf

    def update(self, ctx: Context, guess: DockModel, prior: tuple[float, float]) -> DockModel:
        n = ctx.nav
        x, y = self._way[-1][1:] if self._way else (n.x, n.y)
        if self._nav is not None:
            c, s, dt = math.cos(n.psi), math.sin(n.psi), n.t - self._nav
            x, y = x + (c * n.u - s * n.v) * dt, y + (s * n.u + c * n.v) * dt
        self._nav = n.t
        self._way = [*self._way[-20:], (n.t, x, y)]
        ex, ey = x - n.x, y - n.y                                # from map coordinates to way coordinates
        seen = [d for d in ctx.detections if d.kind in DockModel.SIGN]
        if seen and seen[0].t >= self._t + self.EVERY_S:
            self._t = seen[0].t
            _, wx, wy = min(self._way, key=lambda p: abs(p[0] - self._t))
            psi = self.looks.pose_at(self._t)[3]
            for d in seen:                                       # from the camera, not the hull centre: there a wrong range spoils the bearing
                cx, cy = d.range * math.cos(d.bearing) - self.mx, d.range * math.sin(d.bearing)
                self.rows.append([d.t, wx + self.mx * math.cos(psi), wy + self.mx * math.sin(psi), psi, math.hypot(cx, cy), math.atan2(cy, cx),
                                  d.range_sigma, d.slip or 0, DockModel.SIGN[d.kind]])
        self.rows = [r for r in self.rows if r[0] > n.t - self.KEEP_S]
        if not self.rows:
            self.sigma = (math.inf, math.inf)
            return guess
        t, wx, wy, h, r, b, sr, slip, A = np.array(self.rows).T
        q = np.array([guess.x + ex, guess.y + ey, guess.psi])
        for _ in range(3):
            c, s = math.cos(q[2]), math.sin(q[2])
            # which sign is it: the number read, else the one it falls on
            fx, fy = wx + r * np.cos(h + b) - q[0], wy + r * np.sin(h + b) - q[1]
            B = np.where(slip > 0, slip - 2, np.clip(np.round((-s * fx + c * fy) / DockModel.PITCH), -1, 1)) * DockModel.PITCH
            dx, dy = q[0] + c * A - s * B - wx, q[1] + s * A + c * B - wy
            R = np.hypot(dx, dy)
            vb = self.SIGMA_B ** 2 + (self.SIGMA_DRIFT * (n.t - t) / R) ** 2
            eb, er = (b + h - np.arctan2(dy, dx) + math.pi) % (2 * math.pi) - math.pi, r - R
            ok = (np.abs(eb) * R < 0.6) & (np.abs(er) < 0.35 * R)
            wb = ok / (1 + eb ** 2 / vb / 4) / vb                # a wrong look weighs little
            wr = ok / (sr ** 2 + (self.SIGMA_DRIFT * (n.t - t)) ** 2)
            wr = wr * min(1.0, self.RANGES * wr.max() / max(wr.sum(), 1e-9))
            tx, ty = -s * A - c * B, c * A - s * B               # how a sign moves when the dock turns
            Jb = np.stack([-dy / R ** 2, dx / R ** 2, (dx * ty - dy * tx) / R ** 2])
            Jr = np.stack([dx / R, dy / R, (dx * tx + dy * ty) / R])
            H = (Jb * wb) @ Jb.T + (Jr * wr) @ Jr.T + np.diag([1e-3, 1e-3, prior[1] ** -2])
            g = (Jb * wb) @ eb + (Jr * wr) @ er + np.array([0, 0, wrap(prior[0] - q[2]) * prior[1] ** -2])
            q = q + np.clip(np.linalg.solve(H, g), -0.5, 0.5)
        P = np.linalg.inv(H)
        side = np.array([-math.sin(q[2]), math.cos(q[2])])
        self.sigma = (math.sqrt(P[2, 2]), math.sqrt(side @ P[:2, :2] @ side)) if ok.sum() >= 4 else (math.inf, math.inf)
        return DockModel(float(q[0] - ex), float(q[1] - ey), wrap(float(q[2])), int(ok.sum()), guess.spread)


class Marina:
    task = TaskId.MARINA

    def __init__(self, cfg: dict, skills: Skills, brief: dict, tier=Tier.CORE):
        self.c, self.k, self.brief, self.tier = cfg, skills, brief, Tier(tier)
        self.m, self.v = cfg['mission']['marina'], cfg['mission']['speed']
        self.half = cfg['design']['hull']['loa'] / 2
        self.deep = -self.half - self.m['pier_gap_m']                            # hull centre when docked, dock coordinates
        skills.dock_near = brief['dock_hint']
        self.ready = -DockModel.FINGER - self.half - self.m['staging_gap_m']     # hull centre while lining up
        self.reset()

    def reset(self) -> None:
        self.state = 'find'
        self.dock: Optional[DockModel] = None
        self.fix = DockFix(self.k.looks, self.c['camera']['mount_x'])
        self.psi: Optional[tuple] = None         # (heading of the slips in compass terms, sigma) as measured before going in
        self.slip: Optional[int] = None
        self.docked = False
        self.tries = 0
        self.fire: Optional[Landmark] = None
        self.sequence: Optional[tuple] = None
        self.delivery: Optional[Delivery] = None
        self._timer = self._near = 0.0
        self._t_state = None
        self._out_ok = 0.0
        self._dark = 0.0
        self._looks: list = []                   # (time, dark?) of recent looks at the window
        self._decoder: Optional[FlashReader] = None
        self._t_look = -math.inf                 # capture time of the newest look

    def step(self, ctx: Context) -> tuple[Command, PayloadCommand, Status]:
        if self._t_state is None:
            self._t_state = ctx.t
        self._see(ctx)
        cmd, pay, done = getattr(self, '_' + self.state)(ctx)
        return cmd, pay, Status.DONE if done else Status.RUNNING

    @property
    def busy(self) -> bool:
        """Half a minute more in the slip is cheaper than docking twice."""
        return self.state not in ('find', 'stage')

    def release(self, ctx: Context) -> tuple[Command, PayloadCommand, Status]:
        """Called before another task takes over: back out of the slip first."""
        self._see(ctx)
        if not self._inside(ctx):
            if self.state in ('enter', 'hold', 'extinguish', 'read', 'leave'):
                self._go('stage', ctx)
            return self.k.stop(ctx), NO_PAYLOAD, Status.DONE
        self._go('leave', ctx) if self.state != 'leave' else None
        cmd, pay, _ = self._leave(ctx)
        return cmd, pay, Status.RUNNING

    def _go(self, state: str, ctx: Context) -> None:
        self.state, self._timer, self._t_state = state, 0.0, ctx.t
        self.k.follower = None

    # -- seeing ----------------------------------------------------------------------------------------------------
    def _see(self, ctx: Context) -> None:
        survey = self.brief['dock_heading'], math.radians(10)
        guess = self.dock
        if self.fix.sigma[1] > 0.5:                              # nothing seen lately that fits: start again from the map
            guess = DockModel.fit(ctx.landmarks, self.brief['dock_hint'], survey) or (guess if self.busy else None)
            if guess is None and self.dock is not None:          # one misplaced number had made us wait in front of a dock that is not there
                self.dock = None
                self._go('find', ctx)
        if guess is not None:                                    # inside the slip only its own sign is in view: keep the heading measured outside
            self.dock = self.fix.update(ctx, guess, self.psi or survey)

    def _green(self, ctx: Context) -> Optional[int]:
        """Lowest-numbered slip showing a green light and no vessel in it."""
        d, out = self.dock, []
        for m in ctx.landmarks:
            if m.kind in (Kind.BEACON, Kind.BUOY) and m.color == Color.GREEN and m.hits >= 8 and d.covers(m):
                n = m.slip or round(d.inv(m.x, m.y)[1] / d.PITCH) + 2
                taken = any(v.kind == Kind.VESSEL and abs(d.inv(v.x, v.y)[1] - d.slip_b(n)) < 0.8 and -2.6 < d.inv(v.x, v.y)[0] < 0 for v in ctx.landmarks)
                if 1 <= n <= 3 and not taken:
                    out.append(n)
        return min(out, default=None)

    def _pos(self, ctx: Context) -> tuple[float, float]:
        """Boat in slip coordinates: a = into the dock from the pier face, b = right of the slip centreline."""
        a, b = self.dock.inv(ctx.nav.x, ctx.nav.y)
        return a, b - self.dock.slip_b(self.slip or 2)

    def _inside(self, ctx: Context) -> bool:
        if self.dock is None or self.slip is None:
            return False
        a, b = self._pos(ctx)
        return a + self.half > -self.dock.FINGER - 0.4 and abs(b) < 1.2

    # -- finding the slip ------------------------------------------------------------------------------------------
    def _find(self, ctx: Context):
        """Stand off in front of where the dock should be until its numbers and a green light are read."""
        if self.dock is not None and self.fix.sigma[1] < 0.3:
            self.slip = self._green(ctx)
            if self.slip is not None:
                self._go('stage', ctx)
                return self._stage(ctx)
        if self.dock is not None:
            x, y = self.dock.at(self.ready - 2.0, 0.0); psi = self.dock.psi
        else:
            psi = self.brief['dock_heading']
            x, y = self.brief['dock_hint'][0] - 8.0 * math.cos(psi), self.brief['dock_hint'][1] - 8.0 * math.sin(psi)
        cmd, there = self.k.goto(ctx, x, y, self.v['transit'], psi=psi, tol=0.6)
        if there:                                                # look left and right, then shift sideways
            self._timer += ctx.dt
            shift = 2.5 * math.sin(0.15 * self._timer) if self._timer > 12 else 0.0
            cmd = self.k.motion.hold(ctx.nav, x - math.sin(psi) * shift, y + math.cos(psi) * shift, psi + 0.6 * math.sin(0.5 * self._timer), ctx.dt)
        return cmd, NO_PAYLOAD, False

    def _stage(self, ctx: Context):
        """Line up in front of the slip and wait until position and heading are steady."""
        seen = self._green(ctx)
        if seen is not None and seen != self.slip:
            self.slip = seen
        if seen is None and ctx.t - self._t_state > 25:
            self._go('find', ctx)
        a, b = self._pos(ctx)
        self._near = self._near + ctx.dt if abs(a - self.ready) < 0.6 and abs(b) < 1.2 else 0.0
        sure = self.fix.sigma[0] < math.radians(self.m['heading_sigma_deg'])
        shift = 0.0 if sure or self._near < 3 else 0.8 * math.sin(0.5 * (self._near - 3))      # seen from both sides the signs give their direction
        x, y = self.dock.at(self.ready, self.dock.slip_b(self.slip) + shift)
        cmd, _ = self.k.goto(ctx, x, y, self.v['transit'], psi=self.dock.psi, tol=0.4)
        steady = abs(b) < self.m['align_tol_m'] and abs(wrap(ctx.nav.psi - self.dock.psi)) < math.radians(self.m['align_tol_deg']) \
            and abs(a - self.ready) < 0.6 and seen == self.slip and (sure or self._near > 20)
        self._timer = self._timer + ctx.dt if steady else 0.0
        if self._timer > self.m['align_hold_s']:
            self.psi = self.dock.psi, max(self.fix.sigma[0], math.radians(1.0))
            self._go('enter', ctx)
        return cmd, NO_PAYLOAD, False

    # -- in and out ------------------------------------------------------------------------------------------------
    def _slide(self, ctx: Context, a_ref: float, speed: float) -> Command:
        """Move along the slip centreline towards depth a_ref; sideways error has priority over progress."""
        a, b = self._pos(ctx)
        d = self.dock.psi
        gate = max(0.0, 1 - max(0.0, abs(b) - 0.06) / 0.22)
        va = max(-speed, min(speed, 0.6 * (a_ref - a))) * gate
        vb = max(-0.25, min(0.25, -0.8 * b))
        return self.k.motion.move(ctx.nav, va * math.cos(d) - vb * math.sin(d), va * math.sin(d) + vb * math.cos(d), d, ctx.dt)

    def _stay(self, ctx: Context) -> Command:
        """Keep the hull at the docked position against the wind; unlike _slide this leaves no steady error."""
        a, b = self._pos(ctx)
        n, d = ctx.nav, self.dock.psi
        c, s, ea = math.cos(d), math.sin(d), self.deep - a
        return self.k.motion.hold(n, n.x + c * ea + s * b, n.y + s * ea - c * b, d, ctx.dt, v_max=0.2)

    def _enter(self, ctx: Context):
        a, b = self._pos(ctx)
        own = [m for m in ctx.landmarks if m.slip == self.slip]
        blind = max((m.t_last for m in own), default=-math.inf) < ctx.t - 1.5
        red = [m for m in own if m.kind == Kind.BEACON and m.color == Color.RED]
        at_mouth = a + self.half < -self.dock.FINGER + 0.5      # bow not yet half a metre in: still free to back off
        if blind or (at_mouth and (red or (a + self.half > -self.dock.FINGER - 0.5 and abs(b) > self.m['abort_offset_m']))):
            self.tries += 1
            self._go('leave', ctx)
            return self._slide(ctx, a - 0.5, self.v['undock']), NO_PAYLOAD, False
        if a > self.deep - 0.12:
            self._go('hold', ctx)
        return self._slide(ctx, self.deep, self.v['dock']), NO_PAYLOAD, False

    def _hold(self, ctx: Context):
        self._timer += ctx.dt
        if self._timer > self.m['dock_hold_s']:
            if not self.docked:
                self.docked = True
                ctx.report(Report('docking', ctx.t, {'slip': self.slip}))
            self._go('leave' if self.tier == Tier.CORE else 'extinguish', ctx)
        return self._stay(ctx), NO_PAYLOAD, False

    def _window(self, ctx: Context) -> Optional[Landmark]:
        """Light panel behind our slip."""
        w = [m for m in ctx.landmarks if m.kind == Kind.LIGHT and abs(self.dock.inv(m.x, m.y)[1] - self.dock.slip_b(self.slip)) < 1.0]
        return max(w, key=lambda m: m.t_last, default=None)

    def _new_looks(self, ctx: Context, w: Landmark) -> list[tuple[float, Color]]:
        """Raw looks at the window that arrived since the last call: (capture time, colour), BLACK = out."""
        n = ctx.nav
        new = [(d.t, Color.BLACK if d.light == Light.OFF else d.color) for d in ctx.detections
               if d.kind == Kind.LIGHT and d.t > self._t_look and d.color != Color.UNKNOWN
               and abs(wrap(math.atan2(w.y - n.y, w.x - n.x) - n.psi - d.bearing)) < 0.25]
        if new:
            self._t_look = max(t for t, _ in new)
        return new

    def _is_dark(self, ctx: Context, w: Landmark) -> bool:
        """Is the fire out? Majority of the raw looks of the newest second of video. Blue counts too: the fire is red, so blue is
        the flash signal that follows it. "Not red" would not do: a burst of yellow misreads would make us leave a burning fire."""
        if self.m['fire_from'] == 'map':
            return w.color == Color.BLACK
        self._looks += [(t, c in (Color.BLACK, Color.BLUE)) for t, c in self._new_looks(ctx, w)]
        self._looks = [k for k in self._looks if self._looks[-1][0] - k[0] < 0.8 and ctx.t - k[0] < 2.0]
        return bool(self._looks) and 2 * sum(r for _, r in self._looks) > len(self._looks)

    def _extinguish(self, ctx: Context):
        cmd = self._stay(ctx)
        w = self._window(ctx)
        self._timer += ctx.dt
        if w is None or self._timer > 40:
            if self._timer > 12:                                 # nothing to put out that we can see
                self._go('read' if self.tier == Tier.DISRUPTIVE else 'leave', ctx)
            return cmd, NO_PAYLOAD, False
        self.fire = w
        # Keep spraying until it is certain: a pause for a misread frame would restart the "steady stream" count, and nothing
        # seen before the water has had time to work can be true. Misreads come in bursts of half a second, rarely over one.
        worked = self._timer > self.c['assume']['water_hit_s']
        self._dark = self._dark + ctx.dt if worked and self._is_dark(ctx, w) else 0.0
        if self._dark > 1.2:
            ctx.report(Report('fire', ctx.t, {'slip': self.slip, 'out': True}))
            self._go('read' if self.tier == Tier.DISRUPTIVE else 'leave', ctx)
            return cmd, NO_PAYLOAD, False
        pan = aim(ctx.nav, w.x, w.y, self.c)
        if self._timer > 9:                                      # still burning: our aim is off, sweep slowly around it
            pan += math.radians(6) * math.sin(0.8 * self._timer)
        return cmd, PayloadCommand(pump=True, nozzle_pan=pan), False

    def _read(self, ctx: Context):
        """Watch the window until its colour pair is decoded. The map also keeps a decoded pair for every light, but that one
        has seen the fire: red with a few missed frames looks like a RED, RED sequence. So decode afresh from here on."""
        self._timer += ctx.dt
        w = self._window(ctx)
        self._decoder = self._decoder or FlashReader()
        for t, c in self._new_looks(ctx, w) if w is not None else ():
            q = self._decoder.push(t, c)
            if q and set(q) <= {Color.RED, Color.BLUE}:
                self.sequence = q
        if self.sequence or self._timer > 30:
            self._go('leave', ctx)
        return self._stay(ctx), NO_PAYLOAD, False

    def _leave(self, ctx: Context):
        a, _ = self._pos(ctx)
        done = False
        if a + self.half < -self.dock.FINGER - 0.8:              # bow well clear of the finger ends: any manoeuvre is possible again
            if not self.docked:                                  # the attempt was broken off: line up again
                self._go('stage' if self._green(ctx) else 'find', ctx)
            elif self.sequence and self.delivery is None:
                what, whom = self.sequence
                if what != Color.RED:
                    ctx.report(Report('skipped', ctx.t, {'what': 'ball'}))
                    return self._slide(ctx, self.ready, self.v['undock']), NO_PAYLOAD, True
                hull = Color(self.c['assume']['flash_color_to_hull'][Color(whom).value])
                self.delivery = Delivery(self.c, self.k, self._area(), hull=hull)
                self._go('deliver', ctx)
            else:
                done = True
        return self._slide(ctx, self.ready, self.v['undock']), NO_PAYLOAD, done

    def _area(self) -> dict:
        """Water in front of the dock, where the distractor boats lie."""
        return {'area_hint': self.dock.at(-9.0, 0.0), 'area_size': (10.0, 18.0), 'area_psi': self.dock.psi}

    def _deliver(self, ctx: Context):
        cmd, pay, s = self.delivery.step(ctx)
        return cmd, pay, s != Status.RUNNING
