"""Stage 8: shaft, strut, rudder and exposed tube: drag build-up, whirl and torsional modes, strength, and a drag-minimising variant.
Drag formulas (Hoerner, Fluid-Dynamic Drag, 1965; Hadler, SNAME 1966 as used with Savitsky's method):
  inclined shaft  D = q L d (1.1 sin^3 e + pi Cf);  foils  Cd = 2 Cf (1 + 2 t/c + 60 (t/c)^4) on planform area;
  strut-to-hull junction  D = q t^2 (0.75 t/c - 0.0003/(t/c)^2);  surface-piercing spray  D = 0.24 q t^2;  square plate edge Cd 0.8 on frontal area.
Criteria set beforehand: no bending mode within 20 % of shaft or blade rate at 0.8-1.15 of the design rpm (README); shaft yield factor >= 2 at
the motor torque limit; rudder stock yield factor >= 1.5 at full deflection at top speed."""
from drive import *
from gear import *
from scipy.linalg import eigh
from scipy.optimize import minimize_scalar

PP, LY, CO = PEP['propulsion'], PEP['layout'], PEP['components']
RU = PP['rudder']; VD = PEP['race']['v_cruise']; rec = SET['choice']['prop']; mot = MOTORS[SET['choice']['motor']]



def beam_modes(xs_end, d, supports, tip_mass, tip_inertia, rho_add=RHO, wet_to=None, n=60, k_sup=2e7, k0=None, raw=False, n0=1):
    """Euler-Bernoulli beam on radial springs: natural frequencies, Hz. supports: positions from the propeller [m]."""
    E, r = 193e9, 7900.0; I_, A = np.pi * d ** 4 / 64, np.pi * d ** 2 / 4
    x = np.unique(np.r_[np.linspace(0, xs_end, n + 1), supports]); N = len(x); K = np.zeros((2 * N, 2 * N)); M = np.zeros_like(K)
    for i in range(N - 1):
        L = x[i + 1] - x[i]; m = r * A + (rho_add * A if wet_to is None or x[i] < wet_to else 0)
        k = E * I_ / L ** 3 * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L], [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
        mm = m * L / 420 * np.array([[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L], [54, 13 * L, 156, -22 * L], [-13 * L, -3 * L * L, -22 * L, 4 * L * L]])
        s = slice(2 * i, 2 * i + 4); K[s, s] += k; M[s, s] += mm
    for i, s in enumerate(supports): j = 2 * np.argmin(abs(x - s)); K[j, j] += k0 / n0 if (i < n0 and k0) else k_sup
    M[0, 0] += tip_mass; M[1, 1] += tip_inertia
    if raw: return x, K, M
    w, v = eigh(K, M); return np.sqrt(np.maximum(w[:4], 0)) / 2 / np.pi


# base = gear before iteration 5 (settings.yaml); geo = the gear in design.yaml. Thrust bearing 80 mm behind the motor face (pep/cad/build.py)
SG = SET['gear_choice']; eps = PP['shaft_angle_deg']; s_motor = (LY['motor'][0] - LY['propeller'][0]) / np.cos(np.radians(eps)); face = s_motor - CO['motor']['len_mm'] / 2 - 5
st_, sh_ = CO['strut'], CO['shaft']; TS = sh_.get('tube_start_mm', 95)
base, geo = SG['first_gear'], as_designed()
FP = face
dp0, L0 = drag_parts(base, VD); dp1, L1 = drag_parts(geo, VD)
print('before iteration 5', round(sum(dp0.values()), 1), {k: round(float(v), 2) for k, v in dp0.items()}, 'Lx %.0f mm' % (L0 * 1e3))
print('design', round(sum(dp1.values()), 1), {k: round(float(v), 2) for k, v in dp1.items()}, 'Lx %.0f mm' % (L1 * 1e3))
sens = {}
for k, dv in dict(shaft_deg=1, shaft_z=5, shaft_d=1, tube_od=2, strut_c=5, strut_t=1, rud_c=5, rud_s=10, rud_t=1, base_proud=-5).items():
    g = {**geo, k: geo[k] + dv} if k != 'base_proud' else {**base, k: 0}
    sens[k] = (dv, sum(drag_parts(g, VD)[0].values()) - (sum(dp1.values()) if k != 'base_proud' else sum(dp0.values())))

# ---- modes
pm = CO['propeller']['mass_kg']; Dp = rec['d_mm'] / 1000; Ip = pm * (.28 * Dp) ** 2
ADDED = SG['added_mass_kg']                                              # sideways entrained water of the propeller: low, middle, high
ver = beam_modes(.42, .008, [0, .42], 0, 0, rho_add=0)[0]
exact = np.pi / 2 * np.sqrt(193e9 * np.pi * .008 ** 4 / 64 / (7900 * np.pi * .008 ** 2 / 4)) / .42 ** 2
V = [verif('Shaft bending mode, pinned 8 mm x 420 mm beam', 'closed form (pi/2) sqrt(EI/m)/L^2', ver, exact, 1)]
prop = Prop(Dp, rec['p_d'], rec['ear'], rec['z'], SET['prop']['kq_metal']); o = operating_point(VD, prop, mot, SET['choice']['esc'])
fs = o['rpm'] / 60; band = (.8 * fs, 1.15 * fs)
tb = CO['shaft']['tube_len_mm']
def k_strut(g, E):
    h = max(g['shaft_z'] - 59 * np.sin(np.radians(g['shaft_deg'])) - 9, 10); k = 3 * E * .0388 * g['strut_c'] * g['strut_t'] ** 3 / h ** 3 * 1e3   # N/m, sideways
    return k * (40 if g.get('legs', 1) == 2 else 1)
AL, SS = 69e3, 193e3
def beam(g, sup, E=AL, fc=face, m=None, ma=None, **kw):
    m = pm if m is None else m; ma = ADDED[1] if ma is None else ma
    return beam_modes((fc - 45) / 1000, g['shaft_d'] / 1000, np.array(sup) / 1000, m + ma, m * (.28 * Dp) ** 2 + ma * (.33 * Dp) ** 2, wet_to=g['shaft_z'] / 1000 / np.sin(np.radians(g['shaft_deg'])), k0=k_strut(g, E), **kw)
modes = beam
def forced(g, sup, m, ma, fc, n0=1, rpms=np.arange(1200, 4801, 20), ecc_mm=0.0):
    """Largest propeller sideways movement [mm] and shaft stress at the strut [MPa] over the running range, blade-rate side force = a share of thrust."""
    x, K, M = beam(g, sup, SS, fc, m, ma, raw=True, n0=n0); best = (0, 0, 0); z_ = SG['damping']; w, v = eigh(K, M); d = g['shaft_d'] / 1000; j = np.argmin(abs(x - sup[0] / 1000))
    for rpm in rpms:
        F = np.zeros(len(K)); F[0] = SG['side_force_share'] * o['T'] * (rpm / o['rpm']) ** 2; om = rec['z'] * rpm * 2 * np.pi / 60
        q = v @ ((v.T @ F) / (w - om ** 2 + 2j * z_ * np.sqrt(np.maximum(w, 0)) * om)); L = x[j] - x[j - 1]
        curv = abs((6 * q[2 * j - 2] - 6 * q[2 * j]) / L ** 2 + (2 * q[2 * j - 1] + 4 * q[2 * j + 1]) / L); sg = 193e9 * curv * d / 2 / 1e6
        if ecc_mm:                                                         # once-per-turn unbalance of a bent shaft end, added as a peak
            o1 = rpm * 2 * np.pi / 60; F1 = np.zeros(len(K)); F1[0] = (m + ma) * ecc_mm / 1e3 * o1 ** 2; q1 = np.linalg.solve(K - o1 ** 2 * M, F1)
            sg += 193e9 * abs((6 * q1[2 * j - 2] - 6 * q1[2 * j]) / L ** 2 + (2 * q1[2 * j - 1] + 4 * q1[2 * j + 1]) / L) * d / 2 / 1e6; q = q + abs(q1[0]) * np.sign(q.real)
        if abs(q[0]) * 1e3 > best[0]: best = (abs(q[0]) * 1e3, sg, float(rpm))
    return best
def mode_margin(f):
    """Smallest separation of any mode from the shaft-rate and blade-rate bands, as a fraction (0 = inside the band)."""
    m = 9
    for b in (1, rec['z']):
        for x in f:
            lo, hi = b * band[0], b * band[1]
            m = min(m, 0 if lo <= x <= hi else (lo / x - 1 if x < lo else x / hi - 1))
    return m
# least-drag strut and shaft that keep the modes clear: bare shaft from the strut to a water-lubricated bush where the tube leaves the hull
Lh = geo['shaft_z'] / np.sin(np.radians(eps))
def bushes(hb): return [st_.get('from_prop_mm', 59), hb, hb + (FP - 69 - hb) * .5, FP - 69]
cand = []
for ds_ in (8, 10, 12):
    for hb in np.arange(200, Lh, 40):
        for t_ in np.arange(5, 12.1, 1):
            for c_ in (30, 36, 42, 48):
                if not .10 <= t_ / c_ <= .28: continue
                for legs in (1, 2):
                    g = {**geo, 'shaft_d': ds_, 'strut_t': t_, 'strut_c': c_, 'legs': legs, 'barrel_d': ds_ + 7, 'tube_start': hb - 15, 'tube_od': ds_ + 4}
                    f = modes(g, bushes(hb), SS, FP); cand.append((sum(drag_parts(g, VD)[0].values()), mode_margin(f), ds_, t_, c_, legs, f[0], f[1], hb))
cand = np.array(cand); okc = cand[cand[:, 1] >= .2]; bc_ = okc[np.argmin(okc[:, 0])] if len(okc) else None
k_ = np.argsort(-cand[:, 1])[:3]; print('best mode margins', cand[k_].round(2).tolist())
print('least-drag gear with modes clear:', None if bc_ is None else dict(zip('drag margin shaft t c legs f1 f2 bush'.split(), bc_.round(2))), 'feasible', len(okc), 'of', len(cand))
for ds_ in (8, 10, 12):
    q = okc[okc[:, 2] == ds_] if len(okc) else []; print('   shaft', ds_, 'best', q[np.argmin(q[:, 0])].round(2) if len(q) else 'none')
SUP = [st_.get('from_prop_mm', 59), TS + 10, TS + tb - 10, FP - 69]
layouts = {'strut and thrust bearing only': (geo, [SUP[0], SUP[3]], SS, FP), 'design: plus bushes in the hull tube': ({**geo, 'shaft_d': SG['shaftline']['shaft_d']}, [SUP[0] - st_['barrel_len_mm'] / 2 + SG['shaftline']['bush_len'] / 2, TS + 9.5, TS + SG['shaftline']['tube_len'] - 9.5, SG['shaftline']['block_s'] + 7.1], SS, FP), 'plus a bush at 280 mm': (geo, bushes(280), SS, FP)}
mo = {}
for k, (g, s_, E_, fc_) in layouts.items():
    f = modes(g, s_, E_, fc_); mo[k] = f
    print('modes', k, f.round(0), 'shaft rate %.0f Hz, blade rate %.0f Hz' % (fs, fs * rec['z']))
def sep(f, rs): return min(abs(x / (b * r * fs) - 1) for x in f for b in (1, rec['z']) for r in rs)
def band_sep(f, top): lo, hi = .8 * fs, top * fs; return min(0 if b * lo <= x <= b * hi else (b * lo / x - 1 if x < b * lo else x / (b * hi) - 1) for x in f for b in (1, rec['z']))
o6 = operating_point(PEP['race']['v_turn'], prop, mot, SET['choice']['esc']); CAP = SG['rpm_cap'] / o['rpm']
SL = SG['shaftline']; sb_, bl_ = st_.get('from_prop_mm', 42), st_['barrel_len_mm']; g38 = {**geo, 'shaft_d': SL['shaft_d']}
HB = SL['bush_len'] / 2; TUBE = [TS + HB, TS + SL['tube_len'] - HB]; TBR = SL['block_s'] + 7.14          # hull tube bushes at the tube ends, thrust bearing pair as drawn in M-03
S38 = [sb_ - bl_ / 2 + HB, *TUBE, TBR]; S38b = [S38[0], sb_ + bl_ / 2 - HB, *TUBE, TBR]; S38t = [S38[0], TUBE[0], TBR]
variants = {}
for nm, (g_, m, sup, n0) in {'10 mm shaft, bush at mid-barrel (drawn)': (geo, pm, SUP, 1), '3/8 in shaft, bush at mid-barrel': (g38, pm, [SUP[0], *S38[1:]], 1), '3/8 in shaft, one bush at the aft end of the barrel': (g38, pm, S38, 1), 'same, but only the aft bush in the hull tube': (g38, pm, S38t, 1), '3/8 in shaft, a bush at each end of the barrel': (g38, pm, S38b, 2), '10 mm shaft, 316L print': (geo, SG['mass_316l_kg'], SUP, 1)}.items():
    fr_ = [modes(g_, sup, SS, FP, m, a, n0=n0) for a in ADDED]; fo = max((forced(g_, sup, m, a, FP, n0) for a in ADDED), key=lambda t: t[1])
    variants[nm] = dict(mass=m, overhang=sup[0], f1=[float(f[0]) for f in fr_], f2=[float(f[1]) for f in fr_], design=min(sep(f, (1,)) for f in fr_), band=min(band_sep(f, 1.15) for f in fr_), capped=min(band_sep(f, CAP) for f in fr_), turn=min(sep(f, (o6['rpm'] / o['rpm'],)) for f in fr_), move_mm=fo[0], stress=fo[1], at_rpm=fo[2])
    print('shaft line:', nm, {k: np.round(v, 2).tolist() for k, v in variants[nm].items()})
print('rpm at the turn speed %.0f, blade rate %.0f Hz' % (o6['rpm'], o6['rpm'] / 20))
# rudder: least drag that still turns inside the race radius in design.yaml with three quarters of full rudder
import re
RT, VT = PEP['race']['turn_radius'], PEP['race']['v_turn']
SW = dict(radius=float(re.search(r'radius: float = ([\d.]+)', (ROOT / 'software/pep/mission.py').read_text()).group(1)), v=float(re.search(r'PRC_V_TURN\s+([\d.]+)', ''.join((ROOT / f'software/ardupilot/{f}.param').read_text() for f in ('pep_fast', 'pep'))).group(1)))      # what the autopilot will ask for
rud, rbest = [], None; TIP_MAX = geo['shaft_z'] + PEP['propulsion']['prop']['d_mm'] / 2 - 4                    # not deeper than the propeller
cla_ = lambda c, w: 1.8 * np.pi * (w / c) / (1.8 + np.sqrt((w / c) ** 2 + 4))                               # Whicker-Fehlner lift slope of the wetted part, no end plate at the surface. The simulator's own 2.9 /rad fits an aspect ratio near 2.6
try:
    sys.path.insert(0, str(ROOT / 'software')); import copy
    from ardupilot.json_bridge import PepBoat, Env
    from math import hypot
    def radius(c, tip, v, ru):
        wet = tip; d = copy.deepcopy(PEP); d['hydro']['rudder_area_m2'] = c * wet * 1e-6; b = PepBoat(Env(chop=0), design=d); b.kill_channel = None; b.u = v; I_ = 0.0; b.cla = cla_(c, wet)
        for _ in range(3000):
            e_ = v - hypot(b.u, b.v); I_ += e_ * .002; pw = [0] * 16; pw[0], pw[2] = int(1500 + 500 * ru), int(1500 + 500 * max(0, min(1, .15 * e_ + I_ + .3))); b.step(.005, pw)
        return hypot(b.u, b.v) / max(abs(b.r), 1e-3)
    TOP = LY['rudder'][2]
    def one(c, tip, t):
        w = sum(rudder_drag(VD, c, tip + TOP, t, TOP, rec['d_mm'], shaft_z=geo['shaft_z'])); F = .5 * RHO * 1.12 ** 2 * VD ** 2 * c * tip * 1e-6 * .65; sig = F * (tip / 2 + TOP) / 1000 / (.08 * c * t * t * 1e-9) / 1e6
        return dict(chord=c, tip=tip, span=tip + TOP, t=t, area=c * tip * 1e-6, r75=radius(c, tip, VT, .75), r100=radius(c, tip, VT, 1.0), drag=w, blade_mpa=sig)
    rud.append(dict(one(RU['chord_mm'], RU['span_mm'] - TOP, RU['thick_mm']), name='design')); print('rudder design', {k: round(v, 4) if not isinstance(v, str) else v for k, v in rud[0].items()})
    for tip in (100, 120, TIP_MAX, 170, 200):
        for c in (45, 55, 70, 90): rud.append(dict(one(c, tip, RU['thick_mm']), name='search'))
    ok = []
    for tip in (100, 120, TIP_MAX, 170, 200):                                                                        # chord that just meets the radius at each depth
        w = [r for r in rud if r['tip'] == tip and r['name'] == 'search']; cs, rs = [r['chord'] for r in w], [r['r75'] for r in w]
        if min(rs) <= RT:
            c = float(np.interp(-RT, -np.array(rs), cs)); ok.append(dict(one(c, tip, RU['thick_mm']), name='meets')); print('rudder', {k: round(v, 4) if not isinstance(v, str) else v for k, v in ok[-1].items()})
        else: print('tip depth %.0f mm: best radius %.1f m, cannot meet %.0f m' % (tip, min(rs), RT))
    old = dict(one(75, 100, 8), name='before iteration 5'); rud.append(old); print('rudder 75 x 120', {k: round(v, 4) if not isinstance(v, str) else v for k, v in old.items()})
    rbest = min((r for r in ok if r['blade_mpa'] <= 120), key=lambda r: r['drag'], default=None); rud += ok
except Exception as e: print('turning model unavailable:', repr(e))
# torsion: rotor - coupling - shaft - propeller. Water inertia from MacPherson, Puleo and Packard (2007), the same inputs as the structure track
Gs = 196e9 / 2.54; Ls = (FP - 12) / 1000; dsh = SL['shaft_d'] / 1000; Jm = SG['rotor_inertia']; Jd = pm * (.225 * Dp) ** 2; Jw = RHO * Dp ** 5 * (.00477 * rec['ear'] * rec['p_d'] - .00093)
def torsion_hz(kc, d=dsh, wf=1.0):
    ks_ = Gs * np.pi * d ** 4 / 32 / Ls; return np.sqrt(1 / (1 / ks_ + 1 / kc) * (1 / Jm + 1 / (Jd + wf * Jw))) / 2 / np.pi
CP = SL['coupling']; kd = np.array(CP['k_dyn'], float); k_at = lambda q: float(np.interp(q / CP['rated_nm'], kd[:, 0], kd[:, 1]))
def torsion_gaps(k10, k6, d=dsh, wf=1.0): f = torsion_hz(k10, d, wf); g_ = torsion_hz(k6, d, wf); return f, min(abs(f / fs - 1), abs(f / fs / rec['z'] - 1)), abs(1 - g_ / (rec['z'] * o6['rpm'] / 60))
tors = {}
for nm, (a_, b_) in {CP['name']: (k_at(o['q']), k_at(o6['q'])), **{k: (v, v) for k, v in SL['coupling_options'].items()}}.items():
    r_ = [torsion_gaps(a_, b_, wf=w) for w in (.7, 1, 1.4)]; tors[nm] = dict(k=[a_, b_], f=[float(x[0]) for x in r_], cruise=float(r_[1][1]), turn=float(r_[1][2]), cruise_worst=float(min(x[1] for x in r_)), turn_worst=float(min(x[2] for x in r_)))
    print('coupling', nm, {k: np.round(v, 2).tolist() for k, v in tors[nm].items()})
tc = tors[CP['name']]; ft = tc['f'][1]; rpm_res = 60 * ft / rec['z']
kwin = [k for k in range(20, 700, 5) if min(torsion_gaps(k, k)[1:]) >= .2]; print('coupling stiffness that clears cruise and turns with the 3/8 in shaft: %d to %d N m/rad' % (kwin[0], kwin[-1]))
turns = []                                                                 # straight-line load at 5 and 6 m/s: the boat slows while it turns
for v_, ov in ((5.0, operating_point(5.0, prop, mot, SET['choice']['esc'])), (PEP['race']['v_turn'], o6)):
    k_ = k_at(ov['q']); f_ = torsion_hz(k_); turns.append(dict(v=v_, rpm=ov['rpm'], k=k_, hz=f_, gap=abs(1 - f_ / (rec['z'] * ov['rpm'] / 60)))); print('turn', {k: round(x, 3) for k, x in turns[-1].items()})
ripple = .15 * o6['q'] * Jm / (Jm + Jd + Jw) / (2 * .07); peak_nm = o6['q'] + ripple; kwin5 = [k for k in range(20, 700, 5) if min(torsion_gaps(k, k)[1:]) >= .2 and abs(1 - torsion_hz(k) / (rec['z'] * turns[0]['rpm'] / 60)) >= .2]      # 15 % torque ripple on the resonance, 7 % damping from the propeller, as in the structure track
print('torque peak on the torsional resonance %.1f Nm; stiffness window with turns at 5 m/s %d to %d' % (peak_nm, kwin5[0], kwin5[-1]))
def structure_hz(kc, d):                                                   # the structure track's inputs: E 196 GPa, motor 1.025e-3, dry propeller .12 kg at .225 D
    ks_ = Gs * np.pi * d ** 4 / 32 / Ls; return np.sqrt(1 / (1 / ks_ + 1 / kc) * (1 / 1.025e-3 + 1 / (.12 * (.225 * Dp) ** 2 + Jw))) / 2 / np.pi
xs = dict(jaw600_10mm=structure_hz(600, .010), soft90_10mm=structure_hz(90, .010), chosen_cruise=structure_hz(tc['k'][0], dsh), chosen_turn=structure_hz(tc['k'][1], dsh)); print('structure inputs in this chain (their results: 114.4 and 84.5 Hz):', {k: round(v, 1) for k, v in xs.items()})
speeds = []
for v_ in (10.0, 12.0):                                                    # the adopted shaft line with 0.1 mm run-out, 0.05 mm eccentricity
    ov = operating_point(v_, prop, mot, SET['choice']['esc']); rr_ = ov['rpm'] / o['rpm']; fr_ = [modes(g38, S38, SS, FP, pm, a) for a in ADDED]
    fo = max((forced(g38, S38, pm, a, FP, rpms=[ov['rpm']], ecc_mm=.05) for a in ADDED), key=lambda t: t[1]); th = torsion_hz(k_at(ov['q'])); r1 = ov['rpm'] / 60
    speeds.append(dict(v=v_, rpm=ov['rpm'], q=ov['q'], im=ov['im'], bend=[sep(f, (rr_,)) for f in fr_], first_critical=min(f[0] for f in fr_) * 60 / ov['rpm'], torsion=min(abs(th / r1 - 1), abs(th / r1 / rec['z'] - 1)), move_mm=fo[0], stress=fo[1]))
    print('speed', {k: np.round(x, 3).tolist() for k, x in speeds[-1].items()})
v_cap = float(np.interp(SG['rpm_cap'], [operating_point(v, prop, mot, SET['choice']['esc'])['rpm'] for v in (10, 10.5, 11, 11.5, 12)], (10, 10.5, 11, 11.5, 12))); print('speed at the rpm limit %.1f m/s' % v_cap)
pin_nm = [np.pi / 4 * (SL['pin_d'] / 1e3) ** 2 * t * 1e6 * dsh for t in SL['pin_shear_mpa']]
Pb = 1.3 * SL['thrust_n'] + .56 * 20; l10 = (SL['bearing']['c_n'] / Pb) ** 3 * 1e6 / 60 / o['rpm']; print('pin breaks at %.1f to %.1f Nm; bearing life %.0f h at %.0f N, thrust over static rating %.2f' % (*pin_nm, l10, SL['thrust_n'], SL['thrust_n'] / SL['bearing']['c0_n']))
# strength
qlim = SET['choice']['i_motor_max'] * 60 / 2 / np.pi / mot['kv']; Tm = 1.0
def shaft_fs(d, yld=215e6):
    tau = 16 * qlim * 1.5 / np.pi / d ** 3; bend = 32 * (pm * G * 3 + .10 * o['T']) * .059 / np.pi / d ** 3; ax = o['T'] * 2 / (np.pi * d * d / 4)
    return yld / np.sqrt((bend + ax) ** 2 + 3 * tau ** 2)
fs_sh = shaft_fs(dsh)
Vt = 12.0; Ar = geo['rud_c'] * geo['rud_s'] * 1e-6; Fr = 1.0 * .5 * RHO * Vt ** 2 * Ar * 1.15
Mr = Fr * (geo['rud_s'] / 2 + SG['rudder_bearing_gap_mm']) / 1000; ds = RU['stock_mm'] / 1000
fs_ru = SG['stock_yield_mpa'] * 1e6 / (32 * Mr / np.pi / ds ** 3)
fs_304 = fs_ru * 215 / SG['stock_yield_mpa']
print('shaft FS %.1f  torsion mode %.0f Hz (blade rate passes it at %.0f rpm)  rudder force %.0f N, stock FS 304 %.2f, hardened %.2f' % (fs_sh, ft, rpm_res, Fr, fs_304, fs_ru))
vd = variants['3/8 in shaft, one bush at the aft end of the barrel']; qpk = 6.9; END = SG['shaft_fatigue_mpa']
checks = [
 check('gear-whirl', 'pep', 'Shaft bending modes clear of shaft and blade rate at the design speed', 'Beam finite elements with propeller; worst of the entrained-water range', vd['design'], 'of the rate', '>= 0.20', vd['design'] / .2 - 1, vd['design'] >= .2, 'B3 spin test with accelerometer on the strut'),
 check('gear-whirl-band', 'pep', 'Shaft bending modes clear of shaft and blade rate everywhere from 80 to 115 % of the design rpm', 'Beam finite elements with propeller; worst of the entrained-water range', vd['band'], 'of the rate', '>= 0.20', vd['band'] / .2 - 1, vd['band'] >= .2, 'B3 spin test with accelerometer on the strut'),
 check('gear-whirl-turn', 'pep', f"Shaft bending modes clear of blade rate at the {PEP['race']['v_turn']:.0f} m/s turn speed", 'Beam finite elements with propeller; worst of the entrained-water range', vd['turn'], 'of the rate', '>= 0.20', vd['turn'] / .2 - 1, vd['turn'] >= .2, 'B3 spin test with accelerometer on the strut'),
 check('gear-resonance-stress', 'pep', 'Shaft survives running on the bending resonance', f"Forced response, side force {100 * SG['side_force_share']:.0f} % of thrust at blade rate, {100 * SG['damping']:.0f} % damping (both assumed)", vd['stress'], 'MPa', f'<= {END} MPa', END / vd['stress'] - 1, vd['stress'] <= END, 'B3 spin test with accelerometer on the strut'),
 *([check('gear-rudder-turn', 'pep', f'Turns inside {RT:.0f} m at {VT} m/s with 75 % rudder (race in design.yaml)', 'Race simulator physics, lift slope by aspect ratio', rud[0]['r75'], 'm', f'<= {RT:.0f}', 1 - rud[0]['r75'] / RT, rud[0]['r75'] <= RT, 'W4 figure-eight')] if rud else []),
 check('gear-torsion', 'pep', f"Torsional mode clear of shaft and blade rate at the design speed ({CP['name']})", 'Rotor, coupling, shaft and propeller chain; coupling stiffness from the KTR ROTEX 14 table', tc['cruise'], 'of the rate', '>= 0.20', tc['cruise'] / .2 - 1, tc['cruise'] >= .2, 'B3 spin test, phase-current ripple'),
 check('gear-torsion-turn', 'pep', f"Torsional mode clear of blade rate in turns, 5 to {PEP['race']['v_turn']:.0f} m/s", 'Rotor, coupling, shaft and propeller chain; coupling stiffness at the turn torque', min(t['gap'] for t in turns), 'of the rate', '>= 0.20', min(t['gap'] for t in turns) / .2 - 1, min(t['gap'] for t in turns) >= .2, 'B3 spin test, phase-current ripple'),
 check('gear-coupling', 'pep', 'Coupling rated torque covers the torque limit', CP['name'], CP['rated_nm'], 'Nm', f'>= {qpk} Nm', CP['rated_nm'] / qpk - 1, CP['rated_nm'] >= qpk, 'B5 locked-propeller torque test'),
 check('gear-pin', 'pep', 'Brass shear pin holds twice the motor torque limit', f"{SL['pin_d']:.0f} mm C360 pin in double shear, weakest material", pin_nm[0], 'Nm', f'>= {2 * qpk} Nm', pin_nm[0] / 2 / qpk - 1, pin_nm[0] >= 2 * qpk, 'B5 locked-propeller torque test: break three pins'),
 check('gear-pin-coupling', 'pep', 'Brass shear pin breaks before the coupling passes its peak torque', f"{SL['pin_d']:.0f} mm C360 pin in double shear, strongest material", pin_nm[1], 'Nm', f"<= {CP['max_nm']} Nm", CP['max_nm'] / pin_nm[1] - 1, pin_nm[1] <= CP['max_nm'], 'B5 locked-propeller torque test: break three pins'),
 check('gear-bearing', 'pep', f"Two sealed {SL['bearing']['name']} carry {SL['thrust_n']} N thrust, one per direction", 'ISO 281 life on one bearing', l10, 'h', '>= 100 h', l10 / 100 - 1, l10 >= 100, 'B4 bollard run, block temperature'),
 check('gear-bush-speed', 'pep', 'Strut and hull bushes run inside the maker\'s dry speed limit (they run wet)', 'Surface speed of a 3/8 in shaft; igus iglidur R data', np.pi * dsh * fs, 'm/s', f"<= {SL['bush_dry_ms']} m/s", SL['bush_dry_ms'] / (np.pi * dsh * fs) - 1, np.pi * dsh * fs <= SL['bush_dry_ms'], 'B3 spin test under water, 30 min at 4,000 rpm, measure bush wear'),
 check('gear-shaft-strength', 'pep', 'Shaft survives the torque limit with a 1.5 shock factor', 'von Mises, yield 215 MPa (304; the 17-4PH in design.yaml is stronger)', fs_sh, '-', '>= 2.0', fs_sh / 2 - 1, fs_sh >= 2, 'B5 locked-propeller torque test'),
 check('gear-rudder-stock', 'pep', f"{RU['stock_mm']} mm rudder stock of {SG['stock_yield_mpa']} MPa yield holds full lift at 12 m/s", 'Cantilever below the lower rudder bearing', fs_ru, '-', '>= 1.5', fs_ru / 1.5 - 1, fs_ru >= 1.5, 'Hang weight on the blade, 2 x load')]
save('gear', speeds=speeds, turns=turns, peak_nm=peak_nm, k_window5=[kwin5[0], kwin5[-1]], structure_inputs=xs, v_cap=v_cap, torsion=tors, k_window=[kwin[0], kwin[-1]], pin_nm=pin_nm, bearing_h=l10, variants=variants, rpm_turn=o6['rpm'], shaft_len=FP - 25, supports=SUP, checks=checks, verification=V, drawn=dp0, proposed=dp1, total=[sum(dp0.values()), sum(dp1.values())], sens=sens, modes=mo, band=band, torsion_hz=ft, rudder=rud, rudder_best=rbest, candidates=okc, best=bc_, geometry=geo, base=base, fs=dict(shaft=fs_sh, stock=fs_ru, stock_304=fs_304), turn=dict(radius=RT, v=VT, software=SW, r75_software=radius(RU['chord_mm'], RU['span_mm'] - LY['rudder'][2], SW['v'], .75) if rud else None), lx=[L0, L1])
p = plt(); fig, ax = p.subplots(1, 2, figsize=(11, 4)); a = ax[0]
ks_ = list(dp0); y = np.arange(len(ks_))[::-1]
a.barh(y + .18, [dp0[k] for k in ks_], height=.32, color=SER[0], label=f'before iteration 5, {sum(dp0.values()):.0f} N'); a.barh(y - .18, [dp1[k] for k in ks_], height=.32, color=SER[1], label=f'design now, {sum(dp1.values()):.0f} N')
a.set_yticks(y, ks_); a.grid(axis='y', visible=False); a.legend(); a.set(title=f'Appendage drag at {VD:.0f} m/s', xlabel='N')
a = ax[1]; lab = ['strut and thrust\nbearing only', 'design: bushes\nin hull tube', 'extra bush\nat 280 mm']
for b, nm in ((1, 'shaft rate'), (rec['z'], 'blade rate')):
    a.axhspan(b * band[0], b * band[1], color='#e6e6e6', zorder=0); a.annotate(nm, (len(lab) - .55, b * band[0]), fontsize=8, color=globals()['C']['ink2'], va='bottom', ha='right')
for i, k in enumerate(mo): a.plot([i] * 3, mo[k][:3], 'o', ms=8, color=SER[0], mec='white', mew=2)
a.set_xticks(range(len(lab)), lab); a.set(title='Shaft bending modes against excitation bands', ylabel='Hz', xlim=(-.5, len(lab) - .5), ylim=(0, 800)); a.grid(axis='x', visible=False)
fig.tight_layout(); fig.savefig(FIGS / 'running_gear.png')
