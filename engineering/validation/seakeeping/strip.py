"""Nonlinear time-domain strip model of a hard-chine planing boat in six degrees of freedom.

Method: Zarnick (1978, DTNSRDC-78/032) low-aspect-ratio strip theory. Each transverse section is a wedge entering the water, with
sectional force D/Dt(ma V) + crossflow drag + buoyancy. Three published extensions:
  * each half section has its own normal velocity and wetted width, so roll, sideslip and yaw couple with heave and pitch
    (the half-wedge idea used by most 4- and 6-DOF planing codes);
  * the lift is reduced towards the transom, where the pressure must fall to atmospheric:
    C(x) = tanh(2.5 x / (a B Cv)), a = 0.34 (Garme 2005), which also lets one set of constants run from rest to 12 m/s;
  * pile-up factor pi/2 - beta (1 - 2/pi) (Keuning 1994) and added mass (1 - 0.407 beta) pi/2 rho c^2, which reproduces the
    similarity-solution wedge entry force (Dobrovol'skaya; Zhao & Faltinsen 1993: 214.0, 42.5, 14.1 rho V^3 t at 10, 20, 30 deg) within 1 %.
Body axes at the CG: x forward, y starboard, z down. Earth axes: X, Y, Z down. Angles phi (starboard down), theta (bow up), psi.
"""
from dataclasses import dataclass, field
import numpy as np
from numba import njit
from navarch import G, NU, RHO_AIR

# index of the tunable physics constants passed to the compiled core
KA, CDC, ATR, ABF, KSIDE, CDS, YCP, FRIC = range(8)
CONST = np.array([1.0, 1.0, 0.34, 1.0, 1.0, 1.0, 0.60, 1.0])          # all from the cited papers, none fitted to our boat


@dataclass
class Hull:
    """Station table. All heights are above the keel at the transom [m]; x from the transom [m]."""
    x: np.ndarray
    zk: np.ndarray
    yc: np.ndarray
    zc: np.ndarray
    ys: np.ndarray
    zs: np.ndarray
    beam: float
    rho: float

    def table(self, cg):
        """Relative to the CG with z down, plus keel slope and panel deadrise."""
        slope = np.gradient(self.zk, self.x)
        return np.c_[self.x - cg[0], cg[2] - self.zk, self.yc, cg[2] - self.zc, self.ys, cg[2] - self.zs, slope, np.arctan2(self.zc - self.zk, self.yc)]


def prismatic(length, beam, beta_deg, depth=None, rho=1000.0, n=81, bow=0.0):
    """Constant-section hull; `bow` lifts the keel and chine over the forward fraction so waves do not meet a square end."""
    x = np.linspace(0, length, n)
    o = np.ones(n)
    f = np.clip((x / length - (1 - bow)) / max(bow, 1e-9), 0, 1) if bow else 0 * x
    zc = beam / 2 * np.tan(np.radians(beta_deg))
    d = depth or .5 * beam + zc
    rise = (d - zc) * f ** 2
    yc = beam / 2 * np.sqrt(np.clip(1 - .96 * f ** 2, 0, 1))
    return Hull(x, rise, yc, rise + yc * np.tan(np.radians(beta_deg)), yc, d * o + 1e-3, beam, rho)


def pep(L, rho, n=81):
    """Hull table from pep/cad/lines.py."""
    k, c, s = L.curves(401)
    x = np.linspace(0, L.LOA - .012, n)
    at = lambda q, j: np.interp(x, q[:, 0], q[:, j])
    return Hull(x, at(k, 2), np.maximum(at(c, 1), 2e-3), at(c, 2), np.maximum(at(s, 1), 3e-3), at(s, 2), L.BC, rho)


@njit(cache=True, fastmath=True)
def _clip_area(py, pz, d):
    """Area and centroid of polygon (py,pz) where the depth d (linear over the plane, given at the vertices) is positive."""
    n = len(py)
    A = cy = cz = 0.0
    y0 = z0 = yl = zl = 0.0
    cnt = 0
    for i in range(n):
        j = (i + 1) % n
        di, dj = d[i], d[j]
        for k in range(2):
            if k == 0:
                if di <= 0: continue
                y, z = py[i], pz[i]
            else:
                if (di > 0) == (dj > 0): continue
                t = di / (di - dj)
                y, z = py[i] + t * (py[j] - py[i]), pz[i] + t * (pz[j] - pz[i])
            if cnt == 0:
                y0, z0 = y, z
            elif cnt > 1:
                a = .5 * ((yl - y0) * (z - z0) - (y - y0) * (zl - z0))
                A += a; cy += a * (y0 + yl + y) / 3; cz += a * (z0 + zl + z) / 3
            yl, zl = y, z
            cnt += 1
    if abs(A) < 1e-12:
        return 0.0, 0.0, 0.0
    return abs(A), cy / A, cz / A


@njit(cache=True, fastmath=True)
def _waves(X0, Y0, dX, dY, t, W, n):
    """Deep-water waves at n equally spaced points along the keel line. W rows: amplitude, omega, k, cos(dir), sin(dir), phase.
    Columns: eta (up), eta_x, eta_y, eta_t, orbital velocity at the surface (X, Y, Z down), rate of the Z velocity and its X, Y gradients.
    Phases advance along the hull by complex rotation, which is about ten times faster than calling sin and cos per station."""
    o = np.zeros((n, 10))
    for i in range(W.shape[0]):
        a, om, k, c, s = W[i, 0], W[i, 1], W[i, 2], W[i, 3], W[i, 4]
        if a == 0: continue
        q = k * (X0 * c + Y0 * s) - om * t + W[i, 5]
        dq = k * (dX * c + dY * s)
        C, S, Cd, Sd = np.cos(q), np.sin(q), np.cos(dq), np.sin(dq)
        ak, ao = a * k, a * om
        for j in range(n):
            o[j, 0] += a * C; o[j, 1] -= ak * c * S; o[j, 2] -= ak * s * S; o[j, 3] += ao * S
            o[j, 4] += ao * C * c; o[j, 5] += ao * C * s; o[j, 6] -= ao * S            # d(eta)/dt is up, so the Z-down velocity is negative
            o[j, 7] += ao * om * C; o[j, 8] -= ao * k * c * C; o[j, 9] -= ao * k * s * C
            C, S = C * Cd - S * Sd, S * Cd + C * Sd
    return o


@njit(cache=True, fastmath=True)
def _rot(phi, th, psi):
    cf, sf, ct, st, cp, sp = np.cos(phi), np.sin(phi), np.cos(th), np.sin(th), np.cos(psi), np.sin(psi)
    R = np.empty((3, 3))
    R[0, 0] = ct * cp; R[0, 1] = sf * st * cp - cf * sp; R[0, 2] = cf * st * cp + sf * sp
    R[1, 0] = ct * sp; R[1, 1] = sf * st * sp + cf * cp; R[1, 2] = cf * st * sp - sf * cp
    R[2, 0] = -st; R[2, 1] = sf * ct; R[2, 2] = cf * ct
    return R


@njit(cache=True, fastmath=True)
def hull_forces(s, t, tab, rho, beam, c, W, F, A):
    """Adds hydrodynamic and hydrostatic loads (body axes, about the CG) to F[6] and added mass to A[6,6].
    s = [X, Y, Z, phi, theta, psi, u, v, w, p, q, r]. Returns wetted keel length, deck-edge immersion (max) and friction drag."""
    R = _rot(s[3], s[4], s[5])
    u, v, w, p, q, r = s[6], s[7], s[8], s[9], s[10], s[11]
    n = tab.shape[0]
    U0 = max(abs(u), .05)
    Cv = U0 / np.sqrt(G * beam)
    ltr = max(c[ATR] * beam * Cv, 1e-3) / 2.5
    vent = min(max(Cv - 1.0, 0.0), 1.0)                               # trailing side ventilates and stays dry at speed
    x0 = tab[0, 0]
    py, pz, d = np.empty(5), np.empty(5), np.empty(5)
    wv_ = _waves(s[0] + R[0, 0] * x0 + R[0, 2] * tab[0, 1], s[1] + R[1, 0] * x0 + R[1, 2] * tab[0, 1], R[0, 0] * (tab[1, 0] - x0), R[1, 0] * (tab[1, 0] - x0), t, W, n)
    prev = np.zeros((4, 1))                                           # ma*V of the previous station: bottom stbd/port, side stbd/port
    g = np.zeros((4, 6)); gp = np.zeros((4, 6))
    Up = 0.0
    lk = 0.0; deck = -9.0; fric = 0.0
    # transom draft for the wet-transom factor and friction Reynolds number
    P0 = s[2] + R[2, 0] * tab[0, 0] + R[2, 2] * tab[0, 1]
    dT = max(P0, .02)
    dry = min(1.0, (U0 / np.sqrt(G * dT) / 2.5) ** 2)
    re = max(U0 * 2.0 * beam / NU, 2e4)
    cf = .075 / (np.log10(re) - 2) ** 2 + .0004
    for i in range(n):
        x, zk, yc, zc, ys, zs, sl, be = tab[i, 0], tab[i, 1], tab[i, 2], tab[i, 3], tab[i, 4], tab[i, 5], tab[i, 6], tab[i, 7]
        dx = (tab[min(i + 1, n - 1), 0] - tab[max(i - 1, 0), 0]) / 2
        Ct = np.tanh((x - x0) / ltr) if c[ATR] > 0 else 1.0
        Z = s[2] + R[2, 0] * x + R[2, 2] * zk
        e, ex, ey, et, wu, wv, ww, wwt, wwx, wwy = (wv_[i, 0], wv_[i, 1], wv_[i, 2], wv_[i, 3], wv_[i, 4], wv_[i, 5], wv_[i, 6], wv_[i, 7], wv_[i, 8], wv_[i, 9])
        # depth is linear in the section plane, including the transverse wave slope
        gy = R[2, 1] + ex * R[0, 1] + ey * R[1, 1]
        gz = R[2, 2] + ex * R[0, 2] + ey * R[1, 2]
        gn = np.sqrt(gy * gy + gz * gz)
        dk = Z + e
        py[0] = 0; pz[0] = zk; py[1] = yc; pz[1] = zc; py[2] = ys; pz[2] = zs; py[3] = -ys; pz[3] = zs; py[4] = -yc; pz[4] = zc
        for j in range(5): d[j] = dk + gy * py[j] + gz * (pz[j] - zk)
        deck = max(deck, max(d[2], d[3]))
        # relative velocity at the keel in body axes
        rwu = R[0, 0] * wu + R[1, 0] * wv + R[2, 0] * ww
        rwv = R[0, 1] * wu + R[1, 1] * wv + R[2, 1] * ww
        rww = R[0, 2] * wu + R[1, 2] * wv + R[2, 2] * ww
        Ur = u + q * zk - rwu
        # earth velocity of the keel point, for the rate of immersion and the encounter rate of the wave velocity
        bu, bv, bw = u + q * zk, v + r * x - p * zk, w - q * x
        VX = R[0, 0] * bu + R[0, 1] * bv + R[0, 2] * bw
        VY = R[1, 0] * bu + R[1, 1] * bv + R[1, 2] * bw
        VZ = R[2, 0] * bu + R[2, 1] * bv + R[2, 2] * bw
        hdot = (VZ + et + ex * VX + ey * VY) / gn
        aw = R[2, 2] * (wwt + wwx * VX + wwy * VY)                    # rate of the vertical orbital velocity seen by the station
        sig = np.arctan2(gy, gz)
        area, cy, cz = _clip_area(py, pz, d)
        if area > 0:
            f = rho * G * area * Ct * dx * c[ABF]
            fx = f * -R[2, 0] * (1 - dry)
            fy, fz = -f * R[2, 1], -f * R[2, 2]
            F[0] += fx; F[1] += fy; F[2] += fz
            F[3] += cy * fz - cz * fy; F[4] += cz * fx - x * fz; F[5] += x * fy - cy * fx
        if dk > 0: lk += dx
        for j in range(2):                                            # bottom panels
            sd = 1.0 if j == 0 else -1.0
            tb = np.tan(be)
            bx = max(be - sd * sig, .06)
            if bx > 1.4: bx = 1.4
            kap = np.cos(be) / np.cos(bx)
            h = max(dk, d[1] if j == 0 else d[4]) / gn if be - sd * sig < .06 else dk / gn
            m = V = 0.0
            chine_dry = False
            if h > 0:
                cm = yc / np.cos(be) * np.cos(bx)
                cpu = np.pi / 2 - bx * (1 - 2 / np.pi)
                cw = cpu * h / np.tan(bx)
                chine_dry = cw < cm
                cw = min(cw, cm)
                ym = c[YCP] * cw / np.cos(bx) * np.cos(be)
                zm = zk - ym * tb
                wr = w - q * x + p * sd * ym - rww
                vr = v + r * x - p * zm - rwv
                V = kap * (wr + Ur * sl + sd * vr * tb)
                m = c[KA] * (1 - .407 * bx) * np.pi / 4 * rho * cw * cw        # deadrise factor: see module notes
                g[j, 0] = -kap * sl; g[j, 1] = -kap * sd * tb; g[j, 2] = -kap
                g[j, 3] = -kap * (sd * ym - sd * tb * zm); g[j, 4] = kap * (x - zm * sl); g[j, 5] = -kap * (sd * tb * x - sd * ym * sl)
                f = .5 * c[CDC] * np.cos(bx) * rho * cw * V * abs(V)
                if chine_dry and V > 0:
                    f += V * 2 * m / cw * cpu * hdot / np.tan(bx)
                f -= m * kap * aw
                f *= Ct * dx
                for a in range(6):
                    F[a] += f * g[j, a]
                    for b in range(6): A[a, b] += m * Ct * dx * g[j, a] * g[j, b]
                sw = cw / np.cos(bx) * dx                             # friction
                f = .5 * rho * cf * c[FRIC] * sw * Ur * abs(Ur)
                fric += f
                F[0] -= f; F[4] -= f * zm; F[5] += f * sd * ym
            else:
                for a in range(6): g[j, a] = gp[j, a]
            mv = m * V
            if i > 0:                                                 # momentum flux -U d(ma V)/dx on the interval behind this station
                xm = .5 * (x + tab[i - 1, 0])
                cm_ = np.tanh((xm - x0) / ltr) if c[ATR] > 0 else 1.0
                f = -.5 * (Ur + Up) * (mv - prev[j, 0]) * cm_
                for a in range(6): F[a] += f * .5 * (g[j, a] + gp[j, a])
            prev[j, 0] = mv
            for a in range(6): gp[j, a] = g[j, a]
        for j in range(2):                                            # topsides above the chine
            sd = 1.0 if j == 0 else -1.0
            dc = (d[1] if j == 0 else d[4]) / gn
            m = V = 0.0
            J = 2 + j
            if dc > 0 and c[KSIDE] > 0:
                dc = min(dc, zc - zs)
                zm = zc - .5 * dc
                tg = (ys - yc) / max(zc - zs, 1e-3)
                V = sd * (v + r * x - p * zm - rwv)
                dw = yc * np.tan(be)
                m = c[KSIDE] * rho * np.pi / 4 * ((dc + dw) ** 2 - dw ** 2)
                if V < 0: m *= 1 - vent
                ym = yc + .5 * dc * tg
                g[J, 0] = 0.0; g[J, 1] = -sd; g[J, 2] = -tg * .5
                g[J, 3] = -(sd * ym * tg * .5 - sd * zm); g[J, 4] = x * tg * .5; g[J, 5] = -sd * x
                f = c[KSIDE] * .25 * c[CDS] * rho * dc * V * abs(V) * (1.0 if V > 0 else 1 - vent) * Ct * dx
                for a in range(6): F[a] += f * g[J, a]
                gl = np.array([0.0, -sd, 0.0, sd * zm, 0.0, -sd * x])
                for a in range(6):
                    for b in range(6): A[a, b] += m * Ct * dx * gl[a] * gl[b]
                f = .5 * rho * cf * dc * dx * Ur * abs(Ur) * (1 - .8 * vent if V <= 0 else 1.0)
                fric += f
                F[0] -= f; F[4] -= f * zm; F[5] += f * sd * ym
            else:
                for a in range(6): g[J, a] = gp[J, a]
            mv = m * V
            if i > 0:
                xm = .5 * (x + tab[i - 1, 0])
                cm_ = np.tanh((xm - x0) / ltr) if c[ATR] > 0 else 1.0
                f = -.5 * (Ur + Up) * (mv - prev[J, 0]) * cm_
                for a in range(6): F[a] += f * .5 * (g[J, a] + gp[J, a])
            prev[J, 0] = mv
            for a in range(6): gp[J, a] = g[J, a]
        Up = Ur
    return lk, deck, fric
