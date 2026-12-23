"""Stage 6: RoboBoat thrusters. Bollard data against voltage, loss with boat speed, jet and hull interaction, station keeping,
one thruster out, current and fuse sizing.
Criteria set beforehand: surge thrust at 1.5 m/s at least 2 x drag; hold heading and position in 8 m/s wind on any heading with four thrusters, and
bow to wind with any one failed; controller current <= 70 % of rating; fuse between 1.25 x running and the wire rating."""
from drive import *
from navarch import stationkeeping as sk
from scipy.optimize import linprog

T2 = np.genfromtxt(HERE / 'data/t200_10_20v.csv', delimiter=',', skip_header=2); PR = RB['propulsion']; U5 = BOM['b1_thruster_u5']['specs']; S6 = SET['roboboat']
RHO_F = RHO_FRESH
# ---- a) data: vendor table (U5) and T200 measurements
u5 = {v: (U5[f'thrust_{v}v_kgf']['fwd'] * G, U5[f'thrust_{v}v_kgf']['rev'] * G) for v in (14, 16, 18, 22, 24)}
vv = np.array(sorted(u5)); uf = np.array([u5[v][0] for v in vv]); ur = np.array([u5[v][1] for v in vv])
cu = {v: (U5[f'current_{v}v_a']['fwd'], U5[f'current_{v}v_a']['rev']) for v in (14, 16, 22)}
pw = np.array([v * cu[v][0] for v in cu]); tf = np.array([u5[v][0] for v in cu]); kp = float(np.exp(np.mean(np.log(pw / tf ** 1.5))))           # P = k T^1.5
def t200_max(v):                                                  # (forward, reverse) thrust at full signal, interpolated in voltage
    q = [(n, T2[T2[:, 0] == n][:, 6].max() * G, -T2[T2[:, 0] == n][:, 6].min() * G) for n in np.unique(T2[:, 0])]; q = np.array(q); return np.interp(v, q[:, 0], q[:, 1]), np.interp(v, q[:, 0], q[:, 2])
def t200_power(T, v=14.0):
    d = T2[(T2[:, 0] == v) & (T2[:, 6] > .02)]; o = np.argsort(d[:, 6]); return float(np.interp(T / G, d[o, 6], d[o, 5]))
kt2 = float(np.exp(np.mean(np.log([t200_power(T) / T ** 1.5 for T in (15, 20, 25, 30, 35)]))))
print('power law P = k T^1.5: U5 vendor table %.3f, T200 measured %.3f, ratio %.2f' % (kp, kt2, kp / kt2))
f2 = lambda v: float(np.interp(v, vv, uf) if v >= 14 else uf[0] * (v / 14) ** 1.55); r2 = lambda v: float(np.interp(v, vv, ur) if v >= 14 else ur[0] * (v / 14) ** 1.55)
expn = np.polyfit(np.log(vv), np.log(uf), 1)[0]; q = [t200_max(v)[0] for v in (12, 14, 16, 18)]; ex2 = np.polyfit(np.log([12, 14, 16, 18]), np.log(q), 1)[0]
print('thrust exponent on voltage: U5 %.2f, T200 %.2f' % (expn, ex2))

# ---- b) loss with speed: accelerating duct, exit area = disc area, T = rho A Vj (Vj - V), ideal power = rho A Vj (Vj^2 - V^2) / 2
A = np.pi / 4 * (S6['prop_d_mm'] / 1000) ** 2 * .92
def thrust_at_speed(T0, V):
    """Bracket: constant shaft power (current-limited) and constant rpm (voltage-limited; thrust falls linearly to zero at the run-out speed)."""
    v0 = np.sqrt(T0 / (RHO_F * A)); r = np.roots([1, 0, -V * V, -v0 ** 3]); vj = max(r[np.abs(r.imag) < 1e-9].real)
    return RHO_F * A * vj * (vj - V), T0 * max(1 - V / (S6['runout_ratio'] * v0), 0)
V_ = [verif('Ducted disc at rest', 'closed form T0', thrust_at_speed(30, 0.0)[0], 30.0, .1)]
drag = lambda V: RB['hydro']['surge']['lin'] * V + RB['hydro']['surge']['quad'] * V * abs(V)
vb = S6['v_bus_loaded']; ct = np.cos(np.radians(PR['toe_deg'])); t_ded = S6['interaction_loss']
F0, R0 = f2(vb), r2(vb); derate = S6['vendor_derate']
sp = np.linspace(0, 3, 31); av = np.array([[4 * ct * (1 - t_ded) * derate * x for x in thrust_at_speed(F0, V)] for V in sp]); lowav = av.min(1)
vmax = float(np.interp(0, -(lowav - np.array([drag(v) for v in sp])), sp)); m15 = float(np.interp(1.5, sp, lowav) / drag(1.5)); m2 = float(np.interp(2.0, sp, lowav) / drag(2.0))
print('loaded bus %.1f V: %.1f/%.1f N vendor, x %.2f derate; surge available at 1.5 m/s %.1f N against %.1f N drag; top speed %.2f m/s' % (vb, F0, R0, derate, np.interp(1.5, sp, lowav), drag(1.5), vmax))

# ---- c) station keeping: least-power allocation for wind on every heading, all thrusters and one failed
B = sk.allocation_matrix(PR['half_l'], PR['half_b'], PR['toe_deg']); tf_, tr_ = F0 * derate * (1 - t_ded), R0 * derate * (1 - t_ded)
W = RB['windage']; xw = S6['wind_centre_ahead_m']
def wind_load(u, beta):                                             # force and yaw moment from wind of speed u arriving at angle beta off the bow
    q = .5 * RHO_AIR * u * u * W['cd']; X = -q * W['front_area'] * np.cos(beta) * abs(np.cos(beta)); Y = q * W['side_area'] * np.sin(beta) * abs(np.sin(beta)); return np.array([X, Y, Y * xw + S6['munk_like_moment'] * q * W['side_area'] * RB['hull']['loa'] * np.sin(2 * beta) / 2])
def solve(load, tf_=tf_, tr_=tr_, dead=None):
    """Smallest peak thruster load that balances the wind; returns peak fraction of maximum and the thrusts."""
    n = 4; c = np.r_[np.zeros(n), 1]; Aeq = np.c_[B, np.zeros(3)]; Aub, bub = [], []
    for i in range(n):
        for s, t in ((1, tf_), (-1, tr_)): r = np.zeros(5); r[i] = s / t; r[4] = -1; Aub.append(r); bub.append(0)
    bd = [(None, None) if i != dead else (0, 0) for i in range(n)] + [(0, None)]
    r = linprog(c, A_ub=np.array(Aub), b_ub=bub, A_eq=Aeq, b_eq=-load, bounds=bd); return (r.x[4], r.x[:4]) if r.success else (9.0, np.zeros(4))
be = np.radians(np.arange(0, 361, 10)); peak = {}
for dead in (None, 0, 1, 2, 3): peak[dead] = np.array([solve(wind_load(8.0 * S6['gust_factor'], b), dead=dead)[0] for b in be])
def wind_limit(dead, headings):
    lo, hi = 0, 60
    for _ in range(24):
        m = .5 * (lo + hi); ok_ = all(solve(wind_load(m, b), dead=dead)[0] <= 1 for b in headings); lo, hi = (m, hi) if ok_ else (lo, m)
    return lo
wl = {('all' if d is None else f'one out ({n})'): (wind_limit(d, be), wind_limit(d, [0.0]), wind_limit(d, np.radians([-20, 0, 20]))) for d, n in ((None, ''), (0, 'fwd port'), (2, 'aft port'))}
pk_all, pk_one = float(peak[None].max()), max(float(peak[d][0]) for d in range(4)); pk_one_any = max(float(peak[d].max()) for d in range(4))
auth = {}
for nm, d in (('surge', [1, 0, 0]), ('sway', [0, 1, 0]), ('yaw', [0, 0, 1])):
    a4 = sk.max_force(B, d, tf_, tr_); a3 = []
    for k in range(4):
        Bk = np.delete(B, k, 1); c = np.r_[np.zeros(3), -1]; r = linprog(c, A_eq=np.c_[Bk, -np.array(d, float)], b_eq=np.zeros(3), bounds=[(-tr_, tf_)] * 3 + [(0, None)]); a3.append(r.x[-1] if r.success else 0)
    auth[nm] = (a4, min(a3)); print('authority %-6s four %.1f, worst three %.1f' % (nm, a4, min(a3)))
print('peak thruster fraction in 8 m/s wind plus gusts: all four %.2f any heading; one out %.2f bow to wind, %.2f worst heading; wind limits (any heading, bow on, within 20 deg)' % (pk_all, pk_one, pk_one_any), wl)

# ---- d) jets: straight-line spread at 0.1 x distance beyond the potential core
th = np.radians(PR['toe_deg']); L = 2 * PR['half_l']; lat = L * np.tan(th); half = .04 + .11 * L / np.cos(th); miss = lat * np.cos(th) - half
inner = PR['half_b']; hullgap = RB['hull']['separation'] / 2 - RB['hull']['demihull_beam'] / 2
print('forward jet passes %.2f m from the aft thruster axis, jet half-width there %.2f m' % (lat * np.cos(th), half))

# ---- e) current, controller and fuse
es = BOM['b1_esc_45a']; Imax = {v: cu[v][0] for v in cu}; i_run = float(np.interp(16.8, [14, 16, 22], [cu[v][0] for v in (14, 16, 22)])); i_t200eq = kt2 * F0 ** 1.5 / vb; i_design = max(i_run, i_t200eq)
fuse = next(f for f in (15, 20, 25, 30, 40, 50) if f >= 1.35 * i_design); tot = 4 * i_design
main = next(f for f in (60, 80, 100, 125, 150) if f >= 1.25 * (tot * S6['diversity'] + S6['hotel_w'] / vb))
print('current per thruster at full signal: vendor %.1f A at 16.8 V; if only as efficient as a T200 %.1f A; branch fuse %d A, all four %.0f A, main fuse %d A' % (i_run, i_t200eq, fuse, tot, main))
# hover power table for the battery stage
def power(thr): return float(sum(max(kp, kt2 if S6['assume_t200_efficiency'] else 0) * abs(t) ** 1.5 for t in thr))
hold = {u: max(power(solve(wind_load(u, b))[1] / (1 - t_ded)) for b in be) for u in (2, 4, 6, 8, 10)}; hold_mean = {u: float(np.mean([power(solve(wind_load(u, b))[1] / (1 - t_ded)) for b in be])) for u in hold}
def cruise_power(V):
    need = drag(V) / 4 / ct / (1 - t_ded); lo, hi = need, 200
    for _ in range(40):
        m = .5 * (lo + hi); lo, hi = (lo, m) if min(thrust_at_speed(m, V)) >= need else (m, hi)
    return 4 * max(kp, kt2 if S6['assume_t200_efficiency'] else 0) * hi ** 1.5
cr = {v: cruise_power(v) for v in (.5, 1.0, 1.5, 2.0)}
print('station-keeping power, worst heading W', {k: round(v) for k, v in hold.items()}, 'cruise W', {k: round(v) for k, v in cr.items()})
checks = [
 check('rb-surge', 'roboboat', 'Surge thrust at 1.5 m/s over drag', f"Vendor bollard x {derate}, lower of constant-power and constant-rpm speed loss, toe, {100 * t_ded:.0f} % interaction", m15, '-', '>= 2.0', m15 / 2 - 1, m15 >= 2, 'W1 bollard pull at 14 V, W5 speed run'),
 check('rb-station-8', 'roboboat', 'Holds position and any heading in 8 m/s wind with gusts', 'Least-peak allocation', pk_all, 'fraction of max', '<= 0.7', .7 / pk_all - 1, pk_all <= .7, 'W6 station keeping, spring scale at the wind load'),
 check('rb-one-out-bow', 'roboboat', 'Holds bow to wind in 8 m/s with any one thruster failed', 'Least-peak allocation, three thrusters', pk_one, 'fraction of max', '<= 1.0', 1 / pk_one - 1, pk_one <= 1, 'W6 with one thruster unplugged'),
 check('rb-one-out-any', 'roboboat', 'Holds any heading in 8 m/s with any one thruster failed', 'Least-peak allocation, three thrusters', pk_one_any, 'fraction of max', '<= 1.0', 1 / pk_one_any - 1, pk_one_any <= 1, 'W6 with one thruster unplugged'),
 check('rb-jets', 'roboboat', 'Forward thruster jets miss the aft thrusters', 'Geometry, 0.11 spread', miss, 'm', '>= 0', miss, miss >= 0, 'W5 dye or tuft test'),
 check('rb-esc', 'roboboat', '45 A controller current at full signal, full pack', 'Larger of vendor table and T200 efficiency', i_design / 45, 'of rating', '<= 0.70', .7 / (i_design / 45) - 1, i_design / 45 <= .7, 'B6 clamp meter in a test tank')]
save('thrusters', checks=checks, verification=V_, k_u5=kp, k_t200=kt2, volts=vv, u5_fwd=uf, u5_rev=ur, authority=auth, wind_limits={k: v for k, v in wl.items()}, peak={str(k): v for k, v in peak.items()}, top_speed=vmax, m15=m15, m20=m2,
     currents=dict(vendor=i_run, t200_eff=i_t200eq, fuse=fuse, total=tot, main=main), hold={str(k): v for k, v in hold.items()}, hold_mean={str(k): v for k, v in hold_mean.items()}, cruise={str(k): v for k, v in cr.items()}, thrust=dict(fwd=tf_, rev=tr_))
p = plt(); fig, ax = p.subplots(1, 3, figsize=(12.8, 4)); a = ax[0]
x = np.unique(T2[:, 0]); a.plot(vv, uf, 'o-', color=SER[0], mec='white', ms=7, label='U5 forward, vendor table'); a.plot(vv, ur, 'o--', color=SER[0], mec='white', ms=7, lw=1.5, label='U5 reverse')
a.plot(x, [t200_max(v)[0] for v in x], 'o-', color=SER[1], mec='white', ms=7, label='T200 forward, measured'); a.plot(x, [t200_max(v)[1] for v in x], 'o--', color=SER[1], mec='white', ms=7, lw=1.5, label='T200 reverse')
a.axvspan(12.8, 16.8, color='#e6e6e6', zorder=0); a.annotate('4S range', (12.9, 1), fontsize=8, color=globals()['C']['ink2']); a.set(title='Full-signal bollard thrust', xlabel='volts', ylabel='N', ylim=(0, None)); a.legend(fontsize=7.5)
a = ax[1]; a.fill_between(sp, av[:, 0], av[:, 1], color='#9dc8f7', lw=0, label='available, constant power to constant rpm'); a.plot(sp, lowav, color=SER[0], label='available, used here'); a.plot(sp, [drag(v) for v in sp], color=SER[1], label='hull drag')
a.set(title='Surge thrust against speed, four thrusters', xlabel='boat speed, m/s', ylabel='N', ylim=(0, None)); a.legend(fontsize=7.5)
a = ax[2]
for i, (d, l) in enumerate(((None, 'four thrusters'), (0, 'forward port failed'), (2, 'aft port failed'))): a.plot(np.degrees(be), np.minimum(peak[d], 2), color=SER[i], label=l)
refline(a, 1, 'thruster limit'); a.set(title='Most-loaded thruster, 8 m/s wind plus gusts', xlabel='wind angle off the bow, deg', ylabel='fraction of maximum', ylim=(0, 2.05), xticks=range(0, 361, 90)); a.legend(fontsize=7.5)
fig.tight_layout(); fig.savefig(FIGS / 'roboboat_thrusters.png')
