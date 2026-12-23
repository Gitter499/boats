"""Stage 9: which metal propeller. Every option is solved with the lattice code at the thrust the hull needs, so the ranking uses one method.
 a) outboard propellers of 7-1/4 in turned down: pitch, cut diameter, hub and blade-area bounds
 b) the optimised blade by process: thinnest blade that passes the torque-limit load and race fatigue, and what that costs in power
Criteria set beforehand: root stress below the allowables in settings.yaml (which include the safety factor), Burrill margin >= 1.5, tip clearance >= 10 % D."""
from drive import *
import vlm, blades, gear
S9 = SET['metal_props']; FC = SET['first_cut']; CH = SET['choice']; CD = blades.cad_defaults(); REF = {**CH['prop'], **CH['blade'], 't_tip': CD['t_tip'], 'hub_l': S9['hub']['length_mm'], 'bore': S9['hub']['bore_mm']}; VD = PEP['race']['v_cruise']; DR = drag_table(); mot = MOTORS[CH['motor']]; RB = mot['r_ll'][CH['r_basis']]
BAR = PEP['components']['strut'].get('barrel_od_mm', 18); SZ = -PEP['layout']['propeller'][2]
HUB0 = gear.hub_drag(VD, REF['hub_d'], BAR, True)                 # already in the drag table; other hubs are charged the difference
qlim = CH['i_motor_max'] * 60 / 2 / np.pi / mot['kv']


def power(b, d, extra=0.0, visc=1.0, kosc=.7):
    """Battery power and shaft state at the design speed for blade b, with extra drag [N]."""
    T = thrust_needed(VD, DR(VD) + extra); va = adv(VD); c = T / (RHO * d * d * va * va); pd = float(np.interp(.7, b.r, b.p))
    j0 = Prop(d, min(pd, 1.4), min(max(blades.area_ratio(b), .3), 1.0), 3).at_thrust(T, va)['j']
    r, s = blades.at_loading(b, c, j0, 12, 8, visc=visc); n = va / r['J'] / d; q = r['KQ'] * RHO * n * n * d ** 5
    m = motor_state(mot, q + SET['shaft_friction_nm'], 60 * n, 90, RB); pe = m['p_in'] + esc_loss(CH['esc'], m['iq'], 46)
    return dict(T=T, J=r['J'], eta=r['eta'], rpm=60 * n, q=q, p_el=pe, duty=m['v'] / 46, burrill=cavitation(Prop(d, min(pd, 1.4), blades.area_ratio(b), 3), T, va, n)['margin5'], clear=(SZ - d * 500) / d / 1000)


def stress(b, d, o, rho, kosc=.71):
    """Peak at the motor torque limit (x1.3) and cruise with the inclined-flow swing, MPa."""
    p = Prop(d, min(float(np.interp(.7, b.r, b.p)), 1.4), blades.area_ratio(b), 3); kt0, kq0 = p.kt(.25), p.kq(.25); T = qlim / d * kt0 / kq0; n = np.sqrt(qlim / RHO / d ** 5 / kq0)
    return 1.3 * blades.root_stress(b, d, T, qlim, n, rho)[0] / 1e6, (1 + kosc) * blades.root_stress(b, d, o['T'], o['q'], o['rpm'] / 60, rho)[0] / 1e6


# ---- b) own blade
def own(k, visc=1.0, tmin=1.2):
    b = blades.cad_blade(REF['d_mm'], REF['p_d'], REF['ear'], REF['z'], hub_d=REF['hub_d'], camber=REF['camber'], pitch_tip=REF['pitch_tip'], pitch_root=REF['pitch_root'], t_root=CD['t_root'] * k, t_tip=REF['t_tip'] * k)
    b.t = np.maximum(b.t, tmin / REF['d_mm']); return b
D = REF['d_mm'] / 1000; HUBR = 0.0
ks = (.6, .8, 1.0, 1.3, 1.7); base = own(1.0); o0 = power(base, D, HUBR); rows = []
hubv = np.pi / 4 * (REF['hub_d'] ** 2 - REF['bore'] ** 2) * REF['hub_l'] / 1000            # cm3
mach = blades.machinable(base, D); print('three-axis check', {k: round(float(v), 3) for k, v in mach.items()})
for k, m in S9['processes'].items():
    f = []
    for t in ks: b = own(t, tmin=m['t_min_mm']); a, c = stress(b, D, o0, m['rho']); f.append(max(a / m['allow_mpa'], c / m['fatigue_mpa']))
    kmin = float(np.interp(-1.0, -np.array(f), ks)) if f[-1] <= 1 else None
    kuse = max(kmin, .85) if kmin else ks[-1]; b = own(kuse, tmin=m['t_min_mm']); o = power(b, D, HUBR, m['visc']); a, c = stress(b, D, o, m['rho']); v = 3 * blades.machinable(b, D)['blade_cm3'] + hubv
    rows.append(dict(id=k, name=m['name'], k_min=kmin, k=kuse, t25_mm=float(b.at(b.t, .25)) * REF['d_mm'], t70_mm=float(b.at(b.t, .7)) * REF['d_mm'], tip_mm=float(b.t[-2]) * REF['d_mm'], peak=a, cruise=c, fs_peak=m['allow_mpa'] / a, fs_fat=m['fatigue_mpa'] / c, mass_g=v * m['rho'] / 1000, vol_cm3=v, **o))
    print('%-38s thickness x%s (use %.2f) root %.1f mm, 0.7R %.1f, tip %.1f | %.0f/%.0f MPa, factor %.2f/%.2f | eta %.3f rpm %.0f q %.2f P %.0f W cav %.2f | %.0f g' % (m['name'], 'none' if kmin is None else '%.2f' % kmin, kuse, rows[-1]['t25_mm'], rows[-1]['t70_mm'], rows[-1]['tip_mm'], a, c, rows[-1]['fs_peak'], rows[-1]['fs_fat'], o['eta'], o['rpm'], o['q'], o['p_el'], o['burrill'], rows[-1]['mass_g']))

drawn = blades.cad_blade(FC['d_mm'], FC['p_d'], FC['ear'], 3); dd = FC['d_mm'] / 1000
od = [power(drawn, dd, gear.hub_drag(VD, 30, BAR) - HUB0), power(drawn, dd)]; print('drawn blade with its 30 mm square hub: eta %.3f P %.0f W; same blade on a 24 mm hub with a cone: P %.0f W' % (od[0]['eta'], od[0]['p_el'], od[1]['p_el']))

# ---- a) outboard propeller cut down
O = S9['outboard']; cut = []
K = np.array(blades.cad_defaults()['K'])
def outboard(pitch_in, d_mm, hub_d, ear_full):
    from scipy.interpolate import PchipInterpolator
    R0 = O['full_d_mm']; hub = hub_d / d_mm; r = np.r_[np.linspace(hub, .97, 33), .985, 1.0]; x = r * d_mm / R0
    c = PchipInterpolator(blades.R9, K)(np.maximum(x, .2)) * ear_full / 3 * R0 / d_mm; c = np.where(r > .9, c * np.sqrt(np.maximum(1 - ((r - .9) / .1) ** 2, 0)), c); c[-1] = 0            # corners rounded after turning
    t = np.interp(x, [hub_d / R0, 1], [O['t_root_mm'], O['t_tip_mm']]) / d_mm
    return vlm.Blade(r, c, np.full_like(r, pitch_in * 25.4 / d_mm), t, .5 * t / np.maximum(c, 1e-2), 3, hub, mean='parabolic', skew=np.radians(15) * r ** 2, rake=0 * r, name='outboard', tform='naca4')
def run_out(p, d, h, e, nose=True):
    b = outboard(p, d, h, e); o = power(b, d / 1000, gear.hub_drag(VD, h, BAR, cone=nose, nose=nose) - HUB0, O['visc']); a, c = stress(b, d / 1000, o, O['rho'])
    return dict(pitch_in=p, d_mm=d, hub_d=h, ear_full=e, faired=nose, pd=p * 25.4 / d, ear=blades.area_ratio(b), chord_tip_mm=float(b.chord(np.array([.88]))[0]) * d, peak=a, cruise=c, fs_peak=O['allow_mpa'] / a, fs_fat=O['fatigue_mpa'] / c, **o)
def show(w): print('outboard %.2f in pitch cut to %d: P/D %.2f EAR %.2f hub %d %s | eta %.3f rpm %.0f q %.2f P %.0f W duty %.2f cav %.2f clear %.3f | factor %.1f/%.1f' % (w['pitch_in'], w['d_mm'], w['pd'], w['ear'], w['hub_d'], 'faired' if w['faired'] else 'bare', w['eta'], w['rpm'], w['q'], w['p_el'], w['duty'], w['burrill'], w['clear'], w['fs_peak'], w['fs_fat']))
for p in O['pitches_in']:
    for d in O['cut_mm']: cut.append(run_out(p, d, 50, .50)); show(cut[-1])
bst = min((w for w in cut), key=lambda w: w['p_el']); bounds = []
for h, e, n in ((42, .45, True), (50, .55, True), (50, .50, False)): bounds.append(run_out(bst['pitch_in'], bst['d_mm'], h, e, n)); show(bounds[-1])
rr = next(r for r in rows if r['id'] == 'cnc_6061')
checks = [check('prop-metal-stress', 'pep', 'Milled 6061 propeller at the drawn thickness survives torque-limit load and fatigue', 'Taylor cantilever on the final blade', min(rr['fs_peak'], rr['fs_fat']), '-', '>= 1 on allowables that include the safety factor', min(rr['fs_peak'], rr['fs_fat']) - 1, min(rr['fs_peak'], rr['fs_fat']) >= .999, 'Static pull on one blade, then W3'),
          check('prop-metal-reach', 'pep', 'Every blade surface is reachable on a 3-axis mill in two set-ups', 'Surface normals and blade gap of the final shape', max(mach['undercut_back'], mach['undercut_face']), 'area share', '<= 0.01 and gap >= 6.5 mm', 1 - max(mach['undercut_back'], mach['undercut_face']) / .01, max(mach['undercut_back'], mach['undercut_face']) <= .01 and mach['gap_mm'] >= 6.5, 'CAM simulation')]
save('metal', drawn=od, checks=checks, verification=[], own=rows, cut=cut, bounds=bounds, best_cut=bst, machinable=mach, ref=REF, hub=dict(h30=HUB0, chosen=gear.hub_drag(VD, REF['hub_d'], BAR, True), h50=gear.hub_drag(VD, 50, BAR), h50_faired=gear.hub_drag(VD, 50, BAR, True, True)))
