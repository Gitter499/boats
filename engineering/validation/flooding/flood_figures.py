"""Figures of the flooding report."""
from pathlib import Path
import numpy as np
from matplotlib.collections import PolyCollection
from flood import H                                                   # also puts the seakeeping folder on the path
from style import *

HERE = Path(__file__).resolve().parent


def attitude(ax, P, state, foam, title):
    """Side view of the swamped hull at its equilibrium trim, foam shaded."""
    t = np.radians(state['trim'])
    R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    k, c, s = P.L.curves(81)
    out = np.vstack([k[:, [0, 2]], s[::-1][:, [0, 2]]]) @ R.T
    zw = P.L.DEPTH * np.cos(t) - state['deck_stern']
    ax.fill(out[:, 0], out[:, 1] - zw, facecolor='#f4f4f4', edgecolor=INK2, lw=1.2)
    for v, f in foam:
        q = v[:, [0, 2]] @ R.T - [0, zw]
        ax.add_collection(PolyCollection(q[np.asarray(f)], facecolor=RAMP[0], edgecolor=RAMP[0], lw=.4))
    ax.plot(out[:, 0], out[:, 1] - zw, color=INK2, lw=1.2)
    a, b = out[:, 0].min(), out[:, 0].max()
    ax.plot([a - .1, b + .4], [0, 0], color=BLUE, lw=1.5)
    ax.text(b + .4, .012, 'water', ha='right', va='bottom', color=INK2, fontsize=8)
    ax.set(title=title, aspect='equal', xticks=[], yticks=[])
    ax.grid(False)
    for q in ax.spines.values(): q.set_visible(False)


def draw(P, data, curves, robo, foams):
    f, ax = fig(6.4, 3.5)
    for k, col, nm in (('full', BLUE, 'payload on'), ('empty', ORANGE, 'payload removed'), ('offset', AQUA, 'payload on, CG 20 mm further off centre')):
        q = curves[k]
        ax.plot(q[:, 0], q[:, 1], color=col, label=nm)
    ax.axhline(0, color=INK2, lw=.8)
    limit(ax, data['full']['deck_edge_angle'], 'deck edge\nunder', axis='x', x=.14)
    limit(ax, data['full']['hatch_edge_angle'], 'hatch edge\nunder', axis='x', x=.14)
    ax.set(xlabel='heel [deg]', ylabel='righting arm GZ [m]', title='PEP righting arm, hatch closed', xticks=range(0, 181, 30))
    ax.set_ylim(-.1, .165)
    ax.legend(loc='upper right', fontsize=8)
    save(f, HERE, 'pep_gz.png')

    f, a = plt.subplots(1, 2, figsize=(7.4, 3.6), layout='constrained', gridspec_kw=dict(width_ratios=[1, 1.9]))
    old = data['foam_options']['bow block and small side blocks (iteration 3)']['states'][-1]
    attitude(a[0], P, old, foams[0], f"Old foam in the bow: trim {old['trim']:.0f}°")
    new = data['flooded']['as drawn']['states'][0]
    attitude(a[1], P, new, foams[1], f"Foam along both sides: trim {new['trim']:.1f}°")
    save(f, HERE, 'pep_swamped.png')

    f, ax = fig(5.6, 3.3)
    lw = data['loose_water']
    x = sorted(lw)
    y = [lw[k]['gm'] for k in x]
    ax.plot([0] + x, [data['full']['gm']] + y, color=BLUE, marker='o', mec='white')
    limit(ax, .05, 'criterion 0.05 m')
    ax.set(xlabel='loose water in the hull [L]', ylabel='effective GM at 2° heel [m]', title='PEP stability with water in the bilge', ylim=(min(0, min(y)) - .01, None))
    save(f, HERE, 'pep_loose_water.png')

    f, a = fig(7.4, 3.4, 2)
    q = robo['intact']
    a[0].plot(q[:, 0], q[:, 1], color=BLUE)
    a[0].axhline(0, color=INK2, lw=.8)
    a[0].set(xlabel='heel [deg]', ylabel='righting arm GZ [m]', title='RoboBoat righting arm', xticks=range(0, 181, 30))
    d = data['roboboat']['damage']
    x = [k for k in d if isinstance(k, float) and d[k]]
    a[1].plot([0] + [100 * k for k in x], [0] + [abs(d[k]['heel']) for k in x], color=BLUE, marker='o', mec='white')
    a[1].set(xlabel='buoyancy lost in one hull [%]', ylabel='heel [deg]', title='RoboBoat with one hull damaged')
    save(f, HERE, 'robo_stability.png')
