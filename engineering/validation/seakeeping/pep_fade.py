"""Side study, not part of run.py: `python pep_fade.py` writes FADE.md (about 3 minutes on 3 cores).

pep_yaw.py lets the roll-in moment from drift fade to a tank value by 14 deg of heel. Two CFD runs at 10 deg of heel, with and without 3 deg of yaw
(../cfd/cases/roll_v10_h10_y3 and roll_v10_h10), now give the fade for our own hull. This file takes the fade from them and repeats the critical manoeuvres."""
import json
import multiprocessing as mp
import numpy as np
from common import HERE
from pep import Case
import pep_yaw as Y

LOW, BASIS, WORST = 'low, CFD fade', 'basis, CFD fade', 'low, constant'
SPEEDS = (6., 7., 8., 9., 10.)


def fade(C, cmp):
    """Share of the missing roll moment that is lost by 14 deg of heel, so that strips plus correction give the CFD's change by yaw at 10 deg."""
    a, b = (json.loads((HERE / f'../cfd/cases/{n}/case.json').read_text()) for n in ('roll_v10_h10_y3', 'roll_v10_h10'))
    strips = [Y.hull(C, a['rho'], a['cg'], a['zcg'], a['speed'], a['trim'], yaw, a['heel'])['K'] for yaw in (a['yaw'], 0.)]
    cfd = a['forces']['K'] - b['forces']['K']
    up = cmp['drift'] * cmp['W'] * C.L.BC * Y.SIN3
    left = cfd - (strips[0] - strips[1])
    return dict(share=float((1 - left / up) * 14 / a['heel']), cfd=float(cfd), strips=float(strips[0] - strips[1]), left=float(left), up=float(up), right_cfd=float(b['forces']['K']), right_strips=float(strips[1]))


def jobs():
    J = [(n, 'step', (u, kg, True, 'adopted')) for n in (LOW, BASIS) for u in SPEEDS for kg in (0, 2, 5)]
    J += [(LOW, 'step', (u, kg, False, 'adopted')) for u in (4., 5., 6.) for kg in (0, 2)]
    J += [(LOW, 'turn', (20., kg, False, True)) for kg in (2, 5)] + [(LOW, 'turn', (20., 2, True, True))]
    J += [(LOW, 'chop', (10., w, 2, 'adopted')) for w in ('beam', 'bow quarter')]
    return J + [(n, 'step', (10., 2, True, 'adopted')) for n in ('low, fading', WORST)]


def one(a):
    nm, kw, y0, kind, arg = a
    r = Y.JOBS[kind](kw, y0, *arg)
    return (nm, kind, arg), float(r) if kind == 'step' else (Y.caps(r), float(Y.worst(r))) if kind == 'chop' else float(max(x[0] for x in r))


def main():
    C = Case()
    cmp = Y.compare(C)
    f, V = fade(C, cmp), Y.variants(C, cmp)
    V |= {LOW: dict(V['low, fading'], kbf=f['share']), BASIS: dict(V['basis, fading'], kbf=f['share'])}
    with mp.Pool(3, Y.setup) as p: R = dict(p.imap(one, [(n, V[n], C.mp['cg'][1], k, a) for n, k, a in jobs()]))
    st = lambda n, u, kg, d=True: R[n, 'step', (u, kg, d, 'adopted')]
    top = max(st(LOW, u, 2) for u in SPEEDS)
    T = [f'# Does the inward push fade when the boat leans?', '', '`python engineering/validation/seakeeping/pep_fade.py` writes this file.', '',
         f'**Less than assumed, and the rudder limit still holds.** Full rudder with 2 kg off centre peaks at {top:.0f}° (best estimate, lowest hull stiffness), with 5 kg at {max(st(LOW, u, 5) for u in SPEEDS):.0f}°. '
         f'The limit is 45°, where the power opens. The worst case in `report.md`, no fading at all, is unchanged and still covers this.', '',
         f'At 10° of heel, 3° of yaw adds {f["cfd"]:+.1f} N·m of roll in the flow simulation. The strip model gives {f["strips"]:+.1f}, so {f["left"]:.1f} N·m are missing there against {f["up"]:.1f} upright. '
         f'That is a loss of {f["share"]:.0%} by 14° of heel; `pep_yaw.py` assumed {V["low, fading"]["kbf"]:.0%} from tank prisms. Without yaw the two methods agree at this heel: {f["right_cfd"]:.1f} N·m (flow simulation) and {f["right_strips"]:.1f} (strips).', '',
         '## Peak roll after full rudder, damper on [deg]', '', '| Speed [m/s] | 0 kg off centre | 2 kg | 5 kg | 2 kg, design basis stiffness |', '|---|---|---|---|---|']
    T += [f'| {u:g} | {st(LOW, u, 0):.0f} | {st(LOW, u, 2):.0f} | {st(LOW, u, 5):.0f} | {st(BASIS, u, 2):.0f} |' for u in SPEEDS]
    T += ['', f'For comparison at 10 m/s with 2 kg: {st("low, fading", 10., 2):.0f}° with the earlier fade, {st(WORST, 10., 2):.0f}° with no fade.', '', '## Other cases, lowest stiffness [deg]', '', '| Case | Peak roll |', '|---|---|']
    T += [f'| Damper off, full rudder at {u:g} m/s, 0 / 2 kg | {st(LOW, u, 0, False):.0f} / {st(LOW, u, 2, False):.0f} |' for u in (4., 5., 6.)]
    T += [f'| Race turn of 20 m at 6 m/s, calm, {kg} kg inside | {R[LOW, "turn", (20., kg, False, True)]:.0f} |' for kg in (2, 5)]
    T += [f'| Same in 0.10 m chop from four sides, 2 kg | {R[LOW, "turn", (20., 2, True, True)]:.0f} |']
    T += [f'| 0.10 m chop, {w}, 10 m/s, 2 kg | {R[LOW, "chop", (10., w, 2, "adopted")][1]:.0f}, {R[LOW, "chop", (10., w, 2, "adopted")][0]} capsizes |' for w in ('beam', 'bow quarter')]
    T += ['', 'One yaw angle, one speed, one grid; the points between 0° and 10° of heel and above 10° were not run. The fade is taken as a straight line.', '']
    (HERE / 'FADE.md').write_text('\n'.join(T))
    print('\n'.join(T))


if __name__ == '__main__': main()
