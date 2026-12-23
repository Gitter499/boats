"""Vortex-lattice lifting-surface propeller code (independent of the B-series regression).

Method: blade mean surface carries a lattice with Lan (1974) cosine chordwise spacing, so leading-edge suction is captured;
the trailing vortices are constant-pitch helices aligned with the hydrodynamic pitch angle (Lerbs moderately loaded wake), and the
pitch is iterated with the load. The hub is an image system in the hub cylinder, with the hub-vortex drag of Wang (1985).
Forces come from the Kutta-Joukowski theorem on every bound and chordwise segment. Section drag comes from XFOIL (or a
turbulent flat-plate form-factor formula), applied strip by strip at the induced inflow speed.
Lengths are in units of propeller radius inside the solver.
"""
import numpy as np
from numba import njit


# ------------------------------------------------------------------ blade definitions
class Blade:
    """r (r/R), c (c/D), pitch (P/D at each r), t (t/D), camber line function yc(s, r)/c, thickness form, skew [rad], rake (x/D)."""

    def __init__(self, r, c, p, t, f, z, hub, mean='a08', skew=None, rake=None, camline=None, name='', tform='naca66'):
        self.r, self.c, self.p, self.t, self.f = (np.asarray(a, float) for a in (r, c, p, t, f))
        self.z, self.hub, self.mean, self.name, self.tform = z, hub, mean, name, tform
        self.skew = np.zeros_like(self.r) if skew is None else np.asarray(skew, float)
        self.rake = np.zeros_like(self.r) if rake is None else np.asarray(rake, float)
        self.camline = camline

    def at(self, a, r): return np.interp(r, self.r, a)

    def chord(self, r):
        """c/D with a square-root tip closure outside the last tabulated finite chord."""
        c = np.interp(r, self.r, self.c)
        if self.c[-1] < 1e-3:
            ra, ca = self.r[-2], self.c[-2]
            k = r > ra
            c = np.where(k, ca * np.sqrt(np.clip((1 - r) / (1 - ra), 0, 1)), c)
        return np.maximum(c, 1e-3)

    def camber(self, s, r):
        """Mean line height/c at chord fraction s (0 = leading edge)."""
        if self.camline is not None: return self.camline(s, r)
        f = self.at(self.f, r)
        return f * (4 * s * (1 - s) if self.mean == 'parabolic' else mean_a08(s))


def _a08_raw(s):
    """NACA a = 0.8 mean line for unit design lift (Abbott & von Doenhoff eq. 4.26)."""
    a = 0.8
    s = np.clip(np.asarray(s, float), 1e-9, 1 - 1e-9)
    g = -1 / (1 - a) * (a ** 2 * (.5 * np.log(a) - .25) + .25)
    h = 1 / (1 - a) * (.5 * (1 - a) ** 2 * np.log(1 - a) - .25 * (1 - a) ** 2) + g
    d = a - s
    return 1 / (2 * np.pi * (a + 1)) * (1 / (1 - a) * (.5 * d ** 2 * np.log(np.abs(d) + 1e-12) - .5 * (1 - s) ** 2 * np.log(1 - s)
                                                       + .25 * (1 - s) ** 2 - .25 * d ** 2) - s * np.log(s) + g - h * s)


_A08MAX = float(np.max(_a08_raw(np.linspace(0, 1, 2001))))


def mean_a08(s): return _a08_raw(s) / _A08MAX


# B-series geometry: chord, thickness (Kuiper 1992 / Oosterveld & van Oossanen 1975) and the V1, V2 face/back ordinates
_BR = np.array([.2, .3, .4, .5, .6, .7, .8, .9, 1.0])
_K3 = np.array([1.633, 1.832, 2.000, 2.120, 2.186, 2.168, 2.127, 1.657, 0.0])
_K4 = np.array([1.662, 1.882, 2.050, 2.152, 2.187, 2.144, 1.970, 1.582, 0.0])
_A3 = np.array([.616, .611, .599, .583, .558, .526, .481, .400, 0.0]); _A4 = np.array([.617, .613, .601, .586, .561, .524, .463, .351, 0.0])
_B3 = np.array([.350, .350, .350, .355, .389, .442, .478, .500, .5]); _B4 = np.array([.350, .350, .351, .355, .389, .443, .479, .500, .5])
_TA = np.array([.0526, .0464, .0402, .0340, .0278, .0216, .0154, .0092, .0030]); _TB = np.array([.0040, .0035, .0030, .0025, .0020, .0015, .0010, .0005, 0])
_VR = np.array([.2, .25, .3, .4, .5, .6, .7, .8, .85, .9, 1.0])
_PT = np.array([-1, -.95, -.9, -.8, -.7, -.6, -.5, -.4, -.2, 0])
_PL = np.array([0, .2, .4, .5, .6, .7, .8, .85, .9, .95, 1.0])
_V1T = np.array([[.2826, .2630, .2400, .1967, .1570, .1207, .0880, .0592, .0172, 0], [.2598, .2372, .2115, .1651, .1246, .0899, .0579, .0350, .0084, 0],
                 [.2306, .2040, .1790, .1333, .0943, .0623, .0376, .0202, .0033, 0], [.1467, .1200, .0972, .0630, .0395, .0214, .0116, .0044, 0, 0],
                 [.0522, .0420, .0330, .0190, .0100, .0040, .0012, 0, 0, 0]] + [[0] * 10] * 6)
_V1L = np.array([[0, .0049, .0304, .0520, .0804, .1180, .1685, .2000, .2353, .2821, .3560], [0, .0031, .0224, .0417, .0669, .1008, .1465, .1747, .2068, .2513, .3256],
                 [0, .0027, .0148, .0300, .0503, .0790, .1191, .1445, .1760, .2186, .2923], [0, 0, .0033, .0090, .0189, .0357, .0637, .0833, .1088, .1467, .2181],
                 [0, 0, 0, .0008, .0034, .0085, .0211, .0328, .0500, .0778, .1278], [0, 0, 0, 0, 0, 0, .0006, .0022, .0067, .0169, .0382]] + [[0] * 11] * 5)
_V2T = np.array([[0, .0640, .1455, .3060, .4535, .5842, .6995, .7984, .9446, 1], [0, .0725, .1567, .3228, .4740, .6050, .7184, .8139, .9519, 1],
                 [0, .0800, .1670, .3360, .4885, .6195, .7335, .8265, .9583, 1], [0, .0905, .1810, .3500, .5040, .6353, .7525, .8415, .9645, 1],
                 [0, .0950, .1865, .3569, .5140, .6439, .7580, .8456, .9639, 1], [0, .0965, .1885, .3585, .5110, .6415, .7530, .8426, .9613, 1]]
                + [[0, .0975, .19, .36, .51, .64, .75, .84, .96, 1]] * 5)
_V2L = np.array([[1, .9750, .8875, .8170, .7277, .6190, .4777, .3905, .2840, .1560, 0], [1, .9751, .8899, .8259, .7415, .6359, .4982, .4108, .3042, .1758, 0],
                 [1, .9750, .8920, .8315, .7520, .6505, .5130, .4265, .3197, .1890, 0], [1, .9725, .8933, .8345, .7593, .6590, .5220, .4335, .3235, .1935, 0],
                 [1, .9710, .8880, .8275, .7478, .6430, .5039, .4135, .3056, .1750, 0], [1, .9690, .8790, .8090, .7200, .6060, .4620, .3775, .2720, .1485, 0],
                 [1, .9675, .8660, .7850, .6840, .5615, .4140, .3300, .2337, .1240, 0], [1, .9635, .8520, .7635, .6545, .5265, .3765, .2925, .2028, .1050, 0],
                 [1, .9615, .8450, .7550, .6455, .5160, .3660, .2830, .1950, .1000, 0]] + [[1, .96, .84, .75, .64, .51, .36, .2775, .19, .0975, 0]] * 2)


def bseries_section(s, r, z, c, t, t_edge=0.0):
    """Face and back ordinates (same units as t) above the pitch line. s: chord fraction from the leading edge."""
    b = np.interp(r, _BR, _B3 if z == 3 else _B4)
    s = np.asarray(s, float)
    p = np.where(s <= b, 1 - s / b, -(s - b) / (1 - b))
    def look(tab, grid):
        rows = np.array([np.interp(r, _VR, tab[:, k]) for k in range(tab.shape[1])])
        return np.interp(p, grid, rows)
    v1 = np.where(p >= 0, look(_V1L, _PL), look(_V1T, _PT)); v2 = np.where(p >= 0, look(_V2L, _PL), look(_V2T, _PT))
    face = v1 * (t - t_edge); back = (v1 + v2) * (t - t_edge) + t_edge
    return face, back


def bseries_blade(pd, ear, z, hub=None):
    hub = (.18 if z == 3 else .167) if hub is None else hub
    r = _BR
    c = (_K3 if z == 3 else _K4) * ear / z
    t = _TA - _TB * z
    skew = np.where(c > 0, 0, 0.)
    a, b = (_A3, _B3) if z == 3 else (_A4, _B4)
    # generator line sits a_r from the leading edge; distance from the generator line to mid-chord gives the skew
    off = (np.where(c > 0, .5 - a, 0)) * c                     # + = mid-chord aft of generator
    off[-1] = off[-2] + (off[-2] - off[-3])
    ph = np.arctan(pd / (np.pi * r))
    skew = off * np.cos(ph) / (r / 2)
    rake = off * np.sin(ph) + r / 2 * np.tan(np.radians(15))
    if z == 4: pit = pd * np.interp(r, [.2, .3, .4, .5], [.8, .8875, .95, .9925]) * np.where(r > .5, 1 / .9925, 1)
    else: pit = pd * np.ones_like(r)
    def cam(s, rr):
        s = np.atleast_1d(s)
        rr = min(max(float(rr), .2), .985)
        cc = np.interp(rr, r, c); tt = np.interp(rr, r, t)
        fa, ba = bseries_section(s, rr, z, cc, tt)
        return (fa + ba) / 2 / np.interp(min(rr, .9), r, c) * (1 if rr <= .9 else np.interp(min(rr, .9), r, c) / max(cc, .3 * np.interp(.9, r, c)))
    return Blade(r, c, pit, t, .5 * t / np.maximum(c, 1e-3), z, hub, skew=skew, rake=rake, camline=cam, name=f'B{z}-{ear*100:.0f} P/D {pd}', tform='bseries')


def dtmb4119():
    """Geometry: METU thesis table 2.2 / arXiv 2104.13363 table 2 (both reproduce Jessup 1989)."""
    r = [.2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0]
    return Blade(r, [.32, .3625, .4048, .4392, .4610, .4622, .4347, .3613, .2775, 0], [1.105, 1.102, 1.098, 1.093, 1.088, 1.084, 1.081, 1.079, 1.077, 1.075],
                 np.array([.2055, .1553, .118, .09016, .0696, .05418, .04206, .03321, .03228, .0316]) * np.array([.32, .3625, .4048, .4392, .4610, .4622, .4347, .3613, .2775, 0]),
                 [.01429, .02318, .02303, .02182, .02072, .02003, .01967, .01817, .01631, .01175], 3, .2, name='DTMB 4119')


# ------------------------------------------------------------------ Biot-Savart kernels
@njit(cache=True, fastmath=True)
def _seg(px, py, pz, ax, ay, az, bx, by, bz, eps2):
    r1x, r1y, r1z = px - ax, py - ay, pz - az
    r2x, r2y, r2z = px - bx, py - by, pz - bz
    cx = r1y * r2z - r1z * r2y; cy = r1z * r2x - r1x * r2z; cz = r1x * r2y - r1y * r2x
    c2 = cx * cx + cy * cy + cz * cz
    n1 = np.sqrt(r1x * r1x + r1y * r1y + r1z * r1z); n2 = np.sqrt(r2x * r2x + r2y * r2y + r2z * r2z)
    lx, ly, lz = bx - ax, by - ay, bz - az
    l2 = lx * lx + ly * ly + lz * lz
    if c2 < 1e-16 or n1 < 1e-9 or n2 < 1e-9: return 0.0, 0.0, 0.0
    d = (lx * r1x + ly * r1y + lz * r1z) / n1 - (lx * r2x + ly * r2y + lz * r2z) / n2
    k = d / (12.566370614359172 * (c2 + eps2 * l2))
    return k * cx, k * cy, k * cz


@njit(cache=True, fastmath=True)
def _influence(P, VX, WK, Z, rh, eps2):
    """P (Np,3); VX (Ne, N+1, 3) lattice nodes on edges, last chordwise node = trailing edge; WK (Ne, Nw+1, 3) wake nodes from the TE.
    Returns A (Np, M, N, 3): velocity of a unit horseshoe with bound segment (m, j). Images in the hub cylinder if rh > 0."""
    Np = P.shape[0]; Ne = VX.shape[0]; M = Ne - 1; N = VX.shape[1] - 1; Nw = WK.shape[1] - 1
    A = np.zeros((Np, M, N, 3))
    leg = np.zeros((Ne, N, 3)); bnd = np.zeros((M, N, 3))
    nim = 2 if rh > 0 else 1
    for ip in range(Np):
        leg[:] = 0.0; bnd[:] = 0.0
        for kb in range(Z):
            a = 6.283185307179586 * kb / Z
            ca, sa = np.cos(a), np.sin(a)
            # rotate the field point instead of the blade
            x = P[ip, 0]; y = ca * P[ip, 1] + sa * P[ip, 2]; z = -sa * P[ip, 1] + ca * P[ip, 2]
            for im in range(nim):
                sg = 1.0 if im == 0 else -1.0
                for e in range(Ne):
                    ux = uy = uz = 0.0
                    # wake
                    for w in range(Nw):
                        ax, ay, az = WK[e, w, 0], WK[e, w, 1], WK[e, w, 2]; bx, by, bz = WK[e, w + 1, 0], WK[e, w + 1, 1], WK[e, w + 1, 2]
                        if im:
                            s1 = rh * rh / (ay * ay + az * az); s2 = rh * rh / (by * by + bz * bz)
                            ay *= s1; az *= s1; by *= s2; bz *= s2
                        q = _seg(x, y, z, ax, ay, az, bx, by, bz, eps2)
                        ux += q[0]; uy += q[1]; uz += q[2]
                    for j in range(N - 1, -1, -1):
                        ax, ay, az = VX[e, j, 0], VX[e, j, 1], VX[e, j, 2]; bx, by, bz = VX[e, j + 1, 0], VX[e, j + 1, 1], VX[e, j + 1, 2]
                        if im:
                            s1 = rh * rh / (ay * ay + az * az); s2 = rh * rh / (by * by + bz * bz)
                            ay *= s1; az *= s1; by *= s2; bz *= s2
                        q = _seg(x, y, z, ax, ay, az, bx, by, bz, eps2)
                        ux += q[0]; uy += q[1]; uz += q[2]
                        # rotate velocity back
                        leg[e, j, 0] += sg * ux; leg[e, j, 1] += sg * (ca * uy - sa * uz); leg[e, j, 2] += sg * (sa * uy + ca * uz)
                for m in range(M):
                    for j in range(N):
                        ax, ay, az = VX[m, j, 0], VX[m, j, 1], VX[m, j, 2]; bx, by, bz = VX[m + 1, j, 0], VX[m + 1, j, 1], VX[m + 1, j, 2]
                        if im:
                            s1 = rh * rh / (ay * ay + az * az); s2 = rh * rh / (by * by + bz * bz)
                            ay *= s1; az *= s1; by *= s2; bz *= s2
                        q = _seg(x, y, z, ax, ay, az, bx, by, bz, eps2)
                        bnd[m, j, 0] += sg * q[0]; bnd[m, j, 1] += sg * (ca * q[1] - sa * q[2]); bnd[m, j, 2] += sg * (sa * q[1] + ca * q[2])
        for m in range(M):
            for j in range(N):
                for k in range(3):
                    A[ip, m, j, k] = bnd[m, j, k] + leg[m + 1, j, k] - leg[m, j, k]
    return A


@njit(cache=True, fastmath=True)
def _sources(P, X0, S, Z, rh, core2):
    """Velocity at P from constant line sources (thickness) on the spanwise lattice segments. X0 (Ne, Ns, 3), S (M, Ns) strength per length."""
    M, Ns = S.shape
    V = np.zeros((P.shape[0], 3))
    for ip in range(P.shape[0]):
        for kb in range(Z):
            a = 6.283185307179586 * kb / Z
            ca, sa = np.cos(a), np.sin(a)
            x = P[ip, 0]; y = ca * P[ip, 1] + sa * P[ip, 2]; z = -sa * P[ip, 1] + ca * P[ip, 2]
            for im in range(2 if rh > 0 else 1):
                for m in range(M):
                    for j in range(Ns):
                        ax, ay, az = X0[m, j, 0], X0[m, j, 1], X0[m, j, 2]; bx, by, bz = X0[m + 1, j, 0], X0[m + 1, j, 1], X0[m + 1, j, 2]
                        q0 = S[m, j]
                        if im:
                            s1 = rh * rh / (ay * ay + az * az); s2 = rh * rh / (by * by + bz * bz)
                            L0 = np.sqrt((bx - ax) ** 2 + (by - ay) ** 2 + (bz - az) ** 2)
                            ay *= s1; az *= s1; by *= s2; bz *= s2
                            q0 *= L0 / np.sqrt((bx - ax) ** 2 + (by - ay) ** 2 + (bz - az) ** 2)      # same total outflow
                        ex, ey, ez = bx - ax, by - ay, bz - az
                        L = np.sqrt(ex * ex + ey * ey + ez * ez); ex /= L; ey /= L; ez /= L
                        r1x, r1y, r1z = x - ax, y - ay, z - az
                        s1_ = r1x * ex + r1y * ey + r1z * ez; s2_ = s1_ - L
                        hx, hy, hz = r1x - s1_ * ex, r1y - s1_ * ey, r1z - s1_ * ez
                        h2 = hx * hx + hy * hy + hz * hz + core2
                        n1 = np.sqrt(h2 + s1_ * s1_); n2 = np.sqrt(h2 + s2_ * s2_)
                        k = q0 / 12.566370614359172
                        f = k * (s1_ / n1 - s2_ / n2) / h2; g = k * (1 / n2 - 1 / n1)
                        u, v, w = f * hx + g * ex, f * hy + g * ey, f * hz + g * ez
                        V[ip, 0] += u; V[ip, 1] += ca * v - sa * w; V[ip, 2] += sa * v + ca * w
    return V


_TX = np.array([0, .005, .0125, .025, .05, .1, .15, .2, .25, .3, .35, .4, .45, .5, .55, .6, .65, .7, .75, .8, .85, .9, .95, 1.0])
_TH = 2 * np.array([0, .0665, .1044, .1466, .2066, .2907, .3521, .4, .4363, .4637, .4832, .4952, .5, .4962, .4846, .4653, .4383, .4035,
                    .3612, .3110, .2532, .1877, .1143, .0333])


# ------------------------------------------------------------------ solver
class VLM:
    def __init__(self, blade, M=16, N=9, turns=5.0, per_turn=40, hub_image=True, eps=1e-4, thickness=True):
        self.thickness = thickness
        self.b, self.M, self.N, self.turns, self.pt, self.hub_image, self.eps = blade, M, N, turns, per_turn, hub_image, eps
        rh = blade.hub
        m = np.arange(1, M + 2)
        self.re = rh + (1 - rh) * (4 * m - 3) / (4 * M + 2) if not hub_image else rh + (1 - rh) * (m - 1) / (M + .25)
        self.rc = .5 * (self.re[1:] + self.re[:-1])
        j = np.arange(1, N + 1)
        self.sv = .5 * (1 - np.cos((2 * j - 1) * np.pi / (2 * N))); self.sc = .5 * (1 - np.cos(j * np.pi / N))
        self.nodes = np.array([self._surf(np.r_[self.sv, 1.0], r) for r in self.re])           # (Ne, N+1, 3)
        # control points and normals come from the same straight-edged panels as the vortices, so a strongly tapered tip cannot put a
        # control point next to a vortex line
        d = 1e-4; mean = lambda q: .5 * (q[1:] + q[:-1])
        ec = np.array([self._surf(self.sc, r) for r in self.re]); self.cp = mean(ec)              # (M, N, 3)
        ds = mean(np.array([self._surf(np.minimum(self.sc + d, 1), r) - self._surf(self.sc - d, r) for r in self.re])); dr = np.diff(ec, axis=0)
        n = np.cross(dr, ds); n /= np.linalg.norm(n, axis=2, keepdims=True)
        self.n = np.where(n[..., :1] > 0, -n, n)                                                # suction side, points upstream
        self.mid = .5 * (self.nodes[1:, :-1] + self.nodes[:-1, :-1]); self.dl = self.nodes[1:, :-1] - self.nodes[:-1, :-1]
        self.cmid = .5 * (self.nodes[:, 1:] + self.nodes[:, :-1]); self.cdl = self.nodes[:, 1:] - self.nodes[:, :-1]
        self.chord = blade.chord(self.re[1:]) + blade.chord(self.re[:-1])                        # mean of the edges, in R
        # thickness line sources sit on the bound-vortex lines; strength = speed x thickness change between control points
        e = np.r_[0, self.sc]; e[-1] = 1.0
        self.dtk = np.diff(np.interp(e, _TX, _TH)) * (blade.at(blade.t, self.rc) * 2)[:, None]

    def _surf(self, s, r):
        """Mean surface: x downstream, blade reference along +y, relative flow goes to +theta."""
        b = self.b
        c = float(b.chord(np.array([r]))[0]) * 2
        P = float(b.at(b.p, r)) * 2
        ph = np.arctan(P / (2 * np.pi * r))
        yc = np.asarray(b.camber(s, r)) * c
        xc = (np.asarray(s) - .5) * c
        x = float(b.at(b.rake, r)) * 2 + xc * np.sin(ph) - yc * np.cos(ph)
        th = float(b.at(b.skew, r)) + (xc * np.cos(ph) + yc * np.sin(ph)) / r
        return np.c_[x, r * np.cos(th), r * np.sin(th)]

    def _wake(self, tanb):
        """Helical wake nodes from the trailing edge; tanb: tan(beta_i) at each edge."""
        n1 = int(self.turns * self.pt)
        dth = np.r_[np.full(n1, 2 * np.pi / self.pt), np.full(30, 4 * np.pi / self.pt), np.full(20, 10 * np.pi / self.pt)]
        th = np.r_[0, np.cumsum(dth)]
        te = self.nodes[:, -1]
        th0 = np.arctan2(te[:, 2], te[:, 1])
        out = np.empty((len(self.re), len(th), 3))
        for e, r in enumerate(self.re):
            rr = np.hypot(te[e, 1], te[e, 2])
            out[e, :, 0] = te[e, 0] + th * r * tanb[e]
            out[e, :, 1] = rr * np.cos(th0[e] + th); out[e, :, 2] = rr * np.sin(th0[e] + th)
        return out

    def inflow(self, X, J, cross=0.0):
        """Relative inflow with U = 1 as V_ref = nD; Va = J, omega*r = pi*r (r in R). cross: extra tangential velocity (quasi-steady inclined flow)."""
        r = np.hypot(X[..., 1], X[..., 2]); th = np.arctan2(X[..., 2], X[..., 1])
        ut = np.pi * r + cross
        return np.stack([np.full_like(r, J), -ut * np.sin(th), ut * np.cos(th)], -1)

    def solve(self, J, iters=5, cd=None, rn=2e6, cross=0.0, tanb_edges=None, visc=1.0, relax=.6, polars=None):
        """Returns KT, KQ, spanwise loads. cd: callable(r, cl, re)->cd, else flat-plate form factor. rn: Reynolds number at 0.7R."""
        b, M, N, Z = self.b, self.M, self.N, self.b.z
        rh = b.hub if self.hub_image else 0.0
        P = b.at(b.p, self.re)
        tb = np.tan(np.arctan(P / (np.pi * self.re)) * .5 + .5 * np.arctan(J / (np.pi * self.re))) if tanb_edges is None else tanb_edges
        nvec = self.n.reshape(-1, 3); cp = self.cp.reshape(-1, 3)
        W0 = np.hypot(np.pi * self.rc + cross, J)
        rh_ = rh if rh > 0 else -1.0
        S = self.dtk * W0[:, None]
        if self.thickness:
            Vs_cp = _sources(cp, self.nodes[:, :-1], S, Z, rh_, 1e-8); Vs_m = _sources(self.mid.reshape(-1, 3), self.nodes[:, :-1], S, Z, rh_, 1e-6).reshape(M, N, 3)
            Vs_c = _sources(self.cmid.reshape(-1, 3), self.nodes[:, :-1], S, Z, rh_, 1e-6).reshape(M + 1, N, 3)
        else: Vs_cp, Vs_m, Vs_c = 0.0, 0.0, 0.0
        rhs0 = -np.sum((self.inflow(cp, J, cross) + Vs_cp) * nvec, 1)
        rhs = rhs0; dec = np.zeros(M)                                                          # dec: viscous decambering angle per strip
        for it in range(iters if tanb_edges is None else 1):
            wk = self._wake(tb)
            A = _influence(cp, self.nodes, wk, Z, rh, self.eps ** 2)
            a = np.einsum('pmjk,pk->pmj', A, nvec).reshape(len(cp), -1)
            inv = np.linalg.inv(a)
            for sub in range(1 if polars is None else 12):
                g = (inv @ rhs).reshape(M, N)
                G = g.sum(1)                                                                   # circulation in (nD * R)
                if polars is None: break
                tbc = np.interp(self.rc, self.re, tb)
                utl = np.pi * self.rc + cross - self._ut(G, tbc); W = utl * np.sqrt(1 + tbc ** 2)
                clv = 2 * G / (W * self.chord); a0 = polars.alpha0(self.rc)
                ae = clv / (2 * np.pi) + a0 - dec
                cl2, _ = polars(self.rc, ae)
                dec = np.clip(dec + .5 * (cl2 / (2 * np.pi) + a0 - ae - dec), -.5, .5)
                rhs = rhs0 - np.repeat(W * dec, N)
            if tanb_edges is None:
                tb_new = self._betai(G, J)
                tb = relax * tb_new + (1 - relax) * tb
        self.tb = tb
        # forces, rho = 1, lengths in R, speeds in nD
        Vm = Vs_m + self.inflow(self.mid, J, cross) + np.einsum('pmjk,mj->pk', _influence(self.mid.reshape(-1, 3), self.nodes, wk, Z, rh, self.eps ** 2), g).reshape(M, N, 3)
        F = np.cross(Vm, self.dl) * g[..., None]
        Vc = Vs_c + self.inflow(self.cmid, J, cross) + np.einsum('pmjk,mj->pk', _influence(self.cmid.reshape(-1, 3), self.nodes, wk, Z, rh, self.eps ** 2), g).reshape(M + 1, N, 3)
        cum = np.cumsum(g, 1)
        ge = np.zeros((M + 1, N)); ge[1:] += cum; ge[:-1] -= cum
        Fc = np.cross(Vc, self.cdl) * ge[..., None]
        fs = F.sum(1); ms = np.cross(self.mid, F).sum(1)
        T = -(F[..., 0].sum() + Fc[..., 0].sum()); Q = np.cross(self.mid, F)[..., 0].sum() + np.cross(self.cmid, Fc)[..., 0].sum()
        # viscous drag along the local mean induced flow
        Vs = Vm.mean(1); rr = self.rc; th = np.arctan2(self.mid[..., 2].mean(1), self.mid[..., 1].mean(1))
        ua = Vs[:, 0]; ut = -Vs[:, 1] * np.sin(th) + Vs[:, 2] * np.cos(th)
        # chordwise-mean includes the bound self-induction, which averages out; use the wake pitch for direction instead
        tbc = np.interp(rr, self.re, tb)
        ut_i = self._ut(G, tbc); utl = np.pi * rr + cross - ut_i; ual = utl * tbc
        W = np.hypot(utl, ual); bi = np.arctan2(ual, utl)
        c = self.chord; dr = np.diff(self.re)
        cl = 2 * G / (W * c)
        re = rn * (W * c) / np.interp(.7, rr, W * c)
        tc = b.at(b.t, rr) * 2 / c
        CD = (2 * .455 / np.log10(re) ** 2.58 * (1 + 2 * tc + 60 * tc ** 4) + 0.007 * (cl - .15) ** 2) if cd is None else cd(rr, cl, re)
        if polars is not None: CD = polars(rr, cl / (2 * np.pi) + polars.alpha0(rr) - dec)[1]
        CD = CD * visc
        D = .5 * W ** 2 * c * CD * dr
        Tv = -(D * np.sin(bi)).sum(); Qv = (D * np.cos(bi) * rr).sum()
        T_tot, Q_tot = Z * (T + Tv), Z * (Q + Qv)
        if self.hub_image:                                                                     # hub vortex drag (Wang 1985), r0/rh = 0.25
            T_tot -= (np.log(4) + 3) / (16 * np.pi) * (Z * G[0]) ** 2
        KT, KQ = T_tot / 4, Q_tot / 8                                                           # R^2 = D^2/4, R^3 = D^3/8
        dT = Z * (-(fs[:, 0]) - D * np.sin(bi)) / 4; dQ = Z * (ms[:, 0] + D * np.cos(bi) * rr) / 8
        return dict(J=J, KT=KT, KQ=KQ, eta=J * KT / (2 * np.pi * KQ), KTi=Z * T / 4, KQi=Z * Q / 8, r=rr, G=G, g=g, W=W, bi=bi, cl=cl, cd=CD, re=re,
                    c=c, dr=dr, tc=tc, dT=dT, dQ=dQ)

    def _prandtl(self, r, tb):
        """Prandtl tip and hub loss factor."""
        x = self.re if len(tb) == len(self.re) else self.rc
        si = np.sin(np.arctan(np.interp(1.0, x, tb)))
        f = self.b.z / 2 * (1 - np.minimum(r, .9995)) / si
        F = 2 / np.pi * np.arccos(np.exp(-f))
        if not self.hub_image:
            fh = self.b.z / 2 * np.maximum(r - self.b.hub, .0005) / (r * si); F = F * 2 / np.pi * np.arccos(np.exp(-fh))
        return np.maximum(F, .03)

    def _ut(self, G, tbc):
        return self.b.z * G / (4 * np.pi * self.rc * self._prandtl(self.rc, tbc))

    def _betai(self, G, J):
        """Hydrodynamic pitch at the edges from the lifting-line induced velocities (Betz condition u_a = u_t / tan beta_i)."""
        r = self.rc
        tb = np.interp(r, self.re, getattr(self, '_tbprev', (J + .15) / (np.pi * self.re)))
        for _ in range(60):
            ut = np.clip(self._ut(G, tb), -.4 * np.pi * r, .6 * np.pi * r)
            # u_a (u_a + J) = u_t (pi r - u_t)
            q = np.maximum(ut * (np.pi * r - ut), -J * J / 4 * .99)
            ua = -J / 2 + np.sqrt(J * J / 4 + q)
            new = (J + ua) / np.maximum(np.pi * r - ut, .05)
            tb = .5 * tb + .5 * new
        self.ua, self.ut = ua, ut
        # smooth in r*tan(beta) (pitch), which is close to uniform; quadratic fit keeps the wake regular at hub and tip
        y = np.pi * r * tb
        k = np.polyfit(r, y, 3, w=np.sqrt(np.maximum(np.abs(G), 1e-6)))
        out = np.polyval(k, self.re) / (np.pi * self.re)
        self._tbprev = np.maximum(out, .02)
        return self._tbprev
