"""Design loads for both boats. Every constant names its source; every dimension comes from design.yaml or lines.py."""
import numpy as np
from .common import G

KN = 1.943844                                                                  # m/s -> knots
RHO = 1010.0                                                                   # brackish Elizabeth River, kg/m3


def pep_geom(D, L):
    """Bottom-panel geometry and waterline length."""
    H = D['hull']
    k, c, s = L.curves(401)
    draft = .095 * D['mass_kg']['all_up'] / 42
    xw = k[:, 0][np.where(k[:, 2] <= draft)[0][-1]]
    return dict(lwl=float(xw), bc=H['chine_beam'], beta=H['deadrise_deg'], draft=draft, m=D['mass_kg']['all_up'], loa=H['loa'])


def iso_bottom(g, v, length, width, x_mid, fw=.75, ncap=6.0):
    """ISO/DIS 12215-5.2 eq. 1-7. v m/s, panel length and width in m. Returns kPa and the factors.

    fw 0.75 (category C) and the 6 g cap (offshore racing row of table 2) are deliberately harsher than category D: 0.15 m chop on
    a 2 m hull scales to about 0.6 m on an 8 m one, and there is no crew to slow down."""
    V = v * KN
    n = .32 * (g['lwl'] / 10 / g['bc'] + .084) * (50 - np.clip(g['beta'], 10, 30)) * V ** 2 * g['bc'] ** 2 / g['m']
    n = min(n, ncap)
    base = .1 * g['m'] / g['lwl'] / g['bc'] * (1 + fw * n)
    ar = (.6 - (g['loa'] - 3) / 70) * g['lwl'] * g['bc']
    ad = min(length * width, 2.5 * width ** 2)
    u = (100 * ad / ar) ** .75
    kar = max((.455 - .35 * (u - 1.7) / (u + 1.7)) * 1.35, .25)
    kla = min(.13 * (.35 * V / np.sqrt(g['lwl']) + 4.14), 1)
    kl = float(np.interp(x_mid / g['lwl'], [.25, .6], [kla, 1]))
    # 2008 edition area factor, quoted from memory: kar = kR*0.1*m^0.15/AD^0.3 with kR = 1.5 - 3e-4*b. It is higher for small craft, so it is the one used.
    kar08 = max((1.5 - 3e-4 * width * 1000) * .1 * g['m'] ** .15 / ad ** .3, .25)
    pmin = 10 * (g['draft'] + g['loa'] / 17 * fw)
    return dict(n=n, base=base, kar=kar, kar08=kar08, kl=kl, p_dis=max(base * kar * kl, pmin), p=max(base * kar08 * kl, pmin))


def savitsky_brown(g, v, h13, trim=4.0):
    """Savitsky & Brown (1976) average impact acceleration at the CG [g]; the 1/10-highest value is 3.3 times it."""
    ft = 3.28084
    vk, L, b = v * KN, g['lwl'] * ft, g['bc'] * ft
    cd = g['m'] / RHO / g['bc'] ** 3
    return .0104 * (h13 * ft / b + .084) * trim / 4 * (5 / 3 - g['beta'] / 30) * (vk / np.sqrt(L)) ** 2 * (L / b) / cd


def impact_velocity(v, h, lam=2.0, trim=4.0):
    """Normal velocity [m/s] of the bottom onto a wave face: forward speed times (trim + mean face slope) plus orbital velocity."""
    slope = 2 * h / lam                                                        # mean slope of the rising face
    orb = np.pi * h / np.sqrt(2 * np.pi * lam / G)
    return v * np.sin(np.radians(trim) + slope) + orb


def wagner_slam(g, vn, le_frac=.35):
    """2-D Wagner wedge entry coupled to the boat's momentum. Returns t[s], c[m] wetted half breadth, V, dc/dt.
    le_frac: slamming length over LWL (keel and wave face are never parallel over the whole length)."""
    tb = np.tan(np.radians(g['beta']))
    M, Le = g['m'], le_frac * g['lwl']
    dt = 2e-5
    c, t, out = 1e-4, 0, []
    while c < g['bc'] / 2 and t < .2:
        V = vn * M / (M + .5 * np.pi * RHO * c ** 2 * Le)
        cd = np.pi * V / 2 / tb
        out.append((t, c, V, cd))
        c += cd * dt
        t += dt
    return np.array(out).T


def wagner_pressure(y, c, V, cd):
    """Wagner outer solution limited at the spray-root stagnation value [Pa] for horizontal distance y from the keel."""
    y = np.abs(y)
    peak = .5 * RHO * (cd ** 2 + V ** 2)
    r2 = np.maximum(c ** 2 - y ** 2, 1e-12)
    p = RHO * V * cd * c / np.sqrt(r2) - .5 * RHO * V ** 2 * y ** 2 / r2
    return np.where(y < c, np.clip(p, 0, peak), 0)


def rudder_force(r, v, cl=None):
    """Side force on a surface-piercing spade rudder [N]. Lift slope by Whicker & Fehlner's low-aspect-ratio formula, stall capped."""
    c, s = r['chord_mm'] / 1000, r['span_mm'] / 1000
    ar = s / c                                                                 # no end plate: it hangs below a planing transom
    a = 1.8 * np.pi * ar / (np.sqrt(ar ** 2 + 4) + 1.8)
    cl = min(a * np.radians(30), 1.1) if cl is None else cl
    return .5 * RHO * v ** 2 * c * s * cl, cl
