"""PEP motor shaken on its up-and-down and sideways modes: harmonic whole-hull model with the water that moves along. Reads speeds and motor-plate stiffness from the drive-line part, so run check_pep_line.py first."""
import time
from lib.common import *
from lib import driveline as DL
from lib.pep_hull import Hull, options
from lib.shaking import Shaker, FATIGUE

P = Part('24_pep_shaking')
D, L = pep()
q = json.loads((PARTS / '21_pep_line.json').read_text())['data']
op, V_M, rpm_max = q['operating'], q['top']['v'], q['top']['rpm']
rpm_t, T_t = next((v['rpm'], v['T']) for k, v in op.items() if k.startswith('turn'))
rpm_c, T_c = op['cruise 10 m/s']['rpm'], op['cruise 10 m/s']['T']
T_m = float(np.interp(V_M, *np.array(D['hydro']['resistance']).T))
C_ = D['components']
mm_, pm_ = C_['motor']['mass_kg'], C_['propeller']['mass_kg']
H = Hull(D, L, options(D))
sk = Shaker(H, D, (q['rocking']['kz_plate'], q['rocking']['kth_plate']), mm_, mm_ / 1000 * (3 * (C_['motor']['dia_mm'] / 2) ** 2 + C_['motor']['len_mm'] ** 2) / 12)


def at(rpm, Lw):
    """All loads in step: motor can to G6.3, shaft with propeller and coupling to G6.3 (all of it on the thrust web), thrust ripple of 5 % once per turn (one blade 10 to 15 % off, assumed)."""
    w = 2 * np.pi * rpm / 60
    Fm, Fs = .55 * mm_ * 6.3e-3 * w, (C_['shaft']['mass_kg'] + pm_ + C_['coupling']['mass_kg']) * 6.3e-3 * w
    Fr = .05 * float(np.interp(rpm, [rpm_t, rpm_c, rpm_max], [T_t, T_c, T_m]))
    sk.solve(rpm, Lw)
    an = {'motor can, up and down': sk.answer((0, 0, Fm)), 'motor can, sideways': sk.answer((0, Fm, 0)), 'shaft and propeller, up and down': sk.answer(F_web=(0, 0, Fs)), 'shaft and propeller, sideways': sk.answer(F_web=(0, Fs, 0)), 'thrust ripple': sk.answer(F_web=(Fr, 0, 0))}
    c = {k: float(np.linalg.norm(np.abs(v[2]))) for k, v in an.items()}
    g_ = {k: float(np.linalg.norm(np.abs(v[1][:3]))) * w * w / 9810 for k, v in an.items()}
    return dict(rpm=float(rpm), wet=float(Lw), coupling=sum(c.values()), parts=c, plate_g=sum(g_.values()), plate_parts=g_, loads=[Fm, Fs, Fr]), an


t0 = time.time()


def sweep(speeds, wets):
    """Worst point over speed and wetted length by coupling movement and by motor-plate acceleration, refined twice around it."""
    tab, best = [], {}

    def look(rpm, Lw):
        r, an = at(rpm, Lw); tab.append(r)
        for k in ('coupling', 'plate_g'):
            if k not in best or r[k] > best[k][0][k]:
                best[k] = (r, an)
    for rpm in speeds:
        for Lw in wets:
            look(rpm, Lw)
        print(f"{rpm:.0f} rpm: largest coupling {max(q['coupling'] for q in tab if q['rpm'] == rpm):.4f} mm, plate {max(q['plate_g'] for q in tab if q['rpm'] == rpm):.2f} g, {time.time() - t0:.0f} s", flush=True)
    for dr, dl in ((.03, 35.), (.012, 15.)):
        r0, l0 = best['plate_g'][0]['rpm'], best['plate_g'][0]['wet']
        for rpm in (r0 * (1 - dr), r0, r0 * (1 + dr)):
            for Lw in (l0 - dl, l0, l0 + dl):
                if min(speeds) <= rpm <= max(speeds) * 1.001:
                    look(rpm, max(Lw, 250.))
    out = {}
    for k, (r, an) in best.items():
        us = {n: sk.use(a[0]) for n, a in an.items()}
        f_ = lambda s: [sum(v[i] * (s if n.startswith('motor') else 1) for n, v in us.items()) for i in (0, 1)]
        out[k] = r | dict(use=us, G63=f_(1.), G25=f_(2.5 / 6.3))
        print('worst by', k, out[k], flush=True)
    return out, tab


WET = np.arange(300., 1601., 80.)
FM, RU = 'harmonic whole-hull shell FEA with entrained water and equipment, 3 % damping, all loads in step', 'accelerometer on the motor plate in the run-up'
SC = {}
for pre, wh, sp_ in (('motor shaking', 'at any speed up to the rpm limit', (rpm_t, 3300., 3700., rpm_c, 4220., rpm_max)),
                     ('motor shaking on its mode', 'with the mode sitting right on shaft rate, as if the mount were up to a third softer than calculated', (rpm_max, 4600., 4850., 5100., 5350.))):
    q, tab = sweep(sp_, WET)
    SC[pre] = dict(worst=q, table=tab)
    W, mx = max(q.values(), key=lambda r: max(r['G63'])), q['coupling']
    cs = f"{W['rpm']:.0f} rpm, bottom wet to {W['wet']:.0f} mm; motor can {W['loads'][0]:.1f} N, shaft {W['loads'][1]:.1f} N, thrust ripple {W['loads'][2]:.1f} N; motor plate {W['plate_g']:.1f} g"
    P.lim(f'{pre}: coupling', 'PEP', f'motor shaken by G6.3 unbalance, {wh}: movement across the jaw coupling stays inside what it takes all the time', FM, mx['coupling'], 'mm', '<= 0.15 mm (typical D30 jaw coupling; check the bought part)', .15 / mx['coupling'] - 1, RU, f"{mx['rpm']:.0f} rpm, wet to {mx['wet']:.0f} mm")
    for i, (tg, wt) in enumerate((('plywood fatigue', 'bottom, webs and beds do not crack'), ('glue lines', 'glue lines of webs and beds do not crack'))):
        P.fos(f'{pre}: {tg}', 'PEP', f'motor shaken by G6.3 unbalance, {wh}: {wt}', FM + '; 25 % of static strength' + (', tape not counted' if i else ''), 100 * W['G63'][i], FATIGUE / W['G63'][i], 2.0, '% of static strength', RU, cs)
        if W['G63'][i] * 2 > FATIGUE:
            P.fos(f'option: motor can balanced to G2.5, {pre}: {tg}', 'PEP', f'motor can balanced to G2.5, {wh}: {wt}', FM, 100 * W['G25'][i], FATIGUE / W['G25'][i], 2.0, '% of static strength', RU, cs)
P.d['data']['shaking'] = SC
P.note('Motor shaking: 3 % damping, the 5 % thrust ripple and the wetted length are assumptions. The motor plate accelerometer in the first run-up replaces them.')
P.save()
