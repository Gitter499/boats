"""PEP roll in waves: how far the answer depends on the roll stiffness at speed, what stops the capsizes, how robust that is, and the operating limits.

Stiffness cases: low = strip model as it is; best = design basis; high = Lewandowski (1998). The design basis scales the hull part of the strip model by BASIS,
which is the low side of the tank data (NACA TN 4187: 1.25 +- 0.20, see verify.heeled_prism). DRIFT x weight x beam x drift angle is the roll-in moment that
the same tests show beyond the strips, taken one standard error above their mean (0.30 +- 0.12 at 6 deg of trim).
Damper = roll-rate feedback to the rudder, GAIN rad per rad/s, faded in from 4 to 7 m/s, through a first-order lag for servo and autopilot loop."""
import time
import numpy as np
from common import G
import planing as P
import waves as WV
from pep import Case, half_lap, DEG

SEAS = ((.05, .95), (.075, 1.1), (.10, 1.25), (.15, 1.5))              # Hs, Tp of fetch-limited chop
DIRS = {'ahead': (180.,), 'bow quarter': (135., 225.), 'beam': (90., 270.), 'stern quarter': (45., 315.), 'astern': (0.,)}
ROLL, ACC, GAIN, LAG = 45.0, 5.0, .20, .10
BASIS, DRIFT = 1.162497, .419431
RATE = {'nominal': np.radians(360), 'loaded': np.radians(240)}        # rudder speed of the chosen servo behind its 1.5:1 gear
EDGE = ('gain 0.10', '12 m/s')            # runs that look for the edge, not part of the verdict
slim = lambda d: {k: v for k, v in d.items() if k not in ('log', 'az', 'ab')}
limiter = lambda u: np.radians(min(22.5, 30 * 6.5 / u))              # rudder limit in the autopilot
fine = lambda v: v['done'] and v['roll_max'] <= ROLL and v['acg_max'] <= ACC
worst = lambda L: max((v['roll_max'] if v['done'] else 180.) for v in L)
caps = lambda L: sum(not v['done'] for v in L)


def runs(c, u, sea, heads, seeds=(1, 2, 3, 4), stop=False, T=30., **k):
    c.B.b[P.B_DMAX] = limiter(u)
    out = []
    for h in heads:
        for sd in seeds:
            out.append(slim(c.waves(u, *sea, T=T, heading=h, free=True, seed=sd, **k)))
            if stop and not fine(out[-1]): return out
    return out


def failure(c, u=10., sea=SEAS[2], heads=DIRS['beam'], seeds=(1, 2, 3, 4, 5, 6), toff=10., react=None, slow=6., T=40.):
    """Damper stops at toff. Time until roll first passes 30 and 45 deg; with react, the speed set point drops to `slow` that long after the loss."""
    B = c.B
    B.b[P.B_DMAX], B.b[P.B_TOFF] = limiter(u), toff
    e = B.equilibrium(u)
    fs = B.equilibrium(slow)['drag']
    out = []
    for h in heads:
        for sd in seeds:
            W = WV.train(*sea, h, 24, sd)
            s = B.start(e, u)
            if react is None:
                lg = B.run(s, T, P.ctl(u, 0., yaw_rate=.6, ff=s[12]), W=W, every=5, lock=P.FREE)[0]
            else:
                a, s1, _ = B.run(s, toff + react, P.ctl(u, 0., yaw_rate=.6, ff=s[12]), W=W, every=5, lock=P.FREE)
                alive = np.isfinite(s1[2]) and abs(s1[3]) < 1.4
                b = B.run(s1, T - toff - react, P.ctl(slow, 0., yaw_rate=.6, ff=fs), W=W, every=5, lock=P.FREE, t0=toff + react)[0] if alive else a[:0]
                lg = np.vstack([a, b])
            lg = lg[np.isfinite(lg[:, 4])]
            q = lg[lg[:, 0] >= toff]
            r = np.abs(DEG(q[:, 4]))
            first = lambda x: float(q[np.argmax(r > x), 0] - toff) if (r > x).any() else np.inf
            low = q[:, 7] < 7.
            out.append(dict(before=float(np.abs(DEG(lg[lg[:, 0] < toff, 4])).max()), t30=first(30.), t45=first(45.), peak=float(r.max()), capsize=bool(r.max() > 80 or lg[-1, 0] < T - .1),
                            slow_after=float(q[np.argmax(low), 0] - toff) if low.any() else np.inf))
    B.b[P.B_TOFF] = 1e9
    return out


def guarded(c, u=10., sea=SEAS[2], head=90., seed=1, T=30., trip=25., hold=.15, clear=10., rest=2., dt=.05):
    """Throttle cut: thrust to zero when roll stays beyond `trip` deg for `hold` s, back when it has stayed under `clear` deg for `rest` s. The heading loop and the damper keep running."""
    B = c.B
    B.b[P.B_DMAX] = limiter(u)
    s, W = B.start(B.equilibrium(u), u), WV.train(*sea, head, 24, seed)
    ff, t, cut, up, low, trips, pk, x0 = s[12], 0., False, 0., 0., 0, 0., s[0]
    while t < T:
        lg, s, _ = B.run(s, dt, P.ctl(u, 0., thrust=0. if cut else None, yaw_rate=.6, ff=ff), W=W, every=5, lock=P.FREE, t0=t)
        t += dt
        r = np.abs(DEG(lg[:, 4]))
        if not np.isfinite(s[2]) or np.nanmax(r) > 80: return dict(done=False, trips=trips, peak=180., speed=np.nan)
        pk = max(pk, float(r.max())) if t > 4 else pk
        up, low = (up + dt if r.min() > trip else 0.), (low + dt if r.max() < clear else 0.)
        if not cut and up >= hold - 1e-9: cut, trips = True, trips + 1
        elif cut and low >= rest - 1e-9: cut = False
    return dict(done=True, trips=trips, peak=pk, speed=float((s[0] - x0) / T))


def study():
    o, C, t0 = {}, Case(), time.time()
    say = lambda x: print(f'  {time.time() - t0:5.0f} s  {x}', flush=True)
    k = C.roll_stiffness(10.)
    o['stiffness'] = dict(k, best=k['strip'] + (BASIS - 1) * k['strip_hull'])
    kx = dict(low=0., best=(BASIS - 1) * k['strip_hull'], high=k['lewandowski'] - k['strip'])
    kb = DRIFT * C.mp['mass'] * G * C.L.BC
    o['kb'], o['load'] = kb, {k_: v for k_, v in C.mp.items() if k_ != 'inertia'}
    damp, off = dict(rp=GAIN, lag=LAG), dict(lag=LAG)

    def beam(c, sea=SEAS[2], u=10., **q): return runs(c, u, sea, DIRS['beam'], **q)
    y0, z, m = C.mp['cg'][1], C.mp['cg'][2], C.mp['mass']
    # beam chop at 10 m/s against stiffness, wave height and the numerics
    o['beam'] = {(s, d, hs): beam(Case(kx=kx[s], **(damp if d else off)), sea=(hs, tp)) for s in kx for d in (0, 1) for hs, tp in SEAS}
    o['numerics'] = {'as run': o['beam']['low', 0, .10], 'half time step': beam(Case(**off), dt=5e-4), '81 stations': beam(Case(n=81, **off)), '48 wave components': beam(Case(**off), n=48)}
    say('beam: ' + str({k_: (caps(v), round(worst(v))) for k_, v in o['beam'].items()}))
    # robustness of the damper, low stiffness
    bad = dict(rp=GAIN, lag=.25, drate=RATE['loaded'])
    off5 = dict(tcg=y0 - .02)                                         # 5 kg moved 0.16 m to port
    more = f'{m + 2:.0f} kg'
    var = {'gain 0.10': (dict(damp, rp=.10), {}), 'gain 0.30': (dict(damp, rp=.30), {}), 'lag 0.25 s': (dict(damp, lag=.25), {}), 'rudder at 240 deg/s': (dict(damp, drate=RATE['loaded']), {}),
           '240 deg/s and lag 0.25 s': (bad, {}), 'same, blade ventilates beyond 15 deg': (dict(bad, vent=1.), {}), 'roll-in moment from drift': (dict(damp, kb=kb), {}), 'seeds 5 to 12': (damp, dict(seeds=range(5, 13))),
           'payload removed': (dict(damp, payload=False), {}), more: (dict(damp, mass=m + 2), {}), 'design-basis stiffness': (dict(damp, kx=kx['best']), {}), '5 kg off centre': (dict(damp, **off5), {}),
           '5 kg off centre, gain 0.30': (dict(damp, **off5, rp=.30), {}), '5 kg off centre, design-basis stiffness': (dict(damp, **off5, kx=kx['best']), {}), '12 m/s': (damp, dict(u=12.)), 'half time step': (damp, dict(dt=5e-4))}
    o['damper'] = {}
    for nm, (kw, q) in var.items():
        o['damper'][nm] = v = beam(Case(**kw), **q)
        say(f'damper, {nm}: {caps(v)} capsize, peaks {[round(x["roll_max"]) for x in v]}')
    o['no damper'] = {nm: beam(Case(**off, **kw)) for nm, kw in (('payload removed', dict(payload=False)), ('design-basis stiffness and drift moment', dict(kx=kx['best'], kb=kb)))}
    o['wrong sign'] = beam(Case(rp=-.05, lag=LAG))
    # weight off centre: 1 kg equivalent = 4 mm of the CG of the loaded boat
    o['offset'] = {}
    for kg in (0, 1, 2, 3, 5):
        for s in ('low', 'best'):
            c = Case(**damp, kx=kx[s], tcg=y0 - .004 * kg)
            v = o['damper']['5 kg off centre'] if (kg, s) == (5, 'low') else beam(c, seeds=(1, 2, 3, 4, 5, 6))
            q = half_lap(Case(**damp, kx=kx[s], tcg=y0 - .004 * kg, dmax=limiter(6.)), 6., 22.5)
            o['offset'][kg, s] = dict(peak=worst(v), typical=float(np.median([x['roll_max'] for x in v])), held25=max(x['held25'] for x in v), turn=float(q['roll']), turn_held25=q['held25'], turn_held35=q['held35'])
            say(f'offset {kg} kg {s}: {o["offset"][kg, s]}')
    o['heel'] = {kg: float(DEG(np.arctan(.004 * kg / C.gm()[0]))) for kg in (1, 2, 3, 5)}
    # throttle cut above 25 or 35 deg
    o['cut'] = {}
    for nm, kw in (('damper on', damp), ('damper on, 5 kg off centre', dict(damp, tcg=y0 - .02)), ('no damper', off), ('no damper, design-basis stiffness', dict(off, kx=kx['best']))):
        for tr in (25., 35.):
            o['cut'][nm, tr] = v = [guarded(Case(**kw), head=h, seed=sd, trip=tr) for h in DIRS['beam'] for sd in (1, 2, 3, 4)]
            say(f'throttle cut at {tr:.0f}, {nm}: ' + str([(x['trips'], round(x['peak'])) for x in v]))
    # damper lost at 10 m/s in the middle of a run
    o['failure'] = {(s, r): failure(Case(kx=kx[s], **damp), react=r) for s in ('low', 'best') for r in (None, 1.5)}
    for k_, v in o['failure'].items(): say(f'damper lost {k_}: ' + str([(round(x['t30'], 1), round(x['t45'], 1), round(x['peak'])) for x in v]))
    # passive cures without the damper; the design basis is `best`, `low` its lower bound
    A, cl, zs = C.B.b[[P.B_AS, P.B_CLS, P.B_ZS]]
    a2, c2, z2 = .0072, 2.5, z - .025                                 # two fins 60 x 60 mm on the bottom at 150 mm off centre
    sk = dict(as_=A + a2, cls=(A * cl + a2 * c2) / (A + a2), zs=np.sqrt((A * cl * zs ** 2 + a2 * c2 * z2 ** 2) / (A * cl + a2 * c2)))
    opt = {'as drawn': {}, 'payload on the bottom, CG 25 mm lower': dict(vcg=z - .025), 'two fixed skegs 60 x 60 mm': sk}
    for b in (.44, .46, .48): opt[f'chine beam {b:.2f} m'] = dict(geom=dict(beam=b))
    for d in (17., 15.): opt[f'deadrise {d:.0f} deg'] = dict(geom=dict(deadrise=d))
    e0 = C.B.equilibrium(10.)['drag']
    o['options'] = {}
    for nm, kw in opt.items():
        c = Case(**off, **kw)
        dr = c.B.equilibrium(10.)['drag'] - e0 + (.5 * C.rho * 100 * 2 * a2 * .006 if 'skeg' in nm else 0)          # skegs: friction on both faces
        o['options'][nm] = v = dict(low=beam(c), best=beam(Case(**off, **kw, kx=kx['best'])), drag=dr, growth=c.calm(np.arange(8, 12.1, 1.))[:, 3].max())
        say(f'{nm}: low {caps(v["low"])} / {worst(v["low"]):.0f}, best {caps(v["best"])} / {worst(v["best"]):.0f}, drag {dr:+.1f} N, growth {v["growth"]:+.2f}')
    # turning with the bias corrections; the roll-in moment from drift is what the prism tests show beyond the strips
    o['turn'] = {}
    for nm, kw in (('strip model', {}), ('with drift moment', dict(kb=kb)), ('drift and design-basis stiffness', dict(kx=kx['best'], kb=kb)), ('same, damper on', dict(kx=kx['best'], kb=kb, **damp))):
        for ld, tc in (('as designed', y0), ('5 kg inside', y0 - .02)):
            q = half_lap(Case(tcg=tc, dmax=limiter(6.), **kw), 6., 22.5)
            r = {k_: float(q[k_]) for k_ in ('roll', 'radius', 'time', 'speed_turn') if k_ in q}
            for u in (8., 10.):
                v = Case(tcg=tc, dmax=limiter(u), **kw).turn(u, -DEG(limiter(u)), T=8)
                r[f'step at {u:.0f}'] = 180. if v['capsize'] else float(v['roll_peak'])
            o['turn'][nm, ld] = r
            say(f'turn, {nm}, {ld}: {r}')
    o['turn in chop'] = {d: [float(half_lap(Case(tcg=y0 - .02, dmax=limiter(10.), kb=kb, kx=kx['best'], **(damp if d else off)), 6., 22.5, W=WV.train(*SEAS[2], h, 24, sd))['roll']) for h in (180., 90., 0., 270.) for sd in (1, 2)] for d in (0, 1)}
    say('turn in chop: ' + str(o['turn in chop']))
    # largest chop that passes, by speed, direction, stiffness and damper
    o['limits'] = {}
    for d in (0, 1):
        for s in ('low', 'high'):
            c = Case(kx=kx[s], **(damp if d else off))
            for u in (6., 8., 10.):
                for nm, h in DIRS.items():
                    ok = 0.
                    for sea in SEAS[::-1]:
                        q = o['beam'][s, d, sea[0]] if nm == 'beam' and u == 10. else runs(c, u, sea, h, seeds=(1, 2, 3, 4) if nm in ('beam', 'ahead', 'astern') else (1, 2), stop=True)
                        if all(fine(v) for v in q):
                            ok = sea[0]
                            break
                    o['limits'][s, d, u, nm] = ok
            say(f'limits {s} damper {d}: ' + str({k_[2:]: v for k_, v in o['limits'].items() if k_[:2] == (s, d)}))
    return o


def verdict(o):
    return max(worst(v) for k, v in o['damper'].items() if k not in EDGE and '5 kg' not in k)


def checks(R, o):
    c = R.check
    low = '6-DOF strip model, lower bound of roll stiffness'
    q = o['beam']['low', 0, .10]
    c('S16', 'pep', f'Peak roll at 10 m/s across 0.10 m chop with a plain autopilot ({caps(q)} of 8 half-minute runs capsize)', low, worst(q), 'deg', '<= 45', ROLL - worst(q), worst(q) <= ROLL, 'CFD at fixed heel, then a heel weight test under way')
    q = o['beam']['best', 0, .10]
    c('S16b', 'pep', f'Same at the design-basis stiffness ({caps(q)} of 8 capsize)', 'strip model scaled to the low side of NACA TN 4187', worst(q), 'deg', '<= 45', ROLL - worst(q), worst(q) <= ROLL, 'same')
    q = o['beam']['low', 1, .10]
    c('S17', 'pep', f'Same with roll-rate feedback to the rudder (gain {GAIN:.2f}, lag {LAG:.2f} s, 360 deg/s)', low, worst(q), 'deg', '<= 45', ROLL - worst(q), worst(q) <= ROLL, 'tune at 6 m/s, then beam runs in rising chop')
    w = verdict(o)
    c('S18', 'pep', 'Same over lag to 0.25 s, 240 deg/s, ventilated blade, drift moment, no payload, 2 kg heavier, 8 more seeds', low, w, 'deg', '<= 45', ROLL - w, w <= ROLL, 'same')
    w = worst(o['damper']['5 kg off centre'])
    c('S18b', 'pep', 'Same with 5 kg off centre', low, w, 'deg', '<= 45', ROLL - w, w <= ROLL, 'same')
    q = o['failure']['low', 1.5]
    w = max(x['peak'] for x in q)
    c('S19', 'pep', 'Damper lost at 10 m/s in 0.10 m beam chop, speed set to 6 m/s after 1.5 s', low + ', 12 runs', w, 'deg', '<= 45', ROLL - w, w <= ROLL and not any(x['capsize'] for x in q), 'switch the damper off at 6 m/s first')
    w = max(o['turn'][n, '5 kg inside']['roll'] for n in ('with drift moment', 'drift and design-basis stiffness'))
    c('S14b', 'pep', 'Peak roll in the race turn with the roll-in moment from drift seen on prisms, 5 kg inside, damper off', '6-DOF strip model + NACA TN 4187 corrections', w, 'deg', '<= 45', ROLL - w, w <= ROLL, 'progressive turn trials with IMU log')

    w = o['turn']['same, damper on', '5 kg inside']['roll']
    c('S14c', 'pep', 'Same with the damper on, design-basis stiffness', '6-DOF strip model + NACA TN 4187 corrections', w, 'deg', '<= 45', ROLL - w, w <= ROLL, 'same')
    w = max(o['turn in chop'][1])
    c('S14d', 'pep', 'Same in 0.10 m chop from four sides', '6-DOF strip model + NACA TN 4187 corrections, 8 runs', w, 'deg', '<= 45', ROLL - w, w <= ROLL, 'turn trials in chop')


def summary(o):
    f = lambda d: {str(k): f(v) for k, v in d.items()} if isinstance(d, dict) else d
    r = f({k: v for k, v in o.items() if k not in ('beam', 'numerics', 'options', 'damper', 'no damper', 'wrong sign')})
    g = lambda L: dict(capsizes=caps(L), peaks=[round(v['roll_max']) if v['done'] else 'capsize' for v in L])
    r.update({q: {str(k): g(v) for k, v in o[q].items()} for q in ('beam', 'numerics', 'damper', 'no damper')})
    r.update(wrong_sign=g(o['wrong sign']), options={k: dict(low=g(v['low']), best=g(v['best']), drag=v['drag'], growth=v['growth']) for k, v in o['options'].items()})
    return r
