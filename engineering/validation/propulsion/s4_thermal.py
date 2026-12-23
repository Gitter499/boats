"""Stage 4: temperatures of motor, controller, battery and compartment in 30 C air and full sun; continuous power limits; cooling choice;
acceptance limit on the winding resistance measured by the controller.
Criteria set beforehand (README): winding and controller at least 20 K below their limits (120 C winding, 85 C controller)."""
from drive import *
from thermal import *

CH = SET['choice']; rec = CH['prop']; P = Prop(rec['d_mm'] / 1000, rec['p_d'], rec['ear'], rec['z'], SET['prop']['kq_metal'])
mot = MOTORS[CH['motor']]; esc = CH['esc']; RB = mot['r_ll'][CH['r_basis']]; DR = drag_table(); VD = PEP['race']['v_cruise']; cool = CH['cooling']
dr = load('drive'); va, av = map(np.array, dr['avail']); avail = lambda v: np.interp(v, va, av)
V = []

# ---- plausibility: continuous free-air power the network allows the 7070 at 80 K rise, against the vendor's 2,200 W (basis of that rating unknown)
m7 = MOTORS['7070-110']; rp = 48 * m7['kv'] * .87
def free_air(m, tq, rpm):
    """Same motor network in still-room air instead of a closed boat."""
    c, g = motor_nodes(m, 'closed'); x = np.full(3, 25.0)
    for _ in range(60):
        s = motor_state(m, tq, rpm, min(x[0], 400))
        A = np.array([[g['ws'], -g['ws'], 0], [-g['ws'], g['ws'] + g['sk'] + g['sa'], -g['sk']], [0, -g['sk'], g['sk'] + g['ka']]])
        x = np.linalg.solve(A, [s['pcu'], s['pfe'] + g['sa'] * 25, g['ka'] * 25])
    return x
lo, hi = .1, 9.0
for _ in range(30): mid = .5 * (lo + hi); lo, hi = (mid, hi) if free_air(m7, mid, rp)[0] <= 105 else (lo, mid)
V.append(verif('7070 continuous power in 25 C room air at 80 K winding rise', 'vendor rating 2,200 W, basis not stated, ' + m7['curve_url'], lo * rp * np.pi / 30, 2200, 25)); print('7070 free-air continuous: %.0f W against 2,200 W rated' % (lo * rp * np.pi / 30))
# closed form: adiabatic heating of the winding node
n = Net(mot, 'closed'); T0 = n.T['winding']; n.g['ws'] = 0
for _ in range(100): n.step(.1, 200, 0, 0)
V.append(verif('Winding heating with heat paths cut, 200 W for 10 s', 'closed form P t / (m c)', n.T['winding'] - T0, 200 * 10 / n.c['w'], .5))

# ---- continuous and timed limits of every motor at the propeller speed for the design speed
o = operating_point(VD, P, mot, esc, r=RB); rpm = o['rpm']; need = o['q']; pneed = o['p_shaft']
lim = []
for k, m in MOTORS.items():
    for cl in TH['cooling']:
        if cl == 'jacket' and m['build'] != 'inrunner': continue
        for tag in ('nom', 'hi'):
            r = m['r_ll'][tag]
            c, cp_ = continuous_limit(m, cl, rpm, r); s, sp = timed_limit(m, cl, rpm, 7, r)
            lim.append(dict(motor=k, cooling=cl, r=tag, r_ll=r, q_cont=c, p_cont=cp_, q_7min=s, p_7min=sp))
    f = {(l['cooling'], l['r']): l for l in lim if l['motor'] == k}
    print('%-10s continuous shaft W (R nominal / R high): ' % k + '  '.join(f"{cl} {f[(cl,'nom')]['p_cont']:.0f}/{f[(cl,'hi')]['p_cont']:.0f}" for cl in TH['cooling'] if (cl, 'nom') in f))
    print('%-10s 7-minute shaft W:                         ' % '' + '  '.join(f"{cl} {f[(cl,'nom')]['p_7min']:.0f}/{f[(cl,'hi')]['p_7min']:.0f}" for cl in TH['cooling'] if (cl, 'nom') in f))
print('needed at %.0f m/s: %.0f W, %.2f Nm at %.0f rpm' % (VD, pneed, need, rpm))

# ---- race transients
_prof = {}
def profile(vc, mult, dt):
    k = (vc, mult, dt)
    if k not in _prof: _prof[k] = race_profile(vc, avail, lambda v: DR(v) * mult, dt=dt)
    return _prof[k]
def run(vc, cooling, r=None, drag_mult=1.0, m=None, laps=1, soak_min=0, pack=CH['pack'], amb=None, sun=None, dt=1.0, prop=P, hump=None):
    """Two miles at cruise vc (or stuck at constant speed `hump` with the given drag multiplier)."""
    m = m or mot; nt = Net(m, cooling, esc, r=r, amb=amb, sun=sun); pk = Pack(pack, temp=nt.T['air'], soc=1.0); d = lambda v: DR(v) * drag_mult
    if hump:
        t = 2 * M_PER_MILE / hump; g = np.arange(dt / 2, t, dt); v = np.full(len(g), hump); f = np.full(len(g), d(hump))
    else: t, g, v, f = profile(vc, drag_mult, dt)
    cache, H = {}, []
    for ti, vi, fi in zip(g, v, f):
        k = (round(vi, 1), round(fi))
        if k not in cache: cache[k] = load_point(vi, fi, prop)
        q, n_ = cache[k]; s = motor_state(m, q, n_, nt.T['winding'], r); vb = pk.voc(); pe = esc_loss(esc, s['iq'], vb); z = pk.solve(s['p_in'] + pe + SET['hotel_w'])
        if z is None: H.append([ti, vi, *nt.T.values(), pk.t, pk.soc, np.nan, np.nan, s['i']]); break
        pb = pk.step(z[0], dt, hA=.25, tamb=nt.T['air']); nt.step(dt, s['pcu'], s['pfe'], pe, pb, moving=vi > TH['pickup']['v_min'])
        H.append([ti, vi, *nt.T.values(), pk.t, pk.soc, z[1], z[0], s['i']])
        if pk.soc < 0: break
    return np.array(H)
col = ['t', 'v', 'winding', 'core', 'case', 'mount', 'esc', 'air', 'deck', 'battery', 'soc', 'vbus', 'ibat', 'i']; ix = {c: i for i, c in enumerate(col)}
cases = {}
for nm, kw in {'fast race': dict(vc=VD), 'fast race, high resistance': dict(vc=VD, r=mot['r_ll']['hi']), '45-minute race at 1.2 m/s': dict(vc=1.0, hump=2 * M_PER_MILE / 2700, r=RB),
               'stuck on the hump at 4.5 m/s, drag +30 %': dict(vc=1.0, hump=4.5, drag_mult=1.3, r=RB)}.items():
    for cl in TH['cooling']:
        if cl == 'jacket': continue
        kw2 = {k: v for k, v in kw.items() if k != 'vc'}; H = run(kw['vc'], cl, **kw2, dt=1.0 if 'minute' not in nm else 2.0)
        cases[nm, cl] = H; print('%-42s %-12s winding %.0f  esc %.0f  air %.0f  battery %.0f  soc end %.2f' % (nm, cl, H[:, ix['winding']].max(), H[:, ix['esc']].max(), H[:, ix['air']].max(), H[:, ix['battery']].max(), H[-1, ix['soc']]))
# time-step convergence
Tdt = [run(VD, cool, dt=d)[:, ix['winding']].max() for d in (2.0, 1.0, .5)]
V.append(verif('Peak winding temperature, 1 s step against 0.5 s step', 'time-step convergence', Tdt[1], Tdt[2], 1))

# ---- scoop, tube and plate: flow from ram pressure less friction and lift; film coefficient from Gnielinski
def scoop(v):
    q = TH['pickup']; d, L = q['tube_id_mm'] / 1000, q['tube_len_m']; dp = q['recovery'] * .5 * RHO * v * v - RHO * G * q['lift_m']
    if dp <= 0: return 0.0, 0.0
    mu, k, pr_ = 8.9e-4, .61, 6.1; u = 1.0
    for _ in range(60):
        re = max(RHO * u * d / mu, 100); fr = 64 / re if re < 2300 else .316 * re ** -.25; u = .5 * u + .5 * np.sqrt(2 * dp / RHO / (q['k_loss'] + fr * L / d))
    fg = (.79 * np.log(max(re, 3000)) - 1.64) ** -2; nu = 3.66 if re < 2300 else (fg / 8) * (max(re, 3000) - 1000) * pr_ / (1 + 12.7 * np.sqrt(fg / 8) * (pr_ ** (2 / 3) - 1))
    m_ = RHO * u * np.pi / 4 * d * d; ha = nu * k / d * np.pi * d * q['plate_tube_m']; ua = m_ * 4186 * (1 - np.exp(-ha / m_ / 4186)); return m_ * 60, 1 / (1 / ua + q['plate_r_k_w'])
flow = {v: scoop(v) for v in (1.2, 2, 3, 4.5, 7, 10)}
print('scoop: L/min and W/K from plate to river', {k: (round(a, 2), round(b, 1)) for k, (a, b) in flow.items()})

# ---- largest winding resistance that still keeps 100 C, per cooling and speed; the controller measures this in motor detection
def r_max(cooling, vc, m=mot, **kw):
    f = lambda r: run(vc, cooling, r=r, m=m, dt=2.0, **kw)[:, ix['winding']].max()
    lo, hi = .005, .15
    if f(lo) > WL: return 0.0
    if f(hi) <= WL: return hi
    for _ in range(9):
        mid = .5 * (lo + hi); lo, hi = (mid, hi) if f(mid) <= WL else (lo, mid)
    return lo
acc = {k: {f'{cl}': dict(at_design=r_max(cl, VD, m), at_9=r_max(cl, 9.0, m)) for cl in ('fan', 'water_plate', 'water_fan')} for k, m in MOTORS.items()}
for k in acc: print('largest line-to-line resistance for 100 C winding,', k, {c: {a: round(1000 * b, 1) for a, b in v.items()} for c, v in acc[k].items()}, 'mohm; published', {a: 1000 * b for a, b in MOTORS[k]['r_ll'].items()})

# ---- fastest cruise that keeps 100 C in the winding for two miles, by motor, and the two controllers compared
def v_safe(k, cooling, tag):
    m = MOTORS[k]; f = lambda v: run(v, cooling, r=m['r_ll'][tag], m=m, dt=2.0)[:, ix['winding']].max() <= WL
    lo, hi = 5.0, 11.0
    if not f(lo): return 0.0
    if f(hi): return hi
    for _ in range(5): mid = .5 * (lo + hi); lo, hi = (mid, hi) if f(mid) else (lo, mid)
    return lo
vsafe = {k: {f'{cl}/{t}': v_safe(k, cl, t) for cl in ('closed', 'fan', 'water_plate', 'water_fan') for t in ('nom', 'hi')} for k in MOTORS}
for k in vsafe: print('fastest cruise with the winding at or below 100 C,', k, {a: round(b, 1) for a, b in vsafe[k].items()})
escs = {}
for e_ in ('75100', '75200'):
    for cl in ('closed', 'water_plate'):
        o_ = operating_point(VD, P, mot, e_, tw=90, r=RB); nt = Net(mot, cl, e_)
        for _ in range(420): nt.step(1.0, o_['pcu'], o_['pfe'], esc_loss(e_, o_['iq'], 46))
        escs[f'{e_}/{cl}'] = dict(loss=esc_loss(e_, o_['iq'], 46), t_7min=nt.T['esc'], iq=o_['iq'], share=o_['iq'] / SET['esc'][e_]['i_cont'])
print('controller after 7 min at the design speed:', {k: {a: round(b, 2) for a, b in v.items()} for k, v in escs.items()})

F1, F2, F3, F4 = (cases[k, cool] for k in ('fast race', 'fast race, high resistance', '45-minute race at 1.2 m/s', 'stuck on the hump at 4.5 m/s, drag +30 %'))
mx = lambda H, c: float(H[:, ix[c]].max()); LW, LE = TH['limits']['winding_c'], TH['limits']['esc_c']
checks = []
def tc(id, claim, H, c, lim_, test='B2 dynamometer or tethered run with winding thermistor log'):
    v = mx(H, c); checks.append(check(id, 'pep', claim, f"Lumped network, {TH['cooling'][cool]['label']}, 30 C air, full sun", v, 'C', f'<= {lim_:.0f}', (lim_ - v) / (lim_ - TH['ambient']['air_c']), v <= lim_, test))
tc('therm-winding-race', 'Motor winding stays cool enough in the two-mile race at the design speed, nominal winding resistance', F1, 'winding', LW - 20)
tc('therm-winding-race-hiR', 'Motor winding stays cool enough in the two-mile race at the design speed, highest published winding resistance', F2, 'winding', LW - 20)
tc('therm-winding-hump', 'Motor winding stays cool enough when stuck at 4.5 m/s for two miles with 30 % more drag', F4, 'winding', LW - 20)
tc('therm-winding-slow', 'Motor winding stays cool enough in a 45-minute race at 1.2 m/s', F3, 'winding', LW - 20)
tc('therm-esc-race', 'Controller case stays cool enough in the two-mile race', F1, 'esc', LE - 20)
tc('therm-esc-hump', 'Controller case stays cool enough when stuck at 4.5 m/s with 30 % more drag', F4, 'esc', LE - 20)
tc('therm-battery', 'Battery cells stay cool enough in the two-mile race', F1, 'battery', TH['limits']['battery_c'] - 5)
tc('therm-air', 'Air in the closed hull stays cool enough in the two-mile race', F1, 'air', TH['limits']['avionics_air_c'])
tc('therm-air-slow', 'Air in the closed hull stays cool enough in a 45-minute race', F3, 'air', TH['limits']['avionics_air_c'])
none = cases['fast race', 'closed']; checks.append(check('therm-winding-uncooled', 'pep', 'Motor winding in the two-mile race with no water plate and no fan', 'Lumped network, closed hull', mx(none, 'winding'), 'C', f'<= {LW - 20}', (LW - 20 - mx(none, 'winding')) / 70, mx(none, 'winding') <= LW - 20, 'B2'))
save('thermal', v_safe=vsafe, esc=escs, scoop={str(k): v for k, v in flow.items()}, checks=checks, verification=V, limits=lim, need=dict(q=need, p=pneed, rpm=rpm), accept={k: v for k, v in acc.items()}, cases={f'{a} | {b}': dict(winding=mx(H, 'winding'), esc=mx(H, 'esc'), air=mx(H, 'air'), battery=mx(H, 'battery'), soc=float(H[-1, ix['soc']])) for (a, b), H in cases.items()}, dt=Tdt)

p = plt(); fig, ax = p.subplots(1, 3, figsize=(14.5, 4.4)); a = ax[0]
for i, (c, l) in enumerate((('winding', 'winding'), ('case', 'rotor'), ('esc', 'controller'), ('battery', 'battery'), ('air', 'compartment air'))): a.plot(F2[:, 0] / 60, F2[:, ix[c]], color=SER[i], label=l)
no2 = cases['fast race, high resistance', 'closed']; a.plot(no2[:, 0] / 60, no2[:, ix['winding']], color=SER[0], lw=1.5, dashes=(3, 2), label='winding, no cooling')
refline(a, LW - 20, f'limit less 20 K'); a.set(title=f'Two miles at {VD:.0f} m/s, high winding resistance', xlabel='minutes', ylabel='C', ylim=(20, 165)); a.legend(fontsize=8, ncol=2, loc='upper left')
a = ax[1]; ks = list(MOTORS); w = .26; lab = {'closed': 'no cooling', 'fan': 'fan', 'water_fan': 'water plate and fan'}
for i, cl in enumerate(lab):
    g = lambda k, t: next(l['p_cont'] for l in lim if l['motor'] == k and l['cooling'] == cl and l['r'] == t)
    x = np.arange(len(ks)) + (i - 1) * (w + .02); a.bar(x, [g(k, 'nom') for k in ks], w, color=SER[i], label=lab[cl]); a.vlines(x, [g(k, 'hi') for k in ks], [g(k, 'nom') for k in ks], color=globals()['C']['ink'], lw=1.5)
a.axhline(pneed, color=globals()['C']['ink2'], lw=1.5, dashes=(6, 4)); a.annotate(f'needed at {VD:.0f} m/s', (4.45, pneed), ha='right', va='bottom', fontsize=8, color=globals()['C']['ink2'], xytext=(0, 3), textcoords='offset points')
a.set_xticks(range(len(ks)), ks, fontsize=8); a.set(title='Continuous shaft power (black: high resistance)', ylabel='W', ylim=(0, 3100)); a.legend(fontsize=8, ncol=3, loc='upper center'); a.grid(axis='x', visible=False)
a = ax[2]
for i, (H, l) in enumerate(((F3, '45-minute race'), (F4, 'stuck at 4.5 m/s, drag +30 %'))): a.plot(H[:, 0] / 60, H[:, ix['winding']], color=SER[i], label='winding, ' + l); a.plot(H[:, 0] / 60, H[:, ix['air']], color=SER[i], lw=1.5, dashes=(3, 2), label='air, ' + l)
refline(a, LW - 20, 'winding limit less 20 K'); a.set(title='Long cases', xlabel='minutes', ylabel='C', ylim=(20, 165)); a.legend(fontsize=8, loc='upper right')
fig.tight_layout(); fig.savefig(FIGS / 'thermal.png')
