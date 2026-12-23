"""Flooding and large-angle stability models. Geometry and masses come from the CAD assembly and cad/lines.py; see run.py for the study."""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'seakeeping'))
from common import G, RHO, RHO_AIR, assembly, design, lines, mass_props, no_payload, silhouette   # noqa: E402
import hydro3d as H                                                                   # noqa: E402

DEG = np.degrees
BOXES = ('avionics box', 'power box', 'electronics case', 'battery box', 'esc')        # hollow: flooded, only their contents displace water
VOID = .8                                                                             # share of a hollow box that floods


def prism(x0, x1, hw, z0, z1):
    s = np.array([[-hw, z0], [hw, z0], [hw, z1], [-hw, z1]])
    return H.loft([np.c_[np.full(4, x), s] for x in (x0, x1)])


class Pep:
    def __init__(self, n=81):
        self.D, self.L, self.parts, self.rho = design('pep'), lines('pep'), assembly('pep'), RHO['pep']
        st = self.D['structure']
        self.hatch = (st['hatch_x_mm'][0] / 1e3, st['hatch_x_mm'][1] / 1e3, st['hatch_w_mm'] / 2e3, self.L.DEPTH + st['coaming_mm'] / 1e3)
        x0, x1, w, z = self.hatch
        self.hull = H.pep_hull(self.L, n)
        self.trunk = prism(x0, x1, w, self.L.DEPTH, z)                  # closed hatch adds the coaming volume
        self.intact = H.Body([self.hull, self.trunk])
        t = self.hull[0][self.hull[1]]
        self.side = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 1]).sum() / 4            # projected side area of the whole hull
        self.zc = .5 * self.L.DEPTH

    def props(self, payload=True, move=None): return mass_props(self.parts, (lambda n: True) if payload else no_payload, move)

    def coaming(self, n=9):
        """Hatch edge points: water enters here if the cover leaks or is off."""
        x0, x1, w, z = self.hatch
        return np.array([(x, s * w, z) for x in np.linspace(x0, x1, n) for s in (-1, 1)])

    def curve(self, mp, heels=np.arange(0, 181, 2.5), body=None):
        """heel, GZ, trim, sink, lowest hatch-edge height, lowest sheer height above water."""
        q = (body or self.intact).gz_curve(mp['mass'] / self.rho, mp['cg'], heels)
        k, c, s = self.L.curves(41)
        sheer = np.vstack([s, s * [1, -1, 1]])
        h = lambda p, r: ((p @ H.rot(r[0], r[2]).T)[:, 2] - r[3]).min() if np.isfinite(r[1]) else np.nan
        return np.c_[q, [h(self.coaming(), r) for r in q], [h(sheer, r) for r in q]]

    def solids(self, foam=None, boxes=False):
        """Everything that displaces water once the hull is full: ply, foam, metal, packs. foam replaces the CAD foam by a list of meshes."""
        tri, vol = [], 0.0
        for p in self.parts:
            if p['volume'] <= 0 or p['name'].startswith('wiring') or (foam is not None and p['group'] == 'foam'):
                continue
            t = p['verts'][p['faces']]
            hollow = any(p['name'].startswith(b) for b in BOXES) and not boxes
            tri.append((t, 1 - VOID if hollow else 1.0))
        for v, f in foam or []:
            tri.append((v[f], 1.0))
        b = H.Body.__new__(H.Body)
        one = np.concatenate([t for t, k in tri if k == 1.0])
        rest = [t for t, k in tri if k != 1.0]
        b.t, b.f = [one] + rest, [1.0] + [1 - VOID] * len(rest)
        b.vol = sum(k * H.displaced(t, np.eye(3), 1e3)[0] for k, t in zip(b.f, b.t))
        return b


def loose_water(P, mp, litres, heels, trim=None):
    """Righting arm with free water moving inside the intact hull: the water takes its own level surface at each heel."""
    inner = H.Body([P.hull])
    vw = litres / 1e3
    m = mp['mass'] + vw * P.rho
    out = []
    t = 0.0
    for h in heels:
        def lever(tr):
            R = H.rot(h, tr)
            sw = inner.sink_for(R, vw)
            v, mw = inner.disp(R, sw)
            cw = mw / v + [0, 0, sw]                                    # centroid of the water in earth axes, body origin
            g = (mp['mass'] * (R @ mp['cg']) + vw * P.rho * cw) / m
            s = P.intact.sink_for(R, m / P.rho)
            vb, mb = P.intact.disp(R, s)
            return mb / vb - (g - [0, 0, s])
        a, b = t, t + 1.0
        fa = lever(a)[0]
        b = a + (1.0 if fa > 0 else -1.0)
        for _ in range(60):
            fb = lever(b)[0]
            if fa * fb <= 0: break
            a, fa, b = b, fb, b + np.sign(b - a)
        t = brentq(lambda q: lever(q)[0], min(a, b), max(a, b), xtol=1e-3)
        out.append((h, lever(t)[1], t))
    return np.array(out)


def foam_prism(L, x0, x1, y0, y1, z0, z1, n=9, skin=.005, sym=True):
    """Foam blocks that fill the hull between |y| = y0 and min(y1, hull side) from max(z0, bottom) to z1; one mesh per side."""
    k, c, s = L.curves(401)
    at = lambda q, j, x: float(np.interp(x, q[:, 0], q[:, j]))
    out = []
    for sg in (1, -1) if sym else (1,):
        sec = []
        for x in np.linspace(x0, x1, n):
            zk, yc, zc, ys, zs = at(k, 2, x), at(c, 1, x), at(c, 2, x), at(s, 1, x), at(s, 2, x)
            top = min(z1, zs - skin)
            side = lambda z: yc + (ys - yc) * np.clip((z - zc) / (zs - zc), 0, 1) - skin if z >= zc else yc * (z - zk) / max(zc - zk, 1e-6) - skin
            bot = lambda y: zk + (zc - zk) * min(y / max(yc, 1e-6), 1.0) + skin
            lo = max(z0, bot(y0))
            zz = np.linspace(lo, max(top, lo + 1e-4), 6)
            outer = [(max(min(side(z), y1), y0 + 1e-5), z) for z in zz]
            inner = [(y0, z) for z in zz[::-1]]
            sec.append(np.array([[x, sg * y, z] for y, z in outer + inner]))
        out.append(H.loft(sec))
    return out


def vol(meshes): return sum(abs(H.displaced(v[f], np.eye(3), 1e3)[0]) for v, f in meshes)


class Robo:
    def __init__(self, n=61):
        self.D, self.L, self.parts, self.rho = design('roboboat'), lines('roboboat'), assembly('roboboat'), RHO['roboboat']
        self.port, self.stbd = H.robo_hull(self.L, -1, n), H.robo_hull(self.L, 1, n)
        case = [p for p in self.parts if p['name'] in ('electronics case', 'battery box')]
        self.boxes = [(p['verts'], p['faces']) for p in case]
        self.mp = mass_props(self.parts)

    def body(self, port=1.0, stbd=1.0, boxes=True):
        return H.Body([self.port, self.stbd] + (self.boxes if boxes else []), [port, stbd] + ([1.0] * len(self.boxes) if boxes else []))

    def cut(self, side, x0, x1, n=61):
        """Demihull with the length x0..x1 torn away: two closed pieces."""
        s = -1 if side == 'port' else 1
        f = lambda a, b: H.loft([np.c_[np.full(len(p), x), p] for x in np.linspace(a, b, n) for p in [self.L.section(x, s * self.L.SEP / 2)]])
        return [f(a, b) for a, b in ((0, x0), (x1, self.L.LOA)) if b - a > .01]


def wind_heel(q, mass, area, arm, v, cd=1.2):
    """Steady heel angle [deg] in a beam wind v [m/s] on a GZ curve (columns heel, GZ), or None if the boat goes over."""
    M = .5 * RHO_AIR * cd * area * arm * v * v
    h, gz = q[:, 0], q[:, 1] * mass * G
    d = gz - M                                                        # constant heeling moment, as in the IMO weather criterion
    i = np.where((d[:-1] < 0) & (d[1:] >= 0))[0]
    if d[0] >= 0: return 0.0
    return float(np.interp(0, [d[i[0]], d[i[0] + 1]], [h[i[0]], h[i[0] + 1]])) if len(i) else None


def limit_wind(q, mass, area, arm, cd=1.2, gust=False):
    """Steady beam wind that capsizes the boat, or with gust=True the wind whose sudden arrival uses up all righting energy."""
    h = np.radians(q[:, 0])
    gz = np.nan_to_num(q[:, 1]) * mass * G
    end = np.argmax((q[:, 1] < 0) & (q[:, 0] > 10)) or len(h)
    def over(v):
        d = gz[:end] - .5 * RHO_AIR * cd * area * arm * v * v
        return np.trapezoid(d, h[:end]) < 0 if gust else d.max() < 0
    return brentq(lambda v: 1.0 if over(v) else -1.0, .5, 200, xtol=.05)
