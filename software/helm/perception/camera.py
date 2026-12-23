"""Camera model: pixels <-> rays <-> bearing/range on the water.

Level frame used here: +x forward (horizontal, along the bow), +y starboard, +z down; origin at the NavState
reference point projected on the waterline. Ranges and bearings are reported from that origin, not from the lens.

Two independent range cues, fused by inverse variance:
  size      sigma = range * sqrt((dw/w)^2 + size_tol^2)               good far away, fails when the size class is wrong
  waterline sigma = range^2 / height * sqrt(sigma_att^2 + (dv/f)^2)   good close in, grows with range squared
Their disagreement, in sigmas, is the test for "this thing really floats on our water plane".
"""
from __future__ import annotations
import math
from functools import lru_cache
from dataclasses import dataclass, field
from typing import Optional, Sequence

import cv2
import numpy as np


def _rot(roll: float, pitch: float, yaw: float = 0.0) -> np.ndarray:
    """Body -> level rotation, z down: roll + starboard down, pitch + bow up, yaw + clockwise."""
    cr, sr, cp, sp, cy, sy = (f(a) for a in (roll, pitch, yaw) for f in (math.cos, math.sin))
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                     [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                     [-sp, cp * sr, cp * cr]])


_CAM_TO_BODY = np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])        # camera x right, y down, z forward


@dataclass
class Fix:
    bearing: float
    range: float
    range_sigma: float
    bearing_sigma: float
    disagreement: float = 0.0        # |size range - waterline range| in combined sigmas; 0 when only one cue exists
    r_size: Optional[float] = None
    r_water: Optional[float] = None


@dataclass
class CameraModel:
    fx: float; fy: float; cx: float; cy: float
    width: int = 1920
    height: int = 1200
    dist: Sequence[float] = (0.0, 0.0, 0.0, 0.0, 0.0)               # OpenCV k1 k2 p1 p2 k3
    mount: tuple = (0.35, 0.0, 0.62)                                # forward, starboard, up from the waterline [m]
    tilt: tuple = (0.0, math.radians(-5), 0.0)                      # roll, pitch (+ up), yaw of the lens [rad]
    _K: np.ndarray = field(init=False, repr=False)

    def __post_init__(self):
        self._K = np.array([[self.fx, 0, self.cx], [0, self.fy, self.cy], [0, 0, 1.0]])
        self._D = np.asarray(self.dist, float)
        self._mount_rot = _rot(*self.tilt) @ _CAM_TO_BODY
        self._pose = lru_cache(maxsize=4)(self._pose_of)            # asked dozens of times per frame

    def _pose_of(self, roll: float, pitch: float) -> tuple[np.ndarray, np.ndarray]:
        """Camera -> level rotation, lens position in the level frame."""
        R = _rot(roll, pitch)
        return R @ self._mount_rot, R @ np.array([self.mount[0], self.mount[1], -self.mount[2]])

    def __reduce__(self):                                           # the cache cannot be pickled
        return CameraModel, (self.fx, self.fy, self.cx, self.cy, self.width, self.height, self.dist, self.mount, self.tilt)

    @classmethod
    def from_config(cls, c: dict) -> 'CameraModel':
        """Accepts the `camera` block of design.yaml, optionally with a calibration (fx, fy, cx, cy, dist)."""
        w, h = int(c.get('width', 1920)), int(c.get('height', 1200))
        f = 0.5 * w / math.tan(math.radians(c.get('hfov_deg', 85)) / 2)
        return cls(c.get('fx', f), c.get('fy', c.get('fx', f)), c.get('cx', (w - 1) / 2), c.get('cy', (h - 1) / 2), w, h,
                   tuple(c.get('dist', (0, 0, 0, 0, 0))),
                   (c.get('mount_x', 0.38), c.get('mount_y', 0.0), c.get('mount_z', 0.62)),
                   tuple(math.radians(c.get(k, d)) for k, d in (('roll_deg', 0), ('pitch_deg', -5), ('yaw_deg', 0))))

    def scaled(self, k: float) -> 'CameraModel':
        """The same camera after resizing its image by k (pixel centres at integers)."""
        return CameraModel(self.fx * k, self.fy * k, (self.cx + .5) * k - .5, (self.cy + .5) * k - .5,
                           round(self.width * k), round(self.height * k), self.dist, self.mount, self.tilt)

    # -- rays and projection ------------------------------------------------------------------------------------
    def rays(self, uv, roll: float = 0.0, pitch: float = 0.0) -> np.ndarray:
        """Unit rays in the level frame for N pixels, shape (N, 3)."""
        uv = np.asarray(uv, float).reshape(-1, 1, 2)
        if self._D.any():
            xy = cv2.undistortPoints(uv, self._K, self._D).reshape(-1, 2)
        else:
            xy = (uv.reshape(-1, 2) - (self.cx, self.cy)) / (self.fx, self.fy)
        r = np.column_stack([xy, np.ones(len(xy))])
        r /= np.linalg.norm(r, axis=1, keepdims=True)
        return r @ self._pose(roll, pitch)[0].T

    def origin(self, roll: float = 0.0, pitch: float = 0.0) -> np.ndarray:
        """Lens position in the level frame (z negative = above water)."""
        return self._pose(roll, pitch)[1]

    def project(self, pts, roll: float = 0.0, pitch: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
        """Level-frame points (N, 3) -> pixels (N, 2) and depth along the optical axis (<= 0 is behind the lens)."""
        p = (np.asarray(pts, float).reshape(-1, 3) - self.origin(roll, pitch)) @ self._pose(roll, pitch)[0]
        z = p[:, 2]
        xy = p[:, :2] / np.where(np.abs(z) < 1e-6, 1e-6, z)[:, None]
        k1, k2, p1, p2, k3 = (*self._D, 0, 0, 0, 0, 0)[:5]
        r2 = np.minimum((xy ** 2).sum(1), 4.0)
        g = 1 + r2 * (k1 + r2 * (k2 + r2 * k3))
        x, y = xy.T
        xd = x * g + 2 * p1 * x * y + p2 * (r2 + 2 * x * x)
        yd = y * g + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
        return np.column_stack([self.fx * xd + self.cx, self.fy * yd + self.cy]), z

    def horizon_v(self, u: float, roll: float = 0.0, pitch: float = 0.0) -> float:
        """Image row of the horizon at column u."""
        lo, hi = -2.0 * self.height, 3.0 * self.height
        if self._D.any():                                           # the distortion polynomial is only valid in frame
            lo, hi = -0.1 * self.height, 1.1 * self.height
        for _ in range(14):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if self.rays([(u, mid)], roll, pitch)[0, 2] < 0 else (lo, mid)
        return 0.5 * (lo + hi)

    # -- range cues ---------------------------------------------------------------------------------------------
    def water_point(self, u: float, v: float, roll: float = 0.0, pitch: float = 0.0, elevation: float = 0.0):
        """Where the ray through (u, v) meets the horizontal plane `elevation` above the water: (x, y) or None."""
        d, o = self.rays([(u, v)], roll, pitch)[0], self.origin(roll, pitch)
        drop = -elevation - o[2]
        if d[2] * drop <= 1e-6 or abs(drop / d[2]) > 500:
            return None
        return o[:2] + d[:2] * (drop / d[2])

    def locate(self, u: float, v_base: float, width_px: float, size_m: float, size_tol: float = 0.08,
               roll: float = 0.0, pitch: float = 0.0, sigma_att: float = 0.012, sigma_px: float = 1.0,
               elevation: float = 0.0, base_offset: float = 0.0, use_base: bool = True) -> Optional[Fix]:
        """Fuse both cues for an object `width_px` wide, really `size_m` wide, whose base is seen at (u, v_base).

        base_offset: distance from the visible base (near edge of the waterline) to the object's centre.
        elevation: height of the base above the water, e.g. 0.4 m for a banner standing on the dock.
        """
        if width_px <= 0:
            return None
        o = self.origin(roll, pitch)
        a, b, mid = self.rays([(u - width_px / 2, v_base), (u + width_px / 2, v_base), (u, v_base)], roll, pitch)
        ang = math.acos(max(-1.0, min(1.0, float(a @ b))))
        horiz = math.hypot(mid[0], mid[1])
        cues = []                                                   # (distance from lens, sigma)
        d_size = size_m / (2 * math.tan(ang / 2)) * horiz
        cues.append((d_size, d_size * math.hypot(sigma_px * 1.4 / width_px, size_tol)))
        drop = -elevation - o[2]
        angle, d_water = mid[2] / horiz, None
        s_ang = math.hypot(sigma_att, sigma_px * 1.5 / self.fy)
        disagreement = 0.0
        if use_base and abs(drop) > 0.05:                           # drop < 0: an edge above the lens, seen above the horizon
            # compare as angles: well behaved at and above the horizon, where the waterline range is infinite
            expect = drop / max(d_size - base_offset, 0.2)
            s_expect = abs(drop) * cues[0][1] / max(d_size - base_offset, 0.2) ** 2
            disagreement = abs(angle - expect) / math.hypot(s_ang, s_expect)
            if angle * drop > 1.5 * s_ang * abs(drop):
                d_water = drop / angle + base_offset
                cues.append((d_water, (d_water ** 2) / abs(drop) * s_ang + 0.02))
        w = [1 / s ** 2 for _, s in cues]
        dist = sum(c[0] * k for c, k in zip(cues, w)) / sum(w)
        sig = math.sqrt(1 / sum(w))
        x, y = o[0] + dist * mid[0] / horiz, o[1] + dist * mid[1] / horiz
        lever = math.hypot(o[0], o[1])
        to_origin = lambda q: None if q is None else math.hypot(o[0] + q * mid[0] / horiz, o[1] + q * mid[1] / horiz)
        return Fix(math.atan2(y, x), math.hypot(x, y), sig,
                   math.hypot(0.01, sigma_px / self.fx) + lever * sig / max(dist, 0.5) ** 2 * 0.5,
                   disagreement, to_origin(d_size), to_origin(d_water))
