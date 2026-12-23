"""PEP limits for the crew: highest speed for a given wave height and heading, with and without the roll damper, at the lower-bound
roll stiffness; and how far aft the CG may be for a given tab angle."""
import numpy as np
from common import design
from pep import Case
from pep_limits import GAIN, LAG, ROLL, SEAS, runs

HEAD = {'head': (180.,), 'bow quarter': (135., 225.), 'beam': (90., 270.), 'following': (0.,)}
SPEEDS = (5., 6., 7., 8., 9., 10.)                                     # upwards, stops at the first speed that fails: slower must be safe too
LOAD = 9.0                                                            # g at the CG, load case of trays, straps and electronics mounts in ../structure
SEA = [SEAS[i] for i in (0, 2, 3)]


def ok(L): return all(v['done'] and v['roll_max'] <= ROLL and v['acg_max'] <= LOAD for v in L)


def study():
    tb = design('pep')['structure']['trim_tab']

    def growth(x, deg):                                               # fastest growth of porpoising [1/s] and drag at 10 m/s
        g = Case(lcg=x, tab=(tb['chord_mm'] / 1e3, 2 * tb['span_mm'] / 1e3, deg)).calm(np.arange(8, 12.1, .5))
        return float(g[:, 3].max()), float(np.interp(10, g[:, 0], g[:, 2]))
    tabs = {(x, deg): growth(x, deg) for deg in (2, 3, 4) for x in (.695, .70, .705, .71, .721)}
    print('  tabs', {k: np.round(v, 2).tolist() for k, v in tabs.items()}, flush=True)
    o = dict(tabs=tabs, rows={}, load={k: v for k, v in Case().mp.items() if k != 'inertia'})
    for d in (1, 0):
        c = Case(lag=LAG, rp=GAIN * d)
        for sea in SEA:
            for nm, hh in HEAD.items():
                for u in SPEEDS:
                    L = runs(c, u, sea, hh, seeds=(1, 2, 3, 4) if len(hh) == 1 else (1, 2, 3))
                    o['rows'][d, sea[0], nm, u] = L
                    if not ok(L): break
                print(f'  crew damper {d} Hs {sea[0]} {nm}: ', [(k[3], round(max(x['roll_max'] if x['done'] else 180 for x in v)), round(max(x['acg_max'] for x in v if x['done']) if any(x['done'] for x in v) else 99, 1)) for k, v in o['rows'].items() if k[:3] == (d, sea[0], nm)], flush=True)
    return o


def cell(o, d, hs, nm):
    """Allowed speed (nan = none of those tested), peak roll and peak g at that speed, and what fails one step faster ('' = nothing up to 10 m/s).
    Without the damper never more than with it: the acceleration peaks scatter between runs by more than the damper changes them."""
    q = {k[3]: v for k, v in o['rows'].items() if k[:3] == (d, hs, nm)}
    good = [u for u in q if ok(q[u])]
    bad = [u for u in q if not ok(q[u])]
    why = '' if not bad else 'bow under water' if nm == 'following' else 'roll' if any(not v['done'] or v['roll_max'] > ROLL for v in q[bad[0]]) else 'g'
    if not good: return np.nan, np.nan, np.nan, why
    u = max(good)
    cap = u if d else cell(o, 1, hs, nm)[0]
    if cap < u: u, why = cap, cell(o, 1, hs, nm)[3]
    return u, max(x['roll_max'] for x in q[u]), max(x['acg_max'] for x in q[u]), why


def summary(o):
    out = {}
    for d in (1, 0):
        for hs, _ in SEA:
            for nm in HEAD:
                u, roll, g, why = cell(o, d, hs, nm)
                out[f"{'damper' if d else 'no damper'}, Hs {hs:g} m, {nm}"] = dict(speed=float(u), roll=float(roll), g=float(g), next_step_fails_on=why)
    return out
