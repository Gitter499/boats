"""PEP boat studies: calm-water map, chop, turning, stopping and the race, all on the strip model of strip.py/planing.py."""
import numpy as np
from common import G, RHO, assembly, mass_props, no_payload, design, lines
import strip as S
import planing as P
import rudder as RD
import waves as WV
import hydro3d as H
from navarch import savitsky as sv

DEG = np.degrees
LOADING = None                                                        # None = mass, CG from the CAD; or dict(mass=.., cg=(x, y, z)) to freeze a loading
CHOP = (.10, 1.25)                                                    # Hs [m], Tp [s]: fetch-limited sea for U10 = 6 m/s over 1.2 km


class Case:
    """Hull geometry + loading. Keyword overrides: beam, deadrise, lcg, vcg, tcg (+ to starboard), tab=(chord, span, deg), payload=False, mass [kg] at the same CG, extra boat-vector entries."""

    def __init__(self, n=41, payload=True, lcg=None, vcg=None, tcg=None, tab=None, const=S.CONST, geom=None, move=None, mass=None, **vec):
        self.D, self.L = design('pep'), P.set_lines(lines('pep'), **(geom or {}))
        parts = assembly('pep')
        m = mass_props(parts, (lambda q: True) if payload else no_payload, move)
        if LOADING:
            M, c0 = LOADING['mass'], np.array(LOADING['cg'])
            if not payload:                                           # what is left after taking the payload out
                w = mass_props(parts, lambda q: not no_payload(q))
                M, c0 = M - w['mass'], (M * c0 - w['mass'] * w['cg']) / (M - w['mass'])
            m['inertia'], m['mass'], m['cg'] = m['inertia'] * M / m['mass'], M, c0
        F = np.diag([1., -1., 1.])                                    # CAD is x forward, y to port, z up; the dynamic model has y to starboard
        m['cg'], m['inertia'] = F @ m['cg'], F @ m['inertia'] @ F
        for i, x in ((0, lcg), (1, tcg), (2, vcg)):
            if x is not None: m['cg'][i] = x
        if mass: m['inertia'], m['mass'] = m['inertia'] * mass / m['mass'], mass          # extra weight spread like the rest, same CG
        self.mp = m
        t = self.D['structure'].get('trim_tab')
        if tab is None and t and t.get('angle_deg'): tab = t['chord_mm'] / 1e3, 2 * t['span_mm'] / 1e3, t['angle_deg']
        if tab: vec.update(P.tab_vector(*tab))
        self.B = P.pep_boat(self.L, self.D, m, const, n, **vec)
        self.rho = RHO['pep']

    def savitsky(self, u):
        b = self.B.b
        arm = b[P.B_ZP] * np.cos(b[P.B_EPS]) + b[P.B_XP] * np.sin(b[P.B_EPS])
        return sv.equilibrium(sv.PlaningHull(mass=self.mp['mass'], beam=self.L.BC, deadrise=DEG(self.L.BETA), lcg=self.mp['cg'][0], vcg=self.mp['cg'][2],
                                             shaft_angle=self.D['propulsion']['shaft_angle_deg'], shaft_arm=arm), u)

    def calm(self, speeds=np.arange(6, 12.1, 1.0)):
        """Rows: speed, trim, drag, growth rate, porpoising frequency, wetted keel, Savitsky trim, Savitsky drag, empirical trim margin."""
        out = []
        for u in speeds:
            e = self.B.equilibrium(u)
            g = self.B.growth(e, u)
            i = np.argmax(g.real)
            s = self.savitsky(u)
            out.append((u, e['trim'], e['drag'], g[i].real, abs(g[i].imag) / 2 / np.pi, e['lk'],
                        *((s['tau'], s['drag'], s['porpoising_limit'] - s['tau']) if s else (np.nan,) * 3)))
        return np.array(out)

    def gm(self, n=31):
        b = H.Body([H.pep_hull(self.L, n)])
        cg = self.mp['cg'] * [1, 0, 1]
        v = self.mp['mass'] / self.rho
        t = b.trim_eq(0, v, cg, 1.0)
        return b.levers(1, t, v, cg)[0] / np.sin(np.radians(1)), t, b.levers(0, t, v, cg)[2]

    def roll_stiffness(self, u, phi=2.0):
        """-dK/dphi [N m/rad] with the boat held on course: strip model and Lewandowski (1998), both including rudder and shaft."""
        B, e = self.B, self.B.equilibrium(u)
        b, rho = B.b, self.rho
        K = []
        g = b[P.B_G:P.B_G + 11].copy()
        q = [-RD.forces(u, .01 * u, 0.0, e['drag'], rho, b[P.B_DP], b[P.B_SLIP], g)[1] / .01, .5 * rho * u * u * b[P.B_AS] * b[P.B_CLS]]            # N per rad of drift
        for f in (phi, -phi):
            s = B.start(e, u)
            s[3] = np.radians(f)
            R = S._rot(s[3], s[4], 0.0)
            s[6:9] = R.T @ np.array([u, 0, 0])
            F, A = np.zeros(6), np.zeros((6, 6))
            S.hull_forces(s, 0.0, B.tab, rho, B.h.beam, B.c, P.NOWAVE, F, A)
            be = np.arctan2(s[7], s[6])
            K.append((F[3], (q[0] * b[P.B_ZR] + q[1] * b[P.B_ZS]) * be))
        K = np.array(K)
        d = (K[0] - K[1]) / (2 * np.radians(phi))
        lw = P.lewandowski(self.L.BC, DEG(self.L.BETA), e['trim'], e['lk'], u, self.mp['cg'][2], rho,
                           appendages=[(q[0], 0, b[P.B_ZR], 0), (q[1], 0, b[P.B_ZS], 0)])
        torque = b[P.B_KQ] * e['drag'] / np.cos(np.radians(e['trim']) + b[P.B_EPS])
        return dict(strip=-(d[0] + d[1]), strip_hull=-d[0], lewandowski=-sum(lw), appendages=lw[2], torque=torque, trim=e['trim'])

    def waves(self, u, hs=CHOP[0], tp=CHOP[1], T=40.0, seed=1, n=24, dt=.001, heading=180.0, free=False, skip=4.0):
        """Irregular waves. Accelerations are what a hull-fixed accelerometer reads minus 1 g, positive up."""
        e = self.B.equilibrium(u)
        s = self.B.start(e, u)
        W = WV.train(hs, tp, heading, n, seed)
        lg, _, _ = self.B.run(s, T, P.ctl(u, 0.0, None, None, yaw_rate=.6, ff=s[12]), W=W, dt=dt, every=2, lock=P.FREE if free else P.VERT)
        q = lg[(lg[:, 0] > skip) & np.isfinite(lg[:, 0])]
        th = DEG(q[:, 5])
        az = -(q[:, 17] - q[:, 11] * q[:, 7] + q[:, 10] * q[:, 8])
        ab = az + q[:, 19] * (self.B.tab[-1, 0] - .1)
        w = 2 * np.pi / tp
        Te = 2 * np.pi / abs(w - w * w / G * u * np.cos(np.radians(heading)))
        dur = q[-1, 0] - q[0, 0]
        return dict(done=bool(dur > .95 * (T - skip) and np.abs(q[:, 4]).max() < 1.4), trim=e['trim'], drag=e['drag'], thrust=q[:, 23].mean(), speed=q[:, 7].mean(), pitch_rms=th.std(), roll_rms=DEG(q[:, 4].std()), pitch_max=th.max(), pitch_min=th.min(),
                    acg_rms=az.std() / G, acg_tenth=top(az, dur, Te), acg_max=az.max() / G, bow_tenth=top(ab, dur, Te), bow_max=ab.max() / G,
                    out_of_water=(q[:, 21] < .02).mean(), deck=q[:, 22].max(), roll_max=DEG(np.abs(q[:, 4]).max()), held25=held(q[:, 0], q[:, 4], 25.), encounter_hz=1 / Te, log=q, az=az, ab=ab)

    def turn(self, u, rudder, T=12.0, phi0=0.0, W=P.NOWAVE, thrust=None):
        """Rudder step from straight running, speed held if thrust allows. Steady values are the mean of the last 3 s."""
        e = self.B.equilibrium(u)
        s = self.B.start(e, u)
        s[3] = phi0
        lg, _, _ = self.B.run(s, T, P.ctl(u, rudder=np.radians(rudder), ff=s[12], thrust=thrust), W=W, lock=P.FREE)
        ok = np.isfinite(lg[-1, 0]) and lg[-1, 0] > T - .1 and np.abs(lg[:, 4]).max() < 1.4
        q = lg[lg[:, 0] > T - 3] if ok else lg[-2:]
        V, r = np.hypot(q[:, 7], q[:, 8]).mean(), q[:, 12].mean()
        return dict(capsize=not ok, roll_peak=DEG(np.abs(lg[:, 4]).max()), speed=V, radius=V / abs(r) if r else np.inf, roll=DEG(q[:, 4].mean()), roll_sd=DEG(q[:, 4].std()),
                    trim=DEG(q[:, 5].mean()), drift=DEG(np.arctan2(q[:, 8], q[:, 7])).mean(), thrust=q[:, 23].mean(), lateral_g=V * abs(r) / G, log=lg)


def held(t, roll, lim):
    """Longest time [s] that the roll angle stays beyond lim [deg] on one side."""
    best, start = 0.0, None
    for x, r in zip(t, DEG(roll)):
        if abs(r) > lim: start = x if start is None else start
        else: start = None
        if start is not None: best = max(best, x - start)
    return float(best)


def top(a, dur, Te):
    """Mean of the highest tenth of the peaks, one peak per wave encounter."""
    i = np.where((a[:-1] <= 0) & (a[1:] > 0))[0]
    pk = np.sort([a[p:q].max() for p, q in zip(i[:-1], i[1:])])[::-1]
    n = max(1, int(.1 * dur / Te))
    return float(np.mean(pk[:n]) / G) if len(pk) else 0.0


def half_lap(C, v_turn, rudder, sign=-1, u0=10.0, lead=None, run_in=None, W=P.NOWAVE, ramp=None):
    """One end of the course on the 6-DOF model: straight at u0, slow to v_turn, 180 deg turn at fixed rudder, accelerate, back over the start line.
    sign = -1 turns to port as the race software does. run_in: distance before the mark where the clock starts, half a leg by default, so seven of
    these plus the first and last half legs make the race. lead = distance before the mark at which the throttle comes back.
    Returns the time from that line to the same line on the way back, and what the boat did."""
    B = C.B
    run_in = run_in or C.D['race']['mark_spacing_m'] / 2
    keep = B.b[P.B_DRATE]
    if ramp: B.b[P.B_DRATE] = ramp
    e = B.equilibrium(u0)
    s, t, logs = B.start(e, u0), 0.0, []
    lead = lead if lead is not None else max(0.0, 2.2 * (u0 - v_turn))
    ff = s[12]
    s[0] = -run_in
    target = sign * np.pi
    phase, dt, t0, t1 = 0, .1, None, None
    fv = B.equilibrium(v_turn)['drag'] if v_turn < u0 else ff
    while t < 120:
        if phase == 0 and s[0] >= -lead: phase = 1
        if phase == 1 and s[0] >= 0: phase, t0 = 2, t
        if phase == 2 and sign * s[5] > np.pi - max(.35, abs(s[11]) * .45): phase, t1 = 3, t
        c = {0: P.ctl(u0, 0.0, yaw_rate=.6, ff=ff), 1: P.ctl(v_turn, 0.0, yaw_rate=.6, ff=fv), 2: P.ctl(v_turn, rudder=sign * np.radians(rudder), ff=fv),
             3: P.ctl(u0, target, yaw_rate=.6, ff=ff)}[phase]
        lg, s, _ = B.run(s, dt, c, W=W, lock=P.FREE, every=10, t0=t)
        t += dt
        logs.append(lg)
        if not np.isfinite(s[2]) or abs(s[3]) > 1.6 or (len(lg) and not np.isfinite(lg[-1, 0])):
            B.b[P.B_DRATE] = keep
            return dict(ok=False, time=np.nan, roll=DEG(np.nanmax(np.abs(np.concatenate(logs)[:, 4]))), log=np.concatenate(logs))
        if phase == 3 and s[0] <= -run_in: break
    B.b[P.B_DRATE] = keep
    q = np.concatenate(logs)
    tt = t - (-run_in - s[0]) / abs(s[6]) if phase == 3 and s[0] <= -run_in else np.nan
    E = np.trapezoid(np.maximum(q[:, 23], 0) * q[:, 7], q[:, 0])
    V = np.hypot(q[:, 7], q[:, 8])
    k = (q[:, 0] > t0) & (q[:, 0] < (t1 or t)) & (np.abs(q[:, 6]) > np.pi / 4) & (np.abs(q[:, 6]) < 3 * np.pi / 4)      # middle half of the turn
    return dict(ok=bool(np.isfinite(tt)), time=tt, energy=E, roll=DEG(np.abs(q[:, 4]).max()), width=np.ptp(q[:, 2]), lateral_g=(V * np.abs(q[:, 12])).max() / G, radius=(V[k] / np.abs(q[k, 12])).mean(),
                speed_turn=V[k].mean(), deck=q[:, 22].max(), held25=held(q[:, 0], q[:, 4], 25.), held35=held(q[:, 0], q[:, 4], 35.), trim_min=DEG(q[:, 5].min()), speed_min=q[:, 7].min(), log=q)


def chop_throttle(C, u=10.0, T=6.0, W=P.NOWAVE, rudder=0.0, brake=0.0):
    """Throttle to zero (or reverse, `brake` [N]) from speed u, optionally with rudder: does the bow or deck edge go under?"""
    e = C.B.equilibrium(u)
    s = C.B.start(e, u)
    lg, _, _ = C.B.run(s, T, P.ctl(u, rudder=np.radians(rudder), thrust=-brake), W=W, lock=P.FREE)
    ok = np.isfinite(lg[-1, 0])
    v = lg[:, 7]
    i = np.argmax(v < .5 * u) if (v < .5 * u).any() else -1
    return dict(ok=ok, trim_min=DEG(np.nanmin(lg[:, 5])), deck=np.nanmax(lg[:, 22]), roll=DEG(np.nanmax(np.abs(lg[:, 4]))), decel=-np.nanmin(lg[:, 15]) / G,
                half_time=lg[i, 0], half_dist=lg[i, 1], log=lg)
