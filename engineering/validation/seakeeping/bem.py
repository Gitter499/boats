"""Linear panel-method seakeeping of the RoboBoat catamaran (Capytaine), with viscous damping and a strip-type speed correction.

Axes for this module: x forward, y port, z up, origin on the calm waterline under the CG. Headings are the direction the waves travel:
180 deg = head sea, 90 deg = beam sea, 0 = following sea.
"""
import logging
import numpy as np
import capytaine as cpt
from navarch import G
import hydro3d as H

logging.getLogger('capytaine').setLevel(logging.ERROR)
cpt.set_logging('ERROR')
DOFS = ['Surge', 'Sway', 'Heave', 'Roll', 'Pitch', 'Yaw']


def _resample(p, m):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = np.linspace(0, s[-1], m)
    return np.c_[np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])]


def wetted_demihull(L, side, sink, trim, lcg, nx=40, m=7):
    """Quad panels of the hull below the water plane. sink: height of the water plane above the keel datum at the CG station."""
    tt = np.tan(np.radians(trim))
    zw = lambda x: sink - (x - lcg) * tt                              # waterline height in hull axes at station x
    xs = np.linspace(0, L.LOA, 4001)
    wet = xs[np.array([zw(x) - float(L.keel(x)) for x in xs]) > .002]
    x0, x1 = wet[0], wet[-1]
    u = np.linspace(0, 1, nx + 1)
    st = x0 + (x1 - x0) * (u + .55 * np.sin(np.pi * u) * (u - .5) * (u > .5) * .6)      # finer towards the bow
    rows = []
    for x in st:
        p = L.section(x)                                             # keel, bilge, side, deck ... symmetric about y = 0
        half = np.array(p[:len(p) // 2 - 0])
        half = p[p[:, 0] >= -1e-12]
        half = half[np.argsort(half[:, 1])]
        w = zw(x)
        k = float(L.keel(x))
        below = half[half[:, 1] < w - 1e-9]
        yb = np.interp(w, half[:, 1], half[:, 0])
        g = np.vstack([[0, k], below, [yb, w]])
        q = _resample(g, m)
        rows.append(np.c_[np.full(m, x), q])
    f = []
    v = []
    for sgn in (1, -1):
        base = len(v)
        for r in rows: v += [[x - lcg, side * L.SEP / 2 + sgn * y, z - zw(x)] for x, y, z in r]
        for i in range(nx):
            for j in range(m - 1):
                a, b, c, d = base + i * m + j, base + (i + 1) * m + j, base + (i + 1) * m + j + 1, base + i * m + j + 1
                f.append((a, b, c, d) if sgn < 0 else (d, c, b, a))
        # transom closure (x0) as strips to the centreline
        r = rows[0]
        for j in range(m - 1):
            n = len(v)
            y0, z0, y1, z1 = r[j][1], r[j][2], r[j + 1][1], r[j + 1][2]
            w = zw(r[0][0])
            v += [[r[0][0] - lcg, side * L.SEP / 2 + sgn * a, b - w] for a, b in ((0, z0), (y0, z0), (y1, z1), (0, z1))]
            f.append((n, n + 1, n + 2, n + 3) if sgn < 0 else (n + 3, n + 2, n + 1, n))
    v, f = np.array(v), np.array(f)
    v[:, 2] = np.minimum(v[:, 2], 0.0)
    return v, f


def orient(v, f):
    """Flip all panels if the divergence-theorem volume is negative (normals must point into the water)."""
    a, b, c, d = (v[f[:, i]] for i in range(4))
    n = .5 * np.cross(c - a, d - b)
    vol = (n * (a + b + c + d) / 4).sum() / 3
    return f if vol > 0 else f[:, ::-1]


def robo_body(L, mp, rho, nx=40, m=7):
    """Capytaine body at the floating attitude, with rigid dofs about the CG, plus mass and stiffness matrices."""
    hull = H.Body([H.robo_hull(L, -1), H.robo_hull(L, 1)])
    vol = mp['mass'] / rho
    cg = mp['cg'] * [1, 0, 1]
    tr = hull.trim_eq(0, vol, cg)
    s = hull.levers(0, tr, vol, cg)[2]
    t = np.radians(tr)
    sink = (s - cg[0] * np.sin(t)) / np.cos(t)                        # water plane height above the keel datum at x = lcg
    ms = []
    for side in (-1, 1):
        v, f = wetted_demihull(L, side, sink, tr, cg[0], nx, m)
        ms.append((v, orient(v, f)))
    v = np.vstack([ms[0][0], ms[1][0]])
    f = np.vstack([ms[0][1], ms[1][1] + len(ms[0][0])])
    zg = cg[2] - sink
    mesh = cpt.Mesh(vertices=v, faces=f)
    b = cpt.FloatingBody(mesh=mesh, dofs=cpt.rigid_body_dofs(rotation_center=(0, 0, zg)), center_of_mass=(0, 0, zg), name='allegheny')
    I = mp['inertia'].copy()
    M = np.zeros((6, 6))
    M[:3, :3] = np.eye(3) * mp['mass']
    M[3:, 3:] = I                                                     # CAD axes are the same: x forward, y to port, z up
    return b, M, dict(sink=sink, trim=tr, zg=zg, volume=mesh.volume if hasattr(mesh, 'volume') else np.nan)


def stiffness(b, mass, rho):
    """Hydrostatic stiffness in heave, roll and pitch from the water plane and the volume of the mesh."""
    b.mass = mass
    K = b.compute_hydrostatic_stiffness(rho=rho, g=G)
    K = K.reindex(influenced_dof=DOFS, radiating_dof=DOFS).values
    return np.nan_to_num(K)


def solve(b, omegas, headings, rho, kochin=False):
    """Radiation and diffraction database as plain arrays. A,B: (nw,6,6); X: (nw,nh,6) complex wave excitation per metre amplitude."""
    import xarray as xr
    solver = cpt.BEMSolver(method='indirect')
    c = dict(omega=np.asarray(omegas, float), wave_direction=np.radians(np.asarray(headings, float)), radiating_dof=DOFS, water_depth=[np.inf], rho=[rho], g=[G])
    if kochin: c['theta'] = np.linspace(-.05, 2 * np.pi + .05, 121)
    ds = solver.fill_dataset(xr.Dataset(coords=c), b, keep_details=kochin)
    ds = ds.squeeze(drop=False)
    o = dict(omega='omega', influenced_dof='influenced_dof')
    A = ds.added_mass.sel(radiating_dof=DOFS, influenced_dof=DOFS).transpose('omega', 'influenced_dof', 'radiating_dof').values
    B = ds.radiation_damping.sel(radiating_dof=DOFS, influenced_dof=DOFS).transpose('omega', 'influenced_dof', 'radiating_dof').values
    X = (ds.Froude_Krylov_force + ds.diffraction_force).sel(influenced_dof=DOFS)
    if 'wave_direction' not in X.dims: X = X.expand_dims('wave_direction')
    X = X.transpose('omega', 'wave_direction', 'influenced_dof').values
    return dict(w=np.asarray(omegas, float), h=np.asarray(headings, float), A=A, B=B, X=X, ds=ds, solver=solver)


def viscous_quadratic(L, geo, mp, cd_heave=1.0, cd_sway=1.1, duct=.0101, tx=None, drop=.062):
    """Discrete drag elements [x, y, z, area*Cd, direction] for stochastic linearisation of the damping."""
    e = []
    for x in np.linspace(.03, L.LOA - .03, 24):
        b, k = float(L.half_breadth(x)), float(L.keel(x))
        T = geo['sink'] - (x - mp['cg'][0]) * np.tan(np.radians(geo['trim'])) - k
        if T <= 0: continue
        dx = (L.LOA - .06) / 23
        for s in (-1, 1):
            y = s * L.SEP / 2
            e.append((x - mp['cg'][0], y, -T, 2 * b * dx * cd_heave, 2))
            e.append((x - mp['cg'][0], y, -T / 2, T * dx * cd_sway / 1.0, 1))
    for x in tx or []:
        for s in (-1, 1):
            e.append((x - mp['cg'][0], s * L.SEP / 2, -geo['sink'] - drop, duct * 1.2, 2))
            e.append((x - mp['cg'][0], s * L.SEP / 2, -geo['sink'] - drop, duct * 1.2, 1))
            e.append((x - mp['cg'][0], s * L.SEP / 2, -geo['sink'] - drop, .0066 * 1.0, 0))
    return e


def element_vectors(els, zg):
    """Velocity of each drag element along its own axis per unit rate of the six dofs (about the CG), and rho-free coefficient."""
    V, c = [], []
    for x, y, z, a, d in els:
        r = np.array([x, y, z - zg])
        g = np.zeros(6)
        g[d] = 1
        e = np.eye(3)
        for k in range(3): g[3 + k] = np.cross(e[k], r)[d]
        V.append(g); c.append(a)
    return np.array(V), np.array(c)


def response(db, M, K, rho, S, visc, U=0.0, iters=25):
    """Motions in long-crested waves for every heading: RAO (nw,nh,6), and the sea-state-dependent linearised damping matrix per heading.
    S: wave spectrum on db['w'] [m2 s]. Speed effects: encounter frequency and Salvesen-Tuck-Faltinsen end-free coefficient terms."""
    w, hs = db['w'], db['h']
    V, c = visc
    n = len(w)
    R = np.zeros((n, len(hs), 6), complex)
    Bv = np.zeros((len(hs), 6, 6))
    for j, h in enumerate(hs):
        we = np.abs(w - w ** 2 / G * U * np.cos(np.radians(h)))
        we = np.maximum(we, .3)
        A = np.array([[np.interp(we, w, db['A'][:, a, b]) for b in range(6)] for a in range(6)]).transpose(2, 0, 1)
        B = np.array([[np.interp(we, w, db['B'][:, a, b]) for b in range(6)] for a in range(6)]).transpose(2, 0, 1)
        if U:
            a33, b33, a22, b22 = A[:, 2, 2].copy(), B[:, 2, 2].copy(), A[:, 1, 1].copy(), B[:, 1, 1].copy()
            k = U / we ** 2
            A[:, 2, 4] -= k * b33; A[:, 4, 2] += k * b33; B[:, 2, 4] += U * a33; B[:, 4, 2] -= U * a33
            A[:, 4, 4] += U * k * a33; B[:, 4, 4] += U * k * b33
            A[:, 1, 5] += k * b22; A[:, 5, 1] -= k * b22; B[:, 1, 5] -= U * a22; B[:, 5, 1] += U * a22
            A[:, 5, 5] += U * k * a22; B[:, 5, 5] += U * k * b22
        bv = np.eye(6) * 1e-3
        for it in range(iters):
            Z = -we[:, None, None] ** 2 * (M + A) - 1j * we[:, None, None] * (B + bv) + K + 0j
            x = np.linalg.solve(Z, db['X'][:, j, :, None])[..., 0]
            vel = (-1j * we[:, None] * x) @ V.T                       # element velocity per unit amplitude (n, ne); water motion neglected: conservative on damping only when small
            sv = np.sqrt(np.trapezoid(np.abs(vel) ** 2 * S[:, None], w, axis=0))
            be = .5 * rho * c * np.sqrt(8 / np.pi) * sv
            new = (V.T * be) @ V + np.eye(6) * 1e-3
            if np.abs(new - bv).max() < 1e-4 * np.abs(new).max():
                bv = new
                break
            bv = .5 * bv + .5 * new
        R[:, j], Bv[j] = x, bv
    return R, Bv
