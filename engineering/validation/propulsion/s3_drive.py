"""Stage 3: motor, controller, battery and ratio matching; operating points; launch; jam and regeneration.
Criteria set beforehand: thrust margin >= 15 % over the hump and at the design speed; duty <= 0.95 at the design speed with a half-empty pack;
motor current <= the controller limit; bus <= 55.5 V in regeneration."""
from drive import *
from navarch import race
from thermal import continuous_limit, timed_limit

CH = SET['choice']; DR = drag_table(); VD = PEP['race']['v_cruise']; rec = CH['prop']; KQF = SET['prop']['kq_metal']
RB_ = lambda m: m['r_ll'][CH['r_basis']]
P = Prop(rec['d_mm'] / 1000, rec['p_d'], rec['ear'], rec['z'], KQF)
mot, esc = MOTORS[CH['motor']], CH['esc']; ILIM = CH['i_motor_max']; IBAT = CH['i_battery_max']
MASS = PEP['mass_kg']['all_up']

# ------------------------------------------------ a) every motor, direct and belted, each with its own best propeller inside the clearance limit
zc = -PEP['layout']['propeller'][2]; dmax = zc / .6 / 1000
combos = []
for k, m in MOTORS.items():
    for ra, be in ((1.0, 1.0), (1.25, SET['belt']['eta']), (1.5, SET['belt']['eta']), (2.0, SET['belt']['eta'])):
        bst = None
        for d in np.arange(.110, dmax + 1e-6, .0025):
            for pd in np.arange(1.0, 1.401, .05):
                p = Prop(d, pd, rec['ear'], rec['z'], KQF)
                o = operating_point(VD, p, m, esc, drag=DR, ratio=ra, belt_eta=be, tw=90, r=RB_(m))
                if o is None or o['cav']['margin5'] < 1.5: continue
                t = operating_point(VD, p, m, esc, drag=lambda v: 1.15 * DR(v), ratio=ra, belt_eta=be, tw=90, bus=43.0, r=RB_(m))
                if t is None or t['duty'] > .95: continue
                if bst is None or o['p_el'] < bst[0]['p_el']: bst = (o, d, pd, t)
        if bst is None: combos.append(dict(motor=k, ratio=ra, feasible=False)); continue
        o, d, pd, t = bst
        cost = m['price'] + (SET['belt']['cost'] if ra != 1 else 0)
        c = dict(motor=k, ratio=ra, feasible=True, d_mm=d * 1000, p_d=pd, rpm=o['rpm'], rpm_m=o['rpm_m'], qm=o['qm'], i=o['im'], heat=o['pcu'] + o['pfe'], belt_loss=o['p_shaft'] * (1 / be - 1), p_el=o['p_el'], duty=o['duty'], cost=cost, mass=m['mass'] + (SET['belt']['mass_kg'] if ra != 1 else 0))
        for r_, tag in (('nom', 'nom'), ('hi', 'hi')):
            R = m['r_ll'][r_]; oo = operating_point(VD, Prop(d, pd, rec['ear'], rec['z'], KQF), m, esc, drag=DR, ratio=ra, belt_eta=be, tw=90, r=R)
            c['pel_' + tag] = oo['p_el']; c['heat_' + tag] = oo['pcu'] + oo['pfe']
        combos.append(c)
        print('%-10s x%.2f  D %.1f P/D %.2f rpm %4.0f  Tm %.2f I %4.1f  heat %3.0f (R hi %3.0f)  Pel %4.0f (R hi %4.0f) duty %.2f $%.0f %.1f kg' % (k, ra, d * 1000, pd, c['rpm'], c['qm'], c['i'], c['heat'], c['heat_hi'], c['p_el'], c['pel_hi'], c['duty'], cost, c['mass']))

# ------------------------------------------------ b) operating table for the recommendation
pk = Pack(CH['pack'], temp=30, soc=.6)
tab = []
for v in np.r_[np.arange(1, 13.01, .5)]:
    o = operating_point(v, P, mot, esc, pk, tw=80, r=RB_(mot))
    if o: tab.append({k: float(o[k]) for k in ('v', 'R', 'T', 'rpm', 'j', 'q', 'eta_o', 'p_shaft', 'im', 'iq', 'pcu', 'pfe', 'p_esc', 'p_el', 'ibat', 'vbus', 'duty', 'eta_m', 'eta_tot')} | dict(cav=float(o['cav']['margin5'])))
def limits(v, soc, r=None, dr=DR, pack=None, prop=P):
    """Available thrust over required thrust at speed v, inside current, duty and battery limits."""
    pk = pack or Pack(CH['pack'], temp=35, soc=soc)
    need = thrust_needed(v, dr(v)); f = lambda x: operating_point(v, prop, mot, esc, pk, tw=90, r=r or RB_(mot), drag=lambda _: x * dr(v))
    ok = lambda o: o is not None and o['duty'] <= .95 and o['im'] <= ILIM and o['ibat'] <= IBAT and o['cav']['tau'] <= o['cav']['lim10']
    lo, hi = .02, 60.0
    if not ok(f(lo)): return 0.0
    for _ in range(24):
        mid = .5 * (lo + hi); lo, hi = (mid, hi) if ok(f(mid)) else (lo, mid)
    return lo
vs = np.arange(1, 14.01, .5); marg = {s: [limits(v, s) for v in vs] for s in (1.0, .5, .25)}
top = {s: float(np.interp(0, -(np.array(m) - 1)[vs >= 5], vs[vs >= 5])) for s, m in marg.items()}
hump = min(limits(v, .5) for v in np.arange(2.5, 6.1, .5)); mdes = limits(VD, .5)
print('thrust margin over drag: hump min %.2f, design %.2f; top speed by charge' % (hump, mdes), top)

# ------------------------------------------------ c) race time and energy against cruise speed
def avail(v, soc=.5): return limits(max(v, .5), soc) * DR(max(v, .5))
va = np.arange(.5, 13.1, .5); av = np.array([avail(v) for v in va])
R_ = PEP['race']; sweep = []
for vc in (3, 4, 5, 6, 7, 8, 9, 9.5, 10, 10.5, 11, 11.5):
    if np.interp(vc, va, av) < DR(vc): continue
    t, log = race.race_time(vc, min(R_['v_turn'], vc), R_['turn_radius'], lambda v: np.interp(v, va, av), DR, MASS, R_['mark_spacing_m'])
    _, gv, gf = window_means(log, t, 2.0); ps = [operating_point(max(vi, .5), P, mot, esc, pk, tw=80, r=RB_(mot), drag=lambda _, f=fi: max(f, 1)) for vi, fi in zip(gv, gf)]
    pe = np.array([o['p_el'] if o else np.nan for o in ps]); dtl = np.full(len(pe), 2.0); dtl[-1] = t - 2.0 * (len(pe) - 1); k = np.isfinite(pe)
    E = float((pe[k] * dtl[k]).sum() / 3600) + SET['hotel_w'] * t / 3600
    sweep.append(dict(v=vc, t=t, wh=E, wh_mile=E / 2, avg=2 * M_PER_MILE / t, miss=float(1 - k.mean()))); print('cruise %.1f m/s: race %.1f min, %.0f Wh, average %.1f m/s' % (vc, t / 60, E, 2 * M_PER_MILE / t))

# ------------------------------------------------ d) launch: throttle ramp to the current limit
def launch(soc=1.0, ramp=SET['launch']['ramp_s'], dmul=1.0, vent=False):
    pk = Pack(CH['pack'], temp=30, soc=soc); v = 0.0; t = 0.0; L = []; dt = .02
    kt = 60 / 2 / np.pi / mot['kv']
    while t < 25 and v < VD:
        lim = ILIM * min(1, t / ramp); q = max(lim * kt - SET['shaft_friction_nm'] - .1, .05); a = max(adv(v), .05)
        # speed at which the propeller absorbs the torque, then limits
        lo, hi = 1.0, 200.0
        for _ in range(30):
            n = .5 * (lo + hi); lo, hi = (n, hi) if P.at_rpm(60 * n, a)[1] < q else (lo, n)
        n = .5 * (lo + hi); th, qq = P.at_rpm(60 * n, a); ms = motor_state(mot, qq + SET['shaft_friction_nm'], 60 * n, 60, RB_(mot)); vb = pk.voc()
        s = pk.solve(ms['p_in'] + esc_loss(esc, ms['iq'], vb))
        if s is None or s[0] > IBAT or ms['v'] > .95 * s[1]:
            lo, hi = 1.0, n
            for _ in range(24):
                n = .5 * (lo + hi); th, qq = P.at_rpm(60 * n, a); ms = motor_state(mot, max(qq, .01) + SET['shaft_friction_nm'], 60 * n, 60, RB_(mot)); s = pk.solve(ms['p_in'] + esc_loss(esc, ms['iq'], vb))
                lo, hi = (lo, n) if (s is None or s[0] > IBAT or ms['v'] > .95 * s[1]) else (n, hi)
        cv = cavitation(P, max(th, 1), a, n); cavm = cv['margin5']; th *= min(1, cv['lim10'] / cv['tau'])      # thrust breakdown beyond 10 % back cavitation
        if vent and 2.2 < v < 5: th *= .75
        f = th * np.cos(np.radians(PEP['propulsion']['shaft_angle_deg'] + 5)) * (1 - SET['prop']['thrust_deduction'])
        L.append((t, v, f, dmul * DR(v), ms['i'], s[0] if s else np.nan, 60 * n, cavm)); v += (f - dmul * DR(v)) / (MASS * 1.08) * dt; t += dt; pk.step(s[0] if s else IBAT, dt)
    return np.array(L)
La = launch(); Lw = launch(soc=.3, dmul=1.2, vent=True)
t_of = lambda L, v: float(np.interp(v, L[:, 1], L[:, 0])) if L[:, 1].max() >= v else None
print('launch: to 5 m/s %.1f s, to 9.5 m/s %s s; bad case (+20%% drag, 30%% charge, 25%% thrust lost to ventilation 2-5 m/s): to 5 m/s %s, to 9.5 %s; min cav margin %.2f' % (t_of(La, 5), t_of(La, 9.5), t_of(Lw, 5), t_of(Lw, 9.5), np.nanmin(La[10:, 7])))

# ------------------------------------------------ e) stall, jam, regeneration
R90 = mot['r_ll']['hi'] * (1 + CU * 65); pst = ILIM ** 2 * R90; cw = .16 * mot['mass'] * 385
t_stall = (120 - 80) / (pst * 1.5 / cw)                                   # one phase carries up to 1.5 x the average loss at standstill, no conduction credit
i_bat_stall = (pst + esc_loss(esc, ILIM * 1.155, 46)) / 46
gc = SET['gear_choice']; d_sh = PEP['components']['shaft']['dia_mm'] / 1000; ks = 77e9 * np.pi * d_sh ** 4 / 32 / .62; ks = 1 / (1 / ks + 1 / gc['coupling_nm_rad'])
o10 = operating_point(VD, P, mot, esc); w = o10['rpm'] * 2 * np.pi / 60; q_jam = w * np.sqrt(gc['rotor_inertia'] * ks); q_y = 215e6 / np.sqrt(3) * np.pi * d_sh ** 3 / 16
q_y8 = 215e6 / np.sqrt(3) * np.pi * .008 ** 3 / 16
qpin = SET['shear_pin']; q_pin = 2 * np.pi / 4 * (qpin['d_mm'] / 1000) ** 2 * qpin['tau_mpa'] * 1e6 * d_sh / 2; q_op = ILIM * 60 / 2 / np.pi / mot['kv']
C_bus = SET['bus_capacitance_uf'] * 1e-6; Erot = .5 * gc['rotor_inertia'] * w ** 2; v_dump = np.sqrt(50.4 ** 2 + 2 * Erot / C_bus)
pk1 = Pack(CH['pack'], 30, 1.0); v_regen = pk1.voc() + SET['regen_a'] * (pk1.r0() + pk1.rw)
print('stall %.0f W copper, winding +40 K in %.0f s, battery %.1f A; hard jam torque %.0f Nm against shaft yield %.0f (8 mm: %.0f), pin %.1f, running limit %.1f; regen with contactor open would push the bus to %.0f V' % (pst, t_stall, i_bat_stall, q_jam, q_y, q_y8, q_pin, q_op, v_dump))

d50 = operating_point(VD, P, mot, esc, Pack(CH['pack'], 35, .5), tw=90, r=RB_(mot))
checks = [
 check('drive-hump', 'pep', 'Thrust margin over the hump (2.5-6 m/s), half-charged pack', 'Propeller, motor, controller and battery limits together', hump - 1, '-', '>= 0.15', (hump - 1) / .15 - 1, hump >= 1.15, 'W2 bollard pull and W3 speed run'),
 check('drive-design', 'pep', f'Thrust margin at {VD} m/s, half-charged pack', 'Propeller, motor, controller and battery limits together', mdes - 1, '-', '>= 0.15', (mdes - 1) / .15 - 1, mdes >= 1.15, 'W3 speed run'),
 check('drive-duty', 'pep', f'Controller duty at {VD} m/s, half-charged pack', 'Field-oriented voltage equation', d50['duty'], '-', '<= 0.95', .95 / d50['duty'] - 1, d50['duty'] <= .95, 'W3 controller log'),
 check('drive-launch', 'pep', 'Reaches 9.5 m/s from rest in the bad case (+20 % drag, 30 % charge, partial ventilation)', 'Time-domain launch', t_of(Lw, 9.5) or 99, 's', '<= 25 s', 25 / (t_of(Lw, 9.5) or 99) - 1, t_of(Lw, 9.5) is not None, 'W3 speed run'),
 check('drive-regen', 'pep', 'Bus voltage in regeneration on a full pack', f"{SET['regen_a']} A regenerative limit", v_regen, 'V', '<= 55.5 V', 55.5 / v_regen - 1, v_regen <= 55.5, 'B2 throttle chop on the bench'),
 check('drive-regen-open', 'pep', 'Bus voltage if the contactor opens, with braking and regeneration set to 0 in the controller (with braking on it would be far over the limit)', 'Rotor energy into the bus capacitors', v_dump if SET['regen_a'] > 0 else 50.4, 'V', '<= 75 V', 75 / (v_dump if SET['regen_a'] > 0 else 50.4) - 1, SET['regen_a'] == 0 or v_dump < 75, 'B2 contactor-open test at low speed'),
 check('drive-jam', 'pep', 'Hard propeller strike shears the pin before the shaft yields', 'Rotor inertia against shaft stiffness; pin strength', q_pin, 'Nm', f'between {1.3 * q_op:.0f} and {.8 * q_y:.0f} Nm', min(q_pin / (1.3 * q_op), .8 * q_y / q_pin) - 1, 1.3 * q_op <= q_pin <= .8 * q_y, 'B5 pin shear test with a torque wrench'),
 check('drive-stall', 'pep', 'Weed jam: time to add 40 K to the winding at the current limit', 'Adiabatic, worst phase, high resistance', t_stall, 's', '>= 3 s stall cut-off', t_stall / 3 - 1, t_stall >= 3, 'B5 locked-rotor test'),
]
save('drive', checks=checks, combos=combos, table=tab, vs=vs, margins={str(k): v for k, v in marg.items()}, top={str(k): v for k, v in top.items()}, sweep=sweep, launch=dict(nominal=La[::10], bad=Lw[::10], t5=t_of(La, 5), t95=t_of(La, 9.5), bad95=t_of(Lw, 9.5)),
     jam=dict(p_stall=pst, t40=t_stall, ibat=i_bat_stall, q_jam=q_jam, q_yield=q_y, q_yield8=q_y8, q_pin=q_pin, q_limit=q_op, v_dump=v_dump, v_regen=v_regen), avail=[va, av], hump=hump, design=mdes)

p = plt(); fig, ax = p.subplots(2, 2, figsize=(11.5, 7.6))
a = ax[0, 0]; v = np.array([t['v'] for t in tab])
a.plot(vs, [DR(x) for x in vs], color=SER[1], label='hull drag'); 
for i, (s, lab) in enumerate(((1.0, 'full pack'), (.25, '25 % charge'))): a.plot(vs, np.array(marg[s]) * np.array([DR(x) for x in vs]), color=[SER[0], '#84b9f3'][i], label=f'available, {lab}')
a.axvline(VD, color=globals()['C']['ink2'], lw=1.5, dashes=(6, 4)); a.annotate(f'design {VD:.0f} m/s', (VD, 0), xytext=(4, 4), textcoords='offset points', fontsize=8, color=globals()['C']['ink2'])
a.set(title='Thrust available and needed', xlabel='boat speed, m/s', ylabel='horizontal force, N', ylim=(0, None)); a.legend()
a = ax[0, 1]; tq = np.linspace(.3, 7, 60); rp = np.linspace(500, 6500, 60); E = np.array([[motor_state(mot, t, n, 80, RB_(mot))['eta'] if motor_state(mot, t, n, 80, RB_(mot))['v'] < .95 * 45 else np.nan for n in rp] for t in tq])
from matplotlib.colors import LinearSegmentedColormap as LC
cs = a.contourf(rp, tq, E * 100, levels=[50, 60, 70, 75, 80, 84, 86, 88, 90, 92], cmap=LC.from_list('b', ['#cce3fd', '#84b9f3', '#257de0', '#0e3d7e'])); fig.colorbar(cs, ax=a)
a.plot([t['rpm'] for t in tab], [t['q'] for t in tab], color=SER[1]); 
for t in tab:
    if t['v'] in (4, 7, 10, 12): a.plot(t['rpm'], t['q'], 'o', ms=8, color=SER[1], mec='white', mew=2); a.annotate(f"{t['v']:.0f} m/s", (t['rpm'], t['q']), xytext=(7, -10), textcoords='offset points', fontsize=8.5, color=globals()['C']['ink'], bbox=dict(fc='white', ec='none', pad=1.2, alpha=.85))
a.grid(False); a.set(title=f"Motor efficiency, %, {CH['motor']}, with the boat's operating line", xlabel='rpm', ylabel='shaft torque, Nm')
a = ax[1, 0]
for L, lab, c in ((La, 'nominal', SER[0]), (Lw, '+20 % drag, 30 % charge, ventilation', SER[1])): a.plot(L[:, 0], L[:, 1], color=c, label=lab)
a.set(title='Launch to planing speed', xlabel='s', ylabel='boat speed, m/s'); a.legend(loc='lower right')
a = ax[1, 1]; a.plot([s['avg'] for s in sweep], [s['wh'] for s in sweep], 'o-', color=SER[0], mec='white', ms=7)
b_ = SET['packs'][CH['pack']]; us = .8 * b_['ah'] * b_['series'] * 3.8; refline(a, us, f"80 % of {b_['label']}: {us:.0f} Wh")
for s in sweep:
    if s['v'] in (3, 6, 8, 10): a.annotate(f"{s['v']:.0f} m/s, {s['t']/60:.1f} min", (s['avg'], s['wh']), xytext=(6, -11), textcoords='offset points', fontsize=8, color=globals()['C']['ink2'])
a.set(title='Energy for two miles', xlabel='average speed including turns, m/s', ylabel='Wh from the battery', ylim=(0, us * 1.15)); fig.tight_layout(); fig.savefig(FIGS / 'drivetrain.png')
