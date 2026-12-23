"""Writes report.md from the numbers of the run, so the text cannot drift from the design."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def table(R):
    o = ['| Check | Boat | Result | Criterion | Margin | |', '|---|---|---|---|---|---|']
    for c in R.d['checks']:
        o.append(f"| {c['id']} {c['claim']} | {c['boat']} | {c['value']:.3g} {c['unit'].strip('-')} | {c['criterion']} | {c['margin']:+.3g} | {'pass' if c['pass'] else '**FAIL**'} |")
    return '\n'.join(o)


def write(R, d):
    F, O, W = d['full'], d['offset'], d['wind']
    fl, old = d['flooded']['as drawn'], d['foam_options']['bow block and small side blocks (iteration 3)']
    s, rb = fl['states'][0], d['roboboat']
    lw = d['loose_water']
    bad = [c for c in R.d['checks'] if not c['pass']]
    ver = R.d['verification']
    R.d['recommendations'] = [
        f"PEP: keep the side foam ({fl['foam_l']:.0f} L). Do not trade it for bow foam: that layout hangs at {old['states'][-1]['trim']:.0f} deg, stern down.",
        f"PEP: pump the bilge before every run. 5 L of loose water takes GM from {F['gm']:.3f} to {lw[5]['gm']:.3f} m and 10 L to {lw[10]['gm']:.3f} m; turning needs 0.16 m.",
        'PEP: the boat stays upside down once inverted. Plan a retrieval line and strap battery and payload for 3 g upward.',
        f"PEP: tow a swamped boat at walking pace. Estimated pull {d['tow_flooded'][1.0]:.0f} N at 1 m/s and {d['tow_flooded'][2.0]:.0f} N at 2 m/s.",
        f"RoboBoat: do not leave it unattended in gusts over {.8 * rb['wind']['capsize_gust']:.0f} m/s (80 % of the calculated capsize gust)."]
    R.d['limits'] = ['Skin thickness, coatings and trapped air are as in the CAD; electronics boxes are assumed 80 % flooded.', 'Static analysis: no wave action on the swamped boats.',
                     'Wind loads use one drag coefficient (1.2) on the CAD side view.', 'Foam is assumed not to absorb water; weigh a sample after 24 h under water.']
    t = f"""# Flooding and large-angle stability

Design `{R.d['design_hash']}`. Rerun: `python engineering/validation/flooding/run.py`.

{'All checks pass.' if not bad else 'Checks that fail: ' + '; '.join(f"{c['id']} ({c['claim'].lower()}, {c['value']:.3g} {c['unit'].strip('-')} against {c['criterion']})" for c in bad) + '.'}

## PEP boat

Swamped with the payload aboard it displaces {fl['ratio']:.2f} times its weight and floats at {s['trim']:.1f}° trim, with the deck {100 * min(s['deck_stern'], s['deck_bow']):.0f} to {100 * max(s['deck_stern'], s['deck_bow']):.0f} cm above the water. The earlier foam layout, mostly in the bow, had enough volume but hung at {old['states'][-1]['trim']:.0f}° with the stern {abs(old['states'][-1]['deck_stern']):.1f} m down.

![Swamped attitude](figs/pep_swamped.png)

Upright, the righting arm stays positive to {F['vanishing']:.0f}° with payload and {d['empty']['vanishing']:.0f}° without. The deck edge goes under at {F['deck_edge_angle']:.0f}° and the hatch edge at {F['hatch_edge_angle']:.0f}°. Moving 5 kg by 0.14 m to the side that is already heavier heels the boat {O['heel']:.1f}°. A beam wind of 15 m/s heels it {W['heel_15']:.0f}°. Past the vanishing angle it stays upside down.

![PEP righting arm](figs/pep_gz.png)

Loose water costs stability quickly: 5 L cuts GM by {100 * (1 - lw[5]['gm'] / F['gm']):.0f} %, 20 L by {100 * (1 - lw[20]['gm'] / F['gm']):.0f} %.

![Loose water](figs/pep_loose_water.png)

## RoboBoat

GM is {rb['intact']['gm']:.2f} m, the righting arm peaks at {rb['intact']['gz_max_at']:.0f}° ({rb['intact']['gz_max']:.2f} m) and ends at {rb['intact']['vanishing']:.0f}°. A sudden beam gust of {rb['wind']['capsize_gust']:.0f} m/s uses up all the righting energy; a steady wind of 10 m/s heels it {rb['wind']['heel_10']:.1f}°. The hulls are solid foam and displace {rb['reserve']:.1f} times the weight. With half of one hull gone the boat heels {abs(rb['damage'][.5]['heel']):.0f}° and the boxes stay {100 * rb['damage'][.5]['lowest_box_above_water']:.0f} cm clear; with three quarters gone it lies at {abs(rb['damage'][.75]['heel']):.0f}°.

![RoboBoat stability](figs/robo_stability.png)

## Results

{table(R)}

## Method and accuracy

Volumes and centroids are exact for the faceted meshes. {len(ver)} benchmark cases, worst error {max(abs(v['error_pct']) for v in ver):.2f} %. The righting arm at 30° changes by {100 * abs(d['gz30_convergence']['gz'][1] / d['gz30_convergence']['gz'][2] - 1):.2f} % between 61 and 121 stations. The boat trims freely at every heel angle. Swamped cases use the CAD solids: ply, foam, metal and battery packs displace water, electronics boxes only 20 % of their volume.

Limits: {' '.join(R.d['limits'])}

## Recommendations

""" + '\n'.join(f'- {r}' for r in R.d['recommendations']) + '\n'
    (HERE / 'report.md').write_text(t)
