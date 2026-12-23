"""Rudder record from the seakeeping model -> out/servo_duty.json: how hard the roll-damping servo works, and what happens when it lets go.

Takes about eight minutes. run.py reads the stored record. Repeat it when the seakeeping track changes the boat, the gain or the servo model."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'seakeeping'), str(HERE.parent), str(HERE.parents[1])]
import numpy as np

t0 = time.time()
from pep_limits import DEG, DIRS, GAIN, LAG, P, SEAS, WV, Case, failure, limiter

out = {}
C = Case(rp=GAIN, lag=LAG)
for u in (6., 10.):
    C.B.b[P.B_DMAX] = limiter(u)
    for sea in ((.05, .95), (.10, 1.25)):
        for seed in (1, 2):
            v = C.waves(u, *sea, T=30., heading=90., free=True, seed=seed)
            q = v['log']
            t, d, r = q[:, 0], q[:, 14], np.gradient(q[:, 14], q[:, 0])
            alpha = d + np.arctan2(q[:, 8] + 0, np.maximum(q[:, 7], .1))
            out[f'{u:.0f} m/s, {sea[0]:.2f} m, seed {seed}'] = dict(done=v['done'], roll=float(v['roll_max']), angle_rms=float(np.degrees(d.std())), rate_rms=float(np.degrees(r.std())), rate_max=float(np.degrees(np.abs(r).max())), limited=float((np.abs(r) > .98 * C.B.b[P.B_DRATE]).mean()),
                 rate=[round(float(x), 2) for x in np.degrees(r[::25])], alpha=[round(float(x), 2) for x in np.degrees(alpha[::25])], dt=float(25 * (t[1] - t[0])))
            print(u, sea, seed, {k: round(x, 2) for k, x in list(out.values())[-1].items() if isinstance(x, (float, int))}, round(time.time() - t0), flush=True)
for r in (None, .5, 1.5):
    f = failure(Case(rp=GAIN, lag=LAG), react=r, seeds=(1, 2, 3))
    out[f'lost, react {r}'] = f
    print(r, [(round(x['t30'], 2), round(x['t45'], 2), round(x['peak']), x['capsize'], round(x['slow_after'], 1)) for x in f], round(time.time() - t0), flush=True)


def roll_cut(c, h, seed, limit, delay=.3, u=10., toff=10., T=40., slow=6.):
    """Servo dead at toff and nothing notices until roll passes `limit` degrees; speed set point drops `delay` s later."""
    B = c.B
    B.b[P.B_DMAX], B.b[P.B_TOFF] = limiter(u), toff
    e, fs = B.equilibrium(u), B.equilibrium(slow)['drag']
    W, s = WV.train(*SEAS[2], h, 24, seed), B.start(e, u)
    ff = s[12]
    deg = lambda q: np.abs(DEG(q[np.isfinite(q[:, 4]), 4]))
    q = B.run(s, T, P.ctl(u, 0., yaw_rate=.6, ff=ff), W=W, every=5, lock=P.FREE)[0]
    before, q = deg(q[q[:, 0] < toff]).max(), q[q[:, 0] >= toff]
    if not (deg(q) > limit).any():
        return dict(before=float(before), cut=None, peak=float(deg(q).max()), capsize=False)
    t = float(q[np.argmax(deg(q) > limit), 0]) + delay
    a, s1, _ = B.run(B.start(e, u), t, P.ctl(u, 0., yaw_rate=.6, ff=ff), W=W, every=5, lock=P.FREE)
    b = B.run(s1, T - t, P.ctl(slow, 0., yaw_rate=.6, ff=fs), W=W, every=5, lock=P.FREE, t0=t)[0]
    b = b[np.isfinite(b[:, 4])]
    peak = max(deg(a[a[:, 0] > toff]).max(), deg(b).max() if len(b) else 180)
    return dict(before=float(before), cut=t - toff, peak=float(peak), capsize=bool(peak > 80 or not len(b) or b[-1, 0] < T - .1))


c = Case(rp=GAIN, lag=LAG)
for limit in (20, 25, 30):
    out[f'roll limit {limit}'] = [roll_cut(c, h, seed, limit) for h in DIRS['beam'] for seed in (1, 2, 3)]
    print(limit, out[f'roll limit {limit}'], round(time.time() - t0), flush=True)
(HERE / 'out/servo_duty.json').write_text(json.dumps(out, default=float))
