"""The program that runs on the boat (python -m helm.run), as its own process.

The SITL tests drive the real ArduRover firmware with a simulated camera, water and shore, in real time (about 3 minutes in all):
    python -m ardupilot.sitl --fetch && python -m pytest tests/test_sim_onboard.py -s
"""
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

from ardupilot.sitl import available
from helm.mission.config import ROOT, load
from helm.mission.loop import AutonomyLoop, Inputs
from helm.run import load_course, make_executive
from helm.runlog import RunLog, pack, pack_inputs, read, unpack_inputs
from helm.types import Color, Command, Detection, Kind, Mode, NavState, PayloadCommand, Shape, TaskId, Tasking

sitl = pytest.mark.skipif(not available(), reason='ArduRover SITL binary not cached (python -m ardupilot.sitl --fetch)')
CFG = load()


@pytest.fixture
def boat(tmp_path):
    from sim.onboard import Onboard
    b = Onboard('safe_passage', 'core', seed=3, wind=6.0, workdir=tmp_path)
    try:
        b.start()
        assert b.run(12, until=lambda: 'problems: none' in b.said()), b.said()
        yield b
    finally:
        b.close()


@sitl
def test_safe_passage_on_the_real_firmware(boat):
    """Nothing moves before the pilot hands over; then a whole task, reported to RoboCommand; then the log repeats the run exactly."""
    b = boat
    b.s.boat.held = False
    t0 = b.s.t
    b.run(3)
    assert b.busy_after(t0) == 0 and b.lamp() == 'amber', 'moved before the pilot handed over'
    b.hand_over()
    b.run(110, until=lambda: 'move_on\ntask: idle' in b.said())
    s = b.score()
    print(f'{s}, {len(b.at_server("heartbeat"))} heartbeats in {b.s.t - t0:.0f} s')
    assert s.success and s.contacts == 0
    assert len(b.at_server('heartbeat')) > 0.9 * (b.s.t - t0) and {p['event'] for p in b.at_server('passage')} == {'entry', 'exit'}
    b.proc.send_signal(signal.SIGTERM)
    assert b.proc.wait(8) == 0
    b.run(1)
    assert b.neutral()
    out = subprocess.run([sys.executable, 'tools/debrief.py', b.logs()[0]], cwd=ROOT, capture_output=True, text=True, env={**os.environ, 'PYTHONHASHSEED': '7'})
    print(out.stdout[-300:], out.stderr[-300:])
    assert out.returncode == 0 and '; 0 of ' in out.stdout


@sitl
def test_everything_that_can_break_stops_the_boat(boat):
    b = boat
    drives = lambda s=25: b.run(s, until=lambda: b.speed() > 0.4 and not b.neutral())      # under power, not only drifting on

    def cut(name, limit, from_power=True, **more):
        print(f'{name}: thrusters neutral for good after {b.busy_after(t0):.2f} s', *(f'{k} {v}' for k, v in more.items()))
        assert (b.busy_after(t0) < limit) and b.neutral(), name
        assert not from_power or b.busy_after(t0) > 0, f'{name}: thrusters were idle anyway, this proves nothing'

    b.hand_over()
    assert drives() and b.lamp() == 'green'
    # camera dies: hold station, carry on when it is back
    b.camera_on, t0, at = False, b.s.t, None
    b.run(5)
    x, y = b.veh.x, b.veh.y
    b.run(6)
    drift = math.hypot(b.veh.x - x, b.veh.y - y)
    print(f'camera dead: {b.speed():.2f} m/s after 11 s, moved {drift:.2f} m in the last 6 s')
    assert 'hold camera silent' in b.said() and b.speed() < 0.25 and drift < 0.6
    b.camera_on = True
    assert drives(), 'did not resume after the camera came back'
    # the autopilot cable drops out for 4 s: neutral on both sides, then carries on, because the pilot's switch still says autonomous
    b.cable.pulled, t0, before = True, b.s.t, len(b.said())
    b.run(4)
    cut('cable pulled', 1.0)
    assert 'safety: stop navigation stale' in b.said()[before:] and 'GLOBAL_POSITION_INT stale' in b.said()[before:]
    b.cable.pulled = False
    assert drives(), 'did not resume after the cable was plugged in again'
    # the program hangs: its heartbeat stops too, so the lamp must not go on saying "autonomous"
    b.proc.send_signal(signal.SIGSTOP); t0 = b.s.t
    b.run(5)
    cut('program hangs', 1.0, lamp=b.lamp())
    assert b.lamp() == 'amber'
    b.proc.send_signal(signal.SIGCONT)
    assert drives()
    # the program is killed and restarted, as systemd would do: it must wait for the pilot although ch7 is still high
    b.proc.kill(); b.proc.wait(); t0 = b.s.t
    b.run(3)
    cut('program killed', 1.0)
    b.launch(); t0 = b.s.t
    assert b.run(20, until=lambda: b.said().rstrip().endswith('problems: none'))
    b.run(3)
    cut('program restarted, no new hand-over', 0.01, from_power=False)
    b.hand_over()
    assert drives(), 'does not start after a new hand-over'
    # the pilot takes over in mid-run: sticks are live at once, the computer keeps quiet
    b.s.stick(ch7=1000); t0 = b.s.t
    b.run(3)
    cut('pilot takes over', 0.8)
    assert 'mode manual' in b.said().split('safety: ')[-1]


# -- without the autopilot --------------------------------------------------------------------------------------------------
def some_inputs(t=1.5):
    return Inputs(t, NavState(t, 1 / 3, -2.0, 0.1, nav_ok=False, mode=Mode.MANUAL), [Detection(t - .1, Kind.BUOY, .1, 7 / 3, Color.RED, bbox=(1, 2, 3, 4))],
                  t - .1, None, 0.0, [Tasking(4, 'deliver_water', t, 1.0, 2.0, shapes=[Shape.CIRCLE], raw={'a': 1})])


def test_log_gives_back_exactly_what_went_in(tmp_path):
    log = RunLog(tmp_path, {'cfg': {}}, 0.0)
    log.write({'in': pack_inputs(i := some_inputs())})
    log.close()
    head, row = read(log.path)
    back = unpack_inputs(row['in'])
    back.detections[0].bbox = tuple(back.detections[0].bbox)
    assert back == i


def test_log_survives_a_power_cut_and_a_full_disk(tmp_path):
    log = RunLog(tmp_path / 'a', {'cfg': {}}, 0.0)
    for k in range(300):
        log.write({'k': k, 'x': math.sin(k)})
        time.sleep(0.006)
    cut = tmp_path / 'cut.gz'
    cut.write_bytes(log.path.read_bytes())                       # as the file is while the program still runs
    log.close()
    n = len(list(read(cut)))
    assert 100 < n < 301 and len(list(read(log.path))) == 301
    full = RunLog(tmp_path / 'b', {}, min_free_gb=1e9)
    full.write({'a': 1}); time.sleep(0.2)
    assert 'disk nearly full' in full.problem
    full.close()
    (tmp_path / 'file').write_text('')
    broken = RunLog(tmp_path / 'file' / 'x', {}, 0.0)            # not a directory: complain, never raise
    broken.write({'a': 1}); time.sleep(0.1)
    assert 'not recorded' in broken.problem


def make_loop(**kw):
    frame, fence, briefs, home = load_course(ROOT / 'config' / 'course.yaml')
    return AutonomyLoop(CFG, None, None, None, make_executive(CFG, fence, briefs, home), **kw)


def test_course_file_is_understood():
    loop = make_loop()
    assert [j.name.split('/')[0] for j in loop.exec.queue] == CFG['mission']['order']
    b = loop.exec.survey[TaskId.DELIVERY]
    assert abs(b['area_psi'] - math.radians(17)) < 1e-9 and 5 < math.hypot(*b['area_hint']) < 100
    assert loop.exec.idle is not None


def test_a_program_error_costs_one_task_not_the_run():
    loop = make_loop(strict=False)
    at = lambda t: Inputs(t, NavState(t, 0.0, 0.0, 0.0, battery_v=16), t_frame=t)
    loop.decide(at(0.0))
    first = loop.exec.current
    first.behavior.step = lambda ctx: 1 / 0
    assert loop.decide(at(0.1)) == (Command(), PayloadCommand())
    assert 'ZeroDivisionError' in loop.faults[0][1] and first in loop.exec.finished
    loop.decide(at(0.2))
    assert loop.exec.current is not first and loop.exec.current is not None and len(loop.faults) == 1


def test_wrong_course_file_does_not_send_the_boat_away():
    loop = make_loop()
    far = lambda t, x: Inputs(t, NavState(t, x, 0.0, 0.0, battery_v=16), t_frame=t)
    loop.decide(far(0.0, 5000.0))
    assert loop.exec.verdict.value == 'hold' and 'course.yaml' in loop.exec.safety.reason
    a, b, c, d = loop.exec.safety.fence
    loop = make_loop()
    loop.decide(far(0.0, b + 2))                                 # just outside: come back in
    assert loop.exec.verdict.value == 'return'


def test_waiting_at_the_dock_does_not_use_up_the_run_time():
    loop = make_loop()
    for t, mode in ((0.0, Mode.MANUAL), (CFG['mission']['run_time_s'] + 100.0, Mode.MANUAL), (CFG['mission']['run_time_s'] + 100.1, Mode.AUTO)):
        loop.decide(Inputs(t, NavState(t, 0.0, 0.0, 0.0, mode=mode, battery_v=16), t_frame=t))
    assert loop.exec.verdict.value == 'ok'


def test_check_with_the_real_detector_process(tmp_path):
    """--check with pictures instead of a camera and no autopilot: the detector process delivers, everything missing is named."""
    import cv2
    import numpy as np
    see = yaml.safe_load((ROOT / 'config' / 'perception.yaml').read_text())
    (tmp_path / 'img').mkdir()
    cv2.imwrite(str(tmp_path / 'img' / '0000.jpg'), np.full((1200, 1920, 3), 120, np.uint8))
    for k in range(1, 80):
        os.link(tmp_path / 'img' / '0000.jpg', tmp_path / 'img' / f'{k:04d}.jpg')
    see['driver'].update(source=str(tmp_path / 'img'), fps=4)
    see['acoustics']['device'] = None
    (tmp_path / 'p.yaml').write_text(yaml.safe_dump(see))
    p = subprocess.run([sys.executable, '-m', 'helm.run', '--check', '--perception', tmp_path / 'p.yaml', '--logs', tmp_path / 'logs', '--set',
                        'onboard.autopilot=udpin:127.0.0.1:47999', 'onboard.kill_ok_gpio=null'], cwd=ROOT, capture_output=True, text=True, timeout=60)
    print(p.stdout, p.stderr[-500:])
    assert p.returncode == 1 and 'NOT READY' in p.stdout and 'no data from the autopilot' in p.stdout and 'shore relay' in p.stdout
    assert 'camera' not in p.stdout.splitlines()[-1], 'no pictures from the detector process'


def test_service_file():
    out = subprocess.run(['systemd-analyze', 'verify', str(ROOT / 'deploy' / 'helm.service')], capture_output=True, text=True).stderr if \
        Path('/usr/bin/systemd-analyze').exists() else ''
    assert not [l for l in out.splitlines() if 'helm.service' in l and 'is not executable' not in l], out
