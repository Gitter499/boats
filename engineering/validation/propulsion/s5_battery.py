"""Stage 5: energy and sag for both boats. Equivalent circuit: rest voltage, series resistance, one RC pair, Arrhenius temperature, ageing factor.
Criteria set beforehand: PEP finishes two miles at the design speed inside 80 % depth with at least 15 % of that energy left; bus never below
3.2 V per cell; RoboBoat completes a 30-minute run on the worst mission with 20 % of the usable energy left."""
from drive import *
CH = SET['choice']; rec = CH['prop']; P = Prop(rec['d_mm'] / 1000, rec['p_d'], rec['ear'], rec['z'], SET['prop']['kq_metal']); mot, esc = MOTORS[CH['motor']], CH['esc']
R_ = mot['r_ll'][CH['r_basis']]; DR = drag_table(); VD = PEP['race']['v_cruise']; d3 = load('drive'); va, av = map(np.array, d3['avail']); avail = lambda v: np.interp(v, va, av)
DOD = .8; V = []
# verification: constant-current discharge against the closed-form RC response and charge balance
pk = Pack('zeee_12s8', 25, .6); s0, r0 = pk.soc, pk.r0(); r1 = .35 * r0
for _ in range(100): pk.step(40, .25)
V.append(verif('RC pair after 25 s at 40 A', 'closed form I R1 (1 - exp(-t/tau))', pk.v1, 40 * r1 * (1 - np.exp(-1)), 3)); V.append(verif('Charge removed', 'I t / 3600', s0 - pk.soc, 40 * 25 / 3600 / 8, .1))
E = 0; pk = Pack('zeee_12s8', 25, 1.0)
while pk.soc > .2: i, vb = pk.solve(355); pk.step(i, 1.0); E += i * vb / 3600
print('one 12S 8 Ah pack delivers %.0f Wh to 80 %% depth at 1C' % E)


def race(vc, pack, temp=30., rs=1.0, cap=1.0, dm=1.0, soc0=1.0, dt=1.0, r=R_):
    t, g, v, f = race_profile(vc, avail, lambda x: DR(x) * dm, dt=dt); pk = Pack(pack, temp, soc0, rs, cap); vmin, E, Eloss = 99, 0, 0; c = {}
    for vi, fi in zip(v, f):
        k = (round(vi, 1), round(fi)); 
        if k not in c: q, n = load_point(vi, fi, P); s = motor_state(mot, q, n, 80, r); c[k] = s['p_in'] + esc_loss(esc, s['iq'], 45) + SET['hotel_w']
        z = pk.solve(c[k])
        if z is None: return dict(t=t, ok=False, vmin=0, wh=np.nan, soc=0, temp=pk.t, imax=np.nan, left=-1)
        Eloss += pk.step(z[0], dt, .25, temp) * dt / 3600; vmin = min(vmin, z[1]); E += z[0] * z[1] * dt / 3600
        if pk.soc <= .02: return dict(t=t, ok=False, vmin=vmin, wh=E, soc=0, temp=pk.t, imax=z[0], left=-1)
    return dict(t=t, ok=True, vmin=vmin, wh=E, loss=Eloss, soc=pk.soc, temp=pk.t, left=1 - (1 - pk.soc) / DOD)
rows = []
for pack in ('zeee_12s8', 'hk_12s16', 'zeee_12s16'):
    for vc in (8, 9, 10, 11):
        for nm, kw in (('nominal', {}), ('cold and aged', dict(temp=12, rs=1.5, cap=.9)), ('aged, +20 % drag', dict(temp=30, rs=1.5, cap=.9, dm=1.2))):
            q = race(vc, pack, **kw); rows.append(dict(pack=pack, v=vc, case=nm, **q))
        a, b, c = rows[-3:]; print('%-10s %2d m/s: %.1f min, %.0f Wh, left of usable %.0f %% / %.0f %% / %.0f %%, min bus %.1f / %.1f / %.1f V, end temp %.0f C' % (pack, vc, a['t'] / 60, a['wh'], 100 * a['left'], 100 * b['left'], 100 * c['left'], a['vmin'], b['vmin'], c['vmin'], a['temp']))
get = lambda pack, v, case: next(r for r in rows if r['pack'] == pack and r['v'] == v and r['case'] == case)
n, w = get(CH['pack'], VD, 'nominal'), get(CH['pack'], VD, 'aged, +20 % drag'); wc = get(CH['pack'], VD, 'cold and aged')
E1 = race(VD, CH['pack'], dt=.5)['wh']; V.append(verif('Race energy, 1 s step against 0.5 s step', 'time-step convergence', n['wh'], E1, 1))
# ---- RoboBoat missions
th = load('thrusters'); hold = {float(k): v for k, v in th['hold'].items()}; hm = {float(k): v for k, v in th['hold_mean'].items()}; cr = {float(k): v for k, v in th['cruise'].items()}; S6 = SET['roboboat']
hot = S6['hotel_w']; H = lambda u, d: float(np.interp(u, list(d), list(d.values())))
missions = {'typical run: 60 % transit at 1.0 m/s, 40 % holding in 4 m/s wind': .6 * cr[1.0] + .4 * hm[4.0] + hot, 'busy run: transit at 1.5 m/s, 40 % holding in 6 m/s': .6 * cr[1.5] + .4 * hm[6.0] + hot,
            'worst: hold station beam-on in 8 m/s with gusts': H(8 * 1.0, hold) * 1.2 ** 3 / 1.2 + hot, 'speed gate at 2 m/s throughout': cr[2.0] + hot}
rb = []
for pack in ('rb_4s10', 'rb_4s20', 'rb_4s40'):
    b = SET['packs'][pack]; use = DOD * .9 * b['ah'] * b['series'] * 3.8
    for m, pw in missions.items():
        i = pw / 14.5; q = Pack(pack, 30, .3, 1.5); s = q.solve(pw); rb.append(dict(pack=pack, mission=m, w=pw, usable_wh=use, minutes=60 * use / pw, runs30=use / (pw * .5), margin30=1 - pw * .5 / use, vmin=s[1]))
        print('%-8s %-62s %.0f W  %.0f min  %.1f runs of 30 min, bus %.1f V at 30 %% charge' % (pack, m, pw, 60 * use / pw, rb[-1]['runs30'], s[1]))
sag = Pack(S6['pack'], 30, .3, 1.5); a_ = 4 * th['currents']['t200_eff'] * S6['diversity'] * S6['v_bus_loaded'] + hot; sv = sag.solve(a_)[1]
worst = min(r['margin30'] for r in rb if r['pack'] == S6['pack'])
print('RoboBoat bus at the software power limit (%.0f W), aged pack at 30 %% charge: %.1f V' % (a_, sv))
checks = [check('batt-energy', 'pep', f'Two miles at {VD:.0f} m/s inside 80 % depth, share of usable energy left', 'Equivalent circuit over the race load history, high motor resistance', n['left'], 'of usable energy', '>= 0.15', n['left'] / .15 - 1, n['left'] >= .15, 'W5 full-distance run, compare charger Ah'),
 check('batt-energy-worst', 'pep', f'Two miles at {VD:.0f} m/s with 20 % more drag, 10 % capacity loss and 1.5 x battery resistance, share of usable energy left', 'Equivalent circuit over the race load history', w['left'], 'of usable energy', '>= 0', w['left'], w['left'] >= 0, 'W5 full-distance run'),
 check('batt-sag', 'pep', 'Lowest battery voltage in the race stays above the cut-off, cold and aged pack', 'Equivalent circuit over the race load history', wc['vmin'], 'V', '>= 38.4', wc['vmin'] / 38.4 - 1, wc['vmin'] >= 38.4, 'B1 pack load test at 40 A'),
 check('rb-energy', 'roboboat', f"30-minute run on the worst mission, share of usable energy left ({S6['pack']})", 'Mission power over usable energy', worst, 'of usable energy', '>= 0.20', worst / .2 - 1, worst >= .2, 'W6 endurance log'),
 check('rb-sag', 'roboboat', 'Battery voltage at the software power limit stays high enough, aged pack at 30 % charge', 'Equivalent circuit', sv, 'V', '>= 12.8', sv / 12.8 - 1, sv >= 12.8, 'B6 pack load test')]
save('battery', checks=checks, verification=V, pep=rows, rb=rb, wh_1c=E)
p = plt(); fig, ax = p.subplots(1, 2, figsize=(11.5, 4)); a = ax[0]; vs = (8, 9, 10, 11); w_ = .26
for i, pk_ in enumerate(('zeee_12s8', 'hk_12s16')):
    a.plot(vs, [100 * get(pk_, v, 'nominal')['left'] for v in vs], 'o-', color=SER[i], ms=7, mec='white', label=f"{SET['packs'][pk_]['label']}, nominal")
    a.plot(vs, [100 * max(get(pk_, v, 'aged, +20 % drag')['left'], -.5) for v in vs], 'o--', lw=1.5, color=SER[i], ms=7, mec='white', label=f"{SET['packs'][pk_]['label']}, aged, +20 % drag")
refline(a, 0, 'empty at 80 % depth'); a.set(title='PEP: usable energy left after two miles', xlabel='cruise speed, m/s', ylabel='%', xticks=vs, ylim=(-20, 105)); a.legend(fontsize=8, ncol=2, loc='upper center')
a = ax[1]; ms = list(missions); y = np.arange(len(ms))[::-1]; v = [next(r['minutes'] for r in rb if r['pack'] == S6['pack'] and r['mission'] == m) for m in ms]
a.barh(y, v, height=.5, color=SER[0]); a.set_yticks(y, [m.split(':')[0].replace(' throughout', '') for m in ms]); a.grid(axis='y', visible=False)
for yy, x in zip(y, v): a.annotate(f'{x:.0f} min', (x, yy), xytext=(4, 0), textcoords='offset points', va='center', fontsize=8.5)
refline(a, 30, '30 min run', axis='x'); a.set(title=f"RoboBoat: endurance on {SET['packs'][S6['pack']]['label']}", xlabel='minutes'); fig.tight_layout(); fig.savefig(FIGS / 'battery.png')
