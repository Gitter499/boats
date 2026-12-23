"""Many seeded runs in parallel, judged by the referee, summarised with Wilson 95 % intervals.

    python -m sim.montecarlo --n 100                     # every task and tier, wind 3, 6 and 9 m/s
    python -m sim.montecarlo --n 40 --only marina/core --wind 6
    python -m sim.montecarlo --n 50 --wind 6 --hydro 0.7 1.3      # boat differs from design.yaml, controller does not know
    python -m sim.montecarlo --n 50 --wind 6 --only mission       # all five tasks in one run, two of them as interruptions

Runs 2 workers at nice 5 by default, because the machine is usually shared.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_k, '1')                               # small matrices: threads only get in each other's way

import numpy as np


CASES = [(t, r) for t in ('safe_passage', 'sprint', 'marina', 'delivery') for r in ('core', 'advanced', 'disruptive')] + [('dynamic_response', 'core')]
MISSIONS = [('mission', r) for r in ('core', 'advanced', 'disruptive')]       # on request only: --only mission
KEY = ('task', 'tier', 'seed', 'wind', 'nav', 'hydro', 'set')   # what identifies a run


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - h) / d), min(1.0, (c + h) / d)


def one(job: tuple) -> dict:
    from helm.mission.config import load, override
    from sim.run import mission, simulate
    task, tier, seed, wind, nav, hydro, sets = job
    row = dict(zip(KEY, job))
    t0 = time.perf_counter()
    try:
        cfg = override(load(), sets.split())
        if task == 'mission':                                    # the urgent tasks break in anywhere in the first half
            when = np.random.default_rng(seed).uniform((15, 130), (110, 260)).tolist()
            r = mission(tier, seed, wind, when, nav=nav, cfg=cfg, hydro=hydro)
        else:
            r = simulate(task, tier, seed, wind, nav, cfg=cfg, hydro=hydro)
    except Exception as e:                                       # a crash is a failed run, not a missing row
        return dict(row, success=False, time=None, contacts=0, failures=[f'crash: {e!r}'], wall=0.0)
    ok, wall = all(s.success for s in r.scores), time.perf_counter() - t0
    fails = [f'{s.task.value}: {f}' if task == 'mission' else f for s in r.scores for f in s.failures]
    payload = next((s.truth.get('payload') for s in r.world.scenes if 'payload' in s.truth), None)
    took = r.referee.track[-1][0] if task == 'mission' and ok else r.score.time
    return dict(row, success=ok, time=took and float(took), contacts=sum(s.contacts for s in r.scores), failures=fails, energy_wh=r.energy_wh, wall=wall, payload=payload)


def part(r) -> str:
    """Marina Disruptive ends with water or a ball, depending on the course. The boat has nothing to deliver a ball with
    (results/ball.md): those runs get a row of their own and count as failed."""
    return {'water': ', water', 'ball': ', ball (skipped)'}[r['payload']] if (r['task'], r['tier']) == ('marina', 'disruptive') and r.get('payload') else ''


def cause(text: str) -> str:
    """Failure text without times, so that equal causes count together."""
    return text.split(' at ')[0].split(' of ')[-1]


def table(rows: list[dict]) -> str:
    case = lambda r: (*(r[k] for k in KEY if k != 'seed'), part(r))
    keys = sorted({case(r) for r in rows}, key=lambda k: ((CASES + MISSIONS).index(k[:2]), *k[2:]))
    out = ['| Task | Tier | Wind m/s | GNSS | Hydro | Override | Runs | Success | 95 % interval | Runs with contact | Median time s | 90th pct s | Main failure causes |',
           '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for k in keys:
        rs = [r for r in rows if case(r) == k]
        n, ok = len(rs), sum(r['success'] for r in rs)
        lo, hi = wilson(ok, n)
        ts = [r['time'] for r in rs if r['time'] is not None]
        why = Counter(c for r in rs for c in {cause(f) for f in r['failures']}).most_common(3)
        out.append(f"| {k[0]} | {k[1]}{k[6]} | {k[2]:g} | {k[3]} | ×{k[4]:g} | {k[5] or '–'} | {n} | **{100 * ok / n:.0f} %** | {100 * lo:.0f}–{100 * hi:.0f} % | {sum(r['contacts'] > 0 for r in rs)} | "
                   + (f'{np.median(ts):.0f} | {np.percentile(ts, 90):.0f}' if ts else '– | –') + ' | ' + ('; '.join(f'{c} ({m})' for c, m in why) or '–') + ' |')
    return '\n'.join(out)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--n', type=int, default=100, help='seeds per task, tier and wind')
    p.add_argument('--seed0', type=int, default=1000)
    p.add_argument('--wind', type=float, nargs='+', default=[3.0, 6.0, 9.0])
    p.add_argument('--nav', nargs='+', default=['m10'], choices=['m10', 'rtk'])
    p.add_argument('--hydro', type=float, nargs='+', default=[1.0], help='scale on every hydrodynamic coefficient of the simulated boat')
    p.add_argument('--set', nargs='+', default=[''], metavar='KEY=VALUE', help='config overrides; every argument is one more variant, a space inside it separates keys')
    p.add_argument('--only', nargs='+', default=None, help='task or task/tier; also mission or mission/tier')
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--out', default=None, help='basename for .json and .md; default: print only')
    p.add_argument('--fails', action='store_true', help='list every failed seed')
    a = p.parse_args(argv)
    cases = [c for c in CASES + MISSIONS if (c[0] in a.only or '/'.join(c) in a.only if a.only else c in CASES)]
    jobs = [(t, r, a.seed0 + s, w, nav, h, o) for t, r in cases for w in a.wind for nav in a.nav for h in a.hydro for o in a.set for s in range(a.n)]
    base = Path(a.out) if a.out else None
    rows = []
    if base:                                                     # one line per finished run: a long batch can be stopped and continued
        base.parent.mkdir(parents=True, exist_ok=True)
        log = base.with_suffix('.partial.jsonl')
        if log.exists():
            rows = [json.loads(k) for k in log.read_text().splitlines()]
            have = {tuple(r[k] for k in KEY) for r in rows}
            jobs = [j for j in jobs if j not in have]
            print(f'continuing: {len(rows)} runs done before, {len(jobs)} to go')
    t0, new = time.time(), 0
    with ProcessPoolExecutor(a.jobs, initializer=os.nice, initargs=(5,)) as pool:
        for r in pool.map(one, jobs, chunksize=1):
            rows.append(r)
            new += 1
            if base:
                with log.open('a') as f:
                    f.write(json.dumps(r) + '\n')
    md = table(rows)
    print(md)
    print(f'\n{new} runs in {time.time() - t0:.0f} s, {np.mean([r["wall"] for r in rows]):.1f} s each')
    if a.fails:
        for r in rows:
            if not r['success']:
                print(f"{r['task']}/{r['tier']} seed {r['seed']} wind {r['wind']:g} {r['nav']} x{r['hydro']:g} {r['set']}: {'; '.join(r['failures'])}")
    if a.out:
        base.with_suffix('.json').write_text('[\n' + ',\n'.join(json.dumps(r) for r in rows) + '\n]\n')
        base.with_suffix('.md').write_text(md + '\n')
        log.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
