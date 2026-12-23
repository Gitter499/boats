"""How much wind can the race boat take before the rudder runs out? One straight leg of the course at race speed, per wind speed and angle.

    python -m pep.crosswind [--jobs 2] [--seeds 3]        writes results/wind.json and wind.md (linked from results/README.md)

Offline: the six-axis hull of ardupilot/strip_boat.py steered by a short copy of the race follower (pep_race.lua), ArduRover's turn-rate loop
and the roll damper, with the gains and limits of the parameter files. It has no GNSS error, no roll guard and no slowing down off the lane,
so a boat that runs out of rudder drifts away here where the real scripts would first slow it down.
"""
from __future__ import annotations
import argparse, json, statistics as st
from concurrent.futures import ProcessPoolExecutor
from math import atan, atan2, degrees, hypot, pi, radians

import numpy as np

from ardupilot.json_bridge import Env
from ardupilot.sitl import read_params
from pep.race_sim import AP, OUT, PARAMS

LEG, DT, G = 402.3, 1 / 200, 9.81                        # m, s, m/s2
WIND, ANGLE = (5, 6, 7, 8, 10), (30, 50, 70, 90, 110)    # m/s; deg off the port bow
OTHER_SIDE = ((8, -50), (8, -70))                        # and from starboard, to compare
CURRENT = .4                                             # m/s, setting the same way as the wind blows the boat
SHARE, OFF = 25, 2.5                                     # wind limit: at most this share of the time at the rudder limit [%], and this far off the lane [m]


def clamp(x, a): return max(-a, min(a, x))


def leg(job):
    """One leg due east. Returns means over the leg after the first 5 s."""
    from ardupilot.strip_boat import StripBoat
    prof, wind, angle, seed = job
    p = {k: v for f in PARAMS[prof] for k, v in read_params(AP / f).items()}
    v, travel, base = p['PRC_V_CRUISE'], (p['SERVO1_MAX'] - p['SERVO1_MIN']) / 2 * .06, p['MOT_SPD_SCA_BASE']         # 500 us = 30 deg
    ff, kp, ki, imax = (p['ATC_STR_RAT_' + k] for k in ('FF', 'P', 'I', 'IMAX'))
    b = StripBoat(Env(wind=wind, wind_dir=(90 - angle) % 360, current=CURRENT, current_dir=180 if angle > 0 else 0, chop=.6, seed=seed), heading_deg=90)
    b.kill_channel, b.contactor = None, True; b.s[6] = v; b.vn, b.ve = 0.0, v
    thr, integ, d, rows = .55, 0.0, 0.0, []
    for i in range(int(LEG / v / DT)):
        sp = hypot(b.u, b.v)
        if i % 2 == 0:                                   # 100 Hz
            thr = max(0, min(1, thr + (v - sp) * .002)); gmax = p['PRC_G_MAX'] * G / max(sp, 3)
            want = clamp(p['PRC_K_CRS'] * (-atan(-b.x / max(p['PRC_LOOK'], 1.5 * sp)) - (atan2(b.ve, b.vn) - pi / 2)), gmax)
            err = want - b.r; integ = clamp(integ + ki * err * 2 * DT, imax); lim = travel * min(1, base / max(sp, .1))
            d = clamp(clamp(ff * want + kp * err + integ, 1) * lim - degrees(p['PRD_GAIN'] * p['PRD_SIGN'] * b.p), lim)
        pwm = [0] * 16; pwm[0], pwm[2], pwm[8] = int(1500 + d / .06), int(1500 + 500 * min(1, thr + .3 * (v - sp))), 1550
        b.step(DT, pwm)
        if b.capsized: break
        if i * DT > 5: rows.append((d, abs(d) > .97 * lim, abs(b.x), degrees(b.roll)))
    A = np.array(rows)
    return dict(profile=prof, v=v, wind=wind, angle=angle, seed=seed, hs=round(b.hs, 3), limit=round(travel * min(1, base / v), 1), capsized=bool(b.capsized), rudder=round(abs(A[:, 0].mean()), 1),
                at_limit=round(100 * A[:, 1].mean(), 1), off_lane=round(A[:, 2].max(), 1), lean=round(abs(A[:, 3].mean()), 1), roll_max=round(np.abs(A[:, 3]).max(), 1))


def cells(R, prof):
    """(wind, angle) -> dict: mean over the seeds, worst for distance and roll."""
    C = {}
    for r in (r for r in R if r['profile'] == prof): C.setdefault((r['wind'], r['angle']), []).append(r)
    return {k: dict(rudder=st.mean(r['rudder'] for r in q), at_limit=st.mean(r['at_limit'] for r in q), off_lane=max(r['off_lane'] for r in q), lean=st.mean(r['lean'] for r in q),
                    roll_max=max(r['roll_max'] for r in q), capsized=sum(r['capsized'] for r in q), n=len(q), hs=q[0]['hs'], limit=q[0]['limit'], v=q[0]['v']) for k, q in C.items()}


def good(c): return c['at_limit'] <= SHARE and c['off_lane'] <= OFF and not c['capsized']


def max_wind(C):
    """Highest wind of the grid up to which every angle passes."""
    best = None
    for w in WIND:
        if not all(good(c) for (x, _), c in C.items() if x == w): break
        best = w
    return best


def write(R):
    names = {'safe': 'Slow set', 'fast': 'Fast set'}; top = {k: max_wind(cells(R, k)) for k in names}
    L = ['# Wind limit for a race', '', 'Made by `python -m pep.crosswind`. Do not edit.', '',
         f"One straight leg of {LEG:.0f} m, {CURRENT} m/s of current setting downwind, waves as the wind raises them over 600 m of water, {len({r['seed'] for r in R})} wave and gust records per line. "
         'Offline model with the gains and limits of the parameter files, without the slowing down off the lane that `pep_race.lua` adds.', '',
         f'**A wind passes if, at every angle, the rudder is at its limit for at most {SHARE} % of the time and the boat stays within {OFF} m of the lane.** Highest wind that passes: '
         + ', '.join(f"{names[k].lower()} {top[k]} m/s" if top[k] else f'{names[k].lower()} none' for k in names) + '.', '',
         'Rudder, time at the limit and lean are means over the records, distance and roll the worst of them. Angles are off the bow, wind from port unless marked.', '']
    for k, name in names.items():
        C = cells(R, k); c0 = next(iter(C.values()))
        L += [f"## {name}, {c0['v']} m/s, rudder limit {c0['limit']} deg", '', '| wind | angle | waves | rudder needed | time at the limit | off the lane | steady lean | largest roll | |', '|---|---|---|---|---|---|---|---|---|']
        L += [f"| {w} m/s | {abs(a)} deg{' from starboard' if a < 0 else ''} | {c['hs']:.2f} m | {c['rudder']:.1f} deg | {c['at_limit']:.0f} % | {c['off_lane']:.1f} m | {c['lean']:.0f} deg | {c['roll_max']:.0f} deg | "
              + (f"{c['capsized']} of {c['n']} capsized" if c['capsized'] else 'passes' if good(c) else 'fails') + ' |' for (w, a), c in sorted(C.items(), key=lambda q: (q[0][0], q[0][1] < 0, abs(q[0][1])))] + ['']
    (OUT / 'wind.json').write_text(json.dumps(R, indent=1) + '\n'); (OUT / 'wind.md').write_text('\n'.join(L)); return top


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--jobs', type=int, default=2); ap.add_argument('--seeds', type=int, default=3); a = ap.parse_args()
    grid = [(k, w, g, s) for k in ('fast', 'safe') for w, g in [(w, g) for w in WIND for g in ANGLE] + list(OTHER_SIDE) for s in range(1, a.seeds + 1)]
    with ProcessPoolExecutor(a.jobs) as ex: R = [print(r, flush=True) or r for r in ex.map(leg, grid)]
    print('highest wind that passes:', write(R))
