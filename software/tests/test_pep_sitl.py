"""PEP boat on real ArduRover 4.7.3 firmware in SITL. The full race, fault table, roll study and Monte Carlo are `python -m pep.race_sim all`."""
import subprocess, sys
from pathlib import Path
import numpy as np, pytest
pytest.importorskip('pymavlink')
from ardupilot.sitl import available, read_params
from pep import race_sim
from pep.race_sim import AP, COL, FAULTS, Env, Gnss, run

BOARD_ONLY = ('BATT_I2C_BUS', 'BATT_SHUNT', 'BATT_MAX_AMPS', 'SERIAL8_PROTOCOL', 'SERIAL8_BAUD')       # do not exist in the SITL build
pytestmark = pytest.mark.skipif(not available(), reason='ArduRover SITL binary not cached (python -m ardupilot.sitl --fetch)')
WIND = dict(wind=6, wind_dir=20, current=.3, current_dir=180, chop=.6)


@pytest.mark.parametrize('profile', ('safe', 'fast'))
def test_one_lap_and_the_log_analysis(profile, tmp_path):
    log = tmp_path / 'run.BIN'
    m, T, ev, c = run(profile, Env(**WIND), legs=2, instance=177, keep=log)
    print(m)
    assert set(T[20:-60, COL['kill']]) == {1950, 2000}                 # kill board: power on, green lamp, pulse alive all the way
    assert m['finished'] and m['kill'] is None and m['xt_max_m'] < 4 and m['mark_clearance_min_m'] > 3
    from pep.analyze import analyze
    r = analyze(log, profile)[0]; print(r)
    assert r['finished'] and abs(np.subtract(*r['splits_s']) - np.subtract(*m['splits_s'])) < .7 and abs(r['energy_wh'] / m['energy_wh'] - 1) < .1 and not r['kills']
    assert abs(r['suggest']['CRUISE_THROTTLE'] - (66 if profile == 'safe' else 70)) < 12


@pytest.mark.parametrize('name', ('GPS lost, mid straight', 'GPS position jumps 50 m', 'GPS drifts 0.5 m/s sideways', 'supervisor script stopped', 'compass 60 deg off from power-up'))
def test_corrupted_navigation_opens_the_contactor(name):
    inject, when, want, extra = FAULTS[name]
    m, *_ = run('fast', Env(**WIND), Gnss(), fault=(name, inject, when), overrides=extra, instance=172)
    print(m); limit = 30 if 'drifts' in name else 1.6
    assert m['t_open_s'] is not None and m['t_open_s'] < limit


def test_checklist_says_go_and_no_go():
    """The operator's script against a boat that is ready, then the same boat with the GPS switch left on."""
    from ardupilot.sitl import Sitl
    from pep.mission import from_config
    c = from_config('safe'); la, lo, h = c.start_pose()
    with Sitl('pep', ['pep.param'], Env(chop=.2), home=(la, lo), heading=h, instance=174, speedup=10, scripts=race_sim.SCRIPTS,
              rc=[1500, 1500, 1500, 1500, 1000, 1500, 1000, 1000]) as s:
        s.boat.held = True; s.connect(); s.upload(c.items()); s.upload(c.fence(), 1); s.wait_ready(); s.stick(ch3=1500); s.param('SIM_SPEEDUP', 2)
        def go():
            p = subprocess.Popen([sys.executable, '-m', 'pep.checklist', f'udpin:127.0.0.1:{s.companion_port}', '--profile', 'safe', '--yes', '--ignore', ','.join([*read_params(AP / 'sitl.param'), *BOARD_ONLY])],
                                 cwd=Path(race_sim.__file__).parents[1], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            s.run_until(lambda: p.poll() is not None, 400); out = p.communicate()[0]; print(out); return p.returncode, out
        code, out = go(); assert code == 0 and 'FAIL' not in out
        s.stick(ch7=2000); s.run(3)
        code, out = go(); assert code == 1 and 'FAIL  GPS' in out


@pytest.mark.parametrize('name', ('autopilot freezes, repeats its last pulses', 'supervisor script stopped'))
def test_thrust_is_off_within_a_second_when_the_autopilot_hangs(name):
    """SIGSTOP on the firmware process: its outputs keep the last pulse, as hardware timers do. The kill board must notice the still pulse."""
    inject, when, want, extra = FAULTS[name]
    m, T, ev, c = run('fast', Env(**WIND), fault=(name, inject, when), instance=176)
    print(m); assert m['t_open_s'] < 1.0
    if 'freezes' in name: assert T[-1, COL['thr']] > 1700 and T[-1, COL['kill']] >= 1950      # still asking for power and throttle


def test_lamp_is_amber_when_a_person_steers_and_power_stays_on():
    inject, when, want, extra = FAULTS['pilot flips to MANUAL, sticks centred']
    m, T, ev, c = run('safe', Env(**WIND), fault=('manual', inject, when), instance=173)
    print(m); assert m['t_open_s'] is None and set(T[-60:, COL['kill']]) == {1500, 1550} and T[-1, COL['contactor']] == 1


def test_stop_button_disarms_the_autopilot():
    """KILL_OK (S10) low must disarm, so nothing restarts when the kill board is re-armed."""
    inject, when, want, extra = FAULTS['STOP on the kill link, or red button']
    m, T, ev, c = run('fast', Env(**WIND), fault=('stop', inject, when), instance=175)
    print(m); assert m['t_open_s'] < .3 and 'KILL: power cut' in ' '.join(m['messages']) and T[-1, COL['kill']] < 1300


def ready(s):
    """Boat held at the start, course and fence loaded, sticks centred, MANUAL."""
    from pep.mission import from_config
    c = from_config('safe'); s.boat.held = True; s.connect(); s.upload(c.items()); s.upload(c.fence(), 1); s.wait_ready(); s.stick(ch3=1500, ch6=1000)


def test_weak_12_volt_battery_blocks_arming_and_warns_afloat():
    """BATT2, simulated as a quarter of the main battery's reading."""
    from ardupilot.sitl import Sitl
    with Sitl('pep', ['pep.param'], Env(), instance=179, scripts=race_sim.SCRIPTS) as s:
        ready(s)
        k = 14 / (s.boat.v_batt / 40.4 * 14)                                # multiplier per volt shown
        s.param('BATT2_VOLT_MULT', 12.7 * k); s.run(3); s.stick(ch5=2000); s.run(3)
        assert not s.armed() and s.said('Battery 2 below minimum arming voltage'), s.events[-5:]
        s.stick(ch5=1000); s.param('BATT2_VOLT_MULT', 13.2 * k); s.run(3); s.stick(ch5=2000); assert s.run_until(s.armed, 5), s.events[-5:]
        t = s.t; s.param('BATT2_VOLT_MULT', 12.3 * k); s.run(8); assert not s.said('Battery 2', t), 'a short dip must not warn'
        s.run(5); assert s.said('Battery 2', t) and s.armed(), s.events[-5:]


# -- roll damper, on the 6-DOF strip model in waves
def _strip():
    try: race_sim.boat_model('strip'); from ardupilot.strip_boat import _study; _study()
    except Exception as e: pytest.skip(f'seakeeping model not usable here: {e}')


def beam_chop(name, seed, inject=None, **ov):
    r = race_sim._roll_job((seed, name, seed, 1, 20)); print(r); assert 'error' not in r, r
    return r


def test_roll_damper_tames_beam_chop():
    """0.10 m chop on the beam at 10 m/s, lowest roll stiffness: plain steering goes over or rolls at least half as far again as with the damper.
    The same record can end either way (36 deg, 54 deg or a capsize for plain steering), hence the comparison."""
    _strip()
    a, b = beam_chop('plain steering, lowest stiffness', 1), beam_chop('roll damper, lowest stiffness', 1)
    assert a['capsized'] or a['roll_run'] > 1.5 * b['roll_run']
    assert not b['capsized'] and not b['kill'] and b['roll_run'] < 35


@pytest.mark.parametrize('name', ('damper script crashes, lowest stiffness',))
def test_lost_damper_slows_the_boat_and_keeps_steering(name):
    _strip(); r = beam_chop(name, 2)
    assert any('LIMP: no roll damping' in t for t in r['messages']) and not r['capsized'] and (r['kill'] or r['v_end'] < 6.8)


def test_roll_guard_saves_the_boat_when_nothing_damps_the_roll():
    """The guard slows the boat or opens the contactor before it goes over. Not every time: see the roll table in pep/results."""
    _strip(); r = beam_chop('plain steering and roll guard, lowest stiffness', 2)
    assert not r['capsized'] and (r['trips'] or r['kill'])


def test_bench_check_finds_the_sign_and_manual_still_steers():
    """Boat on the trailer, rolled by hand: right sign passes, wrong sign is called out. Then the pilot steers with the damper on top."""
    _strip()
    import math
    from ardupilot.sitl import Sitl
    from ardupilot.strip_boat import StripBoat
    from pep.checklist import Link, bench
    with Sitl('pep', ['pep.param'], Env(hs=0), instance=178, speedup=5, scripts=race_sim.SCRIPTS, physics=StripBoat) as s:
        ready(s); s.param('SIM_SPEEDUP', 1)
        s.boat.tilt = lambda t: .2 * math.sin(4 * t)
        import threading
        def go():
            out = {}; th = threading.Thread(target=lambda: out.update(r=bench(Link(f'udpin:127.0.0.1:{s.companion_port}'), seconds=30))); th.start()
            s.run_until(lambda: not th.is_alive(), 120); return out['r']
        ok, k, want = go(); assert ok and k < 0, 'starboard side down must give rudder to port (pulse below trim)'
        s.param('PRD_SIGN', -1); ok, k, want = go(); assert not ok and k > 0
        s.param('PRD_SIGN', 1); s.boat.tilt = None; s.run(2); assert abs(s.bridge.pwm[0] - 1500) < 15
        s.stick(ch1=1900); s.run(1); assert 1700 < s.bridge.pwm[0] <= 1834, 'right stick, right rudder'
        s.stick(ch1=2000); s.run(1); assert abs(s.bridge.pwm[0] - 1833) <= 2; s.stick(ch1=1000); s.run(1); assert abs(s.bridge.pwm[0] - 1167) <= 2


def beyond_the_limit(T, slack=1.0):
    """Largest excess over the rudder limit in degrees, (towards the low side, towards the high side)."""
    v = np.hypot(T[:, COL['u']], T[:, COL['v']]); rud = (T[:, COL['rud']] - 1500) * .06; side = np.sign(T[:, COL['roll']])
    v = np.minimum(v, np.interp(T[:, 0] - .1, T[:, 0], v)); lim = np.minimum(20, 140 / np.maximum(v, 1)) + slack      # the autopilot knows its speed a little late
    away = np.maximum(lim, np.minimum(30, 195 / np.maximum(v, 1)) + slack)
    return (rud * side - lim).max(), (-rud * side - away).max()


@pytest.mark.parametrize('seed', (1, 2))
def test_pilot_takes_over_and_turns_the_stick_hard_over(seed):
    """At race speed in 0.10 m beam chop, lowest roll stiffness: MANUAL keeps the rudder limit, and the boat stays upright."""
    _strip()
    m, T, ev, c = race_sim.run('fast', Env(wind=0, hs=.10, kx=0, seed=seed), legs=2, timeout=40, speedup=20, instance=166 + seed, log_hz=50, physics='strip',
                               fault=('hard over', race_sim._hard_over, lambda s, c, t0: s.t - t0 > 15))
    x = beyond_the_limit(T); print(m, x); assert max(x) <= 0 and not m['capsized']
    assert np.abs(T[:, COL['rud']] - 1500).max() > 200, 'the stick did move the rudder'


@pytest.mark.parametrize('key,value', (('SERVO1_MAX', 2000), ('MOT_SPD_SCA_BASE', 0), ('MANUAL_OPTIONS', 0)))
def test_no_arming_with_the_rudder_limit_open(key, value):
    from ardupilot.sitl import Sitl
    with Sitl('pep', ['pep.param'], Env(), instance=165, scripts=race_sim.SCRIPTS) as s:
        ready(s); s.param(key, value); s.run(2); s.stick(ch5=2000); s.run(3); assert not s.armed() and s.said('rudder limit too wide'), s.events[-5:]
        s.stick(ch5=1000); s.param(key, read_params(AP / 'pep.param')[key]); s.run(2); s.stick(ch5=2000); assert s.run_until(s.armed, 5), s.events[-5:]


def test_roll_guard_can_be_checked_on_the_stand():
    _strip()
    import math
    from ardupilot.sitl import Sitl
    from ardupilot.strip_boat import StripBoat
    with Sitl('pep', ['pep.param'], Env(hs=0), instance=176, scripts=race_sim.SCRIPTS, physics=StripBoat) as s:
        ready(s); s.stick(ch5=2000); assert s.run_until(s.armed, 5), s.events[-5:]
        goal = [0.0]; now = [0.0]
        def tilt(t): now[0] += max(-.002, min(.002, math.radians(goal[0]) - now[0])); return now[0]
        s.boat.tilt = tilt; goal[0] = 30; s.run(4); assert s.armed() and not s.said('throttle shut')
        goal[0] = 0; s.run(4); s.param('PRD_TEST', 1); goal[0] = 30; s.run(4); assert s.armed() and s.said('throttle shut'), s.events[-5:]
        goal[0] = 50; s.run(4); assert not s.armed() and s.said('KILL: rolled'), s.events[-5:]


def test_contactor_stays_open_after_disarm_and_arm_again():
    """Permission pulses are back after the second arming, but only a person at the boat can close the contactor again."""
    m, T, ev, c = race_sim.run('fast', Env(**WIND), fault=('rearm', *FAULTS['disarm, arm again, no reset on the boat'][:2]), instance=171)
    print(m); opened = np.nonzero(T[:, COL['contactor']] < .5)[0][0]; after = T[opened:]
    assert 1500 in after[:, COL['kill']], 'the autopilot did ask for power again'
    assert not after[:, COL['contactor']].any() and 'no main power' in ' '.join(e[2] for e in ev)


def test_bench_far_from_the_race_site():
    """In Pittsburgh with the race fence loaded: no arming. checklist.py --here writes a local course; the race check then says NO GO."""
    from ardupilot.sitl import Sitl
    from pep.checklist import Link, check, move_here
    from pep.mission import from_config
    import threading
    c = from_config('fast')
    with Sitl('pep', ['pep.param', 'pep_fast.param'], Env(), home=(40.4433, -79.9609), heading=120, instance=170, speedup=5, scripts=race_sim.SCRIPTS,
              rc=[1500, 1500, 1500, 1500, 1000, 1000, 1000, 1000]) as s:
        s.boat.held = True; s.connect(); s.upload(c.items()); s.upload(c.fence(), 1); s.stick(ch3=1500)
        with pytest.raises(TimeoutError): s.wait_ready(60)
        s.stick(ch5=2000); s.run(3); assert not s.armed() and s.said('fence'), s.events[-5:]
        s.stick(ch5=1000); s.param('SIM_SPEEDUP', 1); out = {}
        def go():
            link = Link(f'udpin:127.0.0.1:{s.companion_port}'); h = move_here(link, from_config('fast')); link.upload(h.items(), 0); link.upload(h.fence(), 1)
            out['here'] = h; out['bad'] = check(link, c, 'fast', ['pep.param', 'pep_fast.param'], ignore=[*read_params(AP / 'sitl.param'), *BOARD_ONLY])
        th = threading.Thread(target=go); th.start(); s.run_until(lambda: not th.is_alive(), 200); print(out, s.boat.psi, s.boat.r, s.msgs['GLOBAL_POSITION_INT'].hdg, s.events[-6:])
        la, lo, brg = out['here'].start_pose(); assert abs(la - 40.4433) < 3e-5 and abs(lo + 79.9609) < 3e-5 and abs(brg - 120) < 5
        assert any('mission' in b for b in out['bad']) and any('geofence' in b for b in out['bad'])
        s.stick(ch5=2000); assert s.run_until(s.armed, 5), s.events[-5:]
