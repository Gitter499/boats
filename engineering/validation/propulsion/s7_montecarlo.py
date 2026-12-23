"""Stage 7: probability of reaching 10 m/s and of finishing, with drag, propeller, motor, battery and weather uncertainty.
Criterion set beforehand: at least 90 % of builds reach the design speed and at least 95 % finish without passing the thermal or energy limits."""
from drive import *
from thermal import Net, TH
from navarch import race
CH = SET['choice']; rec = CH['prop']; mot, esc = MOTORS[CH['motor']], CH['esc']; DR = drag_table(); VD = PEP['race']['v_cruise']; N = SET['mc']['n']; rng = np.random.default_rng(1)
tri = lambda lo, mo, hi: rng.triangular(lo, mo, hi, N); nrm = lambda m, s: rng.normal(m, s, N)
X = dict(drag=np.clip(nrm(1, .10), .7, 1.35), kq=np.clip(nrm(1.02, .03), .95, 1.15), pitch=np.clip(nrm(1, .02), .94, 1.06), kv=nrm(1, .025), r=tri(mot['r_ll']['lo'], mot['r_ll']['nom'], mot['r_ll']['hi']), r_pack=tri(.8, 1.1, 2.0),
         cap=tri(.82, .95, 1.0), soc=tri(.93, .99, 1.0), temp=rng.uniform(12, 38, N), g_cool=np.exp(nrm(0, .25)), esc=tri(.8, 1.1, 1.8), mass=nrm(1, .03), wind_drag=np.abs(nrm(0, 2.0)))
def mc(vd, n):
    """Race every build at cruise speed vd. Columns: top speed, time, depth, winding, controller, battery, lowest bus, dead."""
    res = []
    for k in range(n):
        x = {a: b[k] for a, b in X.items()}; m = {**mot, 'kv': mot['kv'] * x['kv']}
        P = Prop(rec['d_mm'] / 1000, rec['p_d'], rec['ear'], rec['z'], x['kq'], x['pitch']); d = lambda v: DR(v) * x['drag'] * (.6 + .4 * x['mass']) + x['wind_drag'] * (v / 10)
        pk0 = Pack(CH['pack'], x['temp'] + 5, .6, x['r_pack'], x['cap'])
        def ok(v, f=1.0, soc=.6):
            pk0.soc = soc; o = operating_point(v, P, m, esc, pk0, tw=95, r=x['r'], drag=lambda _: f * d(v)); return o is not None and o['duty'] <= .95 and o['im'] <= CH['i_motor_max'] and o['ibat'] <= CH['i_battery_max']
        lo, hi = 5.0, 15.0
        if min(ok(v) for v in (3.5, 4, 4.5, 5)) is False: vtop = 4.0
        else:
            for _ in range(12): mid = .5 * (lo + hi); lo, hi = (mid, hi) if ok(mid) else (lo, mid)
            vtop = lo
        vc = min(vd, vtop - .1)
        # race: time from cruise speed with turns, load as a mean straight-line load plus turn load; two-block history is enough for heat and energy
        t, log = race.race_time(max(vc, 3), min(PEP['race']['v_turn'], max(vc, 3)), PEP['race']['turn_radius'], lambda v: 1.35 * d(max(v, 3.0)), d, PEP['mass_kg']['all_up'] * x['mass'], PEP['race']['mark_spacing_m'], dt=.05)
        _, v, f = window_means(log, t, 3.0)
        nt = Net(m, CH['cooling'], esc, r=x['r'], amb=x['temp'], sun=rng.uniform(0, 1000)); nt.g = {a: b * (x['g_cool'] if a in ('mw', 'ws', 'sm', 'ka', 'sa', 'sk') else 1) for a, b in nt.g.items()}
        pk = Pack(CH['pack'], nt.T['air'], x['soc'], x['r_pack'], x['cap']); vmin, cache, Tw, Te, dead = 99, {}, 0, 0, False
        for vi, fi in zip(v, f):
            key = (round(vi, 1), round(fi / 3))
            if key not in cache: cache[key] = load_point(vi, fi, P)
            q, n = cache[key]; s = motor_state(m, q, n, nt.T['winding'], x['r']); pe = x['esc'] * esc_loss(esc, s['iq'], pk.voc()); z = pk.solve(s['p_in'] + pe + SET['hotel_w'])
            if z is None or pk.soc < .05: dead = True; break
            pb = pk.step(z[0], 3.0, .25, nt.T['air'])
            for _ in range(3): nt.step(1.0, s['pcu'], s['pfe'], pe, pb)
            vmin = min(vmin, z[1]); Tw, Te = max(Tw, nt.T['winding']), max(Te, nt.T['esc'])
        res.append((vtop, t, 1 - pk.soc, Tw, Te, pk.t, vmin, dead))
    return np.array(res, float)


lim = TH['limits']
def finished(R): return (R[:, 7] == 0) & (R[:, 2] <= .9) & (R[:, 3] <= lim['winding_c']) & (R[:, 4] <= lim['esc_c']) & (R[:, 5] <= lim['battery_c']) & (R[:, 6] >= 36)
R = mc(VD, N); print('share outside each limit: energy %.3f, winding %.3f, controller %.3f, battery heat %.3f, bus %.3f' % tuple(x.mean() for x in ((R[:, 2] > .9) | (R[:, 7] > 0), R[:, 3] > lim['winding_c'], R[:, 4] > lim['esc_c'], R[:, 5] > lim['battery_c'], R[:, 6] < 36)))
slow = {}
for v_ in (9.5, 9.0):
    n_ = N * 2 // 5; q_ = finished(mc(v_, n_)); slow[v_] = float(q_.mean()); print('cruise %.1f m/s: P(finish) %.3f of %d builds' % (v_, q_.mean(), n_))
reach = R[:, 0] >= VD; fin = finished(R); fin20 = fin & (R[:, 3] <= TH['limits']['winding_c'] - 20)
def wil(p, n, z=1.96): c = (p + z * z / 2 / n) / (1 + z * z / n); h = z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return c - h, c + h
a, b, c = reach.mean(), fin.mean(), fin20.mean()
print('P(reach %.0f m/s) %.3f %s  P(finish) %.3f %s  P(finish with 20 K winding margin) %.3f' % (VD, a, np.round(wil(a, N), 3), b, np.round(wil(b, N), 3), c)); print('top speed 5/50/95 %%: %s; race min %s; depth %s; winding %s; controller %s' % tuple(np.percentile(R[:, j], (5, 50, 95)).round(2) for j in (0, 1, 2, 3, 4)))
from scipy.stats import spearmanr
sens = {n: [float(spearmanr(X[n], R[:, j])[0]) for j in (0, 3, 2)] for n in X}
print('rank correlation with top speed, winding temperature, depth:', {k: np.round(v, 2).tolist() for k, v in sens.items()})
conv = [float(reach[:k].mean()) for k in np.linspace(N / 8, N, 8).astype(int)]
checks = [check('mc-speed', 'pep', f'Share of random builds that reach {VD:.0f} m/s at 60 % charge', f'Monte Carlo, {N} builds', a, 'of builds', '>= 0.90', a / .9 - 1, a >= .9, 'W3 speed run'),
          check('mc-finish', 'pep', f'Share of random builds that finish two miles at {VD:.0f} m/s inside the temperature, voltage and 90 % discharge limits', f'Monte Carlo, {N} builds', b, 'of builds', '>= 0.95', b / .95 - 1, b >= .95, 'W5 full-distance run')]
save('montecarlo', slower=slow, checks=checks, n=N, reach=a, reach_ci=wil(a, N), finish=b, finish_ci=wil(b, N), finish20=c, pct={k: np.percentile(R[:, j], (5, 50, 95)) for j, k in enumerate(('vtop', 'time_s', 'depth', 'winding', 'esc', 'battery', 'vmin'))}, sens=sens, conv=conv)
p = plt(); fig, ax = p.subplots(1, 3, figsize=(12.5, 3.8)); q = ax[0]; q.hist(R[:, 0], 30, color=SER[0], edgecolor='white', lw=1); refline(q, VD, f'{VD:.0f} m/s', axis='x'); q.set(title=f'Top speed, {N} builds', xlabel='m/s', ylabel='builds')
q = ax[1]; q.hist(R[:, 3], 30, color=SER[0], edgecolor='white', lw=1); refline(q, TH['limits']['winding_c'] - 20, 'limit less 20 K', axis='x'); q.set(title='Peak winding temperature in the race', xlabel='C', ylabel='builds')
q = ax[2]; ks = sorted(sens, key=lambda k: -abs(sens[k][1]))[:7]; y = np.arange(len(ks))[::-1]; NM = dict(drag='hull drag', kq='propeller torque', pitch='propeller pitch', kv='motor KV', r='winding resistance', r_pack='battery resistance', cap='battery capacity', soc='starting charge', temp='air temperature', g_cool='cooling conductance', esc='controller loss', mass='boat mass', wind_drag='wind')
q.barh(y + .19, [sens[k][1] for k in ks], .34, color=SER[1], label='winding temperature'); q.barh(y - .19, [sens[k][0] for k in ks], .34, color=SER[0], label='top speed'); q.set_yticks(y, [NM[k] for k in ks]); q.axvline(0, color=globals()['C']['ink2'], lw=1); q.grid(axis='y', visible=False); q.set(title='Rank correlation with each input', xlim=(-1, 1)); q.legend(fontsize=8, ncol=2, loc='upper center', bbox_to_anchor=(.5, -.1), frameon=False)
fig.tight_layout(); fig.savefig(FIGS / 'montecarlo.png')
