"""Hydrostatics of closed triangle meshes at any attitude, 0 to 180 degrees of heel.

The displaced volume is the sum of signed tetrahedra from a point on the water plane to the clipped surface triangles. The
water-plane cap contributes nothing because it contains the apex, so volume and centroid are exact for a faceted hull.
Axes as in the CAD: x forward, y to port, z up. Heel > 0 puts the +y (port) side down, trim > 0 lifts the bow.
"""
import numpy as np
from scipy.optimize import brentq


def rot(heel, trim):
    """Body -> earth for heel then trim [deg]."""
    f, t = np.radians(heel), np.radians(trim)
    rx = np.array([[1, 0, 0], [0, np.cos(f), np.sin(f)], [0, -np.sin(f), np.cos(f)]])       # +y goes down
    ry = np.array([[np.cos(t), 0, -np.sin(t)], [0, 1, 0], [np.sin(t), 0, np.cos(t)]])       # +x goes up
    return ry @ rx


def clip(tri):
    """Triangles (n,3,3) with z measured from the water plane -> triangles of the part with z<0."""
    z = tri[:, :, 2]
    below = z < 0
    k = below.sum(1)
    out = [tri[k == 3]]
    for n in (1, 2):
        q = tri[k == n]
        if not len(q):
            continue
        b = below[k == n]
        odd = np.argmax(b if n == 1 else ~b, axis=1)                 # the single vertex on its own side
        i = np.arange(len(q))
        a, c, d = q[i, odd], q[i, (odd + 1) % 3], q[i, (odd + 2) % 3]
        p1 = a + (c - a) * (a[:, 2] / (a[:, 2] - c[:, 2]))[:, None]
        p2 = a + (d - a) * (a[:, 2] / (a[:, 2] - d[:, 2]))[:, None]
        if n == 1:
            out.append(np.stack([a, p1, p2], 1))
        else:
            out.append(np.stack([p1, c, d], 1))
            out.append(np.stack([p1, d, p2], 1))
    return np.concatenate(out)


def displaced(tri, R, sink):
    """Volume and first moments (earth axes, origin on the water plane) of mesh tri placed by rotation R, lowered by `sink`."""
    t = tri @ R.T
    t[:, :, 2] -= sink
    t = clip(t)
    if not len(t):
        return 0.0, np.zeros(3)
    v = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6
    return float(v.sum()), (v[:, None] * t.sum(1) / 4).sum(0)


class Body:
    """Buoyant body made of one or more closed meshes. frac scales a mesh's buoyancy, e.g. a partly holed hull."""

    def __init__(self, meshes, fracs=None):
        self.t = [v[f] for v, f in meshes]
        self.f = fracs or [1.0] * len(self.t)
        self.vol = sum(k * displaced(t, np.eye(3), 1e3)[0] for k, t in zip(self.f, self.t))

    def disp(self, R, sink):
        v, m = 0.0, np.zeros(3)
        for k, t in zip(self.f, self.t):
            a, b = displaced(t, R, sink)
            v, m = v + k * a, m + k * b
        return v, m

    def sink_for(self, R, vol):
        lo = min((t @ R.T)[:, :, 2].min() for t in self.t)
        hi = max((t @ R.T)[:, :, 2].max() for t in self.t)
        return brentq(lambda s: self.disp(R, s)[0] - vol, lo - .01, hi + .01, xtol=1e-6)

    def levers(self, heel, trim, vol, cg):
        """GZ (+ = rights the boat) and longitudinal lever (+ = bow-up moment) at fixed heel and trim with the right displacement.
        Also returns the sinkage and the height of B above G."""
        R = rot(heel, trim)
        s = self.sink_for(R, vol)
        v, m = self.disp(R, s)
        g = R @ np.asarray(cg)
        b = m / v
        return b[1] - g[1], b[0] - g[0], s, b[2] - (g[2] - s)

    def trim_eq(self, heel, vol, cg, guess=0.0, lim=89.0):
        """Free-to-trim: trim where the longitudinal lever is zero, found downhill from the guess, so the root is stable."""
        f = lambda t: self.levers(heel, t, vol, cg)[1]
        a, fa = guess, f(guess)
        step = 1.0 if fa > 0 else -1.0                               # buoyancy ahead of G lifts the bow
        for _ in range(400):
            b = a + step
            if abs(b) > lim:
                return None
            fb = f(b)
            if fa * fb <= 0:
                return brentq(f, min(a, b), max(a, b), xtol=1e-4)
            a, fa = b, fb
        return None

    def gz_curve(self, vol, cg, heels=np.arange(0, 181, 2.5)):
        """Free-trimming righting arm: columns heel, GZ, trim, sinkage."""
        out, g = [], 0.0
        for h in heels:
            t = self.trim_eq(h, vol, cg, g)
            if t is None:
                out.append((h, np.nan, np.nan, np.nan))
                continue
            g = t
            a = self.levers(h, t, vol, cg)
            out.append((h, a[0], t, a[2]))
        return np.array(out)

    def equilibria(self, vol, cg, starts=None):
        """Stable floating attitudes, found by following the hydrostatic torque downhill from many starts."""
        found = []
        for h0, t0 in starts or [(h, t) for h in (0, 30, -30, 80, -80, 130, -130, 180) for t in (0, 40, -40)]:
            R = rot(h0, t0)
            for _ in range(1500):
                try:
                    s = self.sink_for(R, vol)
                except ValueError:
                    s = None
                    break
                v, m = self.disp(R, s)
                r = m / v - (R @ np.asarray(cg) - [0, 0, s])
                w = np.array([r[1], -r[0]])                           # torque of a unit up-force at B about G
                n = np.hypot(*w)
                if n < 2e-6:
                    break
                w = w * min(5.0, .2 / n)
                n = np.hypot(*w)
                kx, ky = w / n
                K = np.array([[0, 0, ky], [0, 0, -kx], [-ky, kx, 0]])
                R = (np.eye(3) + np.sin(n) * K + (1 - np.cos(n)) * K @ K) @ R
            if s is None:
                continue
            up = R[2]                                                 # earth vertical in body axes
            if not any(np.dot(up, u[0]) > .998 for u in found):
                found.append((up, s, float(r[2]), R))
        return found


def heel_trim(R):
    """Heel [deg, +y side (port) down +] and trim [deg, bow up +] of a body->earth rotation."""
    trim = np.degrees(np.arcsin(np.clip(R[2, 0], -1, 1)))
    heel = np.degrees(np.arctan2(-R[2, 1], R[2, 2]))
    return heel, trim


def loft(sections):
    """Closed mesh from equal-count polygons [(n,3)], capped at both ends (fan about the mean point)."""
    n, m = len(sections), len(sections[0])
    v = np.concatenate(sections)
    f = []
    for i in range(n - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            f += [(a, b, b + m), (a, b + m, a + m)]
    c0, c1 = len(v), len(v) + 1
    v = np.vstack([v, sections[0].mean(0), sections[-1].mean(0)])
    for j in range(m):
        f.append((c0, (j + 1) % m, j))
        f.append((c1, (n - 1) * m + j, (n - 1) * m + (j + 1) % m))
    f = np.array(f)
    t = v[f]
    if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) < 0:
        f = f[:, ::-1]
    return v, f


def box(l, b, d):
    s = np.array([[-b / 2, 0], [b / 2, 0], [b / 2, d], [-b / 2, d]])
    return loft([np.c_[np.full(4, x), s] for x in (-l / 2, l / 2)])


def pep_hull(L, n=61):
    """Watertight PEP hull (keel, chine, sheer, flat deck) as a mesh in metres."""
    k, c, s = L.curves(401)
    at = lambda q, j, x: float(np.interp(x, q[:, 0], q[:, j]))
    sec = []
    for x in np.linspace(0, L.LOA - .004, n):
        zk, yc, zc, ys, zs = at(k, 2, x), at(c, 1, x), at(c, 2, x), at(s, 1, x), at(s, 2, x)
        yc, ys = max(yc, 1e-3), max(ys, 1.5e-3)
        sec.append(np.array([[x, 0, zk], [x, yc, zc], [x, ys, zs], [x, 0, zs], [x, -ys, zs], [x, -yc, zc]]))
    return loft(sec)


def robo_hull(L, side, n=61):
    """One demihull. side = +1 port, -1 starboard."""
    return loft([np.c_[np.full(len(p), x), p] for x in np.linspace(0, L.LOA, n) for p in [L.section(x, side * L.SEP / 2)]])
