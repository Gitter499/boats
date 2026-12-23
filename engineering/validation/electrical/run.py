"""Electrical validation of both boats.   nice -n 5 python engineering/validation/electrical/run.py [--fresh]

Writes results.json, figs/ and report.md. The slow component-fault survey (15 to 40 minutes) is taken from
out/fmea.json while the kill board is unchanged; --fresh repeats it. The rudder record in out/servo_duty.json comes from servo_duty.py. Criteria are written here, next to the check, and were set before the runs unless a line says otherwise.
"""
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / 'shared/electrical')]
import build
import elec
import fmea
import gatedrive
import isolator
import power
import radio
import spice
import thermal

CHECKS, VERIFY = [], []
ESC_IDLE = {'pep': 5.0, 'roboboat': 4.0}                            # W on the switched bus during precharge: 75100 at 4 W in the propulsion study plus 1 W; four 45 A controllers and idle servos
RELEASE = {'pep': 0.010, 'roboboat': 0.020}                         # s, contactor release after the coil is dead: Rincon data sheet 10 ms; the 200 A relay has none, assumed 20 ms
DISPOSITION = {                                                      # one sentence for every check that fails
    'pep-regen-volts': 'Only with braking left on: battery regeneration and brake current are set to 0 in the controller file and read back before every launch, and again after every motor detection, which can write its own limits.',
    'pep-regen-tvs': 'Same cause: with braking at 0 the clamp never works.',
    'pep-limit-switching': 'Accepted: it lasts tens of microseconds while the contactor breaks full current, every contactor does it, and a multimeter cannot show it; every steady voltage is 50.4 V or less.',
    'roboboat-heat-computer-full': 'Accepted: the vision program draws about 6 W and passes; at full load the computer slows itself down and does not fail. Test EB6 decides.',
    'roboboat-heat-router': 'Accepted for a 30 minute run: the router only carries reports to shore, the boat keeps control without it. Test EB6 decides.',
    'pep-radio-wifi': 'Accepted: video and tuning only. Control uses ELRS and the stop uses LoRa, both with margin at this range.'}
OPTION = {'roboboat-heat-case-black', 'roboboat-heat-battery_box-black', 'pep-water', 'roboboat-water'}      # variants that are not built: black cases, uncoated board
ESC_TIMEOUT = {'pep': 0.250 + 0.10, 'roboboat': 0.320}              # s, motor off after the pulses stop: VESC setting plus ramp; BLHeli_S signal loss


def check(cid, boat, claim, method, value, unit, criterion, margin, ok, test):
    CHECKS.append(dict(id=cid, boat=boat, claim=claim, method=method, value=round(float(value), 4) if value is not None else None, unit=unit, criterion=criterion,
                       margin=round(float(margin), 4), **{'pass': bool(ok)}, closed_by_test=test, **({'applies_to': 'option'} if cid in OPTION else {}),
                       **({'disposition': DISPOSITION[cid]} if not ok and cid in DISPOSITION else {})))


def below(cid, boat, claim, method, v, unit, lim, test):
    check(cid, boat, claim, method, v, unit, f'<= {lim:g} {unit}', (lim - v) / abs(lim), v <= lim, test)


def above(cid, boat, claim, method, v, unit, lim, test):
    check(cid, boat, claim, method, v, unit, f'>= {lim:g} {unit}', (v - lim) / abs(lim) if lim else v, v >= lim, test)


def verify(case, ref, computed, expected, tol):
    err = 100 * (computed / expected - 1)
    VERIFY.append(dict(case=case, reference=ref, computed=round(float(computed), 5), expected=round(float(expected), 5), error_pct=round(float(err), 2), **{'pass': bool(abs(err) <= tol)}))


def benchmarks():
    v, r, c = 50.4, 33.0, 2.2e-3
    conv = []
    for dt in (2e-3, 5e-4, 1e-4, 2e-5):
        t, s = spice.run(f'Vb a 0 {v}\nR1 a b {r}\nC1 b 0 {c} ic=0', ['v(b)'], 0.3, dt, dt)
        conv.append((dt, float(np.interp(r * c, t, s['v(b)']))))
    verify('RC charge through 33 ohm into 2.2 mF, voltage at t = RC', 'V (1 - 1/e)', conv[-1][1], v * (1 - math.exp(-1)), 0.1)
    l, rc, i0, vz = 0.68, 26.0, 0.46, 24.7
    t, s = spice.run(f'L1 a b {l} ic={i0}\nR1 b c {rc}\nBz c 0 V = i(L1) > 1e-6 ? {vz} : i(L1)*1e6\nR2 a 0 1u', ['i(L1)'], 0.02, 1e-5, 1e-5)
    t_num = float(np.interp(-0.1, -s['i(L1)'][t < 0.012], t[t < 0.012]))
    verify('Coil decay against a 24.7 V clamp, time to 0.1 A', 'L/R ln((I0 + V/R)/(I + V/R))', t_num, l / rc * math.log((i0 + vz / rc) / (0.1 + vz / rc)), 0.5)
    rs, ls, cs = 0.03, 3e-6, 2.2e-3
    t, s = spice.run(f'Vb a 0 50\nR1 a b {rs}\nL1 b c {ls} ic=0\nC1 c 0 {cs} ic=0', ['i(L1)'], 2e-3, 5e-7, 5e-7)
    al, w0 = rs / 2 / ls, 1 / math.sqrt(ls * cs)
    wd = math.sqrt(w0 ** 2 - al ** 2)
    tp = math.atan2(wd, al) / wd
    verify('Uncontrolled inrush into 2.2 mF through 3 uH, 30 mohm: peak', 'series RLC, V/(wd L) exp(-a t) sin(wd t)', s['i(L1)'].max(), 50 / (wd * ls) * math.exp(-al * tp) * math.sin(wd * tp), 0.5)
    row = [x for x in power.fault_points('pep') if x['where'] == 'at the motor controller input' and x['pack'] == 'typical'][0]
    pk, tc, wave = power.fuse_spice(row['r'], row['l'], 50.4, row['i2t'])
    verify('Dead short with an I2t fuse, clearing time', 'closed-form RL integral against ngspice', 1e3 * tc, row['clear_ms'], 1.0)
    verify('Wire heating: 12 AWG, 90 C in 30 C free air', 'NEC table 310.17, 40 A', elec.wire_ampacity(12, 90, 30, od_mm=3.3, area_mm2=3.31, k_ins=0.2), 40, 15)
    verify('Adiabatic wire factor, 70 to 160 C', 'IEC 60364-5-54, k = 115', elec.adiabatic_k(70, 160), 115, 1)
    for x in thermal.verify() + radio.verify():
        verify(x['case'], x['reference'], x['computed'], x['expected'], x['tol'] if 'dBm' not in x['reference'] else 0.5)
    # coil model: one time constant must explain three release times of the Albright SW80P data sheet
    tau, mech = 0.026, 0.005
    rel = 0.17                                                      # release current / holding current, fitted to the plain-diode time
    diode = mech + tau * math.log((1 + 0.8 / 12) / (rel + 0.8 / 12))
    zener = mech + tau * math.log((1 + 24.7 / 12) / (rel + 24.7 / 12))
    VERIFY.append(dict(case='Contactor release with a 24 V clamp, model fitted to the 50 ms diode figure', reference='Albright SW80P: 5 ms without, 8 to 20 ms with diode and resistor',
                       computed=round(1e3 * zener, 1), expected=14.0, error_pct=round(100 * (1e3 * zener / 14 - 1), 1), **{'pass': 8 <= 1e3 * zener <= 20}))
    return dict(rc=conv, diode_ms=1e3 * diode, fault=wave, fault_row=row)


def seeded_mistakes():
    """Break the wiring lists on purpose. The rule check has to notice every one."""
    def wire(d, i):
        return next(w for w in d['wires'] if w['id'] == i)
    kinds = [('wire left out', lambda d: d['wires'].remove(wire(d, 'T1a'))), ('wire to a pin that does not exist', lambda d: wire(d, 'T1a').update({'to': 'E1.X'})),
             ('two nets joined', lambda d: wire(d, 'T1a').update({'to': 'E1.-'})), ('wire too thin for its fuse', lambda d: wire(d, 'T1a').update(awg=20)),
             ('fuse too large', lambda d: d['parts']['FB1'].update(rating_a=60)), ('part below the bus voltage', lambda d: d['parts']['FB1'].update(vdc=12)),
             ('duplicate wire id', lambda d: wire(d, 'T1a').update(id='T1b'))]
    joined = [('level shifter without insulation in place of the I2C isolator', lambda d: d['parts']['IS1'].pop('isolates')),
              ('the two negatives tied together', lambda d: d['wires'].append({**wire(d, 'P7'), 'id': 'X1', 'from': 'SH1.L', 'to': 'NB.1'})),
              ('throttle ground taken straight to the controller', lambda d: wire(d, 'G13').update({'from': 'ISO.THR_G'}))]
    caught = 0
    for name, f in kinds + joined:
        d = elec.load('pep' if (name, f) in joined else 'roboboat')
        f(d)
        try:
            hit = bool(elec.bridges(d)) if (name, f) in joined else any(not ok for _, ok, _ in elec.erc(d))
        except KeyError:
            hit = True
        caught += hit
        if not hit:
            print('   not caught:', name)
    VERIFY.append(dict(case='Wiring rule check finds seeded mistakes', reference='7 kinds planted in the RoboBoat list, 3 joined supplies in the PEP list', computed=caught, expected=len(kinds + joined),
                       error_pct=round(100 * (caught / len(kinds + joined) - 1), 1), **{'pass': caught == len(kinds + joined)}))


def wiring(boat, d, out):
    rules = elec.erc(d)
    n = [r for r, ok, _ in rules if not ok]
    below(f'{boat}-rules', boat, f'Wiring list passes all {len(rules)} electrical rules', 'Rule check on the netlist', len(n), 'failures', 0.001, 'Continuity check of every wire against harness.csv')
    src = {'pep': ['B1.+'], 'roboboat': ['B1.+', 'B2.+']}[boat]
    loads = {'pep': ['ESC.+'], 'roboboat': ['E1.+', 'E2.+', 'E3.+', 'E4.+', 'PMP.+', 'SV1.+', 'SV2.+']}[boat]
    leak = [f'{s} to {l}' for s in src for l in loads if not elec.upstream_only_through(d, s, l, {'K1', 'KB'})]
    below(f'{boat}-bypass', boat, 'No copper path reaches a propulsion or payload load without passing the contactor', 'Graph search on the netlist', len(leak), 'paths', 0.001, 'E1: red button, then measure 0 V at every controller')
    tab = elec.wire_table(d)
    hot = max(tab, key=lambda r: r['t_cont_c'])
    below(f'{boat}-wire-temp', boat, f"Hottest wire at full continuous power ({hot['id']}, 50 C air)", 'Conduction, natural convection and radiation', hot['t_cont_c'], 'C', 105, 'EB2: thermocouple on the main lead during the endurance run')
    ids = power.BOATS[boat]['src'] + power.BOATS[boat]['load'] if boat == 'pep' else ['P4', 'P7', 'T1a', 'T1b']
    drop = sum(r['drop_peak_mv'] for r in tab if r['id'] in ids) / 1e3 + (0 if boat == 'pep' else sum(r['drop_peak_mv'] for r in tab if r['id'] in ('P1', 'P5')) / 1e3)
    below(f'{boat}-drop', boat, 'Wire voltage drop, pack to controller, at peak current', 'Sum over the current path', 100 * drop / d['system']['v_low'], '%', 3, 'EB2: measure at the controller input')
    out[f'{boat}_drop_v'] = drop
    fw = power.fused_wires(boat)
    m = min(fw, key=lambda x: x['ratio'])
    above(f'{boat}-fuse-first', boat, f"Every fused wire outlives its fuse at every fault current (worst: {m['id']}, {m['at_a']:.0f} A)", 'Slowest fuse curve against wire heating to 250 C from 90 C', m['ratio'], 'x', 1, 'EB7: overload one 20 A link on sacrificial wire')
    out[f'{boat}_fused'] = fw
    pts = power.fault_points(boat)
    out[f'{boat}_faults'] = pts
    main = [p for p in pts if p['fuse'].startswith(('JJN', 'MRBF'))]
    w = max(main, key=lambda p: p['amps'] / p['capacity'])
    below(f'{boat}-break-main', boat, f"Pack fuse can break a dead short {w['where']}", 'Strongest pack (0.8 mohm per cell), wire and fuse resistance', w['amps'], 'A', w['capacity'], 'EB1: measure pack resistance on arrival')
    branch = [p for p in pts if p not in main]
    small = [p for p in branch if p['fuse'].startswith('ATO')]
    if small:
        w = max(small, key=lambda p: p['amps'])
        below(f'{boat}-break-12v', boat, f"Blade fuse ({w['fuse']} A) can break a dead short {w['where']}", '12 V battery of 40 mohm (assumed lowest)', w['amps'], 'A', w['capacity'], 'EB1')
    w = max((p for p in branch if p not in small), key=lambda p: p['amps'] / p['capacity'])
    below(f'{boat}-break-branch', boat, f"Branch fuse ({w['fuse']} A) can break a dead short {w['where']}", 'Strongest pack', w['amps'], 'A', w['capacity'], 'EB1; EB7 with the real packs behind their pack fuses')


def switching(boat, d, out):
    b = power.BOATS[boat]
    v_low, v_max = d['system']['v_low'], d['system']['v_max']
    cs = power.ASSUME['c_esc_pep'] if boat == 'pep' else [4 * c for c in power.ASSUME['c_esc_rb']]
    power.ASSUME['esc_idle_w'] = ESC_IDLE[boat]
    runs = [power.precharge(boat, v, c) for v in (v_low, v_max) for c in (cs[0], cs[-1])]
    lo, hi = min(r['v_check'] for r in runs), max(r['peak'] for r in runs)
    above(f'{boat}-precharge', boat, f'Precharge passes the firmware threshold with an empty pack and {ESC_IDLE[boat]:.0f} W idle load', f"ngspice, {b['rpc']} ohm, {b['wait']} s, largest capacitance", lo, 'V', b['need'],
          'E7: scope on the load side')
    out[f'{boat}_idle_ok'] = power.idle_allowed(boat, v_low)
    below(f'{boat}-inrush', boat, 'Inrush when the contactor closes', 'ngspice, 0.8 mohm cells', hi, 'A', b['rated'], 'E7: current probe or shunt')
    raw = power.precharge(boat, v_max, cs[1], False)
    out[f'{boat}_pre'] = (power.precharge(boat, v_max, cs[1]), raw)
    o = power.opening(boat, d['system']['currents']['main'][1], cs[0])
    below(f'{boat}-arc', boat, 'Arc time when the contactor opens at peak current', 'Arc 12 V + 3 V/mm, lead inductance 1 uH/m, smallest capacitance', 1e3 * o['arc_s'], 'ms', 1, 'E2: inspect contacts after 20 stops')
    out[f'{boat}_arc_mj'] = 1e3 * o['energy']
    jj, w, n = (power.ASSUME['rotor_pep'], 490, 1) if boat == 'pep' else (power.ASSUME['rotor_rb'], 420, 4)
    e = n * 0.5 * jj * w * w
    r = power.regen(boat, 20, e, cs[1])
    limit = {'pep': 75.0, 'roboboat': 25.2}[boat]
    below(f'{boat}-regen-volts', boat, f'Bus stays under the controller limit if braking is left on and the contactor opens ({e:.0f} J)', f"ngspice with {power.TVS[boat]['name']}, 20 A braking", r['v_peak'], 'V', limit,
          'EB4: spin down with the bus on a scope; settings read back before every event')
    below(f'{boat}-regen-tvs', boat, 'Surge clamp survives that energy', 'Pulse-width derated energy limit of the 5KP series', r['tvs_j'], 'J', power.tvs_energy_limit(r['width']), 'EB4')
    out[f'{boat}_regen_free'] = power.regen(boat, 20, e, cs[1], False)['v_peak']


def supplies(d, out):
    x = min((power.brownout(cell=c, short=s) for c in (0.8, 3.6) for s in (True, False)), key=lambda r: r['hold_min'])
    above('roboboat-brownout-computer', 'roboboat', 'Computer supply input while a thruster lead is shorted or all thrusters start', 'ngspice, weakest pack, 4700 uF behind a diode', x['hold_min'], 'V', 9.0, 'EB3: short one branch through its fuse with the computer logging')
    above('roboboat-brownout-kill', 'roboboat', 'Kill board supply in the same event', 'ngspice', x['vp_min'], 'V', 8.0, 'EB3')
    out['brown'] = power.brownout(cell=3.6, short=True)
    tab = {r['id']: r for r in elec.wire_table(d['roboboat'])}
    v5 = 5.2 - 5.0 * ((tab['H9']['r_mohm'] + tab['H10']['r_mohm']) * 1e-3 + 0.020) - 4.2 / (2 * math.pi * 30e3 * 300e-6)
    above('roboboat-5v-step', 'roboboat', '5 V at the computer after a 0.8 to 5 A step', 'Wire and plug resistance plus supply droop (30 kHz loop, 300 uF: assumed)', v5, 'V', 4.75, 'EB3: scope at the computer with stress-ng; add 1000 uF if under 4.9 V')
    # plugging in charges the supply capacitors through the small fuses: I2t = C V2 / 2R, everything in series counted
    for boat, name, ser, rating, c, ids in (('roboboat', 'kill board, 1000 uF', 'gPV', 5, 1.0e-3, ['P1', 'P3', 'P5', 'P4', 'P12', 'P13', 'K1a', 'K1b']), ('roboboat', 'computer hold-up, 4700 uF', 'gPV', 15, 4.7e-3, ['P1', 'P3', 'P5', 'P4', 'P12', 'H1', 'H2']),
                                            ('pep', 'kill board, 1000 uF, from the 12 V battery', 'ATO', 3, 1.0e-3, ['H2', 'H3', 'H4', 'H18', 'H8', 'H9'])):
        s_ = d[boat]['system']
        v, r_src = (s_['v12']['v_full'], s_['v12']['r_mohm'][0] * 1e-3) if boat == 'pep' else (s_['v_max'], s_['cells'] * power.ASSUME['cell_mohm'][0] * 1e-3 / 2)
        r = power.path(d[boat], ids)[0] + r_src + elec.FUSES[ser]['r_mohm'][rating] * 1e-3 + 0.010
        below(f"{boat}-plug-fuse-{rating}", boat, f'Plug-in current pulse through the {rating} A fuse ({name}), share of its melting I2t', 'C V2 / 2R with 10 mohm capacitor resistance', 100 * c * v ** 2 / 2 / r / elec.fuse_i2t(ser, rating), '%', 22,
              'E4')
    # coil pull-in, hot coil (80 C, resistance +24 %), lowest supply
    v12 = d['pep']['system']['v12']
    r12 = v12['r_mohm'][2] * 1e-3 + power.path(d['pep'], ['H2', 'H3', 'H4', 'H18', 'H8', 'H9'])[0] + 0.045
    for boat, vs, rc, r5, vp in (('pep', v12['v_low'] - 0.4 - r12 * 5.5, 26, 0, 8.5), ('roboboat', 14.0 - 0.4, 80, 22, 8.0)):
        above(f'{boat}-pull-in', boat, 'Hot contactor still pulls in at the lowest supply voltage' + (' (12 V battery nearly empty, pump running)' if boat == 'pep' else ''), 'Coil voltage divided by the pull-in voltage scaled with copper resistance', vs * rc * 1.24 / (rc * 1.24 + r5) / (vp * 1.24), 'x', 1.0, 'E2 with a warm coil and 14.0 V')
    # shared return: controller ground against kill-board ground
    for boat, w, i in (('roboboat', 'T1b', 13),):                   # PEP: the throttle crosses an optocoupler, the two grounds are not joined
        t = {r['id']: r for r in elec.wire_table(d[boat])}[w]
        below(f'{boat}-ground-shift', boat, 'Ground shift between kill board and controller at peak current', 'Return wire plus 1 mohm of joints, times 2 for ripple', 2 * i * (t['r_mohm'] + 1) * 1e-3, 'V', 0.8, 'EB3: scope across the two grounds')
    # compass: a current pair 30 mm apart to the deck switch (PEP) and a 0.15 x 0.15 m loop in the battery box (RoboBoat); earth field 20 uT horizontal
    dist = math.hypot(270, 130) / 1000
    out['compass'] = {'pep apart': math.degrees(math.atan(2e-7 * d['pep']['system']['currents']['main'][0] * 0.030 / dist ** 2 / 20e-6)),
                      'pep twisted': math.degrees(math.atan(2e-7 * d['pep']['system']['currents']['main'][0] * 0.003 / dist ** 2 / 20e-6)),
                      'roboboat cruise': math.degrees(math.atan(2e-7 * 5 * 0.0225 / 0.42 ** 3 / 20e-6)), 'roboboat full': math.degrees(math.atan(2e-7 * 44 * 0.0225 / 0.42 ** 3 / 20e-6))}
    below('pep-compass', 'pep', 'Compass error from the deck-switch leads at cruise, leads twisted (3 mm)', 'Dipole field of a current pair at the mast, 20 uT horizontal earth field', out['compass']['pep twisted'], 'deg', 5, 'EW1: compass-motor calibration, current against heading')


def two_sides(d, out):
    """PEP: 50 V side and 12 V side share no conductor. Insulation, isolated signals, own battery, servo supply, the 55.5 V limit."""
    s, v12 = d['system'], d['system']['v12']
    path = elec.bridges(d)
    below('pep-isolation', 'pep', 'Conductive paths between the 50 V side and the 12 V side', 'Shortest-path search over all wires and parts; a part conducts between all its pins unless its insulation is listed', len(path), 'joints', 0.001,
          'Meter between the two negatives and the two positives, before every event')
    ohm, out['barriers'] = isolator.leakage()
    out['leak'] = ohm
    above('pep-judge-meter', 'pep', 'Reading between the two negatives with a multimeter, dry boat', 'Lowest data-sheet insulation of the contactor, precharge relay, optocouplers and I2C isolator in parallel', ohm / 1e6, 'Mohm', 1.0, 'EB8')
    below('pep-limit-steady', 'pep', 'Highest steady voltage at any point of the boat', '12 cells at 4.2 V; regeneration set to 0; the 12 V side does not add to it', s['v_max'], 'V', 55.5, 'Meter at the main fuse with full packs')
    o = power.opening('pep', s['currents']['main'][1], power.ASSUME['c_esc_pep'][0], dt=1e-8)
    w = o['wave']
    spike = w[:, 2] + 12 + 1.5e3 * w[:, 0]
    out['spike'] = (float(spike.max()), float(w[spike > 55.5, 0].max() if (spike > 55.5).any() else 0))
    below('pep-limit-switching', 'pep', f"Voltage at the contactor in the {1e6 * out['spike'][1]:.0f} microseconds of breaking peak current", 'Arc 12 V + 3 V/mm on top of the switched bus, smallest capacitance', spike.max(), 'V', 55.5, 'E7: scope across the contactor')
    c = out['corners'] = isolator.corners()
    verify('Optocoupler model, fall time into 100 ohm at 2 mA', 'EL817 data sheet, 3 us typical, 18 us at most', 1e6 * c['speed']['fall'], 3.0, 50)
    below('pep-throttle-width', 'pep', 'Throttle pulse width changed by the optocoupler, worst corner', 'ngspice: transfer ratio 100 to 400 %, 1 to 4.5 times typical delay, -10 to 60 C, 1 and 2 ms pulses', 1e6 * c['thr_err'], 'us', 50, 'E1: read the pulse in VESC Tool, then run its throttle calibration')
    below('pep-throttle-dead', 'pep', 'Throttle line with the controller 5 V missing', 'ngspice', c['thr_no_supply'], 'V', isolator.VIL_VESC, 'E1')
    above('pep-permit-level', 'pep', 'Permission pulse at the receiver behind two optocouplers, high level', 'ngspice, same corners; ESP32 needs 75 % of 3.3 V', c['per_high'], 'V', isolator.VIH_ESP, 'E10')
    lo, hi = min(x['charged'] for x in c['levels']), max(x['charged'] for x in c['levels'])
    below('pep-bus-charged', 'pep', f'Bus voltage at which the receiver reads "precharged" ({lo:.0f} to {hi:.0f} V)', 'ngspice: transfer ratio, zener 5 %, 12 V supply 10.2 to 14.2 V, -10 to 60 C', hi, 'V', 36.0, 'EB5')
    live = [x['live'] for x in c['levels']]
    below('pep-bus-live', 'pep', f'Bus voltage from which a welded contactor is seen ({min(live):.0f} to {max(live):.0f} V)', 'same', max(live), 'V', 0.5 * s['v_low'], 'E9')
    rows = out['iso_faults'] = isolator.single_faults()
    bad = [r for r in rows if not r['stops'] and 'a welded contactor is not seen' in r['lost']]
    below('pep-isolator-faults', 'pep', f'{len(rows)} single faults on the isolator board: boat runs and a welded contactor stays unseen', 'Fault injected into the board netlist, ngspice', len(bad), 'unsafe', 0.001, 'Pre-launch check, steps 5 to 7')
    mon = (s['v_low'] - 5.1 - 1.2) / isolator.part(d, 'RD1') * 1e3
    above('pep-monitor-supply', 'pep', 'Supply current for the battery monitor with empty main packs', '3.3 kohm, optocoupler light and 5.1 V zener; ISO1540 and INA228 take 7.9 mA at most', mon, 'mA', 7.9, 'EB8: 5.0 to 5.2 V at the monitor')
    # 12 V battery
    b = build.power_budget(d)[1]
    out['aux'] = b
    below('pep-12v-energy', 'pep', f"12 V battery used in {v12['hours']} h with {v12['pump_minutes']} min of pumping ({b['aux_need_wh']:.0f} of {b['aux_have_wh']:.0f} Wh)", 'Load table with supply losses', 100 * b['aux_need_wh'] / b['aux_have_wh'], '%', 100 * v12['usable'], 'EB9: two hours on the bench')
    x = out['stall'] = isolator.supply(d, v12['v_low'], v12['r_mohm'][2] * 1e-3)
    short = out['servo_short'] = [isolator.supply(d, r, m, 'short', 0.2) for r, m in ((v12['v_low'], .1), (13.2, .04))]
    below('pep-12v-current', 'pep', '12 V battery current with the servo stalled, the pump running and everything on', 'ngspice, nearly empty battery of 100 mohm', x['steady'], 'A', v12['i_max'], 'EB9: hold the rudder by hand at full command')
    below('pep-12v-peak', 'pep', 'Same, with the servo reversing at full speed and the pump starting (under 50 ms)', 'same; the battery allows 24 A for 2 s', x['peak'], 'A', v12['i_peak_2s'], 'EB9')
    above('pep-brownout-autopilot', 'pep', 'Autopilot supply in that event', 'same', x['fc_min'], 'V', 7.0, 'EB9: autopilot log, no reset')
    above('pep-brownout-kill', 'pep', 'Kill board supply in that event', 'same', x['kill_min'], 'V', 8.0, 'EB9')
    t = {r['id']: r for r in elec.wire_table(d)}
    vs = 8.4 - 7.0 * (t['H16']['r_mohm'] + t['H17']['r_mohm']) * 1e-3
    out['servo_v'] = vs
    tq = (35 + (45 - 35) * (vs - 6) / 2.4) * 0.0980665 * isolator.SERVO['gear']
    above('pep-servo-torque', 'pep', f'Rudder torque at the end of the servo wire ({vs:.1f} V at 7 A), against a stalled rudder at 12 m/s', 'Servo data sheet between 6 and 8.4 V, 1.5:1 linkage; load from the structure track', tq, 'N m', 5.03, 'EB9: spring scale on the tiller')
    duty = json.loads((HERE / 'out/servo_duty.json').read_text())
    p = {k: isolator.servo_power(v, float(k.split()[0])) for k, v in duty.items() if 'alpha' in v}
    out['duty'] = duty
    out['servo_w'] = (min(a for a, _ in p.values()), max(a for a, _ in p.values()), max(m for _, m in p.values()))
    below('pep-servo-average', 'pep', 'Average servo power while damping roll in beam chop', 'Rudder record from the seakeeping model, 6 and 10 m/s, 0.05 and 0.10 m waves; dc motor model, without rotor inertia', out['servo_w'][1], 'W', next(l[2] for l in d['loads'] if l[0] == 'rudder servo'), 'EB9 and EW2: supply current log')


def gates(out):
    v = gatedrive.board()
    s, cases = gatedrive.survey(v)
    old, _ = gatedrive.survey(dict(cp=470e-9, cs=220e-9, rb=100e3, rup=2200, cp3=470e-9, cs3=220e-9, rb3=100e3, rup3=2200), full=False)
    for which, name in (('main', 'contactor'), ('pre', 'precharge relay')):
        x = s[which]
        below(f'gate-plug-{which}', 'both', f'Plugging in the battery cannot switch the {name}: coil current', 'ngspice: 9 to 17 V, 1 us to 0.1 s rise, C +-20 %, -10 to 60 C, lowest-threshold transistor', 1e3 * x['coil_a'], 'mA',
              round(1e3 * x['hold_a'], 1), 'E4: plug in 20 times with everything released')
    below('gate-plug-volts', 'both', 'Gate peak at plug-in stays under the lowest threshold of a hot IRLZ44N', 'same', s['main']['plug']['peak_v'], 'V', s['main']['vth_min'], 'E4')
    re_ = [gatedrive.replug(v, 17, on, off, r, which=w, kc=1.2, ks=0.8, kr=1.01, temp=60) for on, off, r in ((0.03, 0.03, 24), (0.002, 0.1, 24), (0.002, 0.06, 70)) for w in ('main',)]
    below('gate-replug', 'both', 'Six quick re-plugs in a row: gate peak', 'ngspice, 2 to 30 ms contact, 30 to 100 ms gap, discharge 24 to 70 ohm', max(float(r[1].max()) for r in re_), 'V', s['main']['vth_min'], 'E4')
    dyn = gatedrive.dynamics(v)
    m = [x for x in dyn if x['drive'] == 'main']
    above('gate-run', 'both', 'Gate voltage while running, worst corner at 9 V', 'ngspice', min(x['run_v'] for x in m), 'V', 4.0, 'E2: scope on the gate')
    below('gate-off', 'both', 'Coil current gone after the last edge, worst corner', 'ngspice: 17 V, C +20 %, 60 C, lowest threshold', 1e3 * max(x['coil_off_s'] for x in dyn), 'ms', 100, 'E4: hold the receiver in reset')
    out.update(gate=s, gate_old=old, gate_cases=cases, coil_off=max(x['coil_off_s'] for x in dyn), ride=min(x['ride_s'] for x in m))
    out['gate_waves'] = {n: gatedrive.plug_in(vv, 17, 1e-4, kc=1.2, ks=0.8, kr=1.01, temp=60) for n, vv in (('first design', dict(cp=470e-9, cs=220e-9, rb=100e3, rup=2200)), ('now', v))}


def firmware_times():
    """Cut-off times of the real receiver and transmitter programs, from the firmware's own test bench."""
    p = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-s', 'tests/test_firmware_boards.py', '-k', 'cut_times or crash_red or pep_needs or gate_drive'], cwd=ROOT / 'software', capture_output=True, text=True)
    t = p.stdout
    f = lambda pat: float(re.search(pat, t).group(1)) / 1e3
    return dict(stop=f(r'STOP pressed to last edge: \d+\.\.(\d+) ms'), dead=max(f(r'transmitter dead: \d+\.\.(\d+) ms'), 0.750), red=f(r'latched in (\d+) ms'),
                withdrawn=f(r'permission withdrawn: open in (\d+) ms'), silent=f(r'autopilot silent: (\d+) ms'), hung=f(r'autopilot hung: (\d+) ms'), ok='failed' not in t)


def stop_times(out):
    fw = firmware_times()
    out['fw'] = fw
    check('gate-firmware-tests', 'both', 'Firmware tests that read the board values pass', 'pytest on the receiver and transmitter programs', 0 if fw['ok'] else 1, 'failures', '<= 0 failures', 0 if fw['ok'] else -1, fw['ok'], 'E4')
    tail = {b: out['coil_off'] + RELEASE[b] for b in RELEASE}
    out['stops'] = rows = []
    for b in ('pep', 'roboboat'):
        x = [('Red button on the boat', [('coil', 0.060), ('contactor', RELEASE[b])]),
             ('STOP on the handheld', [('radio and logic', fw['stop']), ('coil', out['coil_off']), ('contactor', RELEASE[b])]),
             ('Handheld dead or out of range', [('radio and logic', fw['dead']), ('coil', out['coil_off']), ('contactor', RELEASE[b])]),
             ('Receiver program hangs', [('radio and logic', 0.0), ('coil', out['coil_off']), ('contactor', RELEASE[b])]),
             ('STOP with a welded contactor', [('radio and logic', fw['stop']), ('controller timeout', ESC_TIMEOUT[b])])]
        if b == 'pep':
            x += [('Navigation data bad', [('detection', 0.75), ('radio and logic', fw['withdrawn']), ('coil', out['coil_off']), ('contactor', RELEASE[b])]),
                  ('Autopilot resets', [('radio and logic', fw['silent']), ('coil', out['coil_off']), ('contactor', RELEASE[b])]),
                  ('Autopilot program hangs', [('radio and logic', fw['hung']), ('coil', out['coil_off']), ('contactor', RELEASE[b])]),
                  ('Rudder servo supply fails', [('detection', 0.041), ('radio and logic', fw['silent']), ('coil', out['coil_off']), ('contactor', RELEASE[b])]),      # 1000 uF from 8.4 to 6.2 V at 54 mA
                  ('Main disconnect opened', [('detection', 0.010), ('radio and logic', fw['silent']), ('coil', out['coil_off']), ('contactor', RELEASE[b])])]
        for name, parts in x:
            total = sum(p[1] for p in parts)
            rows.append((b, name, parts, total))
            below(f"{b}-stop-{re.sub('[^a-z]+', '-', name.lower())}", b, f'{name}: thrust off', 'Firmware test bench, ngspice coil decay, data-sheet release', total, 's', 1.0,
                  {'Red button on the boat': 'E1', 'STOP on the handheld': 'E2', 'Handheld dead or out of range': 'E3'}.get(name, 'E4' if 'Receiver' in name else 'E9: pull the coil plug high, press STOP, wheels free' if 'welded' in name else 'Pre-launch check, step 7' if 'servo' in name or 'disconnect' in name else 'E10: unplug GNSS; halt the autopilot in the debugger'))


def servo_loss(out):
    total = next(t for b, n, _, t in out['stops'] if n == 'Rudder servo supply fails')
    cut = out['duty']['lost, react 0.5']
    none = out['duty']['lost, react None']
    below('pep-servo-loss', 'pep', f"Servo supply lost at 10 m/s in 0.10 m beam chop: thrust off before the tested limit of 0.5 s (roll then peaks at {max(x['peak'] for x in cut):.0f} degrees; without a cut {sum(x['capsize'] for x in none)} of {len(none)} runs capsize)",
          'Seakeeping model with the rudder let go, six runs each; stop time from above', total, 's', 0.5, 'Pre-launch check, step 7; EW2')


def board_faults(out, reuse):
    data = fmea.collect(reuse)
    out['fmea'] = data
    for b in fmea.COIL:
        rows = data[b] + data['wires'][b]
        bad = [r for r in rows if r.get('verdict') == 'UNSAFE' or 'error' in r]
        check(f'{b}-single-faults', b, f'{len(rows)} single faults on the kill board and its wires: thrust still stops, by handheld and by red button', 'Fault injected into the board netlist, ngspice', len(bad), 'unsafe', '<= 0 unsafe', -len(bad), not bad,
              'E5 and the pre-launch check')
        wet = [r['ohm'] for r in data['water'][b] if r['closes'] or 'NONE' in (r['stop'], r['button'])]
        lim = max(wet) if wet else 0
        check(f'{b}-water', b, 'Bare board under a water film: leakage at which it can switch on or fail to stop', 'Leakage from 12 V to all gate nets at once', lim, 'ohm', '<= 1e4 ohm (assumed tap-water film)', (1e4 - lim) / 1e4, lim <= 1e4, 'E11: mist the coated board, everything released')


def heat(out):
    rows = thermal.roboboat()
    out['heat'] = rows
    pick = lambda box, fin, load: next(r for r in rows if (r['box'], r['finish'], r['load']) == (box, fin, load))
    for box, name in (('case', 'Computer case'), ('battery_box', 'Battery box')):
        for fin, tag in (('black case', 'black'), ('white, 2 years old', 'white')):
            r = max((pick(box, fin, l) for l in ('typical', 'peak')), key=lambda r: r['air'])
            below(f'roboboat-heat-{box}-{tag}', 'roboboat', f'{name}, {fin}: inside air in full sun at 30 C, highest load', 'Lumped network, 1 m/s wind, sun at 60 degrees', r['air'], 'C', 60, 'EB6: closed case in the sun for 2 h with loggers')
    r = pick('case', 'white, 2 years old', 'typical')
    below('roboboat-heat-computer', 'roboboat', 'Raspberry Pi processor, white case, vision load (6 W)', 'Case air plus the active cooler (3.6 K/W from the Raspberry Pi test)', r['cpu'], 'C', 80, 'EB6 with the vision program running')
    below('roboboat-heat-computer-full', 'roboboat', 'Raspberry Pi processor, white case, 100 % load for an hour (10.6 W)', 'same', pick('case', 'white, 2 years old', 'peak')['cpu'], 'C', 80, 'EB6 with stress-ng')
    below('roboboat-heat-router', 'roboboat', 'Boat router inside the case', 'Case air against the 0 to 40 C rating', r['air'], 'C', 40, 'EB6; or move it under the camera shade')
    t, y = thermal.pep()
    out['pep_heat'] = (t, y)
    below('pep-heat-case', 'pep', 'Electronics case under the hatch: 30 min in the sun, race, 15 min closed', 'Transient network with 310 W of motor and controller heat in the hull', y[2].max(), 'C', 60, 'EB6 and EW2')


def radios(out):
    out['radio'] = {}
    for b, x in radio.BOATS.items():
        for link, need in (('kill link 915 MHz', 10), ('RC 2.4 GHz, 50 Hz', 10), ('WiFi 5.8 GHz, 6 Mbit/s', 10)):
            m = min(radio.margin(link, d, x['h']) for d in np.geomspace(10, x['range_m'], 40))
            above(f"{b}-radio-{link.split()[0].lower()}", b, f"{link}: worst margin out to {x['range_m']} m", 'Two-ray over fresh water, 10 to 13 dB body, aim and polarisation loss', m, 'dB', need,
                  'E8: range walk' if 'kill' in link else 'EW1: link statistics at twice the range')
            out['radio'][b, link] = radio.reach(link, x['h'], 10)[0]
    below('radio-psd', 'both', 'Kill link power density', '22 dBm over 500 kHz plus 3 dB ripple; 47 CFR 15.247(e)', radio.psd_check(), 'dBm/3kHz', 8, 'Buy boards with an FCC ID that covers 500 kHz')


def main():
    out, boats = {}, {b: elec.load(b) for b in ('pep', 'roboboat')}
    out['bench'] = benchmarks()
    seeded_mistakes()
    for b, d in boats.items():
        wiring(b, d, out)
        switching(b, d, out)
    supplies(boats, out)
    two_sides(boats['pep'], out)
    gates(out)
    stop_times(out)
    servo_loss(out)
    board_faults(out, '--fresh' not in sys.argv)
    heat(out)
    radios(out)
    h = hashlib.sha256(b''.join((ROOT / p).read_bytes() for p in ('pep/design.yaml', 'roboboat/design.yaml', 'pep/electrical/netlist.yaml', 'roboboat/electrical/netlist.yaml', 'shared/electrical/kill_board.yaml', 'pep/electrical/isolator.yaml'))).hexdigest()[:16]
    import report
    rec, limits = report.write(CHECKS, VERIFY, out, boats)
    (HERE / 'results.json').write_text(json.dumps(dict(track='electrical', design_hash=h, checks=CHECKS, verification=VERIFY, recommendations=rec, limits=limits), indent=1) + '\n')
    for c in CHECKS:
        print('ok  ' if c['pass'] else 'FAIL', c['id'], c['value'], c['unit'], c['criterion'], f"{100 * c['margin']:.0f} %")
    for v in VERIFY:
        print('ok  ' if v['pass'] else 'FAIL', v['case'], v['error_pct'], '%')
    return out


if __name__ == '__main__':
    main()
