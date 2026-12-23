"""Running attitude from fixed-attitude runs.

Unknowns: trim and CG height. Conditions: lift + vertical thrust = weight, hydrodynamic moment + thrust moment = 0.
Thrust balances drag along the shaft. Lift, drag and moment are linear in (trim, CG height): three runs give the planes exactly,
a run at the predicted point then re-anchors them (keeps the slopes, removes the curvature error). For the RoboBoat the slopes
of lift and moment are the hydrostatic ones, so one static-attitude run is enough to predict the running attitude.
"""
import numpy as np
from scipy.optimize import fsolve
import cases
import geom

G = 9.80665


def _hydro_slopes(shape, trim, zcg):
    """d(lift, moment)/d(trim, zcg) for the whole boat from hydrostatics."""
    q = cases.robo_data(shape)
    n = 1 if shape == 'demi' else 2

    def f(t, z):
        d = cases.attitude(q, t, z)
        h = geom.hydrostatics(q['surf'], t, d)
        L = n * cases.RHO_FRESH * G * h['volume']
        return np.array([L, L * (h['xb'] - geom.body_to_world(q['cg'], t, d)[0])])      # force ahead of the CG turns the bow up
    return np.c_[(f(trim + .25, zcg) - f(trim - .25, zcg)) / .5, (f(trim, zcg + .002) - f(trim, zcg - .002)) / .004]


def planes(runs):
    """value(trim, z) for drag, lift, mom. runs: case dicts, the last one is the anchor."""
    X = np.array([[r['trim'], r['zcg']] for r in runs])
    Y = np.array([[r['forces'][k] for k in ('drag', 'lift', 'mom')] for r in runs])
    if runs[0]['family'] == 'roboboat':
        sh = runs[0]['args'].get('shape', 'cat')
        s = np.zeros((2, 3))
        s[:, 1:] = _hydro_slopes(sh, *X[-1]).T
        if len(runs) > 1:                                  # drag slope only along the line between the two runs
            dx = X[-1] - X[0]
            w = dx * [1, 200]                              # 1 deg weighs like 5 mm
            if np.linalg.norm(w) > 1e-6:
                s[:, 0] = (Y[-1, 0] - Y[0, 0]) * w * [1, 200] / (w @ w)
    else:
        a = np.c_[X[:3] - X[0]][1:]
        s = np.linalg.solve(a, Y[1:3] - Y[0])
    return lambda t, z: Y[-1] + (np.array([t, z]) - X[-1]) @ s


def solve(runs, mass=None, lcg=None, through_cg=False):
    """Equilibrium for the campaign mass and CG, or for another mass / LCG (moment is shifted to the new CG)."""
    r0 = runs[0]
    f = planes(runs)
    W = r0['weight'] if mass is None else mass * G * (0.5 if r0['args'].get('shape') == 'demi' else 1)
    arm = 0.0 if through_cg else r0['arm']
    eps = 0.0 if through_cg else r0['eps']
    dl = 0.0 if lcg is None else lcg - r0['cg'][0]

    def res(p):
        D, L, M = f(p[0], p[1])
        T = D / np.cos(np.radians(p[0] + eps))
        return [(L + T * np.sin(np.radians(p[0] + eps)) - W) / W, (M - dl * L + T * arm) / (W * r0['length'] * .1)]
    x0 = [runs[-1]['trim'], runs[-1]['zcg']]
    p, _, ok, msg = fsolve(res, x0, full_output=True)
    D, L, M = f(*p)
    q = dict(cg=r0['cg'])
    return dict(trim=float(p[0]), zcg=float(p[1]), draft=cases.attitude(q, *p), drag=float(D), lift=float(L), mom=float(M), converged=ok == 1,
                extrapolation=float(max(abs(p[0] - runs[-1]['trim']) / 1.0, abs(p[1] - runs[-1]['zcg']) / .008)))


def attitude_for(name, needs, load):
    runs = [load(n) for n in needs]
    miss = [n for n, r in zip(needs, runs) if r is None or not r.get('forces')]
    if miss:
        raise RuntimeError(f'{name} needs {miss} first')
    e = solve(runs)
    c = np.array([[r['trim'], r['zcg']] for r in runs])
    if runs[0]['family'] == 'pep':                         # do not trust the linear model far outside its three points
        e['trim'] = float(np.clip(e['trim'], max(.5, c[:, 0].min() - 2.0), c[:, 0].max() + 2.0))
        e['zcg'] = float(np.clip(e['zcg'], c[:, 1].min() - .025, c[:, 1].max() + .025))
    return dict(trim=e['trim'], draft=cases.attitude(dict(cg=runs[0]['cg']), e['trim'], e['zcg']))
