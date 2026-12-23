"""What happened on the water: repeats the decisions of a recorded run from its log and draws it.

    python tools/debrief.py logs/run_20270304_101500.jsonl.gz [--plot run.png] [--set mission.speed.field=0.6]

Without --set the repeated commands must equal the recorded ones; "0 of N ticks differ" proves that the log is complete and that a
problem seen on the water can be studied, and its cure tested, on the desk. With --set it counts how often the changed program would have
decided otherwise in the same situation; the boat in the log does not follow the new commands, so do not read more into it.
"""
from __future__ import annotations
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from helm.mission.config import override  # noqa: E402
from helm.mission.loop import AutonomyLoop  # noqa: E402
from helm.runlog import pack, read, unpack_inputs  # noqa: E402
from helm.run import make_executive  # noqa: E402
from helm.types import TaskId  # noqa: E402


def repeat(path, changes=(), on_tick=None):
    """-> (loop after the run, rows with timing, number of ticks whose command differs)"""
    rows = read(path)
    head = next(rows)
    cfg = override(head['cfg'], changes)
    briefs = {TaskId(k): b for k, b in head['briefs'].items()}
    loop = AutonomyLoop(cfg, None, None, None, make_executive(cfg, tuple(head['fence']), briefs, head.get('home')), strict=False)
    out, differ = [], 0
    for row in rows:
        if 'in' in row:
            i = unpack_inputs(row['in'])
            cmd, pay = loop.decide(i)
            differ += pack(cmd) != row['cmd'] or pack(pay) != row['pay']
            if on_tick:
                on_tick(i, loop, cmd, pay)
        out.append(row)
    return loop, out, differ


def plot(loop, rows, path) -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from sim.plot import FILL, GRID, INK, LETTER, MUTED, TRACK
    ticks = [r for r in rows if 'in' in r]
    nav = [(r['in']['nav']['x'], r['in']['nav']['y'], r['verdict'] == 'ok') for r in ticks]
    fig, ax = plt.subplots(figsize=(8, 8), dpi=110)
    ax.plot([n[1] for n in nav], [n[0] for n in nav], color=MUTED, lw=0.8)
    ax.plot([n[1] if n[2] else math.nan for n in nav], [n[0] if n[2] else math.nan for n in nav], color=TRACK, lw=1.8)
    for m in loop.tracker.landmarks():
        ax.add_patch(plt.Circle((m.y, m.x), max(m.radius, 0.2), fc=FILL[m.color], ec=INK, lw=0.6))
        ax.annotate(f'{LETTER[m.color]} {m.kind.value}', (m.y, m.x), xytext=(5, 4), textcoords='offset points', fontsize=7, color=INK)
    t0, last = ticks[0]['in']['t'], None
    for r, n in zip(ticks, nav):
        if r['state'] != last:
            last = r['state']
            ax.annotate(f"{r['in']['t'] - t0:.0f} s {last.split(':')[-1]}", (n[1], n[0]), xytext=(4, -9), textcoords='offset points', fontsize=6, color=MUTED)
    ax.set_aspect('equal')
    ax.grid(color=GRID, lw=0.6)
    ax.set_xlabel('east, m'); ax.set_ylabel('north, m')
    ax.set_title("The boat's own map and position. Blue: autonomous, grey: stopped or driven by the pilot", fontsize=9, loc='left')
    fig.savefig(path, bbox_inches='tight')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('log'); p.add_argument('--plot'); p.add_argument('--set', nargs='+', default=[], metavar='KEY=VALUE')
    a = p.parse_args(argv)
    loop, rows, differ = repeat(a.log, a.set)
    ticks, health = [r for r in rows if 'in' in r], [r['health'] for r in rows if 'health' in r]
    t0, last = ticks[0]['in']['t'], None
    for r in rows:
        now = (r['state'], r['verdict']) if 'in' in r else last
        if now != last:
            print(f"{r['in']['t'] - t0:7.1f} s  {now[1]:6}  {now[0]}")
            last = now
    for h, prev in zip(health, [None, *health]):
        if prev is None or h['problems'] != prev['problems']:
            print(f"{h['t'] - t0:7.1f} s  problems: {', '.join(h['problems']) or 'none'}")
    gaps = [b['in']['t'] - a_['in']['t'] for a_, b in zip(ticks, ticks[1:])]
    print(f"{len(ticks)} ticks, longest gap {max(gaps, default=0):.2f} s, late {health[-1]['late'] if health else 0}; "
          f"{differ} of {len(ticks)} ticks differ from the recording")
    if a.plot:
        plot(loop, rows, a.plot)
    return int(differ > 0 and not a.set)


if __name__ == '__main__':
    raise SystemExit(main())
