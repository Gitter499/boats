"""PEP drive line, strut, webs, motor mount, steering and stowage as drawn (pep/design.yaml, positions and shapes from pep/cad/build.py)."""
import re
import numpy as np
import cadquery as cq
import yaml
from scipy.optimize import brentq
from lib.common import *
from lib import loads as Lo, materials as M, driveline as DL
from lib.driveline import CAD
from lib.ccx import Deck, step_mesh, tri_load, tri_geom, mises
from lib.fem_beam import Beam, tube
from lib.fem_shell import Shell
from lib.pep_hull import Hull, options
from lib import strut as ST
from navarch.drivetrain import prop_operating_point as pop

P = Part('21_pep_line')
D, L = pep()
C_, Y, S, pr = D['components'], D['layout'], D['structure'], D['propulsion']['prop']
geo, m, z = DL.geometry(D), D['mass_kg']['all_up'], pr['z']
d, st, mt = C_['shaft']['dia_mm'], C_['strut'], M.SS174
SS_W = 170.                                                                     # annealed 316L yield beside a weld
R_ = lambda v: float(np.interp(v, *np.array(D['hydro']['resistance']).T))
V_T = float(D['race']['v_turn'])                                                # hard-over rudder drag taken as 20 % more thrust
TURN, SIDE = f'turn {V_T:.0f} m/s', .10                                         # blade-rate side force over thrust, same estimate as the propulsion track
op = {}
for k, T, v in ((TURN, R_(V_T) * 1.2, V_T), ('cruise 10 m/s', R_(10), 10.), ('top 12 m/s', R_(12), 12.), ('full thrust at 5 m/s', D['propulsion']['thrust_max_n'], 5.)):
    q = pop(T, v, pr['d_mm'] / 1000, pr['p_d'], pr['ear'], z, Lo.RHO)
    op[k] = dict(T=T, rpm=q['rpm'], Q=q['torque'], P=q['p_shaft'])
    print(f"{k:22s} T {T:5.0f} N  {q['rpm']:5.0f} rpm  Q {q['torque']:.2f} N m  P {q['p_shaft']:.0f} W")
P.d['data']['operating'] = op
rpm_c, rpm_t, rpm_12 = op['cruise 10 m/s']['rpm'], op[TURN]['rpm'], op['top 12 m/s']['rpm']
rpm_max = min(rpm_12, float(D['race'].get('max_rpm', 1e9)))                     # speed controller limit
V_M = 12. if rpm_max == rpm_12 else brentq(lambda v: pop(R_(v), v, pr['d_mm'] / 1000, pr['p_d'], pr['ear'], z, Lo.RHO)['rpm'] - rpm_max, 8., 12.)
TOP = f'top speed ({rpm_max:.0f} rpm, {V_M:.1f} m/s)'
print(TOP)
P.d['data']['top'] = dict(rpm=rpm_max, v=V_M, rpm_12=rpm_12)
Qmax, Tmax = max(q['Q'] for q in op.values()), D['propulsion']['thrust_max_n']
pm_, mm_, Lm = C_['propeller']['mass_kg'], C_['motor']['mass_kg'], C_['motor']['len_mm']
J_m = .55 * (C_['motor']['dia_mm'] / 2 * .8) ** 2 * 1e-3 * mm_                  # outrunner: 55 % of the mass spins at 0.8 R [tonne mm2]
J_p = lambda mass, water: mass * 1e-3 * (.45 * pr['d_mm'] / 2) ** 2 + water
Jwater = 1.01e-9 * pr['d_mm'] ** 5 * (.00477 * pr['ear'] * pr['p_d'] - .00093)     # entrained water, 3 blades (MacPherson, Puleo, Packard 2007)
fside, ov = .15 * Tmax, geo['bush']                                             # steady side force on the propeller, and its overhang
W3 = lambda M_: 32 * M_ / np.pi / d ** 3
fat = lambda M_: 1 / (2 * W3(M_) / mt['fat'] + np.sqrt(3) * 16 * Qmax * 1e3 / np.pi / d ** 3 / mt['fy'])      # Soderberg, Kt 2
clear = lambda f, order, rpm: float(min(abs(np.asarray(f) / (order * rpm / 60) - 1)))
RUN = 'run-up with accelerometer on the thrust block'

# ================================================================== webs, beds and strut on the hull
H = Hull(D, L, options(D))
o = H.o
xT, zT = o['floor'][1][0], float(geo['z']((o['floor'][1][0] - Y['propeller'][0]) / np.cos(geo['t'])))
tied = o['bed_x'][0] <= xT + 1
slot_z = [float((CAD.along(CAD.PLATE_S - 30) + q * np.array([-np.sin(geo['t']), 0, np.cos(geo['t'])]))[2]) for q in (2, 23)]
edge = o['bed_top'] - max(slot_z)
P.d['data']['webs_drawn'] = dict(bed_x=o['bed_x'], bed_top=o['bed_top'], tied=bool(tied), slot_z=slot_z)
P.lim('motor plate angle bolts in the engine beds', 'PEP', 'both bolts of each motor plate angle pass through the engine bed with at least 12 mm of wood above them', 'pep/cad/build.py geometry', edge, 'mm of wood', '>= 12 mm above the upper slot', edge / 12 - 1, 'offer up the angles before drilling',
      f'slot centres at z {slot_z[0]:.0f} and {slot_z[1]:.0f}, bed top {o["bed_top"]:.0f}')
P.lim('engine beds reach the thrust web', 'PEP', 'the thrust web is glued to the aft ends of the engine beds, with no gap', 'pep/design.yaml geometry', 0. if tied else o['bed_x'][0] - xT - 6, 'mm gap', '<= 3 mm (filled with glue)', 1. if tied else -1., 'feeler gauge')


def web_case(H):
    """260 N forward on the thrust block: plywood use, glue line, tape, web movement."""
    w = H.near('floor1', None)
    ids = w[(np.abs(H.X[w, 1]) <= 32) & (np.abs(H.X[w, 2] - zT) <= 26)]
    u, _ = DL._unit(H, ids, (xT, 0, zT), (Tmax, 0, 0))
    r, _ = H.evaluate(u)
    use = max(max(v['u'], v['shear']) for n, v in r.items() if n.startswith(('floor', 'bottom', 'engine')))
    sel = np.where(H.g == H.names.index('floor1'))[0]                          # what the web hands to the bottom: internal forces of the web elements alone at the joint line
    sub = Shell(H.X, H.q[sel]); sub.set_laminate(*H.lam['floor1'].abd()); sub.assemble()
    jn = np.intersect1d(np.unique(H.q[sel]), H.near('bottom', (xT - 1, xT + 1)))
    jn = jn[np.argsort(H.X[jn, 1])]
    R = (sub.K @ u).reshape(-1, 6)[jn]
    sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H.X[jn], axis=0), axis=1))]
    tr = np.gradient(sl); tr[[0, -1]] /= 2
    box = lambda v: np.convolve(v, np.ones(5), 'same') / np.convolve(tr, np.ones(5), 'same')          # per mm of joint, over about 50 mm
    te = 12. + 2 * 6.                                                          # web plus the lean part of two 10 mm epoxy fillets
    shr, ten, mom = np.hypot(box(R[:, 0]), box(R[:, 1])) / te, np.abs(box(R[:, 2])) / te, np.hypot(box(R[:, 4]), box(R[:, 3])) * 6 / te ** 2
    klat = {ax: 1 / DL._unit(H, ids, (xT, 0, zT), F1)[1] for ax, F1 in (('y', (0, 1., 0)), ('z', (0, 0, 1.)))}
    return dict(use=use, bond=float((shr / 1.0 + (ten + mom) / .5).max()), tape=float(mom.max() * te ** 2 / 6 / 12.4), move=float(u.reshape(-1, 6)[ids, 0].mean()), klat=klat)


hw, top = 205., S['thrust_web']['top_mm']
fix = dict(bed_x=[xT, o['bed_x'][1]], bed_top=max(82., o['bed_top']), bed_low=o['bed_low'])
WB = {'as drawn': web_case(H)}
Hf = Hull(D, L, options(D, **fix)) if not (tied and o['bed_top'] >= 80) else H
WB['beds run back to the web'] = web_case(Hf) if Hf is not H else WB['as drawn']
WB['web stands alone'] = web_case(Hull(D, L, options(D, bed_x=[xT + 17, o['bed_x'][1]]))) if tied else WB['as drawn']
WB['webs only as wide as the beds'] = web_case(Hull(D, L, options(D, **fix, floor=[o['floor'][0], (xT, 78., top, 12.), (o['floor'][2][0], 78., S['motor_web']['top_mm'], 12.)])))
P.d['data']['webs'] = WB
print('webs', WB)
tape = lambda q: min(1.0 / (q['tape'] / 22. + Tmax / (2 * 205 * 12)), 200. / (q['tape'] / .2))
PULL = 'pull the shaft forward with 520 N'
a = WB['as drawn']
P.fos('thrust web: plywood', 'PEP', 'thrust web, engine beds and bottom carry 260 N of thrust', 'whole-hull shell FEA', Tmax, 1 / a['use'], 2.0, 'N', PULL)
P.fos('thrust web: joint to the bottom, taped on both faces', 'PEP', 'joint between thrust web and bottom, fillets and glass tape on both faces, carries 260 N of thrust', 'web reaction from the shell FEA; tape takes the bending as a couple, 22 mm lap against 1.0 MPa plywood shear, 200 MPa glass', Tmax, tape(a), 3.0, 'N', PULL)
for k, nm in (('beds run back to the web', 'beds glued to the web'), ('web stands alone', 'web not tied to the beds'), ('webs only as wide as the beds', 'webs 156 mm wide')):
    P.fos(f'option: thrust web glue line without tape, {nm}', 'PEP', f'thrust web held by epoxy fillets alone, {nm}: glue line under 260 N', 'web reaction from the shell FEA; plywood 1.0 MPa shear, 0.5 MPa pull', Tmax, 1 / WB[k]['bond'], 3.0, 'N', PULL)
pb = Tmax / (C_['thrust_bearing']['block_mm'][1] * C_['thrust_bearing']['block_mm'][2] - np.pi / 4 * S['thrust_web']['hole_mm'] ** 2)
P.fos('thrust block on the face of its web', 'PEP', 'plywood under the thrust block does not crush at 260 N', 'bearing pressure against 4 MPa', pb, 4 / pb, 3.0, test=PULL, case='the block pushes on the web; its four M5 bolts only hold it there')

# ================================================================== strut: bent legs, tangs, feet
sp = ST.spec(D)
Fg = 2 * m * G                                                                 # boat set down at 2 g on its running gear, a quarter of the load sideways
Fs = 2 * .5 * Lo.RHO * 12 ** 2 * 1e-6 * sp['c'] * sp['leg'] * .9
SNAG = 2 * Tmax                                                                 # a line round the strut with the boat at full thrust, taken up with a jerk
CS = {'side-slip at 12 m/s': ((0, fside, 0), Fs), 'set down at 2 g': ((0, Fg / 4, Fg), 0.), 'line pulls it aft': ((-SNAG, 0, 0), 0.)}
CT = {'side-slip at 12 m/s': f'{Fs:.0f} N on the legs, {fside:.0f} N at the shaft', 'set down at 2 g': f'{Fg:.0f} N up, {Fg / 4:.0f} N sideways', 'line pulls it aft': f'{SNAG:.0f} N, twice full thrust'}
LOAD = 'load the strut barrel to 2x with the hull held'
KN = ST.knees(D)
KO = dict(knees=(KN['y'], o['floor'][0][0], KN['x1'], KN['h'], KN['t']))
fr_soft = ST.frame(D, sp, ks=3e3)                                              # slot filling gives way: more load on the bolts; the stiff case is run too. Both push only, nothing is bonded to the steel
fr_hard = ST.frame(D, sp)


AFT = 20.                                                                      # height of the epoxy filling in the 8 mm gap between strut web and transom; it holds the web like a lap of that width


def strut_on(kw):
    """Hull with the slots cut out, strut on its feet: worst factors of wood and taped joints by load case, and the hull part of the barrel stiffness."""
    H_ = Hull(D, L, options(D, **kw), h=16., hb=8.)
    cut = ST.slotted(H_, sp); ST.corner(H_, D); ST.foot(H_, D, sp); H_.sh.assemble()
    fx_, out = DL._held(H_), {}
    go = lambda ft: ST.on_hull(H_, ft, sp, knee_only=bool(kw))[0]
    for k, (F_, w_) in CS.items():
        f_ = go(ST.feet(fr_soft, fr_soft.solve(ST.load(fr_soft, F_, w_))))
        u_ = H_.sh.solve(f_, fx_); r_, _ = H_.evaluate(u_)
        use = {n: v['u'] if n.startswith('filled') else max(v['u'], v['shear']) for n, v in r_.items() if n.startswith(('bottom', 'floor0', 'transom', 'knee', 'filled', 'frame A'))}
        jt = {n: ST.joint(H_, u_, n, a_, lap_, ho_) for n, a_, lap_, ho_ in (('floor0', 'y', AFT, None), *([('knee', 'x', 35., KN['hole'])] if kw else []))}
        k22 = ST.joint(H_, u_, 'knee', 'x', 22., KN['hole'])[1] if kw else 1.
        bare = ST.joint(H_, u_, 'floor0', 'y', 8.)
        w = max(use, key=use.get)
        out[k] = dict(wood=1 / use[w], where={'floor0': 'strut web', 'knee': 'the knees', 'filled corner': 'corner at the transom', 'filled foot': 'bottom at the tang'}.get(w, w), fillet=1 / max(q[0] for q in jt.values()), tape=1 / max(q[1] for q in jt.values()), tape8=1 / bare[1], knee22=1 / k22, joints={n: 1 / q[1] for n, q in jt.items()})
    c_ = {}
    for a_, F_, Mo in (('y', (0, 1., 0), (0, 0, 0)), ('z', (0, 0, 1.), (0, 0, 0)), ('pitch', (0, 0, 0), (0, 1., 0)), ('yaw', (0, 0, 0), (0, 0, 1.))):
        f_ = go(ST.feet(fr_hard, fr_hard.solve(ST.load(fr_hard, F_, 0., Mo))))
        c_[a_] = float(f_ @ H_.sh.solve(f_, fx_))
    return dict(cases=out, comp=c_, cut=cut)


def strut_frame(b_):
    q = {}
    for k, (F_, w_) in CS.items():
        u_ = b_.solve(ST.load(b_, F_, w_)); ft = ST.feet(b_, u_)
        q[k] = dict(stress=ST.stress(b_, u_, sp), bolt=max(float(np.hypot(ft[p, g][0], ft[p, g][2])) for p in ('bolt1', 'bolt2') for g in (1, -1)), web_bolt=max(ST.web_bolts(ft, g, sp)[0] for g in (1, -1)),
                    skin_x=max(abs(float(ft['skin', g][0])) for g in (1, -1)), skin_y=max(abs(float(ft['skin', g][1])) for g in (1, -1)), weld=ST.weld(b_, u_, sp))
    return q


FRM = [strut_frame(b_) for b_ in (fr_soft, fr_hard)]
worst_ = lambda k, f_: max(f_(q[k]) for q in FRM)
FT = {'knees': strut_on(KO), 'angles': strut_on({})}
P.d['data']['strut'] = dict(spec=sp, frame=dict(soft=FRM[0], hard=FRM[1]), feet=FT, knee=KN, listed=st['mass_kg'])
print('strut frame', FRM); print('strut feet', FT)
FM_ = 'beam frame of both legs on two bolts and the filled slot'
for k in CS:
    a_ = worst_(k, lambda q: max(q['stress']['leg'], q['stress']['tang'])); b__ = worst_(k, lambda q: q['stress']['bend'])
    P.fos(f'strut legs: {k}', 'PEP', f'stainless strut with bent legs: legs and tangs do not yield, {k}', FM_ + ', 170 MPa yield beside the weld', a_, SS_W / a_, 2.0, test=LOAD, case=CT[k])
    P.fos(f'strut bend: {k}', 'PEP', f'stainless strut: the bend below the skin, 9 mm inside radius, does not yield, {k}', FM_ + ', curved-bar factor 1.2, 205 MPa yield', b__, 205 / b__, 2.0, test=LOAD, case=CT[k])
w_ = {k: worst_(k, lambda q: q['weld']) for k in CS}; k = max(w_, key=w_.get)
P.fos('strut weld between leg and barrel', 'PEP', 'stainless strut: 3 mm fillet welds between legs and barrel hold side-slip, set-down and a line pulling aft', 'weld throat, von Mises, 170 MPa', w_[k], SS_W / w_[k], 3.0, test=LOAD + ', dye-penetrant on the welds', case='worst: ' + k)
bear = lambda rho: .8 * .11 * rho * 5 ** -.3
for tag, nm in (('knees', 'on two 12 mm birch knees from the strut web to frame A'), ('angles', 'on two 25 x 25 x 3 angles bolted to the strut web')):
    pre = '' if tag == 'knees' else 'option: '
    for k in CS:
        q = FT[tag]['cases'][k]
        P.fos(f'{pre}strut foot on {tag}, wood: {k}', 'PEP', f'strut {nm}: plywood of web, bottom and feet holds, {k}', 'whole-hull shell FEA with the slots cut out' + (', knees with the rolling shear of birch plywood' if tag == 'knees' else ''), 100 / q['wood'], q['wood'], 2.0, '% of strength', LOAD, CT[k] + ', worst in ' + q['where'])
        P.fos(f'{pre}strut foot on {tag}, taped joints: {k}', 'PEP', f'strut {nm}: taped joints to the bottom hold, {k}', 'plate forces at the joint, 1.0 MPa on tape laps, 22 mm on the web and 35 mm on the knees; behind the strut web on a 20 mm deep epoxy filling of the gap to the transom', 100 / q['tape'], q['tape'], 3.0, '% of strength', LOAD, CT[k])
q = FT['knees']['cases']; k = min(q, key=lambda e: q[e]['fillet'])
P.fos('option: strut foot on knees without tape', 'PEP', 'strut web and knees held to the bottom by epoxy fillets alone, no tape', 'plate forces at the joint, 1.0 MPa shear, 0.5 MPa pull', 100 / q[k]['fillet'], q[k]['fillet'], 3.0, '% of strength', LOAD, k)
k = min(q, key=lambda e: q[e]['knee22'])
P.fos('option: strut knees with 50 mm tape', 'PEP', 'strut knees held to the bottom by 50 mm tape, 22 mm laps', 'plate forces at the joint averaged over 50 mm', 100 / q[k]['knee22'], q[k]['knee22'], 3.0, '% of strength', LOAD, k)
k = min(q, key=lambda e: q[e]['tape8'])
P.fos('option: strut web with only 8 mm of tape behind it', 'PEP', 'strut web held by 22 mm of tape in front and 8 mm behind, gap to the transom left open', 'plate forces at the joint, 1.0 MPa on the smaller lap', 100 / q[k]['tape8'], q[k]['tape8'], 3.0, '% of strength', LOAD, k)
v = {k: FRM[0][k]['bolt'] / (5 * KN['t']) for k in CS}; k = max(v, key=v.get)
P.fos('strut tang bolts in the birch knees', 'PEP', 'the two M5 bolts of each strut tang do not crush the birch knee', 'fore-and-aft and upright load of the busier bolt on 12 mm, 0.8 x 0.11 rho d^-0.3 (Eurocode 5)', v[k], bear(630) / v[k], 2.0, test=LOAD, case=f"{FRM[0][k]['bolt']:.0f} N, {k}")
no_ = strut_frame(ST.frame(D, sp, ks=1.)); v = {k: no_[k]['bolt'] / (5 * KN['t']) for k in CS}; k = max(v, key=v.get)
P.fos('option: strut slot not filled, tang bolts in the knees', 'PEP', 'the M5 bolts of the strut tangs do not crush the birch knees when the slot in the bottom is left open', 'same, no support from the slot', v[k], bear(630) / v[k], 2.0, test=LOAD, case=f"{no_[k]['bolt']:.0f} N, {k}")
T4 = 4. + .8                                                                    # skin with its glass
cap = dict(x=36 * .8 * .55 * sp['t'] * T4 + 960. * 1.0, y=36 * .8 * .45 * sp['c'] * T4)      # crushing of the plies that lie along the load; fore and aft also the epoxy collar: glued to the skin under a 12 mm fillet, pushed by the waxed tang
v = {(k, 'x'): FRM[0][k]['skin_x'] for k in CS} | {(k, 'y'): worst_(k, lambda q: q['skin_y']) for k in CS}      # fore and aft: the same load split as for the bolts, crushing evens it out
k = max(v, key=lambda q: v[q] / cap[q[1]])
P.fos('strut slot in the bottom', 'PEP', 'the bottom and the epoxy collar do not crush where the strut tang pushes on them', 'contact only, no bond to the steel: edge pressure on the skin, okoume 36 MPa crushing x 0.8, plus shear between collar and skin fore and aft; load split between slot and bolts as in the bolt check',
      v[k], cap[k[1]] / v[k], 2.0, 'N', LOAD, f"{k[0]}; with a rigid filling the slot alone would see {worst_(k[0], lambda q: q['skin_' + k[1]]):.0f} N")
# solid model of the strut against the frame
cq.exporters.export(CAD.strut(), str(RAW / 'strut.step'))
xs_, tet, tri_ = step_mesh(RAW / 'strut.step', 5., 'strut', refine=[(sp['x0'], q * sp['y'], sp['zb'], 16, 1.8) for q in (1, -1)])
ce_, nn_, A_t = tri_geom(xs_, tri_)
hole = np.zeros(len(tri_), bool)
for zb_ in sp['bolts']:
    hole |= np.hypot(ce_[:, 0] - sp['x0'] - CAD.BOLT_DX, ce_[:, 2] - zb_) < 2.9
band = abs(ce_[:, 2] - sp['skin'] - 2.4) < 2.4
bore = (np.linalg.norm(ce_ - [sp['x0'], 0, sp['zc']], axis=1) < 24) & (np.hypot(ce_[:, 1], (ce_[:, 2] - sp['zc']) * np.cos(geo['t']) - (ce_[:, 0] - sp['x0']) * np.sin(geo['t'])) < st['barrel_bore_mm'] / 2 + .3)
dk = Deck('strut').nodes(xs_)
dk.elements(tet, 'C3D10', 'E'); dk.iso('SS', M.SS316['E'], M.SS316['nu']).add('*SOLID SECTION, ELSET=E, MATERIAL=SS')
dk.nset('HOLE', np.unique(tri_[hole])).nset('BAND', np.unique(tri_[band])).add('*BOUNDARY\nHOLE,1,3\nBAND,1,2')
UL = np.eye(3) * 100.
for F_ in UL:
    tr_ = np.zeros((len(tri_), 3)); tr_[bore] = F_ / A_t[bore].sum()
    dk.add('*STEP\n*STATIC\n*CLOAD, OP=NEW\n' + dk.forces(tri_load(xs_, tri_, tr_)) + '*NODE FILE, OUTPUT=2D\nU\n*EL FILE, OUTPUT=2D\nS\n*END STEP')
dk.run(); XS, rs = dk.frd()
hard = ST.frame(D, sp, ks=1e7, kb=1e7)
bend_n = (abs(XS[:, 2] - sp['zb']) < 5.) & (abs(XS[:, 0] - sp['x0']) < sp['c'] / 2 + 1)
bn, cmp_ = np.unique(tri_[bore]), {}
for i, a_ in enumerate('xyz'):
    uf = hard.solve(ST.load(hard, UL[i]))
    cmp_[a_] = dict(move=(float(rs['DISP'][i][bn, i].mean()), float(uf[6 * hard.n['c'] + i])), bend=(float(np.nanquantile(mises(rs['STRESS'][i][:len(XS)])[bend_n], .995)), ST.stress(hard, uf, sp)['bend']))
print('strut solid / frame per 100 N', cmp_, 'nodes', len(XS), 'faces', hole.sum(), band.sum(), bore.sum())
P.d['data']['strut_solid'] = dict(cmp=cmp_, nodes=len(XS))
r_ = cmp_['x']['bend'][1] / cmp_['x']['bend'][0]
P.d['data']['strut_solid']['conservative'] = r_
P.note(f"Strut stresses come from a beam frame. Against a solid model of the drawn strut (ccx, {len(XS)} nodes, same rigid supports) its stress at the bend is {r_:.1f} times higher and its movement {min(v['move'][1] / v['move'][0] for v in cmp_.values()) - 1:.0%} to {max(v['move'][1] / v['move'][0] for v in cmp_.values()) - 1:.0%} larger, both on the safe side. The strut modes hardly notice, because the hull gives way far more than the steel.")
strut_plot = (XS, tri_, mises(rs['STRESS'][0][:len(XS)]) * SNAG / 100)

comp, _ = DL.hull_compliance(H, D)


def strut_k(mt_, foot, hs=1., kr=1.):
    """Sideways, vertical, pitch and yaw stiffness of the barrel: frame of the legs in series with the hull. Strut mass [tonne]."""
    b_ = fr_hard if mt_ is M.SS316 else ST.frame(D, sp, mt_)
    n6, c_, z3 = 6 * b_.n['c'], FT[foot]['comp'], (0, 0, 0)
    e = lambda F_, Mo, i_: float(b_.solve(ST.load(b_, F_, 0., Mo))[n6 + i_])
    fl = dict(y=e((0, 1., 0), z3, 1), z=e((0, 0, 1.), z3, 2), pitch=e(z3, (0, 1., 0), 4), yaw=e(z3, (0, 0, 1.), 5))
    k = {q: 1 / (fl[q] + c_[q] / hs) for q in fl}
    k['pitch'] *= kr; k['yaw'] *= kr
    return k, 2 * ST.foil_section(sp['c'], sp['t'])['A'] * sp['leg'] * mt_['rho'] + np.pi / 4 * (st['barrel_od_mm'] ** 2 - st['barrel_bore_mm'] ** 2) * st['barrel_len_mm'] * mt_['rho']


SK = {(q, f_, h_): strut_k(mt_, f_, h_) for q, mt_ in (('316', M.SS316), ('6061', M.AL)) for f_ in FT for h_ in (1., .7, 1.4)}
print('strut stiffness', {k: {a_: f'{v:.3g}' for a_, v in q[0].items()} for k, q in SK.items() if k[2] == 1.}, 'hull exit', {'/'.join(k): 1 / v for k, v in comp.items()})
P.d['data']['strut']['k'] = {f_: SK['316', f_, 1.][0] for f_ in FT}
al_ = worst_('line pulls it aft', lambda q: max(q['stress'].values()))
vol = CAD.strut().val().Volume() * 1e-9
P.d['data']['strut_mass'] = dict(welded=vol * 7930, bolted=vol * 2700)
P.fos('option: strut milled from 6061: line pulls it aft', 'PEP', 'strut milled in one piece from 6061 plate, same outline: legs do not yield when a line pulls it aft', FM_ + ', 240 MPa yield', al_, 240 / al_, 2.0, test=LOAD, case=CT['line pulls it aft'])

# ================================================================== shaft
KW = {pl: dict(kblock=WB['as drawn']['klat'][pl]) for pl in 'yz'}


def line(pl, water=1., hs=1., kb=5e4, kr=1., pm=pm_, motor=None, kc=2e2, al=False, foot='knees'):
    k, sm = SK['6061' if al else '316', foot, hs]
    return DL.model(D, {q: v / hs for q, v in comp.items()}, k[pl], k['yaw' if pl == 'y' else 'pitch'] * kr, plane=pl, strut_m=sm, kb=kb, kcoup=kc, prop_m=pm + .08 * water,
                    prop_I=(J_p(pm, Jwater * water), .6 * J_p(pm, 0) + .3 * Jwater * water), motor=motor, **KW[pl])


both = lambda **k: np.concatenate([DL.lateral(line(pl, **k), 5)[0] for pl in 'yz'])
fs = both()
f1 = fs.min() * 60
gap = {k: clear(fs, z, r) for k, r in (('cruise', rpm_c), ('turn', rpm_t), ('top', rpm_max))}
print('modes', np.round(np.sort(fs)[:6]), 'gaps', gap, 'blade rates', [round(z * r / 60) for r in (rpm_c, rpm_t, rpm_max)])
FE = 'coupled beam FEA: shaft, bushes, strut, hull, water'
P.lim('shaft: first whirl', 'PEP', '3/8 in propeller shaft: first bending mode stays 20 % above top shaft speed', FE, f1, 'rpm', f'>= 1.2 x {rpm_max:.0f} rpm', f1 / (1.2 * rpm_max) - 1, RUN)
P.lim('shaft: blade rate at cruise', 'PEP', '3/8 in propeller shaft: no bending mode near blade rate at 10 m/s', FE, 100 * gap['cruise'], '% gap', '>= 20 % from blade rate', gap['cruise'] / .2 - 1, RUN)
sens = [(n, clear(both(**k), z, rpm_c)) for n, k in (('bushes 5x softer', dict(kb=1e4)), ('bushes 4x stiffer', dict(kb=2e5)), ('hull 30 % softer', dict(hs=.7)), ('hull 40 % stiffer', dict(hs=1.4)), ('water inertia +50 %', dict(water=1.5)),
        ('water inertia -50 %', dict(water=.5)), ('strut rotation 3x softer', dict(kr=1 / 3)), ('strut rotation 3x stiffer', dict(kr=3.)), ('coupling 5x stiffer sideways', dict(kc=1e3)), ('propeller 30 g heavier', dict(pm=pm_ + .03)))]
print('sensitivity', [(n, round(100 * g)) for n, g in sens])
w0 = min(sens, key=lambda q: q[1])
fa = both(al=True)
ga = {k: clear(fa, z, r) for k, r in (('cruise', rpm_c), ('turn', rpm_t), ('top', rpm_max))}
print('6061 strut', np.round(np.sort(fa)[:6]), ga)
P.d['data']['strut_6061'] = dict(f=np.sort(fa).tolist(), gap=ga)
P.lim('option: strut milled from 6061: first whirl', 'PEP', '3/8 in propeller shaft in a 6061 strut: first bending mode stays 20 % above top shaft speed', FE, fa.min() * 60, 'rpm', f'>= 1.2 x {rpm_max:.0f} rpm', fa.min() * 60 / (1.2 * rpm_max) - 1, RUN)
P.lim('option: strut milled from 6061: blade rate at cruise', 'PEP', '3/8 in propeller shaft in a 6061 strut: no bending mode near blade rate at 10 m/s', FE, 100 * ga['cruise'], '% gap', '>= 20 % from blade rate', ga['cruise'] / .2 - 1, RUN)
P.d['data']['whirl'] = dict(f=np.sort(fs).tolist(), gap=gap, sens=sens)
P.lim('shaft: blade rate at cruise, worst input error', 'PEP', '3/8 in propeller shaft: the 10 m/s blade-rate gap survives any one wrong input', FE + ', inputs varied one at a time', 100 * w0[1], '% gap', '>= 20 % from blade rate', w0[1] / .2 - 1, RUN, w0[0])
g12 = clear(fs, z, rpm_12)
if rpm_12 > rpm_max:
    P.lim('option: no rpm limit, blade rate at 12 m/s', 'PEP', f'3/8 in propeller shaft at 12 m/s and {rpm_12:.0f} rpm, without the speed-controller limit: no bending mode near blade rate', FE, 100 * g12, '% gap', '>= 20 % from blade rate', g12 / .2 - 1, RUN)
for k, nm in (('turn', f'in {V_T:.0f} m/s turns'), ('top', 'at top speed')):
    P.lim(f'shaft: blade rate {nm}', 'PEP', f'3/8 in propeller shaft: no bending mode near blade rate {nm}', FE, 100 * gap[k], '% gap', '>= 20 % from blade rate', gap[k] / .2 - 1, RUN)
vm = np.hypot(Tmax / (np.pi * d ** 2 / 4) + W3(fside * ov), np.sqrt(3) * 16 * Qmax * 1e3 / np.pi / d ** 3)
P.fos('shaft: strength at the bush', 'PEP', '3/8 in propeller shaft carries full thrust, torque and a side load of 15 % of thrust', 'closed form, von Mises, 760 MPa yield', vm, mt['fy'] / vm, 2.0, test='static torque test to 2x')
P.fos('shaft: fatigue at the bush', 'PEP', '3/8 in propeller shaft does not crack at the strut bush under a steady side load of 15 % of thrust', 'Soderberg line, Kt 2, 200 MPa endurance in water', 2 * W3(fside * ov), fat(fside * ov), 2.0, test='2 h run, dye-penetrant inspection')


def shaken_total(b, F, f, zeta=.03):
    """Steady side load on the propeller plus shaking at f: largest sum of the two bending moments at one place [N mm], motion at the propeller [mm], shaken part alone."""
    n = np.arange(6 * len(b.X)).reshape(-1, 6)
    q = np.r_[n[:, 2], n[:, 4]]
    K_, M_ = b.K[np.ix_(q, q)], b.M[np.ix_(q, q)]
    e = np.zeros(len(q)); e[b.N[0.]] = 1.
    us, ud = np.zeros(6 * len(b.X)), np.zeros(6 * len(b.X), complex)
    us[q] = np.linalg.solve(K_, fside * e)
    ud[q] = np.linalg.solve(K_ * (1 + 2j * zeta) - (2 * np.pi * f) ** 2 * M_, F * e)
    sh_ = [i for i, el in enumerate(b.el) if el[2]['c'] == b.dsh / 2]
    ms, md = np.abs(b.forces(us)[sh_][:, [4, 10]]), np.abs(b.forces(ud.real) + 1j * b.forces(ud.imag))[sh_][:, [4, 10]]
    s_ = 6 * b.st
    return float((ms + md).max()), float(abs(ud[6 * b.N[0.] + 2])), float(md.max()), (float(abs(ud[s_ + 2]) * b.kst[0]), float(abs(ud[s_ + 4]) * b.kst[1]))


SHK = []
for cond, Th, rpm in (('turns', op[TURN]['T'], rpm_t), ('top speed', R_(V_M), rpm_max), *([('12 m/s without the rpm limit', op['top 12 m/s']['T'], rpm_12)] if rpm_12 > rpm_max else [])):
    best = None
    for pl in 'yz':
        b = line(pl)
        f = DL.lateral(b, 5)[0]
        fx = z * rpm / 60
        nr = f[np.argmin(abs(f / fx - 1))]
        fx = nr if abs(nr / fx - 1) < .2 else fx                                # sit on the mode when it is within 20 %
        mo, mv, mh, (Fd, Md) = shaken_total(b, SIDE * Th, fx)
        if 'without' not in cond:                                              # what the strut feels, as steady loads of that size
            u_ = fr_hard.solve(ST.load(fr_hard, (0, Fd, 0) if pl == 'y' else (0, 0, Fd), 0., (0, 0, Md) if pl == 'y' else (0, Md, 0)))
            SHK.append((cond, pl, Fd, Md, max(ST.stress(fr_hard, u_, sp).values()), ST.weld(fr_hard, u_, sp), fx))
        if best is None or mo > best[0]:
            best = (mo, mv, fx, mh)
    P.fos(f"{'option: ' if 'without' in cond else ''}shaft: shaken on the mode, {cond}", 'PEP', f'3/8 in propeller shaft survives running right on the bending resonance, {cond}', 'harmonic beam FEA, 10 % of thrust as side force, 3 % damping, Kt 2, plus the steady side load', 2 * W3(best[0]), fat(best[0]), 2.0,
          test=RUN, case=f'{best[2]:.0f} Hz, {best[1]:.2f} mm at the propeller, {W3(best[3]):.0f} MPa from shaking alone')
print('strut shaken', SHK)
P.d['data']['strut_shaken'] = SHK
q = max(SHK, key=lambda e: e[4])
P.fos('strut fatigue at blade rate: bend and legs', 'PEP', 'stainless strut: bends and legs do not crack from blade-rate shaking', 'forces from the harmonic shaft model on the strut frame, curved-bar factor, 110 MPa endurance in water', q[4], 110 / q[4], 2.0, test=RUN, case=f'{q[2]:.0f} N at {q[6]:.0f} Hz, {q[0]}')
q = max(SHK, key=lambda e: e[5])
P.fos('strut fatigue at blade rate: welds', 'PEP', 'stainless strut: fillet welds do not crack from blade-rate shaking', 'throat stress against IIW class 36 for 1e8 cycles, 19 MPa from peak to peak', 2 * q[5], 19 / (2 * q[5]), 2.0, test=RUN + ', dye-penetrant after 2 h', case=f'{q[2]:.0f} N at {q[6]:.0f} Hz, {q[0]}')
span = geo['tube_bush'][0] - ov
vn = V_M * np.sin(geo['t'] + np.radians(3))                                     # flow at shaft angle plus 3 degrees trim
spin = np.pi * d / 1000 * rpm_max / 60 / vn
w_ = .5 * Lo.RHO * vn ** 2 * d / 1000 * np.hypot(1.2, min(np.pi * spin, 3.)) / 1000      # drag 1.2; spin lift half the ideal 2 pi x spin ratio
Mc = w_ * span ** 2 / 8
bow = lambda e: (mt['rho'] + 1.01e-9) * np.pi / 4 * d ** 2 * e * (2 * np.pi * rpm_max / 60) ** 2 * span ** 2 / 8 / (1 - (rpm_max / f1) ** 2)
for e, tag in ((.1, 'shaft: mid-span at top speed, 0.1 mm run-out'), (.2, 'option: shaft with 0.2 mm run-out, top speed')):
    P.fos(tag, 'PEP', f'3/8 in propeller shaft takes cross-flow and its own bow between strut and hull at top speed, run-out {e} mm', 'closed form, simply supported span, Kt 2', 2 * W3(Mc + bow(e)), fat(Mc + bow(e)), 2.0, test='run-out below 0.1 mm on V-blocks', case=f'{span:.0f} mm span, {w_ * span:.0f} N cross-flow load')
Pe = np.pi ** 2 * mt['E'] * np.pi * d ** 4 / 64 / span ** 2
P.fos('shaft: buckling', 'PEP', '3/8 in propeller shaft does not buckle under full thrust', 'Euler, pinned ends', Tmax, Pe / Tmax, 3.0, 'N')
f_v = .2 * vn / (d / 1000)
P.lim('shaft: vortex shedding', 'PEP', '3/8 in propeller shaft: vortex shedding at top speed stays below the first bending mode', 'Strouhal 0.2 on the flow across the shaft', f_v, 'Hz', f'<= {.8 * f1 / 60:.0f} Hz (0.8 of the first mode)', .8 * f1 / 60 / f_v - 1, RUN)
q3 = 10.8e-6 * 40 * (geo['shaft_end'] - geo['block'])
P.d['data']['growth'] = dict(aft=10.8e-6 * 40 * geo['block'], fwd=q3)

# ================================================================== coupling and shear pin
CP = yaml.safe_load((ROOT / 'engineering/validation/propulsion/data/settings.yaml').read_text())['gear_choice']['shaftline']['coupling']
kd = np.array(CP['k_dyn'], float)
k_at = lambda q: float(np.interp(q / CP['rated_nm'], kd[:, 0], kd[:, 1]))
Ls = geo['shaft_end'] - geo['pin']


def tors(k, Jm=1., wf=1.):
    ks = mt['E'] / 2.6 * np.pi * d ** 4 / 32 / Ls
    K = np.array([[k * 1e3, -k * 1e3, 0], [-k * 1e3, k * 1e3 + ks, -ks], [0, -ks, ks]])
    w = np.sort(np.linalg.eigvals(np.linalg.solve(np.diag([J_m * Jm, 2e-2, J_p(pm_, Jwater * wf)]), K)).real)
    return float(np.sqrt(abs(w[1])) / 2 / np.pi)


def tgap(kc, kt, **k):
    a, b = tors(kc, **k), tors(kt, **k)
    return min(abs(a / (rpm_c / 60) - 1), abs(a / (z * rpm_c / 60) - 1)), abs(b / (z * rpm_t / 60) - 1), a, b


kc, kt = k_at(op['cruise 10 m/s']['Q']), k_at(op[TURN]['Q'])
g0 = tgap(kc, kt)
alt = {n: tgap(kc * q.get('k', 1), kt * q.get('k', 1), **{a: b for a, b in q.items() if a != 'k'}) for n, q in {'coupling 20 % stiffer': dict(k=1.2), 'coupling 20 % softer': dict(k=.8), 'rotor 30 % heavier': dict(Jm=1.3), 'rotor 30 % lighter': dict(Jm=.7),
       'water +40 %': dict(wf=1.4), 'water -40 %': dict(wf=.6)}.items()}
ok_ = lambda k: min(tgap(k, k)[:2]) >= .2                                      # softer, the mode meets shaft rate at 10 m/s; stiffer, it meets blade rate in turns
mid = 5 * round((kc + kt) / 10)
win = [next((k + 5 for k in range(mid, 10, -5) if not ok_(k)), 15), next((k - 5 for k in range(mid, 900, 5) if not ok_(k)), 900)]
wt = min(alt, key=lambda n: alt[n][1])
print('torsion D30', kc, kt, g0, {n: (round(v[0], 2), round(v[1], 2)) for n, v in alt.items()}, 'window', win)
P.d['data']['coupling'] = dict(k_cruise=kc, k_turn=kt, f_cruise=g0[2], f_turn=g0[3], gap_cruise=g0[0], gap_turn=g0[1], window=win, worst_turn=[wt, alt[wt][1]], worst_cruise=min(v[0] for v in alt.values()), rpm_cross=g0[3] * 60 / z)
RIP = 'phase-current ripple log during run-up'
P.lim('coupling: torsion at cruise', 'PEP', 'D30-L35 jaw coupling: twisting mode of the drive line stays clear of shaft and blade rate at 10 m/s', 'three-inertia chain, coupling stiffness at running torque', 100 * g0[0], '% gap', '>= 20 %', g0[0] / .2 - 1, RIP, f'mode {g0[2]:.0f} Hz')
P.lim('coupling: torsion in turns', 'PEP', f'D30-L35 jaw coupling: twisting mode stays clear of blade rate in {V_T:.0f} m/s turns', 'three-inertia chain, coupling stiffness at running torque', 100 * g0[1], '% gap', '>= 20 %', g0[1] / .2 - 1, RIP, f'mode {g0[3]:.0f} Hz, blade rate {z * rpm_t / 60:.0f} Hz')
P.lim('coupling: torsion in turns, worst input error', 'PEP', f'D30-L35 jaw coupling: the gap in {V_T:.0f} m/s turns survives any one wrong input', 'same, inputs varied one at a time', 100 * alt[wt][1], '% gap', '>= 20 %', alt[wt][1] / .2 - 1, RIP, wt)
pd = C_['shear_pin']['dia_mm']
plo, phi = (tt * np.pi / 4 * pd ** 2 * d / 1e3 for tt in (200., 260.))
Qe = np.hypot(Qmax, Tmax * d / 2 / 1e3)                                        # forward thrust also passes through the pin, along the shaft
PIN = 'break three pins on the bench'
P.fos('shear pin: running torque', 'PEP', '3 mm brass shear pin in the 3/8 in shaft holds twice the largest running torque and thrust', 'double shear at 200 MPa', Qe, plo / Qe, 2.0, 'N m', PIN, f'breaks between {plo:.1f} and {phi:.1f} N m')
P.lim('shear pin: breaks before the coupling', 'PEP', '3 mm brass shear pin breaks before the D30 coupling reaches its 15 N m limit', 'double shear at 260 MPa', phi, 'N m', f"<= {CP['max_nm']} N m", CP['max_nm'] / phi - 1, PIN)
neck = 1 - 16 / (3 * np.pi) * pd / d
P.fos('shear pin: shaft outlasts it', 'PEP', '3/8 in shaft with its 3 mm cross hole stays elastic when the shear pin breaks', 'closed form, section reduced by the hole', phi, .577 * mt['fy'] * np.pi * d ** 3 / 16 / 1e3 * neck / phi, 2.0, 'N m', PIN)
e_ = (C_['shear_pin']['len_mm'] - d) / 2
ps = phi * 1e3 / (d + e_) / (e_ * pd)
P.fos('shear pin: pocket in the hub', 'PEP', 'the pocket in the 6061 hub does not spread when the shear pin breaks', 'pin ends bearing on the pocket walls, against 1.5 x yield', ps, 1.5 * M.AL['fy'] / ps, 2.0, test=PIN)

# ================================================================== motor on its front plate
f_pl = RAW / 'mplate.step'
cq.exporters.export(CAD.motor_plate(0, bolts=False), str(f_pl))
x, c10, tri = step_mesh(f_pl, 7., 'mplate', refine=[(3, y, zz, 9, 2.5) for y in (-48, 48) for zz in (4, 30)])
t_pl = C_['motor_mount']['plate_mm']
dk = Deck('mplate').nodes(x)
dk.elements(c10, 'C3D10', 'E')
dk.iso('AL', M.AL['E'], M.AL['nu']).add('*SOLID SECTION, ELSET=E, MATERIAL=AL')
clamp = (np.abs(np.abs(x[:, 1]) - 48) < 7) & (np.min([abs(x[:, 2] - q) for q in (4, 30)], axis=0) < 7) & (x[:, 0] < .1)      # under the M5 bolt heads, on the angles behind the plate
dk.nset('FIX', np.where(clamp)[0])
ring = np.where((np.hypot(x[:, 1], x[:, 2]) > 21) & (np.hypot(x[:, 1], x[:, 2]) < 29) & (x[:, 0] > t_pl - .1))[0]          # motor bolts, 50 mm circle (to be measured on the motor)
f = np.zeros_like(x)
Wm, Tx = mm_ * 7 * G, phi * 1e3
Ty = Wm * Lm / 2
yz = x[ring][:, 1:]
f[ring, 2] -= Wm / len(ring)
f[ring, 0] += Ty * yz[:, 1] / (yz[:, 1] ** 2).sum()
rr = (yz ** 2).sum()
f[ring, 1] += -Tx * yz[:, 1] / rr
f[ring, 2] += Tx * yz[:, 0] / rr
dk.add('*BOUNDARY\nFIX,1,3\n*STEP\n*STATIC\n*CLOAD\n' + dk.forces(f) + '*NODE FILE\nU\n*EL FILE\nS\n*END STEP').run()
X, res = dk.frd()
vm = mises(res['STRESS'][0])
far = np.min([np.hypot(np.abs(X[:, 1]) - 48, X[:, 2] - q) for q in (4, 30)], axis=0) > 11
pk = np.nanmax(vm[far])
P.fos('motor plate: 7 g slam and jam torque', 'PEP', '6 mm 6061 motor plate carries the motor hanging in front of it through a 7 g slam and the torque that breaks the shear pin', 'ccx C3D10', pk, M.AL['fy'] / pk, 2.0, test='bench stall test', case=f'{Wm:.0f} N motor weight at 7 g, {phi:.0f} N m')
ub = res['DISP'][0][ring]
mp_plot = (X, tri, vm)
kz_p, kth_p = Wm / abs(ub[:, 2].mean()), Ty / abs(np.polyfit(x[ring][:, 2], ub[:, 0], 1)[0])
Mb_ = Wm * (Lm / 2 + 30) / 2 / (slot_z[1] - slot_z[0])                          # moment of the motor about the two bolts of one angle
pm6 = np.hypot(Mb_, Wm / 4 + phi * 1e3 / (2 * S['engine_bed_y_mm']) / 2) / (6 * 12)
P.fos('motor plate angles: M6 bolts in the engine beds', 'PEP', 'the two M6 bolts of each motor plate angle do not crush the engine beds in a 7 g slam', 'bolt group, against 0.8 x 0.11 rho d^-0.3 (Eurocode 5)', pm6, .8 * .11 * 440 * 6 ** -.3 / pm6, 2.0, test='bench stall test', case='both bolts through wood')
Im = mm_ / 1000 * (3 * (C_['motor']['dia_mm'] / 2) ** 2 + Lm ** 2) / 12
xf, ex_ = float(geo['x'](geo['face'])), rpm_c / 60


def rocking(H):
    k, mw = DL.bed_stiffness(H, D, geo['face'], (xf - 52, xf + 6))
    ks_ = [1 / (1 / p + 1 / q) for p, q in ((kz_p, k[0]), (kth_p, k[1]), (kz_p, k[2]), (kth_p, k[3]))]
    out = {}
    for wet in (1., .3, 0.):
        for pl, kk, kth, am in (('z', ks_[0], ks_[1], mw[0]), ('y', ks_[2], ks_[3], mw[1])):
            f = DL.lateral(line(pl, motor=dict(m=mm_ + 1000 * am * wet, I=Im, kz=kk, kth=kth)), 8)[0]
            f0 = DL.lateral(line(pl), 8)[0]
            out[wet, pl] = [float(q) for q in f if min(abs(q / f0 - 1)) > .01][:2] or [float(f[0])]
    return out, ks_


ROCK = {}
nof = [q for q in Hf.o['floor'][:2]]
for tag, HH, nm, cl in (('d', H, 'motor rocking on its plate, beds and webs', 'motor hanging from its front plate, webs as drawn'),
                        *([('f', Hf, 'option: beds to z 82 and back to the web, motor rocking', 'motor hanging from its front plate, engine beds raised to z 82 and run back to the thrust web')] if Hf is not H else []),
                        ('n', Hull(D, L, options(D, **(fix | dict(floor=nof)))), 'option: no motor web, motor rocking', 'motor hanging from its front plate, without the motor web')):
    rock, ks_ = rocking(HH)
    al = [q for v in rock.values() for q in v[:1]]
    lo, hi = min(al), max(al)
    gm = 0. if lo < ex_ < hi else min(abs(lo / ex_ - 1), abs(hi / ex_ - 1))
    print(nm, {k: np.round(v).tolist() for k, v in rock.items()}, 'gap', round(gm, 3), [f'{q:.3g}' for q in ks_])
    ROCK[nm] = dict(f={f'{a_} {b_}': v for (a_, b_), v in rock.items()}, gap=gm, k=ks_)
    P.lim(nm, 'PEP', f'{cl}: no rocking mode near shaft rate at 10 m/s, afloat or on the stand', 'shell-model stiffness and ccx plate stiffness in the coupled beam model, bottom fully wet to dry', 100 * gm, '% gap', '>= 20 % from shaft rate', gm / .2 - 1, 'tap test on the motor afloat and on the stand', f'{lo:.0f} to {hi:.0f} Hz, shaft rate {ex_:.0f} Hz')
P.d['data']['rocking'] = dict(cases=ROCK, kz_plate=kz_p, kth_plate=kth_p)
kd_ = ROCK['motor rocking on its plate, beds and webs']['k']
off = Ty / kd_[1] * (geo['face'] - geo['shaft_end'] + 15) + Wm / kd_[0]
P.lim('coupling misalignment in a 7 g slam', 'PEP', 'the jaw coupling accepts the movement of the motor in a 7 g slam', 'same stiffnesses', off, 'mm', '<= 0.4 mm for a moment (typical jaw coupling; check the bought part)', .4 / off - 1, 'dial gauge at the coupling with 125 N on the motor')

# ================================================================== rudder
r = D['propulsion']['rudder']
rx, _, rz = Y['rudder']
BK, SV = C_['rudder_bracket'], C_['servo']
Sp, th, ds, bh = r['span_mm'], r['thick_mm'], r['stock_mm'], r['boss_mm'][1]
fy_s = 1000.                                                                    # 17-4PH H1025
z_lo, z_up = BK['lug_z_mm'][0], BK['lug_z_mm'][1]
Z_s = np.pi * ds ** 3 / 32
blade, stock = CAD.rudder_blade(), CAD.rudder_stock()
holes = sorted({round(q.Center().z - rz) for q in stock.faces().vals() if q.geomType() == 'CYLINDER' and abs(q.BoundingBox().ylen - ds) < 1.5 and q.BoundingBox().zlen < 5})
s_ = cq.Workplane('XY', origin=(rx, 0, rz - bh + 2)).circle(ds / 2 + .05).extrude(z_lo + 8 - (rz - bh + 2))           # fills the 0.05 mm glue gap
for q in holes:
    s_ = s_.cut(cq.Workplane('XZ', origin=(rx, 30, rz + q)).circle(2.15).extrude(60))
f_b, f_s = RAW / 'rud_blade.step', RAW / 'rud_stock.step'
cq.exporters.export(blade, str(f_b)); cq.exporters.export(s_, str(f_s))
x, c10, tri = step_mesh([f_b, f_s], 6., 'rudder', refine=[(rx, 0, rz - bh / 2, 20, 1.8), (rx, 0, z_lo - 4, 10, 1.8)], glue=True, algo=1)
cen = x[c10[:, :4]].mean(1)
steel = (np.hypot(cen[:, 0] - rx, cen[:, 1]) < ds / 2 + .1) & (cen[:, 2] > rz - bh + 1.9)
ce, n, A = tri_geom(x, tri)
xc = (rx + r['chord_mm'] * r['balance'] - ce[:, 0]) / r['chord_mm']
wet = (ce[:, 2] < rz - .5) & (n[:, 1] < -.4) & (ce[:, 1] < 0) & (np.hypot(ce[:, 0] - rx, ce[:, 2] - 1e3) > 0)
F1 = 100.
tr = np.zeros((len(tri), 3)); w = np.maximum(1 - xc, 0) ** .7
tr[wet, 1] = w[wet] / (w[wet] * A[wet]).sum() * F1
dk = Deck('rudder').nodes(x)
k0 = dk.elements(c10[steel], 'C3D10', 'ST'); dk.elements(c10[~steel], 'C3D10', 'AL', k0)
dk.iso('SS', M.SS174['E'], M.SS174['nu']).iso('AA', M.AL['E'], M.AL['nu']).add('*SOLID SECTION, ELSET=ST, MATERIAL=SS\n*SOLID SECTION, ELSET=AL, MATERIAL=AA')
fx = np.where(x[:, 2] > z_lo - .01)[0]
dk.nset('FIX', fx)
dk.add('*BOUNDARY\nFIX,1,3\n*STEP\n*STATIC\n*CLOAD\n' + dk.forces(tri_load(x, tri, tr)) + '*NODE FILE\nU\n*EL FILE\nS\n*END STEP').run()
X, res = dk.frd()
sig = res['STRESS'][0]
vm = mises(sig)                                                                 # nodal averages; the shared surface mixes both metals, so each metal is read just off it
rad, zb = np.hypot(X[:, 0] - rx, X[:, 1]), X[:, 2] - rz
inst = (rad < ds / 2 + .3)
reg = {'stock below the bracket': inst & (zb > 1) & (zb < z_lo - rz - 3), 'stock at the cross holes': (rad < ds / 2 - .3) & (zb < 0), 'boss': (rad > ds / 2 + .8) & (rad < r['boss_mm'][0] / 2 + .5) & (zb < 0) & (zb > -bh), 'blade': (zb < -bh - .5)}
RU = {k: float(np.nanmax(vm[q])) for k, q in reg.items()}
Mtop = F1 * (z_lo - rz + Sp / 2)
near = np.abs(zb - 15) < 2.
P.verify('Rudder stock bending 10 mm below the bracket: ccx C3D10, steel stock glued into the 6061 blade, against beam theory', 'Mc/I', np.nanmax(np.abs(sig[near & inst, 2])), F1 * (15 + Sp / 2) / Z_s, 12)
u_tip = float(np.nanmax(np.abs(res['DISP'][0][:, 1])))
P.d['data']['rudder'] = dict(per_100N=RU, tip=u_tip, holes=holes, nodes=len(x))
print('rudder per 100 N', RU, 'tip', u_tip, 'holes', holes, 'elements steel', steel.sum(), 'of', len(steel))
rud_plot = (X, tri, vm)
JB = 'side pull at blade mid-span to 2x'
ar = Sp / r['chord_mm']
lim_ = {}
for v in (8., 10., 12.):                                                        # rudder angle as ArduPilot limits it: full angle shrinks as 1/speed above MOT_SPD_SCA_BASE 6.5 m/s in software/ardupilot/pep.param
    ang = min(float(r.get('full_deg', 30)), 30 * 6.5 / v)
    cl_ = min(np.radians(ang) * 1.8 * np.pi * ar / (np.sqrt(ar ** 2 + 4) + 1.8), 1.1)
    F_ = Lo.rudder_force(r, v, cl_)[0]
    lim_[v] = dict(angle=ang, cl=cl_, F=F_, torque={cp: F_ * (cp - r['balance']) * r['chord_mm'] / 1000 for cp in (.25, .35)})
P.d['data']['rudder_limited'] = lim_
for v in (10., 12.):
    F, cl = Lo.rudder_force(r, v)
    k = F / F1
    Fl = lim_[v]['F'] / F1
    P.fos(f'rudder stock below the bracket, {v:.0f} m/s', 'PEP', f'12 mm rudder stock in 17-4PH H1025 holds a hard-over rudder at {v:.0f} m/s', 'closed form, 1000 MPa yield', F * (z_lo - rz + Sp / 2) / Z_s, fy_s * Z_s / (F * (z_lo - rz + Sp / 2)), 2.0, test='mill certificate, then ' + JB, case=f'{F:.0f} N')
    P.fos(f'rudder stock at the cross bolt, {v:.0f} m/s', 'PEP', f'rudder stock does not bend at the M4 cross hole inside the blade, hard over at {v:.0f} m/s', 'ccx C3D10, bonded, open holes, 1000 MPa yield', k * RU['stock at the cross holes'], fy_s / (k * RU['stock at the cross holes']), 2.0, test=JB, case=f'holes at {holes} mm from the blade top')
    P.fos(f'rudder boss round the stock, {v:.0f} m/s', 'PEP', f'the 18 mm boss of the 6061 rudder blade does not open round the stock, hard over at {v:.0f} m/s', 'ccx C3D10, 240 MPa yield', k * RU['boss'], 240 / (k * RU['boss']), 2.0, test=JB)
    P.fos(f'rudder blade below the boss, {v:.0f} m/s', 'PEP', f'6061 rudder blade does not bend below its boss, hard over at {v:.0f} m/s', 'ccx C3D10, 240 MPa yield', k * RU['blade'], 240 / (k * RU['blade']), 2.0, test=JB)
    if 240 / (k * RU['blade']) < 2:
        P.fos(f'rudder blade below the boss, {v:.0f} m/s with the autopilot limit', 'PEP', f'6061 rudder blade does not bend at {v:.0f} m/s with the rudder angle that the autopilot allows', 'ccx C3D10, 240 MPa yield', Fl * RU['blade'], 240 / (Fl * RU['blade']), 2.0, test=JB, case=f"{lim_[v]['angle']:.0f} degrees")
Ft = SV['torque_nm'] * 1e3 * SV['ratio'] / SV['tiller_r_mm']
Lt = SV['pushrod_z_mm'] - z_up - BK['lug_mm']
s_ = np.hypot(Ft * Lt / Z_s, np.sqrt(3) * SV['torque_nm'] * 1e3 * SV['ratio'] / (2 * Z_s))
P.fos('rudder stock above the bracket, servo stalled', 'PEP', f'{Lt:.0f} mm of free rudder stock below the tiller does not bend when the servo stalls', 'closed form, 1000 MPa yield', s_, fy_s / s_, 2.0, test='stall the servo against a locked rudder', case=f'{Ft:.0f} N on the tiller')
Ft_ = lim_[10.]['torque'][.35] * 1e3 / SV['tiller_r_mm']
slack = np.degrees(Ft_ * Lt ** 3 / 3 / M.SS174['E'] / (np.pi * ds ** 4 / 64) * (1 + (z_up - z_lo) / Lt) / SV['tiller_r_mm'])
P.lim('rudder angle lost to the free stock', 'PEP', 'bending of the free rudder stock below the tiller costs little rudder angle at 10 m/s', 'cantilever over the two bushes', slack, 'deg', '<= 1.5 deg', 1.5 / slack - 1, 'dial gauge on the tiller with 60 N on the push rod')
net = (ROOT / 'pep/electrical/netlist.yaml').read_text()
vs = float(re.search(r'servo[^"\n]*set to ([\d.]+) V|set to ([\d.]+) V, servo', net).expand(r'\1\2'))
SERVO = np.interp(vs, [6., 8.4], [35, 45]) * .0981                             # N m; maker's page: 35 kg cm at 6 V, 45 at 8.4 V, rated for 6.0 to 8.4 V only
P.lim('rudder servo supply voltage', 'PEP', 'PEP rudder servo is fed inside the 6.0 to 8.4 V its maker allows', 'supply in pep/electrical/netlist.yaml against the maker page of the SER0062', vs, 'V', '6.0 to 8.4 V', min(vs / 6 - 1, 8.401 / vs - 1), 'spring-scale test at the tiller')
for v, nm, Tq in ((12., 'stalled rudder at 12 m/s', Lo.rudder_force(r, 12.)[0] * (.35 - r['balance']) * r['chord_mm'] / 1000), ):
    lm = .6 * SERVO * SV['ratio']
    P.lim('rudder servo torque at 12 m/s', 'PEP', 'steering servo can hold a stalled rudder at 12 m/s', 'centre of pressure at 35 % chord when stalled', Tq, 'N m', f"<= 60 % of the servo through the 1:{SV['ratio']} linkage ({lm:.1f} N m at {vs:.1f} V)", lm / Tq - 1, 'spring-scale test at the tiller')
# rudder on its stock as a beam in water
al, ss = M.AL, M.SS174
cw = r['chord_mm']
wat = 1.0e-9 * np.pi / 4 * cw ** 2                                              # water moving with the blade, tonne per mm
sec_b = dict(E=al['E'], G=al['E'] / 2.66, A=.68 * cw * th, Iy=.0388 * cw * th ** 3, Iz=.036 * cw ** 3 * th, J=.14 * cw * th ** 3 * .9, c=th / 2, rho=al['rho'] + wat / (.68 * cw * th))
b = Beam()
bu = [q + BK['lug_mm'] / 2 for q in BK['lug_z_mm']]
n_ = [b.node(0, 0, q) for q in (rz - Sp, rz - bh, rz, bu[0], bu[1], SV['pushrod_z_mm'])]
b.line(n_[0], n_[1], 8, sec_b, up=(0, 1, 0))
sc_ = tube(ss['E'], ss['E'] / 2.6, ss['rho'], ds)
Ic = np.pi * ds ** 4 / 64 + sec_b['Iy'] * al['E'] / ss['E']
b.line(n_[1], n_[2], 4, dict(sc_) | dict(Iy=Ic, Iz=Ic, rho=(ss['rho'] * np.pi / 4 * ds ** 2 + sec_b['rho'] * sec_b['A']) / sc_['A']))
for p_, q_, k_ in ((2, 3, 2), (3, 4, 4), (4, 5, 6)):
    b.line(n_[p_], n_[q_], k_, sc_)
for q in (n_[3], n_[4]):
    b.spring(q, None, [2e4, 2e4, 2e4 if q == n_[3] else 0, 0, 0, 0])            # polymer bushes in the bracket, transom behind
b.mass(n_[5], 5e-5); b.build()
idx = np.arange(6 * len(b.X)).reshape(-1, 6)
fr, U_ = b.modes(np.setdiff1d(idx.ravel(), np.r_[idx[:, 1], idx[:, 3]]), 3)
br = {'cruise': z * rpm_c / 60, 'turn': z * rpm_t / 60}
gr = {k_: clear(fr, 1, 60 * v_) for k_, v_ in br.items()}
slope = Lo.rudder_force(r, 10., 1.)[0] * 1.8 * np.pi * ar / (np.sqrt(ar ** 2 + 4) + 1.8)       # N per rad at 10 m/s
m_ef = sec_b['rho'] * sec_b['A'] * Sp / 2.5
print('rudder modes', np.round(fr, 1), 'blade rates', br, gr)
tipy = [abs(U_[6 * n_[0] + 1, i]) / (abs(U_[1::6, i]).max()) for i in range(len(fr))]
P.d['data']['rudder_mode'] = dict(f=fr.tolist(), gap=gr, tip_share=[float(q) for q in tipy])
for k_, nm in (('cruise', '10 m/s'), ('turn', f'{V_T:.0f} m/s turns')):
    P.lim(f'rudder bending mode, {nm}', 'PEP', f'rudder: no sideways bending mode near blade rate of the propeller ahead of it, {nm}', 'beam FEA with the water that moves along', 100 * gr[k_], '% gap', '>= 20 % from blade rate', gr[k_] / .2 - 1, 'tap test on the rudder in water, accelerometer on the tiller in the run-up', f"modes {', '.join(f'{q:.0f}' for q in fr)} Hz, blade rate {br[k_]:.0f} Hz")
zeta = slope / 1e4 / (2 * 2 * np.pi * fr[0] * m_ef)                             # lift slope damps the sideways motion: F = slope x v / V, V in mm/s
dyn = .10 * Lo.rudder_force(r, 10.)[0] / (2 * zeta) * (z_lo - rz + Sp / 2) / Z_s
P.fos('rudder shaken on its mode', 'PEP', 'rudder stock survives blade-rate shaking right on its bending mode at 10 m/s', '10 % of the hard-over force (assumed), damping from the lift slope, Kt 2, 200 MPa endurance', 2 * dyn, 200 / (2 * dyn), 2.0, test='accelerometer on the tiller in the run-up', case=f'amplified {1 / (2 * zeta):.1f} times')
# bracket: four M6 tapped into the backing plate
F, _ = Lo.rudder_force(r, 12.)
yb, zz = BK['bolts_yz_mm'][0][0], [q[1] for q in BK['bolts_yz_mm']]
zc = np.mean(zz)
Tb, Vb = F * abs(rx) / (2 * 2 * yb), F / 4 + F * (zc - rz + Sp / 2) / (4 * np.hypot(yb, zz[1] - zc))
sb = np.sqrt((Tb / 20.1) ** 2 + 3 * (Vb / 20.1) ** 2)
P.fos('rudder bracket bolts, 12 m/s', 'PEP', 'four M6 A2-70 bolts hold the rudder bracket on the transom at 12 m/s', 'bolt group, closed form', sb, 450 / sb, 3.0, test=JB, case=f'{Tb:.0f} N tension and {Vb:.0f} N shear per bolt')
bp = BK['backing_mm']
s_th = Tb / (np.pi * 5.35 * bp[0] * .5)
P.fos('rudder bracket: threads in the backing plate', 'PEP', 'M6 threads do not strip out of the 6 mm backing plate', 'half of the thread cylinder against 0.577 x 240 MPa', s_th, .577 * 240 / s_th, 3.0, test=JB)
pc = 2 * Tb / (bp[1] / 2 * bp[2])
P.fos('transom under the backing plate', 'PEP', 'transom plywood does not crush under the 70 x 110 x 6 mm backing plate', 'pressure over half the plate against 4 MPa', pc, 4 / pc, 3.0, test=JB)

# ================================================================== stowage: straps, trays, bearers
BE = S['bearers']
pay, bat = C_['payload_block']['mass_kg'], C_['battery']['mass_kg'] * len(Y['battery'])
sets = {}
for nm, (l_, w_i, mass), pts in (('payload block', (C_['payload_block']['l_mm'], C_['payload_block']['w_mm'], pay + .12), Y['payload'][:1]), ('battery stack', (C_['battery']['l_mm'], C_['battery']['w_mm'], bat), Y['battery'][:1]),
                                 ('power box', (C_['power_box']['l_mm'], C_['power_box']['w_mm'], C_['power_box']['mass_kg']), [Y['power_box']])):
    x_, y_ = pts[0][:2]                                                        # bearers under the plan outline of the item
    sets[nm] = (mass, [q for q in BE if abs(q[0] - x_) < l_ / 2 and q[2] > y_ - w_i / 2 and q[1] < y_ + w_i / 2], pts[0][2])
print({k: [q[:3] for q in v[1]] for k, v in sets.items()})
SW, SH = S['straps']['slot_mm']
LAP = {'payload block': 35.}                                                    # 75 mm tape at the payload bearers, 50 mm elsewhere


def lap(x_, y_, w):
    """Mean tape lap on a bearer [mm]: where a strap slot sits low, tape only fits between skin and slot."""
    v = np.full(len(y_), w)
    for _, ys, zs, _, _, _, xs in S['straps']['loops']:
        if x_ in xs:
            v = np.where(np.abs(y_ - ys) < SW / 2, np.minimum(w, [max(zs - SH / 2 - CAD.inner_z(abs(q), x_), 0) for q in y_]), v)
    return float(np.mean(v))


STO = {}
for nm, (mass, be, zc) in sets.items():
    tw, t22 = 9e9, 9e9
    te, worst, area = 12. + 2 * 6., 0., 0.                                      # 12 mm bearer plus the lean part of two fillets
    for x_, y0, y1, tz in be:
        y_ = np.linspace(y0, y1, 41); h_ = np.clip(tz - np.array([CAD.inner_z(abs(q), x_) for q in y_]), 0, None)
        ln = (y1 - y0) / np.cos(L.BETA)
        V = 5 * mass * G / len(be)                                             # shear at the top edge of each bearer; the tray keeps both tops level but is not counted on to hold them upright
        mo = V * h_.max() / ln                                                 # N mm per mm of joint at the deepest part
        worst = max(worst, V / ln / te + 0 * mo, (V / ln / te) / 1.0 + mo * 6 / te ** 2 / .5, )
        tp_ = mo / 12.4                                                        # tape on both faces
        f_t = lambda w: min(1 / (tp_ / lap(x_, y_, w) + V / ln / te), 200 * .2 / max(tp_, 1e-9))
        tw, t22 = min(tw, f_t(LAP.get(nm, 22.))), min(t22, f_t(22.))
        area += ln * te
        STO[nm] = dict(mass=mass, h=float(h_.max()), h_min=float(h_.min()), taped=tw, taped22=t22, fillet=1 / worst, invert=.5 / (3 * mass * G / area), slide=5 * mass * G)
print('stowage', STO)
P.d['data']['retention'] = STO
# straps as drawn: fore and aft through a slot in both bearers and over the item. Upside down, each end pulls straight from the slot to the top edge of the item
MSS = {'payload': pay + .15, 'packs': bat, 'case': C_['power_box']['mass_kg'] / 2}
SB, SW_ = 900., .5 * .6 * 62                                                   # breaking load of webbing and buckle [N], bending strength of plywood on edge [MPa]: half the layers at 60 % of the mean
STR_ = {}
for nm, y_, zs, x0, x1, top, xs in S['straps']['loops']:
    ms = next(v for k, v in MSS.items() if nm.startswith(k))
    ang_ = min(np.arctan2(top - zs, abs(xb - xe) - 6) for xb, xe in ((min(xs), x0), (max(xs), x1)))
    T = 3 * ms * G / 2 / np.sin(ang_)
    for xb in xs:
        h_ = min(q[3] for q in BE if q[0] == xb and q[1] <= y_ <= q[2]) - zs - SH / 2       # wood above the slot
        STR_[nm, xb] = dict(T=T, angle=float(np.degrees(ang_)), above=h_, bend=T * SW / 8 / (12 * h_ ** 2 / 6),        # the 25 mm webbing spreads the load over the 28 mm slot; ends taken as free to turn
                            below=zs - SH / 2 - max(CAD.inner_z(abs(y_) + sg * SW / 2, xb) for sg in (1, -1)), half=3 * ms * G)
print('straps', STR_)
P.d['data']['straps'] = {f'{k[0]} at x {k[1]}': v for k, v in STR_.items()}
w_t, w_b = max(STR_, key=lambda k: STR_[k]['T']), max(STR_, key=lambda k: STR_[k]['bend'])
P.fos('stowage: straps, inverted 3 g', 'PEP', f'the straps hold payload, packs and power box in an inverted boat at 3 g; the {w_t[0]} strap works hardest', 'closed form, strap straight from the slot to the top edge of the item', STR_[w_t]['T'], SB / STR_[w_t]['T'], 3., 'N', 'hang three times the strap load on a bought strap and buckle',
      f"strap at {STR_[w_t]['angle']:.0f} degrees; {SB:.0f} N breaking load of webbing and buckle, as design.yaml asks for")
P.fos('stowage: wood above the strap slots, inverted 3 g', 'PEP', f'the {STR_[w_b]["above"]:.0f} mm of plywood above a strap slot does not break in an inverted boat at 3 g', 'closed form, strip across the 28 mm slot, ends free to turn, load spread by the webbing', STR_[w_b]['bend'], SW_ / STR_[w_b]['bend'], 2., 'MPa', 'hang three times the strap load on one bearer', f'{w_b[0]} strap, bearer at x {w_b[1]}')
for k, lb, req, unit, tst in (('invert', 'the bearers under the {n} stay glued to the bottom in an inverted boat at 3 g', 3., 'MPa', 'turn the loaded boat over'),
                           ('taped', 'the bearers under the {n} stay upright in a 5 g collision, glass tape on both faces, 75 mm wide at the payload bearers', 3., 'N', '5 g pull on the tray')):
    nm = min(STO, key=lambda q: STO[q][k])
    q = STO[nm]
    val = {'invert': .5 / q['invert'], 'taped': q['slide']}[k]
    P.fos({'invert': 'stowage: bearer glue line, inverted 3 g', 'taped': 'stowage: taped bearers, 5 g collision'}[k], 'PEP', 'worst of payload, batteries and power box: ' + lb.format(n=nm), 'closed form', val, q[k], req, unit, tst, case=nm)
nm = min(STO, key=lambda q: STO[q]['fillet'])
n2 = min(STO, key=lambda q: STO[q]['taped22'])
P.fos('option: bearers with 50 mm tape, cut out at the strap slots, 5 g collision', 'PEP', f'the bearers under the {n2} stay upright in a 5 g collision with 50 mm tape on both faces', 'closed form', STO[n2]['slide'], STO[n2]['taped22'], 3., 'N', '5 g pull on the tray', n2)
P.fos('option: bearers with fillets only, 5 g collision', 'PEP', f'the bearers under the {nm} stay upright in a 5 g collision with fillets and no tape', 'closed form', STO[nm]['slide'], STO[nm]['fillet'], 3., 'N', '5 g pull on the tray', nm)

P.save()

# ================================================================== figures
p = plt()
fig, ax = p.subplots(1, 2, figsize=(11.6, 3.6), gridspec_kw=dict(wspace=.28))
for i, (nm, r_) in enumerate(((f'top speed, {V_M:.1f} m/s', rpm_max), ('10 m/s', rpm_c), (f'{V_T:.0f} m/s turns', rpm_t))):
    x0 = z * r_ / 60
    ax[0].barh(i, .4 * x0, left=.8 * x0, height=.5, color='#e3e3e3', zorder=1); ax[0].plot([x0, x0], [i - .25, i + .25], color=C['ink2'], lw=1.4, zorder=2)
for pl, col, lb in (('y', C['blue'], 'sideways'), ('z', C['orange'], 'vertical')):
    for j, q_ in enumerate(DL.lateral(line(pl), 5)[0]):
        if q_ < 350:
            ax[0].axvline(q_, color=col, lw=2, zorder=3, label=lb if j == 0 else None)
ax[0].axvline(rpm_max / 60 * 1.2, color=C['ink'], ls='--', lw=1); ax[0].text(rpm_max / 60 * 1.2 - 3, 2.5, '1.2 x top\nshaft rate', fontsize=8, ha='right', va='center')
ax[0].set_xlim(0, 350); ax[0].set_ylim(-.5, 2.7); ax[0].set_yticks(range(3), [f'top speed\n{V_M:.1f} m/s', '10 m/s', f'{V_T:.0f} m/s turns'], fontsize=8); ax[0].grid(axis='y', visible=False); ax[0].set_xlabel('frequency [Hz]; grey: blade rate and 20 % each side'); ax[0].set_title('3/8 in shaft: bending modes', fontsize=10)
ax[0].legend(loc='upper center', bbox_to_anchor=(.5, -.2), ncol=2, fontsize=8)
ks = np.geomspace(20, 900, 60)
ax[1].semilogx(ks, [tors(k) for k in ks], color=C['blue'], label='twisting mode')
for r_, o_, nm in ((rpm_t, z, f'blade rate, {V_T:.0f} m/s turns'), (rpm_c, 1, 'shaft rate, 10 m/s'), (rpm_c, z, 'blade rate, 10 m/s')):
    x0 = o_ * r_ / 60
    ax[1].axhspan(.8 * x0, 1.2 * x0, color='#e3e3e3', zorder=0); ax[1].text(850 if o_ == 1 else 21, x0, nm, fontsize=8, va='center', ha='right' if o_ == 1 else 'left', color=C['ink2'])
ax[1].scatter([kt, kc], [g0[3], g0[2]], s=52, color=C['orange'], zorder=4, label='D30 coupling, turns and 10 m/s')
ax[1].set_xticks([20, 50, 100, 200, 400, 800], ['20', '50', '100', '200', '400', '800']); ax[1].minorticks_off()
ax[1].set_ylim(30, 250); ax[1].set_xlabel('coupling stiffness [N m/rad]'); ax[1].set_ylabel('frequency [Hz]'); ax[1].set_title('Twisting mode against coupling stiffness', fontsize=10)
ax[1].legend(loc='upper center', bbox_to_anchor=(.5, -.2), ncol=2, fontsize=8)
fig.savefig(FIGS / 'pep_driveline_modes.png')      # name that pep/competition/white-paper.md links to
fig.savefig(FIGS / 'pep_shaft_line.png'); p.close(fig)

fig = p.figure(figsize=(9, 3.7))
for i, ((X, tri, vm), t, el, k) in enumerate(((rud_plot, 'Rudder, hard over at 10 m/s', (12, -60), Lo.rudder_force(r, 10.)[0] / F1), (mp_plot, 'Motor plate, 7 g slam and jam', (18, -28), 1.))):
    ax = fig.add_subplot(1, 2, i + 1, projection='3d')
    vv = vm * k
    fv = np.nanmean(np.where(np.isfinite(vv[tri[:, :3]]), vv[tri[:, :3]], np.nan), 1)
    pc = surf3d(ax, X, tri[:, :3], fv, np.nanquantile(fv, .99))
    ax.view_init(*el); ax.set_box_aspect(np.maximum(np.ptp(X, axis=0), 1), zoom=1.15)
    cb = fig.colorbar(pc, ax=ax, shrink=.6, pad=.02); cb.outline.set_visible(False); cb.set_label('von Mises [MPa], capped at the top', fontsize=8)
    ax.set_title(t, fontsize=9)
fig.savefig(FIGS / 'pep_rudder_motor_plate.png'); p.close(fig)
P.note('Motor rotor inertia, bush stiffness (50 kN/mm each), 3 % damping and the blade-rate side force (10 % of thrust) are estimates; whirl and torsion results move with them. A run-up with an accelerometer closes both.')
P.note('Brass pin strength (200 to 260 MPa), weld yield (170 MPa), strap strength (900 N asked for) and the glass-tape lap are handbook-type values from memory; break three pins and pull one rudder to close them.')
P.save()
