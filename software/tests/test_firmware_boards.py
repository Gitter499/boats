"""rx.cpp and tx.cpp unmodified, running against each other on stub hardware (firmware/estop/test/host) in virtual time.

Times are measured at the pins: from the operator's action at the transmitter to the last edge on the contactor driver
pin, then through a circuit model of the charge pump to the moment the MOSFET is off.
"""
import ctypes
import math
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ESTOP = Path(__file__).parents[2] / 'firmware' / 'estop'
pytestmark = pytest.mark.skipif(not shutil.which('g++'), reason='g++ not installed')
COIL, PRECHARGE, RESET, AUTOPILOT, ESTOP_MV, BUS_MV = 47, 48, 6, 7, 4, 5
RED, AMBER, GREEN, POWER_OUT = 38, 39, 40, 41
STOP_DRIVE, STOP_SENSE, VBAT, LED_GREEN = 4, 5, 1, 38


@pytest.fixture(scope='session')
def build(tmp_path_factory):
    d = tmp_path_factory.mktemp('boards')
    subprocess.run([sys.executable, ESTOP / 'tools' / 'pair.py', d / 'secrets.h'], check=True, capture_output=True)
    libs = {}

    def get(board, boat):
        if (board, boat) not in libs:
            so = d / f'{board}{boat}.so'
            subprocess.run(['g++', '-std=c++17', '-O1', '-shared', '-fPIC', '-Wall', f'-DBOAT={boat}', '-I', ESTOP / 'include', '-I', d, '-I', ESTOP / 'test/host',
                            '-o', so, ESTOP / f'src/{board}.cpp', ESTOP / 'test/host/host.cpp'], check=True)
            libs[board, boat] = so.read_bytes()
        copy = d / f'{board}{boat}_{len(list(d.iterdir()))}.so'      # a fresh copy per test = fresh firmware state
        copy.write_bytes(libs[board, boat])
        lib = ctypes.CDLL(str(copy))
        for f in ('h_text', 'h_screen'):
            getattr(lib, f).restype = ctypes.c_char_p
        for f in ('h_edges', 'h_last_edge', 'h_airtime'):
            getattr(lib, f).restype = ctypes.c_uint32
        lib.h_deliver.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_float]
        return lib
    return get


class Rig:
    STEP = 125                                                # us per pass of loop()

    def __init__(self, build, boat=1, seed=1, base_ms=0, loss=0.0):
        self.rx, self.tx, self.us, self.rng, self.loss = build('rx', boat), build('tx', boat), 0, random.Random(seed), loss
        self.tx_on = self.rx_on = True
        self.air = []                                         # (end_us, start_us, src, dst, frame)
        self.ap_us, self.ap_hung, self.ap_phase = 0, False, 0
        self.rx.h_seed(seed * 7919, base_ms), self.tx.h_seed(seed * 104729, base_ms)
        self.rx.h_mv(BUS_MV, round(14000 * 22 / 502)) if boat == 1 else None
        self.rx.h_mv(ESTOP_MV, round(12000 * 22 / 122)), self.tx.h_mv(VBAT, round(4000 / 4.9))
        self.rx.h_force(RESET, 1)
        self.tx.h_wire(STOP_SENSE, STOP_DRIVE)
        self.rx.h_setup(), self.tx.h_setup()

    def step(self):
        self.us += self.STEP
        if self.ap_us and self.us % 20000 == 0:               # 50 Hz servo signal
            self.rx.h_edge(AUTOPILOT, 1, self.us)
            if not self.ap_hung:                              # the supervisor script moves its pulse by 50 us on every pass
                self.ap_phase = self.us // 100000 % 2 * 50
            self._fall = self.us + self.ap_us + (self.ap_phase if self.ap_us >= 1300 else 0)
        if getattr(self, '_fall', None) and self.us >= self._fall:
            self.rx.h_edge(AUTOPILOT, 0, self._fall)
            self._fall = None
        for end, start, src, dst, data in [a for a in self.air if a[0] <= self.us]:
            self.air.remove((end, start, src, dst, data))
            alive = self.tx_on if src is self.tx else self.rx_on
            if alive:
                src.h_tx_done()
            if alive and dst.h_listening(start) and self.rng.random() >= self.loss:
                dst.h_deliver(data, len(data), -70.0)
        for on, me, other in ((self.tx_on, self.tx, self.rx), (self.rx_on, self.rx, self.tx)):
            if on:
                me.h_loop(self.us)
                buf = ctypes.create_string_buffer(64)
                if n := me.h_sent(buf):
                    self.air.append((self.us + me.h_airtime() + 300, self.us + 300, me, other, buf.raw[:n]))

    def run(self, ms):
        for _ in range(round(ms * 1000 / self.STEP)):
            self.step()

    def driving(self, pin=COIL):
        """The pump is being fed: an edge within the last 2 ms."""
        return self.rx.h_edges(pin) > 0 and self.us - self.rx.h_last_edge(pin) < 2000

    def reset(self, ms=1100):
        self.rx.h_force(RESET, 0), self.run(ms), self.rx.h_force(RESET, 1), self.run(100)

    def arm(self):
        self.run(1500), self.reset(), self.run(1200)               # precharge takes 1 s
        assert self.driving(), self.rx.h_text()
        return self

    def cut_ms(self, action, limit=1500):
        """Milliseconds from action() to the last edge on the contactor driver."""
        t0 = self.us
        action()
        self.run(limit)
        assert not self.driving()
        return (self.rx.h_last_edge(COIL) - t0) / 1000


def test_arm_status_and_lamps(build):
    r = Rig(build)
    r.run(3000)
    assert not r.driving() and r.rx.h_level(RED) and b'PRESS RESET' in r.tx.h_screen() and b'BOOT' in r.tx.h_screen()
    r.arm().run(2000)
    assert b'KILL,ON,-,ready' in r.rx.h_text() and b'POWER ON' in r.tx.h_screen() and b'3.99V' in r.tx.h_screen()
    assert r.rx.h_level(POWER_OUT) and r.rx.h_level(AMBER) and not r.rx.h_level(RED) and r.tx.h_level(LED_GREEN)
    r.ap_us = 2000
    r.run(300)
    assert r.rx.h_level(GREEN) and not r.rx.h_level(AMBER)


def test_cut_times_at_the_pin(build):
    stop, dead = [], []
    for i in range(24):
        r = Rig(build, seed=i + 1, base_ms=0xFFFFFFFF - 2000 * i).arm()       # several runs cross the millis() wrap
        r.run(i * 47 % 1000)
        stop.append(r.cut_ms(lambda: r.tx.h_wire(STOP_SENSE, -1), 400))
        r = Rig(build, seed=i + 1).arm()
        r.run(i * 47 % 1000)
        dead.append(r.cut_ms(lambda: setattr(r, 'tx_on', False)))
    print(f'\nSTOP pressed to last edge: {min(stop):.0f}..{max(stop):.0f} ms; transmitter dead: {min(dead):.0f}..{max(dead):.0f} ms')
    assert max(stop) < 100 and 600 < min(dead) and max(dead) < 755


def test_stop_under_heavy_packet_loss(build):
    cut = [r.cut_ms(lambda: r.tx.h_wire(STOP_SENSE, -1)) for r in (Rig(build, seed=i).arm() for i in range(20)) if not setattr(r, 'loss', 0.5)]
    print(f'\nSTOP with 50 % packet loss: median {sorted(cut)[10]:.0f}, worst {max(cut):.0f} ms')
    assert max(cut) < 855


@pytest.mark.parametrize('fault', ['open wire', 'short to ground', 'short to 3.3 V'])
def test_stop_wiring_faults_read_as_stop(build, fault):
    r = Rig(build).arm()
    act = {'open wire': lambda: r.tx.h_wire(STOP_SENSE, -1), 'short to ground': lambda: r.tx.h_force(STOP_SENSE, 0),
           'short to 3.3 V': lambda: r.tx.h_force(STOP_SENSE, 1)}[fault]
    assert r.cut_ms(act, 400) < 100


def test_receiver_crash_red_button_and_latch(build):
    r = Rig(build).arm()
    t = r.us
    r.rx_on = False                                           # processor hangs with the pin in whatever state it was
    r.run(100)
    assert r.rx.h_last_edge(COIL) <= t
    r = Rig(build).arm()
    cut = r.cut_ms(lambda: r.rx.h_mv(ESTOP_MV, 0), 300)
    print(f'\nred button sensed and latched in {cut:.0f} ms (the coil current itself is broken at once)')
    assert cut < 50
    r.rx.h_mv(ESTOP_MV, 2160)
    r.run(3000)
    assert not r.driving() and b'RED BUTTON' in r.rx.h_text()  # twisting the button back does not restore power
    r.reset(), r.run(1200)
    assert r.driving()


def test_roboboat_precharges_and_refuses_a_shorted_bus(build):
    r = Rig(build)
    r.run(1500), r.reset(1040)
    assert r.driving(PRECHARGE) and not r.driving()
    r.run(1200)
    assert r.driving() and not r.driving(PRECHARGE)
    r = Rig(build)
    r.rx.h_mv(BUS_MV, 40)
    r.run(1500), r.reset(), r.run(1500)
    assert not r.driving() and r.rx.h_edges(COIL) == 0 and b'PRECHARGE' in r.rx.h_text()


def test_pep_needs_autopilot_permission_and_precharge(build):
    r = Rig(build, boat=2)
    r.run(1500), r.reset(), r.run(500)
    assert not r.driving() and not r.driving(PRECHARGE) and b'WAIT PILOT' in r.tx.h_screen()
    r.ap_us = 2000
    r.run(1000)
    assert r.driving(PRECHARGE) and not r.driving()
    r.rx.h_mv(BUS_MV, round(48000 * 22 / 502))
    r.run(1000)
    assert r.driving() and not r.driving(PRECHARGE)
    def restart():                                            # a person at the boat presses reset
        r.rx.h_mv(BUS_MV, 0), r.run(1500), r.reset(), r.run(1000), r.rx.h_mv(BUS_MV, round(48000 * 22 / 502)), r.run(1000)
        assert r.driving()
    cut = r.cut_ms(lambda: setattr(r, 'ap_us', 1000), 500)    # what pep_supervisor.lua sends when navigation is bad
    r.ap_us = 2000                                            # permission comes back: the boat must stay dead
    r.run(10000)
    assert not r.driving() and not r.driving(PRECHARGE) and b'AUTOPILOT' in r.rx.h_text()
    restart()
    hung = r.cut_ms(lambda: setattr(r, 'ap_hung', True), 700)  # autopilot program stopped, its timer repeats the last pulse
    r.ap_hung = False
    r.run(5000)
    assert not r.driving()
    restart()
    silent = r.cut_ms(lambda: setattr(r, 'ap_us', 0), 500)    # autopilot dead or wire off
    print(f'\npermission withdrawn: open in {cut:.0f} ms; autopilot silent: {silent:.0f} ms; autopilot hung: {hung:.0f} ms')
    assert cut < 100 and silent < 200 and hung < 500


KILL_BOARD = Path(__file__).parents[2] / 'shared' / 'electrical' / 'kill_board.yaml'
UNIT = {'nF': 1e-9, 'uF': 1e-6, 'k': 1e3, '': 1.0}


def value(parts, ref):
    x, unit = re.match(r'([\d.]+)\s*(nF|uF|k)?', parts[ref]['value']).groups()
    return float(x) * UNIT[unit or '']


def gate(level, T, vp, r_up, c_pump, c_store, r_bleed, state=(0.0, 0.0), dt=2e-6):
    """One gate drive of the kill board: the 2N3904 pulls the coupling capacitor down, r_up lifts it, two 1N4148 (0.55 V + 20 ohm)
    pass the charge to the gate, a 12 V zener limits it. vp(t) = board supply. -> [(t, gate V)], state"""
    vc, vg = state
    out = []
    for k in range(int(T / dt)):
        t = k * dt
        vs, rs = (0.1, 10.0) if level(t) else (vp(t), r_up)
        up, down = vs - vc - vg - 0.55, vs - vc + 0.55
        dv = (up if up > 0 else min(down, 0.0)) * (1 - math.exp(-dt / ((rs + 20) * c_pump)))
        vc += dv
        vg = min(12.0, vg + max(dv, 0.0) * c_pump / c_store - vg * dt / (r_bleed * c_store))
        out.append((t, vg))
    return out, (vc, vg)


@pytest.mark.parametrize('name, pump_c, store_c, bleed, r_up, sharing', [
    ('Q1', 'C4', 'C5', 'R7', 'R9', 2), ('Q2', 'C2', 'C3', 'R6', 'R9', 2), ('Q4 precharge', 'C6', 'C7', 'R12', 'R11', 1)])
def test_kill_board_gate_drive(name, pump_c, store_c, bleed, r_up, sharing):
    """The component values in shared/electrical/kill_board.yaml against what the firmware's 2 kHz square wave needs. Thresholds:
    IRLZ44N and 2N7000 are off below 1.0 V and fully on from 4.5 V."""
    parts = yaml.safe_load(KILL_BOARD.read_text())['parts']
    v = dict(r_up=value(parts, r_up) * sharing, c_pump=value(parts, pump_c), c_store=value(parts, store_c), r_bleed=value(parts, bleed))
    wave = lambda t: int(t * 4000) % 2
    for supply in (9.0, 12.0, 16.8):
        plug_in = max(g for _, g in gate(lambda t: 0, 0.02, lambda t: supply * min(1, t / 1e-3), **v)[0])
        run, state = gate(wave, 0.15, lambda t: supply, **v)
        off = [next(t for t, g in gate(lambda t: stuck, 0.3, lambda t: supply, state=state, **v)[0] if g < 1.0) for stuck in (0, 1)]
        stall = min(next(t for t, g in gate(lambda t: stuck, 0.3, lambda t: supply, state=state, **v)[0] if g < 3.0) for stuck in (0, 1))
        print(f'\n{name} at {supply:4.1f} V: gate {run[-1][1]:.1f} V; processor stuck low/high -> off in {off[0] * 1e3:.0f}/{off[1] * 1e3:.0f} ms; '
              f'rides through a {stall * 1e3:.0f} ms stall; plugging in the battery lifts the gate to {plug_in:.2f} V')
        assert plug_in < 1.0, f'{name} turns on when the battery is plugged in ({plug_in:.1f} V): make {pump_c} 22 nF, {store_c} 470 nF, {bleed} 47k'
        assert run[-1][1] > 4.5 and max(off) < 0.080 and stall > 0.008
