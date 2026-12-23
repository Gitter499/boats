"""Velocity, heading and position loops for a boat that can push in any direction.

Cascade: position -> velocity reference (world frame) -> body force -> Command. Wind and current are rejected by a
disturbance observer instead of plain integrators: it compares the measured velocity change with what the thrusters and
the drag model should have produced and attributes the rest to a force fixed in the WORLD frame. That is the wind
feed-forward (no anemometer needed), it stays valid while the boat turns, every mode shares it so handing over between
behaviours is bumpless, and because it uses the thrust that was actually allocated it cannot wind up in saturation.
"""
from __future__ import annotations
import math
from typing import Optional, Sequence

import numpy as np

from helm.control.allocation import Allocator
from helm.types import Command, NavState


def wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


class MotionController:
    def __init__(self, cfg: dict):
        d = cfg['design']
        self.c = cfg['control']
        self.alloc = Allocator(d)
        h = d['hydro']
        self.M = (d['mass_kg'] + h['added_mass']['surge'], d['mass_kg'] + h['added_mass']['sway'], h['izz'] + h['added_mass']['yaw'])
        self.D = [(h[k]['lin'], h[k]['quad']) for k in ('surge', 'sway', 'yaw')]
        self.hull = (d['hull']['loa'] / 2, d['hull']['overall_beam'] / 2)
        self.obstacles: list = []            # (x, y, radius) of floating things near the boat; set every tick by the caller
        self.reset()

    def reset(self) -> None:
        self.dist = [0.0, 0.0, 0.0]          # north N, east N, yaw Nm
        self._pos_i = [0.0, 0.0]
        self._ref = None                     # slewed body velocity reference
        self._last = None                    # (u, v, r, applied force) of the previous step
        self._lag = [0.0, 0.0, 0.0]

    # -- inner loop ------------------------------------------------------------------------------------------------
    def _drag(self, axis: int, v: float) -> float:
        a, b = self.D[axis]
        return (a + b * abs(v)) * v

    def velocity(self, nav: NavState, u: float, v: float, r: float, dt: float) -> Command:
        """Track body velocities (surge, sway to starboard, yaw rate clockwise)."""
        vel = (nav.u, nav.v, nav.r)
        c, s = math.cos(nav.psi), math.sin(nav.psi)
        self._observe(vel, c, s, dt)
        a = self.c['accel_max']
        if self._ref is None:
            self._ref = list(vel)
        ask = [u, clamp(v, -self.c['v_side_max'], self.c['v_side_max']), clamp(r, -self.c['r_max'], self.c['r_max'])]
        want = self._guard(nav, ask)
        for i, k in enumerate(('surge', 'sway', 'yaw')):
            hard = self.c['guard']['brake'] if abs(want[i] - ask[i]) > 0.05 else 1.0       # comfort limits do not apply to avoiding
            self._ref[i] += clamp(want[i] - self._ref[i], -a[k] * hard * dt, a[k] * hard * dt)
            lead = 0.6 if hard == 1.0 else 1.0                   # do not run away from a blocked boat
            self._ref[i] = clamp(self._ref[i], vel[i] - lead, vel[i] + lead)
        ref = self._ref
        d = (c * self.dist[0] + s * self.dist[1], -s * self.dist[0] + c * self.dist[1], self.dist[2])
        kp = (self.c['kp_uv'], self.c['kp_uv'], self.c['kp_r'])
        f = [self.M[i] * kp[i] * (ref[i] - vel[i]) + self._drag(i, ref[i]) - d[i] for i in range(3)]
        f[0] -= self.M[1] * nav.v * nav.r                        # cancel the turning (Coriolis) forces
        f[1] += self.M[0] * nav.u * nav.r
        cmd = self.alloc.to_command(*f)
        self._last = (*vel, self.alloc.B @ np.array(self.alloc.thrusts(cmd)))
        return cmd

    def _guard(self, nav: NavState, w: list) -> list:
        """Last line of defence against touching something, whatever the behaviour asks for (a control barrier function).

        For every obstacle: the hull point closest to it may approach it no faster than rate * (gap - gap_min). The planner
        treats the boat as a disc that drives bow-first; this one knows the rectangle, so a turn on the spot cannot swing
        the bow or stern into a float. Each violated limit is removed with the smallest change, giving up yaw rate first."""
        g = self.c['guard']
        (hl, hb), c, s = self.hull, math.cos(nav.psi), math.sin(nav.psi)
        near = []
        for x, y, rad in self.obstacles:
            dx, dy = x - nav.x, y - nav.y
            if dx * dx + dy * dy > (hl + rad + g['range_m']) ** 2:
                continue
            bx, by = c * dx + s * dy, -s * dx + c * dy
            px, py = clamp(bx, -hl, hl), clamp(by, -hb, hb)
            ex, ey = bx - px, by - py
            d = math.hypot(ex, ey)
            if d < 1e-3:                                         # on the map it is inside the hull: move away from its centre
                ex, ey, d = bx, by, max(math.hypot(bx, by), 1e-3)
                gap = -rad
            else:
                gap = d - rad
            nx, ny = ex / d, ey / d
            near.append((nx, ny, px * ny - py * nx, max(g['rate'] * (gap - g['gap_min_m']), -g['push_max'])))
        Wr = g['yaw_first']
        for _ in range(4 if near else 0):
            for a, b, m, lim in near:
                over = a * w[0] + b * w[1] + m * w[2] - lim
                if over > 0:
                    k = over / (a * a + b * b + Wr * m * m)
                    w = [w[0] - k * a, w[1] - k * b, w[2] - k * Wr * m]
        return w

    def _observe(self, vel, c: float, s: float, dt: float) -> None:
        if self._last is None:
            return
        u, v, r, tau = self._last
        k = min(dt / 0.15, 1.0)                                  # thruster lag
        for i in range(3):
            self._lag[i] += k * (float(tau[i]) - self._lag[i])
        X = self._lag[0] - self._drag(0, u) + self.M[1] * v * r
        Y = self._lag[1] - self._drag(1, v) - self.M[0] * u * r
        N = self._lag[2] - self._drag(2, r) - (self.M[1] - self.M[0]) * u * v
        ex = self.M[0] * (vel[0] - u) / dt - X                   # force the model cannot explain, body frame
        ey = self.M[1] * (vel[1] - v) / dt - Y
        en = self.M[2] * (vel[2] - r) / dt - N
        g = min(dt / self.c['observer_tau_s'], 1.0)
        m = self.c['observer_max']
        for i, e in enumerate((c * ex - s * ey, s * ex + c * ey, en)):
            lim = m['moment_nm'] if i == 2 else m['force_n']
            self.dist[i] = clamp(self.dist[i] + g * (e - self.dist[i]), -lim, lim)

    # -- outer loops -----------------------------------------------------------------------------------------------
    def move(self, nav: NavState, vn: float, ve: float, psi: float, dt: float, r_ff: float = 0.0) -> Command:
        """Track a world-frame velocity (north, east) while holding heading psi: the holonomic controller."""
        c, s = math.cos(nav.psi), math.sin(nav.psi)
        r = self.c['kp_psi'] * wrap(psi - nav.psi) + r_ff
        return self.velocity(nav, c * vn + s * ve, -s * vn + c * ve, r, dt)

    def hold(self, nav: NavState, x: float, y: float, psi: float, dt: float, v_max: Optional[float] = None) -> Command:
        """Dynamic positioning: keep (x, y, psi) in wind. Also used for short precise moves."""
        v_max = v_max or self.c['hold']['v_max']
        ex, ey = x - nav.x, y - nav.y
        dist = math.hypot(ex, ey)
        lim = self.c['ki_pos_max']
        if dist < 0.6:                                           # integrate only near the target
            self._pos_i = [clamp(i + self.c['ki_pos'] * e * dt, -lim, lim) for i, e in zip(self._pos_i, (ex, ey))]
        else:
            self._pos_i = [0.0, 0.0]
        k = min(self.c['kp_pos'], v_max / max(dist, 1e-6))
        return self.move(nav, k * ex + self._pos_i[0], k * ey + self._pos_i[1], psi, dt)

    def circle(self, nav: NavState, cx: float, cy: float, radius: float, direction: int, speed: float, dt: float) -> Command:
        """Drive around (cx, cy) bow-first. direction +1 = clockwise seen from above, -1 = counterclockwise."""
        dx, dy = nav.x - cx, nav.y - cy
        rho = max(math.hypot(dx, dy), 0.3)
        rx, ry = dx / rho, dy / rho
        tx, ty = -ry * direction, rx * direction                 # x north, y east: this is clockwise for +1
        err = radius - rho
        vr = clamp(0.8 * err, -0.6 * speed, 0.6 * speed)
        vt = math.sqrt(max(speed ** 2 - vr ** 2, 0.0))
        lead = 0.25 * direction * speed / rho                    # aim slightly ahead: thruster and loop lag
        psi = math.atan2(ty, tx) + lead - direction * clamp(0.5 * err, -0.5, 0.5)
        return self.move(nav, vt * tx + vr * rx, vt * ty + vr * ry, psi, dt, r_ff=direction * vt / rho)


class PathFollower:
    """Line-of-sight following of a polyline with a speed profile from curvature and distance to go.

    The bow points at a lookahead point on the path; cross-track error is removed by adding a sideways velocity, which this
    boat can do without first turning. That keeps the error small in gusts even with a short lookahead.
    """

    def __init__(self, path: Sequence, cfg: dict, speed: float, end_speed: float = 0.0):
        self.c = cfg['control']['path']
        self.p = np.asarray(path, float)
        if len(self.p) < 2:
            self.p = np.vstack([self.p, self.p + 1e-3])
        seg = np.diff(self.p, axis=0)
        self.s = np.r_[0.0, np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))]
        self.length = float(self.s[-1])
        self.speed, self.end_speed = speed, end_speed
        self.at = 0.0                                            # progress along the path
        self.cross = 0.0

    def point(self, s: float) -> tuple[float, float]:
        return float(np.interp(s, self.s, self.p[:, 0])), float(np.interp(s, self.s, self.p[:, 1]))

    def tangent(self, s: float) -> float:
        a = max(min(s, self.length - 0.4), 0.0)
        (x0, y0), (x1, y1) = self.point(a), self.point(a + 0.4)
        return math.atan2(y1 - y0, x1 - x0)

    def remaining(self) -> float:
        return self.length - self.at

    def _project(self, x: float, y: float) -> None:
        """Closest point in a window around the last one, so a path that comes back on itself is not short-cut."""
        w = np.linspace(max(self.at - 0.3, 0.0), min(self.at + 1.5, self.length), 19)
        px, py = np.interp(w, self.s, self.p[:, 0]), np.interp(w, self.s, self.p[:, 1])
        self.at = float(w[int(np.argmin((px - x) ** 2 + (py - y) ** 2))])

    def step(self, nav: NavState, motion: MotionController, dt: float, speed: Optional[float] = None) -> Command:
        self._project(nav.x, nav.y)
        if self.end_speed == 0 and self.remaining() < 0.3:
            return motion.hold(nav, *self.point(self.length), self.tangent(self.length), dt)
        L = max(self.c['lookahead_m'], 1.2 * nav.u)              # at least 1.2 s ahead
        x0, y0 = self.point(self.at)
        tan = self.tangent(self.at)
        self.cross = -math.sin(tan) * (nav.x - x0) + math.cos(tan) * (nav.y - y0)     # + = right of the path
        xl, yl = self.point(min(self.at + L, self.length))
        psi = math.atan2(yl - nav.y, xl - nav.x) if math.hypot(xl - nav.x, yl - nav.y) > 0.6 else tan
        # speed limits: bend over the lookahead, distance to go, heading error, cross-track error
        bend = abs(wrap(self.tangent(self.at + L) - tan))
        v = min(self.speed if speed is None else speed, math.sqrt(self.c['lat_accel'] * L / max(bend, 1e-3)))
        v = min(v, math.sqrt(self.end_speed ** 2 + 2 * self.c['decel'] * max(self.remaining(), 0.0)))
        v *= clamp(1.4 - abs(wrap(psi - nav.psi)) / math.radians(self.c['turn_slow_deg']), 0.1, 1.0)
        v *= clamp(1.3 - abs(self.cross) / 1.2, 0.3, 1.0)
        side = clamp(-self.c['kp_cross'] * self.cross, -0.45, 0.45)
        return motion.move(nav, v * math.cos(tan) - side * math.sin(tan), v * math.sin(tan) + side * math.cos(tan), psi, dt)
