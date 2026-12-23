"""PEP drive line as drawn: coupled beam model of shaft, hull tube, bushes and welded strut, on hull stiffness taken from the shell model.
Positions come from pep/cad/build.py, which reads pep/design.yaml."""
import sys
import numpy as np
from .common import ROOT
from .fem_beam import Beam, tube
from . import materials as M
sys.path.insert(0, str(ROOT / 'pep/cad'))
import build as CAD                                                            # noqa: E402


def geometry(D):
    """Positions along the shaft line s [mm] from the propeller centre, and heights."""
    Y, C = D['layout'], D['components']
    t = np.radians(D['propulsion']['shaft_angle_deg'])
    x0, z0 = Y['propeller'][0], Y['propeller'][2]
    st, sh, bu = C['strut'], C['shaft'], C['bush']
    x, z = (lambda s: x0 + s * np.cos(t)), (lambda s: z0 + s * np.sin(t))
    ta, tb = CAD.TUBE_S, CAD.TUBE_END
    return dict(t=t, s_hull=-z0 / np.sin(t), s_motor=CAD.SM, face=CAD.PLATE_S, block=CAD.BLOCK_S + CAD.BRG_W, web=CAD.WEB_S + D['structure']['thrust_web']['thick_mm'] / 2, shaft_end=CAD.SHAFT_FWD, nut=CAD.SHAFT_AFT, pin=CAD.PIN_S,
                strut=st['from_prop_mm'], strut_z=z(st['from_prop_mm']), strut_x=x(st['from_prop_mm']), bush=st['barrel_s_mm'][0] - bu['flange_mm'] + bu['len_mm'] / 2, tube=(ta, tb), tube_bush=(ta + bu['len_mm'] / 2, tb - bu['len_mm'] / 2), x=x, z=z)


def _unit(H, ids, pt, F, Mo=(0, 0, 0)):
    f = np.zeros(H.sh.nn * 6)
    H.spread(f, ids, pt, F, Mo)
    if not hasattr(H.sh, 'K'):
        H.sh.assemble()
    u = H.sh.solve(f, _held(H))
    return u, float(f @ u)                                                     # work conjugate movement


def hull_compliance(H, D):
    """Movement per newton [mm/N] of the bottom where the hull tube leaves it."""
    g = geometry(D)
    xe = g['x'](g['s_hull'])
    ex = H.near('bottom', (xe - 45, xe + 45), (-18, 18))
    return {('exit', a): _unit(H, ex, (xe, 0, 0), F)[1] for a, F in (('y', (0, 1., 0)), ('z', (0, 0, 1.)))}, None


def _held(H):
    n = np.unique(H.q[np.isin(H.g, [i for i, q in enumerate(H.names) if q.startswith(('transom', 'frame', 'collision', 'stem'))])])
    return (n[:, None] * 6 + np.arange(3)).ravel()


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


def model(D, comp, ks, krot, kb=5e4, prop_m=.12, prop_I=(3e-2, 2e-2), plane='y', strut_m=1e-4, motor=None, kblock=1e4, kcoup=2e2):
    """Lateral model in one plane: bare shaft from the strut bush to the hull tube, tube with a bush at each end held where it passes the bottom, thrust block on its web, coupling."""
    g, C, mt = geometry(D), D['components']['shaft'], M.SS174
    d, od, idb = C['dia_mm'], C['tube_od_mm'], C['tube_id_mm']
    s = tube(mt['E'], mt['E'] / 2.6, mt['rho'], d)
    gap = (idb ** 2 + d ** 2) / max(idb ** 2 - d ** 2, 1)                       # water in the annulus moves with the shaft
    s_in, s_out = {**s, 'rho': mt['rho'] + 1.01e-9 * min(gap, 12)}, {**s, 'rho': mt['rho'] + 1.01e-9}
    tb = tube(M.SS316['E'], M.SS316['E'] / 2.6, M.SS316['rho'], od, idb)
    wet = {**tb, 'rho': tb['rho'] + 1.01e-9 * od ** 2 / (od ** 2 - idb ** 2)}
    (ta, tf), ex, tbu = g['tube'], g['s_hull'], g['tube_bush']
    b = Beam()
    pts = sorted({g['nut'], 0., g['bush'], *tbu, g['block'], g['shaft_end'], ta, tf})
    N = {q: b.node(q, 0, 0) for q in pts}
    for q0, q1 in zip(pts[:-1], pts[1:]):
        b.line(N[q0], N[q1], max(1, int(np.ceil((q1 - q0) / 25))), s_in if q0 >= ta and q1 <= tf else s if q0 >= tf else s_out)
    hard = 1e6
    st, sb = b.node(g['strut'], 0, 0), b.node(g['bush'], 0, 0)                 # barrel centre; bush at the aft end of the barrel
    b.spring(st, None, [hard, ks, ks, hard, krot, krot])
    b.mass(st, strut_m / 2)
    b.line(st, sb, 1, tube(2e5, 8e4, 1e-14, 60.))
    b.spring(N[g['bush']], sb, [0, kb, kb, 0, 0, 0])
    kx = 1 / comp['exit', plane]
    tp = sorted({ta, ex, tf, *tbu})
    T = {q: b.node(q, 0, 0) for q in tp}
    for q0, q1 in zip(tp[:-1], tp[1:]):
        b.line(T[q0], T[q1], max(1, int(np.ceil((q1 - q0) / 30))), wet if q1 <= ex else tb)
    b.spring(T[ex], None, [hard, kx, kx, hard, kx * 45 ** 2 / 3, kx * 45 ** 2 / 3])          # 90 mm slot where the tube crosses the skin
    for q in tbu:
        b.spring(N[q], T[q], [0, kb, kb, 0, 0, 0])
    b.mass(N[0.], prop_m / 1000, (prop_I[0], prop_I[1], prop_I[1]))
    b.spring(N[g['block']], None, [1e5, kblock, kblock, 0, 1e5, 1e5])
    if motor:                                                                  # rigid motor on its plate; the coupling ties shaft end and motor shaft
        rig = tube(2e5, 8e4, 1e-14, 60.)
        mp_, mc, mt_ = b.node(g['face'], 0, 0), b.node(g['s_motor'], 0, 0), b.node(g['shaft_end'], 0, 0)
        b.line(mt_, mp_, 1, rig); b.line(mp_, mc, 1, rig)
        b.spring(mp_, None, [hard, motor['kz'], motor['kz'], hard, motor['kth'], motor['kth']])
        b.mass(mc, motor['m'] / 1000, (motor['I'], motor['I'], motor['I'])); b.mot, b.cpl = mc, (N[g['shaft_end']], mt_)
        b.spring(N[g['shaft_end']], mt_, [0, kcoup, kcoup, 0, 0, 0])
    else:
        b.spring(N[g['shaft_end']], None, [0, kcoup, kcoup, 0, 0, 0])          # jaw coupling: soft
    b.N, b.g, b.dsh, b.st, b.kst = N, g, d, st, (ks, krot)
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
