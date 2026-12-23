"""Single component faults on the kill board, injected one at a time into the real board netlist and simulated in ngspice.

Every part of shared/electrical/kill_board.yaml that touches the stop loop, the gate drives, the precharge relay or the throttle gate is
failed open and short. Three questions per fault, with the boat armed and running at the start:
  STOP    the receiver stops its square wave (pin stuck low, then stuck high): does the propulsion lose power?
  BUTTON  the red button opens: does it?
  RUN     does the boat still run at all? A fault that stops the boat by itself is safe. One that does not must be found by TEST A / TEST B.
Propulsion is dead when the main contactor AND the precharge path are open, or when the throttle gate blocks the signals.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / 'shared/electrical')]
import spice

UNIT = {'nF': 1e-9, 'uF': 1e-6, 'k': 1e3, None: 1.0}
OPEN, SHORT = 1e9, 0.05
COIL = {'pep': dict(r=26.0, l=0.68, r5=0.05, hold=0.6 / 26, pick=8.5 / 26, vp=14.2), 'roboboat': dict(r=80.0, l=2.0, r5=22.0, hold=1.2 / 80, pick=8.0 / 80, vp=16.5)}
# vp = supply behind the diode with a full battery: PEP 12 V LiFePO4 just off the charger, RoboBoat 4S at 16.8 V
K2 = dict(r=400.0, l=1.2, hold=1.2 / 400)
SKIP = {'U1', 'U2', 'U4', 'J1', 'J4', 'J5', 'J6', 'J7', 'J8', 'J9', 'J10', 'J11', 'K2', 'RN1', 'RN2', 'R3', 'R4', 'R16', 'C9', 'C10', 'U3'}


def parts():
    return yaml.safe_load((ROOT / 'shared/electrical/kill_board.yaml').read_text())['parts']


def num(v):
    x, u = re.match(r'([\d.]+)\s*(nF|uF|k)?', v).groups()
    return float(x) * UNIT[u]


def netlist(boat, P, fault=None, leak=None):
    """ngspice elements for the board. fault = (ref, 'open') or (ref, 'short') or (ref, 'pinA-pinB'). leak = [(net, net, ohm), ...]."""
    c = COIL[boat]
    out = []

    def n(ref, pin):
        name = str(P[ref]['pins'][pin])
        return {'GND': '0', '5V': 'v5'}.get(name, name.lower())
    for ref, p in P.items():
        if ref in SKIP:
            continue
        f = fault[1] if fault and fault[0] == ref else None
        v, pins = p['value'], p['pins']
        if p['fp'].startswith(('AX', 'C', 'SW')) and ref != 'C1' or ref in ('C1',):
            a, b = n(ref, 1), n(ref, 2)
            if f == 'open':
                out.append(f'R{ref}f {a} {b} {OPEN}')
                continue
            if f == 'short':
                out.append(f'R{ref}f {a} {b} {SHORT}')
                continue
            if ref == 'R5':
                out.append(f'R5 {a} {b} {c["r5"]}')
            elif ref.startswith('R'):
                out.append(f'{ref} {a} {b} {num(v)}')
            elif ref.startswith('C'):
                out.append(f'{ref} {a} {b} {num(v)}')
            elif ref.startswith('SW'):
                out.append(f'R{ref} {a} {b} 1e9')
            else:                                                   # diodes and zeners: anode first
                k = pins[p['cathode']]
                an = next(x for q, x in pins.items() if q != p['cathode'])
                k, an = ({'GND': '0', '5V': 'v5'}.get(str(x), str(x).lower()) for x in (k, an))
                model = {'1N4148': 'D1N4148', '1N4007': 'D1N4007', '1N5822': 'D1N5822', '1N4742A 12 V': 'DZ12', '1N5359B 24 V 5 W': 'DZ24', 'P6KE20A': 'DTV'}[v]
                out.append(f'D{ref} {an} {k} {model}')
        elif p['fp'] == 'TO92' and v == '2N3904':                    # E B C
            out.append(f'{ref} {n(ref, 3)} {n(ref, 2)} {n(ref, 1)} Q2N3904' if f != 'open' else f'R{ref}f {n(ref, 3)} 0 {OPEN}')
            if f == 'short':
                out.append(f'R{ref}f {n(ref, 3)} {n(ref, 1)} {SHORT}')
        elif v in ('IRLZ44N', '2N7000'):
            g, d, s = (n(ref, 1), n(ref, 2), n(ref, 3)) if v == 'IRLZ44N' else (n(ref, 2), n(ref, 3), n(ref, 1))
            if f == 'open':
                out.append(f'R{ref}f {d} {s} {OPEN}')
                continue
            m = 'MMAIN' if v == 'IRLZ44N' else 'MPRE'
            out.append(f'M{ref} {d} {g} {s} 0 {m} W=1u L=1u')
            if f:
                a, b = {'short': (d, s), 'gate-source': (g, s), 'gate-drain': (g, d)}[f]
                out.append(f'R{ref}f {a} {b} {SHORT}')
        elif ref == 'J2':
            for k, (a, b) in enumerate(((1, 2), (3, 4))):
                x = f'NC{k + 1}'
                ron = SHORT if f != f'{x} open' else OPEN
                out.append(f'S{x} {n(ref, a)} {n(ref, b)} btn 0 SW{k}' if f != f'{x} welded' else f'R{x} {n(ref, a)} {n(ref, b)} {SHORT}')
                out.append(f'.model SW{k} SW(VT=0.5 VH=0.1 RON={ron} ROFF=1e9)')
        elif ref == 'J3':                                           # the contactor coil
            r = {'open': 1e9, 'short': 1.0}.get(f, c['r'])
            out.append(f'Lk hold0 cx {c["l"]}\nRk cx {n(ref, 2)} {r}\nVk {n(ref, 1)} hold0 0')
    out.append(f'Lr {n("K2", "C1")} rx {K2["l"]}\nRr rx rx2 {K2["r"]}\nVr rx2 {n("K2", "C2")} 0')
    for k, (a, b, r) in enumerate(leak or []):
        out.append(f'Rleak{k} {a} {b} {r}')
    return '\n'.join(out) + f"""
.model MMAIN NMOS(LEVEL=1 VTO=1.5 KP=40 LAMBDA=0.01)
.model MPRE NMOS(LEVEL=1 VTO=1.6 KP=0.2 LAMBDA=0.01)
.model DTV D(IS=1f RS=0.3 BV=20 IBV=1m CJO=500p)
Ren oen 0 1e6
"""


def run(boat, P, fault=None, stop='low', leak=None, t_run=0.09, t_stop=0.13, dt=5e-5):
    """Armed and running until t_run, then one stop demand. Returns coil currents and the throttle-gate state before and after."""
    c = COIL[boat]
    test = {'test A': 'ga', 'test B': 'gb'}.get(stop)
    sq = '((time*2000 - floor(time*2000)) < 0.5 ? 0 : 3.3)'
    after = {'low': '0', 'high': '3.3', 'never armed': '0'}.get(stop, sq)
    ok = {'low': '0', 'high': '0', 'never armed': '0'}.get(stop, '3.3')
    armed = stop != 'never armed'
    before, ok0 = (sq, '3.3') if armed else ('0', '0')
    net = netlist(boat, P, fault, leak) + f"""
Vin vin 0 PWL(0 0 1m {c['vp'] + 0.4})
V5 v5 0 PWL(0 0 2m 5)
Bco xco 0 V = time < {t_run} ? {before} : {after}
Rco xco coil_io 40
Bpr xpr 0 V = time < {t_run} ? {before} : {after}
Rpr xpr pre_io 40
Bok xok 0 V = time < {t_run} ? {ok0} : {ok}
Rok xok ok_io 40
Vb btn 0 PWL(0 1 {t_run} 1 {t_run + 1e-6} {0 if stop == 'button' else 1})
""" + (f"Stest {test} 0 tst 0 STST\n.model STST SW(VT=0.5 VH=0.1 RON=1 ROFF=1e9)\nVtst tst 0 PWL(0 0 {t_run} 0 {t_run + 1e-6} 1)\n" if test else '')
    t, s = spice.run(net, ['i(Vk)', 'i(Vr)', 'v(oen)'], t_run + t_stop, 1e-4, dt)
    b, a = (t > t_run - 0.01) & (t < t_run), t > t_run + t_stop - 0.01
    main, pre, oen = s['i(Vk)'], s['i(Vr)'], s['v(oen)']
    off = np.where((t > t_run) & (main > c['hold']))[0]
    return dict(run=main[b].min() > c['pick'], gate_run=oen[b].max() < 0.8, main_off=main[a].max() < c['hold'], pre_off=pre[a].max() < K2['hold'], gate_off=oen[a].min() > 2.0,
                t_off=float(t[off[-1]] - t_run) if len(off) else 0.0, i_run=float(main[b].min()), i_after=float(main[a].max()), i_pre=float(pre[a].max()), oen_after=float(oen[a].min()))


def faults(P):
    out = []
    for ref, p in P.items():
        if ref in SKIP:
            continue
        if ref == 'J2':
            out += [(ref, x) for x in ('NC1 open', 'NC1 welded', 'NC2 open', 'NC2 welded')]
        elif p['value'] in ('IRLZ44N', '2N7000'):
            out += [(ref, x) for x in ('open', 'short', 'gate-source', 'gate-drain')]
        elif ref.startswith('SW'):
            out += [(ref, 'short')]
        else:
            out += [(ref, 'open'), (ref, 'short')]
    return out


def judge(r):
    """Thrust is off if the contactor and the precharge path are open, or the throttle gate blocks."""
    return 'both' if r['main_off'] and r['pre_off'] and r['gate_off'] else 'contactor' if r['main_off'] and r['pre_off'] else 'throttle' if r['gate_off'] else 'NONE'


def survey(boat='pep', which=None):
    P = parts()
    rows = []
    for f in which or faults(P):
        try:
            low, high, btn = (run(boat, P, f, s) for s in ('low', 'high', 'button'))
        except RuntimeError as e:
            rows.append(dict(part=f[0], fault=f[1], error=str(e)[:200]))
            continue
        runs = bool(low['run'] and low['gate_run'])
        worst = min((judge(low), judge(high)), key=lambda j: ('NONE', 'throttle', 'contactor', 'both').index(j))
        res = dict(part=f[0], fault=f[1], runs=runs, stop=worst, button=judge(btn), t_off=max(low['t_off'], high['t_off'], btn['t_off']))
        weak = 'NONE' in (res['stop'], res['button'])
        res['tests'] = []
        if runs and not weak:                                      # what the pre-launch check would show
            res['tests'] += [name for name in ('test A', 'test B') if not run(boat, P, f, name)['main_off']]
            res['tests'] += ['STOP test'] * (res['stop'] == 'throttle') + ['button test'] * (res['button'] == 'throttle') + ['signal test'] * ('contactor' in (res['stop'], res['button']))
        res['verdict'] = 'UNSAFE' if weak else 'stops the boat' if not runs else 'harmless' if res['stop'] == res['button'] == 'both' else 'one channel left'
        rows.append(res)
    return rows


WIRES = {'coil return wire chafed to ground (bypasses both transistors)': [('coiln', '0', 0.05)], 'coil supply wire shorted to 12 V (bypasses the red button)': [('vp', 'coilp', 0.05)],
         'throttle-gate enable wire shorted to 12 V': [('vp', 'en', 0.05)], 'gate A bridged to 12 V': [('vp', 'ga', 0.05)], 'gate B bridged to 12 V': [('vp', 'gb', 0.05)],
         'gates A and B bridged to each other': [('ga', 'gb', 0.05)], 'square-wave node bridged to 12 V': [('vp', 'sq', 0.05)]}


def wires(boat='pep'):
    P, rows = parts(), []
    for name, leak in WIRES.items():
        r = {s: run(boat, P, None, s, leak) for s in ('low', 'high', 'button', 'test A', 'test B', 'never armed')}
        stop = min((judge(r['low']), judge(r['high'])), key=lambda j: ('NONE', 'throttle', 'contactor', 'both').index(j))
        runs = bool(r['low']['run'] and r['low']['gate_run'])
        tests = ([t for t in ('test A', 'test B') if not r[t]['main_off']] + ['STOP test'] * (stop == 'throttle') + ['button test'] * (judge(r['button']) == 'throttle')
                 + ['signal test'] * ('contactor' in (stop, judge(r['button']))) + ['closes at power-up'] * bool(r['never armed']['i_after'] > COIL[boat]['pick']))
        bad = 'NONE' in (stop, judge(r['button']))
        rows.append(dict(part='wire', fault=name, runs=runs, stop=stop, button=judge(r['button']), t_off=max(r[s]['t_off'] for s in ('low', 'high', 'button')), tests=tests,
                         verdict='UNSAFE' if bad else 'stops the boat' if not runs else 'harmless' if stop == judge(r['button']) == 'both' else 'one channel left'))
    return rows


def water(boat='pep', ohms=(3e6, 1e6, 6e5, 3e5, 1e5, 3e4, 1e4)):
    """Leakage film from the supply to both gate nets with nobody arming. Also the red button and the throttle gate under the same film."""
    P, rows = parts(), []
    for r in ohms:
        wet = [('vp', 'ga', r), ('vp', 'gb', r), ('vp', 'gp', r), ('vp', 'bq6', r)]
        a = run(boat, P, None, 'never armed', wet)
        b = run(boat, P, None, 'button', wet)
        c = run(boat, P, None, 'low', wet)
        rows.append(dict(ohm=r, coil_a=a['i_after'], closes=a['i_after'] > COIL[boat]['pick'], button=judge(b), stop=judge(c)))
    return rows


def collect(reuse=True):
    """All surveys for both boats. Kept in out/fmea.json and reused while the board file and this file are unchanged (about 900 ngspice runs)."""
    f = Path(__file__).parent / 'out/fmea.json'
    key = hashlib.sha256((ROOT / 'shared/electrical/kill_board.yaml').read_bytes() + Path(__file__).read_bytes()).hexdigest()[:16]
    data = json.loads(f.read_text()) if f.exists() else {}
    if reuse and data.get('key') == key:
        return data
    data = {b: survey(b) for b in COIL}
    data['wires'] = {b: wires(b) for b in COIL}
    data['water'] = {b: water(b) for b in COIL}
    data['key'] = key
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps(data, indent=1, default=float))
    return data


if __name__ == '__main__':
    out = collect('--reuse' in sys.argv)
    for b in COIL:
        print(b, *out[b], *out['wires'][b], *out['water'][b], sep='\n')
