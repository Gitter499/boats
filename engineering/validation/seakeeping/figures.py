"""Figures of the seakeeping report."""
import numpy as np
from common import HERE
from style import *


def draw(d):
    v, p, r = d['verify'], d['pep'], d['robo']
    # porpoising benchmark
    t = v['porpoising']
    f, a = fig(7.2, 3.3, 2, sharey=True)
    for ax, be in zip(a, (10, 20)):
        q = t[t[:, 0] == be]
        ax.plot(q[:, 1], q[:, 4], color=BLUE, label='Savitsky (1964) chart')
        ax.plot(q[:, 1], q[:, 5], color=ORANGE, label='Celano (1998) fit')
        ax.plot(q[:, 1], q[:, 3], 'o', color=AQUA, mec='white', mew=1.5, ms=9, label='this model')
        ax.set(title=f'{be}° deadrise', xlabel='speed coefficient Cv')
    a[0].set_ylabel('trim at which porpoising starts [deg]')
    a[0].set_ylim(0)
    a[1].legend(loc='upper right')
    save(f, HERE, 'porpoising_benchmark.png')
    # growth map of the design
    f, ax = fig(6.4, 3.5)
    c = p['calm']
    for k, col, nm, dy in (('full', BLUE, 'as designed, tabs at 2°', 6), ('tab 0', ORANGE, 'tabs at 0°', -6), ('lcg -20', AQUA, 'CG 20 mm further aft', 8)):
        ax.plot(c[k][:, 0], c[k][:, 3], color=col, marker='o', mec='white', label=nm)
    ax.axhspan(0, 1, color='#f6f6f6', zorder=0)
    limit(ax, 0, 'above this line porpoising grows', x=.45)
    ax.set(xlabel='speed [m/s]', ylabel='growth rate of the\nheave-pitch motion [1/s]', ylim=(None, .8), title='PEP calm-water porpoising')
    ax.legend(loc='lower right')
    save(f, HERE, 'pep_porpoising.png')
    # chop record
    q = p['chop_log']
    f, a = fig(7.2, 4.0, 1, 2, sharex=True)
    k = (q['t'] > 10) & (q['t'] < 25)
    a[0].plot(q['t'][k], q['pitch'][k], color=BLUE, lw=1.3)
    a[0].set(ylabel='trim [deg]', title='PEP at 10 m/s into 0.10 m chop (peak period 1.25 s)')
    a[1].plot(q['t'][k], q['az'][k], color=BLUE, lw=1.0)
    a[1].set(ylabel='acceleration at CG [g]', xlabel='time [s]')
    save(f, HERE, 'pep_chop.png')
    # rudder limit
    f, a = fig(7.4, 3.5, 2, sharey=True)
    for ax, rate, nm in zip(a, ('step', '60 deg/s'), ('Rudder at full servo speed', 'Rudder command limited to 60°/s')):
        for u, col in zip((6., 8., 10., 12.), RAMP):
            rr = sorted({k[3] for k in p['rudder']})
            y = [max(p['rudder'][rate, s, u, x][0] for s in (1, -1)) for x in rr]
            ax.plot(rr, np.minimum(y, 95), color=col, marker='o', mec='white', label=f'{u:.0f} m/s')
        limit(ax, 45, 'limit 45°', x=.35)
        ax.set(title=nm, xlabel='rudder angle [deg]', ylim=(0, 100))
    a[0].set_ylabel('peak roll with 5 kg offset [deg]\n(95 = capsize)')
    a[0].legend(loc='upper left')
    save(f, HERE, 'pep_rudder_limit.png')
    # full rudder with the roll moment from drift
    import pep_yaw as PY
    f, a = fig(7.4, 3.5, 2, sharey=True)
    for ax, on, nm in ((a[0], True, 'Damper on'), (a[1], False, 'No damper')):
        for case, m, col, lb in ((PY.BEST, 'adopted', BLUE, 'new limit, best estimate'), (PY.WORST, 'adopted', ORANGE, 'new limit, bracket'), (PY.BEST, 'earlier', AQUA, 'earlier limit, best estimate')):
            q = sorted((k[2][0], x) for k, x in d['yaw']['runs'].items() if k[0] == case and k[1] == 'step' and k[2][1:] == (2, on, m))
            ax.plot([x[0] for x in q], [min(x[1], 95) for x in q], color=col, marker='o', mec='white', label=lb)
        limit(ax, 45, 'limit 45°', x=.99)
        ax.set(title=nm, xlabel='speed [m/s]', ylim=(0, 100), xlim=(2.6, 11.4))
    a[0].set_ylabel('peak roll after full rudder,\n2 kg off centre [deg]')
    a[0].legend(loc='upper left')
    save(f, HERE, 'pep_yaw.png')
    # GM sweep
    f, ax = fig(5.6, 3.4)
    g = np.array([(x[1], 95 if x[4] else x[3]) for x in p['gm_sweep']])
    for s, col, nm in ((1, BLUE, 'turning to starboard'), (-1, ORANGE, 'turning to port')):
        g = np.array(sorted((x[1], 95 if x[4] else x[3]) for x in p['gm_sweep'] if x[2] == s))
        ax.plot(g[:, 0], g[:, 1], color=col, marker='o', mec='white', label=nm)
    limit(ax, 45, 'limit 45°')
    limit(ax, p['gm']['full'], 'design', axis='x', x=.97)
    ax.set(xlabel='static GM [m]', ylabel='peak roll [deg] (95 = capsize)', title='PEP full-rudder turns against stability', ylim=(0, 100))
    ax.legend(loc='lower left')
    save(f, HERE, 'pep_gm.png')
    # race turn
    vt, rd = p['pick']
    f, a = fig(7.4, 3.4, 2, sharey=True)
    rr = sorted({k[2] for k in p['race']})
    for nm, col, lb in (('wet', BLUE, 'blade stays wet'), ('ventilated', ORANGE, 'blade ventilates beyond 15°')):
        a[0].plot(rr, [p['race'][nm, vt, r]['time'] for r in rr], color=col, marker='o', mec='white', label=lb)
    a[0].set(title=f'Turn at {vt:.0f} m/s', xlabel='rudder angle [deg]', ylabel='time for one end of the course [s]\n(half a leg in, turn, half a leg out)')
    a[0].legend(loc='lower left')
    vv = sorted({k[1] for k in p['race']})
    a[1].plot(vv, [p['race']['wet', v, rd]['time'] for v in vv], color=BLUE, marker='o', mec='white')
    a[1].set(title=f'Turn with {rd:.1f}° rudder', xlabel='speed at which the turn starts [m/s]')
    lo, hi_ = a[0].get_ylim()
    a[0].set_ylim(lo - 1.5, hi_)
    save(f, HERE, 'pep_race_turn.png')
    # beam chop
    L = d['limits']
    peak = lambda q: [min(x['roll_max'], 90) if x['done'] else 90 for x in q]
    f, a = fig(7.4, 3.4, 2, sharey=True)
    hh = sorted({k[2] for k in L['beam']})
    for ax, dm, nm in zip(a, (0, 1), ('Plain autopilot', 'Autopilot with roll damper')):
        for st, col, dx, lb in (('low', BLUE, -.25, 'lowest'), ('best', ORANGE, 0, 'design basis'), ('high', AQUA, .25, 'highest')):
            for i, h in enumerate(hh):
                y = peak(L['beam'][st, dm, h])
                ax.plot(np.full(len(y), i + dx), y, 'o', color=col, mec='white', mew=.8, label=f'{lb} roll stiffness' if i == 0 else None)
                if y.count(90) > 1: ax.annotate(f'{y.count(90)}x', (i + dx, 90), xytext=(0, 5), textcoords='offset points', ha='center', fontsize=8, color=INK2)
        limit(ax, 45, 'limit 45°', x=.2)
        ax.set(title=nm, xlabel='significant wave height [cm]', xticks=range(len(hh)), xticklabels=[f'{h * 100:.3g}' for h in hh], ylim=(0, 99), xlim=(-.6, len(hh) - .4))
        ax.grid(axis='x', visible=False)
    a[0].set_ylabel('peak roll in 30 s across the waves\nat 10 m/s [deg] (90 = capsize)')
    a[1].legend(loc='upper left')
    save(f, HERE, 'pep_beam_chop.png')
    # robustness of the damper
    rows = [('plain autopilot', L['beam']['low', 0, .10], ORANGE), ('damper, nominal', L['beam']['low', 1, .10], BLUE)] + [(k, q, BLUE) for k, q in L['damper'].items()]
    f, ax = fig(6.8, 5.0)
    for i, (nm, q, col) in enumerate(rows): ax.plot(peak(q), np.full(len(q), -i), 'o', color=col, mec='white', mew=.8, label={0: 'plain autopilot', 1: 'with roll damper'}.get(i))
    ax.annotate(f"{peak(rows[0][1]).count(90)}x", (90, 0), xytext=(0, -14), textcoords='offset points', ha='center', fontsize=8, color=INK2)
    limit(ax, 45, 'limit 45°', axis='x', x=.90)
    ax.set(yticks=[-i for i in range(len(rows))], yticklabels=[r_[0] for r_ in rows], xlim=(0, 95), ylim=(-len(rows) + .4, .8), xlabel='peak roll in 30 s [deg] (90 = capsize)', title='10 m/s across 0.10 m chop, lowest roll stiffness')
    ax.legend(loc='center right')
    save(f, HERE, 'pep_damper.png')
    # roll moment of heeled prisms
    T = v['prism']['rolled']
    f, ax = fig(5.0, 3.7)
    for j, col, nm in ((1, BLUE, 'strip model'), (2, ORANGE, 'Lewandowski (1998)')): ax.plot(T[:, 0], T[:, j], 'o', color=col, mec='white', mew=1, label=nm)
    lo_, hi_ = 1.08 * T[:, :3].min(), .005
    ax.plot((lo_, hi_), (lo_, hi_), color=INK2, lw=1)
    ax.annotate('exact agreement', (lo_ * .93, lo_ * .93), xytext=(8, -4), textcoords='offset points', fontsize=8, color=INK2)
    ax.set(xlabel='measured roll moment coefficient about the CG', ylabel='calculated', title='Heeled 20° prism, NACA TN 4187')
    ax.legend(loc='upper left')
    save(f, HERE, 'prism_roll.png')
    # RoboBoat motion against wind
    f, a = fig(7.2, 3.3, 2)
    w = sorted({k[0] for k in r['sea']})
    for ax, k, nm in zip(a, (('pitch', 'roll'), ('pitch_rate', 'roll_rate')), ('Angles', 'Rates')):
        for q, col in zip(k, (BLUE, ORANGE)):
            y = [np.max(r['sea'][u, 0.][q]) for u in w]
            ax.plot(w, y, color=col, marker='o', mec='white', label=q.split('_')[0])
            end(ax, w[-1], y[-1], q.split('_')[0])
        ax.set(title=nm, xlabel='wind speed [m/s]', ylabel='rms, worst heading ' + ('[deg]' if k[0] == 'pitch' else '[deg/s]'), ylim=(0, None), xlim=(3.6, 11.2))
    save(f, HERE, 'robo_motion.png')
    # station keeping
    z = r['keeping']
    f, ax = fig(5.6, 3.3)
    ax.bar(z[:, 0], z[:, 1], width=18, color=BLUE)
    for x, y in z[:, :2]: ax.annotate(f'{y:.1f}', (x, y), ha='center', va='bottom', xytext=(0, 2), textcoords='offset points', fontsize=8)
    limit(ax, 10, 'needed: 10', x=1.0)
    ax.set(xlabel='direction the wind blows to, from the bow [deg] (180 = head wind)', ylabel='highest wind held [m/s]', title='RoboBoat station keeping', xticks=z[:, 0], xlim=(-16, 228))
    ax.grid(axis='x', visible=False)
    save(f, HERE, 'robo_station.png')
