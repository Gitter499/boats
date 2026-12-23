"""Benchmarks for every solver used in this track. Each returns rows (case, reference, computed, expected, tolerance %, unit)."""
import numpy as np
import capytaine as cpt
from common import G
import strip as S
import planing as P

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
    from scipy.optimize import brentq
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
    from scipy.optimize import brentq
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
