"""Top view of one simulated run. Object colours are the real ones; letters repeat them for colour-blind readers and print."""
from __future__ import annotations
import math
import textwrap

import numpy as np

from helm.types import Color, Kind, TaskId

INK, MUTED, GRID, SURFACE, TRACK = '#1a1a19', '#6b6a66', '#e4e3df', '#fcfcfb', '#2a78d6'
FILL = {Color.RED: '#d03b3b', Color.GREEN: '#1e8f4e', Color.BLUE: '#1f4fd8', Color.YELLOW: '#e5b800', Color.BLACK: '#2b2b2b',
        Color.ORANGE: '#e8772e', Color.UNKNOWN: '#ffffff'}
LETTER = {Color.RED: 'R', Color.GREEN: 'G', Color.BLUE: 'B', Color.YELLOW: 'Y', Color.BLACK: 'K', Color.ORANGE: 'O', Color.UNKNOWN: 'W'}


def plot(result, path: str, title: str = '') -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon

    w, tr, d = result.world, np.array(result.referee.track), result.world.cfg['design']['hull']
    pts = np.vstack([tr[:, 1:3], [(o.x0, o.y0) for o in w.objs]])
    lo, hi = pts.min(axis=0) - 2.0, pts.max(axis=0) + 2.0
    size = hi - lo
    wide = 7.5 if max(size) < 45 else 10.0                        # a whole mission needs room for its labels
    fig, ax = plt.subplots(figsize=(wide, max(3.5, min(1.2 * wide, wide * size[0] / size[1] + 0.6))), dpi=110, facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    box = lambda x, y, psi, L, W: [(y + math.sin(psi) * a + math.cos(psi) * b, x + math.cos(psi) * a - math.sin(psi) * b)
                                   for a, b in ((L / 2, W / 2), (L / 2, -W / 2), (-L / 2, -W / 2), (-L / 2, W / 2))]
    # east is right, north is up
    for t, x, y, psi in tr[::max(1, int(len(tr) / 45))]:         # hull outline to scale
        ax.add_patch(Polygon(box(x, y, psi, d['loa'], d['overall_beam']), closed=True, fc='none', ec=TRACK, lw=0.5, alpha=0.35))
    ax.plot(tr[:, 2], tr[:, 1], color=TRACK, lw=1.8, zorder=3)
    changes = [c for s in w.scenes for c in s.truth.get('changes', [])]
    text = dict(fontsize=7.5, color=INK, zorder=6)
    for o in w.objs:
        if o.kind == Kind.LIGHT and o.color == Color.BLACK and o.role == 'window':
            continue
        if o.rect:
            dock = o.kind == Kind.DOCK
            ax.add_patch(Polygon(box(o.x0, o.y0, o.psi, *o.rect), closed=True, fc='#d9cfbf' if dock else FILL[o.color], ec=SURFACE, lw=1, zorder=2))
            if o.shape.value != 'none':
                ax.annotate(o.shape.value + (' (assigned)' if o.role == 'assigned' else ''), (o.y0, o.x0), xytext=(9, 6), textcoords='offset points', **text)
            continue
        if o.role == 'banner':
            continue
        ax.add_patch(Circle((o.y0, o.x0), max(o.r, 0.22), fc=FILL[o.color], ec=INK if o.color == Color.UNKNOWN else SURFACE, lw=1, zorder=4))
        name = {'entry': 'ENTRY', 'exit': 'EXIT', 'spare': 'spare'}.get(o.role, LETTER[o.color])
        sc = next((s for s in w.scenes if o in s.objs), None)
        if sc and sc.task == TaskId.SPRINT:
            name += ' START' if o is sc.truth['start'] else ' END' if o is sc.truth['end'] and sc.tier.value != 'core' else ' target' if o is sc.truth['target'] else ''
        ch = [c for c in changes if c[1] is o]
        if ch:
            name += f' (was {LETTER[o.color0]} until {ch[0][0]:.0f} s)'
        ax.annotate(name, (o.y0, o.x0), xytext=(6, 5), textcoords='offset points', **text)
    for s in w.scenes:
        if s.task == TaskId.DYNAMIC_RESPONSE:
            (x, y), r = s.truth['point'], s.truth['radius']
            ax.add_patch(Circle((y, x), r, fc='none', ec=MUTED, lw=1.2, ls=(0, (4, 3)), zorder=2))
            ax.annotate('rally point', (y, x), ha='center', **text)
    for t, who in result.referee.contacts:
        i = int(np.searchsorted(tr[:, 0], t).clip(0, len(tr) - 1))
        ax.plot(tr[i, 2], tr[i, 1], 'x', color='#d03b3b', ms=11, mew=2.5, zorder=7)
        ax.annotate(f'contact {t:.0f} s', (tr[i, 2], tr[i, 1]), xytext=(8, -12), textcoords='offset points', **text)
    ax.plot(tr[0, 2], tr[0, 1], 'o', ms=8, mfc=SURFACE, mec=TRACK, mew=2, zorder=5)
    ax.annotate('start', (tr[0, 2], tr[0, 1]), xytext=(7, -11), textcoords='offset points', **text)
    for t in range(20, int(tr[-1, 0]), 20 if tr[-1, 0] < 200 else 60):      # time ticks along the track
        i = int(np.searchsorted(tr[:, 0], t).clip(0, len(tr) - 1))
        ax.plot(tr[i, 2], tr[i, 1], 'o', ms=3.5, color=TRACK, zorder=5)
        ax.annotate(f'{t} s', (tr[i, 2], tr[i, 1]), xytext=(4, -8), textcoords='offset points', fontsize=6, color=MUTED, zorder=5)
    a = w.wind_from
    L = 0.05 * max(size)
    x0, y0 = hi[0] - 0.06 * size[0], lo[1] + max(0.07 * size[1], 1.2 * L)      # an arrow that leaves the axes would not be drawn
    ax.annotate('', xy=(y0 - L * math.sin(a), x0 - L * math.cos(a)), xytext=(y0 + L * math.sin(a), x0 + L * math.cos(a)),
                arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.5), zorder=6)
    ax.annotate(f'wind {w.wind_mean:g} m/s', (y0, x0), xytext=(0, -26), textcoords='offset points', ha='center', fontsize=7, color=MUTED)
    ax.set_xlim(lo[1], hi[1]); ax.set_ylim(lo[0], hi[0]); ax.set_aspect('equal')
    ax.set_xlabel('east, m', color=MUTED, fontsize=8); ax.set_ylabel('north, m', color=MUTED, fontsize=8)
    ax.tick_params(colors=MUTED, labelsize=7, length=0)
    ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
    for side in ax.spines.values():
        side.set_visible(False)
    verdict = '; '.join((f'{s.task.value}: ' if len(result.scores) > 1 else '') +
                        (f'success, {s.time:.0f} s' if s.success else 'failed: ' + ', '.join(s.failures)) for s in result.scores)
    fig.canvas.draw()                                            # the drawing may be narrower than the figure: wrap to its real width
    wide = int(ax.get_window_extent().width / fig.dpi * 72 / 4.6)
    ax.set_title('\n'.join([title, *textwrap.wrap(f'simulated, scored by the referee: {verdict}', max(wide, 40))]), fontsize=9, color=INK, loc='left')
    fig.savefig(path, bbox_inches='tight', facecolor=SURFACE)
    plt.close(fig)
