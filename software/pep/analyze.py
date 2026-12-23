#!/usr/bin/env python3
"""After a run: lap times, cross-track error, overshoot, energy, speed, kills and tuning hints from an autopilot log.

    python -m pep.analyze 00000012.BIN [--profile fast] [--out run12]        also reads .tlog (coarser, no tuning hints)

The course is rebuilt from the mission stored in the log. Position is the autopilot's own estimate, so a GNSS bias does not show.
"""
from __future__ import annotations
import argparse, json, math, os
from pathlib import Path
import numpy as np
os.environ.setdefault('MAVLINK20', '1')
from pep.mission import Course, from_config, ne          # noqa: E402


def course_frame(c, north, east):
    """North/East of mark A [m] -> (along A->B, starboard of it)."""
    co, si = math.cos(c.brg), math.sin(c.brg)
    return north * co + east * si, -north * si + east * co


def course_metrics(c, t, s, o, v):
    """Numbers for one run. t [s] from throttle-up, (s, o) course frame [m], v speed over ground [m/s]."""
    L, cross, half = c.length, [], 0
    for i in range(1, len(s)):                                   # line crossings, alternately at B and A
        if half < c.n_legs and ((half % 2 == 0 and s[i] >= L) or (half % 2 == 1 and s[i] <= 0)): cross.append(i); half += 1
    done = half >= c.n_legs; last = cross[-1] if cross else len(s) - 1
    r = dict(finished=done, half_miles=half // 2, time_s=round(float(t[last]), 1) if done else None,
             splits_s=[round(float(t[i]), 1) for i in cross], v_max=round(float(v.max()), 2))
    xt, prev = [], 0                                             # straights: from 40 m after a turn (60 m from the start) to 5 m before the mark
    for k, i in enumerate(cross):
        lane = (-1 if k % 2 == 0 else 1) * c.sgn * c.radius
        j = np.arange(prev, i); a = s[j] if k % 2 == 0 else L - s[j]
        j = j[(a > min(60 if k == 0 else 40, L / 3)) & (a < L - 5)]; xt.append(np.abs(o[j] - lane)); prev = i
    if xt and sum(map(len, xt)):
        x = np.concatenate(xt); r.update(xt_rms_m=round(float(np.sqrt((x ** 2).mean())), 2), xt_max_m=round(float(x.max()), 2))
    s, o, v, t = s[:last + 1], o[:last + 1], v[:last + 1], t[:last + 1]
    over = np.maximum(s - L, np.where(t > 15, -s, -1e9))
    r.update(overshoot_max_m=round(float(max(over.max(), 0)), 1), mark_clearance_min_m=round(float(np.minimum(np.hypot(s, o), np.hypot(s - L, o)).min()), 1))
    if len(cross) > 1:
        r.update(v_turn_min=round(float(v[over > 0].min()), 2), turn_wide_max_m=round(float((np.abs(o) - c.radius).max()), 1))
    return r


def course_from_points(P, fallback):
    """Mission corner points (lat, lon) -> Course. Points: start, turn, exit, turn, exit ... finish."""
    if len(P) < 4: return fallback
    q = [ne(P[0], p) for p in P]; d = math.hypot(*q[1]); c, s = q[1][0] / d, q[1][1] / d
    along = [n * c + e * s for n, e in q]; across = [-n * s + e * c for n, e in q]
    over = max(-along[3], 0) if len(P) > 4 else fallback.overrun
    R, k = abs(across[2]) / 2, 1 if across[2] > 0 else -1
    from pep.mission import ll
    a = ll(P[0], -s * k * R, c * k * R); L = along[1] - over
    return Course(a, ll(a, L * c, L * s), legs=len(P) // 2, turn='right' if k > 0 else 'left', radius=R, overrun=over)


def load(path):
    """-> (track rows t, lat, lon, v, volts, amps; mission points; texts; extras) from .BIN or .tlog."""
    from pymavlink import mavutil
    m = mavutil.mavlink_connection(str(path)); T, P, S, X = [], {}, [], dict(thr=[], ster=[], gps=[], vibe=[], roll=[], v12=[])
    v = volt = amp = 0.0
    while True:
        q = m.recv_match()
        if q is None: break
        k = q.get_type(); t = getattr(q, 'TimeUS', 0) * 1e-6 or getattr(q, '_timestamp', 0.0)
        if k == 'GPS' and getattr(q, 'I', 0) == 0: v = q.Spd; X['gps'].append((t, q.NSats, q.HDop))
        elif k == 'BAT' and getattr(q, 'Inst', 0) == 1: X['v12'].append((t, q.Volt))
        elif k == 'BAT': volt, amp = q.Volt, q.Curr
        elif k == 'SYS_STATUS': volt, amp = q.voltage_battery * 1e-3, q.current_battery * 1e-2
        elif k == 'POS': T.append((t, q.Lat, q.Lng, v, volt, amp))
        elif k == 'GLOBAL_POSITION_INT': T.append((t, q.lat * 1e-7, q.lon * 1e-7, math.hypot(q.vx, q.vy) * .01, volt, amp))
        elif k == 'CMD' and q.CId == 16 and q.CNum: P[q.CNum] = (q.Lat, q.Lng)
        elif k in ('MISSION_ITEM_INT',) and q.command == 16 and q.seq and not q.mission_type: P[q.seq] = (q.x * 1e-7, q.y * 1e-7)
        elif k == 'MSG': S.append((t, q.Message))
        elif k == 'STATUSTEXT': S.append((t, q.text))
        elif k == 'THR': X['thr'].append((t, q.ThrOut, q.DesSpeed, q.Speed))
        elif k == 'STER': X['ster'].append((t, q.SteerOut / 4500, math.radians(q.TurnRate)))
        elif k == 'VIBE': X['vibe'].append((t, max(q.VibeX, q.VibeY, q.VibeZ)))
        elif k == 'ATT': X['roll'].append((t, abs(q.Roll)))
    return np.array(T), [P[i] for i in sorted(P)], S, {k: np.array(x) for k, x in X.items()}


def analyze(path, profile='fast'):
    T, P, S, X = load(path)
    if not len(T): raise SystemExit('no position in this log')
    c = course_from_points(P, from_config(profile))
    n, e = np.array([ne(c.a, p) for p in T[:, 1:3]]).T; s, o = course_frame(c, n, e)
    go = np.nonzero(T[:, 3] > 1.0)[0]                            # race clock: first movement
    if not len(go): raise SystemExit('the boat never moved')
    i0 = go[0]; T, s, o = T[i0:], s[i0:], o[i0:]; t = T[:, 0] - T[0, 0]
    r = course_metrics(c, t, s, o, T[:, 3]); stop = r['time_s'] or t[-1]
    run = t <= stop; dt = np.diff(t[run], prepend=0)
    r.update(energy_wh=round(float((T[run, 4] * T[run, 5] * dt).sum() / 3600), 1), battery_min_v=round(float(T[run, 4].min()), 1), amps_max=round(float(T[run, 5].max()), 1),
             kills=[x for _, x in S if x.startswith('KILL')], warnings=[x for tt, x in S if tt >= T[0, 0] and any(w in x for w in ('LIMP', 'PRD:', 'PKS: roll', 'Battery 2', 'PreArm', 'EKF', 'Failsafe', 'breach', 'GPS Glitch'))][:10])
    win = lambda a: a[(a[:, 0] > T[0, 0]) & (a[:, 0] < T[0, 0] + stop)] if len(a) else a
    g, th, st, vb, ro, b2 = (win(X[k]) for k in ('gps', 'thr', 'ster', 'vibe', 'roll', 'v12'))
    if len(g): r.update(sats_min=int(g[:, 1].min()), hdop_max=round(float(g[:, 2].max()), 2))
    if len(vb): r['vibration_max'] = round(float(vb[:, 1].max()), 1)
    if len(ro): r['roll_max_deg'] = round(float(ro[:, 1].max()), 1)
    if len(b2): r['v12_min'] = round(float(b2[:, 1].min()), 2)
    if len(th):                                                  # steady cruise: demanded speed at its maximum and met within 3 %
        k = (th[:, 2] > .98 * th[:, 2].max()) & (np.abs(th[:, 3] - th[:, 2]) < .03 * th[:, 2])
        if k.sum() > 20: r['suggest'] = dict(CRUISE_SPEED=round(float(th[k, 3].mean()), 1), CRUISE_THROTTLE=round(float(np.median(th[k, 1])), 0))
    if len(st):
        k = np.abs(st[:, 2]) > math.radians(12)
        if k.sum() > 20: r.setdefault('suggest', {})['ATC_STR_RAT_FF'] = round(float(np.median(st[k, 1] / st[k, 2])), 2)
    return r, c, t, s, o, T


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('log'); ap.add_argument('--profile', default='fast', choices=('fast', 'safe', 'qualify')); ap.add_argument('--out')
    a = ap.parse_args(); r, c, t, s, o, T = analyze(a.log, a.profile); out = Path(a.out or Path(a.log).with_suffix(''))
    legs = np.diff([0] + r['splits_s'])
    print(f"finished {r['finished']}   half miles {r['half_miles']}   time {r['time_s']} s   legs " + ' '.join(f'{x:.1f}' for x in legs))
    for k, x in r.items():
        if k not in ('finished', 'half_miles', 'time_s', 'splits_s'): print(f'  {k:22s} {x}')
    out.with_suffix('.json').write_text(json.dumps(r, indent=1) + '\n')
    from pep.race_sim import plot_runs
    plot_runs(out.with_suffix('.png'), [(Path(a.log).name, c, t, s, o, T[:, 3], T[:, 5], r)])
    print('wrote', out.with_suffix('.json'), out.with_suffix('.png'))


if __name__ == '__main__': main()
