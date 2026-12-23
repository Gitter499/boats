"""PEP roll guard: what the autopilot should do when roll stays beyond a threshold on a straight. Compares zero thrust with a lower speed set point."""
import numpy as np
from common import G
import planing as P
import waves as WV
from pep import Case, DEG
from pep_limits import DIRS, GAIN, LAG, SEAS, limiter


def guarded(c, slow, head, seed, trip=25., hold=.15, T=30., dt=.05, u=10., sea=SEAS[2]):
    """Trips when roll minus the bank that belongs to the turn stays beyond `trip` deg for `hold` s. Response, kept to the end: speed set to `slow`, or zero thrust if slow = 0."""
    B = c.B
    B.b[P.B_DMAX] = limiter(u)
    s, W = B.start(B.equilibrium(u), u), WV.train(*sea, head, 24, seed)
    ff, fs = s[12], B.equilibrium(slow)['drag'] if slow else 0.
    t, cut, up, pk = 0., False, 0., 0.
    while t < T:
        k = P.ctl(u, 0., yaw_rate=.6, ff=ff) if not cut else P.ctl(slow, 0., yaw_rate=.6, ff=fs) if slow else P.ctl(u, 0., thrust=0., yaw_rate=.6)
        lg, s, _ = B.run(s, dt, k, W=W, every=5, lock=P.FREE, t0=t)
        t += dt
        r = DEG(lg[:, 4])
        if not np.isfinite(s[2]) or np.nanmax(np.abs(r)) > 80: return dict(trip=cut, peak=180.)
        bank = DEG(np.arctan(lg[:, 7] * lg[:, 12] / G))
        x = np.where(np.sign(r) == np.sign(bank), np.maximum(np.abs(r) - np.abs(bank), 0), np.abs(r))
        if t > 4: pk = max(pk, float(np.abs(r).max()))
        up = up + dt if x.min() > trip else 0.
        cut = cut or up >= hold - 1e-9
    return dict(trip=cut, peak=pk)


def study():
    y0 = Case().mp['cg'][1]
    o = {}
    for nm, kw in (('damper on', dict(rp=GAIN, lag=LAG)), ('damper on, 5 kg off centre', dict(rp=GAIN, lag=LAG, tcg=y0 - .02)), ('no damper', dict(lag=LAG))):
        for slow in (0., 6.):
            o[nm, slow] = [guarded(Case(**kw), slow, h, sd) for h in DIRS['beam'] for sd in (1, 2, 3, 4)]
            print('  guard,', nm, slow, [(int(x['trip']), round(x['peak'])) for x in o[nm, slow]], flush=True)
    return o


def summary(o): return {f'{k[0]}, response {k[1]:g} m/s': v for k, v in o.items()}
