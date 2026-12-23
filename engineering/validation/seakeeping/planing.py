"""Simulation layer on top of strip.py: rigid body, propulsor, rudder, controllers, and helpers to find equilibria and stability."""
from dataclasses import dataclass, field
import numpy as np
from numba import njit
from navarch import G, RHO_AIR
import rudder as RD
import strip as S

# boat vector passed to the compiled integrator
(B_M, B_XP, B_ZP, B_EPS, B_XR, B_ZR, B_AR, B_CLA, B_CLM, B_DP, B_CDA, B_ZA, B_AW, B_TOW, B_KP, B_TMAX, B_KHDG, B_KRATE, B_DMAX, B_DRATE,
 B_XS, B_ZS, B_AS, B_CLS, B_FTAB, B_KQ, B_TAU, B_PWR, B_VENT, B_CTAB, B_YG, B_SLIP, B_KX, B_KB, B_RP, B_RF, B_LAG, B_TOFF, B_KBF, B_KIN, B_KOUT, B_RV0, B_XT) = range(43)
B_G = 43                                                              # first of the 11 blade entries used by rudder.forces


def boat_vector(m, **k):
    b = np.zeros(B_G + 11)
    b[B_M] = m
    b[B_CLM], b[B_DP], b[B_TAU], b[B_PWR], b[B_LAG], b[B_TOFF] = 1.0, .13, .15, 1e9, .06, 1e9
    names = dict(xp=B_XP, zp=B_ZP, eps=B_EPS, xr=B_XR, zr=B_ZR, ar=B_AR, cla=B_CLA, clm=B_CLM, dp=B_DP, cda=B_CDA, za=B_ZA, tow=B_TOW, kp=B_KP, tmax=B_TMAX,
                 khdg=B_KHDG, krate=B_KRATE, dmax=B_DMAX, drate=B_DRATE, xs=B_XS, zs=B_ZS, as_=B_AS, cls=B_CLS, ftab=B_FTAB, kq=B_KQ, tau=B_TAU, pwr=B_PWR, vent=B_VENT, ctab=B_CTAB, slip=B_SLIP, aw=B_AW, kx=B_KX, kb=B_KB, rp=B_RP, rf=B_RF, lag=B_LAG, toff=B_TOFF, kbf=B_KBF, kin=B_KIN, kout=B_KOUT, rv0=B_RV0, xt=B_XT)
    for a, v in k.items():
        if a == 'blade': b[B_G:B_G + 11] = v
    for a, v in k.items():                                            # single entries win over the blade block
        if a in ('chord', 'wet', 'slope', 'clmax', 'aspect', 'xd', 'top', 'tip', 'zd', 'vent', 'vent_angle'):
            b[B_G + ('chord', 'wet', 'slope', 'clmax', 'aspect', 'xd', 'top', 'tip', 'zd', 'vent', 'vent_angle').index(a)] = v
        elif a != 'blade': b[names[a]] = v
    return b


@njit(cache=True, fastmath=True)
def deriv(s, t, tab, rho, beam, c, W, b, I, ctl, out):
    """State rate. s has 14 entries: 12 rigid body, thrust, rudder angle. ctl = [U_ref, heading_ref, rudder_mode, rudder_cmd, thrust_mode, thrust_cmd, wind_x, wind_y]."""
    F = np.zeros(6); M = np.zeros((6, 6))
    lk, deck, fric = S.hull_forces(s, t, tab, rho, beam, c, W, F, M)
    m = b[B_M]
    R = S._rot(s[3], s[4], s[5])
    u, v, w, p, q, r = s[6], s[7], s[8], s[9], s[10], s[11]
    yg = b[B_YG]                                                      # CG to starboard of the centreline, where the body axes have their origin
    F[0] += m * G * R[2, 0]; F[1] += m * G * R[2, 1]; F[2] += m * G * R[2, 2]
    F[3] += yg * m * G * R[2, 2]; F[5] -= yg * m * G * R[2, 0]
    # extra roll stiffness and roll moment from drift, to bracket what the strips miss; the share kbf of the latter is lost by 14 deg of heel
    F[3] -= b[B_KX] * np.sin(s[3]) + b[B_KB] * (1 - b[B_KBF] * min(abs(s[3]) / .2443, 1.0)) * v / max(u, 1.0)
    T = s[12]
    if b[B_TOW] > 0:                                                  # towed at the CG, horizontal force
        VX = R[0, 0] * u + R[0, 1] * v + R[0, 2] * w
        f = m * b[B_TOW] * (ctl[0] - VX)
        F[0] += f * R[0, 0]; F[1] += f * R[0, 1]; F[2] += f * R[0, 2]
        T = f
    else:
        ce, se = np.cos(b[B_EPS]), np.sin(b[B_EPS])
        fx, fz = T * ce, -T * se
        F[0] += fx; F[2] += fz; F[4] += b[B_ZP] * fx - b[B_XP] * fz
        F[3] += b[B_KQ] * T
    f = .5 * rho * u * abs(u) * b[B_AW]                                # shaft, bearing barrel and hub, taken at the propeller
    F[0] -= f; F[4] -= b[B_ZP] * f
    # rudder and fixed fin (strut arms)
    if b[B_AR] > 0:
        xr, zr = b[B_XR], b[B_ZR]
        fx, fy = RD.forces(u, v + r * xr - p * zr, s[13], T, rho, b[B_DP], b[B_SLIP] if b[B_TOW] == 0 else 0.0, b[B_G:B_G + 11])
        F[0] += fx; F[1] += fy; F[3] -= zr * fy; F[4] += zr * fx; F[5] += xr * fy
    if b[B_AS] > 0:
        xr, zr = b[B_XS], b[B_ZS]
        ue, ve = max(u, .05), v + r * xr - p * zr
        V = np.sqrt(ue * ue + ve * ve)
        cl, cd = RD.lift(np.arctan2(ve, ue), b[B_CLS], b[B_CLM], 3.0, 0.0, 1.0, 0.0)
        f = .5 * rho * V * b[B_AS]
        fx, fy = f * (cl * ve - cd * ue), -f * (cl * ue + cd * ve)
        F[0] += fx; F[1] += fy; F[3] -= zr * fy; F[4] += zr * fx; F[5] += xr * fy
    # air: relative wind on frontal and side area
    ax = R[0, 0] * ctl[6] + R[1, 0] * ctl[7] - u
    ay = R[0, 1] * ctl[6] + R[1, 1] * ctl[7] - v
    va = np.sqrt(ax * ax + ay * ay)
    fx, fy = .5 * RHO_AIR * va * ax * b[B_CDA], .5 * RHO_AIR * va * ay * b[B_CDA] * 2.4
    F[0] += fx; F[1] += fy; F[3] += b[B_ZA] * fy; F[4] -= b[B_ZA] * fx          # acts za above the CG
    if b[B_FTAB] != 0:                                                # trim tab, Savitsky & Brown (1976): lift acts 0.6 beam (xt) ahead of the transom
        f = b[B_FTAB] * .5 * rho * u * abs(u)
        F[2] -= f; F[4] += (tab[0, 0] + b[B_XT] * beam) * f; F[0] -= f * b[B_CTAB]
    # rigid body: M a = F - w x (M w)
    F[0] -= m * (q * w - r * v + p * q * yg); F[1] -= m * (r * u - p * w - (r * r + p * p) * yg); F[2] -= m * (p * v - q * u + q * r * yg)
    F[3] -= m * yg * (p * v - q * u); F[5] += m * yg * (q * w - r * v)
    M[0, 5] -= m * yg; M[5, 0] -= m * yg; M[2, 3] += m * yg; M[3, 2] += m * yg
    M[3, 3] += m * yg * yg; M[5, 5] += m * yg * yg
    Hx = I[0, 0] * p + I[0, 1] * q + I[0, 2] * r
    Hy = I[1, 0] * p + I[1, 1] * q + I[1, 2] * r
    Hz = I[2, 0] * p + I[2, 1] * q + I[2, 2] * r
    F[3] -= q * Hz - r * Hy; F[4] -= r * Hx - p * Hz; F[5] -= p * Hy - q * Hx
    for i in range(3):
        M[i, i] += m
        for j in range(3): M[3 + i, 3 + j] += I[i, j]
    a = np.linalg.solve(M, F)
    out[0] = R[0, 0] * u + R[0, 1] * v + R[0, 2] * w
    out[1] = R[1, 0] * u + R[1, 1] * v + R[1, 2] * w
    out[2] = R[2, 0] * u + R[2, 1] * v + R[2, 2] * w
    cf, sf, tt, ct = np.cos(s[3]), np.sin(s[3]), np.tan(s[4]), np.cos(s[4])
    out[3] = p + (q * sf + r * cf) * tt
    out[4] = q * cf - r * sf
    out[5] = (q * sf + r * cf) / ct
    for i in range(6): out[6 + i] = a[i]
    # thrust and rudder actuators
    if b[B_TOW] > 0:
        out[12] = 0.0
    else:
        Tc = ctl[5] if ctl[4] > 0 else b[B_KP] * (ctl[0] - u) + ctl[5]
        lim = min(b[B_TMAX], b[B_PWR] / max(u, 1.0))
        Tc = min(max(Tc, -.15 * b[B_TMAX]), lim)
        out[12] = (Tc - s[12]) / b[B_TAU]
    if ctl[2] > 0:
        dc = ctl[3]
    else:
        e = ctl[1] - s[5]
        e = np.arctan2(np.sin(e), np.cos(e))
        rc = min(max(b[B_KHDG] * e, -ctl[3]), ctl[3])                 # ctl[3] = yaw-rate limit when steering by heading
        dc = b[B_KRATE] * (rc - r) + ctl[8] - b[B_RF] * s[3]          # roll-angle feedback only when holding a course
    on = t < b[B_TOFF]                                                # the damper fails at toff
    lim = b[B_DMAX]
    if b[B_KIN] > 0:                                                  # rudder limit that falls as 1 / speed; steering alone never passes it
        lim = min(lim, b[B_KIN] / max(u, 1.0))
        dc = min(max(dc, -lim), lim)
    if on: dc -= b[B_RP] * min(max((u - b[B_RV0]) / 3, 0.0), 1.0) * p                   # roll-rate feedback, faded in over 3 m/s from rv0
    away = lim
    if b[B_KOUT] > 0 and on:                                          # the damper script lets rudder out of the roll go further, all the way at 15 deg of roll
        away = lim + max(0.0, min(.5235988, b[B_KOUT] / max(u, 1.0)) - lim) * min(abs(s[3]) / .2617994, 1.0)
    dc = min(max(dc, -away), lim) if s[3] > 0 else min(max(dc, -lim), away)
    dr = (dc - s[13]) / b[B_LAG]
    out[13] = min(max(dr, -b[B_DRATE]), b[B_DRATE])
    return lk, deck, T


@njit(cache=True, fastmath=True)
def run(s0, t0, t1, dt, tab, rho, beam, c, W, b, I, ctl, lock, every):
    """RK4. lock[6] = 0 freezes that velocity component (used for heave-pitch-only runs). Logs state, accelerations, wetted keel, deck immersion, thrust."""
    n = int((t1 - t0) / dt)
    m = n // every + 1
    log = np.zeros((m, 24))
    s = s0.copy(); t = t0; k = 0
    d1, d2, d3, d4 = np.zeros(14), np.zeros(14), np.zeros(14), np.zeros(14)
    for i in range(n):
        lk, deck, T = deriv(s, t, tab, rho, beam, c, W, b, I, ctl, d1)
        for j in range(6): d1[6 + j] *= lock[j]
        if i % every == 0 and k < m:
            log[k, 0] = t
            log[k, 1:15] = s
            log[k, 15:21] = d1[6:12]
            log[k, 21] = lk; log[k, 22] = deck; log[k, 23] = T
            k += 1
        deriv(s + .5 * dt * d1, t + .5 * dt, tab, rho, beam, c, W, b, I, ctl, d2)
        for j in range(6): d2[6 + j] *= lock[j]
        deriv(s + .5 * dt * d2, t + .5 * dt, tab, rho, beam, c, W, b, I, ctl, d3)
        for j in range(6): d3[6 + j] *= lock[j]
        deriv(s + dt * d3, t + dt, tab, rho, beam, c, W, b, I, ctl, d4)
        for j in range(6): d4[6 + j] *= lock[j]
        s = s + dt / 6 * (d1 + 2 * d2 + 2 * d3 + d4)
        t += dt
        if not np.isfinite(s[2]) or abs(s[3]) > 2.6 or abs(s[4]) > 1.3:
            log[k:, 0] = np.nan
            break
    return log[:k], s, t


NOWAVE = np.zeros((1, 6))
NOWAVE[0, 1] = 1.0
VERT = np.array([1.0, 0, 1, 0, 1, 0])
FREE = np.ones(6)


def ctl(u, heading=0.0, rudder=None, thrust=None, yaw_rate=1.0, ff=0.0, wind=(0.0, 0.0), bias=0.0):
    """Control vector. rudder/thrust fix those actuators; otherwise speed and heading are held."""
    return np.array([u, heading, 1.0 if rudder is not None else 0.0, rudder if rudder is not None else yaw_rate,
                     1.0 if thrust is not None else 0.0, thrust if thrust is not None else ff, wind[0], wind[1], bias])


class Boat:
    """Everything the integrator needs for one loading condition."""

    def __init__(self, hull, mass, cg, inertia, const=S.CONST, **vec):
        self.h, self.m, self.cg = hull, mass, np.asarray(cg, float)
        self.I = np.asarray(inertia, float) if np.ndim(inertia) == 2 else np.diag(inertia).astype(float)
        self.tab = np.ascontiguousarray(hull.table(self.cg))
        self.c = np.array(const, float)
        self.b = boat_vector(mass, **vec)
        self.b[B_YG] = self.cg[1]

    def run(self, s, T, c, W=NOWAVE, dt=.001, lock=VERT, every=5, t0=0.0):
        return run(s, t0, t0 + T, dt, self.tab, self.h.rho, self.h.beam, self.c, np.ascontiguousarray(W), self.b, self.I, c, lock, every)

    def residual(self, z, th, u, W=NOWAVE):
        """Steady vertical force (up +), pitch moment (bow up +) and drag at fixed heave (CG height of the keel datum) and trim."""
        s = np.zeros(14)
        s[2], s[4] = z, th
        s[6], s[8] = u * np.cos(th), u * np.sin(th)
        F, A = np.zeros(6), np.zeros((6, 6))
        lk, deck, fr = S.hull_forces(s, 0.0, self.tab, self.h.rho, self.h.beam, self.c, W, F, A)
        R = S._rot(0.0, th, 0.0)
        E = R @ F[:3]
        return -E[2], F[4], -E[0], lk, fr

    def equilibrium(self, u, th0=.05):
        """Calm-water heave, trim and drag with the thrust line of the boat vector (or towed at the CG)."""
        from scipy.optimize import least_squares
        b = self.b
        W = self.m * G

        def f(x):
            L, M, D, lk, fr = self.residual(x[0], x[1], u)
            if b[B_TOW] > 0:
                return [(L - W) / W, M / (W * .3)]
            a = x[1] + b[B_EPS]
            D += .5 * RHO_AIR * b[B_CDA] * u * u + .5 * self.h.rho * u * u * .012 * (b[B_AR] + b[B_AS])
            f = .5 * self.h.rho * u * u * b[B_AW]
            D += f; M -= b[B_ZP] * f
            q = b[B_FTAB] * .5 * self.h.rho * u * u
            L += q; D += q * (b[B_CTAB] + np.sin(x[1])); M += (self.tab[0, 0] + b[B_XT] * self.h.beam) * q
            T = D / np.cos(a)
            M += T * (b[B_ZP] * np.cos(b[B_EPS]) + b[B_XP] * np.sin(b[B_EPS])) - .5 * RHO_AIR * b[B_CDA] * u * u * b[B_ZA] * -1            # drag above the CG lifts the bow
            return [(L + T * np.sin(a) - W) / W, M / (W * .3)]
        best = None
        bm = self.h.beam
        for z0 in (.05, .15, .3, -.05):                                # keel draft at the CG in beams
            for t0 in (th0, .03, .09):
                r = least_squares(f, [z0 * bm - self.cg[2], t0], bounds=([-2 * bm - self.cg[2], -.05], [bm - self.cg[2], .5]), x_scale=[.1 * bm, .05], xtol=1e-10, ftol=1e-12, gtol=1e-12)
                if best is None or r.cost < best.cost: best = r
                if best.cost < 1e-12: break
            if best.cost < 1e-12: break
        z, th = best.x
        L, M, D, lk, fr = self.residual(z, th, u)
        D += b[B_FTAB] * .5 * self.h.rho * u * u * (b[B_CTAB] + np.sin(th))
        return dict(z=z, trim=np.degrees(th), drag=D + .5 * RHO_AIR * b[B_CDA] * u * u + .5 * self.h.rho * u * u * .012 * (b[B_AR] + b[B_AS]) + .5 * self.h.rho * u * u * b[B_AW], lk=lk, friction=fr, cost=best.cost)

    def start(self, e, u):
        """State vector at an equilibrium."""
        s = np.zeros(14)
        th = np.radians(e['trim'])
        s[2], s[4], s[6], s[8] = e['z'], th, u * np.cos(th), u * np.sin(th)
        s[12] = e['drag'] / np.cos(th + self.b[B_EPS])
        return s

    def growth(self, e, u, dz=8e-4, dth=2e-3):
        """Eigenvalues of heave-pitch motion linearised about equilibrium e. Positive real part = porpoising grows."""
        s0 = self.start(e, u)
        c = ctl(u, 0.0, 0.0, s0[12])

        def acc(z, th, zd, thd):
            s = s0.copy()
            s[2] += z; s[4] += th
            R = S._rot(0.0, s[4], 0.0)
            s[6], s[8] = u * R[0, 0] + zd * R[2, 0], u * R[0, 2] + zd * R[2, 2]
            s[10] = thd
            o = np.zeros(14)
            deriv(s, 0.0, self.tab, self.h.rho, self.h.beam, self.c, NOWAVE, self.b, self.I, c, o)
            # earth vertical acceleration from the body-axis rates
            az = R[2, 0] * (o[6] + s[10] * s[8]) + R[2, 2] * (o[8] - s[10] * s[6])
            return np.array([az, o[10]])
        J = np.zeros((4, 4))
        J[0, 2] = J[1, 3] = 1
        for i, h in enumerate((dz, dth, .01, .02)):
            d = np.zeros(4); d[i] = h
            J[2:, i] = (acc(*d) - acc(*-d)) / (2 * h)
        return np.linalg.eigvals(J)

    def porpoises(self, e, u, T=8.0, kick=.008, dt=.001):
        """Time-domain check: kick of `kick` rad, returns pitch amplitude [deg] over the first and last quarter of the record."""
        s = self.start(e, u)
        s[4] += kick
        log, _, _ = self.run(s, T, ctl(u, 0.0, 0.0, None, ff=s[12]), dt=dt)
        th = np.degrees(log[:, 5])
        n = len(th)
        if n < 10 or np.isnan(log[-1, 0]): return 9.0, 99.0, log
        a = lambda q: (q.max() - q.min()) / 2
        return a(th[:n // 4]), a(th[-n // 4:]), log


def tab_vector(chord, span, deg):
    """Flap terms for the boat vector: lift area 0.046 c s delta [m2, deg] and drag ratio 0.0052 delta (Savitsky & Brown 1976)."""
    return dict(ftab=.046 * chord * span * deg, ctab=.0052 * deg)


def torque_arm(D, v=10.0, thrust=105.0):
    """Propeller torque per newton of thrust [m] at the design point, from the B-series (engineering/navarch/bseries.py)."""
    from navarch import bseries, RHO_BRACKISH as rho
    from scipy.optimize import brentq
    p = D['propulsion']['prop']
    d = p['d_mm'] / 1e3
    kt = lambda j: float(bseries.kt(j, p['p_d'], p['ear'], p['z']))
    j = brentq(lambda j: rho * (v * .95 / (j * d)) ** 2 * d ** 4 * kt(j) - thrust, .2, p['p_d'] * 1.08)
    return d * float(bseries.kq(j, p['p_d'], p['ear'], p['z'])) / kt(j), v * .95 / (j * d)


def strut_fin(L, D):
    """Side-force area, lift slope, x and z of the two canted strut arms between shaft and hull bottom. The bare shaft adds next to nothing at small drift."""
    k = D['components']['strut']
    px, _, pz = np.array(D['layout']['propeller']) / 1e3
    x = px + k['from_prop_mm'] / 1e3
    za = pz + (x - px) * np.tan(np.radians(D['propulsion']['shaft_angle_deg']))
    c, cant = k['chord_mm'] / 1e3, np.radians(k['cant_deg'])
    h = -za / (1 - np.tan(cant) * np.tan(L.BETA))                     # vertical length of an arm down to the shaft axis
    ar = h / np.cos(cant) / c
    return 2 * c * h * np.cos(cant), 2 * np.pi * ar / (ar + 2), x, za + h / 2


def pep_boat(L, D, mp, const=S.CONST, n=61, **over):
    """PEP boat from pep/design.yaml, cad/lines.py and the CAD mass properties mp. Keyword arguments override the boat vector."""
    from navarch import RHO_BRACKISH
    lay, pr = D['layout'], D['propulsion']
    cg = mp['cg']
    px, _, pz = np.array(lay['propeller']) / 1e3
    bl = RD.blade(D)
    fa, fs, fx, fz = strut_fin(L, D)
    v = dict(xp=px - cg[0], zp=cg[2] - pz, eps=np.radians(pr['shaft_angle_deg']), xr=bl['x'] - cg[0], zr=cg[2] - bl['z'],
             ar=bl['area'], cla=bl['slope'], clm=1.05, slip=1.0, vent=0.0, vent_angle=np.radians(15), dp=pr['prop']['d_mm'] / 1e3, cda=.20 * .7, za=.12, kp=mp['mass'] * 2.5,
             tmax=212.0, pwr=1860.0, aw=2.7e-4,                          # propulsion track: thrust available 205 N at 6 m/s, 186 N at 10 m/s; gear drag 14 N at 10 m/s
             rv0=4., xt=.6, khdg=1.5, krate=.9, dmax=np.radians(30), drate=np.radians(360), kq=-torque_arm(D)[0],            # right-hand propeller rolls the hull to port
             xs=fx - cg[0], zs=cg[2] - fz, as_=fa, cls=fs)                    # the strut arms act as a small fin
    v['blade'] = [bl['chord'], bl['wet'], bl['slope'], 1.05, bl['ar'], px - bl['x'], bl['top'], bl['tip'], pz, 0.0, np.radians(15)]
    v.update(over)
    return Boat(S.pep(L, RHO_BRACKISH, n), mp['mass'], cg, mp['inertia'], const, **v)


def set_lines(L, **k):
    """Change the parameters of a loaded cad/lines.py module: loa, beam, deadrise [deg], sheer, depth."""
    if 'loa' in k: L.LOA = k['loa']
    if 'beam' in k: L.BC = k['beam']
    if 'deadrise' in k: L.BETA = np.radians(k['deadrise'])
    if 'sheer' in k: L.BS = k['sheer']
    if 'depth' in k: L.DEPTH = k['depth']
    L.ZC = L.BC / 2 * np.tan(L.BETA)
    return L


def lewandowski(b, beta, tau, Lk, U, KG, rho, phi=1.0, g=G, appendages=()):
    """Roll restoring moment rate of a planing hull [moment/rad, negative = stable], Lewandowski (1998, J. Ship & Ocean Tech.) eq. 19-32.
    appendages: (dF/dalpha, x from CG, z below CG, cant angle [deg]). Returns static, dynamic and appendage parts."""
    B, t = np.radians(beta), np.radians(tau)
    Lc = Lk - b * np.tan(B) / (np.pi * np.tan(t))
    Ds = rho * g * b ** 2 * np.tan(B) / 12 * (2 * Lc + Lk)
    a1s = .624 * (-rho * g * b ** 3 / 48 * (Lk + 3 * Lc) + (KG - b / 3 * np.tan(B)) * Ds)

    def F(be):
        lam = Lk / b - np.tan(be) / (2 * np.pi * np.tan(t))
        return .5 * rho * U ** 2 * b ** 2 * np.sin(2 * t) / (2 * np.cos(be)) * (
            np.pi / 4 * (1 - np.sin(be)) * np.cos(t) * lam / (1 + lam) + 1.33 / 4 * lam * np.cos(t) * np.sin(2 * t) * np.cos(be))
    p = np.radians(phi)
    a1d = (F(B + p) - F(B - p)) * (.8 * np.pi * b / (8 * np.cos(B)) - KG * np.sin(B)) / p
    # an appendage at positive trim meets the flow at -phi sin(tau): its side force below the CG pushes the boat further over
    app = sum(dF * (z * np.cos(np.radians(c)) + 0) * np.sin(t) * np.cos(np.radians(c)) for dF, x, z, c in appendages)
    return a1s, a1d, app
