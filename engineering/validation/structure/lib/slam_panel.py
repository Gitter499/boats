"""Time-domain response of one bottom panel to a Wagner slam: modal superposition with water added mass that grows as the panel wets."""
import numpy as np
from .fem_shell import Shell, grid
from . import loads as Lo


def panel(lam, a, b, nx=24, ny=12):
    x, q = grid(np.linspace(0, a, nx + 1), np.linspace(0, b, ny + 1))
    S = Shell(x, q); S.set_laminate(*lam.abd()); S.assemble(mass=True)
    e = np.where((x[:, 0] < 1e-6) | (x[:, 0] > a - 1e-6) | (x[:, 1] < 1e-6) | (x[:, 1] > b - 1e-6))[0]
    fix = (e[:, None] * 6 + np.arange(6)).ravel()                              # keel: symmetry; chine and frames: taped and filleted
    return S, fix


def respond(lam, g, vn, a, b, nmode=10, y0=0.):
    """Panel of length a and width b (from y0 off the keel). Returns dict: peak utilisation, equivalent uniform static pressure [kPa], mean Wagner pressure, dry and wet frequency."""
    S, fix = panel(lam, a, b, max(16, int(round(16 * a / b / 2))), 16)
    S.recovery(np.zeros(S.ne, int))
    fq, U = S.modes(fix, nmode)
    ypl = S.x[:, 1]
    cosb = np.cos(np.radians(g['beta']))
    tt, c, V, cd = Lo.wagner_slam(g, vn)
    st = max(1, len(tt) // 400)
    tt, c, V, cd = tt[::st], c[::st], V[::st], cd[::st]
    ye = (y0 + S.c[:, 1]) * cosb / 1000                                               # element horizontal distance from keel, m
    # mean over the element of the sharp Wagner peak: five sample lines per element
    dy = b / 16 * cosb / 1000
    sub = (np.arange(8) + .5) / 8 - .5
    pe = np.array([np.mean([Lo.wagner_pressure(ye + s * dy, ci, Vi, cdi) for s in sub], 0) for ci, Vi, cdi in zip(c, V, cd)]) / 1e6      # MPa
    unit = np.stack([S.pressure(1.0, np.where(np.isclose(S.c[:, 1], y))[0]) for y in np.unique(S.c[:, 1])], 1)
    yk = np.unique(S.c[:, 1])
    row = [np.where(np.isclose(S.c[:, 1], y))[0][0] for y in yk]
    Fm = U.T @ unit @ pe[:, row].T                                             # modal force history
    phi = U.T @ S.pressure(1.0)                                                # volume displacement of each mode
    A = a * b
    # entrained water: half-disc of radius c*0.5 over the wetted strip, rho in tonne/mm3; modal added mass by wetted mean normal velocity
    w = U[2::6]
    na = np.zeros(len(S.x)); np.add.at(na, S.q.ravel(), np.repeat(S.area / 4, 4))
    k = 4096
    tend = tt[-1] + .06
    dt = tt[1] - tt[0]
    n = int(tend / dt)
    q_, v_ = np.zeros(nmode), np.zeros(nmode)
    om2 = (2 * np.pi * fq) ** 2
    peak, hist = 0, []
    for i in range(n):
        ci = c[min(i, len(c) - 1)] * 1000 / cosb
        wet = ypl + y0 <= ci
        ma = 1.01e-9 * .45 * np.clip(ci - y0, 0, b)                                        # kg per area over wetted part: about 0.45*rho*width
        Ma = (w * (na * wet * ma)[:, None]).T @ w
        F = Fm[:, i] if i < Fm.shape[1] else 0 * q_
        Mm = np.eye(nmode) + Ma
        Cm = np.diag(2 * .03 * np.sqrt(om2))
        # Newmark average acceleration
        Ke = np.diag(om2) + 2 / dt * Cm + 4 / dt ** 2 * Mm
        if i == 0:
            acc = np.zeros(nmode)
        rhs = F + Mm @ (4 / dt ** 2 * q_ + 4 / dt * v_ + acc) + Cm @ (2 / dt * q_ + v_)
        q1 = np.linalg.solve(Ke, rhs)
        v1 = 2 / dt * (q1 - q_) - v_
        acc = 4 / dt ** 2 * (q1 - q_) - 4 / dt * v_ - acc
        q_, v_ = q1, v1
        hist.append(q_.copy())
    H = np.array(hist)
    # peak utilisation over selected instants (largest modal norm)
    en = (H ** 2 * om2).sum(1)
    cand = np.argsort(en)[-1:]
    util = lambda u: max(v.max() for k_, v in lam.utilisation(S.recovered(S.strains(u)[0])).items() if k_ != 'crack')
    uh = max(util(U @ H[i]) for i in cand)
    p0 = .01
    us = S.solve(S.pressure(p0), fix)
    u1 = util(us)
    cen = np.argmin(np.hypot(S.x[:, 0] - a / 2, S.x[:, 1] - b / 2))
    wdyn = np.abs((U[6 * cen + 2] * H).sum(1)).max()
    Ma = (w * (na * 1.01e-9 * .45 * b)[:, None]).T @ w
    fwet = np.sqrt(np.linalg.eigvalsh(np.linalg.solve(np.linalg.cholesky(np.eye(nmode) + Ma), np.linalg.solve(np.linalg.cholesky(np.eye(nmode) + Ma), np.diag(om2)).T)).min()) / 2 / np.pi
    return dict(util=uh, p_eq=uh / u1 * p0 * 1000, w=wdyn, w_static10=abs(us[6 * cen + 2]), f_dry=fq[0], f_wet=fwet, t_wet=tt[-1] * 1000,
                p_peak=pe.max() * 1000, p_mean=float((pe * S.area).sum(1).max() / S.area.sum() * 1000), ncg=float(((pe * S.area).sum(1).max() * 2 * .35 * g['lwl'] * 1000 / a) * np.cos(np.radians(g['beta'])) / g['m'] / 9.81),
                t=np.arange(n) * dt * 1000, hist=np.sqrt(en / en.max()))
