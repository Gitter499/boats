"""Sensor models: what the boat gets to know instead of the truth.

SimNav      GNSS/compass/EKF output: a slowly drifting position error (the part of the CEP that matters over a task), occasional
            constellation jumps blended in by the filter, jitter, velocity noise, and a heading bias that changes slowly.
SimDetector a camera pipeline: field of view, occlusion, frames that miss, range error that grows with distance squared and is
            correlated in time, colour and shape misreads in bursts, short-lived clutter, processing latency.
SimPinger   one bearing per ping from a side-by-side hydrophone pair: noisy, sometimes wrong, and always the forward one of the
            two mirror-image solutions, like helm.acoustics.PingerReceiver.
"""
from __future__ import annotations
import math
from typing import Optional, Sequence

import numpy as np

from helm.types import Color, Detection, Kind, Light, NavState, Shape
from sim.world import SHAPES, World


def wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


class SimNav:
    def __init__(self, cfg: dict, kind: str, rng):
        self.n, self.rng = cfg['sim']['nav'][kind], rng
        sig = self.n['cep_m'] / 1.1774                           # per-axis sigma of a circular error with this CEP
        self.sig, self.w = sig, 1.0 / self.n['drift_tau_s']
        self.err, self.rate = rng.normal(0, sig, 2), rng.normal(0, sig * self.w, 2)
        self.jump, self.blend = np.zeros(2), np.zeros(2)
        self.jit, self.vel = np.zeros(2), np.zeros(3)
        self.vbias = rng.normal(0, self.n['vel_bias'], 2)        # slowly changing part of the velocity error
        self.bias = rng.normal(0, math.radians(self.n['heading_bias_deg']))
        self.bias0, self.t = self.bias, 0.0

    def __call__(self, v) -> NavState:
        n, rng, dt = self.n, self.rng, max(v.t - self.t, 0.0)
        self.t = v.t
        if dt > 0:
            # critically damped 2nd-order Gauss-Markov: drift is smooth, rms drift speed = sigma / tau
            w = self.w
            self.rate += dt * (-2 * w * self.rate - w * w * self.err) + math.sqrt(4 * w ** 3 * dt) * self.sig * rng.standard_normal(2)
            self.err += dt * self.rate
            if rng.random() < n['jump_per_min'] / 60 * dt:
                self.jump = self.jump + rng.normal(0, n['jump_m'], 2)
            self.blend += (self.jump - self.blend) * min(dt / n['jump_blend_s'], 1.0)
            a = min(dt / 0.4, 1.0)
            self.jit += a * (-self.jit) + math.sqrt(2 * a) * n['jitter_m'] * rng.standard_normal(2)
            self.vel += a * (-self.vel) + math.sqrt(2 * a) * n['vel_noise'] * rng.standard_normal(3)
            self.vbias += -self.vbias * dt / 60 + n['vel_bias'] * math.sqrt(2 * dt / 60) * rng.standard_normal(2)
            self.bias += -(self.bias - self.bias0) * dt / 60 + math.radians(0.3 * n['heading_bias_deg']) * math.sqrt(2 * dt / 60) * rng.standard_normal()
        e = self.err + self.blend + self.jit
        return NavState(v.t, v.x + e[0], v.y + e[1], v.psi + self.bias + math.radians(n['heading_noise_deg']) * rng.standard_normal(),
                        v.u + self.vel[0] + self.vbias[0], v.v + self.vel[1] + self.vbias[1], v.r + 0.3 * self.vel[2], battery_v=15.5)


class SimDetector:
    COLORS = (Color.RED, Color.GREEN, Color.BLUE, Color.YELLOW, Color.BLACK, Color.ORANGE)

    def __init__(self, cfg: dict, world: World, vehicle, rng):
        self.d, self.cam = cfg['sim']['detector'], cfg['camera']
        self.world, self.veh, self.rng = world, vehicle, rng
        self.half = math.radians(self.cam['hfov_deg'] / 2)
        self.scale = 1 + rng.normal(0, self.d['range_scale_bias'])
        self._next = 0.0
        self._queue: list = []
        self._slow: dict = {}                                    # per object: range error state, misread until, misread colour
        self._ghosts: list = []
        self.last_frame_t = 0.0                                       # capture time of the newest delivered frame

    def poll(self) -> Sequence[Detection]:
        """Detections of every frame whose processing has finished; Detection.t is the capture time."""
        t = self.veh.t
        if t + 1e-9 >= self._next:
            self._next = t + 1.0 / self.d['rate_hz']
            self._queue.append((t, self._frame(t)))
        out = []
        while self._queue and self._queue[0][0] + self.d['latency_s'] <= t + 1e-9:
            self.last_frame_t, dets = self._queue.pop(0)
            out += dets
        return out

    def _frame(self, t: float) -> list[Detection]:
        d, rng, v = self.d, self.rng, self.veh
        cx, cy = v.x + self.cam['mount_x'] * math.cos(v.psi), v.y + self.cam['mount_x'] * math.sin(v.psi)
        view = []
        for o in self.world.objs:
            if not o.seen:
                continue
            dx, dy = o.x - cx, o.y - cy
            rng_c, brg = math.hypot(dx, dy), wrap(math.atan2(dy, dx) - v.psi)
            if abs(brg) > self.half or rng_c > 40:
                continue
            if o.facing is not None and abs(wrap(math.atan2(-dy, -dx) - o.facing)) > math.radians(75):
                continue
            view.append((rng_c, brg, o))
        view.sort(key=lambda k: k[0])
        out, shade = [], []
        dt = 1.0 / d['rate_hz']
        for R, brg, o in view:
            hidden = any(abs(wrap(brg - b)) < w and h > 0.6 * o.height for b, w, h in shade)
            if o.solid:
                half = 0.5 * o.rect[0] * abs(math.sin(math.atan2(o.y - cy, o.x - cx) - o.psi)) + 0.1 if o.rect else o.r
                shade.append((brg, math.atan2(half, R), o.height))
            if hidden or R < (d['min_range_low'] if o.height < 0.5 and o.facing is None else 0.3):
                continue
            s = self._slow.setdefault(id(o), [rng.standard_normal(), -1.0, None])
            s[0] += -s[0] * dt + math.sqrt(2 * dt) * rng.standard_normal()      # 1 s correlation
            r50 = d['range50'][o.kind.value]
            if rng.random() > d['p_max'] / (1 + math.exp((R - r50) / d['range_width'])):
                continue
            out.append(self._detect(t, o, R, brg, r50, s))
        self._clutter(t, dt, out)
        return out

    def _detect(self, t, o, R, brg, r50, s) -> Detection:
        d, rng, v = self.d, self.rng, self.veh
        pix = R * R / (d['focal_px'] * o.height) * d['pixel_sigma']
        Rm = max(0.2, R * self.scale * (1 + d['range_frac'] * s[0]) + pix * rng.standard_normal())
        bm = brg + rng.normal(0, d['bearing_sigma'])
        color, light = o.color, o.light
        lamp = o.kind in (Kind.BEACON, Kind.LIGHT)
        if lamp:
            lit = o.light == Light.STEADY or (o.light == Light.FLASHING and (t % 1.0) < 0.5)
            light = Light.STEADY if lit else Light.OFF           # one frame cannot tell flashing from steady
            color = o.color if lit else Color.BLACK
        far = 1 + 2 * min(R / r50, 1.0)
        if t > s[1] and rng.random() < d['color_confusion'] * far / 5:      # start a burst of misreads, mean 0.5 s = 5 frames
            s[1], s[2] = t + rng.exponential(0.5), self.COLORS[int(rng.integers(len(self.COLORS)))]
        if t <= s[1]:
            color = s[2]
            if lamp:                                             # state and colour come from the same pixels, so they are wrong together
                light = Light.OFF if color == Color.BLACK else Light.STEADY
        elif rng.random() < d['color_unknown'] * far:
            color = Color.UNKNOWN
        kind = o.kind
        if kind in (Kind.BUOY, Kind.BEACON) and o.facing is None and rng.random() < d['kind_confusion'] * (8 if light == Light.OFF else 1):
            kind = Kind.BUOY if kind == Kind.BEACON else Kind.BEACON
            light = Light.UNKNOWN if kind == Kind.BUOY else Light.OFF if color == Color.BLACK else Light.STEADY
        shape = Shape.NONE
        if o.shape != Shape.NONE and R < d['shape_range']:
            aspect = abs(wrap(math.atan2(v.y - o.y, v.x - o.x) - o.psi))
            if abs(aspect - math.pi / 2) < math.radians(d['shape_aspect_deg']):
                shape = SHAPES[int(rng.integers(4))] if rng.random() < d['shape_confusion'] else o.shape
        slip = o.slip if o.facing is not None and rng.random() > d['slip_unread'] else None
        # report relative to the hull centre, as the camera pipeline does after its mounting transform
        x, y = self.cam['mount_x'] + Rm * math.cos(bm), Rm * math.sin(bm)
        return Detection(t, kind, math.atan2(y, x), math.hypot(x, y), color, shape, light, conf=float(rng.uniform(0.6, 0.95)),
                         range_sigma=math.hypot(pix, 0.04 * R) + 0.03, bearing_sigma=1.3 * d['bearing_sigma'], slip=slip)

    def _clutter(self, t, dt, out) -> None:
        d, rng = self.d, self.rng
        if rng.random() < d['false_per_s'] * dt:
            col = self.COLORS[int(rng.integers(len(self.COLORS)))]
            kind = Kind.BEACON if rng.random() < 0.5 else Kind.BUOY
            self._ghosts.append((t + rng.exponential(d['false_len_s']), kind, rng.uniform(-self.half, self.half), rng.uniform(2.5, 18), col))
        self._ghosts = [g for g in self._ghosts if g[0] >= t]
        for _, kind, b, R, col in self._ghosts:
            light = Light.UNKNOWN if kind == Kind.BUOY else Light.OFF if col == Color.BLACK else Light.STEADY
            out.append(Detection(t, kind, b + rng.normal(0, 0.02), R * (1 + rng.normal(0, 0.05)), col, light=light, conf=float(rng.uniform(0.35, 0.75)),
                                 range_sigma=0.1 * R, bearing_sigma=0.02))


class SimPinger:
    """bearing() is None except on the step in which a new ping was processed."""

    def __init__(self, cfg: dict, world: World, vehicle, rng):
        self.p, self.world, self.veh, self.rng = cfg['sim']['pinger'], world, vehicle, rng
        self._next = 0.5

    def bearing(self) -> tuple[Optional[float], float]:
        src, v = self.world.pinger, self.veh
        if src is None or v.t < self._next:
            return None, 0.0
        self._next = v.t + 1.0 / self.p['rate_hz']
        R = math.hypot(src.x - v.x, src.y - v.y)
        if R > self.p['range_m']:
            return None, 0.0
        if self.rng.random() < self.p['outlier']:
            return math.asin(self.rng.uniform(-1, 1)), 3.0
        sin = math.sin(math.atan2(src.y - v.y, src.x - v.x) - v.psi) + self.rng.normal(0, self.p['sigma_sin'])
        return math.asin(max(-1.0, min(1.0, sin))), float(max(3.0, 30 - 20 * math.log10(max(R, 1.0))))
