"""RoboBoat on real ArduRover 4.7.3 firmware in SITL: thruster order and signs, the companion driver, and every way it must stop.

    python -m ardupilot.sitl --fetch && pytest tests/test_ardupilot_roboboat.py -s
"""
import itertools, math, os, signal, subprocess, sys
from pathlib import Path
import pytest
pytest.importorskip('pymavlink')
from ardupilot.sitl import HOME, Env, Sitl, available, mav
from helm.drivers.mavlink import MavlinkVehicle, limit
from helm.types import Command, Mode, PayloadCommand

sitl = pytest.mark.skipif(not available(), reason='ArduRover SITL binary not cached (python -m ardupilot.sitl --fetch)')
SOFTWARE = Path(__file__).resolve().parents[1]
MOTORS = ('FS', 'AS', 'AP', 'FP')
AXES = ('surge', 'sway', 'yaw')


def test_limit_keeps_yaw_first():
    c = limit(Command(1.0, 0.6, 0.7))
    assert c.yaw == 0.7 and math.isclose(c.sway, 0.3) and abs(c.surge) < 1e-9
    assert limit(Command(float('nan'), 0, 0)).surge == 0.0


class Rig:
    """One armed boat with the pilot's hands off and the autonomy switch on. Runs in real time once armed."""
    def __init__(self, scripts=('roboboat_guard.lua',), instance=150):
        self.log = []
        self.s = s = Sitl('roboboat', ['roboboat.param'], Env(chop=.1), speedup=10, instance=instance, scripts=scripts, hook=self._hook)
        try:
            s.heartbeat_ch, s.boat.held = 12, True
            s.wait_ready(); s.stick(ch6=1000, ch7=2000); s.run(1); s.stick(ch5=2000)
            assert s.run_until(s.armed, 5), s.events[-4:]
            s.param('SIM_SPEEDUP', 1); s.run(1); s.boat.held = False
        except BaseException: s.close(); raise
        self.v = MavlinkVehicle(f'udpin:127.0.0.1:{s.companion_port}', HOME)

    def _hook(self, s, b): self.log.append((b.t, *s.bridge.pwm[:7], b.x, b.y, b.u, b.v))
    def pwm(self): return self.s.bridge.pwm[:4]
    def neutral(self): return all(abs(p - 1500) < 2 for p in self.pwm())

    def drive(self, cmd, seconds):
        """Send cmd at 10 Hz like the mission loop does."""
        end = self.s.t + seconds
        while self.s.t < end: self.v.command(cmd); self.s.run(.1)

    def stopping(self, t0):
        """(s until all four thrusters are neutral for good, s and m until slower than 0.2 m/s)"""
        L = [r for r in self.log if r[0] >= t0]
        busy = [r[0] for r in L if any(abs(p - 1500) > 2 for p in r[1:5])]
        fast = [r for r in L if math.hypot(r[10], r[11]) > .2]
        return busy[-1] - t0 if busy else 0.0, fast[-1][0] - t0 if fast else 0.0, math.dist(fast[-1][8:10], L[0][8:10]) if fast else 0.0

    def close(self): self.v.close(); self.s.close()


@sitl
def test_missing_mast_compass_blocks_arming():
    """COMPASS_PRIO1_ID names the mast compass. With only other compasses found, the boat must refuse to arm, not use the board's own."""
    with Sitl('roboboat', ['roboboat.param'], Env(), instance=158, scripts=('roboboat_guard.lua',), overrides={'COMPASS_PRIO1_ID': 855305}) as s:
        s.boat.held = True; s.connect(); s.run(40); s.stick(ch6=1000); s.run(1); s.stick(ch5=2000); s.run(4)
        assert not s.armed() and s.said('Compass'), s.events[-6:]


@pytest.fixture
def rig():
    r = Rig(); yield r; r.close()


@sitl
def test_each_axis_moves_the_boat_the_right_way(rig):
    """+surge forward, +sway to starboard, +yaw clockwise. Prints the motor table used in the wiring sheet."""
    s, b = rig.s, rig.s.boat
    for i, name in ((2, 'yaw'), (1, 'sway'), (0, 'surge')):
        for sign, sec in ((1, 2), (-1, 4)):
            rig.drive(Command(**{name: .3 * sign}), sec)
            true, n = (b.u, b.v, b.r), rig.v.state(); est = (n.u, n.v, n.r)
            print(f'{name:5s} {sign * .3:+.1f}: ' + ' '.join(f'{m} {p}' for m, p in zip(MOTORS, rig.pwm())), ' u %+.2f v %+.2f r %+.2f' % true)
            assert sign * true[i] > .2
            assert max(abs(true[j]) for j in range(3) if j != i) < .35 * abs(true[i]), 'axes are coupled'
            assert abs(est[i] - true[i]) < .25, 'driver velocity disagrees with truth'
        rig.drive(Command(**{name: .3}), 1.5); rig.drive(Command(), 5)
    n = rig.v.state()
    assert n.nav_ok and n.mode == Mode.AUTO and 14 < n.battery_v < 17.5
    assert math.hypot(n.x - b.x, n.y - b.y) < .5 and abs(math.sin((n.psi - b.psi) / 2)) < .05


@sitl
def test_axes_keep_their_sense_in_every_combination(rig):
    """ArduRover's default PILOT_STEER_TYPE reverses yaw as soon as surge is negative."""
    b = rig.s.boat; b.held = True; rig.drive(Command(), 2)
    for x, y, n in itertools.product((-.25, .25), repeat=3):
        rig.drive(Command(x, y, n), .8)
        X, Y, N = (sum((q * abs(q)) * g[i] for q, g in zip(b.s, b.geo)) for i in range(3))
        assert X * x > 0 and Y * y > 0 and N * n > 0, f'command {x, y, n} gave force signs {X:.2f} {Y:.2f} {N:.2f}'


@sitl
def test_thrust_is_proportional_to_command(rig):
    b = rig.s.boat; b.held = True; out = {}
    for c in (.1, .25, .5, .75, 1.0):
        rig.drive(Command(surge=c), 1.5); x = b.s[0]; out[c] = .25 * abs(x) + .75 * x * x
    print('surge command -> fraction of full thrust', {k: round(q, 3) for k, q in out.items()})
    assert all(abs(q - c) < .04 for c, q in out.items())


@sitl
def test_killing_the_companion_process_stops_the_boat(rig):
    s = rig.s; rig.v.close()
    code = ('import time; from helm.drivers.mavlink import MavlinkVehicle; from helm.types import Command\n'
            f'v = MavlinkVehicle("udpin:127.0.0.1:{s.companion_port}", {HOME!r})\n'
            'while True: v.command(Command(surge=.35)); time.sleep(.1)')
    p = subprocess.Popen([sys.executable, '-c', code], env={**os.environ, 'PYTHONPATH': str(SOFTWARE)})
    try:
        assert s.run_until(lambda: s.boat.u > 1.5, 25), 'boat never moved'
        p.send_signal(signal.SIGKILL); p.wait(); t0, u0 = s.t, s.boat.u
        s.run(15); cut, stop, dist = rig.stopping(t0)
        print(f'SIGKILL at {u0:.1f} m/s: thrusters neutral after {cut:.2f} s, boat below 0.2 m/s after {stop:.1f} s and {dist:.1f} m')
        assert cut < 1.0 and rig.neutral()
    finally:
        if p.poll() is None: p.kill()


@sitl
def test_hung_mission_loop_stops_the_boat(rig):
    rig.drive(Command(surge=.8), 4); t0 = rig.s.t
    rig.s.run(5); cut, *_ = rig.stopping(t0)
    print(f'no command(): thrusters neutral after {cut:.2f} s')
    assert cut < .8 and rig.neutral()
    lamp = rig.s.bridge.pwm[7]; print('mode lamp 5 s later', lamp); assert lamp == 1500, 'a hung program must not keep the green lamp on'
    rig.drive(Command(surge=.3), 1); assert rig.s.bridge.pwm[7] == 2000 and not rig.neutral()      # loop alive again


@sitl
def test_program_restarted_in_mid_run_waits_for_the_pilot(rig):
    s = rig.s; go = Command(surge=.5); rig.drive(go, 1); assert not rig.neutral(); rig.v.close()
    rig.v = v = MavlinkVehicle(f'udpin:127.0.0.1:{s.companion_port}', HOME, need_handover=True)
    assert v.attitude() is None
    rig.drive(go, 3); assert rig.neutral() and v.mode() == Mode.KILLED
    t, roll, pitch = v.attitude(); assert 0 <= v.clock() - t < .3 and abs(roll) < .2 and abs(pitch) < .2
    s.stick(ch7=1000); rig.drive(go, 1); assert v.mode() == Mode.MANUAL and rig.neutral()
    s.stick(ch7=2000); rig.drive(go, 1); assert v.mode() == Mode.AUTO and not rig.neutral()


@sitl
def test_pilot_always_wins(rig):
    """With the computer still shouting full surge: ch7 low gives the sticks, HOLD gives neutral, disarm gives neutral."""
    s, full = rig.s, Command(surge=1.0)
    rig.drive(full, 3); assert rig.pwm()[0] > 1700
    s.stick(ch7=1000, ch3=1300); t0 = s.t; rig.drive(full, 2)
    took = next(r[0] for r in rig.log if r[0] > t0 and all(p < 1500 for p in r[1:5])) - t0
    print(f'ch7 low: sticks live after {took:.2f} s'); assert took < .6 and rig.v.mode() == Mode.MANUAL
    assert all(p < 1450 for p in rig.pwm())
    s.stick(ch7=2000, ch3=1500); rig.drive(full, 2); assert rig.pwm()[0] > 1700
    s.stick(ch6=1500); t0 = s.t; rig.drive(full, 3); cut, *_ = rig.stopping(t0)
    print(f'mode switch to HOLD: neutral after {cut:.2f} s'); assert cut < .8 and rig.v.mode() == Mode.KILLED and rig.neutral()
    s.stick(ch6=1000); rig.drive(full, 2); assert rig.pwm()[0] > 1700
    s.stick(ch5=1000); t0 = s.t; rig.drive(full, 3); cut, *_ = rig.stopping(t0)
    print(f'disarm switch: neutral after {cut:.2f} s'); assert cut < .8 and not s.armed()


@sitl
def test_transmitter_loss_stops_the_boat_while_the_computer_steers(rig):
    s, full = rig.s, Command(surge=.8)
    rig.drive(full, 3); s.radio_loss(); t0 = s.t; rig.drive(full, 5); cut, *_ = rig.stopping(t0)
    print(f'radio dead: neutral after {cut:.2f} s, mode {s.mode_now()}')
    assert cut < 1.8 and s.mode_now() == 'HOLD' and rig.neutral() and s.said('RC LINK LOST')
    s.radio_loss(False); rig.drive(full, 3)
    assert rig.neutral(), 'must not restart by itself when the radio returns'


@sitl
def test_ardupilot_alone_misses_a_dead_transmitter_during_overrides():
    """Why roboboat_guard.lua exists. If this ever fails, ArduPilot has fixed it and the script can go."""
    r = Rig(scripts=())
    try:
        r.drive(Command(surge=.8), 3); r.s.radio_loss(); r.drive(Command(surge=.8), 5)
        print('without the guard, 5 s after transmitter loss:', r.pwm(), r.s.mode_now())
        assert not r.neutral() and r.s.mode_now() == 'MANUAL'
    finally: r.close()


@sitl
def test_payload_outputs(rig):
    out = lambda: list(rig.s.bridge.pwm[4:7])
    def go(p, sec):
        end = rig.s.t + sec
        while rig.s.t < end: rig.v.command(Command()); rig.v.payload(p); rig.s.run(.1)
    go(PayloadCommand(), 1.5); assert out() == [1500, 1000, 1000]
    go(PayloadCommand(pump=True, nozzle_pan=math.pi / 4), 1); assert out() == [1833, 1000, 2000]      # 270 degree servo
    go(PayloadCommand(drop_ball=True), 3)
    assert sum(1 for a, b in zip(rig.log, rig.log[1:]) if a[6] < 1500 < b[6]) == 1, 'one ball per rising edge'
    go(PayloadCommand(pump=True), 1); assert out()[2] == 2000
    rig.v.close(); rig.s.run(4); assert out()[2] == 1000, 'pump must stop when the computer goes silent'


@sitl
def test_mode_lamp_on_s8_follows_the_real_mode(rig):
    """1500 us = amber (a person steers), 2000 us = green (the boat can move by itself). The kill board switches at 1800 us."""
    s, v = rig.s, rig.v; lamp = lambda: s.bridge.pwm[7]
    rig.drive(Command(), 2); assert v.mode() == Mode.AUTO and lamp() == 2000
    s.stick(ch7=1000); rig.drive(Command(), 1); assert v.mode() == Mode.MANUAL and lamp() == 1500          # pilot takes over
    s.stick(ch7=2000); rig.drive(Command(), 1); assert lamp() == 2000
    s.stick(ch6=1500); rig.drive(Command(), 1); assert lamp() == 1500                                      # HOLD
    s.mode('LOITER'); rig.drive(Command(), 1); assert lamp() == 2000                                       # autopilot drives by itself
    s.stick(ch6=1000); rig.drive(Command(), 1); assert lamp() == 2000
    s.stick(ch5=1000); rig.drive(Command(), 1); assert lamp() == 1500                                      # disarmed
    s.stick(ch5=2000); rig.drive(Command(), 1); assert lamp() == 2000
    v.close(); s.run(4); assert lamp() == 1500                                                             # computer gone: sticks are live
    s.m.mav.command_int_send(1, 1, 0, mav.MAV_CMD_SCRIPTING, 0, 0, mav.SCRIPTING_CMD_STOP, 0, 0, 0, 0, 0, 0)
    s.run(2); assert lamp() == 2000                                                                        # script stopped: fail to "autonomous"


@sitl
def test_no_self_start_after_a_power_cut(rig):
    """KILL_OK low, then high again: the driver stays quiet until ch7 is cycled."""
    s = rig.s; on = [True]; rig.v.close()
    rig.v = v = MavlinkVehicle(f'udpin:127.0.0.1:{s.companion_port}', HOME, power=lambda: on[0])
    go = Command(surge=.5); rig.drive(go, 3); assert not rig.neutral()
    on[0] = False; rig.drive(go, 1); assert rig.neutral() and v.mode() == Mode.KILLED
    on[0] = True; rig.drive(go, 2); assert rig.neutral() and v.mode() == Mode.KILLED
    s.stick(ch7=1000); rig.drive(go, 1); s.stick(ch7=2000); rig.drive(go, 1); assert not rig.neutral() and v.mode() == Mode.AUTO
