"""Thruster allocation for the 4-thruster X layout, and the scale that turns forces into a normalised Command.

ArduRover's omni mixer may do the mixing on the real boat, so everything above this file speaks normalised Command:
1.0 on an axis is the force that axis makes with all four thrusters at full forward thrust. When thrusters saturate,
force is given up in the order surge, sway, yaw: losing heading in a slip costs more than arriving late.
"""
from __future__ import annotations
import math
import numpy as np

from helm.types import Command


def thruster_matrix(half_l: float, half_b: float, toe_deg: float) -> np.ndarray:
    """3x4 map from thrusts (fwd-port, fwd-stbd, aft-port, aft-stbd) to X, Y, N. Same layout as navarch.stationkeeping."""
    a = math.radians(toe_deg)
    pos = np.array([[half_l, -half_b], [half_l, half_b], [-half_l, -half_b], [-half_l, half_b]])
    ang = np.array([a, -a, -a, a])
    d = np.c_[np.cos(ang), np.sin(ang)]
    return np.vstack([d[:, 0], d[:, 1], pos[:, 0] * d[:, 1] - pos[:, 1] * d[:, 0]])


class Allocator:
    def __init__(self, design: dict):
        p = design['propulsion']
        self.B = thruster_matrix(p['half_l'], p['half_b'], p['toe_deg'])
        self.t_max, self.t_min = float(p['thrust_fwd_n']), -float(p['thrust_rev_n'])
        self.pinv = np.linalg.pinv(self.B)
        self.scale = np.abs(self.B).sum(axis=1) * self.t_max     # X, Y, N at full command
        null = np.linalg.svd(self.B)[2][3]                       # thrust pattern that makes no net force
        self._null = [float(z) for z in null]
        self._col = [[float(v) for v in self.pinv[:, i]] for i in range(3)]

    def to_command(self, x: float, y: float, n: float) -> Command:
        c = [max(-1.0, min(1.0, f / s)) for f, s in zip((x, y, n), self.scale)]
        return Command(float(c[0]), float(c[1]), float(c[2]))

    def thrusts(self, cmd: Command) -> list[float]:
        """Exact lexicographic allocation: keep all of yaw if possible, then as much sway, then as much surge.

        The minimum-norm solution B+ tau is the unweighted least-squares answer. The spare degree of freedom (null-space
        amount z) is used only to stay inside the limits, which makes the largest feasible fraction of each axis a
        one-line linear program solved in closed form.
        """
        base = [0.0] * 4
        for axis, c in ((2, cmd.yaw), (1, cmd.sway), (0, cmd.surge)):
            step = [k * c * self.scale[axis] for k in self._col[axis]]
            s = self._max_fraction(base, step)
            base = [b + s * d for b, d in zip(base, step)]
        lo, hi = self._z_interval(base)
        z = min(max(0.0, lo), hi) if lo <= hi else 0.5 * (lo + hi)
        return [min(max(b + z * n, self.t_min), self.t_max) for b, n in zip(base, self._null)]

    def _bounds(self, b: float, n: float) -> tuple[float, float]:
        lo, hi = (self.t_min - b) / n, (self.t_max - b) / n
        return (lo, hi) if n > 0 else (hi, lo)

    def _z_interval(self, base: list) -> tuple[float, float]:
        iv = [self._bounds(b, n) for b, n in zip(base, self._null)]
        return max(i[0] for i in iv), min(i[1] for i in iv)

    def _max_fraction(self, base: list, step: list) -> float:
        """Largest s in [0, 1] for which some z keeps every thruster of base + s*step + z*null inside its limits."""
        lo_i = []; hi_i = []
        for b, d, n in zip(base, step, self._null):              # each bound on z is linear in s: value + slope * s
            lo, hi = self._bounds(b, n)
            lo_i.append((lo, -d / n)); hi_i.append((hi, -d / n))
        s = 1.0
        for lo, dl in lo_i:
            for hi, dh in hi_i:
                gap, rate = hi - lo, dl - dh                     # need gap - rate * s >= 0
                if rate > 1e-12:
                    s = min(s, max(gap, 0.0) / rate)
        return s
