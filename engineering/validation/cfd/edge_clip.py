#!/usr/bin/env python
"""What the false suction ahead of a dry transom costs. Reads the surface files of finished planing runs; runs no solver, changes no result.

  python edge_clip.py RAW_CASE_DIR ...        e.g. $CFD_WORK/pep_v10_a0_f

(a) as computed (time average), (b) gauge pressure on the last 100 mm of the bottom clipped at zero, (c) that pressure replaced by a straight fall
from its value at 100 mm (mean of 90 to 120 mm, per 20 mm strip of width) to zero at the edge. The changes come from the last surface snapshot and
are added to the time average. Moments about the CG stored with the run; bow up +, roll in body axes with starboard down +."""
import json
import sys
import numpy as np
import foam
import geom
import post

X = .100


def clip(d):
    me = json.loads((d / 'case.json').read_text())
    s = post.surfaces(d, 'hull')
    T, own = post.tri(s)
    p, m = s['pts'][T], len(s['poly'])
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) / 2
    w = np.linalg.norm(n, axis=1)
    A = np.array([np.bincount(own, n[:, i], m) for i in range(3)]).T
    c = np.array([np.bincount(own, p[:, :, i].mean(axis=1) * w, m) for i in range(3)]).T / np.maximum(np.bincount(own, w, m), 1e-30)[:, None]
    A *= np.sign(np.sum(A * (c - [c[:, 0].mean(), 0, s['pts'][:, 2].mean()])))             # area vectors point out of the hull
    R = geom.rotation(me['trim'], me.get('heel', 0), me.get('yaw', 0))
    r = (c - [me['cg_world'][0], 0, me['cg_world'][1]]) @ R                                # from the CG, hull axes: x forward, y port, z up
    x, z = r[:, 0] + me['cg'][0], r[:, 2] + me['cg'][1]
    Ab, a, P = A @ R, np.linalg.norm(A, axis=1), s['cell']['p']
    bot = (Ab[:, 2] < -.7 * a) & (z < np.abs(r[:, 1]) * np.tan(np.radians(20)) + .01) & (np.abs(r[:, 1]) < 1.02 * me.get('beam', .42) / 2)
    q = bot & (x < X)
    ref = np.zeros(m)
    b = np.floor(r[:, 1] / .02).astype(int)
    for k in np.unique(b[q]):
        g = bot & (b == k) & (x > X - .01) & (x < X + .02)
        ref[q & (b == k)] = np.average(P[g], weights=a[g]) if g.any() else 0
    sides = 1 if me.get('full') else 2
    f = foam.summary(d)

    def change(new):
        F = -(new - P)[q, None] * A[q]
        B = F @ R
        return np.array([F[:, 2].sum() * sides, (r[q, 0] * B[:, 2] - r[q, 2] * B[:, 0]).sum() * sides,
                         (r[q, 1] * B[:, 2] - r[q, 2] * B[:, 1]).sum() if sides == 1 else np.nan])
    base = np.array([f['lift'], f['mom'], f.get('K', np.nan)])
    snap = -(P[:, None] * A)[:, 2].sum() * sides                                             # check: pressure lift of the snapshot
    return base, base + change(np.maximum(P, 0)), base + change(np.maximum(ref, 0) * np.clip(x / X, 0, 1)), snap, -(P * A[:, 2])[q].sum() * sides


if __name__ == '__main__':
    for d in map(foam.Path, sys.argv[1:]):
        a, b, c, snap, last = clip(d)
        print(f'{d.parent.name}/{d.name}: snapshot pressure lift {snap:.1f} N, last {X * 1000:.0f} mm of the bottom {last:.1f} N')
        for t, v in zip(('(a) as computed', '(b) clipped at zero', '(c) straight fall'), (a, b, c)):
            print(f'   {t:20s} lift {v[0]:6.1f} N   moment {v[1]:6.2f} N m' + ('' if np.isnan(v[2]) else f'   roll moment {v[2]:6.2f} N m'))
