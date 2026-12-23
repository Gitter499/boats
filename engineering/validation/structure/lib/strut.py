"""V strut with bent legs: canted below the hull, bent at the skin line, upright tangs bolted to angles on the strut web. Frame model, foot and slot checks, solid model of the bend."""
import numpy as np
from . import driveline as DL, materials as M
from .common import G, RAW
from .fem_beam import Beam, tube
from .fem_shell import Shell
from .driveline import CAD

KS, KB = 2e4, 1e4                                                               # stiffness of the glued slot in the skin and of one M5 in the angle [N/mm]


def spec(D):
    """Shape of the bent strut from pep/design.yaml and pep/cad/build.py. Heights are boat z [mm]."""
    s, g = D['components']['strut'], CAD.strut_geom()
    x1 = D['structure']['strut_floor']['x_mm'][1]
    return dict(c=float(s['chord_mm']), t=float(s['thick_mm']), R=float(s['bend_r_mm']), y=float(g['bend'][0]), zb=float(g['bend'][1]), skin=float(g['skin']), top=float(g['top'][1]), bolts=tuple(map(float, s['bolt_z_mm'])),
                x0=float(g['b'][0]), zc=float(g['b'][2]), cant=float(g['c']), leg=float(g['leg']), ahead=float(g['b'][0]) + CAD.BOLT_DX - x1, off=15., angle=(25., 3., 38.))


def knees(D):
    """Fore-and-aft knees on the inboard face of the tangs, from the strut web to frame A. Read from design.yaml where a key with `knee` exists, else the dimensions agreed on 23 December."""
    k = next((v for q, v in (D['structure'] | D['components']['strut']).items() if 'knee' in q and isinstance(v, dict)), {})
    y, top, t = float(np.mean(k.get('y_mm', [45, 57]))), float(k.get('top_mm', 76)), float(k.get('thick_mm', 12))
    x0_, x1_ = k.get('x_mm', [36, 168])
    return dict(y=y, hole=((x0_ + x1_) / 2 + 20, k.get('limber_mm', [15, 10])[0]), x1=D['structure']['frames'][0]['x'] * 1000, h=top - CAD.inner_z(y, 100.), t=t, drawn=bool(k))


def foil_section(c, t):
    """Area, second moments (thin way, chord way), twisting constant and section moduli of the leg foil that pep/cad/build.py draws."""
    q = np.array(CAD.foil(c, t)); up = q[:(len(q) + 1) // 2]; o = np.argsort(up[:, 0])
    x = np.linspace(0, c, 4001); h = 2 * np.interp(x, up[o, 0], up[o, 1])
    A = np.trapezoid(h, x); cx = np.trapezoid(h * x, x) / A
    Iz, Iy = np.trapezoid(h * (x - cx) ** 2, x), np.trapezoid(h ** 3 / 12, x)
    return dict(A=A, Iy=Iy, Iz=Iz, J=np.trapezoid(h ** 3 / 3, x), Zt=Iy / (h.max() / 2), Zc=Iz / max(cx, c - cx))


def curved(R, t):
    """Peak over nominal bending stress on the inside of a bend of rectangular bar (Winkler)."""
    rc, h = R + t / 2, t / 2
    rn = t / np.log((R + t) / R)
    e = rc - rn
    return (rn - R) / (t * e * R) * t ** 2 / 6


def frame(D, sp, mt=M.SS316, bend_foil=False, ks=KS, kb=KB, hull=None):
    """Strut as a 3-D frame, x forward, y port, z up. Lower legs ground to a foil, bend and tang plain bar unless bend_foil. The skin holds the tang along and across, the two bolts hold it all ways."""
    st = D['components']['strut']
    c, t = sp['c'], sp['t']
    fs = foil_section(c, t)
    foil = dict(E=mt['E'], G=mt['E'] / 2.6, rho=mt['rho'] + 1.0e-9 * np.pi / 4 * c ** 2 / fs['A'] * .5, ks=.83, **{k: fs[k] for k in ('A', 'Iy', 'Iz', 'J')})
    bar = dict(E=mt['E'], G=mt['E'] / 2.6, rho=mt['rho'], A=c * t, Iy=c * t ** 3 / 12, Iz=c ** 3 * t / 12, J=.3 * c * t ** 3, ks=.83)
    b, n = Beam(), {}
    x0, zb, cant = sp['x0'], sp['zc'], sp['cant']
    ro, T = st['barrel_od_mm'] / 2, (sp['R'] + t / 2) * np.tan(cant / 2)
    cn = b.node(x0, 0, zb); n['c'] = cn
    rig = tube(2e5 * 50, 8e4 * 50, 1e-14, 20.)
    for sg in (1, -1):
        u = np.array([0, sg * np.sin(cant), np.cos(cant)])
        P = np.array([x0, sg * sp['y'], sp['zb']])                              # corner of the bend
        w = np.array([0, 0, 1.])
        root = b.node(*(np.array([x0, 0, zb]) + u * (ro - 1)))
        b.line(cn, root, 1, rig, up=(1, 0, 0), tag='rig')
        up = np.array([0, np.cos(cant), -sg * np.sin(cant)]) * sg
        a0, a1 = P - u * T, P + w * T
        mid = a0 - u * 3
        k_ = b.node(*mid); b.line(root, k_, 8, foil, up=up, tag=f'leg{sg}')
        cur = b.node(*a0); b.line(k_, cur, 2, foil if bend_foil else bar, up=up, tag=f'leg{sg}')
        ce = a0 + np.array([0, -sg * np.cos(cant), np.sin(cant)]) * (sp['R'] + t / 2)
        for q in np.linspace(0, cant, 7)[1:]:                                  # round the corner
            th = cant - q
            p = ce + np.array([0, sg * np.cos(th), -np.sin(th)]) * (sp['R'] + t / 2)
            nx = b.node(*p); b.line(cur, nx, 1, foil if bend_foil else bar, up=(0, sg, 0), tag=f'bend{sg}'); cur = nx
        lv = [sp['skin'] + 2.4, *sp['bolts'], sp['top']]
        for i, z_ in enumerate(lv):
            nx = b.node(x0, P[1], z_); b.line(cur, nx, 2, bar, up=(0, sg, 0), tag=f'tang{sg}'); cur = nx
            n[('skin', 'bolt1', 'bolt2', 'tip')[i], sg] = nx
        b.spring(n['skin', sg], None, [ks, ks, 0, 0, 0, ks * c * c / 12])        # the slot also stops the 34 mm wide tang from turning about its upright axis, and so does the flat face it is bolted to
        for q in ('bolt1', 'bolt2'):
            b.spring(n[q, sg], None, [kb, kb, kb, 0, 0, kb * c * c / 12])
        n['root', sg] = root
    b.build(); b.n = n
    b.sec = dict(foil=foil, bar=bar); b.fs = fs
    b.kk = dict(skin=np.array([ks, ks, 0.]), bolt1=np.full(3, kb), bolt2=np.full(3, kb))
    b.kt = dict(skin=ks * c * c / 12, bolt1=kb * c * c / 12, bolt2=kb * c * c / 12)
    return b


def stress(b, u, sp, bend_foil=False):
    """Largest stress [MPa] by part: legs, bends (curved-bar factor on the thin-way bending), tangs. Foil: thin way .0776 c t2, chord way I / (0.6 c)."""
    q = b.forces(u); out = {}
    c, t, kc = sp['c'], sp['t'], curved(sp['R'], sp['t'])
    for e, f in zip(b.el, q):
        tag = e[4]
        if tag == 'rig':
            continue
        ft = e[2] is b.sec['foil']
        Zt, Zc, A = (b.fs['Zt'], b.fs['Zc'], b.fs['A']) if ft else (c * t * t / 6, c * c * t / 6, c * t)
        for j in (0, 6):
            Mt, Mc = abs(f[4 + j]), abs(f[5 + j])
            s = abs(f[j]) / A + Mt / Zt * (kc if tag.startswith('bend') else 1) + Mc / Zc
            tau = abs(f[3 + j]) / (.28 * c * t * t) + 1.5 * np.hypot(f[1 + j], f[2 + j]) / A
            k = tag.rstrip('-1')
            out[k] = max(out.get(k, 0), float(np.hypot(s, np.sqrt(3) * tau)))
    return out


def weld(b, u, sp, thr=2.1):
    """Von Mises stress [MPa] in two 3 mm fillets, one on each face of a leg where it meets the barrel."""
    q, out = b.forces(u), 0.
    c, t = sp['c'], sp['t']
    for e, f in zip(b.el, q):
        if e[4].startswith('leg') and e[0] in (b.n['root', 1], b.n['root', -1]):
            s = abs(f[0]) / (2 * c * thr) + abs(f[4]) / (c * thr * (t + thr)) + abs(f[5]) * 6 / (2 * thr * c * c) + np.hypot(f[1], f[2]) / (2 * c * thr) + abs(f[3]) / (c * thr * (t + thr))
            out = max(out, float(np.sqrt(3) * s))
    return out


def feet(b, u):
    """Forces that skin slot and bolts put on the tangs, by side [N], and their moments about the upright axis ('Mz', place, side) [N mm]."""
    U = u.reshape(-1, 6)
    P = [(p, sg) for p in ('skin', 'bolt1', 'bolt2') for sg in (1, -1)]
    return {q: -b.kk[q[0]] * U[b.n[q], :3] for q in P} | {('Mz', *q): -b.kt[q[0]] * U[b.n[q], 5] for q in P}


def load(b, F, wind=0., Mo=(0, 0, 0)):
    """Force F [N] on the barrel, side load on both legs [N in all], moment."""
    f = np.zeros(6 * len(b.X)); f[6 * b.n['c']:6 * b.n['c'] + 3] = F; f[6 * b.n['c'] + 3:6 * b.n['c'] + 6] = Mo
    if wind:
        els = [e for e in b.el if e[4].startswith('leg')]
        L_ = [np.linalg.norm(b.X[e[1]] - b.X[e[0]]) for e in els]
        for e, l in zip(els, L_):
            u = (b.X[e[1]] - b.X[e[0]]) / l
            nrm = np.array([0, abs(u[2]), -u[1] * np.sign(u[2])])
            for j in e[:2]:
                f[6 * j:6 * j + 3] += nrm * wind * l / sum(L_) / 2
    return f


def web_bolts(ft, sg, sp):
    """The two M5 through angle and strut web: largest in-plane load and largest pull on one bolt [N]. ft: feet()."""
    zt = zw = sp['bolts']                                                      # both pairs sit at the same two heights
    R = -(ft['bolt1', sg] + ft['bolt2', sg])                                   # tang on angle
    zc, dz = sum(zw) / 2, zw[1] - zw[0]
    xoff = sp['ahead']; y = (sp['off'] + sp['t'] / 2) * sg                                         # tang bolts outboard of the web bolts
    M1 = sum((np.cross([xoff, y, zt[i] - zc], -ft[f'bolt{i + 1}', sg]) for i in (0, 1)), np.zeros(3))
    inpl = np.hypot(abs(R[1]) / 2 + abs(M1[0]) / dz, R[2] / 2)
    pull = abs(R[0]) / 2 + abs(M1[1]) / dz + abs(M1[2]) / (2 * 12.)            # turning about the upright axis is taken over 12 mm of flange either side
    return float(inpl), float(pull), R, M1


def slotted(H, sp):
    """Cut the two tang slots into the strut web of the hull model: elements over the slot are dropped, the strip above is thinned to what is left."""
    o = H.o
    i = H.names.index('floor0'); el = np.where(H.g == i)[0]
    ys = np.abs(H.sh.c[el, 1]); col = np.unique(np.round(ys, 2))
    y0 = col[np.argmin(np.abs(col - sp['y']))]
    sel = el[np.abs(ys - y0) < .02]
    top = sp['top'] + 2
    H.names += ['slot', 'slot top']
    zt = np.array([H.X[H.q[e], 2].max() for e in sel])
    full = sel[zt < top + 1]; part = sel[zt >= top + 1]
    H.g = np.array(H.g); H.g[full] = len(H.names) - 2; H.g[part] = len(H.names) - 1
    left = float(np.clip((o['floor'][0][2] - top) / max(o['floor'][0][2] - max([H.X[H.q[e], 2].min() for e in part] or [0]), 1), .05, 1)) if len(part) else 0.
    H.lam['slot'], H.lam['slot top'] = M.laminate(.05), M.laminate(12 * max(left, .1))
    for n in ('slot', 'slot top'):
        H.sh.set_laminate(*H.lam[n].abd(), idx=np.where(H.g == H.names.index(n))[0])
    for a in ('K', '_rec', '_lu'):
        if hasattr(H.sh, a): delattr(H.sh, a)
    return dict(y=float(y0), left=float(o['floor'][0][2] - top), share=left)


def corner(H, D):
    """The skin between transom and strut web is 10 mm wide and lies under the fillets of both: a solid strip, not a free 4 mm panel. Give it the thickness of skin plus fillets."""
    x1 = H.o['floor'][0][0]
    e = np.where(np.array([n.startswith('bottom') for n in H.names])[H.g] & (H.sh.c[:, 0] < x1) & (np.abs(H.sh.c[:, 1]) < H.o['floor'][0][1]))[0]
    H.names.append('filled corner'); H.g[e] = len(H.names) - 1
    H.lam['filled corner'] = M.laminate(12.)
    H.sh.set_laminate(*H.lam['filled corner'].abd(), idx=e)


def foot(H, D, sp):
    """The bottom within 12 mm of a tang and its knee is skin, epoxy filling and fillets: one solid patch."""
    y, k = np.abs(H.sh.c[:, 1]), H.o['knees']
    lo, hi = sp['y'] - sp['t'] / 2, sp['y'] + sp['t'] / 2
    if k:
        lo, hi = min(lo, k[0] - k[4] / 2), max(hi, k[0] + k[4] / 2)
    e = np.where(np.array([n.startswith('bottom') for n in H.names])[H.g] & (H.sh.c[:, 0] > H.o['floor'][0][0]) & (H.sh.c[:, 0] < sp['x0'] + sp['c'] / 2 + 12) & (y > lo - 12) & (y < hi + 12))[0]
    H.names.append('filled foot'); H.g[e] = len(H.names) - 1
    H.lam['filled foot'] = M.laminate(12.)
    H.sh.set_laminate(*H.lam['filled foot'].abd(), idx=e)


def joint(H, u, name, along='y', lap=22., hole=None):
    """Largest use of the joint between a plate and the bottom from the internal forces of the plate alone, averaged over about 50 mm: (fillets only, glass tape on both faces).
    Fillets: 24 mm of 1.0 MPa shear and 0.5 MPa pull. Tape: pull and bending go into two 22 mm laps, 12.4 mm apart, at 1.0 MPa plywood shear.
    lap: the smaller of the two laps; hole: (x, width) of a gap in a fore-and-aft joint, whose load goes to both sides."""
    sel = np.where(H.g == H.names.index(name))[0]
    sub = Shell(H.X, H.q[sel]); sub.set_laminate(*H.lam[name].abd()); sub.assemble()
    be = np.unique(H.q[np.array([n.startswith(('bottom', 'filled')) for n in H.names])[H.g]])
    jn, out = np.intersect1d(np.unique(H.q[sel]), be), np.zeros(2)
    for side in ((1,) if along == 'y' else (1, -1)):
        j = jn if along == 'y' else jn[H.X[jn, 1] * side > 0]
        j = j[np.argsort(H.X[j, 1 if along == 'y' else 0])]
        R = (sub.K @ u).reshape(-1, 6)[j]
        sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H.X[j], axis=0), axis=1))]
        tr = np.gradient(sl); tr[[0, -1]] /= 2
        if hole:
            k = np.argmin(np.abs(H.X[j, 0] - hole[0])); tr[k] = max(tr[k] - hole[1], 0)
        n_ = np.ones(max(3, 2 * int(round(25 / np.median(np.diff(sl)))) + 1))       # about 50 mm
        box = lambda v: np.convolve(v, n_, 'same') / np.convolve(tr, n_, 'same')
        pull, mo = np.abs(box(R[:, 2])), np.hypot(box(R[:, 4]), box(R[:, 3])) if along == 'y' else np.abs(box(R[:, 3]))
        shr = np.hypot(box(R[:, 0]), box(R[:, 1]))
        out = np.maximum(out, [(shr / 24 + (pull / 24 + mo * 6 / 24 ** 2) / .5).max(), (shr / 24 + (mo / 12.4 + pull / 2) / lap).max()])
    return out


def on_hull(H, ft, sp, knee_only=False):
    """Put the foot forces of both legs on the hull: slot in the bottom; bolts on the angle, that is the inboard part of the web, with knees and angles fore-and-aft and upright on the knee, with knees alone all of it."""
    f, sets = np.zeros(H.sh.nn * 6), {}
    for sg in (1, -1):
        y0 = sg * sp['y']
        rng = lambda a, b: (min(sg * a, sg * b), max(sg * a, sg * b))
        sk = H.near('filled foot', (sp['x0'] - sp['c'] / 2 - 8, sp['x0'] + sp['c'] / 2 + 14), rng(sp['y'] - 20, sp['y'] + 20))
        wb = H.near('floor0', None, rng(sp['y'] - 32, sp['y'] - 3), (sp['bolts'][0] - 16, sp['top']))
        kn = H.near('knee', (sp['x0'] - 14, sp['x0'] + 24), rng(sp['y'] - 20, sp['y'] + 20)) if H.o['knees'] else None
        sets[sg] = (sk, wb, kn)
        H.spread(f, sk, (sp['x0'], y0, sp['skin'] + 2.4), -ft['skin', sg], (0, 0, -ft['Mz', 'skin', sg]))
        for i in (0, 1):
            q, p, mz = -ft[f'bolt{i + 1}', sg], (sp['x0'], y0, sp['bolts'][i]), (0, 0, -ft['Mz', f'bolt{i + 1}', sg])
            if kn is None or knee_only:
                H.spread(f, wb if kn is None else kn, p, q, mz)
            else:
                H.spread(f, wb, p, (0, q[1], 0)); H.spread(f, kn, p, (q[0], 0, q[2]), mz)
    return f, sets
