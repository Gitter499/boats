"""Benchmarks for every solver used in this track. Each returns rows (case, reference, computed, expected, tolerance %, unit)."""
import numpy as np
import capytaine as cpt
from common import G
import strip as S
import planing as P
from scipy.optimize import brentq

TUNE = S.CONST
HULME = {.1: (.8627, .1816), .5: (.5861, .3391), 1.0: (.4284, .2484)}         # heave added mass and damping / (2/3 pi rho a^3), Hulme (1982) table 1


def hemisphere():
    out, conv = [], {}
    for res in ((8, 16), (12, 24), (18, 36)):
        m = cpt.mesh_sphere(radius=1, center=(0, 0, 0), resolution=res).immersed_part()
        b = cpt.FloatingBody(mesh=m)
        b.add_translation_dof(name='Heave')
        S_ = cpt.BEMSolver()
        for ka in HULME:
            r = S_.solve(cpt.RadiationProblem(body=b, wavenumber=ka, radiating_dof='Heave', water_depth=np.inf, rho=1000., g=G))
            n = 2 / 3 * np.pi * 1000
            conv.setdefault(ka, []).append((m.nb_faces, r.added_masses['Heave'] / n, r.radiation_dampings['Heave'] / n / r.omega))
    for ka, (a, d) in HULME.items():
        out.append((f'floating hemisphere, heave added mass, Ka {ka}', 'Hulme (1982)', conv[ka][-1][1], a, 5, '-'))
        out.append((f'floating hemisphere, heave damping, Ka {ka}', 'Hulme (1982)', conv[ka][-1][2], d, 5, '-'))
    return out, conv


def savitsky_limit(x, be):
    """Critical trim read from the porpoising chart of Savitsky (1964) as fitted in Algarin & Tascon (2014); x = sqrt(CL/2)."""
    return float(np.interp(be, [0, 10, 20], [-376.37 * x ** 3 + 329.74 * x ** 2 - 38.485 * x + 1.3415, -356.05 * x ** 3 + 314.36 * x ** 2 - 41.674 * x + 3.5786,
                                            -254.51 * x ** 3 + 239.65 * x ** 2 - 23.936 * x + 3.0195]))


def celano_limit(x, be): return .1197 * be ** .7651 * np.exp(15.7132 * x * be ** -.2629)


def critical_trim(beta, cv, const=TUNE, load=.394, n=121):
    """Move the CG forward along the prismatic hull until heave-pitch motion stops growing; the trim there is the porpoising limit."""
    b, rho = .4572, 1000.0
    h = S.prismatic(5 * b, b, beta, rho=rho, n=n)
    M, k, U = load * rho * b ** 3, 1.25 * b, cv * np.sqrt(G * b)

    def f(l, full=False):
        B = P.Boat(h, M, [l * b, 0, .4 * b], [.1 * M * b * b, M * k * k, M * k * k], const=np.array(const, float), tow=40.)
        e = B.equilibrium(U)
        g = B.growth(e, U).real.max()
        return (g, e) if full else g
    ls = np.arange(.9, 2.4, .15)
    g = [f(l) for l in ls]
    for i in range(len(ls) - 1, 0, -1):
        if g[i] < 0 <= g[i - 1]:
            return f(brentq(f, ls[i - 1], ls[i], xtol=.004), True)[1]['trim']
    return np.nan


def porpoising(speeds=(2.0, 2.5, 3.0, 3.5, 4.0, 4.5)):
    out, tab = [], []
    for be in (10, 20):
        for cv in speeds:
            x = np.sqrt(.394 / cv ** 2)
            t, s, c = critical_trim(be, cv), savitsky_limit(x, be), celano_limit(x, be)
            tab.append((be, cv, x, t, s, c))
            out.append((f'porpoising limit, prismatic hull, {be} deg deadrise, Cv {cv}', 'mean of Savitsky (1964) chart and Celano (1998) fit', t, (s + c) / 2, 20, 'deg'))
    return out, np.array(tab)


FRIDSMA = {('A', 6): (1.08, 1.13), ('A', 4): (1.23, 1.20), ('A', 3): (1.18, 1.30), ('A', 2): (.83, .79),
           ('B', 6): (1.10, 1.52), ('B', 4): (1.75, 2.38), ('B', 3): (1.45, 1.67), ('B', 2): (.65, .55)}


def fridsma(const=TUNE, dt=5e-4):
    """20 deg prismatic model of Fridsma (1969) in regular head waves, H/b = 0.111, as tabulated by Zarnick (1978)."""
    b, rho = .2286, 1000.0
    L = 5 * b
    out, tab = [], []
    # configuration: V/sqrt(L) [kt, ft], CDelta, LCG from transom / L, radius of gyration / L
    for nm, (vl, cl, lcg, k) in dict(A=(4., .608, 1 - .59, .251), B=(6., .608, 1 - .62, .255)).items():
        U = vl * np.sqrt(L / .3048) * .51444
        M = cl * rho * b ** 3
        B = P.Boat(S.prismatic(L, b, 20, rho=rho, n=81, bow=.2, depth=.16), M, [lcg * L, 0, .294 * b], [.1 * M * b * b, M * (k * L) ** 2, M * (k * L) ** 2], const=np.array(const, float), tow=40.)
        e = B.equilibrium(U)
        for lam in (6, 4, 3, 2):
            a, wl = .111 * b / 2, lam * L
            kk = 2 * np.pi / wl
            w = np.sqrt(G * kk)
            W = np.array([[a, w, kk, -1., 0., 0.]])
            we = w + kk * U
            Te = 2 * np.pi / we
            T = max(24 * Te, 3.)
            lg, _, _ = B.run(B.start(e, U), T, P.ctl(U), W=W, dt=dt, every=4)
            pp = lambda x: np.mean([np.ptp(x[(lg[:, 0] >= T - (j + 1) * Te) & (lg[:, 0] < T - j * Te)]) for j in range(8)]) / 2       # tests report half the range
            h, p = pp(lg[:, 3]) / a, pp(lg[:, 5]) / (kk * a)
            eh, ep = FRIDSMA[nm, lam]
            tab.append((nm, lam, h, p, eh, ep))
            out.append((f'planing hull in waves, config {nm}, wavelength {lam} L, heave / wave amplitude', 'Fridsma tests in Zarnick (1978)', h, eh, 25, '-'))
            out.append((f'planing hull in waves, config {nm}, wavelength {lam} L, pitch / wave slope', 'Fridsma tests in Zarnick (1978)', p, ep, 25, '-'))
    return out, tab


USNA = {2.9: (.97, .95, 1.0, 1.17), 3.6: (.96, .94, .98), 4.3: (.95, .95, 1.0)}


def heeled_lift(const=TUNE):
    """USNA model (beam 0.451 m, 20 deg, 26.5 kg) held at its upright trim and heave and heeled: lift over upright lift at 10, 20, 25 (30) deg.
    The bow shape is not published; the forward quarter is given a fair rise. Any rise over 15-35 % of the length gives the same answer within 2 %,
    but a square-ended prism loses lift as soon as the low chine is under water over the whole length, so it must not be used here."""
    out = []
    for fr, ref in USNA.items():
        u = fr * np.sqrt(G * .451)
        B = P.Boat(S.prismatic(1.524, .451, 20, rho=1000., n=121, bow=.25), 26.5, [.594, 0, .1344], np.array([.05, .6, .6]) * 2.65, const=np.array(const, float), tow=20.)
        e = B.equilibrium(u)
        L = []
        for ph in (0, 10, 20, 25, 30):
            s = B.start(e, u)
            s[3] = np.radians(ph)
            R = S._rot(s[3], s[4], 0.)
            s[6:9] = R.T @ np.array([u, 0, 0])
            F, A = np.zeros(6), np.zeros((6, 6))
            S.hull_forces(s, 0., B.tab, 1000., .451, B.c, P.NOWAVE, F, A)
            L.append(-(R @ F[:3])[2])
        for ph, x, r in zip((10, 20, 25, 30), L[1:], ref):
            out.append((f'planing hull heeled {ph} deg at beam Froude number {fr}, lift ratio', 'Judge data in Brucker et al. (2012), read from fig. 13', x / L[0], r, 12, '-'))
    return out


# NACA TN 4187 table I (Savitsky, Prowse and Lueders 1958), 20 deg prism, 2 in beam, body axes, roll moment about the keel. Runs without drift at
# +phi and -phi: trim, lift coefficient, Cv, phi, K(+), Y(+), K(-), Y(-); repeats averaged. The +-15 deg pair at trim 18, CL 0.405 is left out because
# its wind-axis roll moments have the same sign. The table prints every run in wind and body axes; both were converted and compared. Body-axis roll moments
# that contradict their own row were recomputed from the wind axes: trim 6, CL 0.125, +15 deg (printed 0, is -0.0174; its repeat -0.0156, is -0.0166) and
# trim 6, CL 0.18, +15 and -15 deg (printed -0.0086 and 0.0199, are -0.0159 and 0.0254).
ROLLED = ((6, .245, 7.1, 15, -.0050, -.0249, .0369, .0117), (6, .125, 14, 15, -.0170, -.01575, .0109, .0100), (6, .18, 14, 5, -.0106, -.0089, -.0019, .0020), (6, .18, 14, 10, .0025, -.0179, .0097, .0006),
          (6, .18, 14, 15, -.0159, -.0186, .0254, .0121), (6, .08, 17.5, 15, -.0111, -.0143, .0037, .0090), (12, .32, 8.9, 15, -.0395, -.0426, .0519, .0084), (12, .125, 14, 15, -.0312, -.0210, .0088, .0125),
          (12, .32, 14, 15, -.0308, -.0374, .0002, .0203), (18, .5, 7.0, 15, -.0535, -.0699, .0009, .0155), (18, .125, 14, 15, -.0234, -.0249, .0002, .0232), (18, .32, 14, 15, -.0509, -.0360, .0032, .0237),
          (18, .08, 17.5, 15, -.0241, -.0197, .0083, .0217))
# with drift: trim, yaw, roll, CL, Cv, K, Y; recomputed from the wind axes in the same way: trim 6, CL 0.125, roll 15 (side force) and trim 12, roll 0 at
# CL 0.32, Cv 8.9 (printed 0.0884) and CL 0.125 (printed -0.0177). The run at Cv 17.1 is left out: its wind-axis columns repeat those at Cv 15.6.
DRIFTED = ((6, 10, 0, .125, 14, .0435, .0450), (6, 5, 0, .18, 14, .0258, .0274), (6, 10, 0, .18, 14, .0787, .0686), (6, 10, 0, .08, 17.5, .0277, .0236), (6, 10, 15, .245, 7.1, .0699, .0227), (6, 10, 15, .18, 11.7, .0108, .0205),
           (6, 10, 15, .245, 12.2, .0369, .0245), (6, 5, 15, .18, 14, .0036, .0043), (6, 10, 10, .18, 14, .0418, .0307), (6, 10, 15, .18, 14, .0246, .0222), (6, 10, 15, .245, 14, .0341, .0340), (6, 10, 15, .245, 15.6, .0436, .0316), (6, 10, 15, .125, 14, .0132, .0093), (6, 10, 15, .245, 10, .0545, .0281), (6, 10, 15, .245, 10, -.0147, .0597),
           (6, 10, 15, .08, 17.5, .0165, .0017), (12, 10, 0, .32, 8.9, .0695, .0403), (12, 10, 15, .32, 8.9, -.0185, -.0078), (12, 10, 0, .32, 14, .0181, .0483), (12, 10, 15, .32, 14, .0156, .0053),
           (12, 10, 0, .125, 14, .0177, .0169), (12, 10, 15, .125, 14, .0108, .0092))
KGB = .3                                                              # CG height over beam of our boat


def prism_pose(phi, cl, cv, tau, psi=0., b=.0508, const=TUNE):
    """20 deg prism held at a fixed attitude, sunk until it carries cl: body-axis roll moment about the keel, side force and wetted keel, as coefficients."""
    c = np.array(const, float)
    c[S.KSIDE] = 0.                                                   # knife-edge chines, no topsides
    h = S.prismatic(.9, b, 20., rho=1000., n=241)
    tab, u = np.ascontiguousarray(h.table([3 * b, 0, 0])), cv * np.sqrt(G * b)
    q = 500. * u * u

    def f(z):
        s = np.zeros(14)
        s[2], s[3:6] = z, np.radians([phi, tau, psi])
        R = S._rot(*s[3:6])
        s[6:9] = R.T @ [u, 0, 0]
        F, A = np.zeros(6), np.zeros((6, 6))
        lk, _, _ = S.hull_forces(s, 0., tab, 1000., b, c, P.NOWAVE, F, A)
        return F, -(R @ F[:3])[2] / (q * b * b) - cl, lk
    z = np.linspace(-.6 * b, 3.6 * b, 200)
    v = [f(a)[1] for a in z]
    i = next(i for i in range(1, 200) if v[i - 1] < 0 <= v[i])
    F, _, lk = f(brentq(lambda a: f(a)[1], z[i - 1], z[i]))
    return F[3] / (q * b ** 3), F[1] / (q * b * b), lk


def heeled_prism():
    """Roll stiffness and drift coupling against tank data. Single readings are good to about 0.0045 (one standard deviation) at Cv 14, so runs are pooled."""
    b, T = .0508, []
    for tau, cl, cv, ph, Kp, Yp, Km, Ym in ROLLED:
        (a, ya, _), (e, ye, _), (_, _, lk) = (prism_pose(x, cl, cv, tau) for x in (ph, -ph, 0))
        lw = sum(P.lewandowski(b, 20., tau, lk, cv * np.sqrt(G * b), KGB * b, 1000.)[:2]) * np.radians(ph) / (500. * cv ** 2 * G * b * b ** 3)
        T.append(((Kp - Km) / 2 - KGB * (Yp - Ym) / 2, (a - e) / 2 - KGB * (ya - ye) / 2, lw, .0031 * (14 / cv) ** 2, tau, cl, cv, ph))
    T = np.array(T)
    D = []
    for tau, psi, ph, cl, cv, K, Y in DRIFTED:
        k, y, _ = prism_pose(ph, cl, cv, tau, psi)
        D.append((K - KGB * Y, k - KGB * y, cl * np.radians(psi), .0045 * (14 / cv) ** 2, ph, tau))
    D = np.array(D)
    w = 1 / T[:, 3] ** 2

    def ratio(j):                                                     # least-squares test / calculation, with the scatter-based standard error
        A = (w * T[:, j] ** 2).sum()
        r = (w * T[:, 0] * T[:, j]).sum() / A
        return r, np.sqrt(max((w * (T[:, 0] - r * T[:, j]) ** 2).sum() / (len(T) - 1), 1) / A)
    (rs, es), (rl, el) = ratio(1), ratio(2)
    wd = 1 / D[:, 3] ** 2
    miss = (wd * (D[:, 0] - D[:, 1]) * D[:, 2]).sum() / (wd * D[:, 2] ** 2).sum()       # roll moment the strips miss, over lift x beam x drift angle
    k = D[:, 5] == 6
    miss6 = (wd * (D[:, 0] - D[:, 1]) * D[:, 2])[k].sum() / (wd * D[:, 2] ** 2)[k].sum()
    n = 'NACA TN 4187 (1958), 13 pairs at trim 6-18 deg, Cv 7-17.5'
    rows = [('roll moment of a heeled 20 deg prism about the CG, strip model over test', n, 1 / rs, 1., 25, '-'), ('same, Lewandowski (1998) formula over test', n, 1 / rl, 1., 25, '-'),
            ('roll moment with 5-10 deg of drift, strip model over test', f'NACA TN 4187 (1958), {len(D)} runs', (wd * D[:, 0] * D[:, 1]).sum() / (wd * D[:, 0] ** 2).sum(), 1., 25, '-')]
    return rows, dict(rolled=T, drifted=D, strip=(rs, es), lewandowski=(rl, el), drift_missing=miss, drift_missing_6=miss6)


def lewandowski_example():
    """Worked example of Lewandowski (1998), table 2: checks the closed-form roll stiffness used as the second opinion."""
    k = dict(b=13.43, beta=15.8, tau=5.4, Lk=40., U=35 * 1.6878, rho=1.9905, g=32.174)
    s = P.lewandowski(KG=5.125, **k)
    return [('roll stiffness of a 64 ft boat, static part', 'Lewandowski (1998) table 2', s[0], -264098 + 15974 * 5.125, 3, 'ft lb/rad'),
            ('roll stiffness of a 64 ft boat, dynamic part', 'Lewandowski (1998) table 2', s[1], -335925 + 20856 * 5.125, 3, 'ft lb/rad')]


def rudder_slope():
    """Vortex lattice for the rudder blade against exact lifting-surface values."""
    import rudder as RD
    return [(f'lift slope of a flat rectangle, span/chord {a}', 'Tuck (1993) lifting-surface solution', RD.vlm_slope(a), x, 1, '1/rad') for a, x in ((1, 1.4602), (2, 2.4744))]


def static_heel():
    """The time-domain hull at rest against the exact mesh hydrostatics: heel from an off-centre CG."""
    import hydro3d as H
    from pep import Case
    out = []
    for y in (.02, .04):
        C = Case(tcg=y, kq=0., ar=0., as_=0.)
        s = np.zeros(14)
        s[2], s[4], s[3] = -.05, .02, y * 7
        lg, _, _ = C.B.run(s, 50, P.ctl(0., rudder=0., thrust=0.), lock=np.array([0, 0, 1., 1, 1, 0]), dt=.002)
        b = H.Body([H.pep_hull(C.L, 61)])
        cg = C.mp['cg']
        v = C.mp['mass'] / C.rho
        ref = brentq(lambda h: b.levers(h, b.trim_eq(h, v, cg, 1.0), v, cg)[0], -5, 45)
        out.append((f'PEP hull at rest, heel with the CG {y * 1e3:.0f} mm off centre', 'mesh hydrostatics (box barge verified to 0.01 %)', np.degrees(lg[lg[:, 0] > 20, 4].mean()), ref, 5, 'deg'))
    return out
