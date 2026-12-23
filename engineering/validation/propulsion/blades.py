"""Blade geometry of the propeller that the CAD actually builds (shared/cad/propeller.py), plus parametric variants for optimisation."""
import inspect, re, sys
import numpy as np
from common import ROOT, PEP
import vlm

R9 = np.array([.2, .3, .4, .5, .6, .7, .8, .9, 1.0])


def cad_defaults():
    """Default shape parameters and chord table, read from the CAD source so this file cannot drift from it."""
    s = (ROOT / 'shared/cad/propeller.py').read_text()
    k = [float(x) for x in re.search(r'_K = PchipInterpolator\(_R, \[([^\]]+)\]', s).group(1).split(',')]
    sig = re.search(r'def propeller\(([^)]*)\)', s, re.S).group(1)
    d = {a.split('=')[0].strip(): float(a.split('=')[1]) for a in sig.split(',')}
    d['tmin'] = float(re.search(r't = max\(t, ([\d.]+)\)', s).group(1))
    m = re.search(r'np\.interp\(q, \[([^\]]+)\], \[t_root, t_tip\]\)\s*\*\s*([\d.]+)', s)
    d['p_x'] = [float(x) for x in re.search(r'pf = np\.interp\(q, \[([^\]]+)\]', s).group(1).split(',')]; d['t_x'] = [float(x) for x in m.group(1).split(',')]; d['t_f'] = float(m.group(2)); d['K'] = k
    return d


def cad_blade(d_mm, pd, ear, z, hub_d=None, n=33, pitch_tip=None, pitch_root=None, camber=None, t_root=None, t_tip=None, skew=None, k=None, camber_tip=None):
    from scipy.interpolate import PchipInterpolator
    c0 = cad_defaults()
    K = PchipInterpolator(R9, c0['K'] if k is None else k)
    hub = (hub_d or c0['hub_d']) / d_mm
    r = np.r_[np.linspace(hub, .97, n), .985, 1.0]
    c = K(np.maximum(r, .2)) * ear / z
    c = np.where(r > .85, c * np.sqrt(np.maximum(1 - ((r - .85) / .157) ** 2, .0)), c)
    c[-1] = 0
    tr = c0['t_root'] if t_root is None else t_root; tt = c0['t_tip'] if t_tip is None else t_tip
    t = np.maximum(np.interp(r, c0['t_x'], [tr, tt]) * c0['t_f'], c0['tmin'] / d_mm)
    p = pd * np.interp(r, c0['p_x'], [pitch_root or 1, 1, 1, pitch_tip or 1])                 # same radial law as the CAD
    f0 = c0['camber'] if camber is None else camber
    f = np.interp(r, [.2, .7, 1.0], [f0, f0, f0 if camber_tip is None else camber_tip])
    sk = np.radians(c0['skew'] if skew is None else skew)
    # the CAD turns each section by +skew r^2 about the axis (trailing direction) and rakes it aft
    return vlm.Blade(r, c, p, t, f, int(z), hub, mean='parabolic', skew=sk * r ** 2, rake=np.tan(np.radians(c0['rake'])) * r / 2,
                     name=f'CAD {d_mm:.0f} mm P/D {pd:.2f} EAR {ear:.2f} Z{z:.0f}', tform='naca4')


def surfaces(b, d, n_r=40, n_s=41):
    """Back and face points [m] of one blade: x downstream, radial, tangential. NACA 4-digit half thickness about the mean surface, as the CAD draws it."""
    r = np.linspace(b.hub, .985, n_r); s = .5 * (1 - np.cos(np.linspace(0, np.pi, n_s))); up, lo = [], []
    for q in r:
        c = float(b.chord(np.array([q]))[0]) * d; t = float(b.at(b.t, q)) * d; ph = np.arctan(float(b.at(b.p, q)) / (np.pi * q)); R = q * d / 2
        yt = 5 * t * (.2969 * np.sqrt(s) - .126 * s - .3516 * s ** 2 + .2843 * s ** 3 - .1015 * s ** 4) + .1 * t * s; yc = np.asarray(b.camber(s, q)) * c; xc = (s - .5) * c
        for lst, y in ((up, yc + yt), (lo, yc - yt)):
            x = float(b.at(b.rake, q)) * d + xc * np.sin(ph) - y * np.cos(ph); th = float(b.at(b.skew, q)) + (xc * np.cos(ph) + y * np.sin(ph)) / R
            lst.append(np.c_[x, R * np.cos(th), R * np.sin(th)])
    return np.array(up), np.array(lo)


def machinable(b, d, tool=6.0):
    """Three-axis check: share of back/face area a vertical cutter cannot reach (surface facing away from the spindle), axial length of the blade [mm],
    narrowest passage between neighbouring blades seen along the axis [mm], blade volume [m3]."""
    up, lo = surfaces(b, d); out = []
    for P, sg in ((up, -1), (lo, 1)):
        a, c = np.diff(P, axis=1)[:-1], np.diff(P, axis=0)[:, :-1]; n = np.cross(a, c); n *= np.sign(np.sum(n * (P[:-1, :-1] - (up + lo)[:-1, :-1] / 2), 2, keepdims=True) + 1e-30)
        A = np.linalg.norm(n, axis=2); m = slice(2, -2); out.append((A[:, m] * (n[:, m, 0] * sg < 0)).sum() / A[:, m].sum())
    both = np.concatenate([up, lo], 1); th = np.arctan2(both[..., 2], both[..., 1]); r = np.hypot(both[..., 1], both[..., 2]).mean(1)
    gap = (2 * np.pi / b.z - (th.max(1) - th.min(1))) * r * 1000
    sec = np.array([float(b.chord(np.array([q]))[0]) * float(b.at(b.t, q)) * d * d * .70 for q in np.linspace(b.hub, 1, 60)]); vol = np.trapezoid(sec, np.linspace(b.hub, 1, 60) * d / 2)
    return dict(undercut_back=out[0], undercut_face=out[1], axial_mm=(both[..., 0].max() - both[..., 0].min()) * 1000, gap_mm=gap.min(), gap_r=float(r[np.argmin(gap)] / d * 2), blade_cm3=vol * 1e6)


def area_ratio(b):
    r = np.linspace(b.hub, 1, 400); return float(b.z * np.trapezoid(b.chord(r), r / 2) / (np.pi / 4))


def root_stress(b, d, T, q, n, rho_b, r0=None):
    """Bending plus centrifugal stress [Pa] at the root section, from thrust T and torque q shared by z blades (Taylor's method)."""
    r0 = r0 or max(b.hub + .03, .25); R = d / 2
    r = np.linspace(r0, 1, 200); w = r ** 2 * np.sqrt(np.maximum(1 - r, 0)); w /= np.trapezoid(w, r)
    arm = np.trapezoid(w * (r - r0), r) * R
    rbar = np.trapezoid(w * r, r) * R
    Mt, Mq = T / b.z * arm, q / b.z / rbar * arm
    ph = np.arctan(b.at(b.p, r0) / (np.pi * r0))
    M = Mt * np.cos(ph) + Mq * np.sin(ph)                       # about the chord line
    c, t = float(b.chord(np.array([r0]))[0]) * d, float(b.at(b.t, r0)) * d
    Z = .080 * c * t ** 2; A = .70 * c * t
    x = np.linspace(r0, 1, 200); m = rho_b * np.trapezoid(.70 * b.chord(x) * b.at(b.t, x) * d ** 2 * x * R, x * R) * (2 * np.pi * n) ** 2
    return M / Z + m / A, M / Z


def at_loading(blade, c, J0, M=16, N=10, polars=None, rn=1.1e6, solver=None, **kw):
    """Lattice solution at the advance ratio where KT / J^2 equals c (same thrust, diameter and speed). Returns result and solver."""
    s = solver or vlm.VLM(blade, M, N); f = {}
    def g(j): r = s.solve(j, rn=rn, polars=polars, **kw); f[j] = r; return r['KT'] / j ** 2 - c
    a, b = J0, J0 * 1.03; ga, gb = g(a), g(b)
    for _ in range(4):
        if abs(gb - ga) < 1e-9: break
        x = np.clip(b - gb * (b - a) / (gb - ga), .8 * J0, 1.25 * J0); a, ga, b = b, gb, x; gb = g(x)
        if abs(gb) < 2e-4 * max(c, .1): break
    return f[b], s
