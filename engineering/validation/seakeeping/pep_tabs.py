"""Trim tabs with the strength of the CFD run ../cfd/cases/pep_v10_tabs2 instead of Savitsky and Brown (1976): trim, porpoising, drag and running in chop
from ahead and astern, loaded and without payload, at 1, 2 and 3 deg.

The CFD gives the tabs two parts: a flat plate behind the transom (longer bottom) already lifts, and the bend adds to it. The strip hull has no plate, so
`CFD, whole tab` is what is to be compared with the hull without tabs; `CFD, bend only` leaves the plate out."""
import json
import multiprocessing as mp
import numpy as np
from common import HERE, design
import planing as P
from pep import Case, CHOP
from pep_limits import SEAS

LCGS, SPEEDS, ANGLES = (.710, .721, .728), (8., 9., 10., 11., 12.), (0., 1., 2., 3.)
AFT = (.700, .710, .721)                                              # at 3 deg, the remedy for bouncing or a CG too far aft
BEND = dict(lift=47., mom=-28., drag=2.9)                              # 0 to 2 deg, both tabs, from the cfd track
GROWTH = -.2                                                          # 1/s, criterion S1


def loads():
    """Loads of both tabs at 10 m/s [N, N m about the CG at 0.721 m] by angle, for each strength."""
    f = lambda n: json.loads((HERE / f'../cfd/cases/{n}/case.json').read_text())
    a, b = f('pep_v10_eq_edge1'), f('pep_v10_tabs2')
    assert (a['trim'], a['draft'], a['cg']) == (b['trim'], b['draft'], b['cg'])
    whole = {k: b['forces'][k] - a['forces'][k] for k in BEND}         # case.json has both sides of the boat
    q, bm = design('pep')['structure']['trim_tab'], design('pep')['hull']['chine_beam']
    s2 = np.sin(np.radians(b['trim']))
    o = {}
    for d in ANGLES:
        L = P.tab_vector(q['chord_mm'] / 1e3, 2 * q['span_mm'] / 1e3, d)
        n = L['ftab'] * .5 * b['rho'] * 100
        o['formula', d] = dict(lift=n, mom=-n * (b['cg'][0] - .6 * bm), drag=n * (L['ctab'] + s2))
        o['CFD, bend only', d] = {k: v * d / 2 for k, v in BEND.items()}
        o['CFD, whole tab', d] = {k: whole[k] - BEND[k] * (1 - d / 2) for k in BEND}
    return o, dict(rho=b['rho'], lcg=b['cg'][0], s=s2, beam=bm)


def case(x, load, ref, payload=True, **k):
    c = Case(lcg=x if payload else None, payload=payload, **k)
    n, b = load['lift'], c.B.b
    b[P.B_FTAB] = n / (.5 * ref['rho'] * 100)
    b[P.B_CTAB] = load['drag'] / n - ref['s'] if n else 0.
    b[P.B_XT] = (ref['lcg'] + load['mom'] / n) / ref['beam'] if n else .6
    return c


def chop(c, u, heading, seeds, sea=CHOP):
    """Heave and pitch only. Lowest pitch, highest deck edge above water (-) and runs that end in a nose-dive."""
    q, dives = [], 0
    for sd in seeds:
        try: v = c.waves(u, *sea, T=30., heading=heading, seed=sd)
        except IndexError: v = dict(done=False)                       # over before the evaluation starts at 4 s
        if v['done']: q.append(v)
        else: dives += 1
    return dict(dives=dives, n=len(seeds), pitch_min=float(min((v['pitch_min'] for v in q), default=np.nan)), deck=float(max((v['deck'] for v in q), default=np.nan)), acg=float(max((v['acg_max'] for v in q), default=np.nan)))


def one(a):
    st, d, x, load, ref, payload = a
    c = case(x, load, ref, payload)
    r = dict(calm=[(u, e['trim'], e['drag'], float(c.B.growth(e, u).real.max())) for u in SPEEDS for e in [c.B.equilibrium(u)]], chop={})
    r['chop']['ahead', 10.] = chop(c, 10., 180., (1, 2, 3))
    for u in ((8., 10.) if d == 3 else (10.,)) if payload else (6., 8., 10.): r['chop']['astern', u] = chop(c, u, 0., range(1, 7))
    g = r['calm']
    print(f"  tabs {st} {d:g} deg, {'LCG %.3f' % x if payload else 'no payload'}: trim {g[0][1]:.2f}/{g[2][1]:.2f}/{g[4][1]:.2f}, growth {g[0][3]:+.2f}/{g[2][3]:+.2f}/{g[4][3]:+.2f} worst {max(v[3] for v in g):+.2f}, drag {g[2][2]:.1f}, "
          f"chop {({k: (v['dives'], round(v['pitch_min'], 1), round(v['deck'], 3)) for k, v in r['chop'].items()})}", flush=True)
    return (st, d, x if payload else 'no payload'), r


ASTERN = [('CFD, whole tab', d, i, u, n) for d, i, u, n in ((2., 2, 10., 18), (3., 2, 10., 18), (2., 3, 10., 12), (2., 3, 9., 12), (2., 3, 8., 12), (2., 3, 7., 12), (2., 3, 6., 12), (3., 3, 10., 12), (3., 3, 8., 12))]


def astern(a):
    """More seeds and higher waves from behind for the loaded boat, CG as drawn."""
    st, d, i, u, n = a
    o, ref = loads()
    q = chop(case(LCGS[1], o[st, d], ref), u, 0., range(1, n + 1), SEAS[i])
    print(f"  tabs {st} {d:g} deg, {100 * SEAS[i][0]:g} cm from astern at {u:g} m/s: {q['dives']} of {n} dive, lowest pitch {q['pitch_min']:.1f}, deck edge {-100 * q['deck']:.0f} cm above water", flush=True)
    return (st, d, SEAS[i][0], u), q


def study():
    o, ref = loads()
    print('  tab loads at 10 m/s', {k: {a: round(b, 2) for a, b in v.items()} for k, v in o.items()}, flush=True)
    J = [(st, d, x, v, ref, p) for (st, d), v in sorted(o.items(), key=lambda q: -q[0][1]) if not (d == 0 and st == 'CFD, bend only') for x, p in [(x, True) for x in (AFT if d == 3 else LCGS)] + [(None, False)] * (d < 3)]
    with mp.Pool(2) as p: return dict(loads=o, runs=dict(p.imap(one, J, chunksize=1)), astern=dict(p.imap(astern, ASTERN, chunksize=1)))


def checks(R, o):
    c, r = R.check, o['runs']
    w = max(v[3] for (st, d, x), q in r.items() if d == 2 and x != 'no payload' for v in q['calm'])
    c('T1', 'pep', 'Growth of porpoising with the tabs at 2 deg, 8-12 m/s, LCG 0.710 to 0.728 m, tab strength of formula or CFD', '2D+t strip model, tab loads of Savitsky-Brown and ../cfd', w, '1/s', '<= -0.2', GROWTH - w, w <= GROWTH, 'speed runs with IMU log')
    for i, nm, sel in (('T2', 'loaded', lambda x: x != 'no payload'), ('T2b', 'without payload', lambda x: x == 'no payload')):
        n = sum(k['dives'] for (st, d, x), q in r.items() if d == 2 and sel(x) for k in q['chop'].values())
        c(i, 'pep', f'Nose-dives in 0.10 m chop from ahead and astern at up to 10 m/s, tabs at 2 deg, {nm}, tab strength of formula or CFD', 'strip model, heave and pitch', n, 'runs', '= 0', -n, n == 0, 'light boat: tabs off, or slow in following seas' if 'without' in nm else 'following seas from 6 m/s upwards, on video')
    n = sum(k['dives'] for (st, d, x), q in r.items() if d == 3 for k in q['chop'].values())
    k = o['astern']['CFD, whole tab', 2., .15, 10.]
    c('T4', 'pep', f"Deck edge above water in 0.15 m chop from astern at 10 m/s, loaded, tabs at 2 deg, CFD strength ({k['dives']} of {k['n']} runs dive)", 'strip model, heave and pitch', -k['deck'], 'm', '>= 0', -k['deck'], k['deck'] <= 0 and not k['dives'], 'following seas from 6 m/s upwards, on video')
    c('T3', 'pep', 'Same with the tabs at 3 deg, loaded, LCG 0.700 to 0.721 m, chop from astern at 8 and 10 m/s', 'strip model, heave and pitch', n, 'runs', '= 0', -n, n == 0, 'not tested before 2 deg is proven')


DISPOSITION = {'T4': 'The crew table lowers the speed in 0.15 m following seas to the highest one that kept the bow above water.', 'T2b': 'Without the payload the boat stays at 6 m/s or less (manual, step 25). The race is run with the payload.'}


def summary(o):
    return dict(loads={f'{a}, {b:g} deg': v for (a, b), v in o['loads'].items()}, astern={f'{a}, {b:g} deg, {100 * h:g} cm, {u:g} m/s': v for (a, b, h, u), v in o['astern'].items()}, runs={f'{a}, {b:g} deg, {x if isinstance(x, str) else f"LCG {x:.3f}"}': dict(calm_speed_trim_drag_growth=q['calm'], chop={f'{k[0]} {k[1]:g} m/s': v for k, v in q['chop'].items()}) for (a, b, x), q in o['runs'].items()})


if __name__ == '__main__':
    import pickle, sys
    r = study()
    if len(sys.argv) > 1: pickle.dump(r, open(sys.argv[1], 'wb'))
