"""Post-processing without VTK or ParaView: reads the ascii surfaces OpenFOAM wrote, integrates hull quantities, draws two figures."""
import re
from pathlib import Path
import numpy as np
import foam
import geom

INK, INK2, GRID = '#191919', '#666666', '#e3e3e3'
BLUE, ORANGE, AQUA = '#257de0', '#f47230', '#00b894'                       # validated categorical slots 1-3
SEQ = ['#ffffff', '#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e']
DIV = ['#0e3d7e', '#2370cd', '#84b9f3', '#efefef', '#f5a3a3', '#dc3c3d', '#8c1f20']


def read_vtk(path):
    """Legacy ascii PolyData: points, polygons (list of index arrays), cell and point fields."""
    tok = Path(path).read_text().split('\n')
    i, pts, poly, cell, point, mode = 0, None, [], {}, {}, None
    buf = lambda i, n: _grab(tok, i, n)
    while i < len(tok):
        w = tok[i].split()
        if not w:
            i += 1
            continue
        if w[0] == 'POINTS':
            a, i = buf(i + 1, 3 * int(w[1]))
            pts = a.reshape(-1, 3)
        elif w[0] == 'POLYGONS':
            a, i = buf(i + 1, int(w[2]))
            a = a.astype(int)
            j = 0
            while j < len(a):
                poly.append(a[j + 1:j + 1 + a[j]])
                j += a[j] + 1
        elif w[0] in ('CELL_DATA', 'POINT_DATA'):
            mode = cell if w[0] == 'CELL_DATA' else point
            i += 1
        elif w[0] == 'FIELD':
            i += 1
        elif len(w) == 4 and w[3] in ('float', 'double', 'int') and w[1].isdigit():
            nc, nt = int(w[1]), int(w[2])
            a, i = buf(i + 1, nc * nt)
            mode[w[0]] = a.reshape(nt, nc) if nc > 1 else a
        else:
            i += 1
    return pts, poly, cell, point


def _grab(tok, i, n):
    out, got = [], 0
    while got < n:
        a = np.array(tok[i].split(), float)
        out.append(a)
        got += len(a)
        i += 1
    return np.concatenate(out) if out else np.zeros(0), i


def surfaces(d, name):
    """Merge the per-field files of the last write into one surface."""
    t = sorted(d.glob('postProcessing/surf/*'), key=lambda p: float(p.name))
    if not t:
        return None
    pts = poly = None
    cell, point = {}, {}
    for f in sorted(t[-1].glob('*.vtk')):
        if f.stem == name or f.stem.endswith('_' + name):
            p, q, c, v = read_vtk(f)
            if pts is None:
                pts, poly = p, q
            cell.update(c), point.update(v)
    return None if pts is None else dict(pts=pts, poly=poly, cell=cell, point=point)


def transom_lip(d, meta):
    """Deepest point of the meshed hull below the true bottom near the transom [mm], and how many vertices hang more than 0.1 % of the
    beam below it. snappyHexMesh can leave a wall there that works like an interceptor; its log does not always report it."""
    s = surfaces(d, 'hull')
    if s is None or 'bottom' not in meta['regions']:
        return {}
    R = geom.rotation(meta['trim'], meta.get('heel', 0), meta.get('yaw', 0))
    b = (s['pts'] - [meta['cg_world'][0], 0, meta['cg_world'][1]]) @ R + [meta['cg'][0], 0, meta['cg'][1]]
    b = b[np.abs(b[:, 0]) < .02 * meta['length']]
    below = np.abs(b[:, 1]) * np.tan(np.radians(20)) - b[:, 2]                                 # both planing hulls: 20 deg deadrise, keel at 0
    beam = 2 * np.abs(b[:, 1]).max()
    return dict(transom_lip_mm=float(1000 * max(below.max(), 0)), transom_lip_points=int((below > .001 * beam).sum()))


def tri(s):
    """Fan triangulation with the parent face of every triangle."""
    T, own = [], []
    for k, q in enumerate(s['poly']):
        for j in range(1, len(q) - 1):
            T.append((q[0], q[j], q[j + 1]))
            own.append(k)
    return np.array(T), np.array(own)


def stray_walls(d, meta, mesh=None):
    """Area [m2, both sides of the boat] of mesh hull faces hanging in the water below the transom edge of a planing hull. A layer stack
    that does not taper out at that edge ends as such a wall; it works like an interceptor tab and spoils lift and moment. Works for heeled and yawed hulls."""
    v = {}
    for l in open(d / 'constant/geometry/hull.stl'):       # patch name -> vertices
        w = l.split()
        if w and w[0] == 'solid':
            q = v.setdefault(w[1], [])
        elif w and w[0] == 'vertex':
            q.append([float(x) for x in w[1:]])
    if 'bottom' not in v:
        return None
    R = geom.rotation(meta['trim'], meta.get('heel', 0), meta.get('yaw', 0))

    def body(p):
        return (p - [meta['cg_world'][0], 0, meta['cg_world'][1]]) @ R + [meta['cg'][0], 0, meta['cg'][1]]
    b, L = body(np.array(v['bottom'])), meta['length']
    e = b[(b[:, 0] < 1e-5) & (b[:, 1] >= -1e-9)]
    e = e[np.argsort(e[:, 1])]
    if mesh:                                                # before the solver runs: triangles of the hull patches from surfaceMeshTriangulate
        P, q = [], []
        for w in (l.split() for l in open(mesh)):
            if w and w[0] == 'v':
                P.append([float(x) for x in w[1:4]])
            elif w and w[0] == 'f':
                q.append([int(x.split('/')[0]) - 1 for x in w[1:4]])
        p = np.array(P)[np.array(q)]
        a, c = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2, body(p.mean(axis=1))
    else:
        s = surfaces(d, 'hull')
        T, own = tri(s)
        p = s['pts'][T]
        a = np.bincount(own, np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2, len(s['poly']))
        c = body(np.array([s['pts'][q].mean(axis=0) for q in s['poly']]))
    y = np.abs(c[:, 1])
    return float((1 if meta.get('full') else 2) * a[(np.abs(c[:, 0]) < .002 * L) & (y < .98 * e[-1, 1]) & (c[:, 2] < np.interp(y, e[:, 1], e[:, 2]) - .0003 * L)].sum())


def hull_integrals(d, meta):
    """Wetted area, how much air the volume-of-fluid scheme smeared under the bottom, and the viscous drag it costs."""
    s = surfaces(d, 'hull')
    if s is None or 'alpha.water' not in s['cell']:
        return {}
    T, own = tri(s)
    p = s['pts'][T]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) / 2
    m = len(s['poly'])
    A = np.array([np.bincount(own, n[:, i], m) for i in range(3)]).T
    c = np.array([np.bincount(own, p[:, :, i].mean(axis=1) * np.linalg.norm(n, axis=1), m) for i in range(3)]).T
    a = np.linalg.norm(A, axis=1)
    c /= np.maximum(np.bincount(own, np.linalg.norm(n, axis=1), m), 1e-30)[:, None]
    al = np.clip(s['cell']['alpha.water'], 0, 1)
    wet = al > .5
    sides = 1 if meta.get('full') else 2
    R = geom.rotation(meta['trim'], meta.get('heel', 0), meta.get('yaw', 0))
    cgw = np.array([meta['cg_world'][0], 0, meta['cg_world'][1]])
    cb = (c - cgw) @ R + [meta['cg'][0], 0, meta['cg'][1]]                                     # face centres in hull coordinates
    out = dict(wetted_area=float(sides * a[wet].sum()), alpha_mean_wet=float((al * a)[wet].sum() / max(a[wet].sum(), 1e-12)))
    # numerical ventilation: dry faces with wet faces on both sides at the same station. A mean over wet faces cannot see them.
    st = np.floor(c[:, 0] / (.01 * meta['length'])).astype(int)
    down = A[:, 2] * np.sign((A[wet, 2]).sum() or 1) > .5 * a                                  # faces of the bottom
    hole = np.zeros(m, bool)
    for q in np.unique(st[wet & down]):
        i = (st == q) & down
        w = i & wet
        hole |= i & ~wet & (c[:, 1] > np.percentile(c[w, 1], 5)) & (c[:, 1] < np.percentile(c[w, 1], 95))
    out['dry_patch_share'] = float(a[hole].sum() / max(a[wet & down].sum() + a[hole].sum(), 1e-12))
    tw = s['cell'].get('wallShearStress')
    if tw is not None:                                     # kinematic, sign: OpenFOAM gives the stress of the wall on the fluid
        rho = al * meta['rho'] + (1 - al) * 1.2
        fx = np.abs(tw[:, 0]) * a
        out['friction_wet_n'] = float(sides * (rho * fx)[wet].sum())
        out['friction_missing_in_dry_patches_n'] = float(sides * a[hole].sum() * (rho * fx)[wet & down].sum() / max(a[wet & down].sum(), 1e-12))
        out['friction_if_no_smearing_n'] = float(sides * (meta['rho'] * fx)[wet].sum())
    # wetted keel and chine lengths from the undisturbed-frame geometry
    ym = np.abs(cb[wet, 1]).max() if wet.any() else 0.0
    far = lambda q: float(cb[wet & q, 0].max()) if (wet & q).any() else 0.0
    out['wet_x_max_keel'] = far(np.abs(cb[:, 1]) < .02 * meta['length'])
    out['wet_x_max_outer'] = far(cb[:, 1] > .85 * ym)                                          # port side
    if meta.get('full'):
        out['wet_x_max_starboard'] = far(cb[:, 1] < -.85 * ym)
        # buoyant part of the pressure is p - p_rgh = - rho g z on the wetted skin; p_rgh is the dynamic part. A points out of the fluid, into the hull
        sg = np.sign(np.sum(A * (c - [c[:, 0].mean(), 0, s['pts'][:, 2].mean()]))) or 1.0       # +1 if area vectors point away from the hull
        for k, q in (('static', s['cell']['p'] - s['cell']['p_rgh']), ('dynamic', s['cell']['p_rgh'])):
            F = -sg * q[:, None] * A
            f, mo = F.sum(axis=0) @ R, np.cross(c - cgw, F).sum(axis=0) @ R
            out['pressure_' + k] = dict(lift=float(F[:, 2].sum()), Y=float(-f[1]), K=float(mo[0]), M=float(-mo[1]), N=float(-mo[2]))
    out['spray_top_z'] = float(c[wet, 2].max()) if wet.any() else 0.0
    yp = s['cell'].get('yPlus')
    if yp is not None and wet.any():
        out['yplus_wet'] = [float(np.percentile(yp[wet], q)) for q in (5, 50, 95)]
    return out


def residuals(d, every=50):
    """Initial residuals per iteration from the solver log, thinned."""
    out, it = [], 0
    cur = {}
    pat = re.compile(r'Solving for (\S+), Initial residual = (\S+), Final')
    for f in ('log.solver',):
        for l in open(d / f, errors='ignore'):
            if l.startswith('Time = '):
                it += 1
                if cur and it % every == 0:
                    out.append(dict(it=it, **cur))
                cur = {}
            m = pat.search(l)
            if m and m.group(1).rstrip(',') not in cur:
                cur[m.group(1)] = float(m.group(2))
    return out


def style(ax):
    ax.grid(color=GRID, lw=.6)
    ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color('#b5b5b5')
    ax.tick_params(colors=INK2, labelsize=8)


def fig_history(meta, h, path):
    """h: dict of time, drag, lift and, if stored, drag_p and drag_v."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    t = np.array(h['time'], float)
    if len(t) < 10:
        return
    tu = meta['length'] / meta['speed']
    x = np.linspace(t[0], t[-1], 1200)
    k = max(1, round(.1 * tu / (x[1] - x[0])))             # running mean over 0.1 flow-through times, only where the window is full
    xs = x[k - 1:] / tu
    if len(xs) < 10:
        return

    def run(q):
        return np.convolve(np.interp(x, t, np.array(q, float)), np.ones(k) / k, 'valid')
    late = xs >= xs[0] + (xs[-1] - xs[0]) / 3              # axis limits ignore the start-up transient
    fig, ax = plt.subplots(2, 1, figsize=(6.4, 5), sharex=True, layout='constrained')
    lo, hi = 0., 0.
    for key, col, lab in (('drag', BLUE, 'total'), ('drag_p', ORANGE, 'pressure'), ('drag_v', AQUA, 'friction')):
        if key in h:
            y = run(h[key])
            ax[0].plot(xs, y, color=col, lw=2, label=lab)
            lo, hi = min(lo, y[late].min() * 1.2), max(hi, y[late].max() * 1.4)
    lift = run(h['lift'])
    ax[1].plot(xs, lift, color=BLUE, lw=2)
    if meta.get('weight'):
        ax[1].axhline(meta['weight'], color=INK2, lw=1, ls='--')
        ax[1].annotate('boat weight', (xs[-1], meta['weight']), ha='right', va='bottom', fontsize=8, color=INK2)
    ax[0].set_ylim(lo, hi)
    c = .5 * (lift[late].min() + lift[late].max())
    w = max(np.ptp(lift[late]), .15 * abs(c), abs(c - (meta.get('weight') or c)) * 1.2)
    ax[1].set_ylim(c - w, c + w)
    ax[0].set_ylabel('drag, both sides [N]', color=INK2, fontsize=9)
    ax[1].set_ylabel('lift [N]', color=INK2, fontsize=9)
    ax[1].set_xlabel('time / (length / speed)', color=INK2, fontsize=9)
    if 'drag_p' in h:
        ax[0].legend(frameon=False, fontsize=8, ncol=3, loc='upper right')
    for a in ax:
        style(a)
    ax[0].set_title(f"{meta['name']}: {'forces' if 'drag_p' in h else 'total drag and lift'} during the run", loc='left', fontsize=10, color=INK)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def fig_flow(d, meta, path):
    """Upper half: wave height around the hull. Lower half: pressure coefficient on the wetted hull, seen from below."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.tri import Triangulation
    h, w = surfaces(d, 'hull'), surfaces(d, 'fs')
    if h is None or w is None or len(w['poly']) == 0:
        return
    L, v, rho = meta['length'], meta['speed'], meta['rho']
    fig, ax = plt.subplots(2, 1, figsize=(8, 6.2), sharex=True, layout='constrained')
    T, _ = tri(w)
    P = w['pts']
    lim = (-1.1 * L, 1.3 * L)
    keep = (P[T][:, :, 0].min(axis=1) > lim[0]) & (P[T][:, :, 0].max(axis=1) < lim[1]) & (np.abs(P[T][:, :, 1]).max(axis=1) < 1.05 * L)
    T = T[keep]
    e = np.percentile(np.abs(P[np.unique(T), 2]), 98) * 1000
    m = ax[0].tripcolor(Triangulation(P[:, 0], P[:, 1], T), P[:, 2] * 1000, cmap=LinearSegmentedColormap.from_list('d', DIV), vmin=-e, vmax=e,
                        shading='gouraud', rasterized=True)
    cb = fig.colorbar(m, ax=ax[0], shrink=.8, pad=.01)
    cb.set_label('water height [mm]', color=INK2, fontsize=8)
    hp = [h['pts'][q][:, :2] for q in h['poly']]
    al = h['cell'].get('alpha.water')
    ax[0].add_collection(PolyCollection(hp, facecolor='#d5d5d5', edgecolor='none'))
    pr = h['cell'].get('p_rgh', h['cell'].get('p'))
    nz = np.array([np.cross(h['pts'][q[1]] - h['pts'][q[0]], h['pts'][q[-1]] - h['pts'][q[0]])[2] for q in h['poly']])
    order = np.argsort([h['pts'][q][:, 2].mean() for q in h['poly']])[::-1]
    cp = pr / (.5 * rho * v ** 2)
    c = PolyCollection([hp[i] for i in order], array=np.where(al > .5, cp, np.nan)[order], cmap=LinearSegmentedColormap.from_list('s', SEQ[1:]),
                       edgecolor='face', linewidth=.1, rasterized=True)
    c.set_clim(0, max(.05, np.nanpercentile(cp[al > .5], 98)))
    c.cmap.set_bad('#e8e8e8')
    ax[1].add_collection(c)
    cb = fig.colorbar(c, ax=ax[1], shrink=.8, pad=.01)
    cb.set_label('pressure coefficient (dynamic)', color=INK2, fontsize=8)
    ymax = h['pts'][:, 1].max()
    both = meta.get('full')
    ax[1].set_ylim(-(1.15 if both else .05) * ymax, 1.15 * ymax)
    ax[1].set_xlim(*lim), ax[0].set_ylim(-.6 * L if both else 0, .6 * L if both else 1.0 * L)
    ax[0].set_aspect('equal'), ax[1].set_aspect('auto')
    for a in ax:
        style(a)
        a.grid(False)
        a.set_ylabel('y [m]', color=INK2, fontsize=9)
    ax[1].set_xlabel('x from transom [m] (water flows right to left)', color=INK2, fontsize=9)
    heel = f", heel {meta['heel']:g} deg to starboard (y < 0)" if meta.get('heel') else ''
    ax[0].set_title(f"{meta['name']}: {v:.2f} m/s, trim {meta['trim']:.2f} deg{heel}. Water surface", loc='left', fontsize=10, color=INK)
    ax[1].set_title('Hull from below; light grey is dry', loc='left', fontsize=9, color=INK)
    fig.savefig(path, dpi=130)
    plt.close(fig)
