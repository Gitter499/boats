"""PEP boat on real ArduRover 4.7.3 firmware in SITL. The full race, fault table and Monte Carlo are `python -m pep.race_sim all`."""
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
    m, T, ev, c = run(profile, Env(**WIND), legs=2, instance=170, keep=log)
    print(m)
    assert set(T[20:-60, COL['kill']]) == {1950, 2000}                 # kill board: power on, green lamp, pulse alive all the way
    assert m['finished'] and m['kill'] is None and m['xt_max_m'] < 4 and m['mark_clearance_min_m'] > 3
    from pep.analyze import analyze
    r = analyze(log, profile)[0]; print(r)
    assert r['finished'] and abs(np.subtract(*r['splits_s']) - np.subtract(*m['splits_s'])) < .7 and abs(r['energy_wh'] / m['energy_wh'] - 1) < .1 and not r['kills']
    assert abs(r['suggest']['CRUISE_THROTTLE'] - (66 if profile == 'safe' else 75)) < 12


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
    after = T[T[:, 0] > T[0, 0] + m['splits_s'][0] + 10]
    print(m); assert m['t_open_s'] < 1.0
    if 'freezes' in name: assert after[-1, COL['thr']] > 1700 and after[-1, COL['kill']] >= 1950      # still asking for power and throttle


def test_lamp_is_amber_when_a_person_steers_and_power_stays_on():
    inject, when, want, extra = FAULTS['pilot flips to MANUAL, sticks centred']
    m, T, ev, c = run('safe', Env(**WIND), fault=('manual', inject, when), instance=173)
    print(m); assert m['t_open_s'] is None and set(T[-60:, COL['kill']]) == {1500, 1550} and T[-1, COL['contactor']] == 1


@pytest.mark.parametrize('name', ('STOP on the kill link, or red button', 'cooling water blocked'))
def test_kill_board_and_vesc_signals_reach_the_supervisor(name):
    """KILL_OK (S10) low must disarm, so nothing restarts when the kill board is re-armed. VESC temperatures come in over SERIAL2."""
    inject, when, want, extra = FAULTS[name]
    m, T, ev, c = run('fast', Env(**WIND), fault=(name, inject, when), instance=175)
    print(m); txt = ' '.join(m['messages'])
    if want == 'kill': assert m['t_open_s'] < .3 and 'KILL: power cut' in txt and T[-1, COL['kill']] < 1300
    else: assert 'LIMP: motor/ESC hot' in txt
