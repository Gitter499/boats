"""Power circuits of both boats: precharge, contactor opening, regeneration, brown-out, dead shorts.

Wire resistances come from the two netlists. Values nobody publishes are in ASSUME with the range that is swept.
"""
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / 'shared/electrical')]
import elec
import spice

ASSUME = dict(
    cell_mohm=(0.8, 1.5, 3.6),        # strongest fresh pack (1 kHz value of high-C cells), typical, weak or cold (dc). Vendor publishes none
    c_esc_pep=(1e-3, 2.2e-3, 4e-3),   # motor controller input capacitance
    c_esc_rb=(220e-6, 470e-6, 1e-3),  # each of four
    esr=0.010, contact=0.0004, xt90=0.0004, uh_per_m=1.0,
    esc_idle_w=3.0,                   # draws from the precharge resistor as soon as it wakes up
    rotor_pep=1.3e-3, rotor_rb=3e-5)  # kg m2: 80100 can, 1 kg at 36 mm; U5 with entrained water. Both estimates


def path(d, ids):
    rows = {r['id']: r for r in elec.wire_table(d)}
    return sum(rows[i]['r_mohm'] for i in ids) * 1e-3, sum(rows[i]['length_m'] for i in ids)


def rpc(boat):
    return float(re.search(r'([\d.]+) ohm', elec.load(boat)['parts']['RPC']['desc'])[1])


WAKE = 6.0      # V, the controller's converter starts here and then draws constant power
BOATS = {'pep': dict(src=['P1', 'P2', 'P3', 'P4', 'P6'], load=['P5', 'P7'], fuse=('JJN', 80), rpc=rpc('pep'), wait=1.5, need=34.0, bleed=1500, weld=12.0, rated=200, idle=1),
         'roboboat': dict(src=['P1', 'P3', 'P4', 'P5'], load=['P7', 'T1a', 'T1b'], fuse=('MRBF', 40), rpc=rpc('roboboat'), wait=1.0, need=10.0, bleed=470, weld=5.0, rated=200, idle=4)}


def source(boat, cell):
    """Loop resistance and inductance from cells to contactor. RoboBoat: two packs in parallel, each with its own fuse and leads."""
    d, b = elec.load(boat), BOATS[boat]
    r, l = path(d, b['src'])
    f = elec.FUSES[b['fuse'][0]]['r_mohm'][b['fuse'][1]] * 1e-3
    n = d['system']['cells']
    if boat == 'pep':
        return n * cell * 1e-3 + r + f + 3 * ASSUME['xt90'] + ASSUME['contact'], l * ASSUME['uh_per_m'] * 1e-6
    r4 = path(d, ['P4'])[0]
    return (n * cell * 1e-3 + r - r4 + f + ASSUME['xt90']) / 2 + r4 + ASSUME['contact'], l * ASSUME['uh_per_m'] * 1e-6 / 1.5


def idle_allowed(boat, volts, need=None):
    """Largest constant-power load on the bus, W, with which precharge still reaches the firmware's threshold. The tight spot can be the end or the wake-up:
    a constant-power load that starts at a low voltage can hold the bus down there for good."""
    b = BOATS[boat]
    n = need or b['need']
    return min(((volts - v) / b['rpc'] - v / b['bleed']) * v for v in (WAKE, n))


def precharge(boat, volts, c, precharged=True):
    """Relay on for the firmware's wait, then the main contactor closes. Returns bus voltage at the check and the inrush peak."""
    b = BOATS[boat]
    rs, ls = source(boat, ASSUME['cell_mohm'][0])
    rl, ll = path(elec.load(boat), b['load'])
    t1 = b['wait'] if precharged else 0.001
    lines = f"""Vb s 0 {volts}
Rs s a {rs}
Ls a k {ls} ic=0
Vm k k1 0
Sk k1 bus ctl 0 SK
.model SK SW(VT=0.5 VH=0.1 RON={ASSUME['contact']} ROFF=1e9)
Vc ctl 0 PWL(0 0 {t1} 0 {t1 + 1e-6} 1)
Rl bus e {rl + ASSUME['esr'] / b['idle']}
Le e e1 {ll * ASSUME['uh_per_m'] * 1e-6 / b['idle']} ic=0
C1 e1 0 {c} ic=0
Bi e1 0 I = v(e1) > {WAKE} ? {ASSUME['esc_idle_w']}/v(e1) : 0.2*v(e1)/{WAKE}
Rb bus 0 {b['bleed']}
""" + (f"Rp k bus {b['rpc']}\n" if precharged else '')
    t, s = spice.run(lines, ['v(bus)', 'i(Vm)'], t1 + 0.004, 2e-4 if precharged else 2e-6, 2e-4 if precharged else 2e-6)
    if precharged:                                                  # fine steps only around the closing
        v_check = float(np.interp(t1 - 1e-3, t, s['v(bus)']))
        dv = volts - v_check
        lines2 = lines.replace(f"PWL(0 0 {t1} 0 {t1 + 1e-6} 1)", 'PWL(0 0 1u 0 2u 1)').replace(f'C1 e1 0 {c} ic=0', f'C1 e1 0 {c} ic={v_check}')
        t2, s2 = spice.run(lines2, ['v(bus)', 'i(Vm)'], 0.004, 2e-6, 2e-6)
        return dict(v_check=v_check, dv=dv, peak=float(s2['i(Vm)'].max()), spark_j=0.5 * c * dv ** 2, wave=(t, s), close=(t2, s2))
    return dict(v_check=0.0, dv=volts, peak=float(s['i(Vm)'].max()), spark_j=0.5 * c * volts ** 2, wave=(t, s), close=(t - t1, s))


def opening(boat, amps, c, speed=0.5, dt=2e-8):
    """Contact opens under load. Arc voltage 12 V + 3 V/mm of gap (copper alloy in air, no magnetic blowout: conservative), gap grows at `speed` m/s.
    The controller capacitors carry the motor current, so the arc only has to use up the energy of the battery leads."""
    volts = elec.load(boat)['system']['v_max']
    rs, ls = source(boat, ASSUME['cell_mohm'][1])
    i, v, t, e = amps, volts - amps * rs, 0.0, 0.0
    trace = []
    while i > 0 and t < 0.02:
        arc = 12 + 3e3 * speed * t
        trace.append((t, i, v))
        e += arc * i * dt
        i += (volts - rs * i - arc - v) / ls * dt
        v = max(v + (i - amps) / c * dt, 0)
        t += dt
    return dict(energy=e, arc_s=t if i <= 0 else math.inf, closed_form_s=ls * amps / 12, wave=np.array(trace[::20]))


TVS = {'pep': dict(vbr=67.8, rd=0.45, name='5KP58A'), 'roboboat': dict(vbr=21.1, rd=0.048, name='5KP18A')}   # midpoint breakdown and slope to the 8/20-type clamp point


def regen(boat, amps, energy, c, tvs=True):
    """Contactor open while the controllers push braking current into their own capacitors until the rotor energy is used up."""
    v0 = elec.load(boat)['system']['v_max']
    k = TVS[boat]
    net = f"""C1 bus 0 {c} ic={v0}
Rb bus 0 {BOATS[boat]['bleed']}
Ce en 0 1 ic=0
Rce en 0 1e9
Bp 0 en I = v(en) < {energy} ? {amps}*v(bus) : 0
Bi 0 bus I = v(en) < {energy} ? {amps} : 0
""" + (f"Bz bus 0 I = v(bus) > {k['vbr']} ? (v(bus)-{k['vbr']})/{k['rd']} : 0\n" if tvs else '')
    t, s = spice.run(net, ['v(bus)'], 0.2, 2e-5, 2e-5)
    v = s['v(bus)']
    i = np.clip((v - k['vbr']) / k['rd'], 0, None) if tvs else 0 * v
    heat = float(np.trapezoid(v * i, t))
    width = float(np.sum(np.diff(t)[i[1:] > 0.5 * max(i.max(), 1e-9)])) if i.max() > 0 else 0
    return dict(v_peak=float(v.max()), tvs_j=heat, width=width, wave=(t, v))


def tvs_energy_limit(width):
    """5KP: 5000 W for 10/1000 us, pulse rating falls with the square root of the width (data-sheet curve)."""
    return 5000 * math.sqrt(1e-3 / max(width, 1e-5)) * max(width, 1e-5) * 1.4


def brownout(cell=3.6, soc_v=3.5, short=True):
    """RoboBoat bus while thruster fuse FB1 clears a dead short at the controller, or during a full-thrust step. Does the computer supply hold?"""
    d = elec.load('roboboat')
    rs, ls = source('roboboat', cell)
    rb, lb = path(d, ['P7', 'T1a', 'T1b'])
    rb += elec.FUSES['gPV']['r_mohm'][20] * 1e-3
    i2t = elec.fuse_i2t('gPV', 20, worst=True)
    rh, _ = path(d, ['P12', 'H1', 'H2'])
    net = f"""Vb s 0 {4 * soc_v}
Rs s a {rs}
Ls a bus {ls} ic=0
Cb bus nb 1410u ic={4 * soc_v}
Rcb nb 0 {ASSUME['esr'] / 3}
Il bus 0 PWL(0 5 0.005 5 0.0051 {45 if short else 62} 1 {45 if short else 62})
Rh bus h {rh + 0.005}
Dh h hold DS
.model DS D(IS=20u N=1.05 RS=0.01)
Ch hold 0 4700u ic={4 * soc_v - 0.3}
Bp hold 0 I = v(hold) > 5 ? 20/v(hold) : 0
Bk bus kb V = 0
Dk kb vp DS
Ck vp 0 1000u ic={4 * soc_v - 0.3}
Bc vp 0 I = v(vp)/102 + 1.3/max(v(vp),4)
""" + (f"""Rb bus f {rb}
Lb f g {lb * 1e-6} ic=0
Sf g 0 on 0 SF
.model SF SW(VT=0.5 VH=0.01 RON=0.0005 ROFF=1e6)
Bq 0 q I = i(Lb)*i(Lb)
Cq q 0 1 ic=0
Rq q 0 1e9
Bon on 0 V = (time > 0.005) && (v(q) < {i2t}) ? 1 : 0
""" if short else '')
    t, s = spice.run(net, ['v(bus)', 'v(hold)', 'v(vp)'] + (['i(Lb)'] if short else []), 0.03, 5e-6, 5e-6)
    return dict(bus_min=float(s['v(bus)'].min()), hold_min=float(s['v(hold)'].min()), vp_min=float(s['v(vp)'].min()), peak=float(s['i(Lb)'].max()) if short else 0.0, wave=(t, s))


def short_circuit(volts, r, l, i2t_clear, t_end=0.5):
    """RL fault with a fuse that clears after i2t_clear. Returns prospective current, let-through I2t, clearing time (closed form, bisection)."""
    ip, tau = volts / r, l / r

    def let(t):
        x = t / tau
        return ip ** 2 * tau * (x - 1.5 + 2 * math.exp(-x) - 0.5 * math.exp(-2 * x))
    lo, hi = 0.0, 1e3
    for _ in range(200):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if let(m) < i2t_clear else (lo, m)
    return ip, lo


T_DAMAGE, T_HOT = 250.0, 90.0                                       # C: short-time limit of silicone insulation on copper, and the wire's temperature before the fault


def fused_wires(boat):
    """Every fused wire: for all fault currents from 1.35 x rating up to the strongest short, does the fuse clear first?"""
    d = elec.load(boat)
    rs, _ = source(boat, ASSUME['cell_mohm'][0])
    i_max = d['system']['v_max'] / rs
    out = []
    for w in d['wires']:
        if not w['fuses']:
            continue
        fs = [d['parts'][f] for f in w['fuses']]
        ser, rating = fs[0]['series'], fs[0]['rating_a']
        n = len(fs)
        worst, at = np.inf, 0
        for a in np.geomspace(1.35 * rating * n, max(i_max, 3 * rating), 25):
            tf = elec.fuse_time(ser, rating, a / n, worst=True)
            td = elec.wire_damage_time(w['awg'], a, T_DAMAGE, T_HOT) if a < 40 * rating * n and tf > 0.2 else elec.wire_i2t(w['awg'], T_HOT, T_DAMAGE) / a ** 2
            if td / tf < worst:
                worst, at = td / tf, a
        t_ss = elec.wire_temp(w['awg'], 1.35 * rating * n, d['system']['ambient_wire_c'], bundle=w['bundle'])
        out.append(dict(id=w['id'], awg=w['awg'], fuse=w['fuse'], ratio=float(min(worst, 1e6)), at_a=float(at), t_overload=t_ss))
    return out


def fault_points(boat):
    """Dead shorts at named places with the strongest and the weakest pack. Prospective current against the fuse's breaking capacity."""
    d = elec.load(boat)
    v = d['system']['v_max']
    rows = []
    if boat == 'pep':
        pts = [('across the main fuse outlet', ['P1', 'P2', 'P6'], [], ('JJN', 80, 125), 8), ('at the deck switch', ['P1', 'P2', 'P3', 'P6'], [], ('JJN', 80, 125), 8),
               ('at the motor controller input', ['P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7'], [], ('JJN', 80, 125), 8),
               ('at the precharge relay', ['P1', 'P2', 'P3', 'P4', 'P6', 'H1', 'C1'], [('gPV', 10)], ('gPV', 10, 1000), 18)]
        n_par = 1
    else:
        pts = [('at one pack fuse outlet', ['P1', 'P5'], [], ('MRBF', 40, 16.8), 8), ('at a 20 A holder outlet', ['P1', 'P3', 'P5', 'P4', 'P7'], [('gPV', 20)], ('gPV', 20, 1000), 12),
               ('at an aft controller', ['P1', 'P3', 'P5', 'P4', 'P9', 'T3a', 'T3b'], [('gPV', 20)], ('gPV', 20, 1000), 12),
               ('at a forward controller', ['P1', 'P3', 'P5', 'P4', 'P7', 'T1a', 'T1b'], [('gPV', 20)], ('gPV', 20, 1000), 12),
               ('at the computer case', ['P1', 'P3', 'P5', 'P4', 'P12', 'H1', 'H2'], [('gPV', 15)], ('gPV', 15, 1000), 14)]
        n_par = 2
    for name, ids, extra, (ser, rating, at_v), awg in pts:
        for label, cell in zip(('strong', 'typical', 'weak'), ASSUME['cell_mohm']):
            f0, r0 = BOATS[boat]['fuse']
            main = elec.FUSES[f0]['r_mohm'][r0] * 1e-3
            pack_ids = [i for i in ids if boat == 'roboboat' and i in ('P1', 'P3', 'P5')]
            rest = [i for i in ids if i not in pack_ids]
            packs = 1 if name == 'at one pack fuse outlet' else n_par
            r_pack = d['system']['cells'] * cell * 1e-3 + main + (path(d, pack_ids)[0] if pack_ids else 0) + (3 if boat == 'pep' else 1) * ASSUME['xt90']
            r, length = path(d, rest) if rest else (0, 0.3)
            r = r_pack / packs + r + sum(elec.FUSES[s]['r_mohm'][k] * 1e-3 for s, k in extra) + ASSUME['contact'] * (boat == 'roboboat' and packs == 2)
            l = max(length + 0.3, 0.3) * ASSUME['uh_per_m'] * 1e-6
            i2t = elec.fuse_i2t(ser, rating, worst=True)
            ip, tc = short_circuit(v, r, l, i2t)
            brk = elec.FUSES[ser]['interrupt']
            cap = float(np.interp(at_v if ser == 'MRBF' else v, sorted(brk), [brk[k] for k in sorted(brk)]))
            rows.append(dict(boat=boat, where=name, pack=label, amps=ip, clear_ms=1e3 * tc, i2t=i2t, wire_c=elec.wire_t_after(awg, i2t, T_HOT), capacity=cap, fuse=f'{ser} {rating}', r=r, l=l,
                             backup_i2t=elec.fuse_i2t(f0, r0, worst=True) * packs ** 2))
    own = d['system'].get('v12')
    for name, ids, chain, awg in (('on the 12 V side, at the fuse block', ['H2', 'H3', 'H4', 'H18'], [15], 14), ('on the 12 V side, at the servo supply', ['H2', 'H3', 'H4', 'H18', 'H12', 'H13'], [15, 7.5], 16)) if own else ():
        for label, rb in zip(('strong', 'typical', 'weak'), own['r_mohm']):
            r, length = path(d, ids)
            r += rb * 1e-3 + sum(elec.FUSES['ATO']['r_mohm'][k] for k in chain) * 1e-3
            i2t = elec.fuse_i2t('ATO', chain[-1], worst=True)
            ip, tc = short_circuit(own['v_full'], r, length * ASSUME['uh_per_m'] * 1e-6, i2t)
            rows.append(dict(boat=boat, where=name, pack=label, amps=ip, clear_ms=1e3 * tc, i2t=i2t, wire_c=elec.wire_t_after(awg, i2t, T_HOT), capacity=1000.0, fuse=f'ATO {chain[-1]}', r=r, l=length * 1e-6, backup_i2t=0.0))
    return rows


def fuse_spice(r, l, volts, i2t):
    """The same short in ngspice, which integrates I2t on a 1 F capacitor: peak current and the time it reaches the fuse's value, to cross-check short_circuit()."""
    net = f"""Vb s 0 {volts}
Rs s a {r}
Ls a 0 {l} ic=0
Bq 0 q I = i(Ls)*i(Ls)
Cq q 0 1 ic=0
Rq q 0 1e9
"""
    t, s = spice.run(net, ['i(Ls)', 'v(q)'], 0.004, 1e-6, 1e-6)
    return float(s['i(Ls)'].max()), float(np.interp(i2t, s['v(q)'], t)), (t, s['i(Ls)'])


if __name__ == '__main__':
    import time
    for b in BOATS:
        t0 = time.time()
        d = elec.load(b)
        cs = ASSUME['c_esc_pep'] if b == 'pep' else [4 * c for c in ASSUME['c_esc_rb']]
        for v in (d['system']['v_low'], d['system']['v_max']):
            for c in cs:
                p = precharge(b, v, c)
                print(b, v, f'{c * 1e6:.0f} uF check {p["v_check"]:.1f} V, step {p["dv"]:.1f} V, inrush {p["peak"]:.0f} A, {p["spark_j"]:.3f} J')
        print('  idle allowed', round(idle_allowed(b, d['system']['v_low']), 1), 'W; at 48 V' , round(idle_allowed(b, 48), 1), '; need 32 V', round(idle_allowed(b, 42, 32), 1))
        n = precharge(b, d['system']['v_max'], cs[1], False)
        print('  without precharge', round(n['peak']), 'A', round(n['spark_j'], 2), 'J')
        i = d['system']['currents']['main'][1]
        for c in (cs[0], cs[1]):
            o = opening(b, i, c)
            print('  opening', round(i), 'A', c, f'{1e3 * o["energy"]:.0f} mJ {1e3 * o["arc_s"]:.3f} ms, closed {1e3 * o["closed_form_s"]:.3f}')
        J, w, n_r = (ASSUME['rotor_pep'], 540, 1) if b == 'pep' else (ASSUME['rotor_rb'], 420, 4)
        E = n_r * 0.5 * J * w * w
        for tv in (False, True):
            r = regen(b, 20, E, cs[1], tv)
            print('  regen', round(E, 1), 'J tvs', tv, {k: round(x, 3) for k, x in r.items() if k != 'wave'}, 'limit J', round(tvs_energy_limit(r['width']), 1))
        f = fused_wires(b)
        m = min(f, key=lambda x: x['ratio'])
        print('  fused wires', len(f), 'worst', m, 'hottest overload', max(f, key=lambda x: x['t_overload']))
        for x in fault_points(b):
            print('  ', x['where'], x['pack'], f"{x['amps']:.0f} A of {x['capacity']:.0f}, {x['clear_ms']:.2f} ms, wire {x['wire_c']:.0f} C", x['fuse'])
        print('  time', round(time.time() - t0, 1))
    for s in (True, False):
        x = brownout(short=s)
        print('brownout short', s, {k: round(v, 2) for k, v in x.items() if k != 'wave'})
    x = brownout(cell=0.8, short=True); print('strong pack', {k: round(v, 2) for k, v in x.items() if k != 'wave'})
