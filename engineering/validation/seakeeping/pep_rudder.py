"""Side study, not part of run.py: `python pep_rudder.py` prints it. Rudder limit of the form k / speed [deg, m/s]: largest k for which full rudder from straight running stays safe, with the roll-in moment from drift of pep_yaw.

Best estimate = the moment of CFD and tank for the upright hull, fading to the tank value by 14 deg of heel: peak roll <= 40 deg.
Worst case = the upright value at every heel angle: peak roll <= 60 deg and no capsize."""
import multiprocessing as mp
import sys
import numpy as np
from common import G
import planing as P
from pep import Case, DEG
from pep_limits import GAIN
from pep_yaw import case, compare, variants

SPEEDS = (5., 6., 7., 8., 9., 10., 11.)
BEST, WORST = 40., 60.
CASES = {('low', 'fading'): 'low, fading', ('best', 'fading'): 'basis, fading', ('low', 'constant'): 'low, constant', ('best', 'constant'): 'basis, constant'}
limit = lambda kind: BEST if kind == 'fading' else WORST


def full(c, sign, u, k, T=12., cap=30.):
    """Peak roll [deg] after full rudder from straight running at u. The limit k / speed follows the speed while the boat slows in the turn; it holds for steering plus damper."""
    B = c.B
    B.b[P.B_KIN] = B.b[P.B_KOUT] = 0.                                 # the limit is applied here
    s, t, pk = B.start(B.equilibrium(u), u), 0., 0.
    ff = s[12]
    while t < T - 1e-9:
        d = np.radians(min(cap, k / max(s[6], 1.)))
        B.b[P.B_DMAX] = d
        lg, s, _ = B.run(s, .1, P.ctl(u, rudder=sign * d, ff=ff), lock=P.FREE, every=10, t0=t)
        t += .1
        if not np.isfinite(s[2]) or abs(s[3]) > 1.4: return 180.
        pk = max(pk, float(DEG(np.abs(lg[:, 4]).max())))
    return pk


def peak(kw, y0, u, k, kg, gain=GAIN, T=12.):
    """Worse of both turning directions, extra weight on the inside."""
    return max(full(case(kw, y0, kg, sg, gain > 0), sg, u, k, T) for sg in (1, -1))


def largest_k(kw, y0, u, kg, lim, gain=GAIN, lo=40., hi=200.):
    if peak(kw, y0, u, hi, kg, gain) <= lim: return hi
    if peak(kw, y0, u, lo, kg, gain) > lim: return 0.
    while hi - lo > 2.:
        m = (lo + hi) / 2
        if peak(kw, y0, u, m, kg, gain) <= lim: lo = m
        else: hi = m
    return lo


def scan(a):
    key, kw, y0, kg, gain = a
    r = {}
    for u in SPEEDS:
        r[u] = largest_k(kw, y0, u, kg, limit(key[1]), gain)
        print(f'  {key} {kg} kg, gain {gain:g}, {u:g} m/s: largest k {r[u]:.0f} = {min(30, r[u] / u):.1f} deg', flush=True)
    return (*key, kg, gain), r


def tasks(gains=(GAIN,), kinds=tuple(CASES)):
    C = Case()
    v = variants(C, compare(C))
    return [(k, v[CASES[k]], C.mp['cg'][1], kg, g) for g in gains for k in kinds for kg in (2, 0)]


if __name__ == '__main__':
    with mp.Pool(2) as p: print({k: min(r.values()) for k, r in p.imap_unordered(scan, tasks(tuple(float(x) for x in sys.argv[1:]) or (GAIN,), (('low', 'constant'), ('low', 'fading'), ('best', 'fading'), ('best', 'constant'))), chunksize=1)})
