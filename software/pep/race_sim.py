#!/usr/bin/env python3
"""PEP races in ArduRover SITL: full race, qualifying run, Monte Carlo, fault injection.

    python -m pep.race_sim race            both parameter sets, 8 m/s wind, 0.4 m/s cross current
    python -m pep.race_sim mc --n 20       random wind, current, GNSS error and hull coefficients
    python -m pep.race_sim faults          every fault, measured time to contactor open and stopping distance
    python -m pep.race_sim qualify
    python -m pep.race_sim all             everything above, then results/README.md; run it after any change to pep/design.yaml
    python -m pep.race_sim report          only rewrite README.md from the stored results

Turning limits, written to the configuration first so the boat gets what was simulated:
    python -m pep.race_sim all --radius 15 --v-turn 6.2 --rudder10 19.5      m, m/s, largest rudder angle at 10 m/s in degrees

Truth comes from the physics, never from the autopilot's own estimate. Results go to pep/results/.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, random, re, shutil, signal, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ardupilot.json_bridge import REPO, PepBoat            # noqa: E402
from ardupilot.sitl import HERE as AP, Env, Sitl, mav, read_params   # noqa: E402
from pep.analyze import course_frame, course_metrics       # noqa: E402
from pep.mission import REARTH, from_config, ne            # noqa: E402

hypot = math.hypot
OUT = Path(__file__).resolve().parent / 'results'
SCRIPTS = ('pep_supervisor.lua', 'pep_race.lua', 'vesc_uart.lua')
PARAMS = {'safe': ['pep.param'], 'fast': ['pep.param', 'pep_fast.param'], 'qualify': ['pep.param']}
MODE = {'safe': 'AUTO', 'fast': 'GUIDED', 'qualify': 'AUTO'}
COL = dict(t=0, x=1, y=2, psi=3, u=4, v=5, r=6, rud=7, thr=8, kill=9, amps=10, volts=11, wh=12, contactor=13)


class Gnss:
    """Position error the receiver would show: slow wander (multipath, atmosphere) plus faster jitter. Metres, 1 sigma per axis."""
    def __init__(self, sigma=0.6, tau=60.0, jitter=0.15, seed=1):
        self.s, self.tau, self.j, self.r = sigma, tau, jitter, random.Random(seed)
        self.w = [self.r.gauss(0, sigma), self.r.gauss(0, sigma)]; self.offset, self.drift, self.t = [0.0, 0.0], 0.0, None

    def tick(self, s):
        if self.t is not None and s.t - self.t < 0.25: return
        a = math.exp(-(s.t - (self.t or s.t)) / self.tau); self.t = s.t
        self.offset[0] += self.drift * .25
        for i, name in enumerate('XY'):
            self.w[i] = a * self.w[i] + math.sqrt(1 - a * a) * self.r.gauss(0, self.s)
            m = self.w[i] + self.r.gauss(0, self.j) + self.offset[i]
            k = 1 if i == 0 else math.cos(math.radians(s.home[0]))
            s.set_fast(f'SIM_GPS1_GLTCH_{name}', m / REARTH / k)


def run(profile='safe', env=None, gnss=None, fault=None, overrides=None, speedup=40, instance=0, timeout=900, course=None, keep=False, legs=0):
    """One launch. fault: (name, function(sim, gnss), when) with when(sim, course) -> bool. Returns (metrics, track, sim events)."""
    env, gnss = env or Env(), gnss or Gnss()
    c = course or from_config(profile)
    if legs: c.n_legs = legs
    la, lo, h = c.start_pose()
    with Sitl('pep', PARAMS[profile], env, home=(la, lo), heading=h, speedup=speedup, instance=instance, scripts=SCRIPTS,
              overrides=overrides, rc=[1500, 1500, 1500, 1500, 1000, 1500, 1000, 1000]) as s:
        s.boat.t_fault, s.course = None, c
        base = s.pump
        def pump(wall=0.002):
            base(wall)
            if s.m.target_system and s.t > 15: gnss.tick(s)
        s.pump = pump
        s.boat.held, s.boat.contactor = True, False; s.stick(ch3=1500); s.connect()
        s.upload(c.items()); s.upload(c.fence(), mav.MAV_MISSION_TYPE_FENCE)
        s.wait_ready()
        s.param('PKS_LAPS', c.n_legs / 2)
        s.stick(ch5=2000)                                     # the operator's own switches, not MAVLink commands
        assert s.run_until(s.armed, 5), 'did not arm: ' + str(s.events[-4:])
        assert s.run_until(lambda: s.boat.contactor, 5), 'contactor did not close'
        s.run(2)                                              # ESC boots
        s.stick(ch6=2000)
        assert s.run_until(lambda: s.mode_now() == MODE[profile], 5), 'mode refused'
        s.boat.held = False; t0 = s.t; res = dict(profile=profile, armed=True)
        L = c.length
        n0, e0 = ne(c.a, (la, lo))
        s.half = 0
        def progress():
            q = s.along = course_frame(c, s.boat.x + n0, s.boat.y + e0)[0] / L
            if (s.half % 2 == 0 and q >= 1) or (s.half % 2 == 1 and q <= 0): s.half += 1
        def ended():
            progress()
            if fault and s.boat.t_fault is None and fault[2](s, c, t0):
                s.boat.t_fault, s.boat.p_fault = s.t, (s.boat.x, s.boat.y); fault[1](s, gnss)
                s.boat.t_stop = s.t
            if s.boat.t_fault is not None:
                if hypot(s.boat.u, s.boat.v) > 1.0 + env.current: s.boat.t_stop = s.t
                return s.t - s.boat.t_fault > 150 or (s.boat.t_stop and s.t - s.boat.t_stop > 8)
            return s.said('KILL', t0) or s.said('Mission Complete', t0) or s.said('PRC: finished', t0)
        s.run_until(ended, timeout); s.run(3)
        T = np.array(s.track); T = T[T[:, 0] >= t0]
        ev = [e for e in s.events if e[0] >= t0 - 4]
        al, off, v = truth(c, s.home, T); kill = next((e[2] for e in ev if e[2].startswith('KILL')), None)
        res.update(course_metrics(c, T[:, 0] - t0, al, off, v), energy_wh=round(s.boat.energy_wh, 1), battery_min_v=round(float(T[:, COL['volts']].min()), 1),
                   kill=kill, mode_end=s.mode_now())
        if s.boat.t_fault is not None: res.update(fault_metrics(T, s, fault[0], ev))
    log = s.dataflash()                                       # after SITL has closed it
    if keep and log: shutil.copy(log, keep)
    shutil.rmtree(s.dir, ignore_errors=True)
    return res, T, ev, c


def truth(c, home, T):
    """SITL track rows (NED from home) -> s, o, v in the course frame."""
    n0, e0 = ne(c.a, home); s, o = course_frame(c, T[:, COL['x']] + n0, T[:, COL['y']] + e0)
    return s, o, np.hypot(T[:, COL['u']], T[:, COL['v']])


def _mid(s, c, t0): return s.half == 1 and .4 < s.along < .6 and s.t - t0 > 10       # middle of the second straight, full speed
def _turn(s, c, t0): return s.half == 1 and s.along > 1 + 5 / c.length               # inside the first turn
def _go(s, c, t0): return s.t > t0                                                  # throttle-up
def _sim(name, v): return lambda s, g: s.set_fast(name, v)
def _step(n, e): return lambda s, g: (g.offset.__setitem__(0, n), g.offset.__setitem__(1, e))
def _drift(s, g): g.drift = .5                                                      # m/s
def _phys(**kw):
    def f(s, g):
        for k, v in kw.items(): s.boat.k[k] = v
    return f
def _jam(s, g): s.boat.jam = s.bridge.pwm[0] = 2000
def _flat(s, g): s.boat.used_ah = .93 * s.boat.cap
def _freeze(s, g): s.p.send_signal(signal.SIGSTOP); s.bridge.hung = True
def _script(s, g): s.m.mav.command_int_send(1, 1, 0, mav.MAV_CMD_SCRIPTING, 0, 0, mav.SCRIPTING_CMD_STOP, 0, 0, 0, 0, 0, 0)

YAW60 = dict(CUST_ROT_ENABLE=1, CUST_ROT1_YAW=60)
# name: (inject, when, what must happen, extra parameters)
FAULTS = {
    'GPS lost, mid straight': (_sim('SIM_GPS1_ENABLE', 0), _mid, 'kill', {}),
    'GPS lost, in a turn': (_sim('SIM_GPS1_ENABLE', 0), _turn, 'kill', {}),
    'GPS denied by RC switch (judge demo)': (lambda s, g: s.stick(ch7=2000), _mid, 'kill', {}),
    'GPS position jumps 50 m': (_step(35, 35), _mid, 'kill', {}),
    'GPS position jumps 12 m': (_step(12, 0), _mid, 'kill', {}),
    'GPS drifts 0.5 m/s sideways': (_drift, _mid, 'kill', {}),
    'GPS jamming': (_sim('SIM_GPS1_JAM', 1), _mid, 'kill', {}),
    'GPS drops to 5 satellites': (_sim('SIM_GPS1_NUMSATS', 5), _mid, 'kill', {}),
    'compass turns 60 deg, mid straight': (_sim('COMPASS_ORIENT', 101), _mid, 'kill', YAW60),
    'compass 60 deg off from power-up': (lambda s, g: None, _go, 'kill', {**YAW60, 'COMPASS_ORIENT': 101}),
    'supervisor script stopped': (_script, _mid, 'kill', {}),
    'rudder jams hard over': (_jam, _mid, 'kill', {}),
    'propeller lost or fouled': (_phys(thrust=0.02), _mid, 'kill', {}),
    'battery nearly flat': (_flat, _mid, 'limp', {}),
    'autopilot freezes, repeats its last pulses': (_freeze, _mid, 'kill', {}),
    'STOP on the kill link, or red button': (lambda s, g: setattr(s.boat, 't_cut', s.t), _mid, 'kill', {}),
    'kill link silent': (lambda s, g: setattr(s.boat, 't_cut', s.t + s.boat.LINK_TIMEOUT), _mid, 'kill', {}),
    'cooling water blocked': (lambda s, g: s.boat.__dict__.update(cooling=.15, t_motor=80), _mid, 'limp', {}),
    'RC transmitter off': (lambda s, g: s.radio_loss(), _mid, 'stop', {}),
    'pilot flips to MANUAL, sticks centred': (lambda s, g: s.stick(ch6=1000), _mid, 'stop', {}),
    'pilot disarms': (lambda s, g: s.stick(ch5=1000), _mid, 'kill', {}),
}


def fault_metrics(T, s, name, ev):
    tf = s.boat.t_fault; A = T[T[:, 0] >= tf]
    v = np.hypot(A[:, COL['u']], A[:, COL['v']]); op = np.nonzero(A[:, COL['contactor']] < .5)[0]
    r = dict(fault=name, v_at_fault=round(float(v[0]), 1), t_open_s=None)
    path = np.r_[0, np.cumsum(np.hypot(np.diff(A[:, 1]), np.diff(A[:, 2])))]
    if len(op):
        r['t_open_s'] = round(float(A[op[0], 0] - tf), 2); r['dist_to_open_m'] = round(float(path[op[0]]), 1)
    fast = np.nonzero(v > 1.0 + s.boat.env.current)[0]                    # last moment above walking pace: slower than that is drift
    st = [fast[-1] + 1] if len(fast) and fast[-1] + 1 < len(v) else [0] if not len(fast) else []
    if len(st): r.update(t_stop_s=round(float(A[st[0], 0] - tf), 1), stop_dist_m=round(float(path[st[0]]), 1))
    o = truth(s.course, s.home, A)[1]
    r.update(v_end=round(float(v[-30:].mean()), 1), off_lane_max_m=round(float((np.abs(o) - s.course.radius).max()), 1), messages=[e[2] for e in ev if e[0] >= tf][:6])
    return r


def plot_runs(path, runs):
    """runs: [(label, course, t, s, o, v, amps, metrics)] -> one PNG: track of each run, then speed and battery current against time."""
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ink, grid, col, n = '#22303c', '#d9dee3', ['#2a6f97', '#c8553d', '#4f7f3f'], len(runs)
    fig, ax = plt.subplots(n + 2, 1, figsize=(12, 2.1 * n + 5.2), gridspec_kw=dict(height_ratios=[1.1] * n + [1.4, 1.1]))
    for k, (lab, c, t, s, o, v, amps, m) in enumerate(runs):
        a, P = ax[k], c.path(); L, R = c.length, c.radius
        a.plot([0, L], [0, 0], 'o', color='#e08a00', ms=6, label='marks')
        for y in (R, -R): a.plot([0, L], [y, y], color=ink, lw=.8, ls=(0, (4, 4)), label='lane' if y > 0 else None)
        a.plot(s, -o, color=col[k], lw=1.1, label='track')
        a.set_xlim(-.16 * L, 1.16 * L); a.set_ylim(-3 * R, 3 * R); a.set_ylabel('across [m]')
        tm = '%d:%04.1f' % divmod(m['time_s'], 60) if m['time_s'] else 'not finished'
        a.set_title(f"{lab}: {tm}, cross-track rms {m.get('xt_rms_m')} m, max {m.get('xt_max_m')} m, {m['energy_wh']} Wh", loc='left', fontsize=10, color=ink)
        ax[-2].plot(t, v, color=col[k], lw=1.1, label=lab); ax[-1].plot(t, amps, color=col[k], lw=1.1, label=lab)
    ax[0].legend(frameon=False, fontsize=8, loc='upper center', ncol=3); ax[n - 1].set_xlabel('along the mark line [m]  (vertical scale stretched)')
    ax[-2].set_ylabel('speed over ground [m/s]'); ax[-1].set_ylabel('battery current [A]'); ax[-1].set_xlabel('time [s]')
    if n > 1: ax[-2].legend(frameon=False, fontsize=9, loc='lower right', ncol=n)
    for a in ax:
        a.grid(color=grid, lw=.6); a.set_axisbelow(True)
        for q in ('top', 'right'): a.spines[q].set_visible(False)
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


RACE_ENV = dict(wind=8.0, wind_dir=20.0, current=0.4, current_dir=180.0, chop=0.6, seed=7)     # beam wind and beam current on an E-W course


NAMES = {'safe': 'Conservative set, AUTO', 'fast': 'Fast set, pep_race.lua', 'qualify': 'Qualifying run'}


def _mmss(t): return '-' if t is None else '%d:%04.1f' % divmod(t, 60)


def cmd_race(a):
    runs, res = [], {}
    for p in ('safe', 'fast'):
        m, T, ev, c = run(p, Env(**RACE_ENV), speedup=a.speedup)
        runs.append((NAMES[p], c, T[:, 0] - T[0, 0], *truth(c, c.start_pose()[:2], T), T[:, COL['amps']], m)); res[p] = m
        print(p, json.dumps(m))
    plot_runs(OUT / 'race.png', runs)
    save('race', dict(environment=RACE_ENV, runs=res))


def cmd_qualify(a):
    m, T, ev, c = run('qualify', Env(**{**RACE_ENV, 'wind': 5.0}), speedup=a.speedup)
    print(json.dumps(m)); save('qualify', m)


def _pool(fn, jobs, n, show):
    out = []
    with ProcessPoolExecutor(n) as ex:
        for r in ex.map(fn, jobs): out.append(r); print(show(r), flush=True)
    return out


def _fault_job(a):
    i, name, profile, speedup = a
    inject, when, want, extra = FAULTS[name]
    try: m, T, ev, c = run(profile, Env(wind=5, wind_dir=20, current=.3, current_dir=180, chop=.6, seed=i), Gnss(seed=i),
                           fault=(name, inject, when), overrides=extra, speedup=speedup, instance=40 + i)
    except Exception as e: return dict(fault=name, expected=want, ok=False, error=str(e)[:300])
    kill, stopped = m['t_open_s'] is not None, m.get('t_stop_s') is not None
    m['expected'], m['ok'] = want, {'kill': kill and stopped, 'stop': stopped, 'limp': kill or m['v_end'] < 5.6}[want]
    return m


def cmd_faults(a):
    names = [n for n in FAULTS if a.only.lower() in n.lower()]
    show = lambda m: (f"{'ok  ' if m['ok'] else 'FAIL'} {m['fault']:40s} {m.get('v_at_fault')} m/s  open {m.get('t_open_s')} s  stop {m.get('t_stop_s')} s "
                      f"{m.get('stop_dist_m')} m  outside lane {m.get('off_lane_max_m')} m  {m.get('kill') or m.get('messages', m.get('error'))}")
    R = _pool(_fault_job, [(i, n, 'fast', a.speedup) for i, n in enumerate(names)], a.jobs, show)
    if not a.only: save('faults', R)


def _mc_job(a):
    i, profile, speedup = a
    r = random.Random(1000 + i); u = r.uniform
    env = Env(wind=u(0, 8), wind_dir=u(0, 360), gust=u(.1, .25), current=u(0, .4), current_dir=u(0, 360), chop=u(.2, 1), seed=i,
              scale=dict(thrust=u(.92, 1.08), drag=u(.9, 1.15), side=u(.75, 1.25), rudder=u(.85, 1.15), izz=u(.85, 1.2), mass=u(.95, 1.1)))
    g = dict(sigma=u(.3, 1.2), tau=u(20, 120), jitter=u(.05, .3), seed=i)
    try: m, T, ev, c = run(profile, env, Gnss(**g), speedup=speedup, instance=(60 if profile == 'fast' else 100) + i)
    except Exception as e: return dict(profile=profile, case=i, error=str(e)[:300], finished=False)
    m.update(case=i, wind=round(env.wind, 1), wind_dir=round(env.wind_dir), current=round(env.current, 2), current_dir=round(env.current_dir),
             chop=round(env.chop, 2), gnss_sigma=round(g['sigma'], 2), scale={k: round(v, 2) for k, v in env.scale.items()})
    return m


def cmd_mc(a):
    keys = ('profile', 'case', 'finished', 'time_s', 'xt_rms_m', 'xt_max_m', 'mark_clearance_min_m', 'energy_wh', 'kill', 'error', 'wind', 'gnss_sigma')
    R = _pool(_mc_job, [(i, p, a.speedup) for i in range(a.n) for p in ('safe', 'fast')], a.jobs, lambda m: str({k: m[k] for k in keys if m.get(k) is not None}))
    save('montecarlo', R)


def capability(design=None):
    """What the simulated hull can do in calm water: throttle -> speed and battery power; tightest steady circles."""
    def settle(speed=None, rud=0.0, thr=1.0, T=25):
        b = PepBoat(Env(chop=0), design=design); b.kill_channel = None; b.u = speed or 0; I = 0.0
        for _ in range(int(T * 200)):
            if speed: I += (speed - hypot(b.u, b.v)) * .002; thr = max(0, min(1, .15 * (speed - hypot(b.u, b.v)) + I + .3))
            pwm = [0] * 16; pwm[0], pwm[2] = int(1500 + 500 * rud), int(1500 + 500 * thr); b.step(.005, pwm)
        return b, thr
    straight = []
    for v in (5, 6, 7, 8, 8.5, 9, 10, 10.5, 11, 12):
        b, thr = settle(speed=v)
        if hypot(b.u, b.v) > v - .1: straight.append(dict(v=v, throttle_pct=round(100 * thr), watts=round(b.i_batt * b.v_batt), amps=round(b.i_batt, 1)))
    b, _ = settle(); vmax = round(b.u, 1); turns = []
    for v in (5, 6, 7, 8):
        row = dict(v=v)
        for r in (.5, .75, 1.0):
            b, _ = settle(speed=v, rud=r); row[f'R_{int(100 * r)}'] = round(hypot(b.u, b.v) / max(abs(b.r), 1e-3), 1)
        turns.append(row)
    return dict(v_max=vmax, straight=straight, turns=turns)


def cmd_report(a):
    """results/README.md from the JSON files, with a check that the design, the course and the parameter files still agree."""
    J = lambda n: json.loads((OUT / f'{n}.json').read_text()) if (OUT / f'{n}.json').exists() else None
    raw = (REPO / 'pep' / 'design.yaml').read_bytes(); d = yaml.safe_load(raw); cap = capability(d); save('capability', cap)
    P = {k: {n: v for f in fs for n, v in read_params(AP / f).items()} for k, fs in PARAMS.items()}; C = {k: from_config(k) for k in PARAMS}
    thr = lambda v: np.interp(v, [r['v'] for r in cap['straight']], [r['throttle_pct'] for r in cap['straight']])
    warn = []
    for k in ('safe', 'fast'):
        q = P[k]
        if abs(thr(q['CRUISE_SPEED']) - q['CRUISE_THROTTLE']) > 4: warn.append(f"{k}: CRUISE_THROTTLE {q['CRUISE_THROTTLE']:.0f} should be {thr(q['CRUISE_SPEED']):.0f} % for {q['CRUISE_SPEED']} m/s with this hull")
    f, r = P['fast'], d['race']; R75 = np.interp(f['PRC_V_TURN'], [t['v'] for t in cap['turns']], [t['R_75'] for t in cap['turns']])
    if R75 > C['fast'].radius: warn.append(f"fast: {C['fast'].radius} m radius at {f['PRC_V_TURN']} m/s needs more than 75 % rudder (75 % gives {R75:.1f} m)")
    for n, have, want in (('turn_radius', C['fast'].radius, r['turn_radius']), ('v_turn', f['PRC_V_TURN'], r['v_turn']), ('v_cruise', f['PRC_V_CRUISE'], r['v_cruise'])):
        if abs(have - want) > .05: warn.append(f'design.yaml race.{n} is {want}, the fast set uses {have}')
    if cap['v_max'] < f['PRC_V_CRUISE'] + .5: warn.append(f"fast: cruise {f['PRC_V_CRUISE']} m/s leaves no margin below the top speed {cap['v_max']} m/s")
    h = d['hull']; L = ['# PEP autopilot results', '', 'Made by `python -m pep.race_sim all` (official ArduRover 4.7.3 SITL binary, physics from `ardupilot/json_bridge.py`). Do not edit.', '',
         f"Design: `pep/design.yaml` sha256 {hashlib.sha256(raw).hexdigest()[:12]}, {h['loa']} m x {h['chine_beam']} m chine, {d['mass_kg']['all_up']} kg, propeller {d['propulsion']['prop']['d_mm']} mm x {d['propulsion']['prop']['p_d']}, rudder {d['hydro']['rudder_area_m2'] * 1e4:.0f} cm2.", '']
    if warn: L += ['**Design and settings disagree:**', ''] + ['- ' + w for w in warn] + ['']
    if J('race'):
        e = J('race')['environment']; L += [f"## Two miles in {e['wind']} m/s wind and {e['current']} m/s cross current", '', '![race](race.png)', '',
            '| | time | cross-track rms / max | past the mark | closest to a mark | slowest in turns | energy |', '|---|---|---|---|---|---|---|']
        for k, m in J('race')['runs'].items(): L.append(f"| {NAMES[k]} | **{_mmss(m['time_s'])}**{'' if m['finished'] else ' (' + str(m['kill']) + ')'} | {m['xt_rms_m']} / {m['xt_max_m']} m | {m['overshoot_max_m']} m | {m['mark_clearance_min_m']} m | {m['v_turn_min']} m/s | {m['energy_wh']} Wh |")
        L += ['', 'Errors are true positions from the physics, so they include the simulated GNSS error (0.6 m 1-sigma per axis).', '']
    if J('qualify'): m = J('qualify'); L += ['## Qualifying run, 100 m around a buoy', '', f"{'Finished' if m['finished'] else 'NOT finished'} in {_mmss(m['time_s'])}, closest to the buoy {m['mark_clearance_min_m']} m, {m['overshoot_max_m']} m past it.", '']
    if J('montecarlo'):
        M = J('montecarlo'); L += [f'## Monte Carlo, {len(M) // 2} conditions per parameter set', '', 'Wind 0-8 m/s and current 0-0.4 m/s from any direction, GNSS error 0.3-1.2 m, chop, and hull coefficients (thrust, drag, side force, rudder, inertia, mass) all random.', '',
            '| | finished | time median (worst) | cross-track rms median (worst) | worst single error | closest to a mark | energy median (worst) | false kills |', '|---|---|---|---|---|---|---|---|']
        for k in ('safe', 'fast'):
            q = [m for m in M if m['profile'] == k]; ok = [m for m in q if m['finished']]
            if ok: g = lambda n: [m[n] for m in ok]; L.append(f"| {NAMES[k]} | {len(ok)}/{len(q)} | {_mmss(float(np.median(g('time_s'))))} ({_mmss(max(g('time_s')))}) | {np.median(g('xt_rms_m')):.2f} ({max(g('xt_rms_m'))}) m | {max(g('xt_max_m'))} m | {min(g('mark_clearance_min_m'))} m | {np.median(g('energy_wh')):.0f} ({max(g('energy_wh')):.0f}) Wh | {sum(bool(m.get('kill')) for m in q)} |")
        L += [''] + [f"- not finished: {m['profile']} case {m['case']}: {m.get('kill') or m.get('error') or m.get('mode_end')}" for m in M if not m['finished']] + ['']
    if J('faults'):
        L += ['## Faults, injected at race speed with the fast set', '', '"Opened" is the time from the fault to the main contactor opening. Distance is to walking pace (1 m/s over the current).', '',
              '| fault | speed | contactor opened | stopped after | distance | outside the lane | what the autopilot said | |', '|---|---|---|---|---|---|---|---|']
        for m in J('faults'):
            if m.get('error'): L.append(f"| {m['fault']} | | | | | | {m['error'][:80]} | **FAIL** |"); continue
            n = lambda v, u: '-' if v is None else f'{v} {u}'
            L.append(f"| {m['fault']} | {m['v_at_fault']} m/s | {n(m['t_open_s'], 's')} | {n(m.get('t_stop_s'), 's')} | {n(m.get('stop_dist_m'), 'm')} | {max(m['off_lane_max_m'], 0)} m | {(m['kill'] or (m['messages'] or ['-'])[0]).replace('|', '/')} | {'ok' if m['ok'] else '**FAIL**'} |")
        L.append('')
    L += ['## What this hull can do in the simulator (calm)', '', f"Top speed {cap['v_max']} m/s.", '', '| speed | throttle | battery |', '|---|---|---|'] + [f"| {x['v']} m/s | {x['throttle_pct']} % | {x['watts']} W, {x['amps']} A |" for x in cap['straight']]
    L += ['', '| turning at | radius at 50 % rudder | 75 % | 100 % |', '|---|---|---|---|'] + [f"| {x['v']} m/s | {x['R_50']} m | {x['R_75']} m | {x['R_100']} m |" for x in cap['turns']]
    (OUT / 'README.md').write_text('\n'.join(L) + '\n'); print('\n'.join(warn) or 'design, course and parameters agree'); print('wrote', OUT / 'README.md')


TURNING = dict(radius=(AP.parent / 'config/pep.yaml', r'^(fast: +\{radius: )[\d.]+', 1), v_turn=(AP / 'pep_fast.param', r'^(PRC_V_TURN +)[\d.]+', 1),
               rudder10=(AP / 'pep.param', r'^(MOT_SPD_SCA_BASE +)[\d.]+', 1 / 3))       # full rudder is 30 deg, shrinking as base / speed


def set_turning(a):
    for name, (f, pattern, k) in TURNING.items():
        if getattr(a, name) is None: continue
        s, n = re.subn(pattern, lambda m: f'{m[1]}{getattr(a, name) * k:g}', f.read_text(), flags=re.M)
        assert n == 1, f'{name} not found in {f}'
        f.write_text(s); print(f'{name} = {getattr(a, name):g} written to {f}')


def save(name, d):
    OUT.mkdir(exist_ok=True); (OUT / f'{name}.json').write_text(json.dumps(d, indent=1, default=str) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('race', 'mc', 'faults', 'qualify', 'report', 'all')); ap.add_argument('--only', default='', help='faults whose name contains this')
    ap.add_argument('--n', type=int, default=20)
    ap.add_argument('--jobs', type=int, default=2); ap.add_argument('--speedup', type=int, default=40)
    for n in TURNING: ap.add_argument('--' + n.replace('_', '-'), type=float)
    a = ap.parse_args(); OUT.mkdir(exist_ok=True); set_turning(a)
    for w in (('race', 'qualify', 'faults', 'mc', 'report') if a.what == 'all' else (a.what,)): globals()['cmd_' + w](a)
