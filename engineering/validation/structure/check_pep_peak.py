"""PEP inside parts at the short vertical peaks that the seakeeping track finds at the centre of gravity: 9 g downward, few-millisecond pulses. Closed form, scaled from part 21 where linear, plus one run of the hull shell."""
import json
import numpy as np
from lib.common import *
from lib.driveline import CAD
from lib import materials as M
from lib.pep_hull import Hull, options

P = Part('25_pep_peak')
D, L = pep()
S, C_, Y = D['structure'], D['components'], D['layout']
A = 9.                                                                         # g, above the 8.5 g of the seakeeping study
line = {c['id']: c for c in json.loads((PARTS / '21_pep_line.json').read_text())['checks']}


def amplify(f, t, z=.03):
    """Largest movement of a spring-mounted part of f Hz in a half-sine pulse of t s, against the slow case."""
    w = 2 * np.pi * f; dt = min(t, 1 / f) / 200; x = v = m = 0.
    for i in range(int((t + 2 / f) / dt)):
        v += dt * ((np.sin(np.pi * i * dt / t) if i * dt < t else 0.) - 2 * z * w * v - w * w * x); x += dt * v; m = max(m, abs(x) * w * w)
    return m


# peaks and answers of single modes in 15 runs of 30 s of the seakeeping model (bow quarter, 0.10 m chop, 6, 8 and 10 m/s): the hardest pulse is 9.0 g and 8 ms wide at half height. f [Hz]: (pressed down, thrown up) in g
PULSE = {46: (11.8, -10.7), 69: (14.0, -11.4), 82: (14.4, -10.7), 95: (14.4, -9.5), 150: (12.2, -5.5)}

# ---- hull shell under 9 g of everything it carries, held up by pressure on the wetted bottom: both sides, or one side only
K = max(amplify(q, .01) for q in range(20, 300, 5))                            # the most any half sine does to any mode
B_ = {}
for mesh, kw in (('16 mm', dict(h=16., hb=8.)), ('standard', {})):
    H = Hull(D, L, options(D), **kw); eq = H.equipment(); H.sh.assemble()
    wet = H.bay(0, D['structure']['frames'][-1]['x'] * 1000); c = H.sh.c
    for nm, el in (('both sides', wet), ('one side', wet[c[wet, 1] < 0])):
        f = H.sh.pressure(1e-3, el); q_ = D['mass_kg']['all_up'] * A * G / f.reshape(-1, 6)[:, 2].sum(); f *= q_
        u = H.solve_free(H.relief(f, eq)[0]); r, _ = H.evaluate(u); w_ = max(r, key=lambda n: r[n]['u'])
        pl = np.unique(H.q[np.array([n.startswith(('floor', 'engine', 'knee', 'stringer')) for n in H.names])[H.g]]); far = 0.          # core shear outside a 30 mm wide keel fillet
        for i, n in enumerate(H.names):
            if n.startswith('bottom'):
                m = np.where((H.g == i) & (abs(c[:, 1]) > 15 - 4) & ~np.isin(H.q, pl).any(1))[0]
                far = max([far, *H.lam[n].shear_util(H.Qs[m].mean(1), M.ROLLING)])
        B_[mesh, nm] = dict(far=float(far), kPa=float(q_), shear=float(H.clear_shear()[0]), plate=float(r[w_]['u']), where=w_, at=np.round(r[w_]['at']).tolist())
        print(mesh, nm, B_[mesh, nm], flush=True)
        if nm == 'both sides': U = u.reshape(-1, 6)
ref = U[H.near('side', (-1, 1e5), None, (250, 301)), 2].mean()
modes = {n: float(np.sqrt(A * 1000 * G / abs(U[i, 2].mean() - ref)) / 2 / np.pi) for n, _, _, i in eq if n.startswith(('payload', 'battery', 'power', 'motor'))}
tab = {f'{t * 1e3:.0f} ms': {n: float(amplify(q, t)) for n, q in modes.items()} for t in (.003, .005, .01)}
P.d['data'] = dict(modes=modes, amplification=tab, used=float(K), pulse={str(k): v for k, v in PULSE.items()}, bottom={f'{a}, {b}': v for (a, b), v in B_.items()})
print('modes', modes, '\namplification', tab, 'used', K)
N = A * K
WH, TS = 'closed form', 'accelerometer in the first run in chop'
note = f'{A:.0f} g x {K:.2f}, the most a half-sine pulse can do'
for nm, id_, tx in (('both sides', 'bottom', 'the bottom carries payload, packs, case and motor through a 9 g vertical peak'), ('one side', 'bottom, landing on one side', 'the bottom holds a 9 g vertical peak when only one side of the V lands')):
    v = max((B_[m, nm] for m in ('16 mm', 'standard')), key=lambda q: max(q['shear'], q['plate'])); w = max(v['shear'], v['plate']) * K
    P.fos(f'vertical peak 9 g: {id_}', 'PEP', tx, 'whole-hull shell FEA, the harder of two meshes, core shear away from the inside webs', w, 1 / w, 2.0, 'of strength', TS, f"even pressure of {v['kPa']:.1f} kPa x {K:.2f}; with the pulse of the seakeeping model itself (14.4 g) {9.01 * K / 14.4 / w:.2f}")

w = max(B_[m, 'both sides']['far'] for m in ('16 mm', 'standard')) * K
P.fos('option: keel fillet 30 mm wide between the payload bearers, vertical peak 9 g', 'PEP', 'the bottom ply outside a 30 mm wide keel fillet between the payload bearers holds a 9 g vertical peak', 'same runs, both sides landing, core shear more than 11 mm from the keel line', w, 1 / w, 2.0, 'of strength', TS, '14 g of thickened epoxy, x 410 to 570')

# ---- bearers: wood over the strap slots, glue lines
sb, cb = np.sin(L.BETA), np.cos(L.BETA)
items = {'payload': (C_['payload_block']['mass_kg'] + .15, Y['payload'][0]), 'packs': (2 * C_['battery']['mass_kg'], Y['battery'][0]), 'electronics case with 12 V battery': (C_['power_box']['mass_kg'], Y['power_box'])}
half = {'payload': C_['payload_block']['l_mm'] / 2, 'packs': C_['battery']['l_mm'] / 2, 'electronics case with 12 V battery': C_['power_box']['l_mm'] / 2}
wide = {'payload': C_['payload_block']['w_mm'], 'packs': C_['battery']['w_mm'], 'electronics case with 12 V battery': C_['power_box']['w_mm']}
SW, SH = S['straps']['slot_mm']
glue, strip = {}, {}
for nm, (m, (x, y, *_)) in items.items():
    be = [q for q in S['bearers'] if abs(q[0] - x) < half[nm] and q[2] > y - wide[nm] / 2 and q[1] < y + wide[nm] / 2]
    F = m * N * G / len(be)
    for xb, y0, y1, top in be:
        ln = (y1 - y0) / cb
        glue[nm] = max(glue.get(nm, 0), F * sb / (24 * ln) + 0.)               # the slope turns part of the load into shear along the glue line; the rest only presses
        lc = min(y1, y + wide[nm] / 2) - max(y0, y - wide[nm] / 2)
        for _, ys, zs, _, _, _, xs in S['straps']['loops']:
            if xb in xs and y0 < ys < y1:
                h = top - zs - SH / 2; strip[nm] = max(strip.get(nm, 0), F / lc * SW ** 2 / 8 / (12 * h * h / 6))
print('glue MPa', glue, 'strip MPa', strip)
k = max(glue, key=glue.get)
P.fos('vertical peak 9 g: bearer glue lines', 'PEP', 'glue lines of the bearers under payload, packs and electronics case hold a 9 g vertical peak', WH + ', shear along the sloping bottom on 24 mm of glue and fillet at 1.0 MPa', glue[k], 1 / glue[k], 3.0, 'MPa', TS, f'worst: {k}; {note}')
k = max(strip, key=strip.get)
P.fos('vertical peak 9 g: wood above the strap slots', 'PEP', 'the plywood above the strap slots carries payload, packs and electronics case through a 9 g vertical peak', WH + ', strip across the slot, ends free to turn', strip[k], .5 * .6 * 62 / strip[k], 2.0, 'MPa', TS, f'worst: {k}; {note}')

# ---- motor: plate and bolts scaled from the 7 g case, bed joints
for id_, src, cl in (('motor plate', 'motor plate: 7 g slam and jam torque', 'motor plate, 6 mm 6061, holds'), ('plate bolts in the beds', 'motor plate angles: M6 bolts in the engine beds', 'M6 bolts of the motor plate do not crush the engine beds in')):
    c = line[src]
    P.fos(f'vertical peak 9 g: {id_}', 'PEP', f'{cl} a 9 g vertical peak', 'scaled from the 7 g case with jam torque', c['value'] * N / 7, c['fos'] * 7 / N, 2.0, c['unit'], TS, note)
mm = next(q[1] for q in eq if q[0].startswith('motor')); W = mm * N * G
x0, x1 = H.o['floor'][1][0], H.o['floor'][2][0]; ln = x1 - x0
s_ = W / (2 * 24 * ln) + W * abs(Y['motor'][0] - 750) / (2 * 24 * ln ** 2 / 6)
P.fos('vertical peak 9 g: glue lines of the engine beds', 'PEP', 'glue lines between engine beds and bottom hold the motor through a 9 g vertical peak', WH + ', pull at the end of the bed at 0.5 MPa, fillets only', s_, .5 / s_, 3.0, 'MPa', TS, note)
c = line['coupling misalignment in a 7 g slam']; v = c['value'] * N / 7
P.lim('vertical peak 9 g: coupling', 'PEP', 'movement across the jaw coupling in a 9 g vertical peak stays inside what it takes for a moment', 'scaled from the 7 g case', v, 'mm', '<= 0.4 mm for a moment (typical jaw coupling; check the bought part)', .4 / v - 1, TS, note)

# ---- after the peak the parts bounce up into their straps: speed off the bearers from the answer of the mode, caught by two strap ends that only pull
EA = 900 / .05                                                                 # N, 5 % stretch at the rated 900 N (assumed, on the stiff side)
st = json.loads((PARTS / '21_pep_line.json').read_text())['data']['straps']
for nm_, m, fr in (('payload', C_['payload_block']['mass_kg'], modes['payload 1']), ('packs', 2 * C_['battery']['mass_kg'], modes['battery 1']), ('case', C_['power_box']['mass_kg'], modes['power_box'])):
    lp = [q for q in S['straps']['loops'] if q[0].startswith(nm_)]
    n_ = 1 if nm_ == 'payload' else len(lp); _, _, zs, x0, x1, top, xs = lp[0]
    e = max((v for k_, v in st.items() if k_.startswith(nm_)), key=lambda v: v['T'])
    si = np.sin(np.radians(e['angle'])); Lg = (top - zs) / si + (x1 - x0) / 2
    v_ = N * G / (2 * np.pi * fr); ks = 2 * n_ * EA / (Lg / 1000) * si ** 2     # m/s, N/m
    F = v_ * np.sqrt(ks * m); Ts = F / (2 * n_ * si) + 50                       # 50 N hand-tight
    print('rebound', nm_, dict(v=v_, F=F, strap=Ts, inverted=e['T'], bend=e['bend'] * Ts / e['T']))
    P.fos(f'vertical peak 9 g: rebound, strap, {nm_}', 'PEP', f'the strap catches the {nm_} when it bounces up after a 9 g vertical peak', WH + ', energy of the bounce into the strap, 5 % stretch at 900 N, 50 N hand-tight', Ts, 900 / Ts, 2.0, 'N', TS, note)
    P.fos(f'vertical peak 9 g: rebound, wood above the slot, {nm_}', 'PEP', f'the plywood above the strap slot holds when the {nm_} bounces up after a 9 g vertical peak', 'scaled from the inverted 3 g case', e['bend'] * Ts / e['T'], .5 * .6 * 62 / (e['bend'] * Ts / e['T']), 2.0, 'MPa', TS, note)
e = max((v for k_, v in st.items() if k_.startswith('payload')), key=lambda v: v['bend']); Tp = P.d['checks'][-6]['value']; assert P.d['checks'][-6]['id'].endswith('strap, payload')
gl, tg, _ = M.glass(203); Ew, h, nl = .5 * (M.VENEER['E1'] + M.VENEER['E2']), e['above'], 3        # three layers of 6 oz over the top edge and down both faces to the slot
bits = [(12., h, h / 2, Ew), (2 * nl * tg, h, h / 2, gl['E1']), (12., nl * tg, h + nl * tg / 2, gl['E1'])]
yc = sum(w * q * c * m for w, q, c, m in bits) / sum(w * q * m for w, q, c, m in bits); EI = sum(m * (w * q ** 3 / 12 + w * q * (c - yc) ** 2) for w, q, c, m in bits)
sw, sg = (max(yc, h - yc) * m * Tp * SW / 8 / EI for m in (Ew, gl['E1'])); sg *= max(yc, h + nl * tg - yc) / max(yc, h - yc)
P.fos('option: three layers of 6 oz tape over the payload bearers above the strap slots, vertical peak 9 g', 'PEP', 'the plywood above the payload strap slots, wrapped in three layers of 6 oz tape, holds the bounce after a 9 g vertical peak', WH + ', layered section', sw, min(.5 * .6 * 62 / sw, min(gl['ft'], gl['fc']) / sg), 2.0, 'MPa', TS, '60 mm long patches, over the top edge and down both faces to the slot, 7 g for all four')
P.note(f"Vertical peaks: no credit is taken for a short pulse. The parts sit on the bottom at {min(modes.values()):.0f} to {max(modes.values()):.0f} Hz and the peaks of the seakeeping model are 8 to 10 ms wide at half height at 10 m/s, so the parts feel more than the peak: 14.4 g for its hardest pulse of 9.0 g. {N:.1f} g ({K:.2f} x 9 g, the most any half-sine pulse can do) is used everywhere. The floor of the bought electronics case under the 12 V battery is not checked: put foam under the battery.")
P.save()
