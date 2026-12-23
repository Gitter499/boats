"""Position for mapping and control: GNSS velocity integrated, pulled slowly towards GNSS position.

A standard-precision receiver knows its velocity (Doppler) to a few cm/s but its position wanders by metres. The map is
built in the boat's own frame, so what hurts is not the offset but how fast it changes between the last look at a buoy
and passing it. Integrating velocity roughly halves that change over 10 s; the slow pull keeps the frame tied to GPS
coordinates from RoboCommand. With RTK the position is better than any integral, so the pull is fast.
"""
from __future__ import annotations
import math
from dataclasses import replace
from typing import Optional

from helm.types import NavState


class PositionSmoother:
    def __init__(self, tau_s: float, reset_m: float = 6.0):
        self.tau, self.reset_m = tau_s, reset_m
        self._last: Optional[NavState] = None
        self.x = self.y = 0.0

    def __call__(self, nav: NavState) -> NavState:
        k = self._last
        dt = 0.0 if k is None else nav.t - k.t
        if k is None or dt > 1.0 or math.hypot(nav.x - self.x, nav.y - self.y) > self.reset_m:
            self.x, self.y = nav.x, nav.y                        # first fix, a gap in the data, or a gross jump
        elif dt > 0:
            c, s = math.cos(k.psi), math.sin(k.psi)
            u, v = 0.5 * (k.u + nav.u), 0.5 * (k.v + nav.v)
            g = min(dt / self.tau, 1.0)
            self.x += (c * u - s * v) * dt
            self.y += (s * u + c * v) * dt
            self.x += g * (nav.x - self.x); self.y += g * (nav.y - self.y)
        self._last = nav
        return replace(nav, x=self.x, y=self.y)
