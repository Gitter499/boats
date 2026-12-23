"""PEP hull shell: slam pressure, bottom panel, and whole-boat load cases on the layout that design.yaml describes today."""
import numpy as np
from lib.common import *
from lib import loads as Lo, materials as M, slam_panel as SP
from lib.pep_hull import Hull, options
from lib.pep_cases import design_pressures, panel_case, run_global
from lib.ccx import Deck
from lib.fem_shell import grid

P = Part('10_pep_hull')
D, L = pep()
o = options(D)
lam = M.laminate(o['ply'], o['inner'], o['outer'])
dp = design_pressures(D, L, lam)
bay = [q * 1000 for q in dp['bay']]
b = dp['width'] * 1000
BASEL = f"{o['ply']} mm ply, {o['outer']} g/m2 glass outside, {o['inner']} inside"
print(BASEL, 'bay', bay, 'width', round(b))

# ---- 1. pressures by independent routes
tab = []
for k in ('design', 'corner'):
    q = dp[k]
    tab.append(dict(cond=f"{q['v']:.0f} m/s, {q['h']:.2f} m chop", vn=q['vn'], iso=q['iso']['p'], iso_dis=q['iso']['p_dis'], direct=q['direct']['p_eq'], peak=q['direct']['p_peak'],
                    ncg_iso=q['iso']['n'], ncg_sb10=q['sb10'], ncg_direct=q['direct']['ncg'], f_dry=q['direct']['f_dry'], f_wet=q['direct']['f_wet'], t_wet=q['direct']['t_wet'], used=q['p']))
    print({a: (round(float(c), 2) if not isinstance(c, str) else c) for a, c in tab[-1].items()})
P.d['data']['pressure'] = tab
g = dp['geom']
sens = []
for le in (.25, .35, .5):
    t, c, V, cd = Lo.wagner_slam(g, dp['design']['vn'], le)
    sens.append((le, float(c[-1]), float(V[-1])))
P.d['data']['slam_length_sensitivity'] = sens

# ---- 2. mesh convergence and CalculiX cross-check of the bottom panel with the real laminate
def ccx_panel(lam, a, b, p, n, nl=False):
    nx, ny = int(round(n * a / b / 2)), n
    x, _ = grid(np.linspace(0, a, 2 * nx + 1), np.linspace(0, b, 2 * ny + 1))
    I = np.arange((2 * nx + 1) * (2 * ny + 1)).reshape(2 * nx + 1, 2 * ny + 1)
    c = np.array([[I[i, j], I[i + 2, j], I[i + 2, j + 2], I[i, j + 2], I[i + 1, j], I[i + 2, j + 1], I[i + 1, j + 2], I[i, j + 1]] for i in range(0, 2 * nx, 2) for j in range(0, 2 * ny, 2)])
    us = np.unique(c); m = np.full(len(x), -1); m[us] = np.arange(len(us)); x, c = x[us], m[c]
    d = Deck('panel_nl' if nl else 'panel_lin').nodes(x)
    d.elements(c, 'S8R', 'E')
    d.add('*ORIENTATION, NAME=O0\n1,0,0,0,1,0\n*ORIENTATION, NAME=O90\n0,1,0,-1,0,0')
    lines = []
    for i, (mt, t, ang) in enumerate(lam.layers):
        d.ortho(f'M{i}', mt)
        lines.append(f'{t},3,M{i},O{int(ang)}')
    d.add('*SHELL SECTION, ELSET=E, COMPOSITE\n' + '\n'.join(lines))
    e = np.where((x[:, 0] < 1e-6) | (x[:, 0] > a - 1e-6) | (x[:, 1] < 1e-6) | (x[:, 1] > b - 1e-6))[0]
    cen = np.argmin(np.hypot(x[:, 0] - a / 2, x[:, 1] - b / 2))
    d.nset('EDGE', e).nset('C', [cen])
    d.add('*BOUNDARY\nEDGE,1,6\n' + ('*STEP, NLGEOM\n*STATIC\n.25,1.\n' if nl else '*STEP\n*STATIC\n') + f'*DLOAD\nE,P,{p}\n*NODE PRINT, NSET=C\nU\n*EL PRINT, ELSET=E\nS\n*NODE FILE\nU\n*END STEP').run()
    txt = (d.dir / f'{d.name}.dat').read_text()
    w = [float(l.split()[3]) for l in txt.split('displacements')[-1].splitlines() if len(l.split()) == 4][0]
    rows = np.array([[float(v) for v in l.split()[:8]] for l in txt.split('stresses')[-1].splitlines() if len(l.split()) >= 8 and l.split()[0].isdigit()])
    return abs(w), rows


p0 = dp['design']['p'] / 1000
a_ = bay[1] - bay[0]
conv = []
for nn in (10, 20, 40):
    S, fix = SP.panel(lam, a_, b, int(nn * 2), nn)
    u = S.solve(S.pressure(p0), fix)
    cen = np.argmin(np.hypot(S.x[:, 0] - a_ / 2, S.x[:, 1] - b / 2))
    S.recovery(np.zeros(S.ne, int))
    ut = lam.utilisation(S.recovered(S.strains(u)[0]))
    ut.pop('crack')
    conv.append((nn, float(u[6 * cen + 2]), float(max(v.max() for v in ut.values()))))
print('panel convergence', conv)
wl, rl = ccx_panel(lam, a_, b, p0, 16)
wn, rn = ccx_panel(lam, a_, b, p0, 16, nl=True)
P.d['data']['panel_convergence'] = conv
P.verify('Clamped bottom panel, real laminate, deflection: ccx composite S8R against in-house', 'independent code', wl, conv[-1][1], 6)
mx = lambda r: np.abs(r[:, 2:4]).max()
P.d['data']['nlgeom'] = dict(w_lin=wl, w_nl=wn, s_lin=mx(rl), s_nl=mx(rn))
print('ccx linear', wl, mx(rl), 'large displacement', wn, mx(rn))
P.lim('panel mesh uncertainty', 'PEP', 'bottom-panel stress is mesh independent', 'in-house MITC4, 20 vs 40 elements over the width', 100 * abs(conv[-2][2] / conv[-1][2] - 1), '%', '<= 5 %', 1 - 100 * abs(conv[-2][2] / conv[-1][2] - 1) / 5)

# ---- 3. hull model
H = Hull(D, L, o)
ms = H.mass()
P.d['data']['mass_groups'] = ms
print('hull FE structural mass', round(sum(ms.values()), 2), 'kg', len(H.q), 'elements')
# same mesh in CalculiX, isotropic test skin, one pressure case with frames held
T = Hull(D, L, o)
from lib.laminate import Laminate
iso = dict(kind='wood', E1=9000., E2=9000., G12=9000 / 2.6, nu12=.3, G13=9000 / 2.6, G23=9000 / 2.6, rho=1e-9, ft=1, fc=1, fb=1, ft2=1, fc2=1, fs=1)
li = Laminate([(iso, 5., 0)])
T.sh.set_laminate(*li.abd()); T.lam = {n: li for n in T.names}
u, _, _, w_own = panel_case(T, 10., *bay)
d = Deck('hull_iso').nodes(T.X)
tri = T.q[:, 2] == T.q[:, 3]
k = d.elements(T.q[~tri], 'S4', 'Q')
d.elements(T.q[tri][:, :3], 'S3', 'T', k)
d.iso('ISO', 9000, .3).add('*SHELL SECTION, ELSET=Q, MATERIAL=ISO\n5.\n*SHELL SECTION, ELSET=T, MATERIAL=ISO\n5.')
held = np.unique(T.q[np.isin(T.g, [i for i, n in enumerate(T.names) if n in ('transom', 'stem') or n in [q['name'] for q in o['frames']]])])
d.nset('H', held)
e_id = np.zeros(len(T.q), int); e_id[~tri] = np.arange((~tri).sum()) + 1; e_id[tri] = np.arange(tri.sum()) + k
f = T.sh.pressure(.01, T.bay(*bay)).reshape(-1, 6)[:, :3]
d.add('*BOUNDARY\nH,1,3\n*STEP\n*STATIC\n*CLOAD\n' + d.forces(f) + '*NODE PRINT, NSET=NALL\nU\n*END STEP').run()
rows = np.array([[float(v) for v in l.split()] for l in (d.dir / 'hull_iso.dat').read_text().splitlines() if len(l.split()) == 4 and l.split()[0].isdigit()])
uc = np.zeros((len(T.X), 6)); uc[rows[:, 0].astype(int) - 1, :3] = rows[:, 1:]
P.verify('Whole hull, one slammed bay, panel deflection: ccx S4/S3 against in-house MITC4', 'independent code, same mesh', T.panel_deflection(uc.ravel(), *bay), w_own, 8)

fr = [0] + sorted(q['x'] for q in o['frames'])
best = {}
for k_, req in (('design', 2.0), ('corner', 2.0)):
    q = dp[k_]
    u, res, fld, w = panel_case(H, q['p'], *bay)
    bt = max((n for n in res if n.startswith('bottom')), key=lambda n: res[n]['u'])
    best[k_] = (u, res, fld, w)
    P.fos(f'bottom plating, {k_} slam', 'PEP', f"bottom skin survives {q['v']:.0f} m/s in {q['h']:.2f} m chop", 'ISO 12215-5 and Wagner time-domain pressure, shell FEA, frames held',
          q['p'], 1 / res[bt]['u'], req, 'kPa', 'drop test and pressure-bag test of one bay', f"{q['p']:.1f} kPa, {res[bt]['mat']} governs at x={res[bt]['at'][0]:.0f} y={res[bt]['at'][1]:.0f}")
    P.fos(f'bottom rolling shear, {k_} slam', 'PEP', 'plywood core does not shear', 'shell FEA', res[bt]['shear'], 1 / res[bt]['shear'], req, 'of strength', 'short-beam shear coupon')
    if k_ == 'design':
        P.lim('bottom deflection, design slam', 'PEP', 'panel stays stiff', 'shell FEA', 100 * w / b, '% of span', '<= 2 % of span', 1 - w / b / .02, 'pressure-bag test with dial gauge')
P.d['data']['panel'] = {k: dict(w=v[3], u={n: r['u'] for n, r in v[1].items()}) for k, v in best.items()}

gc = run_global(H, D, L, dp['design']['p'])
for k, r in gc.items():
    P.fos(k, 'PEP', f'hull survives {k}', 'whole-hull shell FEA with inertia relief', r['g'], r['fos'], r['req'], 'g', 'lift and tow tests with 2x load' if 'tow' in k or 'lift' in k else '',
          f"{r['note']}; worst in {r['worst']} ({r['mat']})")
P.d['data']['global'] = {k: dict(g=r['g'], fos=r['fos'], worst=r['worst'], note=r['note'], groups={n: q['u'] for n, q in r['res'].items()}) for k, r in gc.items()}

# ---- figures
p = plt()
fig = p.figure(figsize=(11, 5.6))
show = [('slam amidships', 'Slam on the long bay'), ('two-person lift, 2 g, payload in', 'Two-person lift at 2 g'), ('tow 3 g 30 deg to the side', '3 g tow, 30 deg off the bow'), (next(k for k in gc if k.startswith('rudder')), 'Rudder hard over, 12 m/s')]
for i, (k, t) in enumerate(show):
    ax = fig.add_subplot(2, 2, i + 1, projection='3d')
    r = gc[k]
    U = r['u'].reshape(-1, 6)[:, :3]
    s = 60 / max(np.abs(U - U.mean(0)).max(), 1e-6)
    X = (H.X + min(s, 40) * (U - U.mean(0))) * [1, 1, 1]
    vm = max(.05, np.quantile(r['field'], .999))
    pc = surf3d(ax, X, H.q, r['field'], vm, edge=True)
    ax.view_init(*((-24, -112) if 'slam' in k else (22, -118)))
    ax.set_box_aspect(np.maximum(np.ptp(X, axis=0), 1), zoom=1.06)
    ax.set_title(f"{t}: FoS {r['fos']:.1f} in {r['worst'].replace('_tape', '')}", fontsize=9)
    cb = fig.colorbar(pc, ax=ax, shrink=.55, pad=.04); cb.outline.set_visible(False); cb.set_label('strength used', fontsize=7); cb.ax.tick_params(labelsize=7)
fig.suptitle('PEP hull: strength used (1 = nominal failure). Shapes exaggerated; the slam view looks up at the bottom.', fontsize=10, x=.02, y=1.0, ha='left')
fig.subplots_adjust(0, 0, .97, .9, .02, .1)
fig.savefig(FIGS / 'pep_hull_cases.png'); p.close(fig)

fig, ax = p.subplots(1, 2, figsize=(9.2, 3.1), gridspec_kw=dict(width_ratios=[1.1, 1]))
lab = ['ISO rule', 'Direct slam model']
xx = np.arange(2)
for j, (k, c) in enumerate((('iso', C['blue']), ('direct', C['orange']))):
    v = [t[k] for t in tab]
    ax[0].bar(xx + (j - .5) * .34, v, .32, color=c, label=lab[j])
    for x_, y_ in zip(xx + (j - .5) * .34, v):
        ax[0].text(x_, y_ + .5, f'{y_:.0f}', ha='center', fontsize=8)
ax[0].set_xticks(xx, [t['cond'] for t in tab]); ax[0].set_ylabel('equivalent static pressure [kPa]'); ax[0].legend(); ax[0].grid(axis='x', visible=False)
ax[0].set_title('Two independent slam estimates')
r = dp['design']['direct']
ax[1].plot(r['t'], r['hist'], color=C['blue'])
ax[1].axvline(r['t_wet'], color=C['ink2'], lw=1, ls='--'); ax[1].text(r['t_wet'] + .8, .93, 'chine wets', fontsize=8, color=C['ink2'])
ax[1].set_xlabel('time after first contact [ms]'); ax[1].set_ylabel('panel strain energy, root, relative'); ax[1].set_title(f"Panel response at 10 m/s (wet mode {r['f_wet']:.0f} Hz)")
fig.savefig(FIGS / 'pep_slam_pressure.png'); p.close(fig)
P.note('Slam pressures use a 2004 public draft of ISO 12215-5 plus a direct Wagner model; the rule is written for hulls of 2.5 m and longer.')
P.note('Hull FEA is linear and leaves out fillet radii, screws and flotation foam. In one trial with the side foam bonded, the foam itself governed the side panel at a factor near 2.1, so the foam is not counted as structure.')
P.save()
