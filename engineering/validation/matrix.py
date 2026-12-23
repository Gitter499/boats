"""One page over every validation track.   python engineering/validation/matrix.py  -> docs/08-validation.md, engineering/validation/matrix.csv

Reads each track's results.json and the race and task simulations. Checks marked `applies_to: option` belong to variants that were not chosen and are left out.
"""
import csv
import json
from pathlib import Path
import yaml

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
TRACKS = {'cfd': 'Flow simulation (CFD)', 'propulsion': 'Propeller, shaft, motor', 'structure': 'Structure', 'seakeeping': 'Motions and turning', 'flooding': 'Flooding and stability',
          'electrical': 'Electrical', 'tolerance': 'Build tolerances'}
NICE = {'pep': 'PEP', 'roboboat': 'RoboBoat', 'both': 'both'}


DISP = yaml.safe_load((HERE / 'dispositions.yaml').read_text())


def note(t, c):
    k = [v for k, v in DISP.items() if k == f"{t}/{c['id']}" or f"{t}/{c['claim']}".startswith(k)]
    return c.get('disposition') or (k[0] if k else '')


def num(v):
    return '' if v is None else (f'{v:.3g}' if isinstance(v, (int, float)) and abs(v) < 1e4 else str(v))


def main():
    rows, summ, fails, verif, stale = [], [], [], [], []
    for t, name in TRACKS.items():
        f = HERE / t / 'results.json'
        if not f.exists():
            summ.append((name, t, None, None, None, None))
            continue
        d = json.loads(f.read_text())
        cur = [c for c in d['checks'] if c.get('applies_to', 'design') != 'option']
        ver = d.get('verification', [])
        summ.append((name, t, len(cur), sum(bool(c['pass']) for c in cur), len(ver), sum(bool(v.get('pass')) for v in ver)))
        for c in cur:
            r = dict(track=t, id=c['id'], boat=NICE.get(str(c.get('boat')).lower(), c.get('boat')), claim=c['claim'], method=c.get('method', ''), value=num(c.get('value')), unit=c.get('unit', ''),
                     criterion=c.get('criterion', ''), result='pass' if c['pass'] else 'FAIL', closed_by_test=c.get('closed_by_test', ''), note=note(t, c))
            rows.append(r)
            if not c['pass']:
                fails.append(r)
        verif += [(name, v) for v in ver if not v.get('pass')]
    with open(HERE / 'matrix.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    q = lambda s: str(s).replace('|', '/').replace('\n', ' ')
    n, ok = len(rows), sum(r['result'] == 'pass' for r in rows)
    L = ['# Validation summary', '', 'Made by `python engineering/validation/matrix.py`. Do not edit.', '',
         f'**Everything here is calculated or simulated. No boat has been built and nothing has been measured.** {ok} of {n} checks on the current design pass. Every check that fails is listed below. '
         'Each track has a `report.md` with methods, sources and limits. All checks: [`matrix.csv`](../engineering/validation/matrix.csv).', '',
         '| Track | Checks passed | Method tested against known answers | Report |', '|---|---:|---:|---|']
    for name, t, a, b, v, vo in summ:
        L.append(f'| {name} | {"not finished" if a is None else ("no boat results yet" if a == 0 else f"{b} of {a}")} | {"" if v is None else f"{vo} of {v}"} | [{t}](../engineering/validation/{t}/) |')
    L += ['', '## Checks that fail', '']
    if fails:
        L += ['| Boat | Claim | Result | Needed | What we do about it |', '|---|---|---|---|---|']
        L += [f"| {r['boat']} | {q(r['claim'])} | {r['value']} {q(r['unit'])} | {q(r['criterion'])} | {q(r['note']) or '**open**'} |" for r in fails]
    else:
        L += ['None.']
    if verif:
        L += ['', '## Known answers a method did not reproduce', '', '| Track | Case | Computed | Expected | Error |', '|---|---|---:|---:|---:|']
        L += [f"| {nme} | {q(v.get('case'))} ({q(v.get('reference', ''))}) | {num(v.get('computed'))} | {num(v.get('expected'))} | {num(v.get('error_pct'))} % |" for nme, v in verif]
    L += ['', '## Whole-boat simulations', '']
    race = ROOT / 'software/pep/results/race.json'
    if race.exists():
        r = json.loads(race.read_text())
        e = r['environment']
        L += [f"PEP, two miles with the real ArduRover autopilot in the loop, {e['wind']:.0f} m/s wind, {e['current']} m/s current:", '', '| Settings | Finished | Time | Furthest off the line | Closest to a mark | Energy |', '|---|---|---:|---:|---:|---:|']
        for k, v in r['runs'].items():
            s = v.get('time_s')
            L.append(f"| {k} | {'yes' if v['finished'] else 'no'} | {'' if not s else f'{int(s // 60)}:{s % 60:04.1f}'} | {v['xt_max_m']} m | {v['mark_clearance_min_m']} m | {v['energy_wh']:.0f} Wh |")
        fa = json.loads((ROOT / 'software/pep/results/faults.json').read_text())
        L += ['', f"Faults injected at race speed: {sum(bool(x['ok']) for x in fa)} of {len(fa)} handled as intended. Table: [software/pep/results](../software/pep/results/README.md)."]
    mc = sorted((ROOT / 'software/sim/results').glob('*.md')) if (ROOT / 'software/sim/results').exists() else []
    ev = ROOT / 'roboboat/competition/evidence/sim-task-success.md'
    if ev.exists():
        L += ['', 'RoboBoat, 40 simulated attempts per task and difficulty: [task success](../roboboat/competition/evidence/sim-task-success.md).']
    L += ['', '## What only a real test can settle', '', '| Test | Checks it closes |', '|---|---:|']
    tests = {}
    for r in rows:
        if r['closed_by_test']:
            tests[q(r['closed_by_test'])] = tests.get(q(r['closed_by_test']), 0) + 1
    L += [f'| {k} | {v} |' for k, v in sorted(tests.items(), key=lambda z: -z[1])[:25]]
    (ROOT / 'docs/08-validation.md').write_text('\n'.join(L) + '\n')
    print(f"{ok}/{n} checks pass, {len(fails)} fail ({sum(not r['note'] for r in fails)} open),"
          f' {len(verif)} benchmark misses')


if __name__ == '__main__':
    main()
