"""Stage 2: propeller selection for the PEP boat.
 a) grid over diameter, pitch, area, blade count at the design speed (B-series) with cavitation, clearance and voltage limits
 b) blade shape refined with the vortex-lattice code at equal thrust
 c) inclined-shaft loads and section cavitation around one revolution
 d) blade stress for printable and castable materials
 e) purchasable alternatives
Criteria set beforehand: Burrill margin >= 1.5 at the design speed, tip clearance >= 10 % D, no sheet inception outside r = 0.9R over a
revolution at the design speed, blade stress <= half of yield (metal) or a third of ultimate (plastic)."""
import json, sys
from drive import *
import vlm, blades, section2d as sd
from scipy.optimize import minimize

VD = PEP['race']['v_cruise']; PR = SET['first_cut']; DR = drag_table()
SHAFT_Z = -PEP['layout']['propeller'][2]                     # mm below the keel
CH = SET['choice']; mot = MOTORS[CH['motor']]; ratio = CH['ratio']
KQF = SET['prop']['kq_metal']; KW = dict(ratio=ratio, tw=90, r=mot['r_ll'][CH['r_basis']])
out = {}

# ---------------------------------------------------------------- a) grid
rows = []
for z in (2, 3, 4):
    for ear in np.arange(.35, .81, .05):
        for d in np.arange(.105, .1551, .0025):
            for pd in np.arange(.8, 1.41, .05):
                p = Prop(d, pd, ear, z, KQF)
                o = operating_point(VD, p, mot, CH['esc'], drag=DR, **KW)
                if o is None: continue
                h = operating_point(4.0, p, mot, CH['esc'], drag=lambda v: 1.5 * DR(v), **KW, trim=6)
                f = operating_point(VD, p, mot, CH['esc'], drag=lambda v: 1.15 * DR(v), **KW, bus=43.0)
                rows.append((z, ear, d * 1000, pd, o['rpm'], o['q'], o['p_shaft'], o['p_el'], o['cav']['margin5'], h['cav']['margin5'] if h else 0, h['q'] if h else 99,
                             f['duty'] if f else 9, o['duty'], (SHAFT_Z - d * 500) / d / 1000, f['p_el'] if f else 9e9))
G_ = np.array(rows); cols = 'z ear d pd rpm q p_shaft p_el cav cav_hump q_hump duty115 duty10 clear p115'.split(); I = {c: i for i, c in enumerate(cols)}
ok = (G_[:, I['cav']] >= 1.5) & (G_[:, I['clear']] >= .10) & (G_[:, I['duty115']] <= .95)
best = {}
for z in (2, 3, 4):
    k = np.where(ok & (G_[:, 0] == z))[0]
    b = G_[k[np.argmin(G_[k, I['p_el']])]]; best[z] = dict(zip(cols, map(float, b)))
    print('best Z', z, {a: round(v, 3) for a, v in best[z].items()})
out['grid_best'] = best

# ---------------------------------------------------------------- b) recommended propeller: rounded, buildable
rec = SET['choice']['prop']
P0 = Prop(PR['d_mm'] / 1000, PR['p_d'], PR['ear'], PR['z'], KQF); P1 = Prop(rec['d_mm'] / 1000, rec['p_d'], rec['ear'], rec['z'], KQF)
o0 = operating_point(VD, P0, mot, CH['esc'], drag=DR, **KW); o1 = operating_point(VD, P1, mot, CH['esc'], drag=DR, **KW)
D = rec['d_mm'] / 1000
bc = blades.cad_blade(rec['d_mm'], rec['p_d'], rec['ear'], rec['z'])
Jd = o1['j']; KTd = o1['T'] / (RHO * o1['n' if 'n' in o1 else 'rpm'] ** 2 * D ** 4) if False else o1['T'] / (RHO * (o1['rpm'] / 60) ** 2 * D ** 4)
rn = np.hypot(adv(VD), .7 * np.pi * o1['rpm'] / 60 * D) * float(bc.chord(np.array([.7]))[0]) * D / NU


def at_thrust(blade, M=14, N=8, J0=None):
    """J at which the lattice gives the required KT/J^2, then KQ there. Two solves and a secant."""
    c = o1['T'] / (RHO * D ** 2 * adv(VD) ** 2); s = vlm.VLM(blade, M, N); f = {}
    def g(j):
        r = s.solve(j, rn=rn, iters=4); f[j] = r; return r['KT'] / j ** 2 - c
    a, b = J0 or Jd, (J0 or Jd) * 1.03; ga, gb = g(a), g(b)
    for _ in range(3):
        x = b - gb * (b - a) / (gb - ga); a, ga, b = b, gb, x; gb = g(x)
        if abs(gb) < 1e-4: break
    return f[b], s


r_cad, s_cad = at_thrust(bc)
print('CAD blade by lattice: J %.3f KT %.4f KQ %.5f eta %.3f | B-series J %.3f eta %.3f' % (r_cad['J'], r_cad['KT'], r_cad['KQ'], r_cad['eta'], Jd, P1.kt(Jd) * Jd / 2 / np.pi / P1.kq(Jd)))
bb = vlm.bseries_blade(rec['p_d'], rec['ear'], rec['z']); r_b, _ = at_thrust(bb)
print('B-series blade by lattice: J %.3f eta %.3f' % (r_b['J'], r_b['eta']))
out['lattice'] = dict(cad=dict(J=r_cad['J'], eta=r_cad['eta'], KT=r_cad['KT'], KQ=r_cad['KQ']), bseries_blade=dict(J=r_b['J'], eta=r_b['eta']), regression=dict(J=Jd, eta=P1.kt(Jd) * Jd / 2 / np.pi / P1.kq(Jd)))
# blade count: does the lattice confirm the polynomial's ranking?
cnt = {}; VC = []
for z in (2, 3, 4):
    g = best[z]; c_ = o1['T'] / (RHO * (g['d'] / 1000) ** 2 * adv(VD) ** 2); po = Prop(g['d'] / 1000, g['pd'], g['ear'], z).at_thrust(o1['T'], adv(VD))
    r_ = blades.at_loading(vlm.bseries_blade(g['pd'], g['ear'], z), c_, po['j'], 14, 8)[0]; cnt[z] = dict(series=po['eta'], lattice=r_['eta'])
    VC.append(verif(f"{z}-blade optimum (D {g['d']:.0f}, P/D {g['pd']:.2f}, EAR {g['ear']:.2f}), open-water efficiency by lattice", 'B-series polynomials', r_['eta'], po['eta'], 5))
print('blade count, efficiency by polynomial and by lattice:', {z: {k: round(v, 3) for k, v in q.items()} for z, q in cnt.items()}); out['blade_count'] = cnt
# shape search: area, camber, tip and root pitch, tip thickness; efficiency at equal thrust with the inclined-flow suction peak held down
psi = inflow_angle(); RAD = (.35, .5, .6, .7, .8, .9); hist = []


def revolution(b, r, s, phis=(0, 90, 270)):
    """Suction ratio by radius at the given blade angles, quasi-steady: the cross-flow V sin(psi) adds to rotation on one side."""
    vc = VD * np.sin(psi) / (adv(VD) / r['J'] / D) / D; tb = s.tb.copy(); o_ = []
    for ph in phis:
        q = s.solve(r['J'], rn=rn, cross=vc * np.sin(np.radians(ph)), tanb_edges=tb); q['J'] = r['J']; k = peak_cp(b, q); o_.append((ph, q['KT'], q['KQ'], *k[1], *k[2]))
    return np.array(o_)


def obj(x):
    e, cam, pt, prr, tt = x
    if not (.30 <= e <= .9 and 0 <= cam <= .06 and .6 <= pt <= 1.2 and .6 <= prr <= 1.3 and .012 <= tt <= .04): return 1.0
    b = blades.cad_blade(rec['d_mm'], rec['p_d'], e, rec['z'], camber=cam, pitch_tip=pt, pitch_root=prr, t_tip=tt)
    try: r, s = at_thrust(b, 11, 7, r_cad['J']); rv = revolution(b, r, s)
    except Exception: return 1.0
    q = rv[:, 3:8].max(); hist.append((*x, r['J'], r['eta'], float(q))); return -r['eta'] + .25 * max(q - 1 / SET['prop']['section_cav_margin'], 0)


def peak_cp(b, r, depth=None, cross=0.0, radii=(.35, .5, .6, .7, .8, .9)):
    """Section suction peak over local cavitation number, from the lattice load: fit flat-plate and camber parts of the chordwise load,
    then ask XFOIL for the pressure of the equivalent 2-D section. Returns radii, -Cp_min/sigma (>1 means vapour), alpha_eq, camber_eq."""
    depth = depth or SHAFT_Z / 1000
    N = r['g'].shape[1]; th = (2 * np.arange(1, N + 1) - 1) * np.pi / (2 * N)
    gs = r['g'] * 2 * N / (np.pi * r['c'][:, None]) / r['W'][:, None]                        # gamma sin(theta) / W
    B = np.c_[1 + np.cos(th), np.sin(th) ** 2, np.sin(2 * th) * np.sin(th)] * 2
    A = np.linalg.lstsq(B, gs.T, rcond=None)[0]
    n = o1['rpm'] / 60 * Jd / r['J']
    q, al, fc = [], [], []
    for x in radii:
        a0, a1 = np.interp(x, r['r'], A[0]), np.interp(x, r['r'], A[1]); W = np.interp(x, r['r'], r['W']) * n * D
        tc = float(b.at(b.t, x) / b.chord(np.array([x]))[0])
        sig = (P_ATM - P_VAP + RHO * G * max(depth - x * D / 2, .005)) / (.5 * RHO * W ** 2)
        q.append(-cpmin(tc, a1 / 4, np.degrees(a0), b.tform) / sig); al.append(np.degrees(a0)); fc.append(a1 / 4)
    return np.array(radii), np.array(q), np.array(al), np.array(fc)


def cpmin(tc, fc, al, tform):
    """Interpolated from inviscid XFOIL runs on a coarse grid of thickness and camber."""
    TC = np.array([.03, .05, .08, .13, .20]); FC = np.array([-.01, .0, .015, .03, .05])
    tc = np.clip(tc, TC[0], TC[-1]); fc = np.clip(fc, FC[0], FC[-1])
    i = min(np.searchsorted(TC, tc, 'right') - 1, 3); k = min(np.searchsorted(FC, fc, 'right') - 1, 3)
    u = (tc - TC[i]) / (TC[i + 1] - TC[i]); w = (fc - FC[k]) / (FC[k + 1] - FC[k]); v = 0
    for a, x in ((i, 1 - u), (i + 1, u)):
        for b, y in ((k, 1 - w), (k + 1, w)):
            t = sd.bucket(TC[a], FC[b], tform, 'parabolic'); v += x * y * np.interp(al, t[:, 0], t[:, 2])
    return v


cd_ = blades.cad_defaults(); x0 = np.array([PR['ear'], cd_['camber'], 1.0, 1.0, cd_['t_tip']])
x1 = np.array(SET['prop']['shape_start'])            # best point of an earlier 90-evaluation search that started from the drawn blade
SHAPE = OUT / 'shape.json'; key = dict(d=rec['d_mm'], pd=rec['p_d'], ear=PR['ear'], z=rec['z'], cad={k: cd_[k] for k in ('camber', 't_root', 't_tip', 'skew', 'K')})       # the search takes minutes: redo it only for a new propeller or with --shape
old = json.loads(SHAPE.read_text()) if SHAPE.exists() else {}
if old.get('key') == json.loads(json.dumps(key)) and '--shape' not in sys.argv: hist = old['hist']
else:
    minimize(obj, x0, method='Nelder-Mead', options=dict(maxfev=SET['prop']['shape_evals'], initial_simplex=np.vstack([x0, x1, x1 + [.05, 0, 0, 0, 0], x1 + [0, -.006, 0, 0, 0], x1 + [0, 0, -.05, 0, 0], x1 + [0, 0, 0, -.06, .003]]), xatol=.002, fatol=2e-4))
    SHAPE.write_text(json.dumps(dict(key=key, hist=[[float(q) for q in h] for h in hist])))
hb = max(hist, key=lambda h: h[6] - .25 * max(h[7] - 1 / SET['prop']['section_cav_margin'], 0))
print('shape search, drawn blade: eta %.4f, worst suction/sigma inside 0.8R %.2f -> best eta %.4f, %.2f at EAR %.3f camber %.4f tip pitch %.3f root pitch %.3f tip t/D %.4f (%d evaluations)' % (hist[0][6], hist[0][7], hb[6], hb[7], *hb[:5], len(hist)))
out['shape'] = dict(base=hist[0], best=hb, n=len(hist), columns='EAR camber tip_pitch root_pitch t_tip J eta suction'.split())

# ---------------------------------------------------------------- c) final blade over a full revolution
bf = blades.cad_blade(rec['d_mm'], rec['p_d'], rec['ear'], rec['z'], **SET['choice']['blade'])
o1['cav'] = cavitation(Prop(D, rec['p_d'], blades.area_ratio(bf), rec['z']), o1['T'], adv(VD), o1['rpm'] / 60)          # margin on the blade area really drawn
r_f, s_f = at_thrust(bf, 14, 8); n_f = adv(VD) / (r_f['J'] * D)
r_d, s_d = r_cad, s_cad; phis = np.arange(0, 360, 30)
inc = revolution(bf, r_f, s_f, phis); inc0 = revolution(bc, r_d, s_d, phis)
kt_osc = np.ptp(inc[:, 1]) / 2 / inc[:, 1].mean(); kq_osc = np.ptp(inc[:, 2]) / 2 / inc[:, 2].mean()
kred = float(bf.chord(np.array([.7]))[0]) / .7 * np.cos(np.arctan(r_f['J'] / (.7 * np.pi))); sears = 1 / np.sqrt(1 + 2 * np.pi * kred)
cav_qs, cav_d = inc[:, 3:9].max(0), inc0[:, 3:9].max(0); mean_c = inc[0, 3:9]; cav_us = mean_c + sears * (cav_qs - mean_c)
print('final blade: J %.3f eta %.3f, rpm %.0f; one-blade thrust +-%.0f %%, reduced frequency %.2f, Sears factor %.2f' % (r_f['J'], r_f['eta'], 60 * n_f, 100 * kt_osc, kred, sears))
print('   suction / sigma at r/R', RAD, 'final', cav_qs.round(2), 'with unsteady attenuation', cav_us.round(2), '| drawn camber', cav_d.round(2))
out['inclined'] = dict(table=inc, table_drawn=inc0, radii=RAD, kt_osc=kt_osc, kq_osc=kq_osc, k=kred, sears=sears, cav_qs=cav_qs, cav_us=cav_us, cav_drawn=cav_d, eta=r_f['eta'], J=r_f['J'], n=n_f)

# ---------------------------------------------------------------- d) blade stress at the worst steady load (motor torque limit at low speed), x1.3 inclined-flow peak
qlim = SET['choice']['i_motor_max'] / 1.0 * 60 / 2 / np.pi / mot['kv'] * ratio
kt0, kq0 = P1.kt(.25), P1.kq(.25); Tmax = qlim / D * kt0 / kq0; nmax = np.sqrt(qlim / RHO / D ** 5 / kq0)
mats = SET['blade_materials']; st = {}
for k, m in mats.items():
    a, _ = blades.root_stress(bf, D, Tmax, qlim, nmax, m['rho']); b_, _ = blades.root_stress(bf, D, o1['T'], o1['q'], o1['rpm'] / 60, m['rho'])
    st[k] = dict(peak_mpa=1.3 * a / 1e6, cruise_mpa=(1 + kt_osc) * b_ / 1e6, allow_mpa=m['allow_mpa'], fatigue_mpa=m['fatigue_mpa'], fs_peak=m['allow_mpa'] * 1e6 / 1.3 / a, fs_fatigue=m['fatigue_mpa'] * 1e6 / (1 + kt_osc) / b_)
    print('stress', k, {x: round(float(y), 2) for x, y in st[k].items()})
# how much thicker a blade must be in each material, and what that costs in efficiency
thick = {}
for k_ in (1.0, 1.18, 1.4):
    bt = blades.cad_blade(rec['d_mm'], rec['p_d'], rec['ear'], rec['z'], **{**SET['choice']['blade'], 't_root': SET['choice']['blade'].get('t_root', cd_['t_root']) * k_, 't_tip': SET['choice']['blade'].get('t_tip', cd_['t_tip']) * k_})
    rt, st_ = at_thrust(bt, 11, 7, r_f['J']); qt = revolution(bt, rt, st_)[:, 3:8]
    thick[k_] = dict(eta=rt['eta'], suction=qt.max(), suction_unsteady=(qt[0] + sears * (qt.max(0) - qt[0])).max(), cruise_mpa=(1 + kt_osc) * blades.root_stress(bt, D, o1['T'], o1['q'], o1['rpm'] / 60, 1300)[0] / 1e6, peak_mpa=1.3 * blades.root_stress(bt, D, Tmax, qlim, nmax, 1300)[0] / 1e6)
print('blade thickness over the design value: efficiency, suction ratio, root stress', {k: {a: round(float(b), 3) for a, b in v.items()} for k, v in thick.items()}); out['thickness'] = {str(k): v for k, v in thick.items()}
out['stress'] = st; out['stall_load'] = dict(T=Tmax, q=qlim, rpm=60 * nmax)

# ---------------------------------------------------------------- e) purchasable propellers
buy = []
for c in SET['purchasable_props']:
    p = Prop(c['d_mm'] / 1000, c['pitch_mm'] / c['d_mm'], c['ear'], c['z'], c['kq_f'])
    o = operating_point(VD, p, mot, CH['esc'], drag=DR, **KW)
    cl = (SHAFT_Z - c['d_mm'] / 2) / c['d_mm']
    buy.append(dict(c, **{k: o[k] for k in ('rpm', 'q', 'p_shaft', 'p_el', 'eta_o', 'duty', 'im')}, cav=o['cav']['margin5'], clearance=cl) if o else dict(c, rpm=None))
    if o: print('buy %-46s rpm %.0f q %.2f eta %.3f Pel %.0f duty %.2f cav %.2f clear %.2f' % (c['name'][:46], o['rpm'], o['q'], o['eta_o'], o['p_el'], o['duty'], o['cav']['margin5'], cl))
out['buy'] = buy

# ventilation: shaft depth over radius, Minsaas-Faltinsen-Thon thrust-diminution for h/R < 1.3 (as used by Smogeli 2006)
def vent(h_mm, d_mm):
    x = h_mm / (d_mm / 2); return x, 1.0 if x >= 1.3 else 1 - .675 * (1 - .769 * x) ** 1.258
run_trim = np.radians(3.5); ax = -PEP['layout']['propeller'][0]
hr, beta = vent(SHAFT_Z * np.cos(run_trim) + ax * np.sin(run_trim), rec['d_mm'])
roll = np.radians(8); hr8, beta8 = vent((SHAFT_Z * np.cos(roll)) * np.cos(run_trim), rec['d_mm'])
out['vent'] = dict(h_over_r=hr, beta=beta, h_over_r_roll8=hr8, beta_roll8=beta8, tip_depth_mm=SHAFT_Z * np.cos(run_trim) + ax * np.sin(run_trim) - rec['d_mm'] / 2)
out.update(base=dict(o0), rec=dict(o1), rec_spec=rec, grid_cols=cols)

checks = [
 check('prop-cavitation', 'pep', 'No thrust-limiting cavitation at the design speed', 'Burrill chart, 5 % back-cavitation line', o1['cav']['margin5'], '-', '>= 1.5', o1['cav']['margin5'] / 1.5 - 1, o1['cav']['margin5'] >= 1.5, 'W3 bollard and speed run with rpm log'),
 check('prop-section-cav', 'pep', 'No sheet cavitation on the inner 80 % of the blade with the shaft at 10 deg', 'Lattice load + XFOIL pressure, quasi-steady over a revolution', cav_qs[:5].max(), 'suction / cavitation number', '<= 1.0', 1 - cav_qs[:5].max(), cav_qs[:5].max() <= 1, 'Blade inspection for pitting after 1 h; rpm log'),
 check('prop-tip-clearance', 'pep', 'Propeller tip clears the hull by a tenth of its diameter', 'Geometry from design.yaml', (SHAFT_Z - rec['d_mm'] / 2) / rec['d_mm'], 'D', '>= 0.10', (SHAFT_Z - rec['d_mm'] / 2) / rec['d_mm'] / .10 - 1, (SHAFT_Z - rec['d_mm'] / 2) / rec['d_mm'] >= .10, 'Measure at assembly'),
 check('prop-ventilation', 'pep', 'Propeller stays immersed at speed and in an 8 deg roll', 'Minsaas thrust-loss factor on h/R', beta8, '-', '>= 0.95', beta8 / .95 - 1, beta8 >= .95, 'W4 figure-eight at 5 m/s, watch rpm against thrust'),
]
for k in SET['choice']['blade_material_check']:
    s_ = st[k]; m_ = min(s_['fs_peak'], s_['fs_fatigue'] / 1.0)
    checks.append(check(f'prop-stress-{k}', 'pep', {'al6061_cnc': 'Milled 6061 propeller', '316l_slm': 'Printed 316L propeller'}.get(k, k) + ' survives the torque-limit load and race fatigue', 'Taylor cantilever, 1.3 x torque-limit thrust; allowable already includes the safety factor', s_['peak_mpa'], 'MPa', f"<= {s_['allow_mpa']} MPa", s_['fs_peak'] - 1, m_ >= 1, 'B4 static load test, 2 x peak on one blade'))
save('prop', checks=checks, verification=VC, **out)

p = plt(); fig, ax_ = p.subplots(1, 3, figsize=(12.8, 4.1))
a = ax_[0]
k = (G_[:, 0] == rec['z']) & np.isclose(G_[:, 1], min(np.arange(.35, .81, .05), key=lambda e: abs(e - rec['ear'])))
X, Y = np.unique(G_[k, 2]), np.unique(G_[k, 3]); Zz = np.full((len(Y), len(X)), np.nan)
for q in G_[k]: Zz[np.argmin(abs(Y - q[3])), np.argmin(abs(X - q[2]))] = q[I['p_el']]
from matplotlib.colors import LinearSegmentedColormap as LC
cm = LC.from_list('b', ['#0e3d7e', '#257de0', '#84b9f3', '#cce3fd'])
cs = a.contourf(X, Y, Zz, levels=np.linspace(np.nanmin(Zz), np.nanmin(Zz) * 1.25, 11), cmap=cm, extend='max')
a.contour(X, Y, Zz, levels=cs.levels[::2], colors='white', linewidths=.6)
a.axvline(SHAFT_Z / .6, color=globals()['C']['ink'], lw=1.5, dashes=(6, 4)); a.annotate('10 % tip clearance', (SHAFT_Z / .6, Y[0]), xytext=(4, 6), textcoords='offset points', fontsize=8, rotation=90, color='white', va='bottom')
a.plot(rec['d_mm'], rec['p_d'], 'o', ms=9, color=globals()['C']['orange'], mec='white', mew=2); a.annotate('selected', (rec['d_mm'], rec['p_d']), xytext=(-8, 8), textcoords='offset points', fontsize=9, color='white', ha='right')
a.grid(False); a.set(title=f'Battery power at {VD:.0f} m/s, Z = {rec["z"]}, W', xlabel='diameter, mm', ylabel='pitch / diameter'); fig.colorbar(cs, ax=a, format='%.0f')
a = ax_[1]
a.plot(inc0[:, 0], inc0[:, 3:8].max(1), color=SER[1], label='first cut'); a.plot(inc[:, 0], inc[:, 3:8].max(1), color=SER[0], label='final blade')
refline(a, 1.0, 'cavitates above 1.0'); a.set(title='Worst suction peak inboard of 0.8R, 11 deg inflow', xlabel='blade angle, deg', ylabel='-Cp min / cavitation number', ylim=(0, None)); a.legend(loc='upper left'); a.set_xticks(range(0, 361, 90))
a = ax_[2]; bb_ = [b for b in buy if b.get('rpm')] ; nm = ['selected (custom)'] + [b['short'] for b in bb_]; pe = [o1['p_el']] + [b['p_el'] for b in bb_]
a.barh(np.arange(len(nm))[::-1], pe, height=.55, color=[SER[0]] + ['#9dc8f7'] * len(bb_)); a.set_yticks(np.arange(len(nm))[::-1], nm)
for y, v in zip(np.arange(len(nm))[::-1], pe): a.annotate(f'{v:.0f}', (v, y), xytext=(4, 0), textcoords='offset points', va='center', fontsize=8.5, color=globals()['C']['ink'])
a.grid(axis='y', visible=False); a.set(title='Same by propeller, hub drag left out', xlabel='W', xlim=(0, max(pe) * 1.15))
fig.tight_layout(); fig.savefig(FIGS / 'propeller.png')
