"""PEP seakeeping study on the current design: porpoising, chop, turning, race turn speed, stopping."""
import numpy as np
from common import G, design
import planing as P
import strip as S
import waves as WV
from pep import Case, half_lap, chop_throttle, DEG, CHOP

SPEEDS = np.arange(6, 12.1, 1.0)
STEPS = ((5., 30), (6., 30), (7., 30), (8., 30), (10., 30), (8., 20), (10., 20), (10., 15), (10., 10))
slim = lambda d: {k: v for k, v in d.items() if k not in ('log', 'az', 'ab')}
ZARNICK = np.array([1, 1, 0., 1, 1, 1, .6, 1.])                       # same constants without the transom correction


def study():
    D, o = design('pep'), {}
    C, E = Case(), Case(payload=False)
    tb = D['structure'].get('trim_tab')
    tab = lambda d: (tb['chord_mm'] / 1e3, 2 * tb['span_mm'] / 1e3, d) if tb else None
    o['mp'] = {k: dict(mass=c.mp['mass'], cg=c.mp['cg'], inertia=c.mp['inertia']) for k, c in (('full', C), ('empty', E))}
    o['gm'] = {k: c.gm(41)[0] for k, c in (('full', C), ('empty', E))}
    # calm water
    o['calm'] = dict(full=C.calm(SPEEDS), empty=E.calm(SPEEDS))
    for d in (1, 2, 4): o['calm'][f'tab {d}'] = Case(tab=tab(d)).calm(SPEEDS)
    x0 = C.mp['cg'][0]
    for dx in (-.04, -.02, .02, .04): o['calm'][f'lcg {dx * 1e3:+.0f}'] = Case(lcg=x0 + dx).calm(SPEEDS)
    o['calm']['tab 0'] = Case(tab=tab(1e-6)).calm(SPEEDS)
    o['calm']['81 stations'] = Case(n=81).calm(SPEEDS)
    o['calm']['no transom correction'] = Case(const=ZARNICK).calm(SPEEDS)                 # spread between two published forms of the theory
    o['kick'] = {}
    for nm, c in (('full', C), ('empty', E)):
        for u in (8., 10., 12.):
            e = c.B.equilibrium(u)
            a0, a1, _ = c.B.porpoises(e, u, T=10.0, kick=.02)
            o['kick'][nm, u] = (a0, a1)
    # chop
    o['chop'] = {}
    for hs, tp in ((.05, .95), CHOP, (.15, 1.5)):
        for u in (7., 10.): o['chop']['full', hs, u] = [slim(C.waves(u, hs, tp, seed=s)) for s in (1, 2, 3)]
        o['chop']['empty', hs, 10.] = [slim(E.waves(10., hs, tp, seed=s)) for s in (1, 2, 3)]
    o['chop']['tab 0', .10, 10.] = [slim(Case(tab=tab(1e-6)).waves(10., seed=s)) for s in (1, 2, 3)]
    o['chop_conv'] = {k: slim(c.waves(10., **kw)) for k, c, kw in (('base', C, {}), ('half step', C, dict(dt=5e-4)), ('81 stations', Case(n=81), {}), ('48 waves', C, dict(n=48)))}
    w = C.waves(10., seed=1)
    o['chop_log'] = dict(t=w['log'][:, 0], pitch=DEG(w['log'][:, 5]), az=w['az'] / G, ab=w['ab'] / G)
    # straight running heel and roll stiffness
    o['roll'] = {u: C.roll_stiffness(u) for u in (5., 7., 8.5, 10., 12.)}
    y0 = C.mp['cg'][1]
    o['heel'] = {}
    for nm, tc in (('as designed', y0), ('5 kg to port', y0 - .02), ('5 kg to starboard', y0 + .02)):
        c = Case(tcg=tc)
        for u in (5., 8., 10.):
            q = c.turn(u, 1e-6, T=10)
            o['heel'][nm, u] = (q['roll'], q['roll_sd'])
    # turns, both ways, worst lateral offset, and raised CG until something goes over
    o['turn'] = {}
    for nm, tc in (('as designed', y0), ('5 kg to port', y0 - .02), ('5 kg to starboard', y0 + .02)):
        c = Case(tcg=tc)
        for u, r in STEPS:
            for sg in (1, -1): o['turn'][nm, u, sg * r] = slim(c.turn(u, sg * r, T=8))
    o['gm_sweep'] = []
    for vcg in (C.mp['cg'][2] - .02, C.mp['cg'][2], .16, .18, .20, .22):
        for sg in (1, -1):
            c = Case(vcg=vcg, tcg=y0 + sg * .02)
            pk = [c.turn(u, sg * r, T=8) for u, r in ((5., 30), (6., 25), (7., 20), (8., 15), (10., 10))]
            o['gm_sweep'].append((vcg, c.gm(31)[0], sg, max(q['roll_peak'] for q in pk), any(q['capsize'] for q in pk)))
    # rudder allowed at each speed: peak roll for a step of the servo, and for a command limited to 60 deg/s, turning towards the heavy side
    o['rudder'] = {}
    for rate in (None, np.radians(60)):
        for sg in (1, -1):
            c = Case(tcg=y0 + sg * .02, **({'drate': rate} if rate else {}))
            for u in (6., 8., 10., 12.):
                for r in (5, 10, 15, 20, 25, 30):
                    q = c.turn(u, sg * r, T=6)
                    o['rudder'][('step' if rate is None else '60 deg/s'), sg, u, r] = (180. if q['capsize'] else q['roll_peak'], q['radius'], q['speed'])
    # rudder: slope and steady turning circle with and without the propeller race and with air on the suction side
    import rudder as RD
    o['blade'] = RD.blade(D)
    o['circle'] = {}
    for nm, kw in (('race, wet', {}), ('race, ventilated', dict(vent=1.)), ('no race, wet', dict(slip=0.)), ('no race, ventilated', dict(slip=0., vent=1.))):
        c = Case(**kw)
        for r in (15., 22.5, 25.5, 30.): o['circle'][nm, r] = slim(c.turn(6.2, -r, T=8))
    # race turn, to port as the software turns: blade wet, blade ventilated beyond 15 deg, and 5 kg moved to the inside
    o['race'] = {}
    V = Case(vent=1.)
    Q = Case(tcg=y0 - .02)
    for vt in (5., 6., 7., 8., 10.):
        for rd in (15, 19, 22.5, 26, 30):
            for nm, c in (('wet', C), ('ventilated', V), ('5 kg inside', Q)): o['race'][nm, vt, rd] = slim(half_lap(c, vt, rd))
    vt, rd = o['pick'] = 6., 22.5                                     # decided from this grid: 15 m radius, 75 % of full rudder
    o['quickest'] = pick(o)
    o['pick_var'] = {'stbd': slim(half_lap(C, vt, rd, sign=1)), 'stbd, 5 kg inside': slim(half_lap(Case(tcg=y0 + .02), vt, rd, sign=1)), 'empty': slim(half_lap(E, vt, rd))}
    for w in (15, 30, 60): o['pick_var'][f'rudder {w} deg/s'] = slim(half_lap(C, vt, rd, ramp=np.radians(w)))
    Q = Case(tcg=y0 - .02, rp=.20, lag=.10)                           # with the roll damper of pep_limits.py
    o['race_chop'] = {(h, sd): slim(half_lap(Q, vt, rd, W=WV.train(*CHOP, h, 24, sd))) for h in (180., 90., 0., 270.) for sd in (1, 2, 3)}
    # the autopilot's own limit: 22.5 deg, shrinking as 30 deg x 6.5 m/s / speed from 8.7 m/s
    o['law'] = {}
    for u in (6.5, 8., 10., 12.):
        for sg in (1, -1): o['law'][u, sg] = slim(Case(tcg=y0 + sg * .02).turn(u, sg * min(22.5, 30 * 6.5 / u), T=8))
    # beam chop with the roll damper at this loading
    q = Case(rp=.20, lag=.10, dmax=np.radians(19.5))
    o['damped'] = [slim(q.waves(10., *CHOP, T=30., heading=h, free=True, seed=sd)) for h in (90., 270.) for sd in (1, 2, 3, 4)]
    # window for the CG position
    o['window'] = {}
    for x in (.68, .69, .70, .71, .721, .728, .74, .75):
        w = Case(lcg=x)
        g = w.calm(np.arange(8, 12.1, .5))
        z = [slim(w.waves(10., seed=sd)) for sd in (1, 2, 3)]
        o['window'][x] = dict(growth=g[:, 3].max(), at=g[np.argmax(g[:, 3]), 0], margin=np.nanmin(g[:, 8]), trim10=float(np.interp(10, g[:, 0], g[:, 1])), drag10=float(np.interp(10, g[:, 0], g[:, 2])), trim12=g[-1, 1], deck=max(v['deck'] for v in z), pitch_min=min(v['pitch_min'] for v in z))
    # waves on the bow quarter, damper on: the hard case for accelerations
    q = Case(rp=.20, lag=.10, dmax=np.radians(19.5))
    o['quarter'] = {u: [slim(q.waves(u, *CHOP, T=30., heading=h, free=True, seed=sd)) for h in (135., 225.) for sd in (1, 2, 3)] for u in (6., 8., 10.)}
    # stopping
    o['stop'] = {}
    for nm, W in (('calm', P.NOWAVE), ('head', WV.train(*CHOP, 180., 24, 1)), ('following', WV.train(*CHOP, 0., 24, 1)), ('beam', WV.train(*CHOP, 90., 24, 1))):
        for br in (0, 80): o['stop'][nm, br] = slim(chop_throttle(C, W=W, brake=br))
    # hands-off yaw: rudder fixed at zero after a small yaw-rate kick
    e = C.B.equilibrium(10.)
    s = C.B.start(e, 10.)
    s[11] = .05
    lg, _, _ = C.B.run(s, 6., P.ctl(10., rudder=0., ff=s[12]), lock=P.FREE)
    o['yaw'] = np.c_[lg[:, 0], DEG(lg[:, 6]), DEG(lg[:, 12])][::20]
    return o


SAFE = 30.0                                                           # deg, nominal peak roll: tank data behind the model end here, deck edge goes under near 41
LAPSE = 45.0                                                          # deg, worst loading or chop


def pick(o):
    """Quickest race turn whose peak roll stays inside both limits and which does not get slower when the blade ventilates."""
    r = o['race']
    q = {}
    for vt, rd in {k[1:] for k in r}:
        w, v, i = (r[n, vt, rd] for n in ('wet', 'ventilated', '5 kg inside'))
        if w['ok'] and v['ok'] and i['ok'] and w['roll'] <= SAFE and i['roll'] <= LAPSE: q[vt, rd] = max(w['time'], v['time']) + .1 * w['lateral_g']          # near ties go to the gentler turn
    return min(q, key=q.get)


def worst(o, key, load='full'):
    c = o['calm'][load]
    return c[c[:, 0] >= 8][:, 3].max()


def checks(R, o):
    c, D = R.check, design('pep')
    m = lambda L, k: float(np.mean([x[k] for x in L]))
    M = lambda L, k: float(np.max([x[k] for x in L]))
    for i, nm, tx in (('S1', 'full', 'payload on'), ('S2', 'empty', 'payload removed')):
        g = worst(o, '', nm)
        c(i, 'pep', f'No porpoising from 8 to 12 m/s, {tx}: fastest growth of heave-pitch motion', '2D+t strip model, eigenvalues, confirmed by kicked time runs', g, '1/s', '<= -0.2', -.2 - g, g <= -.2, 'speed runs with IMU log, 6 to top speed')
    w = max(v['roll_max'] if v['done'] else 180 for v in o['damped'])
    c('S17b', 'pep', 'Peak roll at 10 m/s across 0.10 m chop with the roll damper', '6-DOF strip model, lower bound of roll stiffness', w, 'deg', '<= 45', 45 - w, w <= 45, 'beam runs in rising chop')
    e = np.nanmin(o['calm']['full'][2:, 8])
    c('S3', 'pep', 'Trim margin to the lower of two published porpoising limits, 8-12 m/s', 'Savitsky equilibrium, Savitsky chart and Celano fit', e, 'deg', '>= 0.5', e - .5, e >= .5, 'same runs')
    g = worst(o, '', 'lcg -20')
    c('S4', 'pep', 'Still stable with the CG 20 mm further aft than drawn', 'strip model', g, '1/s', '<= 0', -g, g <= 0, 'same runs, payload slid aft')
    L = o['chop']['full', .10, 10.]
    c('S5', 'pep', 'Deck edge stays dry at 10 m/s in 0.10 m chop (freeboard left)', 'time domain, 3 seeds x 40 s', -M(L, 'deck'), 'm', '>= 0.05', -M(L, 'deck') - .05, M(L, 'deck') <= -.05, 'chop run on video')
    c('S6', 'pep', 'Highest vertical acceleration at the CG in 0.10 m chop, 10 m/s', 'time domain, 3 seeds x 40 s', max(M(L, 'acg_max'), M(o['chop']['empty', .10, 10.], 'acg_max')), 'g', '<= 5 (electronics and tray load case)', 5 - max(M(L, 'acg_max'), M(o['chop']['empty', .10, 10.], 'acg_max')), max(M(L, 'acg_max'), M(o['chop']['empty', .10, 10.], 'acg_max')) <= 5, 'IMU log in chop')
    w = M(o['quarter'][10.], 'acg_max')
    c('S6b', 'pep', 'Same with the chop on the bow quarter, where the lowered side lands almost flat', '6-DOF strip model, 6 runs x 30 s, roll damper on', w, 'g', '<= 5 (electronics and tray load case)', 5 - w, w <= 5, 'IMU log in chop, 200 Hz or faster')
    h = max(abs(v[0]) for (nm, u), v in o['heel'].items() if nm == 'as designed')
    c('S7', 'pep', 'Heel on a straight course from propeller torque', '6-DOF strip model', h, 'deg', '<= 5', 5 - h, h <= 5, 'speed runs with IMU log')
    h = max(abs(v[0]) for v in o['heel'].values())
    c('S8', 'pep', 'Heel on a straight course with 5 kg moved to the wrong side', '6-DOF strip model', h, 'deg', '<= 15', 15 - h, h <= 15, 'speed runs with offset ballast')
    k = min(v['strip'] for v in o['roll'].values())
    w = max(v[1] for v in o['heel'].values())
    c('S8b', 'pep', 'No chine walking: roll oscillation left after 7 s at 5-10 m/s', '6-DOF strip model', w, 'deg rms', '<= 0.5', .5 - w, w <= .5, 'speed runs with IMU log')
    c('S9', 'pep', 'Roll stiffness left at speed after rudder and shaft are counted', 'strip model (Lewandowski formula is 1.5-2 times higher)', k, 'N m/rad', '>= 15', k - 15, k >= 15, 'heel weight test under way')
    q = [v for (nm, u, r), v in o['turn'].items() if u <= 8]
    pk = max(v['roll_peak'] if not v['capsize'] else 180 for v in q)
    c('S10', 'pep', 'Peak roll after full rudder at 5-8 m/s, worst side and 5 kg offset', '6-DOF strip model (tank data only to 30 deg heel)', pk, 'deg', '<= 45', 45 - pk, pk <= 45, 'progressive turn trials')
    q = [v for (nm, u, r), v in o['turn'].items() if u == 10. and abs(r) == 30]
    pk = max(v['roll_peak'] if not v['capsize'] else 180 for v in q)
    c('S11', 'pep', 'Same at 10 m/s with full rudder and no limiter', '6-DOF strip model (tank data only to 30 deg heel)', pk, 'deg', '<= 45', 45 - pk, pk <= 45, 'do not test; limit rudder with speed')
    vt, rd = o['pick']
    w = o['race']['wet', vt, rd]['roll']
    c('S13', 'pep', f'Peak roll in the recommended race turn ({vt:.0f} m/s, {rd:.1f} deg rudder)', '6-DOF strip model', w, 'deg', '<= 30 (range of the tank data)', SAFE - w, w <= SAFE, 'progressive turn trials with IMU log')
    w = max([o['race']['5 kg inside', vt, rd]['roll']] + [v['roll'] if v['ok'] else 180 for v in o['race_chop'].values()] + [v['roll'] if v['ok'] else 180 for v in o['pick_var'].values()])
    c('S14', 'pep', 'Same with 5 kg inside in 0.10 m chop from any side (roll damper on), without payload, or to starboard', '6-DOF strip model, 3 seeds', w, 'deg', '<= 45', LAPSE - w, w <= LAPSE, 'turn trials in chop')
    w = max(180 if v['capsize'] else v['roll_peak'] for v in o['law'].values())
    c('S15', 'pep', 'Peak roll at the autopilot rudder limit (22.5 deg to 8.7 m/s, then 1/speed), 5 kg inside', '6-DOF strip model', w, 'deg', '<= 45', LAPSE - w, w <= LAPSE, 'turn trials')
    s = [v for v in o['stop'].values()]
    b = min(v['trim_min'] for v in s)
    dk = max(v['deck'] for (n_, br), v in o['stop'].items() if n_ != 'beam')
    c('S12', 'pep', 'Throttle cut or 80 N reverse at 10 m/s in chop: deck edge stays dry', '6-DOF strip model', -dk, 'm', '>= 0', -dk, dk <= 0, 'crash stop in chop')


def summary(o):
    r = {str(k): v for k, v in o.items() if k not in ('chop_log',)}
    f = lambda d: {str(k): f(v) for k, v in d.items()} if isinstance(d, dict) else d
    return f(r)
