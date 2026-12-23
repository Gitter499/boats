"""Running attitude from fixed-attitude runs.

Unknowns: trim and CG height. Conditions: lift + vertical thrust = weight, hydrodynamic moment + thrust moment = 0.
Thrust balances drag along the shaft. Lift, drag and moment are linear in (trim, CG height): three runs give the planes exactly,
a run at the predicted point then re-anchors them (keeps the slopes, removes the curvature error). For the RoboBoat the slopes
of lift and moment are the hydrostatic ones, so one static-attitude run is enough to predict the running attitude.
"""
from functools import lru_cache
import numpy as np
from scipy.optimize import fsolve
import cases
import geom

G = 9.80665


@lru_cache(maxsize=None)
def _hydro_slopes(shape, trim, zcg, cg):
    """d(lift, moment)/d(trim, zcg) for the whole boat from hydrostatics, moment about the body point cg."""
    q = cases.robo_data(shape) | dict(cg=cg)
    n = 1 if shape == 'demi' else 2

    def f(t, z):
        d = cases.attitude(q, t, z)
        h = geom.hydrostatics(q['surf'], t, d)
        L = n * cases.RHO_FRESH * G * h['volume']
        return np.array([L, L * (h['xb'] - geom.body_to_world(q['cg'], t, d)[0])])      # force ahead of the CG turns the bow up
    return np.c_[(f(trim + .25, zcg) - f(trim - .25, zcg)) / .5, (f(trim, zcg + .002) - f(trim, zcg - .002)) / .004]


def at_reference(r, cg):
    """[trim, height of the body point cg], [drag, lift, moment about it]. Lets runs made with different CGs be combined."""
    f = r['forces']
    old, new = (geom.body_to_world(c, r['trim'], r['draft']) for c in (r['cg'], cg))
    dx, dz = new[0] - old[0], new[1] - old[1]
    return [r['trim'], new[1]], [f['drag'], f['lift'], f['mom'] - dx * f['lift'] - dz * f['drag']]


def planes(runs):
    """value(trim, z) for drag, lift, mom about the CG of the first run. runs: case dicts, the last one is the anchor."""
    X, Y = (np.array(q, float) for q in zip(*(at_reference(r, runs[0]['cg']) for r in runs)))
    if runs[0]['family'] == 'roboboat':
        sh = runs[0]['args'].get('shape', 'cat')
        s = np.zeros((2, 3))
        s[:, 1:] = _hydro_slopes(sh, *X[-1].tolist(), tuple(runs[0]['cg'])).T
        if len(runs) > 1:                                  # drag slope only along the line between the two runs
            dx = X[-1] - X[0]
            w = dx * [1, 200]                              # 1 deg weighs like 5 mm
            if np.linalg.norm(w) > 1e-6:
                s[:, 0] = (Y[-1, 0] - Y[0, 0]) * w * [1, 200] / (w @ w)
    else:
        s = np.linalg.solve(X[1:3] - X[0], Y[1:3] - Y[0])
    return lambda t, z: Y[-1] + (np.array([t, z]) - X[-1]) @ s


def solve(runs, now=None):
    """Equilibrium for the mass, CG and thrust line the runs were made with, or for others: now = dict(weight, cg, arm, eps)."""
    r0 = runs[0]
    q = {k: r0[k] for k in ('weight', 'cg', 'arm', 'eps')} | (now or {})
    f = planes(runs)
    W, arm, eps = q['weight'], q['arm'] or 0.0, q['eps'] or 0.0
    tow = q['arm'] is None                                 # tank model: horizontal tow force through the CG, so lift = weight

    def state(p):
        """drag, lift, moment about the wanted CG, thrust, at trim p[0] and height p[1] of the reference point"""
        D, L, M = f(*p)
        d = cases.attitude(dict(cg=r0['cg']), *p)
        a, b = geom.body_to_world(r0['cg'], p[0], d), geom.body_to_world(q['cg'], p[0], d)
        return D, L, M - (b[0] - a[0]) * L - (b[1] - a[1]) * D, D / np.cos(np.radians(p[0] + eps)), d, b[1]

    def res(p):
        D, L, M, T, *_ = state(p)
        return [(L + (0 if tow else T * np.sin(np.radians(p[0] + eps))) - W) / W, (M + T * arm) / (W * r0['length'] * .1)]
    last = at_reference(runs[-1], r0['cg'])[0]
    p, _, ok, msg = fsolve(res, last, full_output=True)
    D, L, M, T, d, z = state(p)
    return dict(trim=float(p[0]), zref=float(p[1]), zcg=float(z), draft=float(d), drag=float(D), lift=float(L), mom=float(M), converged=ok == 1,
                extrapolation=float(max(abs(p[0] - last[0]) / 1.0, abs(p[1] - last[1]) / .008)))


def usable(r):
    """Finite forces from a run that did not crash."""
    f = (r or {}).get('forces') or {}
    return all(f.get(k) is not None and np.isfinite(f[k]) for k in ('drag', 'lift', 'mom')) and 'crash' not in r['solve']['stop'] and not r.get('mesh_fault')


def attitude_for(name, needs, load):
    runs = [load(n) for n in needs]
    miss = [n for n, r in zip(needs, runs) if not usable(r)]
    if miss:
        raise RuntimeError(f'{name} needs usable results of {miss} first')
    e = solve(runs)
    if not e['converged']:
        raise RuntimeError(f'{name}: no equilibrium found from {needs}')
    c = np.array([at_reference(r, runs[0]['cg'])[0] for r in runs])
    dt, dz = (2.0, .02) if runs[0]['family'] == 'roboboat' else (2.0, .0115 * runs[0]['length'])      # do not trust the linear model far outside its points
    t = float(np.clip(e['trim'], c[:, 0].min() - dt, c[:, 0].max() + dt))
    if runs[0]['family'] != 'roboboat':
        t = max(t, .5)
    z = float(np.clip(e['zref'], c[:, 1].min() - dz, c[:, 1].max() + dz))
    return dict(trim=t, draft=cases.attitude(dict(cg=runs[0]['cg']), t, z))
