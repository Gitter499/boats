"""PEP propeller: blade FEA with thrust, torque and centrifugal load, then strength and fatigue for the candidate materials."""
import numpy as np
import cadquery as cq
from lib.common import *
from lib import loads as Lo, materials as M
from lib.ccx import Deck, step_mesh, tri_load, tri_geom, mises, principal
from navarch.drivetrain import prop_operating_point as pop
sys.path.insert(0, str(ROOT / 'shared/cad'))
from propeller import propeller

P = Part('30_prop')
D, L = pep()
pr = D['propulsion']['prop']
d, Z, R = pr['d_mm'], pr['z'], pr['d_mm'] / 2
R_ = lambda v: float(np.interp(v, *np.array(D['hydro']['resistance']).T))
q = lambda T, v: pop(T, v, d / 1000, pr['p_d'], pr['ear'], Z, Lo.RHO)
Tm = float(D['propulsion']['thrust_max_n'])
CASES = {'full thrust 5 m/s': (Tm, 5.), 'cruise 10 m/s': (R_(10), 10.), 'top 12 m/s': (R_(12), 12.)}
OPS = {k: dict(T=T, v=v, rpm=q(T, v)['rpm'], Q=q(T, v)['torque']) for k, (T, v) in CASES.items()}

# one blade on the hub: same chord, a third of the area ratio
st = RAW / 'blade.step'
PK = {b: pr[a] for a, b in (('hub_d_mm', 'hub_d'), ('hub_l_mm', 'hub_l'), ('camber', 'camber'), ('t_scale', 't_scale'), ('pitch_root', 'pitch_root'), ('pitch_tip', 'pitch_tip')) if a in pr}
cq.exporters.export(propeller(d=d, pitch_ratio=pr['p_d'], ear=pr['ear'] / Z, z=1, bore=float(D['components']['shaft']['dia_mm']), **PK), str(st))
hub = PK.get('hub_d', 30.) / 2


def fea(h, hr):
    x, c, tri = step_mesh(st, h, 'blade', refine=[(0, 0, hub + 3, 13, hr)])
    ce, n, A = tri_geom(x, tri)
    r = np.hypot(ce[:, 1], ce[:, 2])
    bl = (r > hub + .6) & (ce[:, 2] > 0)
    # lifting face looks aft (-x): water pushes the blade forward
    w = lambda r: np.sqrt(np.clip(1 - (r / R), 0, 1)) * (r / R)
    s = bl & (n[:, 0] < -.05)
    W = (w(r[s]) * A[s]).sum()
    dk = Deck('blade').nodes(x)
    dk.elements(c, 'C3D10', 'E')
    dk.iso('PL', 2500., .38, 1.17e-9).add('*SOLID SECTION, ELSET=E, MATERIAL=PL')
    rr = np.hypot(x[:, 1], x[:, 2])
    dk.nset('FIX', np.where((rr < D['components']['shaft']['dia_mm'] / 2 + .05) | (x[:, 0] > x[:, 0].max() - .01))[0])
    dk.add('*BOUNDARY\nFIX,1,3')
    # unit loads: 100 N thrust, 1 N m torque, 100 rad/s spin; every operating point is a linear sum
    tr = np.zeros((len(tri), 3))
    tr[s, 0] = 100 / Z * w(r[s]) / W
    F = [tri_load(x, tri, tr)]
    wt = w(r[s]) / r[s]
    tt = 1e3 / Z * wt / (wt * A[s] * r[s]).sum()
    ty, tz = -ce[s, 2] / r[s], ce[s, 1] / r[s]
    sg = -np.sign((n[s, 1] * ty + n[s, 2] * tz) @ A[s])                        # torque reaction pushes on the pressure face
    tr = np.zeros((len(tri), 3))
    tr[s, 1], tr[s, 2] = sg * tt * ty, sg * tt * tz
    F.append(tri_load(x, tri, tr))
    out = '*NODE FILE\nU\n*EL FILE\nS\n*END STEP'
    for f in F:
        dk.add('*STEP\n*STATIC\n*CLOAD, OP=NEW\n' + dk.forces(f) + out)
    dk.add('*STEP\n*STATIC\n*CLOAD, OP=NEW\n1,1,0.\n*DLOAD\nE,CENTRIF,10000.,0.,0.,0.,1.,0.,0.\n' + out)
    dk.add('*STEP\n*FREQUENCY\n4\n*NODE FILE\nU\n*END STEP')
    dk.run()
    X, res0 = dk.frd()
    res = dict(STRESS=[], DISP=res0['DISP'][3:])
    for o in OPS.values():                                                      # hydrodynamic, then centrifugal
        om = 2 * np.pi * o['rpm'] / 60
        res['STRESS'] += [o['T'] / 100 * res0['STRESS'][0] + o['Q'] * res0['STRESS'][1], (om / 100) ** 2 * res0['STRESS'][2]]
        if 'U0' not in res:
            res['U0'] = o['T'] / 100 * res0['DISP'][0] + o['Q'] * res0['DISP'][1]
    return x, c, tri, X, res, dk.freqs(), (ce, n, A, r, bl, s)


def fea_(h, hr):
    """fea, with a slightly finer mesh when the mesher leaves a folded element."""
    for k in (1, .96, .92, .88):
        try:
            return fea(h * k, hr * k)
        except RuntimeError as e:
            if 'jacobian' not in str(e): raise
            print(f'folded element at {h * k:.2f} mm, next mesh', flush=True)
    raise RuntimeError('no sound mesh')


meshes = [fea_(7., 1.9), fea_(6., 1.3)]


def peak(m, i):
    X, S = m[3], m[4]['STRESS'][i]
    r = np.hypot(X[:, 1], X[:, 2])
    k = (r > hub + 2.0) & (X[:, 2] > 0)                                       # outside the unfilleted blade-to-hub corner
    s1 = principal(S)
    s1 = s1.max(1) if s1.ndim > 1 else s1
    return dict(s1=float(np.nanmax(s1[k])), sx=float(np.nanmax(S[k, 0])), vm=float(np.nanmax(mises(S)[k])))


pk = [[peak(m, i) for i in range(6)] for m in meshes]
x, c, tri, X, res, fr, (ce, n, A, rc, bl, s) = meshes[1]
P.verify('Propeller blade mesh, 1.9 to 1.3 mm at the root, peak principal stress 2 mm above the hub', 'finer mesh', pk[0][0]['s1'], pk[1][0]['s1'], 10)
# hand check: bending at the root section
o = OPS['full thrust 5 m/s']
w = lambda r: np.sqrt(np.clip(1 - r / R, 0, 1)) * r / R
rq = hub + 2.0
cc = lambda r: np.interp(r / R, np.linspace(.2, 1, 9), [1.633, 1.832, 2.0, 2.12, 2.186, 2.168, 2.05, 1.7, .75]) * d * pr['ear'] / Z
g = np.linspace(rq, R, 200)
wA = w(g) * cc(g)
Mt = o['T'] / Z * (wA * (g - rq)).sum() / wA.sum()
Mq = o['Q'] * 1e3 / Z * (wA / g * (g - rq)).sum() / wA.sum()
phi = np.arctan2(pr['p_d'] * d, 2 * np.pi * rq)
t = max(d * np.interp(rq / R, [.15, 1.], [.075, .018]) * .62 * PK.get('t_scale', 1.), 1.6)
Mb = Mt * np.cos(phi) + Mq * np.sin(phi)
sb = Mb / (.11 * cc(rq) * t ** 2 * .9)                                         # airfoil section modulus about 0.1 c t^2
P.verify('Propeller blade root stress against beam theory (Taylor type)', 'M / (0.10 c t2)', pk[1][0]['s1'], sb, 35)
print('hand', Mt, Mq, np.degrees(phi), t, cc(rq), sb, 'FEA', pk[1])

# ---- cyclic part: the shaft is inclined, so each blade meets a changing angle of attack once per turn
v = 10.
o = OPS['cruise 10 m/s']
om = 2 * np.pi * o['rpm'] / 60
r7 = .7 * R / 1000
beta = np.arctan2(v, om * r7)
Wr = np.hypot(v, om * r7)
da = v * np.sin(np.radians(D['propulsion']['shaft_angle_deg'])) * np.sin(beta) / Wr
Ab = pr['ear'] * np.pi / 4 * (d / 1000) ** 2 / Z
AR = (R - hub) / 1000 / (Ab / ((R - hub) / 1000)) * 1.0
a_ = 2 * np.pi * AR / (AR + 2) * .8                                             # finite span, unsteady lag
dL = .5 * Lo.RHO * Wr ** 2 * Ab * a_ * da
Lm = o['T'] / Z / np.cos(beta)
ratio = dL / Lm
print(f'inclined flow: +-{np.degrees(da):.1f} deg, blade load {Lm:.0f} +- {dL:.0f} N')
P.d['data']['wake'] = dict(dalpha_deg=float(np.degrees(da)), mean_N=float(Lm), amp_N=float(dL))

# ---- materials
S_ = {k: (pk[1][2 * i], pk[1][2 * i + 1]) for i, k in enumerate(OPS)}
MAT = {
    'PETG, printed': {**M.PRINT['PETG'], 'printed': 1}, 'ASA, printed': {**M.PRINT['ASA'], 'printed': 1},
    'PA6-CF, printed, water-soaked': {**M.PRINT['PA6-CF wet'], 'printed': 1},
    'Tough resin (SLA)': dict(E=2000., rho=1.17e-9, fy=40., fz=36., k=.75, fat=6.0, printed=1, note='typical values, no data sheet read'),
    'ABS, injection moulded (purchased)': dict(E=2200., rho=1.05e-9, fy=40., fz=40., k=.85, fat=8.0, printed=0, note='typical values, no data sheet read'),
    '6061-T6, CNC': dict(E=68900., rho=2.7e-9, fy=240., fz=240., k=1., fat=50., printed=0, note='half the dry fatigue strength, for fresh water'),
    '316L, printed metal': dict(E=185000., rho=7.9e-9, fy=400., fz=350., k=.85, fat=90., printed=0, note='typical laser-powder-bed values, fatigue cut for as-printed skin and water'),
    'Manganese bronze, cast': dict(E=105000., rho=8.3e-9, fy=190., fz=190., k=.9, fat=60., printed=0, note='typical casting values'),
}
rows = []
xt = np.hypot(X[:, 1], X[:, 2])
U0 = res['U0']
tip = xt > .97 * R
sl = (np.abs(xt - .7 * R) < 1.5) & (X[:, 2] > 0) & np.isfinite(U0[:, 0])
# blade twist at 0.7R: rotation about the radial axis that best fits the displacement of the slice
y_, x_ = X[sl, 1] - X[sl, 1].mean(), X[sl, 0] - X[sl, 0].mean()
uy, ux = U0[sl, 1] - U0[sl, 1].mean(), U0[sl, 0] - U0[sl, 0].mean()
tw0 = np.degrees((x_ * uy - y_ * ux).sum() / (x_ ** 2 + y_ ** 2).sum())
# blade frequency in water: strip added mass pi/4 rho c on the first mode shape
U1 = res['DISP'][0]
i3 = tri[bl][:, :3]
un2 = ((np.nan_to_num(U1)[i3].mean(1) * n[bl]).sum(1)) ** 2
ma = (np.pi / 4 * 1.01e-9 * cc(rc[bl]) * un2 * A[bl]).sum() / 2                 # two faces share it
f_, E0, rho0 = np.asarray(fr)[0], 2500., 1.17e-9
# ccx mode shapes are mass-normalised, so 1 is the dry modal mass at rho0
for k, m in MAT.items():
    r_ = m['rho'] / rho0
    fw = f_ * np.sqrt(m['E'] / E0 / (r_ + ma))
    row = dict(mat=k, note=m.get('note', ''))
    for i, (kc, (a, b)) in enumerate(S_.items()):
        s1, sx = a['s1'] + b['s1'] * r_, a['sx'] + b['sx'] * r_
        u = max(s1 / m['fy'], sx / m['fz']) / m['k']
        row[kc] = dict(s=s1, fos=1 / u)
    a, b = S_['cruise 10 m/s']
    row['fatigue'] = 1 / ((a['s1'] * ratio) / (m['fat'] * (m['k'] if m['printed'] else 1)) + (a['s1'] + b['s1'] * r_) / (m['fy'] * m['k']))
    row['tip'] = float(np.nanmax(np.linalg.norm(U0[tip], axis=1)) * E0 / m['E'])
    row['twist'] = float(tw0 * E0 / m['E'])
    row['f_wet'] = float(fw)
    rows.append(row)
    print(f"{k:36s} full {row['full thrust 5 m/s']['s']:5.1f} MPa FoS {row['full thrust 5 m/s']['fos']:5.2f} | 12 m/s {row['top 12 m/s']['fos']:5.2f} | fatigue {row['fatigue']:5.2f} | tip {row['tip']:5.2f} mm twist {row['twist']:+.2f} deg | f_wet {fw:.0f} Hz")
P.d['data'] |= dict(ops=OPS, materials=rows, cyc=float(ratio), stress={k: [a, b] for k, (a, b) in S_.items()}, ma=float(ma))
br = Z * OPS['cruise 10 m/s']['rpm'] / 60
sr = br / Z
for r in rows:
    k = r['mat']
    f0 = r['full thrust 5 m/s']
    P.fos(f'propeller strength: {k}', 'PEP', 'blade root holds full thrust', 'ccx C3D10, thrust + torque + centrifugal', f0['s'], f0['fos'], 2.0, test='static thrust pull and 10 min full-power tank run', case=r['note'])
    P.fos(f'propeller fatigue: {k}', 'PEP', 'blade root lives through 5 million turns at cruise', 'Goodman line with once-per-turn load from the inclined shaft', S_['cruise 10 m/s'][0]['s1'] * (1 + ratio), r['fatigue'], 2.0, test='4 h tank run at cruise power, dye check', case=f'blade load {Lm:.0f} +- {dL:.0f} N')
for r in rows:
    if r['mat'].startswith(('PETG', '6061')):
        gap = min(abs(r['f_wet'] / br - 1), abs(r['f_wet'] / sr - 1))
        P.lim(f"propeller blade mode: {r['mat']}", 'PEP', 'first blade mode in water clear of shaft and blade rate at cruise', 'ccx modes with strip added mass', 100 * gap, '% gap', '>= 20 %', gap / .2 - 1, 'tap test under water', f"{r['f_wet']:.0f} Hz")
ps = [r for r in rows if r['fatigue'] >= 2 and r['full thrust 5 m/s']['fos'] >= 2]
P.d['data']['accepted'] = [r['mat'] for r in ps]

p = plt()
fig = p.figure(figsize=(12, 4.1))
ax = fig.add_axes([0, .02, .27, .86], projection='3d')
vm = mises(res['STRESS'][0])
fv = np.nanmean(vm[tri[:, :3]], 1)
pc = surf3d(ax, X, tri[:, :3], fv, np.nanquantile(fv, .998))
ax.view_init(12, 168); ax.set_box_aspect(np.ptp(X, axis=0), zoom=1.1)
cb = fig.colorbar(pc, ax=ax, shrink=.6, pad=.0); cb.outline.set_visible(False); cb.set_label('von Mises [MPa]', fontsize=8)
ax.set_title(f'One blade at {Tm:.0f} N total thrust, aft side', fontsize=10)
ax = fig.add_axes([.52, .16, .45, .7])
for i, r in enumerate(rows[::-1]):
    for key, col, dy, lab in ((r['full thrust 5 m/s']['fos'], C['blue'], .13, 'one-off full thrust'), (r['fatigue'], C['orange'], -.13, 'fatigue at cruise')):
        ax.plot([.05, key], [i + dy] * 2, color=C['grid'], lw=1.2, zorder=1)
        ax.scatter([key], [i + dy], s=48, color=col, zorder=3, label=lab if i == 0 else None)
        ax.text(key * 1.12, i + dy, f'{key:.1f}', va='center', fontsize=8, color=C['ink2'])
ax.set_xscale('log'); ax.set_xlim(.08, 60); ax.set_yticks(range(len(rows)), [r['mat'] for r in rows[::-1]])
ax.set_xticks([.1, .5, 1, 2, 5, 10, 50], ['0.1', '0.5', '1', '2', '5', '10', '50']); ax.minorticks_off()
ax.axvline(2, color=C['ink'], ls='--', lw=1); ax.text(2.05, len(rows) - .5, 'required', fontsize=8)
ax.grid(axis='y', visible=False); ax.set_xlabel('safety factor (log scale)'); ax.set_title('Propeller material', pad=12)
ax.legend(loc='upper center', bbox_to_anchor=(.4, -.13), ncol=2, fontsize=8)
fig.savefig(FIGS / 'pep_propeller.png'); p.close(fig)
P.note('Propeller load distribution is a generic span loading scaled to B-series thrust and torque, with 80 % of the quasi-steady once-per-turn load. The propulsion track can replace it with computed blade pressures.')
P.save()
