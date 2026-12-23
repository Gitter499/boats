"""Brushless motor + ESC + battery model, and propeller matching to a thrust demand."""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import brentq
from . import bseries, P_ATM, P_VAP, G


@dataclass
class Motor:
    kv: float          # rpm/V
    r: float           # ohm, phase-to-phase equivalent
    i0: float          # A no-load at v0
    v0: float
    mass: float
    name: str = ''

    @property
    def kt(self): return 60 / (2 * np.pi * self.kv)

    def solve(self, rpm, torque):
        """Return motor terminal voltage, current, loss."""
        i0 = self.i0 * (0.4 + 0.6 * rpm / (self.kv * self.v0))
        i = torque / self.kt + i0
        v = rpm / self.kv + i * self.r
        p_out = torque * rpm * 2 * np.pi / 60
        return dict(v=v, i=i, p_in=v * i, p_out=p_out, loss=v * i - p_out, eta=p_out / (v * i))


def prop_operating_point(thrust, va, d, pd, ear, z, rho, tmax_rps=150.0):
    """rps at which the B-series propeller makes `thrust` at advance speed va."""
    def f(n): return rho * n ** 2 * d ** 4 * float(bseries.kt(va / (n * d), pd, ear, z)) - thrust
    lo = va / (1.45 * d)
    ns = np.linspace(max(lo, 1.0), tmax_rps, 300)
    vals = [f(n) for n in ns]
    for a, b, fa, fb in zip(ns[:-1], ns[1:], vals[:-1], vals[1:]):
        if fa <= 0 < fb:
            n = brentq(f, a, b)
            j = va / (n * d)
            q = rho * n ** 2 * d ** 5 * float(bseries.kq(j, pd, ear, z))
            return dict(n=n, rpm=60 * n, j=j, torque=q, p_shaft=2 * np.pi * n * q,
                        eta_o=thrust * va / (2 * np.pi * n * q))
    return None


def burrill(thrust, va, n, d, pd, ear, rho, depth=0.10):
    """Burrill cavitation check. Returns (tau_c, tau_limit) for ~5% back cavitation (merchant line)."""
    vr2 = va ** 2 + (0.7 * np.pi * n * d) ** 2
    q = 0.5 * rho * vr2
    sigma = (P_ATM - P_VAP + rho * G * depth) / q
    ap = np.pi / 4 * d ** 2 * ear * (1.067 - 0.229 * pd)
    tau = thrust / (ap * q)
    lim = 0.28 * sigma ** 0.57 if sigma < 1.5 else 0.35   # power-law fit to the 5% line
    return tau, lim, sigma
