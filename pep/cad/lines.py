"""Hull lines for the PEP race boat, defined by three space curves (keel, chine, sheer) and developable panels.

x forward from the transom, y to port, z up (right-handed) from the keel at the transom [m]. All parameters come from pep/design.yaml.
"""
from pathlib import Path
import numpy as np
import yaml
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.optimize import minimize_scalar

D = yaml.safe_load((Path(__file__).resolve().parents[1] / 'design.yaml').read_text())
H = D['hull']
LOA, BC, BS, BETA, DEPTH = H['loa'], H['chine_beam'], H['sheer_beam'], np.radians(H['deadrise_deg']), H['depth']
ZC = BC / 2 * np.tan(BETA)          # chine height aft
N = 121


def _curve(px, pv):
    return PchipInterpolator(np.array(px) * LOA, np.array(pv))


def curves(n=N):
    """Sampled keel, chine, sheer as (n,3) arrays, each parameterised 0..1 from transom to stem."""
    s = np.linspace(0, 1, n)
    # Keel: straight for the aft 58 %, then a fair rise to the stem head
    xk = s * (LOA - 0.005)
    zk = np.where(xk <= .58 * LOA, 0.0, (DEPTH - 0.055) * (np.clip(xk / LOA - .58, 0, 1) / .42) ** 2.6)
    keel = np.c_[xk, 0 * s, zk]
    # Chine: parallel aft, sweeping in and up to meet the stem above the waterline
    xc = s * (LOA - 0.004)
    yc = BC / 2 * (1 - (np.clip(xc / LOA - .50, 0, 1) / .50) ** 2.3)
    zc = ZC + 0.185 * (np.clip(xc / LOA - .50, 0, 1) / .50) ** 2.0
    chine = np.c_[xc, np.maximum(yc, 0.0), zc]
    # Sheer: slight taper aft, full forward for reserve buoyancy
    xs = s * LOA
    ys = BS / 2 * (1 - (np.clip(xs / LOA - .45, 0, 1) / .55) ** 2.6)
    sheer = np.c_[xs, np.maximum(ys, 0.0), np.full(n, DEPTH)]
    return keel, chine, sheer


class Curve3:
    def __init__(self, pts):
        self.s = np.linspace(0, 1, len(pts))
        self.cs = CubicSpline(self.s, pts)
        self.d = self.cs.derivative()

    def __call__(self, t): return self.cs(np.clip(t, 0, 1))
    def tan(self, t): return self.d(np.clip(t, 0, 1))


def developable_map(a: Curve3, b: Curve3, n=101, window=.16, smooth=6.0):
    """Pair parameters (ta, tb) so each ruling lies in one tangent plane of both curves.
    Dynamic programming over a grid: minimise twist plus a smoothness penalty, monotone in both."""
    ta = np.linspace(0, 1, n)
    offs = np.linspace(-window, window, 65)
    cost = np.full((n, len(offs)), 1e9)
    for i, t in enumerate(ta):
        for k, o in enumerate(offs):
            u = t + o
            if u < 0 or u > 1:
                continue
            r = b(u) - a(t)
            nr = np.linalg.norm(r)
            if nr < 1e-6:
                cost[i, k] = 0
                continue
            tw = np.dot(np.cross(a.tan(t), b.tan(u)), r) / (np.linalg.norm(a.tan(t)) * np.linalg.norm(b.tan(u)) * nr + 1e-12)
            cost[i, k] = tw * tw
    # ends fixed at (0,0) and (1,1): transom and stem are cut square
    mid = len(offs) // 2
    c = np.full_like(cost, 1e9)
    back = np.zeros_like(cost, int)
    c[0, mid] = 0
    do = offs[1] - offs[0]
    step = 1 / (n - 1)
    for i in range(1, n):
        for k in range(len(offs)):
            if cost[i, k] > 1e8:
                continue
            lo = max(0, k - 3)
            hi = min(len(offs), k + 4)
            prev = c[i - 1, lo:hi] + smooth * ((offs[lo:hi] - offs[k])) ** 2
            prev = np.where((offs[k] - offs[lo:hi]) + step > 1e-4, prev, 1e9)      # keep monotone
            j = int(np.argmin(prev))
            c[i, k] = prev[j] + cost[i, k]
            back[i, k] = lo + j
    k = mid
    path = [k]
    for i in range(n - 1, 0, -1):
        k = back[i, k]
        path.append(k)
    path = path[::-1]
    return ta, np.clip(ta + offs[path], 0, 1), np.array([cost[i, p] for i, p in enumerate(path)])


def unroll(pa, pb):
    """Flatten a ruled strip between polylines pa and pb by laying triangles down in the plane.
    Returns flat a, flat b and the worst edge-length error."""
    n = len(pa)
    d = lambda p, q: np.linalg.norm(p - q)
    A = [np.array([0.0, 0.0])]
    B = [np.array([0.0, d(pa[0], pb[0])])]

    def place(p, q, rp, rq, side):
        L = np.linalg.norm(q - p)
        if L < 1e-9:
            return p + np.array([rp, 0])
        x = (rp ** 2 - rq ** 2 + L ** 2) / (2 * L)
        h = np.sqrt(max(rp ** 2 - x ** 2, 0))
        e = (q - p) / L
        nrm = np.array([e[1], -e[0]]) * side
        return p + e * x + nrm * h

    for i in range(1, n):
        a_new = place(A[-1], B[-1], d(pa[i], pa[i - 1]), d(pa[i], pb[i - 1]), 1)
        b_new = place(a_new, B[-1], d(pb[i], pa[i]), d(pb[i], pb[i - 1]), -1)
        A.append(a_new)
        # choose the solution on the forward side
        alt = place(a_new, B[-1], d(pb[i], pa[i]), d(pb[i], pb[i - 1]), 1)
        B.append(b_new if b_new[0] >= alt[0] else alt)
    return np.array(A), np.array(B)


def panels():
    k, c, s = (Curve3(p) for p in curves())
    out = {}
    for name, a, b in (('bottom', k, c), ('side', c, s)):
        ta, tb, tw = developable_map(a, b)
        pa, pb = np.array([a(t) for t in ta]), np.array([b(t) for t in tb])
        fa, fb = unroll(pa, pb)
        out[name] = dict(pa=pa, pb=pb, fa=fa, fb=fb, twist=np.degrees(np.arcsin(np.sqrt(np.clip(tw, 0, 1)))))
    return out


def section(x, deck=True):
    """Closed transverse section polygon at station x."""
    from shapely.geometry import Polygon
    k, c, s = curves(401)
    at = lambda q, j: float(np.interp(x, q[:, 0], q[:, j]))
    zk, yc, zc, ys, zs = at(k, 2), at(c, 1), at(c, 2), at(s, 1), at(s, 2)
    pts = [(0, zk), (yc, zc), (ys, zs), (-ys, zs), (-yc, zc)]
    return Polygon(pts).buffer(0)


def stations(n=61):
    return [(x, section(x)) for x in np.linspace(0, LOA - .01, n)]
