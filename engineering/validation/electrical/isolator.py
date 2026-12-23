"""PEP isolator board and the 12 V side: throttle pulse through the optocoupler, bus levels, permission chain, servo supply, 12 V battery.

Component values are read from pep/electrical/isolator.yaml, kill_board.yaml and the netlist. The optocoupler model is a photodiode current into an
NPN: transfer ratio falling at low LED current, speed fitted to the data sheet's 4 and 3 us (typical) at 2 mA and 100 ohm."""
import itertools
import math
import re
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / 'shared/electrical')]
import elec
import spice

BOARD = yaml.safe_load((ROOT / 'pep/electrical/isolator.yaml').read_text())['parts']
KILL = yaml.safe_load((ROOT / 'shared/electrical/kill_board.yaml').read_text())
UNIT = {'k': 1e3, None: 1.0}
SCALE = (10 + 470 + 22) / 22                                        # firmware/estop/include/board.h BUS_DIVIDER
BF = 300.0
VOH, VIL_VESC, VIH_VESC = 4.3, 1.0, 2.3                             # V: 74HCT541 output at 5 mA; 3.3 V logic input of the motor controller
VIL_ESP, VIH_ESP = 0.25 * 3.3, 0.75 * 3.3


def num(v):
    x, u = re.match(r'([\d.]+)\s*(k)?', v).groups()
    return float(x) * UNIT[u]


def r(ref): return num(BOARD[ref]['value'])


def zv(ref): return float(re.search(r'([\d.]+) V', BOARD[ref]['value'])[1])


R3K = num(KILL['variants']['R3']['pep'])
R4K = num(KILL['parts']['R4']['value'])


def part(d, ref): return 1e3 * float(re.search(r'([\d.]+) kohm', d['parts'][ref]['desc'])[1])


def opto(name, a, k, c, e, ctr=2.0, slow=1.0):
    """ctr at 5 mA and 5 V as a ratio. slow scales the transit time."""
    i0 = 4e-4
    k5 = ctr / (5e-3 / (5e-3 + i0)) / BF
    return f"""D{name} {a} {name}_k DLED
V{name} {name}_k {k} 0
B{name} {c} {name}_b I = {k5}*max(i(V{name}),0)*max(i(V{name}),0)/(max(i(V{name}),0)+{i0})
Q{name} {c} {name}_b {e} QOP{name}
.model QOP{name} NPN(IS=1e-14 BF={BF} VAF=80 BR=4 CJE=5p CJC=4p TF={5.5e-9 * slow:g} TR={2e-7 * slow:g})
"""


LED = '.model DLED D(IS=2e-14 N=1.75 RS=1.5 EG=1.4 XTI=3)\n'


def datasheet_speed(slow=1.0):
    """Rise and fall time, 10 to 90 %, into 100 ohm at 2 mA, VCE about 2 V: the data sheet's test circuit."""
    net = LED + opto('X', 'a', '0', 'c', '0', 2.0, slow) + """Vcc v 0 2.2
Rl v c 100
Il 0 a PULSE(0 1.24m 20u 10n 10n 100u 1)
"""
    t, s = spice.run(net, ['v(c)', 'v(v)'], 3e-4, 5e-8, 5e-8)
    i = (s['v(v)'] - s['v(c)']) / 100
    top = i[(t > 1.0e-4) & (t < 1.19e-4)].mean()
    up, dn = (t > 1.95e-5) & (t < 1.19e-4), (t > 1.2e-4)
    tr = t[up][np.argmax(i[up] > .9 * top)] - t[up][np.argmax(i[up] > .1 * top)]
    td = t[dn][np.argmax(i[dn] < .1 * top)] - t[dn][np.argmax(i[dn] < .9 * top)]
    return dict(i=top, rise=tr, fall=td)


def throttle(width=1.5e-3, ctr=2.0, slow=1.0, temp=25, v5=5.0, pull=None, cable=200e-12):
    """One servo pulse through the board. Returns the width at the controller's two logic levels and the output levels."""
    net = LED + opto('X', 'a', '0', 'e5', 'o', ctr, slow) + f"""Vin i 0 PULSE(0 {VOH} 0.2m 50n 50n {width} 20m)
Rs i j 20
R1 j a {r('R1')}
V5 e5 0 {v5}
R2 o 0 {r('R2')}
Cc o 0 {cable}
""" + (f'Rp o p {pull}\nVp p 0 5\n' if pull else '')
    t, s = spice.run(net, ['v(o)', 'v(j)'], width + 0.8e-3, 5e-7, 5e-7, temp)
    v = s['v(o)']

    def w(level):
        if v[t > 1.9e-4].max() < level:
            return math.nan
        a = t[(t > 1.9e-4) & (v > level)][0]                       # the first microseconds are the simulator settling
        q = t > 0.2e-3 + 0.5 * width
        return t[q][np.argmax(v[q] < level)] - a
    return dict(err_lo=w(VIL_VESC) - width, err_hi=w(VIH_VESC) - width, high=float(np.median(v[(t > .5e-3) & (t < width)])), low=float(v[-1]), wave=(t, s))


def permission(ctr=2.0, slow=1.0, temp=25, v_servo=8.4, i_main=10e-3, width=1.5e-3):
    """Autopilot pulse, 3.3 V, through both transistors into the kill board (1k, ESP32 pin)."""
    net = LED + opto('M', 'm', '0', 'api', 'mid', ctr, slow) + opto('S', 'la', 'gs', 'mid', 'apo', ctr, slow) + f"""Im 0 m {i_main}
Vrail srv 0 {v_servo}
Rg gs 0 1u
R6 srv lb {r('R6')}
Bz lb la I = v(lb,la) > {zv('Z5')} ? (v(lb,la)-{zv('Z5')})/10 : 1e-9*v(lb,la)
Vap api 0 PULSE(0 3.2 0.3m 50n 50n {width} 20m)
R7 apo 0 {r('R7')}
R16 apo pin 1k
Cp pin 0 150p
"""
    t, s = spice.run(net, ['v(pin)'], width + 1e-3, 1e-6, 1e-6, temp)
    v = s['v(pin)']
    high = float(np.median(v[(t > .5e-3) & (t < width)]))
    if high < VIH_ESP:
        return dict(high=high, low=float(v[-1]), err=math.nan)
    q = t > 0.3e-3 + .5 * width
    errs = [t[q][np.argmax(v[q] < lv)] - t[(t > 2.9e-4) & (v > lv)][0] - width for lv in (VIL_ESP, VIH_ESP)]
    return dict(high=high, low=float(v[-1]), err=max(errs, key=abs))


def levels(rs1, bus, vp=12.4, ctr=2.0, temp=25, tol=1.0, fault=None):
    """Firmware reading (V, its own scale) at a list of bus voltages. fault = (part, 'open' or 'short')."""
    out = []
    f = lambda ref, kind: fault == (ref, kind)
    z = {k: zv(k) * tol * (1 + {'Z2': 9e-4, 'Z3': 4.5e-4}[k] * (temp - 25)) for k in ('Z2', 'Z3')}
    net = LED + opto('A', 'la2', 'ka', 'vp', 'x2', ctr) + opto('B', 'la3', 'kb', 'vp', 'x3', ctr) + f"""Vbus bus 0 PWL(0 0 1 {max(bus)})
Rs bus bp {rs1}
Bza bp la2 I = v(bp,la2) > {z['Z2']} ? (v(bp,la2)-{z['Z2']})/60 : 1e-9*v(bp,la2)
Bzb bp lb3 I = v(bp,lb3) > {z['Z3']} ? (v(bp,lb3)-{z['Z3']})/20 : 1e-9*v(bp,lb3)
R3 lb3 la3 {r('R3')}
Rka ka 0 {1e12 if f('OC2', 'open') else 1e-3}
Rkb kb 0 {1e12 if f('OC3', 'open') else 1e-3}
Rfa vp x2 {10 if f('OC2', 'short') else 1e12}
Rfb vp x3 {10 if f('OC3', 'short') else 1e12}
Vp vp 0 {vp}
R4 x2 j {r('R4')}
R5 x3 j {r('R5')}
Rk3 j bs {R3K}
Rk4 bs 0 {R4K}
"""
    t, s = spice.run(net, ['v(bs)', 'i(Vbus)'], 1.0, 2e-3, 2e-3, temp)
    s['v(bs)'][t < 0.01] = np.interp(0.01, t, s['v(bs)'])           # first steps: the simulator settling
    return np.interp(bus, t * max(bus), s['v(bs)'] * SCALE), float(-s['i(Vbus)'][-1])


# ---- the whole board with one broken part
STATES = [('idle, everything connected', dict(thr=0, bus=0)), ('running', {}), ('STOP with a welded contactor', dict(thr=0)), ('main disconnect off', dict(pack=0)),
          ('servo supply dead', dict(srv=0)), ('precharge stuck at 22 V', dict(thr=0, bus=22))]
NORMAL = dict(thr=VOH, bus=44.0, pack=44.0, srv=8.4)
STEP = 0.03


def whole_board(fault=None, ctr=2.0):
    """Netlist straight from isolator.yaml, six states of STEP seconds each. fault = (ref, 'open' | 'short' | 'light open' | 'light short'). Throttle and permission are pulsed. Returns per state: do the
    pulses pass, what does the kill board read as bus voltage."""
    d = elec.load('pep')
    net = [LED]
    for ref, p in BOARD.items():
        q = {str(k): v.lower() for k, v in p['pins'].items()}
        f = fault[1] if fault and fault[0] == ref else None
        if p.get('fp') == 'OPTO':
            la = 'lx' + ref if f == 'light open' else q['A']
            net.append(opto(ref, la, q['K'], q['C'], q['E'], ctr))
            net += [f'Rlx{ref} {la} 0 1e6'] if f == 'light open' else [f'Rs{ref} {q["A"]} {q["K"]} 0.05'] if f == 'light short' else [f'Rs{ref} {q["C"]} {q["E"]} 5'] if f == 'short' else []
            if f == 'open':
                net[-1] = net[-1].replace(f'Q{ref} {q["C"]} ', f'Q{ref} nc{ref} ').replace(f'B{ref} {q["C"]} ', f'B{ref} nc{ref} ') + f'Rnc{ref} nc{ref} 0 1e9'
            continue
        a, b = q.get('1', q.get('K')), q.get('2', q.get('A'))
        if f:
            net.append(f'R{ref}f {a} {b} {1e9 if f == "open" else 0.05}')
        elif ref[0] == 'R':
            net.append(f'R{ref} {a} {b} {num(p["value"])}')
        elif ref[0] == 'C':
            net.append(f'C{ref} {a} {b} {num(p["value"])}u ic=5.1')
        else:
            net.append(f'Bz{ref} {a} {b} I = v({a},{b}) > {zv(ref)} ? (v({a},{b})-{zv(ref)})/10 : (v({a},{b}) < -0.7 ? (v({a},{b})+0.7)/1 : 1e-8*v({a},{b}))')

    def pwl(key):
        v, out = [{**NORMAL, **s}[key] for _, s in STATES], []
        for k, x in enumerate(v):
            out += [f'{k * STEP + 1e-5:g} {x}', f'{(k + 1) * STEP:g} {x}']
        return 'PWL(' + ' '.join(out) + ')'
    net.append(f"""Vthr t0 0 {pwl('thr')}
Bthr t1 0 V = v(api0) > 1.6 ? v(t0) : 0
Rthr t1 thr 20
Rg1 thr_g 0 1m
Rg2 epg 0 1m
Rg3 gp 0 1m
Rg4 g12 0 1m
Ve5 e5v 0 5
Vbus b1 0 {pwl('bus')}
Rs1 b1 busp {part(d, 'RS1')}
Vpk p1 0 {pwl('pack')}
Rd1 p1 hp {part(d, 'RD1')}
Bmon v5 0 I = v(v5) > 2.5 ? 7.9m : 3.16m*v(v5)
Vap api0 0 PULSE(0 3.2 0 1u 1u {STEP / 2} {STEP})
Rap api0 api 50
Vsrv srv 0 {pwl('srv')}
Vlv lv 0 12.4
Rk3 bus kb {R3K}
Rk4 kb 0 {R4K}
R16 apo pin 1k
Cpin pin 0 150p
""")
    sig = ['v(eppm)', 'v(kb)', 'v(pin)', 'v(v5)']
    t, s = spice.run('\n'.join(net), sig, len(STATES) * STEP, 1e-4, 1e-4)
    out = []
    for k, (n, _) in enumerate(STATES):
        x = lambda key, half: float(np.interp((k + half) * STEP - 5e-4, t, s[key]))
        out.append(dict(state=n, ppm=x('v(eppm)', .5) > VIH_VESC and x('v(eppm)', 1) < VIL_VESC, permit=x('v(pin)', .5) > VIH_ESP and x('v(pin)', 1) < VIL_ESP, bus=x('v(kb)', 1) * SCALE, v5=x('v(v5)', 1)))
    return out


def judge(r):
    """What a fault does, from the six states: does the boat still run, and which protection is gone?"""
    idle, run, stop, main, servo, pre = r
    lost = []
    if stop['bus'] < 12:
        lost.append('a welded contactor is not seen')
    if main['permit']:
        lost.append('main disconnect off does not open the contactor')
    if servo['permit']:
        lost.append('loss of the servo supply does not open the contactor')
    if pre['bus'] > 34:
        lost.append('a failed precharge is not seen')
    no = []
    if idle['bus'] > 12:
        no.append('reads as a welded contactor, refuses to arm')
    if run['bus'] < 34:
        no.append('precharge never completes')
    if not run['permit']:
        no.append('no permission')
    if not run['ppm']:
        no.append('no throttle pulses')
    if not 4.5 < run['v5'] < 5.5:
        no.append('no battery reading')
    return no, lost


def single_faults():
    rows = []
    for ref, p in BOARD.items():
        for f in ('open', 'short') + (('light open', 'light short') if p.get('fp') == 'OPTO' else ()):
            no, lost = judge(whole_board((ref, f)))
            rows.append(dict(part=ref, fault=f, stops=no, lost=lost))
    return rows


# ---- 12 V battery and servo supply
SERVO = dict(v=8.4, stall_a=7.0, stall_nm=4.41, idle_a=0.6, dps=60 / 0.11, gear=1.5, eff=0.9)        # DFRobot SER0062 at 8.4 V; gear from the rudder drawing; supply efficiency from its maker
HINGE = 5.03 / 12 ** 2 / 20                                          # N m per degree of angle of attack and (m/s)2: structure track, stalled rudder at 12 m/s, taken as 20 degrees


def servo_power(rec, u):
    """Average electrical power, W, at the 12 V battery for a rudder record from the seakeeping model (angle of attack and rudder speed in degrees)."""
    tq = np.abs(np.array(rec['alpha'])) * HINGE * u ** 2 / SERVO['gear'] / SERVO['stall_nm']
    sp = np.abs(np.array(rec['rate'])) * SERVO['gear'] / SERVO['dps']
    amps = SERVO['stall_a'] * tq * (tq + sp) + SERVO['idle_a'] * sp + 0.05                            # dc motor behind a chopper: supply current = motor current x duty
    return float(amps.mean() * SERVO['v'] / SERVO['eff']), float(amps.max())


def supply(d, rest=12.0, r_batt=0.100, event='stall', t_end=0.4):
    """12 V side while the servo stalls and the pump starts (`stall`), or with a dead short at the servo supply input (`short`). Low, cold battery by default."""
    w = {r['id']: r for r in elec.wire_table(d)}
    r = lambda *ids: sum(w[i]['r_mohm'] for i in ids) * 1e-3
    f = lambda p: elec.FUSES['ATO']['r_mohm'][d['parts'][p]['rating_a']] * 1e-3
    rs = r_batt + r('H2', 'H3', 'H4', 'H18') + f('F7') + 0.010
    i2t = elec.fuse_i2t('ATO', d['parts']['F5']['rating_a'], worst=True)
    ps = SERVO['v'] * SERVO['stall_a'] / SERVO['eff']
    net = f"""Vb s 0 {rest}
Rs s a {rs}
Ls a f 1.8u ic=0
Cf f fd 1u
Rcf fd 0 0.5
Rk f k1 {f('F3') + r('H8', 'H9')}
Dk k1 vk DSK
.model DSK D(IS=2.6u RS=0.03 N=1.05)
Ck vk ck 1000u ic={rest - 0.4}
Rck ck 0 0.05
Bk vk 0 I = v(vk)/26 + 1.7/max(v(vk),3)
Rf f vf {f('F4') + r('H10', 'H11')}
Cfc vf 0 100u ic={rest}
Bf vf 0 I = 3.5/max(v(vf),4)
Rp f vp {f('F6') + r('H14', 'H15')}
Bp vp 0 I = time > 0.05 ? (4 + 8*exp(-(time-0.05)/0.03))*v(vp)/12 : 0
Ru f vu {f('F5') + r('H12', 'H13')}
""" + (f"""Bu vu 0 I = time > 0.02 ? ({ps} * (time < 0.04 ? 2 : 1))/max(v(vu),5.5) : 0.5
""" if event == 'stall' else f"""Bq 0 q I = i(Vx)*i(Vx)
Cq q 0 1 ic=0
Rq q 0 1e9
Vx vu x 0
Bx x 0 I = time > 0.02 ? v(x)/0.005/(1+exp(min((v(q)-{i2t})/{i2t / 200},60))) : 0
""")
    t, s = spice.run(net, ['v(f)', 'v(vk)', 'v(vf)', 'i(Vb)'], t_end, 2e-5, 2e-5)
    i = -s['i(Vb)']
    k = t > 0.005
    return dict(kill_min=float(s['v(vk)'][k].min()), fc_min=float(s['v(vf)'][k].min()), peak=float(i[k].max()), steady=float(i[t > t_end - 0.05].mean()), v_end=float(s['v(f)'][-1]), wave=(t, s))


def leakage():
    """Lowest insulation resistance between the two sides, ohm, from data sheets: every barrier in parallel."""
    barriers = dict([('contactor, coil to contacts', 100e6), ('precharge relay, coil to contacts', 100e6), ('four optocouplers', 5e10 / 4), ('I2C isolator', 1e11)])
    return 1 / sum(1 / x for x in barriers.values()), barriers


def corners():
    """Worst cases over transfer ratio 100 to 400 %, speed 1 to 4.5 times typical, -10 to 60 C, zener tolerance 5 %, 12 V supply 10.2 to 14.2 V."""
    d = elec.load('pep')
    rs1 = part(d, 'RS1')
    three = list(itertools.product((1.0, 4.0), (1.0, 4.5), (-10, 60)))
    thr = [throttle(w, *c) for c in three for w in (1.0e-3, 2.0e-3)]
    per = [permission(*c) for c in three]
    b = np.linspace(0, 50.4, 505)
    lev = []
    for vp, ctr, temp, tol in itertools.product((10.2, 14.2), (1.0, 4.0), (-10, 60), (.95, 1.05)):
        v, i = levels(rs1, b, vp, ctr, temp, tol)
        lev.append(dict(vp=vp, live=float(b[np.argmax(v > 12)]), charged=float(b[np.argmax(v > 34)]) if v.max() > 34 else math.inf, top=float(v[-1]), mid=float(np.interp(20, b, v)), amps=i))
    srv = [(v, permission(c, temp=t, v_servo=v)['high']) for v in np.arange(5.0, 7.7, .1) for c, t in ((1.0, -10), (4.0, 60))]
    return dict(thr_err=max(max(abs(x['err_lo']), abs(x['err_hi'])) for x in thr), thr_high=min(x['high'] for x in thr), thr_low=max(x['low'] for x in thr),
                thr_no_supply=throttle(v5=0.0)['high'], per_high=min(x['high'] for x in per), per_err=max(abs(x['err']) for x in per), per_main_off=permission(i_main=0)['high'], per_servo_off=permission(v_servo=0)['high'],
                levels=lev, servo_on=max(v for v, h in srv if h < VIH_ESP), servo_off=min(v for v, h in srv if h > VIL_ESP), speed=datasheet_speed(), wave=throttle(1.5e-3)['wave'])


if __name__ == '__main__':
    c = corners()
    print({k: v for k, v in c.items() if k not in ('levels', 'wave')})
    for x in c['levels']:
        print({k: round(v, 4) for k, v in x.items()})
    for x in whole_board():
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items()})
    print('no fault', judge(whole_board()))
    for x in single_faults():
        print(x)
    D = elec.load('pep')
    for ev, rest, rb in (('stall', 12.0, .1), ('stall', 13.0, .06), ('stall', 14.6, .04), ('short', 12.0, .1), ('short', 13.2, .04)):
        print(ev, rest, rb, {k: round(v, 2) for k, v in supply(D, rest, rb, ev).items() if k != 'wave'})
    print('leak', leakage()[0] / 1e6)
