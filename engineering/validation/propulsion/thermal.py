"""Lumped thermal network of the PEP drive: winding, stator, rotor/case, mount or jacket, controller plate, battery, compartment air, deck."""
from drive import *

TH = yaml.safe_load((HERE / 'data/thermal.yaml').read_text())
WL = TH['limits']['winding_c'] - TH['limits']['margin_k']


def motor_nodes(m, cooling):
    """Conductances [W/K] and capacities [J/K]. Free-air conductance of the open outrunners is scaled from the vendor's 2,200 W rating of the
    7070 (see calibrate()); sealed inrunners shed heat through the case only."""
    b = BOM[m['part']]; M = m['mass']; q = TH['motor']
    d, l = q['size_mm'][m['name']]; A = np.pi * d * l * 1e-6 + np.pi / 2 * d * d * 1e-6
    A0 = np.pi * .070 * .070 + np.pi / 2 * .070 ** 2
    c = dict(w=q['f_cu'] * M * 385, s=q['f_core'] * M * 460, k=(1 - q['f_cu'] - q['f_core']) * M * 600)
    g = dict(ws=q['g_wind_core'] * M / 1.4)
    if m['build'] == 'outrunner':
        air = q['g_air_7070'] * A / A0
        g.update(sk=air * .55 / .45 * .5, sa=air * .45, ka=air * .55 * 1.5, sm=q['g_core_mount'] * (m['mass'] / 1.4) ** .5)
    else:
        g.update(sk=q['g_core_case'] * M / 1.62, sa=0.0, ka=10 * A, sm=.3)
    # cooling: g_mw = mount or jacket to river water (or fan-driven outside air)
    cl = TH['cooling'][cooling]
    g['fan'] = cl.get('air_factor', 1.0); g['mw'] = cl.get('g_mount_water', 0.0); g['kw'] = cl.get('g_case_water', 0.0) if m['build'] == 'inrunner' else 0.0
    g['vent'] = cl.get('vent_w_k', 0.0)
    return c, g


class Net:
    """Explicit integration; loads are recomputed every step from the operating point so copper loss follows winding temperature."""
    names = ('winding', 'core', 'case', 'mount', 'esc', 'air', 'deck', 'cap')

    def __init__(self, motor, cooling, esc='75200', amb=None, water=None, sun=None, r=None, soak=None):
        T = TH['ambient']; self.amb = T['air_c'] if amb is None else amb; self.wat = T['water_c'] if water is None else water; self.sun = T['sun_w_m2'] if sun is None else sun
        self.m, self.c, self.g = motor, *motor_nodes(motor, cooling); self.esc = SET['esc'][esc]; self.en = esc; self.r = r
        h = TH['hull']; self.h = h; self.ecool = TH['cooling'][cooling]
        self.Cm = TH['motor']['mount_kg'] * 900
        deck0 = self.amb + h['absorptivity'] * self.sun / (h['h_out'] + h['h_in'])
        air0 = (h['h_in'] * h['deck_m2'] * deck0 + h['ua_side'] * self.amb + h['ua_bottom'] * self.wat) / (h['h_in'] * h['deck_m2'] + h['ua_side'] + h['ua_bottom'])
        s = air0 if soak is None else soak
        self.T = dict(winding=s, core=s, case=s, mount=s, esc=s, air=air0, deck=deck0)

    def step(self, dt, pcu, pfe, pesc, pbat=0.0, moving=True):
        T, g, c, h = self.T, self.g, self.c, self.h
        f = g['fan'] if g['fan'] > 1 or moving else .5
        aT = T['air']
        w = 1.0 if moving else .0
        qws = g['ws'] * (T['winding'] - T['core']); qsk = g['sk'] * (T['core'] - T['case']); qsa = g['sa'] * f * (T['core'] - aT)
        qka = g['ka'] * f * (T['case'] - aT); qsm = g['sm'] * (T['core'] - T['mount']); qmw = g['mw'] * w * (T['mount'] - self.wat); qkw = g['kw'] * w * (T['case'] - self.wat)
        qma = .5 * (T['mount'] - aT); gew = self.ecool.get('g_esc_water', 0.0) * w
        qew = gew * (T['esc'] - self.wat); qea = TH['esc_g_air'] * f ** .5 * (T['esc'] - aT)
        qv = g['vent'] * (aT - self.amb); qs = h['ua_side'] * (aT - self.amb); qb = h['ua_bottom'] * (aT - self.wat); qd = h['h_in'] * h['deck_m2'] * (T['deck'] - aT)
        ho = h['h_out'] * (1 + (.8 if moving else 0))
        d = dict(winding=(pcu - qws) / c['w'], core=(pfe + qws - qsk - qsa - qsm) / c['s'], case=(qsk - qka - qkw) / c['k'], mount=(qsm - qmw - qma) / self.Cm,
                 esc=(pesc - qew - qea) / (self.esc['c_jk'] + TH['esc_plate_kg'] * 900), air=(qsa + qka + qma + qea + pbat * .3 + qd - qv - qs - qb) / h['c_air'],
                 deck=(h['deck_m2'] * (h['absorptivity'] * self.sun - ho * (T['deck'] - self.amb)) - qd) / h['c_deck'])
        for k in d: T[k] += d[k] * dt
        return T


def loads(m, tq, rpm, tw, r=None, esc='75200', bus=44.0):
    s = motor_state(m, tq, rpm, tw, r); return s['pcu'], s['pfe'], esc_loss(esc, s['iq'], bus), s


def steady(m, cooling, tq, rpm, r=None, esc='75200', **kw):
    """Steady temperatures by relaxation to equilibrium (large time steps on a linearised system)."""
    n = Net(m, cooling, esc, r=r, **kw); names = list(n.T)
    x = np.array([n.T[k] for k in names]); tw = x[0]
    for _ in range(40):
        pcu, pfe, pe, _s = loads(m, tq, rpm, min(x[0], 400), r, esc)
        def f(y):
            n.T = dict(zip(names, y)); y0 = np.array(list(n.T.values())); n.step(1.0, pcu, pfe, pe); return np.array([n.T[k] for k in names]) - y0
        f0 = f(x.copy()); J = np.array([(f(x + np.eye(len(x))[i]) - f0) for i in range(len(x))]).T
        dx = np.linalg.solve(J, -f0); x = x + dx
        if abs(dx).max() < .05: break
        if x[0] > 2000: return dict(zip(names, x * np.inf))
    return dict(zip(names, x))


def continuous_limit(m, cooling, rpm, r=None, limit=WL, esc='75200'):
    """Largest steady shaft torque that keeps the winding at or below limit; returns torque [Nm] and shaft power [W]."""
    lo, hi = .05, m['torque_max']
    if steady(m, cooling, hi, rpm, r, esc)['winding'] <= limit: return hi, hi * rpm * 2 * np.pi / 60
    for _ in range(22):
        mid = .5 * (lo + hi); lo, hi = (mid, hi) if steady(m, cooling, mid, rpm, r, esc)['winding'] <= limit else (lo, mid)
    return lo, lo * rpm * 2 * np.pi / 60


def timed_limit(m, cooling, rpm, minutes, r=None, limit=WL, esc='75200', dt=1.0):
    """Largest constant shaft torque for a run of the given length starting from a sun-soaked boat."""
    def peak(tq):
        n = Net(m, cooling, esc, r=r)
        for _ in range(int(minutes * 60 / dt)):
            a, b, c, _s = loads(m, tq, rpm, n.T['winding'], r, esc); n.step(dt, a, b, c)
            if n.T['winding'] > limit + 50: return 1e3
        return n.T['winding']
    lo, hi = .05, m['torque_max']
    if peak(hi) <= limit: return hi, hi * rpm * 2 * np.pi / 60
    for _ in range(14):
        mid = .5 * (lo + hi); lo, hi = (mid, hi) if peak(mid) <= limit else (lo, mid)
    return lo, lo * rpm * 2 * np.pi / 60
