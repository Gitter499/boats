"""PEP drive line and steering: shaft strength, whirl, torsion, strut, motor plate, rudder stock and bracket, retention of loose masses."""
import copy
import numpy as np
import cadquery as cq
from lib.common import *
from lib import loads as Lo, materials as M, driveline as DL
from lib.ccx import Deck, step_mesh, tri_load, tri_geom, mises
from lib.pep_hull import Hull, options
from navarch.drivetrain import prop_operating_point as pop

P = Part('20_pep_drive')
D, L = pep()
C_, Y, pr = D['components'], D['layout'], D['propulsion']['prop']
geo = DL.geometry(D)
m = D['mass_kg']['all_up']
R_ = lambda v: float(np.interp(v, *np.array(D['hydro']['resistance']).T))
op = {}
for k, T, v in (('turn 5 m/s', R_(5) * 1.2, 5.), ('cruise 10 m/s', R_(10), 10.), ('top 12 m/s', R_(12), 12.), ('full thrust at 5 m/s', D['propulsion']['thrust_max_n'], 5.)):
    q = pop(T, v, pr['d_mm'] / 1000, pr['p_d'], pr['ear'], pr['z'], Lo.RHO)
    op[k] = dict(T=T, rpm=q['rpm'], Q=q['torque'], P=q['p_shaft'])
P.d['data']['operating'] = op
for k, q in op.items():
    print(f"{k:22s} T {q['T']:5.0f} N  {q['rpm']:5.0f} rpm  Q {q['Q']:.2f} N m  P {q['P']:.0f} W")
rpm_c, rpm_t, rpm_max = op['cruise 10 m/s']['rpm'], op['turn 5 m/s']['rpm'], op['top 12 m/s']['rpm']
Qmax = max(q['Q'] for q in op.values())
d = C_['shaft']['dia_mm']

# ---- shaft strength
Wt = np.pi * d ** 3 / 16
Tmax = D['propulsion']['thrust_max_n']
J_m = .55 * (C_['motor']['dia_mm'] / 2 * .8) ** 2 * 1e-3 * C_['motor']['mass_kg']                      # outrunner: 55 % of the mass spins at 0.8 R [tonne mm2]
J_p = lambda mass, water: mass * 1e-3 * (.45 * pr['d_mm'] / 2) ** 2 + water                            # tonne mm2
Jwater = 1.01e-9 * pr['d_mm'] ** 5 * (.00477 * pr['ear'] * pr['p_d'] - .00093)                                # entrained water, 3 blades (MacPherson, Puleo, Packard 2007) [tonne mm2]
fside = .15 * Tmax
Mb = fside * (geo['strut'])                                                    # propeller side force on the overhang
span = geo['s_hull'] - geo['strut']                                            # bare span in the oblique flow under the hull


def cross(v, rpm, dd):
    """Load on the bare span [N/mm], its bending moment [N mm] and the shedding frequency [Hz], flow at shaft angle plus 3 deg trim."""
    vn = v * np.sin(geo['t'] + np.radians(3))
    spin = np.pi * dd / 1000 * rpm / 60 / vn
    w = .5 * Lo.RHO * vn ** 2 * dd / 1000 * np.hypot(1.2, min(np.pi * spin, 3.)) / 1000                 # drag 1.2; spin lift half the ideal 2 pi x spin ratio
    return w, w * span ** 2 / 8, .2 * vn / (dd / 1000)


w_, Mc, fsh = cross(12., rpm_max, d)
fat = lambda mt, dd, mo: 1 / ((2.0 * 32 * mo / np.pi / dd ** 3) / mt['fat'] + np.sqrt(3) * (16 * Qmax * 1e3 / np.pi / dd ** 3) / mt['fy'])
KE = lambda dd, mt: 2 * np.pi * rpm_c / 60 * np.sqrt(mt['E'] / 2.6 * np.pi * dd ** 4 / 32 / geo['shaft_end'] * J_m) / 1e3     # N m, rotor stopped by a jammed propeller
rows = []
for dd, mt, nm in ((d, M.SS174, '17-4PH'), (d, M.SS316, '316'), (12., M.SS174, '17-4PH'), (12., M.SS316, '316')):
    W = np.pi * dd ** 3 / 16
    ty = .577 * mt['fy']
    tau = Qmax * 1e3 / W
    vm = np.sqrt((Tmax / (np.pi * dd ** 2 / 4) + 2 * Mb / W * .5) ** 2 + 3 * tau ** 2)
    rows.append(dict(d=dd, mat=nm, vm=vm, fos=mt['fy'] / vm, fat=fat(mt, dd, Mb), jam=KE(dd, mt), yield_T=ty * W / 1e3, jam_fos=ty * W / 1e3 / KE(dd, mt)))
    print({k: (round(float(v), 2) if k != 'mat' else v) for k, v in rows[-1].items()})
P.d['data']['shaft'] = rows
r0 = rows[0]
P.fos('shaft strength, full thrust', 'PEP', f'{d} mm 17-4PH shaft carries torque, thrust and propeller side load', 'closed form, von Mises', r0['vm'], r0['fos'], 2.0, test='static torque test to 2x')
P.fos('shaft fatigue at the strut', 'PEP', 'endless life in rotating bending with Kt 2', 'Soderberg line', 2 * 32 * Mb / np.pi / d ** 3, r0['fat'], 2.0, test='2 h run, dye-penetrant inspection')
P.fos('option: plain 316 rod instead, fatigue at the strut', 'PEP', 'a 316 rod from the hardware shop would do', 'Soderberg line', 2 * 32 * Mb / np.pi / d ** 3, rows[1]['fat'], 2.0, test='order 17-4PH with a mill certificate')
P.fos('propeller jam without a shear pin', 'PEP', 'shaft survives a jammed propeller at cruise rpm', 'rotor energy into shaft twist, no fuse', r0['jam'], r0['jam_fos'], 2.0, 'N m', 'bench stall with shear pin fitted', f"rotor energy would twist the shaft to {r0['jam']:.0f} N m; it yields at {r0['yield_T']:.0f} N m")
pin_d = 3.0                                                                    # stock brass pin through hub and shaft, double shear, 200 to 260 MPa
pin_lo, pin_hi = (tt * np.pi / 4 * pin_d ** 2 * d / 1e3 for tt in (200., 260.))
P.fos('recommended: 3 mm brass shear pin does not break in service', 'PEP', 'pin carries the largest running torque', 'double shear at 200 MPa', Qmax, pin_lo / Qmax, 2.0, 'N m', 'break three pins on the bench', f'breaks between {pin_lo:.0f} and {pin_hi:.0f} N m')
neck = 1 - 16 / (3 * np.pi) * pin_d / d * 1.0                                   # polar modulus left beside a cross hole, thin-hole estimate
P.fos('recommended: shaft outlasts the shear pin', 'PEP', 'shaft with its cross hole stays elastic when the pin breaks', 'closed form, section reduced by the 3 mm hole', pin_hi, r0['yield_T'] * neck / pin_hi, 2.0, 'N m', 'break three pins on the bench', f'{100 * neck:.0f} % of the section left at the hole')
q3 = 10.8e-6 * 40 * geo['shaft_end']
P.lim('shaft growth when warm', 'PEP', 'coupling takes up the heat growth of the shaft', '40 K, 10.8e-6 per K', q3, 'mm', '<= 1 mm axial float in the coupling', 1 / q3 - 1, 'leave a 1 mm gap at the spider')

# ---- hull stiffness under the strut and at the hull exit, from the shell model
bare = geo['tube'][0] > .5 * geo['s_hull']
stub = max(geo['s_hull'] - geo['tube'][0], 0.) if bare else 0.
comp, use, bump_ = {}, {}, {}
for tag, kw in (('floor', {}), ('plain', dict(floor=None))):
    H = Hull(D, L, options(D, **kw))
    comp[tag], use[tag] = DL.hull_compliance(H, D, L)
    print(tag, {'/'.join(k): round(1 / v) for k, v in comp[tag].items()}, 'N/mm')
    for kind in ('V', 'centre'):
        bump_[tag, kind] = DL.bump(H, D, L, kind, 2 * m * G)
P.d['data']['hull_stiffness'] = {t: {'/'.join(k): 1 / v for k, v in c.items()} for t, c in comp.items()}

# ---- whirl
CE = ('centre', 45., 10., M.SS316)
pm_ = C_['propeller']['mass_kg']                                              # milled 6061
PM316 = pm_ * 7.9 / 2.7                                                        # the same blade printed in 316L
cases = [(f'as drawn: bare {d} mm, {1000 * pm_:.0f} g 6061 propeller', 'floor', ('V',), {}, pm_), ('3/8 in (9.525 mm) shaft', 'floor', ('V',), dict(d=9.525), pm_),
         ('12 mm shaft', 'floor', ('V',), dict(d=12.), pm_), (f'{1000 * PM316:.0f} g printed 316L propeller', 'floor', ('V',), {}, PM316),
         ('no strut floor', 'plain', ('V',), {}, pm_), ('centre strut 45 x 10 mm in 316', 'floor', CE, {}, pm_)]


def shaft_model(tag, strut, kw, pm, pl, hs=1., water=1., kb=5e4, ov=None, **k2):
    c = {k: v / hs for k, v in comp[tag].items()}
    DD = DL.layout(D, ov)
    ky, kz, sm, Ln = DL.strut_stiffness(DD, L.BETA, c, *strut)
    return DL.model(DD, c, ky if pl == 'y' else kz, plane=pl, strut_m=sm, prop_m=pm + .08 * water, prop_I=(J_p(pm, Jwater * water), .6 * J_p(pm, 0) + .3 * Jwater * water),
                    kb=kb, **{**dict(d=float(d), bare=bare, stub=stub), **kw, **k2})


W_ = []
for nm, tag, strut, kw, pm in cases:
    for pl in ('y', 'z'):
        f, U = DL.lateral(shaft_model(tag, strut, kw, pm, pl), 5)
        W_.append(dict(case=nm, plane=pl, f=f, crit=f[0] * 60))
    print(f'{nm:48s} sideways', np.round(W_[-2]['f'][:4]), ' vertical', np.round(W_[-1]['f'][:4]))
P.d['data']['whirl'] = [{**w, 'f': w['f'].tolist()} for w in W_]


def clear(f, order, rpm):
    return float(min(abs(np.asarray(f) / (order * rpm / 60) - 1)))


WH = {}
for i, (nm, *_) in enumerate(cases):
    fs = np.concatenate([w['f'] for w in W_ if w['case'] == nm])
    f1, gap = fs.min(), clear(fs, pr['z'], rpm_c)
    WH[nm] = dict(first_rpm=f1 * 60, gap=gap, turn=clear(fs, pr['z'], rpm_t), top=clear(fs, pr['z'], rpm_max))
    tag = 'as drawn' if i == 0 else 'option: ' + nm
    P.lim(f'first whirl, {tag}', 'PEP', 'shaft line never runs at or above its first critical speed', 'coupled beam FEA: shaft, bushes, strut, hull, water', f1 * 60, 'rpm', f'>= 1.2 x {rpm_max:.0f} rpm', f1 * 60 / (1.2 * rpm_max) - 1, 'run-up with accelerometer on the thrust block', nm)
    P.lim(f'blade-rate resonance at cruise, {tag}', 'PEP', 'no bending mode near blade rate at 10 m/s', 'coupled beam FEA', 100 * gap, '% gap', '>= 20 % from blade rate', gap / .2 - 1, 'run-up with accelerometer', f'{nm}, blade rate {pr["z"] * rpm_c / 60:.0f} Hz')
P.d['data']['whirl_summary'] = WH
sens = []
nm0, tag0, st0, kw0, pm0 = cases[0]
for nm, q in (('bushes 5x softer', dict(kb=1e4)), ('bushes 4x stiffer', dict(kb=2e5)), ('hull 30 % softer', dict(hs=.7)), ('hull 40 % stiffer', dict(hs=1.4)), ('water inertia +50 %', dict(water=1.5)), ('water inertia -50 %', dict(water=.5)),
             ('propeller 30 g heavier', dict(pm=pm0 + .03)), ('propeller 20 g lighter', dict(pm=pm0 - .02))):
    fs = np.concatenate([DL.lateral(shaft_model(tag0, st0, kw0, q.get('pm', pm0), pl, **{k: v for k, v in q.items() if k != 'pm'}), 5)[0] for pl in 'yz'])
    sens.append(dict(case=nm, first_rpm=fs.min() * 60, gap=clear(fs, pr['z'], rpm_c)))
    print('   ', nm, f"first {fs.min() * 60:.0f} rpm, blade-rate gap {100 * sens[-1]['gap']:.0f} %")
P.d['data']['whirl_sensitivity'] = sens
w0 = min(sens, key=lambda q: q['gap'])
P.lim('blade-rate gap with the worst single input error', 'PEP', 'the gap survives errors in the inputs', 'coupled beam FEA, inputs varied one at a time', 100 * w0['gap'], '% gap', '>= 20 % from blade rate', w0['gap'] / .2 - 1, 'run-up with accelerometer', w0['case'])
# blade rate in turns and at 12 m/s meets or nears bending modes: forced answer there
def shaken(dd, pm, ov=None):
    """Blade-rate shaking in each condition: list of dicts with bending stress amplitude in the shaft [MPa]."""
    out = []
    for cond, T_, rpm in (('turns', op['turn 5 m/s']['T'], rpm_t), ('cruise', op['cruise 10 m/s']['T'], rpm_c), ('12 m/s', op['top 12 m/s']['T'], rpm_max)):
        for pl in ('y', 'z'):
            b = shaft_model('floor', ('V',), dict(d=dd), pm, pl, ov=ov)
            f = DL.lateral(b, 5)[0]
            fx = pr['z'] * rpm / 60
            near = f[np.argmin(abs(f / fx - 1))]
            on = abs(near / fx - 1) < .2                                        # sit on the mode when it is within 20 %
            fx = near if on else fx
            mo, mv = DL.harmonic(b, b.N[0.], .05 * T_, fx)
            out.append(dict(cond=cond, plane=pl, f=fx, M=mo, s=32 * mo / np.pi / dd ** 3, move=mv, on_mode=bool(on)))
    return out


def midspan(dd, first_rpm, ov=None, bow=.2):
    sp_ = geo['s_hull'] - (ov or geo['strut'])
    w, _, _ = cross(12., rpm_max, dd)
    a_ = 1 / (1 - (rpm_max / first_rpm) ** 2)                                   # a bow grows towards the first critical speed
    mu = (M.SS174['rho'] + 1.01e-9) * np.pi / 4 * dd ** 2 * bow * (2 * np.pi * rpm_max / 60) ** 2 * sp_ ** 2 / 8 * a_
    return w, w * sp_ ** 2 / 8, mu


VAR = []
for nm, dd, pm, ov, bow in [('6061', float(d), pm_, None, .2), ('6061', 9.525, pm_, None, .2), ('6061', 9.525, pm_, 36., .1), ('6061', 11., pm_, None, .2), ('6061', 12., pm_, None, .2)] + \
        [('316L', dd, PM316, ov, .2) for ov in (None, 36., 30.) for dd in (9.525, 10., 11., 12., 13., 14.)]:
    fs = np.concatenate([DL.lateral(shaft_model('floor', ('V',), dict(d=dd), pm, pl, ov=ov), 5)[0] for pl in 'yz'])
    f1r = fs.min() * 60
    sh_ = shaken(dd, pm, ov)
    Mb_ = fside * (ov or geo['strut'])
    q = dict(prop=nm, d=dd, bow=bow, overhang=ov or geo['strut'], first_rpm=f1r, gap=clear(fs, pr['z'], rpm_c), top=clear(fs, pr['z'], rpm_max), turn=clear(fs, pr['z'], rpm_t), strut=fat(M.SS174, dd, Mb_),
             mid=fat(M.SS174, dd, sum(midspan(dd, f1r, ov, bow)[1:])))
    for cond, k in (('turns', 'shake_turn'), ('12 m/s', 'shake_top')):
        q[k] = fat(M.SS174, dd, max(r['M'] for r in sh_ if r['cond'] == cond) + Mb_)
    q['ok'] = bool(q['first_rpm'] >= 1.2 * rpm_max and q['gap'] >= .2 and min(q['strut'], q['mid'], q['shake_turn']) >= 2)
    VAR.append(q)
    print('   ', {k: (round(float(v), 2) if not isinstance(v, (str, bool)) else v) for k, v in q.items()})
P.d['data']['variants'] = VAR
fr_ = shaken(float(d), pm0)
P.d['data']['forced'] = fr_
for cond in ('turns', '12 m/s'):
    gp = WH[nm0]['turn' if cond == 'turns' else 'top']
    P.lim(f'blade-rate resonance, {cond}', 'PEP', f'no bending mode near blade rate, {cond}', 'coupled beam FEA', 100 * gp, '% gap', '>= 20 % from blade rate', gp / .2 - 1, 'run-up with accelerometer', 'see the forced-response check for what it costs')
    q = max((r for r in fr_ if r['cond'] == cond), key=lambda r: r['s'])
    s_ = q['s'] + 32 * Mb / np.pi / d ** 3
    P.fos(f'shaft shaken on that mode, {cond}', 'PEP', 'blade-rate shaking at resonance does not crack the shaft', 'harmonic beam FEA, 5 % of thrust as side force, 3 % damping, Kt 2, plus the steady side load', 2 * s_, fat(M.SS174, d, s_ * np.pi * d ** 3 / 32), 2.0,
          test='run-up with accelerometer', case=f"{q['f']:.0f} Hz, {q['move']:.2f} mm at the propeller")
w_, Mc, Mu = midspan(d, WH[nm0]['first_rpm'])
P.d['data']['bare_span'] = dict(span=span, load=w_ * span, M_cross=Mc, M_bow=Mu)
P.fos('bare shaft at mid-span, 12 m/s', 'PEP', 'spin lift, drag and a 0.2 mm bow do not fatigue the bare span', 'closed form, simply supported span, Kt 2', 2 * 32 * (Mc + Mu) / np.pi / d ** 3, fat(M.SS174, d, Mc + Mu), 2.0, test='run-out below 0.2 mm on V-blocks', case=f'{span:.0f} mm span, {w_ * span:.0f} N cross-flow load')
q = next(v for v in VAR if v['d'] == 9.525 and v['prop'] == '6061')
P.fos('option: 3/8 in shaft at mid-span, 12 m/s', 'PEP', '3/8 in 17-4PH rod takes the cross-flow load', 'closed form, Kt 2', 9.525, q['mid'], 2.0, 'mm', test='run-out below 0.2 mm on V-blocks')
P.fos('option: 3/8 in shaft shaken in turns', 'PEP', '3/8 in 17-4PH rod takes blade-rate resonance in turns', 'harmonic beam FEA', 9.525, q['shake_turn'], 2.0, 'mm', test='run-up with accelerometer')
q = next(v for v in VAR if v['d'] == 9.525 and v['prop'] == '6061' and v['bow'] == .1)
P.fos('option: 3/8 in shaft, 36 mm overhang, 0.1 mm run-out', 'PEP', 'the cheaper rod passes with a shorter overhang and a straighter shaft', 'lowest of strut, mid-span at 12 m/s and turn shaking', 9.525, min(q['mid'], q['shake_turn'], q['strut']), 2.0, 'mm', test='run-out below 0.1 mm on V-blocks', case=f"blade-rate gap {100 * q['gap']:.0f} %, first mode {q['first_rpm']:.0f} rpm")
f1 = WH[nm0]['first_rpm'] / 60
P.lim('vortex shedding on the bare shaft', 'PEP', 'shedding stays below the first bending mode', 'Strouhal 0.2 on the flow across the shaft', fsh, 'Hz', f'<= {.8 * f1:.0f} Hz (0.8 of the first mode)', .8 * f1 / fsh - 1, 'run-up with accelerometer', '12 m/s, 13 deg to the flow')
Pe = np.pi ** 2 * M.SS174['E'] * np.pi * d ** 4 / 64 / span ** 2
P.fos('bare shaft buckling at full thrust', 'PEP', 'the thrust does not buckle the shaft', 'Euler, pinned ends', Tmax, Pe / Tmax, 3.0, 'N')

# ---- torsion
tor = []
for nm, dd, mt, kc, pm in (('as drawn, jaw coupling', d, M.SS174, 6e5, .12), ('12 mm shaft, jaw coupling', 12, M.SS174, 6e5, .12), ('as drawn with a soft spider, 90 N m/rad', d, M.SS174, 9e4, .12)):
    f, K, Mm, ks = DL.torsion(D, dd, mt, J_m, J_p(pm, Jwater), kc)
    f1 = f[1]
    # blade-rate torque ripple of 15 % at resonance, shared by the modal shapes
    w2, V = np.linalg.eig(np.linalg.solve(Mm, K)); i = np.argsort(w2.real)[1]
    v = V[:, i].real; v /= np.sqrt(v @ Mm @ v)
    rc = f1 * 60 / pr['z']
    Qr = .15 * float(np.interp(rc, [rpm_t, rpm_c], [op['turn 5 m/s']['Q'], op['cruise 10 m/s']['Q']])) * 1e3
    w_t = 2 * np.pi * rc / 60
    zeta = max(.03, 2 * Qr / .15 / w_t * v[2] ** 2 / (2 * np.sqrt(w2.real[i])))           # propeller damping dQ/dw = 2Q/w, floor 3 %
    amp_ = v[2] * Qr / (2 * zeta * w2.real[i])
    Tdyn = abs(ks * amp_ * (v[2] - v[1])) / 1e3
    tor.append(dict(case=nm, f=float(f1), rpm_blade=float(rc), rpm_shaft=float(f1 * 60), Tdyn=float(Tdyn), zeta=float(zeta)))
    print(tor[-1])
P.d['data']['torsion'] = tor
for t, tag in ((tor[0], 'as drawn'), (tor[2], 'recommended soft spider')):
    gap = min(abs(t['f'] / (rpm_c / 60) - 1), abs(t['f'] / (pr['z'] * rpm_c / 60) - 1))
    P.lim(f'torsional resonance at cruise, {tag}', 'PEP', 'first torsional mode clear of shaft and blade rate at 10 m/s', 'three-inertia chain', 100 * gap, '% gap', '>= 20 %', gap / .2 - 1, 'phase-current ripple log during run-up', f"mode {t['f']:.0f} Hz")
    g2 = abs(t['rpm_blade'] / rpm_t - 1)
    P.lim(f'torsional resonance in turns, {tag}', 'PEP', 'blade rate does not sit on the torsional mode at turning speed', 'three-inertia chain', 100 * g2, '% gap', '>= 20 %', g2 / .2 - 1, 'phase-current ripple log during run-up',
          f"blade rate meets the mode at {t['rpm_blade']:.0f} rpm, turns run at {rpm_t:.0f}; {t['Tdyn']:.1f} N m vibratory torque if held there")

# ---- strut
sc = C_['strut']
c, t_ = sc['chord_mm'], sc['thick_mm']
yl, zl, Lg = DL.v_legs(D, L.BETA)
sn, cs = np.sin(np.radians(sc['cant_deg'])), np.cos(np.radians(sc['cant_deg']))
q = .5 * Lo.RHO * 12 ** 2 * 1e-6
A_, Zx = .68 * c * t_, .0776 * c * t_ ** 2                                     # foil section, bending about the chord
Fs = 2 * q * c * Lg * .9
s = (fside + Fs / 2) / (2 * sn) / A_ + q * c * .9 * Lg ** 2 / 8 / Zx
P.fos('strut in a 12 m/s side-slip', 'PEP', 'V-strut legs do not yield (6061)', 'closed form, 0.9 lift coefficient on both legs plus propeller side force', s, M.AL['fy'] / s, 2.0, test='side pull on the strut barrel to 2x', case=f'{Fs:.0f} N on the legs, {fside:.0f} N at the shaft')
Fg = 2 * m * G                                                                 # boat set down at 2 g on its running gear, a quarter of the load sideways
Nl = Fg / 2 / cs + .25 * Fg / (2 * sn)
s = Nl / A_ + Nl * 2 / Zx                                                      # 2 mm eccentricity
P.fos('trailer bump on the strut legs', 'PEP', 'boat dropped at 2 g on the strut with a quarter of the load sideways', 'closed form', s, M.AL['fy'] / s, 2.0, test='cradle design keeps the strut clear', case=f'{Fg:.0f} N, {Nl:.0f} N a leg')
P.fos('trailer bump on the hull at the strut', 'PEP', 'bottom and strut floor survive the same bump', 'whole-hull shell FEA', Fg, 1 / bump_['floor', 'V'], 2.0, 'N', 'load the strut barrel to 2x with the hull held', 'leg slots not meshed; skin glued under the transom doubler left out')
P.fos('option: the same bump without the strut floor', 'PEP', 'the 4 mm bottom alone would do', 'whole-hull shell FEA', Fg, 1 / bump_['plain', 'V'], 2.0, 'N')
P.fos('option: the same bump with a centre strut', 'PEP', 'a single strut loads the hull no worse', 'whole-hull shell FEA', Fg, 1 / bump_['floor', 'centre'], 2.0, 'N')
pb = Nl / (2 * 5 * D['structure'].get('strut_floor', {}).get('thick_mm', 12))
P.fos('strut legs, two M5 each through the floor', 'PEP', 'plywood does not crush at the bolts', 'bolt bearing against 15 MPa', pb, 15 / pb, 2.0, test='load the strut barrel to 2x', case='mean of 29 MPa along and 4 MPa across the grain, rounded down')
pd_ = Nl * cs / (62 * 34)
P.fos('option: strut pads glued inside, no bolts', 'PEP', 'glue line alone holds the pads down in the bump', 'upward pull over the pad, 0.5 MPa peel-limited plywood', pd_, .5 / pd_, 3.0, test='load the strut barrel to 2x')

# ---- rudder
r = D['propulsion']['rudder']
rx, ry, rz = Y['rudder']
rud = []
for v in (10., 12.):
    F, cl = Lo.rudder_force(r, v)
    arm = (rz + 25) - (rz - r['span_mm'] / 2)                                   # bracket lower face to blade mid-span
    for ds, mt, nm, bl in ((r['stock_mm'], M.SS174, '17-4PH', 1.), (r['stock_mm'], M.SS316, '316', 1.), (9.5, M.SS316, '316', 1.), (r['stock_mm'], {**M.SS174, 'fy': 620.}, '17-4PH at 620 MPa', 1.), (r['stock_mm'], {**M.SS174, 'fy': 1000.}, '17-4PH H1025', 1.), (r['stock_mm'], {**M.SS174, 'fy': 620.}, '17-4PH at 620 MPa, bush lowered 20 mm', None)):
        a = arm if bl else arm - 20
        Tq = F * (.35 - r['balance']) * r['chord_mm']
        s = np.sqrt((32 * F * a / np.pi / ds ** 3) ** 2 + 3 * (16 * Tq / np.pi / ds ** 3) ** 2)
        rud.append(dict(v=v, F=F, d=ds, mat=nm, s=s, fos=mt['fy'] / s, torque=Tq / 1000))
        print({k: (round(float(q), 2) if not isinstance(q, str) else q) for k, q in rud[-1].items()})
P.d['data']['rudder'] = rud
g_ = lambda v, i: [x for x in rud if x['v'] == v][i]
for v in (10., 12.):
    P.fos(f'rudder stock, hard over at {v:.0f} m/s', 'PEP', f"{r['stock_mm']} mm 17-4PH stock does not bend", 'closed form, yield 620 MPa (heat condition not stated on the drawing)', g_(v, 3)['s'], g_(v, 3)['fos'], 2.0, test='side pull at blade mid-span to 2x', case=f"{g_(v, 3)['F']:.0f} N at blade mid-span")
    P.fos(f'recommended: stock in condition H1025, {v:.0f} m/s', 'PEP', 'the same stock at 1000 MPa yield', 'closed form', g_(v, 4)['s'], g_(v, 4)['fos'], 2.0, test='mill certificate, then side pull to 2x')
P.fos('option: lower rudder bush dropped 20 mm, 620 MPa, 12 m/s', 'PEP', 'shorter lever', 'closed form', g_(12., 5)['s'], g_(12., 5)['fos'], 2.0)
# blade below the end of the stock, which reaches 30 mm into it
z_free = r['span_mm'] - 30
for v in (10., 12.):
    Mz = Lo.rudder_force(r, v)[0] / r['span_mm'] * z_free ** 2 / 2
    s = Mz / (.0776 * r['chord_mm'] * r['thick_mm'] ** 2)
    P.fos(f'rudder blade below the stock, 6061, {v:.0f} m/s', 'PEP', 'blade does not bend where the stock ends', 'closed form, even load over the span', s, M.AL['fy'] / s, 2.0, test='side pull at blade mid-span to 2x', case=f'{s:.0f} MPa; 316 (205 MPa) gives {205 / s:.2f}, 17-4PH {620 / s:.1f}')
P.fos('option: 12 mm 316 rudder stock, 12 m/s', 'PEP', '316 would do', 'closed form', g_(12., 1)['s'], g_(12., 1)['fos'], 2.0)
P.fos('rudder rod on the BOM, 3/8 in 316, 10 m/s', 'PEP', 'the rod on the parts list would do', 'closed form', g_(10., 2)['s'], g_(10., 2)['fos'], 2.0, test='order 17-4PH with a mill certificate')
P.lim('rudder servo torque at 12 m/s', 'PEP', 'steering servo can hold the rudder at 12 m/s', 'centre of pressure at 35 % chord when stalled', g_(12., 0)['torque'], 'N m', '<= 60 % of the 3.4 N m (35 kg cm) servo on the BOM', .6 * 3.43 / g_(12., 0)['torque'] - 1, 'spring-scale test at the tiller')

# FEA of blade and stock (one body, 316), root held in the bracket
from util import foil
blade = cq.Workplane('XY', origin=(r['chord_mm'] * r['balance'], 0, 0)).polyline([(-q[0], q[1]) for q in foil(r['chord_mm'], r['thick_mm'])]).close().extrude(-r['span_mm'])
stock = cq.Workplane('XY', origin=(0, 0, -30)).circle(r['stock_mm'] / 2).extrude(30 + 25 + 30)
st = RAW / 'rudder.step'
cq.exporters.export(blade.union(stock), str(st))
x, c10, tri = step_mesh(st, 6., 'rudder', refine=[(0, 0, 12, 14, 1.6)])
F, _ = Lo.rudder_force(r, 10.)
ce, n, A = tri_geom(x, tri)
s_ = (ce[:, 2] < -1) & (n[:, 1] < -.5)
tr = np.zeros((len(tri), 3))
xc = (r['chord_mm'] * r['balance'] - ce[:, 0]) / r['chord_mm']
w = np.maximum(1 - xc, .0) ** .7
tr[s_, 1] = w[s_] / (w[s_] * A[s_]).sum() * F
dk = Deck('rudder').nodes(x)
dk.elements(c10, 'C3D10', 'E')
dk.iso('SS', M.SS316['E'], M.SS316['nu']).add('*SOLID SECTION, ELSET=E, MATERIAL=SS')
fx = np.where(x[:, 2] > 25 - 1e-6)[0]
dk.nset('FIX', fx)
dk.add('*BOUNDARY\nFIX,1,3\n*STEP\n*STATIC\n*CLOAD\n' + dk.forces(tri_load(x, tri, tr)) + '*NODE FILE\nU\n*EL FILE\nS\n*END STEP').run()
X, res = dk.frd()
vm = mises(res['STRESS'][0])
z_ = X[:, 2]
near = (np.abs(z_ - 14) < 2.5)
bend = 32 * F * (14 + r['span_mm'] / 2) / np.pi / r['stock_mm'] ** 3
P.verify('Rudder stock bending 11 mm below the bracket: ccx C3D10 against beam theory', 'Mc/I', np.nanmax(np.abs(res['STRESS'][0][near, 2])), bend, 12)
P.d['data']['rudder_fea'] = dict(tip=float(np.nanmax(np.abs(res['DISP'][0][:, 1]))), vm=float(np.nanmax(vm[z_ < 22])))
P.d['data']['rudder_root_fea'] = float(np.nanmax(vm[z_ < 2]))
rud_plot = (X, tri, vm, res['DISP'][0])

# bracket bolts on the transom: four M6 on a 30 x 50 mm pattern
F, _ = Lo.rudder_force(r, 12.)
yaw = F * abs(rx)
roll = F * (rz + 60 - (rz - r['span_mm'] / 2))
Tb = yaw / (2 * 30)
Vb = np.hypot(F / 4, roll / (4 * np.hypot(15, 25)))
sb = np.sqrt((Tb / 20.1) ** 2 + 3 * (Vb / 20.1) ** 2)
P.fos('rudder bracket bolts, 12 m/s', 'PEP', 'four M6 A2-70 bolts hold the bracket', 'bolt group, closed form', sb, 450 / sb, 3.0, test='side pull on the rudder to 2x', case=f'{Tb:.0f} N tension and {Vb:.0f} N shear per bolt')
wash = Tb / (np.pi / 4 * (18 ** 2 - 6.5 ** 2))
P.fos('transom crushing under 18 mm washers', 'PEP', 'plywood does not crush under the washers', 'bearing pressure against 4 MPa', wash, 4.0 / wash, 3.0, test='side pull on the rudder to 2x', case='4 MPa across the grain (0.8 of a typical okoume plywood value, assumed)')
plate_a = 70 * 46
P.fos('recommended: 70 x 90 x 3 mm backing plate inside', 'PEP', 'plywood does not crush under a backing plate', 'pressure over half the plate', 2 * Tb / (70 * 45), 4.0 / (2 * Tb / (70 * 45)), 3.0, test='side pull on the rudder to 2x')
vol = (abs(rx) + 14) * 46 * 70 * 1e-9
P.d['data']['bracket_mass'] = dict(solid_al=vol * 2700, listed=C_['rudder_bracket']['mass_kg'])

# ---- motor plate, FEA
ey, bt = D['structure']['engine_bed_y_mm'], 12.
m_dia = C_['motor']['dia_mm']
hw2, hh = ey + 14, m_dia / 2 + 2
mp = cq.Workplane('YZ').polyline([(-hw2, hh), (hw2, hh), (hw2, -6), (m_dia / 2 - 14, -hh + 4), (-m_dia / 2 + 14, -hh + 4), (-hw2, -6)]).close().extrude(6).cut(cq.Workplane('YZ').circle(18).extrude(30, both=True))
st = RAW / 'mplate.step'
cq.exporters.export(mp, str(st))
x, c10, tri = step_mesh(st, 7., 'mplate', refine=[(3, 0, 0, 26, 3.)])
dk = Deck('mplate').nodes(x)
dk.elements(c10, 'C3D10', 'E')
dk.iso('AL', M.AL['E'], M.AL['nu']).add('*SOLID SECTION, ELSET=E, MATERIAL=AL')
dk.nset('FIX', np.where(np.abs(x[:, 1]) >= ey - bt / 2)[0])
# motor bolts to a 50 mm circle; 7 g slam on the motor overhang plus jam torque
ring = np.where((np.hypot(x[:, 1], x[:, 2]) > 21) & (np.hypot(x[:, 1], x[:, 2]) < 29) & (x[:, 0] > 5.9))[0]
f = np.zeros_like(x)
Wm = C_['motor']['mass_kg'] * 7 * G
Ty = Wm * (C_['motor']['len_mm'] / 2)
Tx = 30e3
yz = x[ring][:, 1:]
f[ring, 2] -= Wm / len(ring)
f[ring, 0] += Ty * yz[:, 1] / (yz[:, 1] ** 2).sum()
rr = (yz ** 2).sum()
f[ring, 1] += -Tx * yz[:, 1] / rr
f[ring, 2] += Tx * yz[:, 0] / rr
dk.add('*BOUNDARY\nFIX,1,3\n*STEP\n*STATIC\n*CLOAD\n' + dk.forces(f) + '*NODE FILE\nU\n*EL FILE\nS\n*END STEP').run()
X, res = dk.frd()
vm = mises(res['STRESS'][0])
ok = np.abs(X[:, 1]) < ey - bt / 2 - 3
pk = np.nanmax(vm[ok])
P.fos('motor plate, 7 g slam and jam torque', 'PEP', '6 mm 6061 motor plate', 'ccx C3D10', pk, M.AL['fy'] / pk, 2.0, test='bench stall test', case=f'{Wm:.0f} N motor weight at 7 g, 30 N m')
mp_plot = (X, tri, vm, res['DISP'][0])
# motor on its plate, beds and the flexible bottom, tied to the shaft through the coupling
ub = res['DISP'][0][ring]
kz_p, kth_p = Wm / abs(ub[:, 2].mean()), Ty / abs(np.polyfit(x[ring][:, 2], ub[:, 0], 1)[0])
mm_, Lm = C_['motor']['mass_kg'], C_['motor']['len_mm']
Im = mm_ / 1000 * (3 * (C_['motor']['dia_mm'] / 2) ** 2 + Lm ** 2) / 12
xf, xr = float(geo['x'](geo['face'])), float(geo['x'](geo['s_motor'])) + Lm / 2 + 8
sf_ = options(D)['floor']
bx = D['structure']['engine_bed_x_mm']
xB = 1000 * next(f['x'] for f in D['structure']['frames'] if f['name'] == 'frame B')
MOT = [('motor on its end plate, as drawn', geo['face'], (xf - 25, xf + 25), {}),
       ('option: motor feet along both beds', geo['s_motor'], (xf - 6, xf + Lm), {}),
       ('recommended: motor feet and two full-width webs', geo['s_motor'], (xf - 6, xf + Lm), dict(bed_x=[bx[0] - 45, xB], floor=[sf_, (xf, 205., 95., 12.), (xr, 205., 95., 12.)]))]
mot = []
for nm, at, span_, kw in MOT:
    H = Hull(D, L, options(D, **kw))
    k, mw = DL.bed_stiffness(H, D, at, span_)
    ks_ = 1 / (1 / kz_p + 1 / k[0]), 1 / (1 / kth_p + 1 / k[1]), 1 / (1 / kz_p + 1 / k[2]), 1 / (1 / kth_p + 1 / k[3])
    fs = {}
    for wet in (1., .3, 0.):                                                   # share of the bottom carrying water: planing leaves part of it dry
        for pl, kk, kt, a_ in (('z', ks_[0], ks_[1], mw[0]), ('y', ks_[2], ks_[3], mw[1])):
            f = DL.lateral(shaft_model(tag0, st0, kw0, pm0, pl, motor=dict(m=mm_ + 1000 * a_ * wet, I=Im, kz=kk, kth=kt, at=at)), 8)[0]
            f0 = DL.lateral(shaft_model(tag0, st0, kw0, pm0, pl), 8)[0]
            fs[wet, pl] = float(min((q for q in f if min(abs(q / f0 - 1)) > .01), default=f[0]))
    lo, hi = {p_: min(fs[1., p_], fs[.3, p_]) for p_ in 'yz'}, {p_: max(fs[1., p_], fs[.3, p_]) for p_ in 'yz'}
    ex = rpm_c / 60
    gp = min(0. if lo[p_] < ex < hi[p_] else min(abs(lo[p_] / ex - 1), abs(hi[p_] / ex - 1)) for p_ in 'yz')
    F_ = .55 * mm_ * 6.3e-3 * 2 * np.pi * ex                                    # rotor balanced to G6.3 [N]
    mv = F_ / (2 * .05 * ks_[0])
    dm = sum(H.mass().get(n, 0) for n in ('floor1', 'floor2', 'engine bed'))
    mot.append(dict(case=nm, kz=ks_[0], kpitch=ks_[1], ky=ks_[2], water=mw, f={f'{a} {b}': v for (a, b), v in fs.items()}, gap=gp, kg=dm, move=mv, tilt=Ty / ks_[1]))
    print(nm, {k_: round(v) for k_, v in fs.items()}, f'gap {100 * gp:.0f} %, beds and webs {dm:.2f} kg, at resonance {mv:.3f} mm')
    P.lim(nm, 'PEP', 'motor on the flexible bottom has no mode near shaft rate at cruise', 'shell-model bed stiffness and ccx plate stiffness in the coupled beam model, bottom 30 to 100 % wet', 100 * gp, '% gap', '>= 20 % from shaft rate', gp / .2 - 1,
          'tap test on the motor with the boat afloat, then run-up with accelerometer', f"heave {lo['z']:.0f} to {hi['z']:.0f} Hz, sway {lo['y']:.0f} to {hi['y']:.0f} Hz, shaft rate {ex:.0f} Hz")
fd = [mot[0]['f'][f'0.0 {p_}'] for p_ in 'zy']
gp = min(abs(np.array(fd) / ex - 1))
P.lim('motor on its end plate, hull out of the water', 'PEP', 'the same with the bottom dry: on a stand, or airborne in chop', 'same model, no water on the bottom', 100 * gp, '% gap', '>= 20 % from shaft rate', gp / .2 - 1, 'tap test on the stand; no long bench runs near cruise speed', f'heave {fd[0]:.0f} Hz, sway {fd[1]:.0f} Hz, shaft rate {ex:.0f} Hz')
P.d['data']['motor'] = dict(kz_plate=kz_p, kth_plate=kth_p, cases=mot)
tilt = np.degrees(mot[0]['tilt'])
off = np.radians(tilt) * (geo['face'] - geo['shaft_end']) + Wm / mot[0]['kz']
P.lim('coupling misalignment in a 7 g slam', 'PEP', 'jaw coupling accepts the motor movement', 'same stiffnesses', off, 'mm', '<= 0.4 mm short-time offset (jaw coupling; check the bought part)', .4 / off - 1, 'dial gauge at the coupling with 125 N on the motor', f'{tilt:.2f} deg tilt')

# ---- things that must not come loose
ret = []
for nm, mass, z in (('battery pack', C_['battery']['mass_kg'], 0), ('payload block', C_['payload_block']['mass_kg'], 0), ('power box', C_['power_box']['mass_kg'], 0)):
    F5, F3 = 5 * mass * G, 3 * mass * G
    area = 3 * max(F5 / 1.0, F3 / .5)                                           # bond on plywood: 1.0 MPa rolling shear, 0.5 MPa peel-limited tension
    ret.append(dict(item=nm, F5=F5, F3=F3, area=area))
P.d['data']['retention'] = ret
bat = ret[0]
strap = 2 * 400.                                                                # 20 mm hook-and-loop loop, two legs, 400 N each (design value)
P.fos('battery strap, inverted 3 g', 'PEP', 'a 20 mm strap per pack holds it upside down', 'closed form', bat['F3'], strap / bat['F3'], 3.0, 'N', 'flip test, 3x dead load on the strap', 'strap 400 N a leg: check the bought strap')
P.fos('battery tray bond, 5 g collision', 'PEP', '60 x 60 mm bonded foot under each tray', 'closed form', bat['F5'], 3600 * 1.0 / bat['F5'], 3.0, 'N', '5 g pull on the tray')
pay = ret[1]
P.fos('payload tray bond, 5 g collision', 'PEP', 'payload block stays put with 4 bonded feet of 40 x 40 mm', 'closed form', pay['F5'], 6400 * 1.0 / pay['F5'], 3.0, 'N', '5 g pull on the tray')
# tow eye: 5/16 in 304 U-bolt through an 18 mm stem block
F = 3 * m * G
legs = np.pi / 4 * 6.6 ** 2                                                      # 5/16-18 root area
s = F / 2 / legs + 32 * (F / 2 * np.sin(np.radians(30)) * 25) / np.pi / 7.9 ** 3
P.fos('bow U-bolt, 3 g snatch', 'PEP', '5/16 in 304 U-bolt from the BOM', 'closed form, 30 deg off axis', s, 205 / s, 3.0, test='pull test 2x boat weight', case=f'{F:.0f} N')
s2 = F / 2 / 50 + 32 * (F / 2 * np.sin(np.radians(30)) * 14) / np.pi / 9.5 ** 3
P.fos('recommended: 3/8 in U-bolt, loop 14 mm proud', 'PEP', 'bow eye stays elastic', 'closed form, 30 deg off axis', s2, 205 / s2, 3.0, test='pull test 2x boat weight', case=f'{F:.0f} N')
P.fos('stem block bond, 3 g snatch', 'PEP', '18 x 60 x 120 mm block glued to both bow panels', 'closed form', F / (2 * 60 * 120), 1.0 / (F / (2 * 60 * 120)), 3.0, test='pull test 2x boat weight')

# ---- figures
p = plt()
fig, ax = p.subplots(1, 2, figsize=(12.4, 3.9), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=.3))
labs = [c[0] for c in cases]
for i, (c0, *_) in enumerate(cases[::-1]):
    for pl, col, dy, lb in (('y', C['blue'], .14, 'sideways'), ('z', C['orange'], -.14, 'vertical')):
        fs = next(w['f'] for w in W_ if w['case'] == c0 and w['plane'] == pl)
        fs = fs[fs < 420]
        ax[0].scatter(fs, [i + dy] * len(fs), s=38, color=col, zorder=3, edgecolor='white', lw=.8, label=lb if i == 0 else None)
ax[0].axvspan(0, 1.2 * rpm_max / 60, color='#efefef', zorder=0); ax[0].axvspan(.8 * pr['z'] * rpm_c / 60, 1.2 * pr['z'] * rpm_c / 60, color='#efefef', zorder=0)
ax[0].text(.6 * rpm_max / 60, len(labs) - .42, 'shaft rate', ha='center', fontsize=8, color=C['ink2']); ax[0].text(pr['z'] * rpm_c / 60, len(labs) - .42, 'blade rate at cruise', ha='center', fontsize=8, color=C['ink2'])
ax[0].set_yticks(range(len(labs)), labs[::-1], fontsize=8); ax[0].set_xlim(0, 420); ax[0].set_ylim(-.6, len(labs) - .1)
ax[0].set_xlabel('natural frequency [Hz]; keep modes out of the grey bands'); ax[0].grid(axis='y', visible=False)
ax[0].set_title('Shaft-line bending modes', pad=12); ax[0].legend(loc='upper center', bbox_to_anchor=(.5, -.17), ncol=2, fontsize=8)
rp = np.linspace(0, 5200, 50)
for o_, nm in ((1, '1 per rev'), (pr['z'], f"{pr['z']} per rev")):
    ax[1].plot(rp, o_ * rp / 60, color=C['ink2'], lw=1.2); ax[1].text(3150 if o_ > 1 else 4300, o_ * (3150 if o_ > 1 else 4300) / 60 + (3 if o_ > 1 else -9), nm, ha='right' if o_ > 1 else 'left', fontsize=8, color=C['ink2'])
for t, col, lb in ((tor[0], C['blue'], 'as drawn'), (tor[1], C['orange'], '12 mm shaft'), (tor[2], C['aqua'], 'soft spider')):
    ax[1].axhline(t['f'], color=col); ax[1].text(5250, t['f'], ' ' + lb, va='center', fontsize=8)
for rp_, nm in ((rpm_t, 'turns'), (rpm_c, 'cruise')):
    ax[1].axvline(rp_, color=C['grid'], lw=6, zorder=0); ax[1].text(rp_, 212, nm, ha='center', fontsize=8, color=C['ink2'])
ax[1].set_ylim(0, 222); ax[1].set_xlim(0, 5200); ax[1].set_xlabel('shaft speed [rpm]'); ax[1].set_ylabel('frequency [Hz]'); ax[1].set_title('Torsion: blade rate against first mode', pad=12)
fig.savefig(FIGS / 'pep_driveline_modes.png'); p.close(fig)

fig = p.figure(figsize=(9, 3.7))
for i, ((X, tri, vm, U), t, el, vmx) in enumerate(((rud_plot, f'Rudder, hard over at 10 m/s', (12, -60), 205), (mp_plot, 'Motor plate in 6061, 7 g slam and jam', (18, -28), None))):
    ax = fig.add_subplot(1, 2, i + 1, projection='3d')
    fv = np.nanmean(np.where(np.isfinite(vm[tri[:, :3]]), vm[tri[:, :3]], np.nan), 1)
    pc = surf3d(ax, X, tri[:, :3], fv, vmx or np.nanquantile(fv, .995))
    ax.view_init(*el); ax.set_box_aspect(np.maximum(np.ptp(X, axis=0), 1), zoom=1.15)
    cb = fig.colorbar(pc, ax=ax, shrink=.6, pad=.02); cb.outline.set_visible(False); cb.set_label('von Mises [MPa]' + (', stock capped at the top' if vmx else ''), fontsize=8)
    ax.set_title(t, fontsize=9)
fig.savefig(FIGS / 'pep_rudder_motor_plate.png'); p.close(fig)
P.note('Motor rotor inertia, coupling stiffness, bush stiffness (50 kN/mm each), 3 % damping and the blade-rate side force (5 % of thrust) are estimates; whirl and torsion results move with them. A run-up with an accelerometer closes both.')
P.save()
