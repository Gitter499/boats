"""Gate drives of the kill board (shared/electrical/kill_board.yaml) in ngspice: plug-in kick, hot re-plug, running voltage, turn-off.

The square wave from the processor makes the gate voltage. The same coupling capacitors also pass the edge of the supply itself.
"""
import re
import sys
from itertools import product
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).parent))
import spice

ROOT = Path(__file__).resolve().parents[3]
UNIT = {'nF': 1e-9, 'uF': 1e-6, 'k': 1e3, None: 1.0}


def board():
    parts = yaml.safe_load((ROOT / 'shared/electrical/kill_board.yaml').read_text())['parts']

    def val(ref):
        x, u = re.match(r'([\d.]+)\s*(nF|uF|k)?', parts[ref]['value']).groups()
        return float(x) * UNIT[u]
    return dict(cp=val('C2'), cs=val('C3'), rb=val('R6'), rup=val('R9'), cp3=val('C6'), cs3=val('C7'), rb3=val('R12'), rup3=val('R11'))


# threshold data at 25 C: IRLZ44N 1.0 to 2.0 V at 250 uA (Infineon data sheet), 2N7000 0.8 to 3.0 V (onsemi). Drift about -5 and -3 mV/K.
def vth(which, corner, temp):
    lo, hi, k = {'main': (1.0, 2.0, 5e-3), 'pre': (0.8, 3.0, 3e-3)}[which]
    return (lo if corner == 'min' else hi) - k * (temp - 25)


COIL = {'main': (26.0, 0.68), 'pre': (400.0, 1.2)}           # ohm, H. main: Rincon RXC20 coil, time constant 26 ms fitted to Albright data. pre: SRD relay
HOLD = {'main': 0.6 / 26, 'pre': 1.2 / 400}                   # A: a relay that is already closed may stay closed above this (data-sheet drop-out)
PICK = {'main': 8.5 / 26, 'pre': 9.0 / 400}                   # A: pull-in


def drive(v, supply, gpio, which='main', kc=1.0, ks=1.0, kr=1.0, corner='min', temp=25, tstop=0.05, tstep=2e-5, tmax=None, ic='', extra=''):
    """One or two gate drives, the transistors and the coil. `supply`: lines that drive node vp. `gpio`: source lines for node io."""
    a = dict(cp=v['cp'], cs=v['cs'], rb=v['rb'], rup=v['rup']) if which == 'main' else dict(cp=v['cp3'], cs=v['cs3'], rb=v['rb3'], rup=v['rup3'])
    vt = vth(which, corner, temp)
    kp, crss, ciss = (40.0, 1e-9, 1.7e-9) if which == 'main' else (0.2, 5e-12, 50e-12)
    r, l = COIL[which]
    net = f"""{supply}
{gpio}
R8 io b 4.7k
Q3 sq b 0 Q2N3904
R9 vp sq {a['rup']}
.model MF NMOS(LEVEL=1 VTO={vt} KP={kp} LAMBDA=0.01)
Lc vp c1 {l} ic=0
Rc c1 dn {r}
D3 dn cl D1N4007
DZ1 vp cl DZ24
"""
    n = 2 if which == 'main' else 1
    for k in range(n):
        net += f"""C2{k} sq p{k} {a['cp'] * kc}
D4{k} 0 p{k} D1N4148
D5{k} p{k} g{k} D1N4148
C3{k} g{k} 0 {a['cs'] * ks}
R6{k} g{k} 0 {a['rb'] * kr}
DZ2{k} 0 g{k} DZ12
Cgs{k} g{k} 0 {ciss}
"""
    net += (f"M2 dn g0 mid 0 MF W=1u L=1u\nM1 mid g1 0 0 MF W=1u L=1u\nCgd0 dn g0 {crss}\nCgd1 mid g1 {crss}\nRm mid 0 10meg\n" if n == 2
            else f"M1 dn g0 0 0 MF W=1u L=1u\nCgd0 dn g0 {crss}\n") + extra + '\n' + ic
    t, s = spice.run(net, ['v(g0)', 'v(vp)', 'i(Lc)'], tstop, tstep, tmax, temp)
    return t, s['v(g0)'], s['v(vp)'], s['i(Lc)']


IDLE = 'Vio io 0 0'


def plug_in(v, volts, rise, **k):
    stop = max(0.03, 3 * rise)
    return drive(v, f'Vs vp 0 PWL(0 0 1u 0 {rise + 1e-6} {volts} {stop + 1} {volts})', IDLE, tstop=stop, tstep=min(2e-5, max(rise / 20, 2e-7)) if rise < 1e-3 else 2e-5,
                 tmax=2e-5, **k)


def running(v, volts, stuck, t_run=0.15, t_off=0.2, **k):
    """Square wave until t_run, then the pin freezes low (0) or high (1)."""
    gpio = f'Bio io 0 V = time < {t_run} ? ((time*2000 - floor(time*2000)) < 0.5 ? 0 : 3.3) : {3.3 * stuck}'
    return drive(v, f'Vs vp 0 {volts}', gpio, tstop=t_run + t_off, tstep=5e-5, tmax=1.0e-5, **k)


def replug(v, volts, on, off, load_ohm, n=6, **k):
    """Plug pushed for `on` and pulled for `off` seconds, n times. 1000 uF board capacitor, load discharges it. Processor never starts."""
    pts = ['0 0']
    t = 0.0
    for _ in range(n):
        pts += [f'{t + 1e-6:.7g} 1', f'{t + on:.7g} 1', f'{t + on + 1e-6:.7g} 0', f'{t + on + off:.7g} 0']
        t += on + off
    sup = f"""Vb bat 0 {volts}
Vc ctl 0 PWL({' '.join(pts)})
Sp bat x ctl 0 SWP
.model SWP SW(VT=0.5 VH=0.1 RON=0.05 ROFF=1e8)
D1 x vp D1N5822
C1 vp 0 1000u
RL vp 0 {load_ohm}"""
    return drive(v, sup, IDLE, tstop=t, tstep=min(on / 20, 1e-4), tmax=min(on / 20, 1e-4), **k)


def survey(v, full=True):
    """Worst cases over supply, slew, tolerance and temperature. Returns a dict of results and the list of plug-in cases."""
    out, cases = {}, []
    tol = (0.8, 1.2)
    for which in ('main', 'pre'):
        rises = (1e-6, 1e-4, 1e-3, 1e-2, 1e-1) if full else (1e-5, 1e-2)
        best = None
        for rise, temp in product(rises, (-10, 60) if full else (60,)):
            for volts, kc, ks, kr in ([(17, 1.2, 0.8, 1.01)] + ([(17, 1, 1, 1), (12, 1, 1, 1), (9, 1, 1, 1), (17, 0.8, 1.2, 0.99)] if full and temp == 60 else [])):
                t, g, _, i = plug_in(v, volts, rise, which=which, kc=kc, ks=ks, kr=kr, corner='min', temp=temp)
                row = dict(drive=which, volts=volts, rise_s=rise, temp=temp, kc=kc, ks=ks, peak_v=float(g.max()), coil_a=float(i.max()))
                cases.append(row)
                if best is None or row['peak_v'] > best['peak_v']:
                    best = row
        out[which] = dict(plug=best, vth_min=vth(which, 'min', 60), hold_a=HOLD[which], pick_a=PICK[which],
                          coil_a=max(c['coil_a'] for c in cases if c['drive'] == which))
    return out, cases


CORNERS = ((9, 0.8, 0.8, -10), (9, 0.8, 1.2, -10), (12, 1, 1, 25), (17, 1.2, 1.2, 60), (17, 1.05, 1.05, 60))


def dynamics(v):
    """Lowest running gate voltage, longest turn-off and shortest ride-through, at the corners that turned out to be the worst of a full scan."""
    rows = []
    for which, (volts, kc, ks, temp), stuck in product(('main', 'pre'), CORNERS, (0, 1)):
        t, g, _, i = running(v, volts, stuck, which=which, kc=kc, ks=ks, corner='min', temp=temp)
        on, after = g[(t > 0.12) & (t < 0.15)], t > 0.15
        dead = lambda y, lim: float(t[after][np.argmax(y[after] < lim)] - 0.15) if (y[after] < lim).any() else np.inf
        rows.append(dict(drive=which, volts=volts, kc=kc, ks=ks, temp=temp, stuck=stuck, run_v=float(on.min()), off_s=dead(g, vth(which, 'min', temp)),
                         ride_s=dead(g, 3.0), coil_off_s=dead(i, HOLD[which])))
    return rows
