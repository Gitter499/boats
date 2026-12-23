"""Watertight hull surfaces for CFD, generated from the live cad/lines.py modules (no copied dimensions).

Body axes: x forward from the transom, y starboard, z up from the keel [m].
World axes: the same, after trimming bow-up by tau about the transom keel point and lowering that point to z = -draft;
the undisturbed water surface is z = 0. Water flows towards -x.
"""
from pathlib import Path
import hashlib
import os
import importlib.util
import numpy as np
import yaml

REPO = Path(os.environ.get('CFD_GEOM_ROOT', Path(__file__).resolve().parents[3]))   # set to a frozen copy to pin the design


def load_lines(boat):
    """Import <boat>/cad/lines.py under a unique name (both boats use the same module name)."""
    p = REPO / boat / 'cad' / 'lines.py'
    s = importlib.util.spec_from_file_location(f'{boat}_lines', p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def design(boat):
    return yaml.safe_load((REPO / boat / 'design.yaml').read_text())


def design_hash(boat):
    h = hashlib.sha256()
    for f in ('design.yaml', 'cad/lines.py'):
        h.update((REPO / boat / f).read_bytes())
    return h.hexdigest()[:12]


def shape_hash(family, shape=None):
    """Hash of the hull surface itself (0.01 mm), so edits of mass or electrics in design.yaml do not look like a new hull."""
    key = {'cat': 'roboboat', 'catlift': 'robo_lift', 'demi': 'robo_demi'}[shape or 'cat'] if family == 'roboboat' else {'fridsma': 'prism', 'roll': 'pep', 'naca': 'prism'}.get(family, family)
    if family in ('strakes', 'rollstrakes') or (family == 'roll' and shape):
        import strakes
        s = strakes.hull(shape)
    elif family == 'tabs':
        import tabs
        s = tabs.hull(shape)
    else:
        s = BUILD[key]()
    h = hashlib.sha256()
    for r in sorted(s):
        h.update(r.encode() + (np.round(s[r] * 1e5).astype(np.int64)).tobytes())
    return h.hexdigest()[:12]


# ---------------------------------------------------------------- surface builders
# A surface is {region: (n,3,3) triangle array}, outward normals.

def _strip(a, b):
    """Triangles between two polylines of equal length."""
    t = []
    for i in range(len(a) - 1):
        for tri in ((a[i], a[i + 1], b[i + 1]), (a[i], b[i + 1], b[i])):
            if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) > 1e-12:
                t.append(tri)
    return np.array(t).reshape(-1, 3, 3)


def _mirror(t):
    m = t * [1, -1, 1]
    return m[:, ::-1]


def _orient(t, ref):
    """Flip triangles so normals point away from the interior reference point of their own station."""
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    c = t.mean(axis=1)
    bad = np.einsum('ij,ij->i', n, c - ref(c)) < 0
    t[bad] = t[bad][:, ::-1]
    return t


def _hardchine(keel, chine, sheer):
    """Hull from three space curves sampled at common stations."""
    top = keel.copy()
    top[:, 0], top[:, 2] = sheer[:, 0], sheer[:, 2]                       # deck centreline
    mid = lambda c: np.c_[np.clip(c[:, 0], .02, keel[-1, 0] * .97), 0 * c[:, 0],
                          np.interp(c[:, 0], keel[:, 0], (keel[:, 2] + sheer[:, 2]) / 2)]
    s = {'bottom': _strip(keel, chine), 'side': _strip(chine, sheer), 'deck': _strip(sheer, top)}
    k, c, h, t = keel[0], chine[0], sheer[0], top[0]
    s['transom'] = np.array([[k, c, h], [k, h, t]])
    if chine[-1, 1] > 1e-6:                                # chine stops short of the centreline: close the blunt stem
        stem = np.array([[keel[-1], chine[-1], sheer[-1]]])
        s['side'] = np.r_[s['side'], stem]
    return {r: _orient(np.r_[q, _mirror(q)], mid) for r, q in s.items()}


def pep(lines=None):
    L = lines or load_lines('pep')
    return _hardchine(*L.curves(401))


def _loft(sections, xs, y0):
    """Closed tube through equal-length section rings, split into side/bottom ('hull'), 'transom', 'bow' and 'deck'."""
    nz = sections[0][:, 1]
    hull, deck = [], []
    m = len(sections[0])
    R = [np.c_[np.full(m, x), s] for x, s in zip(xs, sections)]
    for a, b in zip(R[:-1], R[1:]):
        for j in range(m):
            k = (j + 1) % m
            flat = a[j, 2] > .999 * nz.max() and a[k, 2] > .999 * nz.max()
            for tri in ((a[j], b[j], b[k]), (a[j], b[k], a[k])):
                if np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0])) > 1e-13:
                    (deck if flat else hull).append(tri)
    cap = []
    for r, x in ((R[0], xs[0]), (R[-1], xs[-1])):
        c = r.mean(axis=0)
        cap.append(np.array([[c, r[j], r[(j + 1) % m]] for j in range(m)]))
    ref = lambda c: np.c_[np.clip(c[:, 0], xs[0] + .01, xs[-1] - .01), np.full(len(c), y0),
                          np.full(len(c), .9 * nz.max())]
    out = {'side': np.array(hull), 'deck': np.array(deck), 'transom': cap[0], 'bow': cap[1]}
    out = {k: _orient(v, ref) for k, v in out.items()}
    out['side'] = np.r_[out['side'], out.pop('bow')]
    return out


def roboboat(lines=None, y0=None, nx=241):
    """One demihull (centreline at y0, default +separation/2). The other is supplied by the symmetry plane."""
    L = lines or load_lines('roboboat')
    y0 = L.SEP / 2 if y0 is None else y0
    x = np.unique(np.r_[np.linspace(0, L.LOA, nx), L.LOA - np.geomspace(1e-3, .05, 12)])
    return _loft([L.section(xi, y0, n=12) for xi in x], x, y0)


# Rocker of the stern-lifted comparison hull, [x / LOA, keel height m]. Only the aft third differs from the design.
LIFTED_STERN = [(0, .078), (.12, .040), (.35, .004)]


def robo_lift():
    from scipy.interpolate import PchipInterpolator
    L = load_lines('roboboat')
    x, z = L._rock.x / L.LOA, L._rock(L._rock.x)
    keep = x > LIFTED_STERN[-1][0] + 1e-6
    p = np.r_[np.array(LIFTED_STERN), np.c_[x[keep], z[keep]]]
    L._rock = PchipInterpolator(p[:, 0] * L.LOA, p[:, 1])
    return roboboat(L)


def wigley(length=4.0, nx=161, nz=25, freeboard=.05):
    """Standard parabolic Wigley hull, L/B = 10, B/T = 1.6, wall-sided above the waterline. Keel at z = 0."""
    b, t = length / 10, length / 16
    x = np.linspace(0, length, nx)
    zz = np.r_[np.linspace(0, 1, nz) * t, t + freeboard * length * np.linspace(.2, 1, 5)]
    fz = 1 - np.clip(1 - zz / t, 0, 1) ** 2
    y = b / 2 * np.outer(1 - (2 * x / length - 1) ** 2, fz)
    P = np.stack([np.broadcast_to(x[:, None], y.shape), y, np.broadcast_to(zz, y.shape)], -1)
    side = np.concatenate([_strip(P[:, j], P[:, j + 1]) for j in range(len(zz) - 1)])
    top = P[:, -1].copy()
    top[:, 1] = 0
    ref = lambda c: c * [1, 0, 1]
    refd = lambda c: c - [0, 0, 1]
    return {'side': _orient(np.r_[side, _mirror(side)], ref),
            'deck': _orient(np.r_[_strip(P[:, -1], top), _mirror(_strip(P[:, -1], top))], refd)}


def prism(length=1.143, beam=.2286, deadrise=20., depth=.13, n=201):
    """Fridsma (1969) style constant-deadrise hull. Prismatic for the aft L - b; the bow is a generic fair closure that
    stays dry in the planing condition used here."""
    x = np.linspace(0, length, n)
    u = np.clip((x - (length - beam)) / beam, 0, 1)
    zc = beam / 2 * np.tan(np.radians(deadrise))
    keel = np.c_[x, 0 * x, (depth - .012) * u ** 2.2]
    chine = np.c_[x, beam / 2 * (1 - u ** 2.5), zc + (depth - .006 - zc) * u ** 1.8]
    sheer = np.c_[x, beam / 2 * (1 - u ** 2.5), np.full(n, depth)]
    return _hardchine(keel, chine, sheer)


BUILD = {'pep': pep, 'roboboat': roboboat, 'robo_demi': lambda: roboboat(y0=0.0), 'robo_lift': robo_lift, 'wigley': wigley, 'prism': prism}


# ---------------------------------------------------------------- placement and hydrostatics

def rotation(trim_deg, heel_deg=0.0, yaw_deg=0.0):
    """Body to world for x forward, y to port, z up. Heel (starboard down +) about the body axis first, then trim (bow up +), then yaw
    (bow to starboard +): the order of NACA TN 4187 and of the seakeeping model."""
    t, h, w = np.radians([trim_deg, heel_deg, -yaw_deg])
    H = np.array([[1, 0, 0], [0, np.cos(h), -np.sin(h)], [0, np.sin(h), np.cos(h)]])
    T = np.array([[np.cos(t), 0, -np.sin(t)], [0, 1, 0], [np.sin(t), 0, np.cos(t)]])
    Y = np.array([[np.cos(w), -np.sin(w), 0], [np.sin(w), np.cos(w), 0], [0, 0, 1]])
    return Y @ T @ H


def place(surf, trim_deg, draft, heel=0.0, yaw=0.0, about=(0.0, 0.0)):
    """draft: of the transom keel point before heel. Heel and yaw turn the hull about the body point about = (x, z), which stays in place."""
    R = rotation(trim_deg, heel, yaw)
    c = np.array([about[0], 0, about[1]])
    w = body_to_world(about, trim_deg, draft)
    return {k: (v - c) @ R.T + [w[0], 0, w[1]] for k, v in surf.items()}


def body_to_world(p, trim_deg, draft):
    t = np.radians(trim_deg)
    x, z = p
    return np.array([x * np.cos(t) - z * np.sin(t), x * np.sin(t) + z * np.cos(t) - draft])


def _clip_below(t):
    """Clip triangles to z <= 0, returning triangles."""
    out = []
    for tri in t:
        z = tri[:, 2]
        if (z <= 0).all():
            out.append(tri)
            continue
        if (z >= 0).all():
            continue
        poly = []
        for i in range(3):
            p, q = tri[i], tri[(i + 1) % 3]
            if p[2] <= 0:
                poly.append(p)
            if (p[2] < 0) != (q[2] < 0) and p[2] != q[2]:
                poly.append(p + (q - p) * (p[2] / (p[2] - q[2])))
        for i in range(1, len(poly) - 1):
            out.append(np.array([poly[0], poly[i], poly[i + 1]]))
    return np.array(out).reshape(-1, 3, 3)


def hydrostatics(surf, trim_deg, draft, wet_regions=None):
    """Displaced volume, centre of buoyancy (world x, z) and wetted area below z = 0 (surface as given)."""
    w = place(surf, trim_deg, draft)
    t = _clip_below(np.concatenate(list(w.values())))
    if len(t) == 0:
        return dict(volume=0., xb=0., zb=0., wetted=0.)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
    c = t.mean(axis=1)
    vol = np.sum(n[:, 2] * c[:, 2])                       # integral of z dA_z over the wetted skin (= volume)
    m = (t + t[:, [1, 2, 0]]) / 2                         # edge midpoints: exact quadrature for quadratics
    mx = np.sum(n[:, 2] * np.mean(m[:, :, 0] * m[:, :, 2], axis=1))
    mz = np.sum(n[:, 2] * np.mean(m[:, :, 2] ** 2, axis=1)) / 2
    s = np.linalg.norm(n, axis=1).sum()
    return dict(volume=vol, xb=mx / vol, zb=mz / vol, wetted=s)


def float_level(surf, volume, xg, zg, trim0=0.0, draft0=.06):
    """Static equilibrium: draft and trim with displaced volume and G over B. xg, zg in body axes."""
    from scipy.optimize import fsolve

    def f(p):
        h = hydrostatics(surf, p[0], p[1])
        return [(h['volume'] - volume) / volume, h['xb'] - body_to_world((xg, zg), *p)[0]]
    return fsolve(f, [trim0, draft0], xtol=1e-6)


def write_stl(surf, path):
    with open(path, 'w') as f:
        for name, t in surf.items():
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            n /= np.linalg.norm(n, axis=1)[:, None]
            f.write(f'solid {name}\n')
            for ni, tri in zip(n, t):
                f.write('facet normal %.6e %.6e %.6e\nouter loop\n' % tuple(ni))
                for v in tri:
                    f.write('vertex %.8e %.8e %.8e\n' % tuple(v))
                f.write('endloop\nendfacet\n')
            f.write(f'endsolid {name}\n')


def is_closed(surf, digits=7):
    """Every edge is shared by an even number of triangles."""
    t = np.round(np.concatenate(list(surf.values())), digits)
    _, i = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    i = i.reshape(-1, 3)
    e = np.sort(np.r_[i[:, :2], i[:, 1:], i[:, [2, 0]]], axis=1)
    _, n = np.unique(e, axis=0, return_counts=True)
    return bool((n % 2 == 0).all())


if __name__ == '__main__':
    for k, b in BUILD.items():
        s = b()
        t = np.concatenate(list(s.values()))
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
        print(f'{k:10s} {len(t):6d} triangles  closed {is_closed(s)}  volume {np.sum(n[:, 2] * t[:, :, 2].mean(axis=1)):.5f} m3  '
              f'x {t[..., 0].min():.3f}..{t[..., 0].max():.3f}  y {t[..., 1].min():.3f}..{t[..., 1].max():.3f}  z {t[..., 2].min():.3f}..{t[..., 2].max():.3f}')
