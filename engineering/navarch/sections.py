"""Hydrostatics from closed transverse sections (works at any heel and trim).

A hull is a list of (x, polygon) where polygon is a shapely Polygon in (y, z). Decked hulls are watertight up to
their deck; for an open or hatch-down hull the caller supplies the downflooding point separately.
"""
import numpy as np
from shapely.geometry import Polygon, box
from shapely import affinity
from scipy.optimize import brentq, fsolve


def _clip(poly, heel, zwl):
    """Area and centroid (body axes) of the part of poly below the waterline.
    zwl: waterline height on the centreline at this station (body z)."""
    p = affinity.rotate(poly, -heel, origin=(0, 0))   # heel to starboard (+y down)
    w = p.intersection(box(-5, -5, 5, zwl * np.cos(np.radians(heel))))
    if w.is_empty:
        return 0.0, 0.0, 0.0
    c = affinity.rotate(w.centroid, heel, origin=(0, 0))
    return w.area, c.x, c.y


def immersed(stations, z0, trim=0.0, heel=0.0):
    """z0: waterline height at x=0 on centreline; trim [deg] bow-up positive lowers it forward."""
    xs = np.array([s[0] for s in stations])
    r = np.array([_clip(p, heel, z0 - x * np.tan(np.radians(trim))) for x, p in stations])
    a = r[:, 0]
    v = np.trapezoid(a, xs)
    if v < 1e-9:
        return 0.0, 0.0, 0.0, 0.0
    return v, np.trapezoid(a * xs, xs) / v, np.trapezoid(a * r[:, 1], xs) / v, np.trapezoid(a * r[:, 2], xs) / v


def float_at(stations, mass, lcg, vcg, rho, heel=0.0):
    """Free-to-trim equilibrium. Returns dict with z0, trim, righting arm GZ."""
    target = mass / rho

    def z_for(trim):
        f = lambda z: immersed(stations, z, trim, heel)[0] - target
        lo, hi = -0.2, 0.8
        return brentq(f, lo, hi, xtol=1e-5)

    def mom(trim):
        z = z_for(trim)
        _, lcb, _, vcb = immersed(stations, z, trim, heel)
        t = np.radians(trim)
        return (lcb - lcg) * np.cos(t) - (vcb - vcg) * np.sin(t) * -1

    ts = np.linspace(-8, 8, 33)
    ms = []
    for t in ts:
        try: ms.append(mom(t))
        except ValueError: ms.append(np.nan)
    trim = None
    for a, b, ma, mb in zip(ts[:-1], ts[1:], ms[:-1], ms[1:]):
        if np.isfinite(ma * mb) and ma * mb <= 0:
            trim = brentq(mom, a, b, xtol=1e-4)
            break
    if trim is None:
        return None
    z = z_for(trim)
    v, lcb, tcb, vcb = immersed(stations, z, trim, heel)
    h = np.radians(heel)
    gz = tcb * np.cos(h) - (vcb - vcg) * np.sin(h) * -1
    # horizontal distance between B and G in the heeled frame (positive = righting)
    yb = tcb * np.cos(h) + vcb * np.sin(h)
    yg = vcg * np.sin(h)
    return dict(z0=z, trim=trim, lcb=lcb, tcb=tcb, vcb=vcb, gz=yb - yg, volume=v)
