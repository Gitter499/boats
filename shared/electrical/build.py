"""Check both netlists and write every generated document.   python shared/electrical/build.py

<boat>/electrical/out/: schematic, harness.csv, pinouts.csv, power_budget.csv, packaging, erc.txt      shared/electrical/out/: kill board
"""
import json
import math
import sys
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import yaml
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).parent))
import elec
import kill_board
import schematics


def design(boat):
    return yaml.safe_load((elec.ROOT / boat / 'design.yaml').read_text())


def pinouts(d):
    rows = []
    for w in d['wires']:
        for me, other in (('from', 'to'), ('to', 'from')):
            p, pin = elec.pin_split(w[me])
            rows.append(dict(part=p, pin=pin, net=w['net'], wire=w['id'], goes_to=w[other], awg=w['awg'], colour=w['colour'], termination=w[f'end_{me}']))
    return sorted(rows, key=lambda r: (r['part'], list(map(str, d['parts'][r['part']]['pins'])).index(r['pin']), r['wire']))


def power_budget(d):
    """Loads referred to the battery, mission energy and reserve. A boat with a `v12` entry has a second battery: every rail but `battery` hangs on it."""
    rows, typ, peak = [], 0, 0
    aux, aux_peak, own = 0, 0, d['system'].get('v12')
    for name, rail, t, p, alive, where in d['loads']:
        t, p = (d['system'][f'{v}_w'] if isinstance(v, str) else v for v in (t, p))
        eff = 1.0 if rail == 'battery' else d['system'].get('rail_eff', {}).get(rail, 0.88)
        rows.append(dict(load=name, rail=rail, typical_w=t, peak_w=p, typical_at_battery_w=round(t / eff, 1), after_a_kill='on' if alive else 'off', where=where))
        if own and rail != 'battery':
            aux, aux_peak = aux + t / eff, aux_peak + p / eff
        else:
            typ, peak = typ + t / eff, peak + p / eff
    cells = d['system']['cells']
    if d['boat'] == 'pep':
        r = design('pep')['race']
        half_turns = 2 * r['laps'] - 1
        minutes = (r['distance_miles'] * 1609.34 / r['v_cruise'] + half_turns * math.pi * r['turn_radius'] / r['v_turn']) / 60
        wh = d['system']['capacity_ah'] * cells * 3.7
    else:
        minutes, wh = 25, 20 * cells * 3.7
    need = typ * minutes / 60
    rows.append(dict(load=f'TOTAL. {minutes:.1f} min uses {need:.0f} Wh of {wh:.0f} Wh ({100 * need / wh:.0f} %)', rail='', typical_w='', peak_w=round(peak),
                     typical_at_battery_w=round(typ), after_a_kill='', where=''))
    res = dict(typical_w=typ, peak_w=peak, minutes=minutes, need_wh=need, have_wh=wh)
    if own:
        pump = next(p for name, _, _, p, _, _ in d['loads'] if name == 'bilge pump') * own['pump_minutes'] / 60
        need = aux * own['hours'] + pump
        rows.append(dict(load=f"TOTAL 12 V battery. {own['hours']} h and {own['pump_minutes']} min of pumping use {need:.0f} Wh of {own['wh']:.0f} Wh ({100 * need / own['wh']:.0f} %)", rail='', typical_w='',
                         peak_w=round(aux_peak), typical_at_battery_w=round(aux, 1), after_a_kill='', where=''))
        res.update(aux_w=aux, aux_peak_w=aux_peak, aux_need_wh=need, aux_have_wh=own['wh'], aux_hours=(own['wh'] * own['usable'] - pump) / aux)
    return rows, res


SIZES = [(8, 60), (8, 80), (6, 100), (4, 125)]                        # wire gauge and the class T rating it may carry


def sizing(boat='pep', cells=(12, 13), powers=(1500, 1700, 2000, 2500, 3000, 3500)):
    """Main fuse and gauge for other motor choices: fuse >= 1.25 x continuous and >= peak, wire good for the fuse at 105 C in 50 C air."""
    rows = []
    for c in cells:
        for p in powers:
            d = elec.load(boat, cells=c, p_cont_w=p, p_peak_w=1.5 * p)
            i, pk = d['system']['currents']['main']
            pick = next(((g, f) for g, f in SIZES if f >= 1.25 * i and f >= pk and elec.wire_ampacity(g, 105, 50) >= f), None)
            rows.append(dict(cells=c, v_max=round(c * 4.2, 1), motor_cruise_w=p, motor_peak_w=round(1.5 * p), i_cruise_a=round(i, 1), i_peak_a=round(pk, 1),
                             main_fuse_a=pick[1] if pick else 'none', main_wire_awg=pick[0] if pick else 'none'))
    return rows


def packaging(boat, out):
    """Overlap, height, fill and neighbour checks plus a drawing."""
    p = yaml.safe_load((elec.ROOT / boat / 'electrical' / 'packaging.yaml').read_text())
    res, foot = {}, {}
    n = len(p['boxes'])
    fig, axes = plt.subplots(1, n, figsize=(8.2 * n, 6.8), layout='constrained', squeeze=False)
    for ax, (key, b) in zip(axes[0], p['boxes'].items()):
        L, W, H = b['inside']
        bad, area = [], 0
        for k, it in b['items'].items():
            x, y, l, w, h = it['at']
            area += l * w
            if x < 0 or y < 0 or x + l > L or y + w > W or h > H - 10:
                bad.append(f'{k} does not fit')
        for (k1, a), (k2, c) in combinations(b['items'].items(), 2):
            (x, y, l, w, _), (u, v, m, q, _) = a['at'], c['at']
            if x < u + m and u < x + l and y < v + q and v < y + w:
                bad.append(f'{k1} overlaps {k2}')
        ol, ow = b['outside'][1::-1] if b.get('rotate') else b['outside'][:2]
        cx, cy = b['centre']
        foot[key] = (cx - ol / 2, cx + ol / 2, cy - ow / 2, cy + ow / 2)
        res[key] = dict(fill=round(area / (L * W), 2), mass_kg=round(b['empty_kg'] + sum(i['kg'] for i in b['items'].values()), 2), problems=bad)
        ax.set(xlim=(-12, L + 12), ylim=(W + 12, -12), aspect='equal')
        ax.add_patch(Rectangle((0, 0), L, W, fc='#ffffff', ec='#191919', lw=2))
        for k, it in b['items'].items():
            x, y, l, w, h = it['at']
            ax.add_patch(Rectangle((x, y), l, w, fc='#666666' if k == 'wall' else '#eef3fa', ec='#257de0', lw=1.1, ls='--' if it.get('est') else '-'))
            if it['text']:
                big = min(l, w) > 23 and max(l, w) > 45
                ax.text(x + l / 2, y + w / 2, f"{it['text']}\n{l} x {w} x {h}" if big else it['text'], ha='center', va='center',
                        fontsize=7.5 if min(l, w) > 40 else 6.2, color='#191919', rotation=90 if w > 1.4 * l else 0)
        ax.set_title(f"{key}: {b['name']}\ninside {L} x {W} x {H} mm, floor {100 * res[key]['fill']:.0f} % used, about {res[key]['mass_kg']} kg",
                     loc='left', fontsize=10, color='#191919')
        ax.tick_params(labelsize=8, colors='#666666')
        ax.spines[:].set_visible(False)
        ax.set_xlabel('mm along the case', fontsize=8, color='#666666')
        ax.set_ylabel('mm across', fontsize=8, color='#666666')
    fig.text(.01, -.02, 'Seen from above, lid off. Dashed outline: size assumed, measure the part on arrival.', fontsize=8.5, color='#666666')
    for ext in ('svg', 'pdf', 'png'):
        fig.savefig(out / f'packaging.{ext}', dpi=110, bbox_inches='tight')
    plt.close(fig)
    clear = {**foot, **{k: v for k, v in p['keep_clear'].items() if k != 'hatch opening'}}
    for (k1, a), (k2, c) in combinations(clear.items(), 2):
        if a[0] < c[1] and c[0] < a[1] and a[2] < c[3] and c[2] < a[3]:
            res[k1 if k1 in res else k2]['problems'].append(f'{k1} touches {k2}')
    if 'hatch opening' in p['keep_clear']:
        h = p['keep_clear']['hatch opening']
        for k, f in foot.items():
            if f[0] < h[0] or f[1] > h[1] or f[2] < h[2] or f[3] > h[3]:
                res[k]['problems'].append(f'{k} does not pass the hatch')
    if 'single_case_test' in p:
        t = p['single_case_test']
        floor = sum(i['at'][2] * i['at'][3] for b in p['boxes'].values() for k, i in b['items'].items() if k not in ('wall', 'FAN')) + sum(a * b for a, b in t['extra'].values())
        res['everything in one Apache 3800'] = dict(fill=round(floor / (t['inside'][0] * t['inside'][1]), 2))
    return res


def main():
    summary = {'kill_board': kill_board.build()}
    schematics.kill_board(kill_board.OUT / 'kill_board_schematic')
    schematics.isolator(elec.ROOT / 'pep/electrical/out/isolator_schematic')
    for boat in ('pep', 'roboboat'):
        out = elec.ROOT / boat / 'electrical' / 'out'
        out.mkdir(exist_ok=True)
        d = elec.load(boat)
        checks = elec.erc(d)
        (out / 'erc.txt').write_text('\n'.join(f"{'ok  ' if ok else 'FAIL'}  {rule}: {detail}" for rule, ok, detail in checks) + '\n')
        elec.write_csv(out / 'harness.csv', elec.wire_table(d))
        elec.write_csv(out / 'pinouts.csv', pinouts(d))
        rows, budget = power_budget(d)
        elec.write_csv(out / 'power_budget.csv', rows)
        getattr(schematics, boat)(d, out / 'schematic')
        summary[boat] = dict(wires=len(d['wires']), erc_failures=[r for r, ok, _ in checks if not ok], budget={k: round(v, 1) for k, v in budget.items()},
                             packaging=packaging(boat, out))
    elec.write_csv(elec.ROOT / 'pep/electrical/out/sizing.csv', sizing())
    (kill_board.OUT / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
    return summary


if __name__ == '__main__':
    s = main()
    print(json.dumps(s, indent=1))
    bad = s['kill_board']['lvs_errors'] or s['kill_board']['pin_mismatch'] or any(s[b]['erc_failures'] or any(v.get('problems') for v in s[b]['packaging'].values()) for b in ('pep', 'roboboat'))
    sys.exit(bool(bad))
