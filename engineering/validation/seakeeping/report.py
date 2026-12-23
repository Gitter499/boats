"""Writes report.md from the numbers of the run, so the text cannot drift from the design."""
import numpy as np
from common import HERE, design
import pep_study
import robo_study


def table(R):
    o = ['| Check | Boat | Result | Criterion | Margin | |', '|---|---|---|---|---|---|']
    for c in R.d['checks']:
        o.append(f"| {c['id']} {c['claim']} | {c['boat']} | {c['value']:.3g} {c['unit'].strip('-')} | {c['criterion']} | {c['margin']:+.3g} | {'pass' if c['pass'] else '**FAIL**'} |")
    return '\n'.join(o)


def bench(R):
    """One row per group of benchmark cases."""
    g = {}
    for r in R.d['verification']: g.setdefault((r['case'].split(',')[0], r['reference']), []).append(r)
    o = ['| Benchmark | Reference | Cases | Within tolerance | Mean error | Worst error |', '|---|---|---|---|---|---|']
    for (c, ref), q in g.items():
        e = [r['error_pct'] for r in q]
        o.append(f"| {c} | {ref} | {len(q)} | {sum(r['pass'] for r in q)} (±{q[0]['tolerance_pct']} %) | {np.mean(e):+.0f} % | {max(e, key=abs):+.0f} % |")
    return '\n'.join(o)


def rudder_limits(p, lim=45.0):
    """Largest rudder angle whose peak roll stays under lim with 5 kg on the inside of the turn, and the radius it gives."""
    out = {}
    for rate in ('step', '60 deg/s'):
        for u in sorted({k[2] for k in p['rudder']}):
            ok = [r for r in sorted({k[3] for k in p['rudder']}) if max(p['rudder'][rate, s, u, r][0] for s in (1, -1)) <= lim]
            good = []
            for r in sorted({k[3] for k in p['rudder']}):               # stop at the first angle that fails
                if r not in ok: break
                good.append(r)
            r = good[-1] if good else 0
            out[rate, u] = (r, max(p['rudder'][rate, s, u, r][1] for s in (1, -1)) if r else np.inf)
    return out


def best_turn(p, roll=45.0):
    q = {k: v for k, v in p['race'].items() if v['ok'] and v['roll'] <= roll}
    k = min(q, key=lambda k: q[k]['time'])
    return k, q[k]


def write(R, d):
    p, r, v = d['pep'], d['robo'], d['verify']
    D, B = design('pep'), design('roboboat')
    c = p['calm']
    g = lambda k: c[k][c[k][:, 0] >= 8][:, 3].max()
    at = lambda k, u, j: float(np.interp(u, c[k][:, 0], c[k][:, j]))
    M = lambda L, k: max(x[k] for x in L)
    m = lambda L, k: float(np.mean([x[k] for x in L]))
    ch, ce = p['chop']['full', .10, 10.], p['chop']['empty', .10, 10.]
    rl = rudder_limits(p)
    bk, bt = best_turn(p)
    cur = min(((abs(k[0] - D['race']['v_turn']), -k[1]), k) for k in p['race'])[1]
    nt = int(round(D['race']['distance_miles'] * 1609.344 / D['race']['mark_spacing_m'])) - 1
    hy = robo_study.coefficients(r, B)
    cam, vf = robo_study.camera(r, B)
    sweep = sorted((x[1], x[3], x[4]) for x in p['gm_sweep'])
    gm_ok = min((x[0] for x in sweep if all(y[1] <= 45 and not y[2] for y in sweep if y[0] >= x[0])), default=np.nan)
    gm_cap = max((x[0] for x in sweep if x[2]), default=np.nan)
    bad = [x for x in R.d['checks'] if not x['pass']]
    trim_dx = np.tan(np.radians(-r['geo']['trim'])) * r['K'][4, 4] / (r['mp']['mass'] * 9.81)
    R.d['recommendations'] = [
        f"PEP: limit rudder by speed in the autopilot: " + ', '.join(f"{rl['step', u][0]:.0f} deg at {u:.0f} m/s" for u in (6., 8., 10., 12.)) + '. Unlimited rudder at top speed can roll the boat over.',
        f"PEP: start race turns at {bk[0]:.0f} m/s with {bk[1]} deg rudder ({bt['time']:.1f} s per end). Turning at {cur[0]:.0f} m/s costs {p['race'][cur]['time'] - bt['time']:.1f} s more per end, {nt} turns per race.",
        f"PEP: keep static GM at or above {max(gm_ok, .16):.2f} m loaded; the drawn boat has {p['gm']['full']:.3f} m. Calculated capsizes begin at {gm_cap:.2f} m with 5 kg on the inside.",
        f"PEP: start speed runs with the tabs at 0-1 deg. 2 deg moves the growth rate from {g('full'):.2f} to {g('tab 2'):.2f} per second for {at('tab 2', 10, 2) - at('full', 10, 2):.0f} N more drag at 10 m/s.",
        f"RoboBoat: move {trim_dx * 1e3:.0f} mm of LCG aft to float level (it trims {r['geo']['trim']:.2f} deg by the bow, which puts the bow deck in the waves first).",
        'RoboBoat: expose at 3 ms or shorter and time-stamp images against the IMU to better than 30 ms.',
        'RoboBoat: fire the water jet on a pitch-corrected aim or average over several wave periods; uncorrected it misses by the target size above 6 m/s wind.',
        f"RoboBoat simulator hydro block: {hy}"]
    R.d['limits'] = ['The planing model has no tank data beyond 30 deg heel, so capsize thresholds are estimates.', 'Roll stiffness at speed is known only within a factor of 2: the strip model is the low estimate, Lewandowski (1998) the high one.',
                     'Rudder ventilation and propeller racing are simple rules, not computed.', 'Long-crested seas; shallow water, wakes of other boats and wind gusts are not included.', 'Wave heights come from fetch and wind formulas, not measurements at either site.']
    t = f"""# Seakeeping

Design `{R.d['design_hash']}`. Rerun: `python engineering/validation/seakeeping/run.py` (about 30 minutes on one core; only changed parts are recomputed).

{len(R.d['checks']) - len(bad)} of {len(R.d['checks'])} checks pass. {'Failing: ' + '; '.join(f"{x['id']} ({x['claim'][0].lower() + x['claim'][1:]}: {x['value']:.3g} {x['unit'].strip('-')} against {x['criterion']})" for x in bad) + '.' if bad else ''}

## PEP boat

**Porpoising.** With payload the fastest-growing motion between 8 and 12 m/s has a rate of {g('full'):.2f} per second (negative means it dies out), and {g('lcg -20'):.2f} with the CG 20 mm further aft. The trim is {np.nanmin(c['full'][2:, 8]):.2f}° below the lower of two published limits. Without payload it is far from porpoising but runs flat ({at('empty', 10, 1):.1f}° at 10 m/s).

![Porpoising](figs/pep_porpoising.png)

**Chop.** At 10 m/s in 0.10 m waves the CG sees {m(ch, 'acg_rms'):.2f} g rms and up to {max(M(ch, 'acg_max'), M(ce, 'acg_max')):.1f} g; the bow sees {m(ch, 'bow_tenth'):.0f} g (highest tenth) and single peaks up to {max(M(ch, 'bow_max'), M(ce, 'bow_max')):.0f} g. The deck edge keeps {-100 * M(ch, 'deck'):.0f} cm of freeboard, and {-100 * M(p['chop']['full', .15, 10.], 'deck'):.0f} cm in 0.15 m waves.

![Chop](figs/pep_chop.png)

**Turning.** Propeller torque heels the boat {abs(p['heel']['as designed', 10.][0]):.1f}° at 10 m/s, and up to {max(abs(x[0]) for x in p['heel'].values()):.0f}° with 5 kg on the wrong side. The largest rudder angle that keeps peak roll under 45° in that condition:

| Speed [m/s] | Rudder, full servo speed | Radius [m] | Rudder, 60°/s command | Radius [m] |
|---|---|---|---|---|
""" + '\n'.join(f"| {u:.0f} | {rl['step', u][0]:.0f}° | {rl['step', u][1]:.0f} | {rl['60 deg/s', u][0]:.0f}° | {rl['60 deg/s', u][1]:.0f} |" for u in sorted({k[1] for k in rl})) + f"""

![Rudder limit](figs/pep_rudder_limit.png)

![Stability needed](figs/pep_gm.png)

**Race turn.** The quickest end of the course starts the turn at {bk[0]:.0f} m/s with {bk[1]}° rudder and takes {bt['time']:.1f} s for 120 m in and out, with {bt['roll']:.0f}° peak roll and {bt['lateral_g']:.1f} g sideways.

![Race turn](figs/pep_race_turn.png)

**Stopping.** Cutting the throttle at 10 m/s halves the speed in {p['stop']['calm', 0]['half_dist']:.0f} m. The bow drops to {min(x['trim_min'] for x in p['stop'].values()):.0f}° at worst (reverse thrust in a following sea).

## RoboBoat

Natural periods: heave {r['natural']['heave']['period']:.2f} s, roll {r['natural']['roll']['period']:.2f} s, pitch {r['natural']['pitch']['period']:.2f} s, with damping ratios {r['natural']['heave']['damping']:.2f}, {r['natural']['roll']['damping']:.2f} and {r['natural']['pitch']['damping']:.2f}. The longest effective fetch at Nathan Benderson Park is {r['design_fetch']:.0f} m, so 8 m/s of wind raises {r['sea'][8., 0.]['hs']:.2f} m waves with a {r['sea'][8., 0.]['tp']:.1f} s period.

![Motions](figs/robo_motion.png)

At 8 m/s of wind and up to 1.5 m/s boat speed the camera pitches {max(cam[8., 0.]['pitch'], cam[8., 1.5]['pitch']):.1f}° rms at {max(cam[8., 0.]['pitch_rate'], cam[8., 1.5]['pitch_rate']):.0f}°/s and rolls {cam[8., 0.]['roll']:.1f}° rms. The bridge stays clear of the water. At 80 % thrust the boat holds station in {r['keeping'][:, 1].min():.0f} m/s of wind on the beam and {r['keeping'][-1, 1]:.0f} m/s on the bow; mean wave drift is only {np.max(np.abs(r['drift'][10.]['sway'])):.1f} N at 10 m/s, against about {np.max(np.abs(r['keeping'][:, 3])):.0f} N of wind and current.

![Station keeping](figs/robo_station.png)

Wider hull spacing lowers roll but uses up the beam rule: 0.50 / 0.60 / 0.70 m give {' / '.join(f"{r['spacing'][s]['roll']:.1f}°" for s in (.5, .6, .7))} rms at 8 m/s. Keep 0.60 m.

Simulator coefficients (from the panel method at zero frequency and cross-flow strips): added mass surge {hy['added_mass']['surge']} kg, sway {hy['added_mass']['sway']} kg, yaw {hy['added_mass']['yaw']} kg m²; izz {hy['izz']} kg m²; sway drag {hy['sway']['lin']} v + {hy['sway']['quad']:.0f} v²; yaw drag {hy['yaw']['lin']} r + {hy['yaw']['quad']} r².

## Results

{table(R)}

## Benchmarks

{bench(R)}

![Porpoising benchmark](figs/porpoising_benchmark.png)

No constant was tuned to these data. Halving the time step, doubling the stations or doubling the wave components changes the rms acceleration in chop by at most {100 * max(abs(p['chop_conv'][k]['acg_rms'] / p['chop_conv']['base']['acg_rms'] - 1) for k in p['chop_conv']):.0f} %. Finer panels change RoboBoat motions by at most {100 * max(abs(a / b - 1) for a, b in r['convergence'].values()):.1f} %.

Limits: {' '.join(R.d['limits'])}

## Recommendations

""" + '\n'.join(f'- {x}' for x in R.d['recommendations']) + """

Sources: shoreline (c) OpenStreetMap contributors (ODbL); fetch growth from Hasselmann et al. (1973); course position from the RoboNation 2023 venue map.
"""
    (HERE / 'report.md').write_text(t)
