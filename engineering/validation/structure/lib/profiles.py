"""T-slot extrusion sections from a pixel model: area, bending and St Venant torsion constant, checked against the published numbers."""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla

SPEC = {'2020': (454., .67e4, .67e4), '2040': (793., 1.21e4, 4.62e4)}           # g/m, I about the long axis, I about the short axis [mm4], bom/sources/hull.yaml


def raster(nx, ny, h=.1, lip=2.15, cav=11.2, slot=6.0, depth=6.1, web=1.95, bore=4.3):
    """nx by ny modules of 20 mm with one T-slot per 20 mm of side. True where there is metal."""
    X, Y = np.meshgrid((np.arange(int(20 * nx / h)) + .5) * h, (np.arange(int(20 * ny / h)) + .5) * h, indexing='ij')
    m = np.ones_like(X, bool)
    W, H = 20. * nx, 20. * ny

    def cut(d, s):                                                             # d: depth from a face, s: distance along it from the slot centre
        s = np.abs(s)
        return ((d < lip) & (s < slot / 2)) | ((d >= lip) & (d < depth) & (s < np.minimum(cav / 2, cav / 2 - (d - lip - 1.4).clip(0) * 1.0)))
    for i in range(nx):
        c = 10 + 20 * i
        for d in (Y, H - Y):
            m &= ~cut(d, X - c)
    for j in range(ny):
        c = 10 + 20 * j
        for d in (X, W - X):
            m &= ~cut(d, Y - c)
    for i in range(nx):
        for j in range(ny):
            m &= np.hypot(X - 10 - 20 * i, Y - 10 - 20 * j) > bore / 2
    for j in range(ny - 1):                                                     # hollow chamber between modules of a 2040
        m &= ~((np.abs(X - 10) < 10 - depth - .2) & (np.abs(Y - 20 * (j + 1)) < 20 / 2 - depth + 1.0) & (np.abs(X - 10) + np.abs(Y - 20 * (j + 1)) < 6.2))
    return m, h, X, Y


def section(name):
    nx, ny = (1, 1) if name == '2020' else (1, 2)
    m, h, X, Y = raster(nx, ny)
    A = m.sum() * h * h
    x, y = X[m] - X[m].mean(), Y[m] - Y[m].mean()
    Iyy, Ixx = (x ** 2).sum() * h * h, (y ** 2).sum() * h * h
    # Prandtl stress function on the pixels; closed chambers keep phi = 0 (open-section value, slightly low, safe side)
    idx = -np.ones(m.shape, int)
    idx[m] = np.arange(m.sum())
    n = m.sum()
    R, Cc, V = [], [], []
    p = np.pad(idx, 1, constant_values=-1)
    me = idx[m]
    dg = np.zeros(n)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = p[1 + dx:p.shape[0] - 1 + dx, 1 + dy:p.shape[1] - 1 + dy][m]
        k = nb >= 0
        R.append(me[k]); Cc.append(nb[k]); V.append(-np.ones(k.sum()))
        dg += np.where(k, 1., 2.)
    K = sp.csc_matrix((np.r_[np.concatenate(V), dg], (np.r_[np.concatenate(R), me], np.r_[np.concatenate(Cc), me])), (n, n))
    phi = sla.spsolve(K, np.full(n, 2. * h * h))
    J = 2 * phi.sum() * h * h
    g = np.zeros(m.shape); g[m] = phi
    t = np.hypot(*np.gradient(g, h))
    return dict(A=A, Ix=Ixx, Iy=Iyy, J=J, tmax=float(np.quantile(t[m], .999)), mask=m)


def beam_sec(name, E=69000., up='flat', s=None):
    """Beam section dict. 2040 'edge': long side vertical."""
    s = s or section(name)
    kg, *_ = SPEC[name]
    A = kg / 1e3 / 2.70e-3                                                      # mm2 from the published mass
    I1, I2 = SPEC[name][1], SPEC[name][2]                                       # weak, strong
    Iy, Iz = (I2, I1) if up == 'edge' else (I1, I2)                             # Iy: bending in the vertical plane
    cy, cz = (20., 10.) if (name == '2040' and up == 'edge') else ((10., 20.) if name == '2040' else (10., 10.))
    return dict(E=E, G=E / 2.66, rho=2.70e-9, A=A, Iy=Iy, Iz=Iz, J=s['J'], Ip=Iy + Iz, c=cy, cz=cz, tmax=s['tmax'], ks=.45, name=name)
