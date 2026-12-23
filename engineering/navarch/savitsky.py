"""Prismatic planing hull equilibrium, Savitsky (1964), Marine Technology 1(1).

Valid for: 0.60 <= Cv <= 13, 2 <= trim <= 15 deg, mean wetted length/beam <= 4.
Thrust is assumed to act along the shaft line; appendage, whisker-spray and air drag
are added separately. Cross-checked against the independent `openplaning` package in
engineering/tests/test_savitsky.py.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import brentq
from . import G, NU, RHO_AIR
from .friction import cf_ittc57


@dataclass
class PlaningHull:
    mass: float            # kg, all-up
    beam: float            # m, chine beam at transom
    deadrise: float        # deg
    lcg: float             # m forward of transom
    vcg: float             # m above keel
    shaft_angle: float = 6.0    # deg, shaft line relative to keel
    shaft_arm: float = 0.06     # m, perpendicular distance shaft line -> CG
    rho: float = 1010.0
    dcf: float = 0.0004         # roughness allowance
    air_area: float = 0.20      # m2 frontal
    air_cd: float = 0.7
    appendage_area: float = 0.010   # m2 wetted (rudder + strut + shaft)
    appendage_cd: float = 0.012     # referenced to wetted area, includes interference
    spray_factor: float = 1.10      # whisker spray allowance on friction


def _solve_cl0(clb, beta):
    f = lambda c: c - 0.0065 * beta * c ** 0.6 - clb
    return brentq(f, 1e-6, 5.0)


def _solve_lambda(cl0, tau, cv):
    f = lambda lam: tau ** 1.1 * (0.0120 * lam ** 0.5 + 0.0055 * lam ** 2.5 / cv ** 2) - cl0
    return brentq(f, 1e-4, 60.0)


def forces(h: PlaningHull, v: float, tau: float):
    """Forces and pitching moment (bow-up +) at fixed trim tau [deg]."""
    b, beta = h.beam, h.deadrise
    t, eps = np.radians(tau), np.radians(h.shaft_angle)
    w = h.mass * G
    cv = v / np.sqrt(G * b)
    clb = w / (0.5 * h.rho * v ** 2 * b ** 2)
    cl0 = _solve_cl0(clb, beta)
    lam = _solve_lambda(cl0, tau, cv)
    # mean bottom velocity (dynamic part of lift only)
    cld0 = 0.0120 * lam ** 0.5 * tau ** 1.1
    cldb = cld0 - 0.0065 * beta * cld0 ** 0.6
    vm = v * np.sqrt(max(1 - cldb / (lam * np.cos(t)), 0.05))
    s = lam * b ** 2 / np.cos(np.radians(beta))
    cf = cf_ittc57(vm, lam * b) + h.dcf
    df = 0.5 * h.rho * vm ** 2 * s * cf * h.spray_factor
    d_app = 0.5 * h.rho * v ** 2 * h.appendage_area * h.appendage_cd
    d_air = 0.5 * RHO_AIR * v ** 2 * h.air_area * h.air_cd
    drag = w * np.tan(t) + df / np.cos(t) + d_app + d_air
    lp = lam * b * (0.75 - 1.0 / (5.21 * cv ** 2 / lam ** 2 + 2.39))
    c = h.lcg - lp
    a = h.vcg - b / 4 * np.tan(np.radians(beta))
    # pressure resultant N normal to keel, thrust T along shaft
    thrust = drag / np.cos(t + eps)
    n = (w - thrust * np.sin(t + eps) + df * np.sin(t)) / np.cos(t)
    m = -(n * c + df * a - thrust * h.shaft_arm)   # bow-up positive (LCP aft of CG => bow down)
    lk = lam * b + b * np.tan(np.radians(beta)) / (2 * np.pi * np.tan(t))
    return dict(cv=cv, clb=clb, lam=lam, drag=drag, friction=df, induced=w * np.tan(t),
                appendage=d_app, air=d_air, lcp=lp, moment=m, thrust=thrust, wetted=s,
                keel_wetted=lk, tau=tau, v=v)


def equilibrium(h: PlaningHull, v: float):
    """Trim where pitching moment is zero."""
    taus = np.linspace(1.0, 14.0, 66)
    ms = [forces(h, v, x)['moment'] for x in taus]
    for i in range(len(taus) - 1):
        if ms[i] * ms[i + 1] <= 0:
            tau = brentq(lambda x: forces(h, v, x)['moment'], taus[i], taus[i + 1])
            r = forces(h, v, tau)
            r['porpoising_limit'] = porpoising_limit(r['clb'], h.deadrise)
            r['porpoising_margin'] = r['porpoising_limit'] - tau
            return r
    return None


def porpoising_limit(clb, beta):
    """Critical trim [deg]: the lower of Savitsky (1964) fig. 18 and Celano (1998).

    Savitsky polynomials are the digitised curves used by the openplaning package (0, 10, 20 deg deadrise). They cover
    0.13 <= sqrt(CL/2) <= 0.30; below that range Celano's fit governs. Celano: 0.1197 beta^0.7651 exp(15.7132 x beta^-0.2629).
    """
    x = np.sqrt(clb / 2)
    s0 = -376.37 * x ** 3 + 329.74 * x ** 2 - 38.485 * x + 1.3415
    s10 = -356.05 * x ** 3 + 314.36 * x ** 2 - 41.674 * x + 3.5786
    s20 = -254.51 * x ** 3 + 239.65 * x ** 2 - 23.936 * x + 3.0195
    sav = float(np.interp(beta, [0, 10, 20], [s0, s10, s20]))
    cel = float(0.1197 * beta ** 0.7651 * np.exp(15.7132 * x * beta ** -0.2629)) if beta > 1 else sav
    return min(sav, cel)
