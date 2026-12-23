"""Demihull shape for the RoboBoat catamaran, designed around two template cuts in foam.

The hull is the intersection of a side-view profile (rocker and raked bow) and a plan-view outline, with sanded bilge
radii. That is exactly what the builder cuts: three 2-inch foam planks laminated to a 152 mm block, profile cut, then plan cut.
x forward from the transom, y to port from the demihull centreline, z up from the keel low point [m].
"""
from pathlib import Path
import numpy as np
import yaml
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon

D = yaml.safe_load((Path(__file__).resolve().parents[1] / 'design.yaml').read_text())
H = D['hull']
LOA, B, DEPTH, SEP = H['loa'], H['demihull_beam'], H['demihull_depth'], H['separation']
RB = H['bilge_radius']

_plan = PchipInterpolator(np.array([0, .10, .30, .55, .75, .88, .96, 1.0]) * LOA,
                          np.array([.475, .487, .5, .5, .43, .29, .13, .035]) * B)
_rock = PchipInterpolator(np.array([0, .12, .35, .60, .80, .92, .98, 1.0]) * LOA,
                          np.array([.036, .015, 0, 0, .012, .042, .085, .130]))


def half_breadth(x): return _plan(np.clip(x, 0, LOA))
def keel(x): return _rock(np.clip(x, 0, LOA))


def section(x, dy=0.0, n=6):
    """Closed (y,z) polygon with rounded bilges."""
    b, k = float(half_breadth(x)), float(keel(x))
    r = min(RB, b * .92, (DEPTH - k) * .6)
    a = np.linspace(-np.pi / 2, 0, n)
    st = np.c_[b - r + r * np.cos(a), k + r + r * np.sin(a)]
    pts = np.r_[st, [[b, DEPTH]], [[-b, DEPTH]], (st * [-1, 1])[::-1]]
    return pts + [dy, 0]


def stations(n=61, both=True):
    from shapely.ops import unary_union
    out = []
    for x in np.linspace(0, LOA, n):
        ps = [Polygon(section(x, s * SEP / 2)) for s in ((-1, 1) if both else (0,))]
        out.append((x, unary_union(ps)))
    return out


def offsets(draft, nx=81, nz=21):
    """Half-breadth grid y(x,z) below the waterline for the thin-ship code; z from -draft to 0."""
    x = np.linspace(0, LOA, nx)
    z = np.linspace(0, draft, nz)
    y = np.zeros((nx, nz))
    for i, xi in enumerate(x):
        p = Polygon(section(xi))
        for j, zj in enumerate(z):
            b, k = float(half_breadth(xi)), float(keel(xi))
            r = min(RB, b * .92, (DEPTH - k) * .6)
            h = zj - k
            y[i, j] = 0 if h <= 0 else (b if h >= r else b - r + np.sqrt(max(r * r - (r - h) ** 2, 0)))
    return x - LOA / 2, z - draft, y
