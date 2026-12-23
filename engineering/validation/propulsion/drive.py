"""Propeller, motor, controller and battery models shared by every stage. Ratings and prices come from bom/sources/propulsion.yaml."""
from functools import lru_cache
import numpy as np
from common import *
from navarch import bseries as bs

BOM = {p['id']: p for p in yaml.safe_load((ROOT / 'bom/sources/propulsion.yaml').read_text())}
MOTORS = yaml.safe_load((HERE / 'data/motors.yaml').read_text())
SET = yaml.safe_load((HERE / 'data/settings.yaml').read_text())
_p = PEP['propulsion']['prop']                                    # the design file rules once it carries the blade shape; settings.yaml holds it only before that
if 'camber' in _p:
    SET['choice']['prop'] = {k: _p[k] for k in ('d_mm', 'p_d', 'ear', 'z')}
    SET['choice']['blade'] = dict(camber=_p['camber'], pitch_tip=_p['pitch_tip'], pitch_root=_p['pitch_root'], t_root=.075 * _p['t_scale'], t_tip=.018 * _p['t_scale'], hub_d=_p['hub_d_mm'])
for k, m in MOTORS.items():
    b = BOM[m['part']]
    m.update(name=k, price=b['price_usd'], mass=b['mass_g'] / 1000, title=b['name'])


# ------------------------------------------------------------------ propeller
class Prop:
    """B-series propeller with cubic-in-J coefficient fits (the polynomials are exactly cubic in J), plus correction factors:
    kq_f: surface finish, Reynolds number and build quality; pitch_f: effective pitch shift."""

    def __init__(self, d, pd, ear, z, kq_f=1.0, pitch_f=1.0, name=''):
        self.d, self.pd, self.ear, self.z, self.kq_f, self.name = d, pd, ear, z, kq_f, name
        j = np.linspace(0, 1.5, 7); p = pd * pitch_f
        self.ct = np.polyfit(j, bs.kt(j, p, ear, z), 3); self.cq = np.polyfit(j, bs.kq(j, p, ear, z), 3) * kq_f

    def kt(self, j): return np.polyval(self.ct, j)
    def kq(self, j): return np.polyval(self.cq, j)

    def at_thrust(self, T, va, rho=RHO):
        """n [rev/s], shaft torque and power for axial thrust T at axial advance speed va."""
        if va < .05:
            n = np.sqrt(T / (rho * self.d ** 4 * self.kt(0))); j = 0.0
        else:
            c = T / (rho * self.d ** 2 * va ** 2)
            r = np.roots(self.ct - np.array([0, c, 0, 0])); r = r[np.abs(r.imag) < 1e-9].real; r = r[(r > 0) & (r < 1.7)]
            if not len(r): return None
            j = r.min(); n = va / (j * self.d)
        q = rho * n ** 2 * self.d ** 5 * self.kq(j)
        return dict(n=n, rpm=60 * n, j=j, q=q, p=2 * np.pi * n * q, eta=T * va / (2 * np.pi * n * q) if va > .05 else 0.0, T=T)

    def at_rpm(self, rpm, va, rho=RHO):
        n = rpm / 60; j = va / (n * self.d)
        return rho * n ** 2 * self.d ** 4 * self.kt(j), rho * n ** 2 * self.d ** 5 * self.kq(j)


def inflow_angle():
    """Angle between shaft and local flow: shaft to keel, plus the buttock-flow rise behind the transom."""
    return np.radians(PEP['propulsion']['shaft_angle_deg'] + SET['prop']['extra_inflow_deg'])


def thrust_needed(v, drag, trim=3.5):
    """Shaft-line thrust for a horizontal resistance, with thrust deduction."""
    return drag / np.cos(np.radians(PEP['propulsion']['shaft_angle_deg'] + trim)) / (1 - SET['prop']['thrust_deduction'])


def adv(v): return v * (1 - SET['prop']['wake']) * np.cos(inflow_angle())


def cavitation(prop, T, va, n, depth=None):
    """Burrill thrust loading, 5 % (merchant) and 10 % back-cavitation limits. 10 %: Blount & Fox 1978 fit for Gawn-Burrill, 0.494 s^0.88."""
    depth = depth or -PEP['layout']['propeller'][2] / 1000
    vr2 = va ** 2 + (.7 * np.pi * n * prop.d) ** 2; q = .5 * RHO * vr2
    s = (P_ATM - P_VAP + RHO * G * depth) / q
    ap = np.pi / 4 * prop.d ** 2 * prop.ear * (1.067 - .229 * prop.pd)
    tau = T / (ap * q)
    return dict(sigma=s, tau=tau, lim5=min(.28 * s ** .57, .35), lim10=.494 * s ** .88, margin5=min(.28 * s ** .57, .35) / tau)


# ------------------------------------------------------------------ motor and controller
CU = .00393


def iron(m, rpm):
    """No-load loss, W: part hysteresis and friction (linear), part eddy and windage."""
    x = np.abs(rpm) / (m['kv'] * m['v0'])
    return m['v0'] * m['i0'] * (.4 * x + .6 * x ** 1.8)


def motor_state(m, torque, rpm, tw=25.0, r=None):
    """Field-oriented drive. i is the DC-equivalent motor current (torque / Kt), iq the phase amplitude the controller reports."""
    kt = 60 / (2 * np.pi * m['kv']); w = max(rpm, 1) * 2 * np.pi / 60
    pf = iron(m, rpm); R = (r or m['r_ll']['nom']) * (1 + CU * (tw - 25))
    i = torque / kt + pf / (kt * w) * min(rpm / 300, 1)
    iq = i * 2 / np.sqrt(3)
    pcu = i * i * R
    we = w * m['pole_pairs']; L = SET['motor_phase_inductance_uh'][m['build']] * 1e-6
    vq = rpm / m['kv'] + i * R; v = np.hypot(vq, np.sqrt(3) * we * L * iq)
    pin = torque * w + pf + pcu
    return dict(i=i, iq=iq, pcu=pcu, pfe=pf, v=v, p_in=pin, eta=torque * w / pin if torque > 0 else 0.0, kt=kt)


def esc_loss(e, iq, vbus):
    s = SET['esc'][e]
    return s['idle_w'] + 1.5 * iq ** 2 * s['r_path_mohm'] * 1e-3 + 3 / np.pi * vbus * iq * s['t_sw_ns'] * 1e-9 * s['f_sw_khz'] * 1e3


# ------------------------------------------------------------------ battery: OCV + R0 + one RC pair, per cell
_SOC = np.array([0, .05, .1, .15, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0])
_OCV = np.array([3.27, 3.61, 3.69, 3.71, 3.73, 3.77, 3.79, 3.82, 3.87, 3.92, 3.98, 4.06, 4.11, 4.20])   # LiPo rest voltage


def ocv(soc): return np.interp(soc, _SOC, _OCV)


def r_cell(b, soc, tc):
    """DC resistance per cell: Arrhenius with temperature, rising at low charge."""
    return b['r_cell_mohm'] * 1e-3 * np.exp(SET['cell']['ea_k'] * (1 / (273.15 + tc) - 1 / 298.15)) * (1 + .5 * np.exp(-soc / .07))


class Pack:
    def __init__(self, key, temp=25.0, soc=1.0, r_scale=1.0, cap_scale=1.0):
        b = SET['packs'][key]; self.b, self.key = b, key
        self.ns, self.cap = b['series'], b['ah'] * cap_scale
        self.soc, self.t, self.rs, self.v1 = soc, temp, r_scale, 0.0
        self.mass = b['mass_kg']; self.cth = self.mass * SET['cell']['cp'] * .9
        self.rw = SET['wiring_mohm'] * 1e-3

    def r0(self): return self.ns * r_cell(self.b, self.soc, self.t) * self.rs
    def voc(self): return self.ns * ocv(self.soc)

    def solve(self, p):
        """Bus current and controller-input voltage at electrical power p."""
        r = self.r0() * .65 + self.rw; e = self.voc() - self.v1
        d = e * e - 4 * r * p
        if d < 0: return None
        i = (e - np.sqrt(d)) / (2 * r)
        return i, e - i * r

    def step(self, i, dt, hA=0.0, tamb=30.0):
        r = self.r0(); r1 = .35 * r; tau = 25.0
        self.v1 += (i * r1 - self.v1) * (1 - np.exp(-dt / tau))
        self.soc -= i * dt / 3600 / self.cap
        q = i * i * .65 * r + self.v1 ** 2 / r1
        self.t += (q - hA * (self.t - tamb)) * dt / self.cth
        return q


# ------------------------------------------------------------------ full operating point
def operating_point(v, prop, motor, esc='75200', pack=None, ratio=1.0, belt_eta=1.0, drag=None, tw=60.0, r=None, bus=46.0, trim=3.5, extra_t=0.0):
    """ratio = motor speed / propeller speed. Returns None if the propeller cannot make the thrust."""
    R = (drag or drag_table())(v)
    T = thrust_needed(v, R, trim) + extra_t
    o = prop.at_thrust(T, adv(v))
    if o is None: return None
    q = o['q'] + SET['shaft_friction_nm']
    rpm = o['rpm'] * ratio; tm = q / ratio / belt_eta
    m = motor_state(motor, tm, rpm, tw, r)
    if pack is None:
        pe = m['p_in'] + esc_loss(esc, m['iq'], bus); i, vb = pe / bus, bus
    else:
        vb = pack.voc()
        for _ in range(4):
            pe = m['p_in'] + esc_loss(esc, m['iq'], vb); s = pack.solve(pe)
            if s is None: return None
            i, vb = s
    cav = cavitation(prop, T, adv(v), o['n'])
    return dict(v=v, R=R, T=T, rpm=o['rpm'], rpm_m=rpm, j=o['j'], q=q, eta_o=o['eta'], p_shaft=2 * np.pi * o['n'] * q, qm=tm, im=m['i'], iq=m['iq'], pcu=m['pcu'],
                pfe=m['pfe'], p_esc=pe - m['p_in'], p_el=pe, ibat=i, vbus=vb, duty=m['v'] / vb, eta_m=m['eta'], eta_tot=R * v / pe, cav=cav)


# ------------------------------------------------------------------ race load history
def window_means(log, t, dt):
    """Time-weighted mean speed and force in windows of dt. The race simulation holds speed by switching between push and brake every step, so point
    samples of its force alias; the mean is what a smooth controller gives. Returns window centres, speed, force."""
    e = np.r_[0.0, log[:, 0]]; w = np.diff(e); edges = np.append(np.arange(0, t, dt), t)
    m = [np.diff(np.interp(edges, e, np.r_[0.0, np.cumsum(log[:, j] * w)])) / np.diff(edges) for j in (1, 2)]
    return (edges[1:] + edges[:-1]) / 2, m[0], np.maximum(m[1], 0)


def race_profile(vc, avail, drag=None, mass=None, v_turn=None, dt=1.0):
    """Speed and horizontal force every dt seconds over the two miles, from the point-mass race simulation."""
    from navarch import race
    R = PEP['race']; drag = drag or drag_table(); mass = mass or PEP['mass_kg']['all_up']
    t, log = race.race_time(vc, min(v_turn or R['v_turn'], vc), R['turn_radius'], avail, drag, mass, R['mark_spacing_m'])
    g, v, f = window_means(log, t, dt); return t, g, v, f


def load_point(v, f, prop, trim=3.5):
    """Shaft torque and rpm for a horizontal force f at speed v."""
    v = max(v, .5); T = max(thrust_needed(v, f, trim), .5); o = prop.at_thrust(T, adv(v))
    return o['q'] + SET['shaft_friction_nm'], o['rpm']
