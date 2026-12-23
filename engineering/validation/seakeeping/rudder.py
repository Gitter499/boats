"""Rudder of the PEP boat from its drawn geometry: lift slope of the wetted blade (vortex lattice and Whicker-Fehlner), propeller race over it, and lift
once the suction side fills with air."""
import numpy as np
from numba import njit


def vlm_slope(ar, image=0, n=24, m=8):
    """Lattice result extrapolated to zero panel size (first-order error, two grids)."""
    return 2 * lattice(ar, image, 2 * n, 2 * m) - lattice(ar, image, n, m)


def lattice(ar, image, n, m):
    """Lift slope [1/rad] of a flat rectangle of span/chord ar at small angle, horseshoe vortex lattice.
    image = -1: the root is at a free surface at high Froude number (pressure and so potential zero there); +1: solid wall; 0: free root."""
    th = np.linspace(0, np.pi, n + 1)
    z = ar * .5 * (1 - np.cos(th))                                    # span from the root, chord = 1
    x = np.arange(m + 1) / m
    zc = .5 * (z[1:] + z[:-1])
    X, Z = np.meshgrid(x[:-1] + .75 / m, zc, indexing='ij')           # collocation at 3/4 of a panel
    B, A1 = np.meshgrid(x[:-1] + .25 / m, z[:-1], indexing='ij')
    A2 = np.meshgrid(x[:-1], z[1:], indexing='ij')[1]
    px, pz, bx, z1, z2 = X.ravel(), Z.ravel(), B.ravel(), A1.ravel(), A2.ravel()

    def w(z1, z2):
        """Normal velocity of planar horseshoes with bound leg at bx from z1 to z2 and legs to x = infinity."""
        dx = px[:, None] - bx[None]
        a, b = pz[:, None] - z1[None], pz[:, None] - z2[None]
        ra, rb = np.hypot(dx, a), np.hypot(dx, b)
        return ((a / ra - b / rb) / dx + (1 + dx / ra) / a - (1 + dx / rb) / b) / (4 * np.pi)
    M = w(z1, z2)
    if image: M = M + image * w(-z2, -z1)
    g = np.linalg.solve(M, np.ones(len(px)))
    return 2 * float((g * (z2 - z1)).sum()) / ar


def whicker_fehlner(ar):
    """Lift slope of low-aspect-ratio control surfaces (DTMB 933, 1958), unswept."""
    return 1.8 * np.pi * ar / (np.sqrt(ar * ar + 4) + 1.8)


def blade(D):
    """Wetted part of the drawn blade (below the keel line; the flow leaves the transom there), its lift slope and its position."""
    r = D['propulsion']['rudder']
    x, _, top = np.array(D['layout']['rudder']) / 1e3
    c, tip = r['chord_mm'] / 1e3, top - r['span_mm'] / 1e3
    h = min(top, 0.0) - tip
    ar = h / c
    free, surf = vlm_slope(ar), vlm_slope(ar, -1)
    # inviscid slope with the free surface, times the viscous loss that Whicker-Fehlner's fit shows against the free-tip lattice
    return dict(chord=c, wet=h, area=c * h, ar=ar, x=x, z=min(top, 0.0) - h / 2, top=min(top, 0.0), tip=tip, wf=whicker_fehlner(ar), vlm_free=free, vlm_surface=surf,
                slope=surf * whicker_fehlner(ar) / free)


@njit(cache=True, fastmath=True)
def race(va, T, rho, d, x, c):
    """Propeller race at distance x behind the disc, Soeding's formulas (Brix 1993): corrected mean speed, radius, and lift factor for its finite width."""
    r0 = .5 * d
    vi = np.sqrt(va * va + max(T, 0.0) * 8 / (rho * np.pi * d * d))
    ri = r0 * np.sqrt(.5 * (1 + va / vi))
    q, k = .14 * (ri / r0) ** 3, (x / r0) ** 1.5
    rx = r0 * (q + ri / r0 * k) / (q + k)
    vx = vi * (ri / rx) ** 2
    dr = .15 * x * (vx - va) / (vx + va)
    vc = (vx - va) * (rx / (rx + dr)) ** 2 + va
    f = 2 * (2 / (2 + .886 * (rx + dr) / c)) ** 8
    return vc, rx + dr, (va / vc) ** f


@njit(cache=True, fastmath=True)
def lift(al, slope, clm, ar, vent, av, hyd):
    """Lift and drag coefficient at flow angle al. vent = 0: suction side stays wet up to clm. vent = 1: it is open to the air beyond av [rad], where
    only the pressure side works: Kirchhoff plate at the angle left after downwash, plus the static head hyd = 2 g h_mean / V^2."""
    a, sg = abs(al), 1.0 if al >= 0 else -1.0
    cl = slope * a
    if cl > clm: cl = clm * (1 - .35 * min((cl - clm) / (2 * clm), 1.0))
    cd = .012 + cl * cl / (.9 * np.pi * ar) + .3 * np.sin(a) ** 2
    if vent > 0 and a > av - .05:
        k = 2 * np.pi * np.sin(a) / (4 + np.pi * np.sin(a))
        e = max(a - k / (np.pi * ar), 0.0)
        n = 2 * np.pi * np.sin(e) / (4 + np.pi * np.sin(e)) + hyd
        w = min((a - av + .05) / .1, 1.0)
        cl += w * (min(n * np.cos(a), cl) - cl)
        cd += w * (max(n * np.sin(a) + .008, .012) - cd)
    return sg * cl, cd


@njit(cache=True, fastmath=True)
def forces(ue, ve, de, T, rho, d, slip, g):
    """Side-force and drag of the blade in body axes. g = [chord, wetted height, slope, clm, aspect, x behind disc, top z, tip z, disc z, vent, vent angle]
    (z up from any datum). slip = 0 leaves the propeller race out."""
    fx = fy = 0.0
    c, h = g[0], g[1]
    vc, rx, lam = race(max(ue, .05), T, rho, d, g[5], c) if slip > 0 else (ue, 0.0, 1.0)
    cov = min(max((min(g[6], g[8] + rx) - max(g[7], g[8] - rx)) / h, 0.0), 1.0) if slip > 0 else 0.0
    for part, vx, k in ((cov, vc, lam), (1 - cov, max(ue, .05), 1.0)):
        if part <= 0: continue
        V2 = vx * vx + ve * ve
        V = np.sqrt(V2)
        cl, cd = lift(de + np.arctan2(ve, vx), g[2], g[3], g[4], g[9], g[10], 9.81 * h / V2)
        q = .5 * rho * V2 * c * h * part
        L, D = q * cl * k, q * cd
        fx += (L * ve - D * vx) / V
        fy -= (L * vx + D * ve) / V
    return fx, fy
