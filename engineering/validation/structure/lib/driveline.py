"""PEP drive line from pep/design.yaml: coupled beam model of shaft, stern tube, bushes and strut, on hull stiffness taken from the shell model."""
import numpy as np
from .fem_beam import Beam, tube
from . import materials as M


def geometry(D):
    """Positions along the shaft line s [mm] from the propeller centre, and heights."""
    Y, C = D['layout'], D['components']
    t = np.radians(D['propulsion']['shaft_angle_deg'])
    x0, z0 = Y['propeller'][0], Y['propeller'][2]
    s_motor = (Y['motor'][0] - x0) / np.cos(t)
    face = s_motor - C['motor']['len_mm'] / 2 - 5                              # build.py: mount plate, thrust block 80 mm behind it, shaft ends in the coupling
    st, sh = C['strut'], C['shaft']
    ss = st['from_prop_mm']
    return dict(t=t, s_hull=-z0 / np.sin(t), s_motor=s_motor, face=face, block=face - 80 + 11, shaft_end=s_motor - C['motor']['len_mm'] / 2 - 18, nut=-32.,
                strut=ss, strut_z=z0 + ss * np.sin(t), strut_x=x0 + ss * np.cos(t), tube=(sh['tube_start_mm'], sh['tube_start_mm'] + sh['tube_len_mm']),
                x=lambda s: x0 + s * np.cos(t), z=lambda s: z0 + s * np.sin(t))


def v_legs(D, beta, st=None):
    """V-strut legs as drawn: foot offset y, foot height z, leg length."""
    g, st = geometry(D), st or D['components']['strut']
    c = np.radians(st['cant_deg'])
    y = -g['strut_z'] * np.tan(c) / (1 - np.tan(beta) * np.tan(c))
    z = y * np.tan(beta)
    return y, z, np.hypot(y, z - g['strut_z'])


def layout(D, overhang=None, stub=None):
    """Recommended variations on a copy of the design: strut overhang from the propeller centre, feet kept clear of the transom doubler."""
    import copy
    D = copy.deepcopy(D)
    if overhang:
        D['components']['strut']['from_prop_mm'] = overhang
    return D


def foot_x(D, pad=50.):
    """Strut foot centre: over the bearing, or as far aft as a pad inside the transom doubler allows (legs raked forward to reach it)."""
    return max(geometry(D)['strut_x'], D['structure']['transom_mm'] + 2 + pad / 2)


def floors(D, exit_web=True, stub_in=45.):
    """Plywood webs across the V: under the strut feet and just inside the hull exit of the shaft."""
    g = geometry(D)
    w = [(foot_x(D), 150., 85., 12.)]
    return w + ([(float(g['x'](g['s_hull'] + stub_in)), 100., 60., 12.)] if exit_web else [])


def hull_compliance(H, D, L):
    """Movement of the bearing centre per newton [mm/N] from hull flexibility alone, and first-ply utilisation per newton in the hull.
    V, centre: strut feet; exit: where the shaft leaves the bottom; web: tube glued through the exit web."""
    g = geometry(D)
    held = np.unique(H.q[np.isin(H.g, [i for i, n in enumerate(H.names) if n.startswith(('transom', 'frame', 'collision', 'stem'))])])
    fix = (held[:, None] * 6 + np.arange(3)).ravel()
    y, z, _ = v_legs(D, L.BETA)
    x, xs, xe = foot_x(D), g['strut_x'], g['x'](g['s_hull'])
    pads = {'V': np.r_[H.near('bottom', (x - 26, x + 26), (y - 17, y + 17)), H.near('bottom', (x - 26, x + 26), (-y - 17, -y + 17))],
            'centre': H.near('bottom', (x - 26, x + 26), (-18, 18)),
            'exit': H.near('bottom', (xe - 45, xe + 45), (-18, 18))}
    pt = {'V': (xs, 0, g['strut_z']), 'centre': (xs, 0, g['strut_z']), 'exit': (xe, 0, 0)}
    if 'floor0' in H.names:                                                     # legs lap up the web and bolt to it
        w = H.near('floor0', None)
        for k, ys in (('V', y), ('centre', 0.)):
            pads[k] = np.r_[pads[k], w[np.abs(np.abs(H.X[w, 1]) - ys) <= 18]]
    if 'floor1' in H.names:
        w = H.near('floor1', None)
        pads['web'] = w[np.abs(H.X[w, 1]) <= 18]
        xw = H.X[w[0], 0]
        pt['web'] = (xw, 0, (xw - xe) * np.tan(g['t']))
    pads = {k: np.unique(v[H.X[v, 0] > 1]) for k, v in pads.items()}
    out, use = {}, {}
    if not hasattr(H.sh, 'K'):
        H.sh.assemble()
    for k, ids in pads.items():
        for j, ax in ((1, 'y'), (2, 'z')):
            F = np.zeros(3); F[j] = 1.
            f = np.zeros(H.sh.nn * 6)
            H.spread(f, ids, pt[k], F)
            u = H.sh.solve(f, fix)
            out[k, ax] = float(f @ u)                                          # work conjugate displacement of the bearing centre
            res, _ = H.evaluate(u)
            use[k, ax] = float(max(max(q['u'], q['shear']) for n, q in res.items() if n.startswith(('bottom', 'floor'))))
    return out, use


def _held(H):
    n = np.unique(H.q[np.isin(H.g, [i for i, q in enumerate(H.names) if q.startswith(('transom', 'frame', 'collision', 'stem'))])])
    return (n[:, None] * 6 + np.arange(3)).ravel()


def bump(H, D, L, kind, F):
    """Largest utilisation in the hull with F [N] up and F/4 sideways on the strut bearing. The skin glued under the transom doubler is left out of the shear check."""
    g = geometry(D)
    y, _, _ = v_legs(D, L.BETA)
    x = foot_x(D)
    ys = (y, -y) if kind == 'V' else (0.,)
    ids = [H.near('bottom', (x - 26, x + 26), (q - 17, q + 17)) for q in ys]
    if 'floor0' in H.names:
        w = H.near('floor0', None)
        ids += [w[np.abs(H.X[w, 1] - q) <= 18] for q in ys]
    ids = np.unique(np.concatenate(ids)); ids = ids[H.X[ids, 0] > 1]
    f = np.zeros(H.sh.nn * 6)
    H.spread(f, ids, (g['strut_x'], 0, g['strut_z']), (0, F / 4, F))
    H.no_shear = H.sh.c[:, 0] < D['structure']['transom_mm'] + 2
    r, _ = H.evaluate(H.sh.solve(f, _held(H)))
    H.no_shear = None
    return max(max(q['u'], q['shear']) for n, q in r.items() if n.startswith(('bottom', 'floor')))


def bed_stiffness(H, D, s, span):
    """Stiffness of the engine-bed tops at shaft position s for feet over span (x lo, hi): heave, pitch, sway, yaw. Also the water [tonne] that moves with heave and sway,
    from the deflected bottom shape as a half wave from chine to chine (added mass per area rho b / pi)."""
    g = geometry(D)
    ids = H.near('engine bed', span, None, (H.o['bed_top'] - .1, 1e5))
    be = np.where(np.array([H.names[k].startswith('bottom') for k in H.g]))[0]
    X = H.X[H.q[be]]
    n = np.cross(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1]); n /= np.linalg.norm(n, axis=1)[:, None]
    b = D['hull']['chine_beam'] * 1000
    H.sh.assemble()
    k, mw = [], []
    for F, Mo in (((0, 0, 1.), (0, 0, 0)), ((0, 0, 0), (0, 1., 0)), ((0, 1., 0), (0, 0, 0)), ((0, 0, 0), (0, 0, 1.))):
        f = np.zeros(H.sh.nn * 6)
        H.spread(f, ids, (float(g['x'](s)), 0, float(g['z'](s))), F, Mo)
        u = H.sh.solve(f, _held(H))
        c = float(f @ u)
        w = (u.reshape(-1, 6)[H.q[be], :3].mean(1) * n).sum(1)
        k.append(1 / c); mw.append(1.01e-9 * b / np.pi * float((w ** 2 * H.sh.area[be]).sum()) / c ** 2)
    return k, (mw[0], mw[2])


def strut_stiffness(D, beta, comp, kind='V', chord=None, thick=None, mat=None):
    """Lateral and vertical stiffness of the strut bearing [N/mm], legs in series with the hull. kind: V or centre."""
    st, mt = D['components']['strut'], mat or M.AL
    c, t = chord or st['chord_mm'], thick or st['thick_mm']
    A, I = .68 * c * t, .0388 * c * t ** 3
    if kind == 'V':
        y, z, Ln = v_legs(D, beta)
        s, k = np.sin(np.radians(st['cant_deg'])), mt['E'] * A / Ln
        ky, kz = 2 * k * s * s, 2 * k * (1 - s * s)
        vol = 2 * A * Ln
    else:
        Ln = -geometry(D)['strut_z'] - st['barrel_od_mm'] / 2
        ky, kz = 3 * mt['E'] * I / Ln ** 3, mt['E'] * A / Ln
        vol = A * Ln
    vol += np.pi / 4 * (st['barrel_od_mm'] ** 2 - 16 ** 2) * st['barrel_len_mm']
    return 1 / (1 / ky + comp[kind, 'y']), 1 / (1 / kz + comp[kind, 'z']), vol * mt['rho'], Ln


def model(D, comp, ks, d=None, mat=None, bushes=None, bare=False, stub=0., kb=5e4, prop_m=.12, prop_I=(3e-2, 2e-2), tube_od=None, tube_id=None, plane='y', strut_m=1e-4, motor=None):
    """Lateral model in one plane. bare: shaft runs in open water from the strut to the hull exit; otherwise a tube runs from the strut into the hull."""
    g, C = geometry(D), D['components']['shaft']
    mt, d = mat or M.SS174, d or C['dia_mm']
    od, idb = tube_od or C['tube_od_mm'], tube_id or C['tube_id_mm']
    s = tube(mt['E'], mt['E'] / 2.6, mt['rho'], d)
    gap = (idb ** 2 + d ** 2) / max(idb ** 2 - d ** 2, 1)                       # water in the annulus moves with the shaft
    s_in, s_out = {**s, 'rho': mt['rho'] + 1.01e-9 * min(gap, 12)}, {**s, 'rho': mt['rho'] + 1.01e-9}
    tb = tube(M.SS316['E'], M.SS316['E'] / 2.6, M.SS316['rho'], od, idb)
    wet = {**tb, 'rho': tb['rho'] + 1.01e-9 * od ** 2 / (od ** 2 - idb ** 2)}
    ta, tf = g['tube']
    ex = g['s_hull']
    tf = max(tf, ex + 40)
    if bare:                                                                   # stub: tube length outside the hull; inside it ends in the exit web
        ta, tf = ex - stub - 8, ex + 45.
        bushes = (g['strut'], ex - stub, tf) if bushes is None else bushes
    else:
        bushes = (ta + 8, tf - 8) if bushes is None else bushes
    b = Beam()
    pts = sorted(set([g['nut'], 0., g['strut'], ex, g['block'], g['shaft_end'], ta, tf, *bushes]))
    N = {q: b.node(q, 0, 0) for q in pts}
    for q0, q1 in zip(pts[:-1], pts[1:]):
        b.line(N[q0], N[q1], max(1, int(np.ceil((q1 - q0) / 25))), s_in if q0 >= ta and q1 <= tf else s if q0 >= ex else s_out)
    hard = 1e6
    st = b.node(g['strut'], 0, 0)                                              # strut bearing centre
    b.spring(st, None, [hard, ks, ks, hard, 2e6, 2e6])
    b.mass(st, strut_m / 2)
    kx = 1 / comp['exit', plane]
    tp = sorted(set([ta, ex, tf, *(q for q in bushes if ta <= q <= tf)] + ([] if bare else [g['strut']])))
    T = {q: b.node(q, 0, 0) for q in tp}
    for q0, q1 in zip(tp[:-1], tp[1:]):
        b.line(T[q0], T[q1], max(1, int(np.ceil((q1 - q0) / 30))), wet if q1 <= ex else tb)
    b.spring(T[ex], None, [hard, kx, kx, hard, kx * 45 ** 2 / 3, kx * 45 ** 2 / 3])          # 90 mm slot where the tube crosses the skin
    if ('web', plane) in comp:
        kw = 1 / comp['web', plane]
        b.spring(T[tf], None, [0, kw, kw, 0, 0, 0])
    if bare:
        b.spring(N[g['strut']], st, [0, kb, kb, 0, 0, 0])
    else:
        b.spring(T[g['strut']], st, [0, 1e5, 1e5, 0, 1e6, 1e6])
    for q in bushes:
        if q in T:
            b.spring(N[q], T[q], [0, kb, kb, 0, 0, 0])
    b.mass(N[0.], prop_m / 1000, (prop_I[0], prop_I[1], prop_I[1]))
    b.spring(N[g['block']], None, [1e5, 1e4, 1e4, 0, 1e5, 1e5])
    if motor:                                                                  # rigid motor on its plate; the coupling ties shaft end and motor shaft
        rig = {**tube(2e5, 8e4, 1e-14, 60.)}
        at = motor.get('at', g['face'])                                        # where the support stiffness is quoted
        mp_, mc, mt_ = b.node(at, 0, 0), b.node(g['s_motor'] + .01, 0, 0), b.node(g['shaft_end'], 0, 0)
        b.line(mt_, mp_, 1, rig); b.line(*((mp_, mc) if at < g['s_motor'] else (mt_, mc)), 1, rig)
        b.spring(mp_, None, [hard, motor['kz'], motor['kz'], hard, motor['kth'] or 0, motor['kth'] or 0])
        b.mass(mc, motor['m'] / 1000, (motor['I'], motor['I'], motor['I']))
        b.spring(N[g['shaft_end']], mt_, [0, 2e2, 2e2, 0, 0, 0])
    else:
        b.spring(N[g['shaft_end']], None, [0, 2e2, 2e2, 0, 0, 0])              # jaw coupling: soft
    b.N, b.g, b.dsh = N, g, d
    return b.build()


def lateral(b, k=6):
    """Lateral modes in the x-z plane only (uz, ry), with axial and torsion locked out."""
    n = np.arange(6 * len(b.X)).reshape(-1, 6)
    return b.modes(np.setdiff1d(n.ravel(), np.r_[n[:, 2], n[:, 4]]), k)


def static(b, loads):
    """Lateral static answer to {s: force} and to a uniform load w between two nodes. Returns max bending moment [N mm] and deflection."""
    n = np.arange(6 * len(b.X)).reshape(-1, 6)
    f = np.zeros(6 * len(b.X))
    for i, F in loads:
        f[6 * i + 2] += F
    u = b.solve(f, np.setdiff1d(n.ravel(), np.r_[n[:, 2], n[:, 4]]))
    q = b.forces(u)
    return float(np.abs(q[:, [4, 10]]).max()), float(np.abs(u[2::6]).max())


def harmonic(b, node, F, f, zeta=.03):
    """Steady answer to a lateral force F [N] at frequency f [Hz] with structural damping. Returns bending moment amplitude [N mm] in the shaft and motion [mm] at the node."""
    n = np.arange(6 * len(b.X)).reshape(-1, 6)
    d = np.r_[n[:, 2], n[:, 4]]
    A = b.K[np.ix_(d, d)] * (1 + 2j * zeta) - (2 * np.pi * f) ** 2 * b.M[np.ix_(d, d)]
    r = np.zeros(len(d), complex); r[node] = F
    u = np.zeros(6 * len(b.X), complex); u[d] = np.linalg.solve(A, r)
    q = b.forces(u.real) + 1j * b.forces(u.imag)
    sh = [i for i, e in enumerate(b.el) if e[2]['c'] == b.dsh / 2]
    return float(np.abs(q[sh][:, [4, 10]]).max()), float(np.abs(u[6 * node + 2]))


def torsion(D, d, mat, J_motor, J_prop, k_coupling):
    """Three-mass torsional chain: motor, coupling, shaft, propeller. J in tonne mm2, k in N mm/rad. Returns f [Hz], K, M."""
    g = geometry(D)
    ks = mat['E'] / 2.6 * np.pi * d ** 4 / 32 / g['shaft_end']
    K = np.array([[k_coupling, -k_coupling, 0], [-k_coupling, k_coupling + ks, -ks], [0, -ks, ks]])
    m = np.diag([J_motor, 2e-2, J_prop])
    w = np.sqrt(np.abs(np.sort(np.linalg.eigvals(np.linalg.solve(m, K)).real)))
    return w / 2 / np.pi, K, m, ks
