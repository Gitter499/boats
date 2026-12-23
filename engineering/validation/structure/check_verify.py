"""Toolchain verification on closed-form cases, with mesh convergence. Both CalculiX and the in-house shell/beam codes."""
import time
import numpy as np
from lib.common import *
from lib.ccx import Deck, step_mesh, mises
from lib.fem_shell import Shell, grid
from lib.fem_beam import Beam, tube, rect
from lib.laminate import Laminate
from lib import materials as M

P = Part('00_verify')
E, NU, RHO = 69000., .33, 2.7e-9


def s8r(nx, ny, lx, ly):
    """Structured S8R mesh of a rectangle."""
    p, q = grid(np.linspace(0, lx, 2 * nx + 1), np.linspace(0, ly, 2 * ny + 1))
    I = np.arange((2 * nx + 1) * (2 * ny + 1)).reshape(2 * nx + 1, 2 * ny + 1)
    c = [[I[i, j], I[i + 2, j], I[i + 2, j + 2], I[i, j + 2], I[i + 1, j], I[i + 2, j + 1], I[i + 1, j + 2], I[i, j + 1]] for i in range(0, 2 * nx, 2) for j in range(0, 2 * ny, 2)]
    used = np.unique(c)
    m = np.full(len(p), -1); m[used] = np.arange(len(used))
    return p[used], m[np.array(c)]


def plate_mats(t):
    m = dict(kind='wood', E1=E, E2=E, G12=E / 2 / (1 + NU), nu12=NU, G13=E / 2 / (1 + NU), G23=E / 2 / (1 + NU), rho=RHO, ft=1, fc=1, fb=1, ft2=1, fc2=1, fs=1)
    return Laminate([(m, t, 0)])


def cantilever():
    L, b, h, F = 200., 10., 20., 100.
    exact = F * L ** 3 / 3 / E / (b * h ** 3 / 12) + F * L / (5 / 6 * E / 2 / (1 + NU) * b * h)
    sig = 6 * F * (L / 2) / b / h ** 2
    rows = []
    import cadquery as cq
    st = RAW / 'canti.step'
    cq.exporters.export(cq.Workplane('XY').box(L, b, h, centered=(False, True, True)), str(st))
    for hh in (12., 7., 4.):
        x, c, tri = step_mesh(st, hh, 'canti')
        d = Deck('v_canti').nodes(x)
        d.elements(c, 'C3D10', 'E')
        d.iso('AL', E, NU).add('*SOLID SECTION, ELSET=E, MATERIAL=AL')
        tip = np.where(np.abs(x[:, 0] - L) < 1e-6)[0]
        d.nset('FIX', np.where(np.abs(x[:, 0]) < 1e-6)[0]).nset('TIP', tip)
        from lib.ccx import tri_load, tri_geom
        ce, n, A = tri_geom(x, tri)
        s = np.abs(ce[:, 0] - L) < 1e-6
        f = tri_load(x, tri[s], np.tile([0, 0, -F / (b * h)], (s.sum(), 1)))
        d.add('*STEP\n*STATIC\n*BOUNDARY\nFIX,1,3\n*CLOAD\n' + d.forces(f) + '*NODE FILE\nU\n*EL FILE\nS\n*END STEP').run()
        X, r = d.frd()
        mid = np.where((np.abs(X[:, 0] - L / 2) < hh * .7) & (np.abs(X[:, 2] - h / 2) < 1e-6))[0]
        sx = np.polyval(np.polyfit(X[mid, 0], r['STRESS'][0][mid, 0], 1), L / 2)
        rows.append((hh, len(x), -r['DISP'][0][tip, 2].mean(), sx))
    P.verify('Cantilever tip deflection, C3D10 solid (ccx)', 'Timoshenko beam', rows[-1][2], exact, 2)
    P.verify('Cantilever mid-span bending stress, C3D10 (ccx)', 'Mc/I', rows[-1][3], sig, 2)
    P.d['data']['cantilever'] = dict(exact=exact, rows=rows)
    b_ = Beam()
    a, z = b_.node(0, 0, 0), b_.node(L, 0, 0)
    ids = b_.line(a, z, 4, rect(E, E / 2 / (1 + NU), RHO, b, h))
    f = np.zeros(6 * len(b_.X)); f[6 * z + 2] = -F
    P.verify('Cantilever tip deflection, in-house beam', 'Timoshenko beam', -b_.build().solve(f, range(6))[6 * z + 2], exact, .5)


def plate():
    a, t, p = 300., 2., .001                                                  # a/t = 150: thin enough for the Kirchhoff reference (soft edge support converges as t/a)
    Dp = E * t ** 3 / 12 / (1 - NU ** 2)
    w = .004062 * p * a ** 4 / Dp
    s = 6 * (.0479 / 1.3 * (1 + NU)) * p * a ** 2 / t ** 2                     # Timoshenko: M=0.0479 pa2 at nu=0.3, scaled with (1+nu)
    f11 = np.pi / 2 * (2 / a ** 2) * np.sqrt(Dp / RHO / t)
    conv = dict(own=[], ccx=[])
    for n in (6, 12, 24):
        x, q = grid(np.linspace(0, a, n + 1), np.linspace(0, a, n + 1))
        S = Shell(x, q); S.set_laminate(*plate_mats(t).abd()); S.assemble(mass=True)
        edge = np.where((x[:, 0] == 0) | (x[:, 0] == a) | (x[:, 1] == 0) | (x[:, 1] == a))[0]
        fix = np.r_[edge * 6 + 2, edge * 6, edge * 6 + 1]
        u = S.solve(S.pressure(p), fix)
        Ec, _ = S.strains(u)
        sm = (E / (1 - NU ** 2) * t / 2 * (Ec[..., 3] + NU * Ec[..., 4]))
        c = np.argmin(np.hypot(*(x[:, :2] - a / 2).T))
        ss = S.smooth(sm[..., None])[S.q == c].mean()
        f, _ = S.modes(fix, 2)
        conv['own'].append((n, u[6 * c + 2] / w, abs(ss) / s, f[0] / f11))
    for n in (4, 8, 16):
        x, c8 = s8r(n, n, a, a)
        d = Deck('v_plate').nodes(x)
        d.elements(c8, 'S8R', 'E')
        d.iso('AL', E, NU, RHO).add(f'*SHELL SECTION, ELSET=E, MATERIAL=AL\n{t}')
        edge = np.where((x[:, 0] < 1e-6) | (x[:, 0] > a - 1e-6) | (x[:, 1] < 1e-6) | (x[:, 1] > a - 1e-6))[0]
        cen = np.argmin(np.hypot(*(x[:, :2] - a / 2).T))
        d.nset('EDGE', edge).nset('C', [cen])
        d.add('*BOUNDARY\nEDGE,1,3\n*STEP\n*STATIC\n*DLOAD\nE,P,' + str(p) + '\n*NODE PRINT, NSET=C\nU\n*NODE FILE, OUTPUT=3D\nU\n*EL FILE\nS\n*END STEP\n*STEP\n*FREQUENCY\n3\n*END STEP').run()
        X, r = d.frd()
        near = np.where(np.hypot(X[:, 0] - a / 2, X[:, 1] - a / 2) < 1e-3)[0]
        conv['ccx'].append((n, np.nanmax(np.abs(r['DISP'][0][near, 2])) / w, np.nanmax(np.abs(r['STRESS'][0][near, 0])) / s, d.freqs()[0] / f11))
    o, k = conv['own'][-1], conv['ccx'][-1]
    P.verify('SS square plate, centre deflection, in-house MITC4', 'Timoshenko plate table', o[1] * w, w, 1)
    P.verify('SS square plate, centre stress, in-house MITC4', 'Timoshenko plate table', o[2] * s, s, 2)
    P.verify('SS square plate, 1st frequency, in-house MITC4', 'Kirchhoff plate', o[3] * f11, f11, 1.5)
    P.verify('SS square plate, centre deflection, ccx S8R', 'Timoshenko plate table', k[1] * w, w, 1)
    P.verify('SS square plate, centre stress, ccx S8R', 'Timoshenko plate table', k[2] * s, s, 2)
    P.verify('SS square plate, 1st frequency, ccx S8R', 'Kirchhoff plate', k[3] * f11, f11, 1.5)
    P.d['data']['plate_conv'] = conv
    return conv


def ortho_plate():
    """Simply supported orthotropic plywood under uniform pressure: Navier series for specially orthotropic laminates."""
    lam = M.laminate(4)
    a, b, p = 500., 230., .01
    D = lam.D
    w = m_ = 0
    for m in range(1, 60, 2):
        for n in range(1, 60, 2):
            q = 16 * p / np.pi ** 2 / m / n
            W = q / np.pi ** 4 / (D[0, 0] * (m / a) ** 4 + 2 * (D[0, 1] + 2 * D[2, 2]) * (m * n / a / b) ** 2 + D[1, 1] * (n / b) ** 4)
            sg = np.sin(m * np.pi / 2) * np.sin(n * np.pi / 2)
            w += W * sg
    x, q = grid(np.linspace(0, a, 41), np.linspace(0, b, 21))
    S = Shell(x, q); S.set_laminate(*lam.abd()); S.assemble()
    e = np.where((x[:, 0] == 0) | (x[:, 0] == a) | (x[:, 1] == 0) | (x[:, 1] == b))[0]
    u = S.solve(S.pressure(p), np.r_[e * 6 + 2, e * 6, e * 6 + 1])
    c = np.argmin(np.hypot(x[:, 0] - a / 2, x[:, 1] - b / 2))
    P.verify('SS 4 mm okoume plywood panel, deflection, in-house', 'Navier series, orthotropic', u[6 * c + 2], w, 2)


def rotor():
    d, L = 8., 500.
    s = tube(193000., 75000., 8e-9, d)
    f1 = np.pi / 2 / L ** 2 * np.sqrt(s['E'] * s['Iy'] / s['rho'] / s['A'])
    b = Beam()
    i, j = b.node(0, 0, 0), b.node(L, 0, 0)
    b.line(i, j, 16, s)
    f, _ = b.build().modes([0, 1, 2, 3, 6 * j + 1, 6 * j + 2], 4)
    P.verify('Pinned 8 mm shaft first whirl/bending mode, in-house beam', 'pi/2L2*sqrt(EI/m)', f[0], f1, .5)
    # two-inertia torsion
    J1, J2, kt = 3e-4 * 1e3, 1.2e-4 * 1e3, 75000. * s['J'] / L                  # tonne mm2
    b = Beam()
    i, j = b.node(0, 0, 0), b.node(L, 0, 0)
    s2 = {**s, 'Ip': 1e-9}
    b.line(i, j, 8, s2)
    b.mass(i, 0, (J1, 0, 0)); b.mass(j, 0, (J2, 0, 0))
    n = np.arange(6 * len(b.X)).reshape(-1, 6)
    f, _ = b.build().modes(np.setdiff1d(n.ravel(), n[:, 3]), 2)
    P.verify('Two-inertia torsional mode, in-house beam', 'sqrt(k(1/J1+1/J2))', f[1], np.sqrt(kt * (1 / J1 + 1 / J2)) / 2 / np.pi, .5)


t0 = time.time()
cantilever(); conv = plate(); ortho_plate(); rotor()
p = plt()
fig, ax = p.subplots(1, 2, figsize=(8.2, 3))
for k, col, lab in (('own', C['blue'], 'in-house MITC4'), ('ccx', C['orange'], 'CalculiX S8R')):
    r = np.array(conv[k])
    for a, j, t in ((ax[0], 1, 'Centre deflection'), (ax[1], 3, 'First frequency')):
        a.plot(r[:, 0], 100 * (r[:, j] - 1), color=col, marker='o', ms=6, label=lab)
        a.set_title(t); a.set_xlabel('elements per side'); a.axhline(0, color=C['ink2'], lw=.8)
ax[0].set_ylabel('error against closed form [%]'); ax[0].legend()
fig.savefig(FIGS / 'verify_convergence.png'); p.close(fig)
P.note(f'verification runtime {time.time() - t0:.0f} s')
P.save()
