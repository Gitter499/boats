"""Fast shape models used by the optimizer. Every number that is not derived comes from the design files or is stated here."""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'engineering')]
import importlib.util                                               # noqa: E402
import yaml                                                         # noqa: E402
from navarch import G, RHO_FRESH, savitsky as sv, slender as sl     # noqa: E402


def _load(name, p):
    s = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('pep_lines', ROOT / 'pep/cad/lines.py')
RL = _load('rb_lines', ROOT / 'roboboat/cad/lines.py')
PD, RD = PL.D, RL.D

# ------------------------------------------------------------------ PEP planing hull
PEP0 = dict(L=2.20, B=0.43, beta=17.0, lcg=0.636)
RHO_P = 1010.0
P_SHAFT = 1650.0        # W continuous at the shaft (motor/ESC budget limit)
ETA_D = 0.70            # propeller efficiency x inclined-flow and rudder losses
M_FIXED = 37.66 - 10.9  # everything but the shell, deck, coaming, hatch and frames (from CAD roll-up)
M_SHELL0 = 10.9


def pep_area(L, B, beta, depth=0.30):
    zc = B / 2 * np.tan(np.radians(beta))
    girth = 2 * (B / 2 / np.cos(np.radians(beta)) + np.hypot(depth - zc, 0.05))
    return 0.86 * L * (girth + 0.8 * (B + .10)) + (B + .10) * depth, girth


A0 = pep_area(2.2, .43, 17.0)[0]


def pep_eval(L, B, beta, lcg, mass_extra=0.0, power=P_SHAFT, speeds=(0.7, 0.85, 1.0, 1.15)):
    area, girth = pep_area(L, B, beta)
    m = M_FIXED + M_SHELL0 * area / A0 + mass_extra
    h = sv.PlaningHull(mass=m, beam=B, deadrise=beta, lcg=lcg, vcg=0.119, shaft_angle=10, shaft_arm=0.075, rho=RHO_P,
                       appendage_area=0.045, appendage_cd=0.010, air_area=0.17)

    def drag(v):
        r = sv.equilibrium(h, v)
        return r['drag'] if r else np.nan
    vs = np.arange(5.0, 14.1, 0.75)
    need = np.array([drag(v) * v for v in vs]) - power * ETA_D
    ok = np.isfinite(need)
    if ok.sum() < 4 or not (need[ok] < 0).any():
        return None
    i = np.where(ok & (need < 0))[0].max()
    if i == len(vs) - 1 or not np.isfinite(need[i + 1]):
        v = vs[i]
    else:
        v = np.interp(0, [need[i], need[i + 1]], [vs[i], vs[i + 1]])
    margins, trims = [], []
    for k in speeds:
        r = sv.equilibrium(h, k * v)
        if r is None:
            return None
        margins.append(r['porpoising_margin'])
        trims.append(r['tau'])
    r = sv.equilibrium(h, v)
    # Savitsky & Brown (1976) average CG impact acceleration, irregular head sea; significant height 0.10 m
    cdel = m / (RHO_P * B ** 3)
    vk, Lf = v * 1.94384, L * 3.28084
    n_cg = 0.0104 * (0.10 / B + 0.084) * (r['tau'] / 4) * (5 / 3 - beta / 30) * (vk / np.sqrt(Lf)) ** 2 * (L / B) / cdel
    # hump: length-displacement ratio governs; Fn_vol = 1.5-2.0. Rough bound from low aspect lift: trim at 4.0 m/s
    # static transverse metacentric height, prismatic after-body
    vol = m / RHO_P
    zc = B / 2 * np.tan(np.radians(beta))
    a_need = vol / (0.72 * L)
    a_v = B * zc / 2
    t = zc + (a_need - a_v) / B if a_need > a_v else np.sqrt(2 * a_need * zc / B)
    bw = B if a_need > a_v else B * t / zc
    gm = 0.72 * L * bw ** 3 / 12 / vol + 0.6 * t - 0.119     # within 5% of the section integration at the CAD point
    return dict(v=v, drag=r['drag'], trim=r['tau'], margin=min(margins), trim_min=min(trims), lam=r['lam'], mass=m, n_cg=n_cg,
                gm=gm, girth=girth, loading=m / (RHO_P * B ** 3), slender=L / vol ** (1 / 3), draft=t, energy_wh_mile=power / v * 1609.34 / 3600)


# ------------------------------------------------------------------ RoboBoat catamaran
RB0 = dict(L=1.78, B=0.152, sep=0.60, rock=1.0, tb=0.95)
M_RB_FIXED = 21.15 - 5.42
SKIN0 = 1.58


def rb_offsets(L, B, draft, rock, tb, depth=0.20, nx=61, nz=15):
    """Scaled family of the CAD demihull. rock scales the stern rocker, tb is the transom width fraction."""
    x = np.linspace(0, L, nx)
    s = x / L
    b0 = RL._plan(s * RL.LOA) / RL.B * B
    aft = np.clip(1 - s / .30, 0, 1)
    b = b0 - (B / 2 - b0[0]) * 0 + aft ** 1.6 * (tb * B / 2 - b0[0])
    k = RL._rock(s * RL.LOA) * np.where(s < .45, rock, 1.0)
    z = np.linspace(0, draft, nz)
    r = np.minimum(RL.RB, b * .92)
    h = z[None, :] - k[:, None]
    y = np.where(h <= 0, 0, np.where(h >= r[:, None], b[:, None], b[:, None] - r[:, None] + np.sqrt(np.maximum(r[:, None] ** 2 - (r[:, None] - h) ** 2, 0))))
    return x - L / 2, z - draft, y, b, k


def rb_eval(L, B, sep, rock, tb, depth=0.20, speeds=(1.0, 1.5, 2.0, 2.5), mass=None):
    peri = 2 * (B + depth) * L
    skin = SKIN0 * peri / (2 * (.152 + .2) * 1.78)
    foam = 26 * .77 * L * B * depth
    m = mass or M_RB_FIXED + 2 * (skin + foam)
    def vol(t):
        x, z, y, *_ = rb_offsets(L, B, t, rock, tb)
        return 2 * sl.hydrostatics(x, z, y)['volume'] * RHO_FRESH - m
    try:
        t = brentq(vol, .02, depth - .01, xtol=1e-4)
    except ValueError:
        return None
    x, z, y, b, k = rb_offsets(L, B, t, rock, tb)
    hs = sl.hydrostatics(x, z, y)
    dr = {}
    imm = max(t - k[0], 0)
    for v in speeds:
        tot = sl.total(x, z, y, v, RHO_FRESH, sep)
        # transom: loses its hydrostatic pressure once it runs dry (Froude number on transom immersion above about 2.5)
        fnt = v / np.sqrt(G * max(imm, 1e-4))
        dry = np.clip((fnt - .5) / 2.0, 0, 1)
        rt = 2 * RHO_FRESH * G * 2 * b[0] * imm ** 2 / 2 * dry
        dr[v] = tot['total'] + rt
    v_disp = m / RHO_FRESH
    it = 2 * (hs['it_demi'] + hs['awp'] * (sep / 2) ** 2)
    il = 2 * 2 * np.trapezoid(y[:, -1] * x ** 2, x)
    gmt = it / v_disp + hs['kb'] - .222
    gml = il / v_disp + hs['kb'] - .222
    izz = m * ((.31 * L) ** 2 * .6 + (sep / 2) ** 2 * .45)
    return dict(mass=m, draft=t, freeboard=depth - t, drag=dr, power=0.2 * dr[1.0] + 0.35 * 1.5 * dr[1.5] + .3 * 2 * dr[2.0] + .15 * 2.5 * dr[2.5],
                gmt=gmt, gml=gml, pitch_stiff=m * G * gml * np.pi / 180, wetted=2 * hs['wetted'], transom_imm=imm, izz=izz, width=sep + max(B, .15),
                reserve=2 * .77 * L * B * depth * RHO_FRESH / m)
