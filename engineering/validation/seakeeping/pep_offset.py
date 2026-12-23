"""PEP: does moving the CG to starboard against the propeller torque lower the roll? Also the beam-chop runs at the roll stiffness from CFD."""
import numpy as np
from common import G
import planing as P
from pep import Case, half_lap, DEG
from pep_limits import BASIS, DIRS, GAIN, LAG, SEAS, caps, limiter, runs, slim, worst

OFFSETS = (0., .002, .006, .011)                                      # CG to starboard [m]

# Hull roll stiffness about the CG at 10 m/s and 5 deg heel, no strut, shaft or rudder [N m/rad]: ../cfd/cases/roll_v10_h5, K = -5.65 N m at 351 N of lift.
# Coarse grid 72.7. One fine-grid run, no unheeled run subtracted, heeled set-up not yet verified against tank data: UPDATE when those runs are in.
CFD_HULL, CFD_COARSE = 64.7, 72.7


def study():
    o, C = {}, Case()
    k = C.roll_stiffness(10.)
    kx = dict(low=0., best=(BASIS - 1) * k['strip_hull'])
    damp, off = dict(rp=GAIN, lag=LAG), dict(lag=LAG)
    o['torque'], o['strip_hull'], o['appendages'] = k['torque'], k['strip_hull'], k['appendages']
    gm = C.gm()[0]
    o['rows'] = {}
    for y in OFFSETS:
        r = dict(rest=-DEG(np.arctan(y / gm)))                        # + = port side down
        c = Case(tcg=y, kx=kx['best'])
        for u in (6., 10.): r[f'straight {u:.0f}'] = -c.turn(u, 1e-6, T=10)['roll']
        for nm, sg in (('port', -1), ('starboard', 1)):
            q = half_lap(Case(tcg=y, kx=kx['best'], dmax=limiter(6.), **damp), 6., 22.5, sign=sg)
            r[f'turn {nm}'] = float(q['roll'])
        for s in ('low', 'best'):
            for d in (0, 1):
                c = Case(tcg=y, kx=kx[s], **(damp if d else off))
                for h in DIRS['beam']: r[s, d, h] = runs(c, 10., SEAS[2], (h,), seeds=(1, 2, 3, 4))
        o['rows'][y] = r
        L = lambda s, d: [x for h in DIRS['beam'] for x in r[s, d, h]]
        print(f"  {1e3 * y:.0f} mm:", {a: round(float(b), 1) for a, b in r.items() if isinstance(a, str)}, {(s, d): (caps(L(s, d)), round(worst(L(s, d))), round(float(np.mean([x['roll_max'] for x in L(s, d)])), 1)) for s in ('low', 'best') for d in (0, 1)}, flush=True)
    o['cfd'] = {d: runs(Case(kx=CFD_HULL - k['strip_hull'], **(damp if d else off)), 10., SEAS[2], DIRS['beam'], seeds=(1, 2, 3, 4)) for d in (0, 1)}
    print('  CFD stiffness:', {d: (caps(v), round(worst(v))) for d, v in o['cfd'].items()}, flush=True)
    return o


def row(q, s, d):
    """Capsizes, highest and mean peak over both headings."""
    L = [x for h in DIRS['beam'] for x in q[s, d, h]]
    return caps(L), worst(L), float(np.mean([x['roll_max'] if x['done'] else 90. for x in L]))


def summary(o):
    return dict(torque=o['torque'], cfd={str(d): dict(capsizes=caps(v), worst=worst(v)) for d, v in o['cfd'].items()},
                rows={str(y): {**{k: float(v) for k, v in q.items() if isinstance(k, str)}, **{f'{s} damper {d}': row(q, s, d) for s in ('low', 'best') for d in (0, 1)}} for y, q in o['rows'].items()})
