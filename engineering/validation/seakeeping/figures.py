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
    for k, col, nm, dy in (('full', BLUE, 'payload on', 6), ('tab 2', ORANGE, 'payload on, tabs at 2°', -6), ('lcg -20', AQUA, 'payload on, CG 20 mm aft', 8)):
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
        ax.set(title=nm, xlabel='rudder angle [deg]', ylim=(0, 95))
    a[0].set_ylabel('peak roll with 5 kg offset [deg]\n(95 = capsize)')
    a[0].legend(loc='upper left')
    save(f, HERE, 'pep_rudder_limit.png')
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
    f, ax = fig(6.2, 3.5)
    for rd, col in zip((15, 20, 25, 30), RAMP):
        z = np.array([(k[0], x['time']) for k, x in p['race'].items() if k[1] == rd and x['ok']])
        ax.plot(z[:, 0], z[:, 1], color=col, marker='o', mec='white', label=f'{rd}° rudder')
    ax.set(xlabel='speed at which the turn starts [m/s]', ylabel='time for one end of the course [s]\n(120 m in, turn, 120 m out)', title='PEP turn speed for the race')
    ax.legend(loc='upper right', ncols=2)
    save(f, HERE, 'pep_race_turn.png')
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
    for x, y in z[:, :2]: ax.annotate(f'{y:.0f}', (x, y), ha='center', va='bottom', xytext=(0, 2), textcoords='offset points', fontsize=8)
    limit(ax, 10, 'criterion 10 m/s', x=1.0)
    ax.set(xlabel='wind and waves travel towards, from the bow [deg]   (180 = weather on the bow)', ylabel='highest wind held [m/s]', title='RoboBoat station keeping', xticks=z[:, 0])
    ax.grid(axis='x', visible=False)
    save(f, HERE, 'robo_station.png')
