"""Steady lumped networks of the sealed cases in full sun, checked on two published enclosure tests.

Box: outer skins (lid, sides, bottom) exchange heat with the outside air by forced or natural convection and radiation and absorb sunlight;
the wall conducts; the inside air exchanges heat with the skins. PEP adds the hull compartment as the case's surroundings.
"""
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.integrate import solve_ivp
from scipy.optimize import fsolve

ROOT = Path(__file__).resolve().parents[3]
SIG = 5.67e-8
FINISH = {'black case': 0.93, 'grey case': 0.70, 'white film or paint': 0.25, 'white, 2 years old': 0.35, 'shade plate 20 mm above': None}


def h_nat(kind, dt, size):
    """Natural convection, W/m2K: McAdams for plates in air (turbulent forms above Ra 1e9 are not reached here)."""
    dt = max(abs(dt), 0.05)
    c = {'up': 1.32, 'vertical': 1.42, 'down': 0.59}[kind]
    return c * (dt / size) ** 0.25


def h_wind(u, size):
    """Forced convection along a plate, mixed Reynolds number correlation simplified for air at 40 C."""
    if u <= 0:
        return 0.0
    re = u * size / 1.7e-5
    nu = 0.664 * re ** 0.5 * 0.71 ** (1 / 3) if re < 1e5 else (0.037 * re ** 0.8 - 871 if re > 5e5 else 0.664 * re ** 0.5) * 0.71 ** (1 / 3)
    return nu * 0.027 / size


def box(dims, q, alpha, ta=30.0, sun=1000.0, elevation=60.0, wind=1.0, eps=0.9, wall=(0.0035, 0.2), h_in=8.0, shade=False, metal=False, diffuse=100.0, floor=True):
    """dims = outside L, W, H in m. Returns inside air, lid, side and bottom skin temperatures in C."""
    l, w, h = dims
    a = dict(lid=l * w, side=2 * (l + w) * h, bottom=l * w)
    size = dict(lid=l * w / (l + w) / 2, side=h, bottom=l * w / (l + w) / 2)
    el = math.radians(elevation)
    if shade:                                                       # white plate above the lid: takes the direct sun, its underside sits a few kelvin above air
        beam_lid, beam_side, dif = 0.0, 0.25 * sun * math.cos(el), diffuse
        alpha = 0.93 if alpha is None else alpha
    else:
        beam_lid, beam_side, dif = sun * math.sin(el), sun * math.cos(el), diffuse
    gain = dict(lid=alpha * (beam_lid + dif) * a['lid'], side=alpha * (beam_side * l * h + 0.7 * dif * a['side']), bottom=0.0)
    ts = ta + (8 if shade else 0)                                   # what the lid radiates to
    r_wall = 0.0 if metal else wall[0] / wall[1]

    def resid(x):
        air, out = x[0], dict(zip(a, x[1:]))
        r, total = [], -q
        for k in a:
            if k == 'bottom' and not floor:
                r.append(out[k] - ta)
                continue
            kind = {'lid': 'up', 'side': 'vertical', 'bottom': 'down'}[k]
            hc = (h_nat(kind, out[k] - ta, size[k]) ** 3 + h_wind(wind * (0.5 if k == 'bottom' else 1), l) ** 3) ** (1 / 3)
            tr = (ts if k == 'lid' else ta) + 273.15
            to = out[k] + 273.15
            loss = a[k] * (hc * (out[k] - ta) + eps * SIG * (to ** 4 - tr ** 4))
            into = a[k] * (out[k] - air) / (1 / h_in + r_wall)       # from skin to the inside air
            r.append(gain[k] - loss - into)
            total -= into
        return [total] + r
    x = fsolve(resid, [ta + 15] + [ta + 20] * 3)
    if max(abs(v) for v in resid(x)) > 1e-4:
        raise RuntimeError('thermal network did not converge')
    return dict(air=x[0], lid=x[1], side=x[2], bottom=x[3])


FT = 0.3048


def verify():
    """Two published enclosure cases, painted steel, still air."""
    a = 2 * (2 * 2.5 + 2 * 1.0 + 2.5 * 1.0) * 1.0                    # 30 x 24 x 12 in cabinet, stands on its smallest face
    dims = (2.0 * FT, 1.0 * FT, 2.5 * FT)
    area = 2 * (dims[0] * dims[1] + dims[0] * dims[2] + dims[1] * dims[2])
    q = 300 / 42 / FT ** 2 * area                                   # 300 W on 42 ft2
    t1 = box(dims, q, 0, ta=30, sun=0, wind=0, metal=True, diffuse=0, h_in=9.0)['air'] - 30
    t2 = box(dims, 0, 0.70, ta=35, sun=97 / FT ** 2 - 100, elevation=45, wind=0, metal=True, h_in=9.0)['air'] - 35
    b = box((1, 1, 1), 60, 0, ta=20, sun=0, wind=0, metal=False, diffuse=0, wall=(1.0, 0.2), eps=0.0, h_in=1e6)
    lin = b['air'] - (b['lid'] + 4 * b['side'] + b['bottom']) / 6                             # drop across the wall alone
    return [dict(case='Sealed steel cabinet, 300 W on 42 ft2: air rise', reference='Elliott Electric Supply worked example (Hoffman chart), 30 F', computed=t1, expected=30 / 1.8, tol=15),
            dict(case='Grey cabinet in 97 W/ft2 sun, no load: air rise', reference='nVent Hoffman catalogue, solar rise about 40 F for ANSI 61 grey', computed=t2, expected=40 / 1.8, tol=20),
            dict(case='Temperature drop across a 1 m wall of k = 0.2 W/mK', reference='q d/(k A) = 50 K', computed=lin, expected=50.0, tol=1)]


def packs():
    p = {b: yaml.safe_load((ROOT / b / 'electrical/packaging.yaml').read_text())['boxes'] for b in ('pep', 'roboboat')}
    return {(b, k): tuple(x / 1000 for x in v['outside']) for b, d in p.items() for k, v in d.items()}


LOADS = {   # heat released inside, W: typical run, everything at its peak for a long time
    ('roboboat', 'case'): dict(typical=20.5, peak=34.0),            # Pi 5 and camera 10/18, router 4/6, audio 2/2.5, autopilot 2/3, converter losses 12 %, diode
    ('roboboat', 'battery_box'): dict(typical=5.5, peak=27.0),      # coil and series resistor 2.8, kill board 1.3, bleed; peak adds packs 12, fuses 4, wiring 6 at 44 A
    ('pep', 'power_box'): dict(typical=13.0, peak=18.0)}            # coil 6, kill board 1.2, autopilot 2.2, servo supply loss 0.6, battery monitor 0.7, shunt, fuse and contacts 2
PI_R = 38 / 10.6                                                    # K/W processor above air: 60 C steady in a 22 C office at full load, Raspberry Pi, power 10.1 to 11 W


def roboboat():
    dims, rows = packs(), []
    for key in (('roboboat', 'case'), ('roboboat', 'battery_box')):
        for finish, al in FINISH.items():
            for load, q in LOADS[key].items():
                r = box(dims[key], q, al if al is not None else 0.93, shade=al is None)
                rows.append(dict(box=key[1], finish=finish, load=load, q=q, **r, cpu=r['air'] + PI_R * (6.0 if load == 'typical' else 10.6) if key[1] == 'case' else None))
    return rows


def sweep(key, alpha, winds=(0.0, 0.5, 1, 2, 4)):
    return [box(packs()[key], LOADS[key]['typical'], alpha, wind=u)['air'] for u in winds]


def pep(alpha_deck=None, t_wait=1800, t_race=360, motor_w=250.0, esc_w=60.0):
    """Hull compartment (parameters from the propulsion study) with the case as an extra mass: waiting in the sun, race, then 15 min closed up."""
    h = yaml.safe_load((ROOT / 'engineering/validation/propulsion/data/thermal.yaml').read_text())['hull']
    al = h['absorptivity'] if alpha_deck is None else alpha_deck
    l, w, z = packs()[('pep', 'power_box')]
    a_case = 2 * (l * w + (l + w) * z)
    u = 1 / (1 / 8 + 0.0035 / 0.2 + 1 / 8)                          # inside film, wall, outside film with radiation
    p = yaml.safe_load((ROOT / 'pep/electrical/packaging.yaml').read_text())['boxes']['power_box']
    c_case, q = (p['empty_kg'] + sum(i['kg'] for i in p['items'].values())) * 950, LOADS[('pep', 'power_box')]['typical']

    def f(t, y):
        deck, air, case = y
        racing = t_wait < t < t_wait + t_race
        ho = h['h_out'] * (1.8 if racing else 0.7)
        qd = h['h_in'] * h['deck_m2'] * (deck - air)
        qc = u * a_case * (case - air)
        return [(h['deck_m2'] * (al * 1000 - ho * (deck - 30)) - qd) / h['c_deck'],
                (qd + qc + (motor_w + esc_w if racing else 0) - h['ua_side'] * (air - 30) - h['ua_bottom'] * (air - 25)) / h['c_air'],
                (q - qc) / c_case]
    s = solve_ivp(f, (0, t_wait + t_race + 900), [45, 35, 35], max_step=5)
    return s.t, s.y


if __name__ == '__main__':
    for v in verify():
        print(v['case'], round(v['computed'], 2), round(v['expected'], 2), f"{100 * (v['computed'] / v['expected'] - 1):.1f} %")
    for r in roboboat():
        print({k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items()})
    for a in (0.93, 0.25):
        print('wind sweep case', a, np.round(sweep(('roboboat', 'case'), a), 1))
    for a in (None, 0.93):
        t, y = pep(a)
        print('pep deck', a, 'max air', y[1].max().round(1), 'max case', y[2].max().round(1), 'before race', np.interp(1799, t, y[2]).round(1))
