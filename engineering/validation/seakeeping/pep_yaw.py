"""Bracket: how the boat behaves if drift rolls it as hard as the CFD run at 3 deg of yaw says (../cfd/cases/roll_v10_h0_y3, one grid, bare hull).

First the same pose in the strip model, then the runs that decide safety with the roll-in moment from drift raised until strip model plus addition carry
the moment of the CFD, per newton of lift. Only the slope at zero heel is known from the CFD; it is kept at all heel angles, although tank prisms show
less of it at 15 deg of heel, and at all speeds. The variants 'fading' lower it linearly to the tank value at 14 deg of heel instead."""
import hashlib
import inspect
import json
import multiprocessing as mp
import pickle
import numpy as np
from common import CACHE, G, HERE, design_hash
import planing as P
import strip as S
import waves as WV
from pep import Case, DEG
import pep_limits as L
from pep_limits import BASIS, DRIFT, GAIN, LAG, ROLL, SEAS, DIRS, caps, worst, slim
import pep_crew

CFD_HULL = 60.                                                        # best supported hull roll stiffness in ../cfd/ROLL.md [N m/rad]
GRID = .29                                                            # grid uncertainty of the roll moment on that mesh, from the heeled runs
# rudder limits in deg and deg m/s: into the roll min(cap, into / speed); away from it up to min(30, out / speed), reached at 15 deg of roll, while the damper works
LIMIT = {'adopted': (20., 140., 195.), 'same limit both ways': (20., 140., 0.), 'earlier': (30., 195., 0.)}
SPEEDS = (5., 6., 7., 7.5, 8., 9., 10., 11.)
SIN3 = np.sin(np.radians(3.))


def hull(C, rho, cg, zcg, u, trim, yaw, heel=0., n=161):
    """Bare hull of the strip model held at a fixed pose: loads about the CG in body axes, as the CFD reports them."""
    h = S.pep(C.L, rho, n)
    s = np.zeros(14)
    s[2], s[3:6] = -zcg, np.radians([heel, trim, yaw])
    R = S._rot(*s[3:6])
    s[6:9] = R.T @ [u, 0, 0]
    F, A = np.zeros(6), np.zeros((6, 6))
    S.hull_forces(s, 0., np.ascontiguousarray(h.table(np.array([cg[0], 0., cg[1]]))), rho, h.beam, np.array(S.CONST, float), P.NOWAVE, F, A)
    return dict(K=float(F[3]), Y=float(F[1]), N=float(F[5]), lift=float(-(R @ F[:3])[2]))


def compare(C):
    """Same pose, reference point and axes. coef = roll moment over lift x beam x sin(yaw)."""
    r = json.loads((HERE / '../cfd/cases/roll_v10_h0_y3/case.json').read_text())
    f, b, W = r['forces'], C.L.BC, C.mp['mass'] * G
    q = hull(C, r['rho'], r['cg'], r['zcg'], r['speed'], r['trim'], r['yaw'])
    coef = lambda x: x['K'] / (x['lift'] * b * SIN3)
    add = DRIFT * W * b * SIN3
    e = C.B.equilibrium(10.)
    own = hull(C, C.rho, C.mp['cg'][[0, 2]], -e['z'], 10., e['trim'], 3.)
    cfd = {k: f[k] for k in ('K', 'Y', 'N', 'lift')}
    drift = coef(cfd) - own['K'] / (W * b * SIN3)                     # what has to be added to the strips to carry the CFD's moment at our weight
    # prisms without heel at 6 deg of trim, the closest to our 3 deg
    import verify as V
    T = []
    for tau, psi, ph, cl, cv, K, Y in V.DRIFTED:
        k, y, _ = V.prism_pose(ph, cl, cv, tau, psi)
        m = cl * np.radians(psi)
        T.append((tau, ph, (K - V.KGB * Y) / m, (k - V.KGB * y) / m, .0045 * (14 / cv) ** 2 / m))
    T = np.array(T)

    def pool(tau, lo, hi):
        t = T[(T[:, 0] == tau) & (T[:, 1] >= lo) & (T[:, 1] <= hi)]
        w = 1 / t[:, 4] ** 2
        a = lambda j: float((w * t[:, j]).sum() / w.sum())
        sd = float(np.sqrt(max((w * (t[:, 2] - t[:, 3] - a(2) + a(3)) ** 2).sum() / max(len(t) - 1, 1), 1) / w.sum()))
        return dict(n=len(t), test=a(2), strip=a(3), missing=a(2) - a(3), err=sd)
    return dict(cfd=cfd, strip=q, own=own, add=float(add), coef=dict(cfd=coef(cfd), strip=coef(q)), drift=float(drift), W=float(W), cg_cfd=r['cg'], cg=C.mp['cg'].tolist(),
                shift=float(abs(cfd['Y']) * abs(r['cg'][1] - C.mp['cg'][2])), prism={'6 deg, upright': pool(6, 0, 0), '6 deg, heeled 10-15': pool(6, 10, 15), '12 deg, upright': pool(12, 0, 0)})


def fin(C, cmp):
    """Strut fin replaced by one that also carries the side force and yaw moment the strips miss at that yaw angle (scaled with speed squared)."""
    b = C.B.b
    k = .5 * C.rho * 100 * b[P.B_AS] * b[P.B_CLS]                     # N per rad of drift at 10 m/s
    y, n = (cmp['cfd']['Y'] - cmp['strip']['Y']) / SIN3, (cmp['cfd']['N'] - cmp['strip']['N']) / SIN3
    return dict(as_=b[P.B_AS] * (k + y) / k, xs=(k * b[P.B_XS] + n) / (k + y), zs=k * b[P.B_ZS] / (k + y))


def variants(C, cmp):
    """Stiffness (low = strips as they are, basis = design basis) and roll-in moment (fading to the tank value at 14 deg of heel = best estimate, constant = worst case)."""
    k = C.roll_stiffness(10.)
    kb = lambda d: d * cmp['W'] * C.L.BC
    best = (BASIS - 1) * k['strip_hull']
    full, fade = dict(kb=kb(cmp['drift'])), dict(kb=kb(cmp['drift']), kbf=1 - cmp['prism']['6 deg, heeled 10-15']['missing'] / cmp['drift'])
    o = {'low, fading': dict(kx=0., **fade), 'basis, fading': dict(kx=best, **fade), 'low, constant': dict(kx=0., **full), 'basis, constant': dict(kx=best, **full),
            'CFD stiffness, drift and yaw moment': dict(kx=CFD_HULL - k['strip_hull'], **full, **fin(C, cmp)),
            'low, constant plus CFD grid band': dict(kx=0., kb=kb(cmp['drift'] + GRID * cmp['coef']['cfd']))}
    return {n: {k: float(f'{v:.6g}') for k, v in q.items()} for n, q in o.items()}


def flown(c, sign=-1, v=6., radius=17., rudder=17., u0=10., W=P.NOWAVE, T=60.):
    """Race turn as the autopilot flies it: brakes to v before the arc, then holds the turn rate v / radius with rudder feed-forward and rate feedback."""
    B = c.B
    e, ev = B.equilibrium(u0), B.equilibrium(v)
    s, t, dt, logs = B.start(e, u0), 0., .1, []
    ff, s[0], phase, t0 = s[12], -30., 0, None
    while t < T:
        if phase == 0 and s[0] >= -2.2 * (u0 - v): phase = 1
        if phase == 1 and s[0] >= 0: phase, t0 = 2, t
        if phase == 2 and sign * s[5] > np.pi - max(.2, abs(s[11]) * .45): phase, t1 = 3, t
        k = {0: P.ctl(u0, 0., yaw_rate=.6, ff=ff), 1: P.ctl(v, 0., yaw_rate=.6, ff=ev['drag']), 2: P.ctl(v, s[5] + sign * 1.5, yaw_rate=v / radius, ff=ev['drag'], bias=sign * np.radians(rudder)),
             3: P.ctl(u0, sign * np.pi, yaw_rate=.6, ff=ff)}[phase]
        lg, s, _ = B.run(s, dt, k, W=W, lock=P.FREE, every=10, t0=t)
        t += dt
        logs.append(lg)
        if not np.isfinite(s[2]) or abs(s[3]) > 1.4: return dict(roll=180., radius=np.nan)
        if phase == 3 and t > t1 + 5: break
    q = np.concatenate(logs)
    m = (np.abs(q[:, 6]) > np.pi / 4) & (np.abs(q[:, 6]) < 3 * np.pi / 4)
    return dict(roll=float(DEG(np.abs(q[:, 4]).max())), radius=float((np.hypot(q[m, 7], q[m, 8]) / np.abs(q[m, 12])).mean()), rudder=float(np.abs(DEG(q[m, 14])).mean()))


def trim_rudder(c, sign, radius=17., v=6.):
    """Feed-forward rudder [deg] with which the calm turn has the wanted radius (the autopilot finds it by its integral and path terms)."""
    a = 17.
    for _ in range(4):
        q = flown(c, sign, v=v, radius=radius, rudder=a)
        if not np.isfinite(q['radius']): return a
        a = float(np.clip(a * (q['radius'] / radius) ** 1.5, 5., 28.))
    return a


def case(kw, y0, kg=0., side=1, damper=True, limit='adopted'):
    """side = +1: the extra weight sits to starboard, 4 mm of the CG per kg. Damper and limits as in software/ardupilot/scripts/pep_rolldamp.lua."""
    cap, into, out = LIMIT[limit]
    return Case(**dict(kw, rp=GAIN if damper else 0., rv0=1., lag=LAG, tcg=y0 + side * .004 * kg, dmax=np.radians(cap), kin=np.radians(into), kout=np.radians(out) if damper else 0.))


def step(kw, y0, u, kg, damper=True, limit='adopted', T=12.):
    """Full rudder from straight running, held for T, both ways, extra weight on the inside. Highest peak roll."""
    out = []
    for sg in (1, -1):
        v = case(kw, y0, kg, sg, damper, limit).turn(u, sg * 30., T=T)
        out.append(180. if v['capsize'] else float(v['roll_peak']))
    return max(out)


def chop(kw, y0, u, way, kg, limit='adopted'):
    c = case(kw, y0, kg, -1, limit=limit)
    return [slim(c.waves(u, *SEAS[2], T=30., heading=h, free=True, seed=sd)) for h in DIRS[way] for sd in (range(1, 7) if way == 'beam' else range(1, 5))]


def turn(kw, y0, radius, kg, sea, damper=True, v=6.):
    """Race turn as flown, extra weight inside: calm both ways, in 0.10 m chop from four sides to port, as the race goes. (peak roll, radius, rudder) of each run."""
    out = []
    for sg in (-1,) if sea else (-1, 1):
        c = case(kw, y0, kg, sg, damper)
        a = trim_rudder(c, sg, radius, v)
        for W in [WV.train(*SEAS[2], h, 24, sd) for h in (180., 90., 0., 270.) for sd in (1, 2)] if sea else [P.NOWAVE]:
            q = flown(c, sg, v=v, radius=radius, rudder=a, W=W)
            out.append((q['roll'], q['radius'], q.get('rudder', np.nan)) if q['roll'] < 80 else (180., np.nan, np.nan))
    return out


def lost(kw, y0, react): return L.failure(case(kw, y0), react=react)


def crew(kw, y0, d, hs, way):
    """One row of the crew table: speeds upwards until one fails."""
    c, o = case(kw, y0, damper=bool(d)), {}
    for u in pep_crew.SPEEDS:
        hh = pep_crew.HEAD[way]
        o[u] = L.runs(c, u, next(x for x in SEAS if x[0] == hs), hh, seeds=(1, 2, 3, 4) if len(hh) == 1 else (1, 2, 3))
        if not pep_crew.ok(o[u]): break
    return o


def crew2(kw, y0, hs, way, u, kg):
    """One cell of the crew table with weight off centre to port."""
    return L.runs(case(kw, y0, kg, -1), u, next(x for x in SEAS if x[0] == hs), pep_crew.HEAD[way], seeds=(1, 2, 3))


JOBS = dict(step=step, chop=chop, turn=turn, lost=lost, crew=crew, crew2=crew2)


def jobs():
    four = ('low, fading', 'basis, fading', 'low, constant', 'basis, constant')
    cfd, edge = 'CFD stiffness, drift and yaw moment', 'low, constant plus CFD grid band'
    J = [(v, 'step', (u, kg, True, 'adopted')) for v in (*four, cfd, edge) for u in SPEEDS for kg in (0, 2, 5)]
    J += [(v, 'step', (u, kg, False, 'adopted')) for v in four for u in (3., 4., 5., 6., 7., 8., 10.) for kg in (0, 2)]
    J += [(v, 'step', (u, 2, d, 'earlier')) for v in ('low, fading', 'low, constant') for u in (6., 6.5, 8., 10.) for d in (True, False)]
    J += [(v, 'chop', (u, w, kg, 'adopted')) for v in ('low, constant', 'low, fading') for u in (10., 8.) for w in ('beam', 'bow quarter') for kg in (0, 2)]
    J += [(v, 'chop', (10., w, kg, 'same limit both ways')) for v in ('low, constant', 'low, fading') for w in ('beam', 'bow quarter') for kg in (0, 2)]
    J += [(v, 'lost', (r,)) for v in ('low, constant', 'low, fading') for r in (1.5, None)]
    J += [(v, 'turn', a) for v in ('low, constant', 'low, fading') for a in ((17., 2, True, True), (17., 0, False, True), (17., 2, False, True), (17., 5, False, True), (20., 0, False, True), (20., 2, False, True), (20., 5, False, True), (20., 2, True, True), (17., 5, True, True))]
    J += [(v, 'turn', (17., 5, False, d)) for v in ('low, fading', 'basis, fading') for d in (False, True) if (v, d) != ('low, fading', True)]
    # in head and following seas the boat does not drift: pep_crew.py has those rows
    J += [(v, 'crew', (d, sea[0], w)) for v, d in (('low, fading', 1), ('low, constant', 1), ('low, fading', 0)) for sea in pep_crew.SEA[::-1] for w in ('bow quarter', 'beam')]
    # single slams decide on the bow quarter: the same cells with 2 kg off centre
    J += [(v, 'crew2', (hs, 'bow quarter', u, 2)) for v in ('low, fading', 'low, constant') for hs, u in ((.10, 8.), (.10, 7.), (.15, 6.), (.15, 5.), (.05, 10.))]
    return J


def setup():
    L.limiter = lambda u: np.radians(LIMIT['adopted'][0])             # in the workers only: runs() and failure() of pep_limits set the cap, the 1/speed part is in Case


def one(a):
    """One job. Kept on disk under the code and boat that made it, so an interrupted study goes on where it stopped."""
    nm, kw, y0, kind, arg, src = a
    f = CACHE / f'yaw_{hashlib.sha256((src + inspect.getsource(JOBS[kind]) + repr((sorted((k, float(v)) for k, v in kw.items()), kind, arg))).encode()).hexdigest()[:16]}.pkl'
    if f.exists(): return (nm, kind, arg), pickle.loads(f.read_bytes())
    r = JOBS[kind](kw, y0, *arg)
    f.write_bytes(pickle.dumps(r))
    short = {'step': lambda: round(r), 'chop': lambda: (caps(r), round(worst(r)), 'g', round(max(x['acg_max'] for x in r), 1)), 'turn': lambda: [tuple(np.round(x, 1).tolist()) for x in r],
             'crew2': lambda: (caps(r), round(worst(r)), 'g', round(max(x['acg_max'] for x in r), 1)), 'lost': lambda: [(round(x['t45'], 1), round(x['peak'])) for x in r],
             'crew': lambda: {u: (caps(q), round(worst(q)), round(max(x['acg_max'] for x in q), 1)) for u, q in r.items()}}[kind]()
    print(f'  {nm} | {kind} {arg}: {short}', flush=True)
    return (nm, kind, arg), r


def study():
    C = Case()
    o = dict(load={k: v for k, v in C.mp.items() if k != 'inertia'}, compare=compare(C))
    o['variants'] = V = variants(C, o['compare'])
    print('  compare', o['compare'], '\n  variants', V, flush=True)
    src = ''.join(inspect.getsource(f) for f in (flown, trim_rudder, case)) + repr(LIMIT) + design_hash('pep') + ''.join((HERE / f'{m}.py').read_text() for m in ('strip', 'planing', 'rudder', 'pep', 'waves', 'pep_limits'))
    with mp.Pool(2, setup) as p: o['runs'] = dict(p.imap(one, [(n, V[n], C.mp['cg'][1], k, a, src) for n, k, a in jobs()], chunksize=1))
    return o


BEST, WORST, EDGE = 'low, fading', 'low, constant', 'low, constant plus CFD grid band'


def peak(o, v, speeds, kg, damper=True, limit='adopted'):
    """Highest peak roll after full rudder over the speeds; 180 = capsize."""
    return max(o['runs'][v, 'step', (u, kg, damper, limit)] for u in speeds)


def chops(o, v, way, speeds=(8., 10.), kgs=(0, 2), limit='adopted'):
    return [x for u in speeds for kg in kgs for x in o['runs'][v, 'chop', (u, way, kg, limit)]]


def race(o, v, kgs=(0, 2), radii=(17., 20.)):
    """Highest peak roll in the race turn as flown, calm water and 0.10 m chop."""
    return max(x[0] for (n, k, a), q in o['runs'].items() if n == v and k == 'turn' and a[3] and a[0] in radii and a[1] in kgs for x in q)


def survivable(o, v, kg, lim=ROLL):
    """Highest speed tested up to which full rudder without the damper stays under lim."""
    ok = 0.
    for u in sorted({a[0] for (n, k, a) in o['runs'] if n == v and k == 'step' and a[1:] == (kg, False, 'adopted')}):
        if o['runs'][v, 'step', (u, kg, False, 'adopted')] > lim: break
        ok = u
    return ok


def rows(o, v, crew, tabs):
    """Crew table rows in the form of pep_crew: beam and bow quarter from here; head and following seas, where the boat does not drift, from there. Following
    seas end where the bow goes under with the tab strength of the CFD (pep_tabs)."""
    q = dict(rows={**{k: q for k, q in crew['rows'].items() if k[2] in ('head', 'following')}, **{(a[0], a[1], a[2], u): L_ for (n, k, a), q in o['runs'].items() if n == v and k == 'crew' for u, L_ in q.items()}}, load=o['load'])
    for (n, k, a), more in o['runs'].items():
        if k == 'crew2' and n == v and (1, *a[:3]) in q['rows']: q['rows'][1, *a[:3]] = q['rows'][1, *a[:3]] + more
    for hs in {k[2] for k in tabs['astern']}:
        wet = [u for (st, d, h, u), x in tabs['astern'].items() if d == 2 and h == hs and (x['dives'] or x['deck'] > 0)]
        for k in list(q['rows']):
            if wet and k[1:3] == (hs, 'following') and k[3] >= min(wet):
                if k[3] == min(wet): q['rows'][k] = [dict(done=False, roll_max=180., acg_max=np.nan)]
                else: del q['rows'][k]
    return q


def checks(R, o):
    c = R.check
    r = o['runs']
    low = '6-DOF strip model, lowest roll stiffness, roll moment from drift of CFD and tank'
    lim = '20 deg, above 7 m/s 140 / speed'
    ok = lambda i, claim, how, w, test='progressive turn trials with IMU log': c(i, 'pep', claim, how, w, 'deg', '<= 45', ROLL - w, w <= ROLL, test)
    ok('S10', f'Peak roll after full rudder at 5-8 m/s, worst side, 5 kg offset, rudder limit {lim}', low, peak(o, BEST, (5., 6., 7., 7.5, 8.), 5))
    ok('S11', 'Same at 9-11 m/s', low, peak(o, BEST, (9., 10., 11.), 5))
    ok('S14b', 'Peak roll in a race turn of 17 m at 6 m/s (the course now uses 20 m), 5 kg inside, damper off', low, max(x[0] for v in (BEST, 'basis, fading') for x in r[v, 'turn', (17., 5, False, False)]))
    ok('S14c', 'Same with the damper on', low, max(x[0] for v in (BEST, 'basis, fading') for x in r[v, 'turn', (17., 5, False, True)]))
    ok('S14d', 'Same with the damper on in 0.10 m chop from four sides', low + ', 8 runs', max(x[0] for x in r[BEST, 'turn', (17., 5, True, True)]), 'turn trials in chop')
    ok('Y1', 'Peak roll after full rudder without the damper up to 6 m/s, 2 kg offset', low, peak(o, BEST, (3., 4., 5., 6.), 2, False))
    ok('Y2', 'Peak roll in 0.10 m beam chop at 8 and 10 m/s, 0 and 2 kg off centre, damper inside the new rudder limits', low + ', 48 runs', worst(chops(o, BEST, 'beam')), 'beam runs in rising chop')
    ok('Y3', 'Same with the chop on the bow quarter', low + ', 32 runs', worst(chops(o, BEST, 'bow quarter')), 'same')
    ok('Y4', 'Damper lost at 10 m/s in 0.10 m beam chop, speed set to 6 m/s after 1.5 s', low + ', 12 runs', worst([dict(roll_max=x['peak'], done=not x['capsize']) for x in r[BEST, 'lost', (1.5,)]]), 'switch the damper off at 6 m/s first')
    w = max(x['acg_max'] for x in chops(o, BEST, 'bow quarter', (10.,)))
    c('Y5', 'pep', 'Highest vertical acceleration at the CG at 10 m/s in 0.10 m chop on the bow quarter', low + ', 16 runs of 30 s', w, 'g', f'<= {pep_crew.LOAD:g} (load case of the mounts)', pep_crew.LOAD - w, w <= pep_crew.LOAD, 'IMU log in chop, 200 Hz or faster')
    b = 'bracket: moment of the CFD run at 3 deg of yaw kept at all heel angles, lowest roll stiffness'
    ok('B1', '(bracket) Full rudder at 5-11 m/s, 2 kg offset, damper on', b, peak(o, WORST, SPEEDS, 2))
    ok('B1b', '(bracket) Same with 5 kg offset', b, peak(o, WORST, SPEEDS, 5))
    ok('B2', '(bracket) 0.10 m beam chop at 8 and 10 m/s, 0 and 2 kg off centre', b + ', 48 runs', worst(chops(o, WORST, 'beam')), 'beam runs in rising chop')
    ok('B3', '(bracket) Same with the chop on the bow quarter', b + ', 32 runs', worst(chops(o, WORST, 'bow quarter')), 'same')
    ok('B4', '(bracket) Race turn, 17 and 20 m at 6 m/s, 0 and 2 kg inside, calm and 0.10 m chop', b, race(o, WORST), 'turn trials in chop')
    ok('B5', '(bracket) Damper lost at 10 m/s in 0.10 m beam chop, speed set to 6 m/s after 1.5 s', b + ', 12 runs', worst([dict(roll_max=x['peak'], done=not x['capsize']) for x in r[WORST, 'lost', (1.5,)]]), 'switch the damper off at 6 m/s first')
    ok('B6', '(bracket) Full rudder without the damper up to 6 m/s, 2 kg offset', b, peak(o, WORST, (3., 4., 5., 6.), 2, False))
    ok('B7', '(bracket) As B1 with the CFD moment raised by its grid uncertainty', b + ' + 29 %', peak(o, EDGE, SPEEDS, 2))


DISPOSITION = {
    'B1': 'Accepted: 0.4 deg over, at 7.5 m/s only, no capsize, and the best estimate is 26 deg. If trials show more roll than the best estimate, 19 deg up to 7 m/s and 140 / speed above brings it to 44 deg. The contactor opens at 45 deg.',
    'B6': 'Accepted: 0.1 deg over at 6 m/s, no capsize, best estimate 34 deg. Without the damper 6 m/s is the highest speed, not a target.',
    'Y5': 'The crew table allows less speed there. The structure track has checked the parts at 15.2 g.',
    'B1b': 'Accepted: 5 kg on the wrong side is more than the dock lean check lets through, and the bracket is worse than the tank shows beyond 10 deg of heel. At 45 deg the contactor opens.',
    'B7': 'Accepted as an edge: the CFD would have to be 29 % too low and its moment would have to stay constant with heel, while the tank shows it falling to a quarter. Turn trials rise from 4 m/s in steps with an IMU log, and the contactor opens at 45 deg.'}


def summary(o):
    g = lambda L_: dict(capsizes=caps(L_), peaks=[round(v['roll_max']) if v['done'] else 'capsize' for v in L_], g=round(max(v['acg_max'] for v in L_), 2))
    f = dict(step=lambda q: q, turn=lambda q: [list(x) for x in q], lost=lambda q: q, chop=g, crew2=g, crew=lambda q: {f'{u:g} m/s': g(L_) for u, L_ in q.items()})
    return dict(compare=o['compare'], variants=o['variants'], rudder_limit_deg=LIMIT, runs={f'{n} | {k} {a}': f[k](q) for (n, k, a), q in o['runs'].items()})


if __name__ == '__main__':
    C = Case()
    c = compare(C)
    print(json.dumps(c, indent=1, default=float)); print(variants(C, c)); print(len(jobs()), 'jobs')
