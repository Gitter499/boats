"""The real on-board program (helm/run.py, its own process) on the real ArduRover firmware (SITL), with a simulated camera and course.

    with Onboard('safe_passage', 'core', seed=3) as b:
        b.start(); b.hand_over(); b.run(60); print(b.score())

This process plays everything outside the computer: water, wind, buoys, camera, pilot with transmitter, judge, and the shore relay
with RoboCommand behind it. The two processes only share UDP sockets that stand for the serial cable, the camera and the Wi-Fi.
"""
from __future__ import annotations
import json
import math
import os
import pickle
import select
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
import yaml

from ardupilot.sitl import Env, Sitl
from helm.comms import LocalFrame, load_config
from helm.mission.config import ROOT, load
from helm.types import PayloadCommand, TaskId, Tier
from ocs.relay import Relay
from sim.referee import Referee
from sim.sensors import SimDetector
from sim.world import World

CAMERA_PORT = 47710
ORIGIN = (36.8585, -76.3480)


class SocketDetector:
    """Runs in the on-board program instead of the camera process (python -m helm.run --detector sim.onboard:SocketDetector)."""

    def __init__(self, cfg: dict):
        self.last_frame_t = -math.inf
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('127.0.0.1', int(os.environ.get('SIM_CAMERA_PORT', CAMERA_PORT))))
        self.sock.setblocking(False)

    def poll(self):
        out = []
        while True:
            try:
                self.last_frame_t, dets = pickle.loads(self.sock.recv(65000))
            except BlockingIOError:
                return out
            out += dets

    def attitude(self, t, roll, pitch) -> None:
        pass

    def close(self) -> None:
        self.sock.close()


class Cable(threading.Thread):
    """The serial cable between autopilot and computer, which can be pulled."""

    def __init__(self, autopilot_port: int, computer_port: int):
        super().__init__(daemon=True)
        self.a, self.b = (socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in 'ab')
        self.a.bind(('127.0.0.1', autopilot_port))
        self.b.connect(('127.0.0.1', computer_port))
        self.a.setblocking(False), self.b.setblocking(False)
        self.pulled = self.stop = False
        self.start()

    def run(self) -> None:
        autopilot = None
        while not self.stop:
            for s in select.select([self.a, self.b], [], [], 0.2)[0]:
                try:
                    data, who = s.recvfrom(65000)
                    if s is self.a:
                        autopilot = who
                    if self.pulled:
                        continue
                    if s is self.a:
                        self.b.send(data)
                    elif autopilot:
                        self.a.sendto(data, autopilot)
                except (ConnectionRefusedError, BlockingIOError):    # the program is not running
                    pass
        self.a.close(), self.b.close()


class _Truth:
    """What the sensor and referee models need to know about the boat."""
    t = x = y = psi = 0.0


class Onboard:
    def __init__(self, task, tier=Tier.CORE, seed: int = 0, wind: float = 6.0, instance: int = 140, layout=None, extra=(), workdir=None):
        self.cfg, self.veh = load(), _Truth()
        self.world = w = World(self.cfg, seed, task, tier, wind, layout)
        self.ref = Referee(self.cfg, w, np.random.default_rng(seed + 1))
        self.camera = SimDetector(self.cfg, w, self.veh, np.random.default_rng(seed + 2))
        self.camera_on = True
        self.frame, self.dir = LocalFrame(*ORIGIN), Path(workdir or tempfile.mkdtemp(prefix='onboard_'))
        self.x0, self.y0, psi = w.start
        self._cam = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.port = CAMERA_PORT + instance
        self.proc, self.extra, self._k = None, extra, 0
        self.track: list = []                                    # t, x, y, psi, u, v, four thruster pulses
        # shore side
        self.comms = load_config(backend='loopback', boat_link={'relay_host': '127.0.0.1', 'port': 47800 + instance, 'resend_s': 0.25, 'key': 'k'},
                                 relay={'journal': '', 'status_http': '', 'ntp_host': ''})
        self.relay, self._shore = Relay(self.comms), True
        self._shore_thread = threading.Thread(target=self._relay, daemon=True)
        self._shore_thread.start()
        self._files()
        self.s = Sitl('roboboat', ['roboboat.param'], Env(wind=wind, wind_dir=math.degrees(w.wind_from), chop=0.2, seed=seed),
                      home=self.frame.to_latlon(self.x0, self.y0), heading=math.degrees(psi) % 360, speedup=10, instance=instance,
                      scripts=('roboboat_guard.lua',), hook=self._step)
        self.s.heartbeat_ch, self.s.boat.held = 12, True
        self.cable = Cable(self.s.companion_port, 47600 + instance)

    def __enter__(self): return self

    def __exit__(self, *_): self.close()

    # -- things around the boat ------------------------------------------------------------------------------------------
    def _files(self) -> None:
        w, f = self.world, self.frame
        ll = lambda p: [float(v) for v in f.to_latlon(*p)]
        course = {'origin': list(ORIGIN), 'fence': [ll((w.bounds[0], w.bounds[2])), ll((w.bounds[1], w.bounds[3]))]}
        plain = lambda v: v.value if hasattr(v, 'value') else [float(k) for k in v] if isinstance(v, (tuple, list)) else float(v)
        for s in w.scenes:
            course[s.task.value] = {**{k: ll(v) if k.endswith('_hint') else plain(v) for k, v in s.brief.items() if k not in ('field_psi', 'area_psi', 'dock_heading')},
                                    **{f'{k}_deg': math.degrees(s.brief[k]) for k in ('field_psi', 'area_psi', 'dock_heading') if k in s.brief}}
        (self.dir / 'course.yaml').write_text(yaml.safe_dump(course))
        (self.dir / 'comms.yaml').write_text(yaml.safe_dump(self.comms))
        self.tiers = [f'mission.tier.{s.task.value}={s.tier.value}' for s in w.scenes if s.task.value in self.cfg['mission']['tier']]

    def _relay(self) -> None:
        while self._shore:
            self.relay.step()
            time.sleep(0.05)

    def _step(self, s, b) -> None:
        """400 times per simulated second, in the physics thread."""
        self._k += 1
        if self._k % 20:
            return
        v, w, pwm = self.veh, self.world, s.bridge.pwm
        v.t, v.x, v.y, v.psi = b.t, self.x0 + b.x, self.y0 + b.y, b.psi
        if not b.held:
            w.step(0.05, (v.x, v.y, v.psi))
            pay = PayloadCommand(pwm[6] > 1500, math.radians((pwm[4] - 1500) * 270 / 2000) if pwm[4] else 0.0, pwm[5] > 1500)
            self.ref.step(0.05, v.x, v.y, v.psi, pay)
        self.track.append((b.t, v.x, v.y, v.psi, b.u, b.v, *pwm[:4]))
        if self._k % 40 == 0 and self.camera_on and self.proc:
            now = time.monotonic()                               # the on-board program lives in real time
            for d in (dets := self.camera.poll()):
                d.t = now - (v.t - d.t) / s.speedup
            self._cam.sendto(pickle.dumps((now - (v.t - self.camera.last_frame_t) / s.speedup, dets)), ('127.0.0.1', self.port))

    # -- the program ---------------------------------------------------------------------------------------------------------
    def start(self) -> None:
        """Autopilot ready and armed, in real time, program running, ch7 still low."""
        s = self.s
        s.wait_ready()
        s.stick(ch6=1000, ch7=1000)
        s.run(1)
        s.stick(ch5=2000)
        assert s.run_until(s.armed, 5), s.events[-4:]
        s.param('SIM_SPEEDUP', 1)
        s.speedup = 1
        s.run(1)
        self.launch()

    def launch(self) -> None:
        self.out = open(self.dir / 'helm.out', 'a')
        cmd = [sys.executable, '-m', 'helm.run', '--course', self.dir / 'course.yaml', '--comms', self.dir / 'comms.yaml', '--logs', self.dir / 'logs',
               '--detector', 'sim.onboard:SocketDetector', *self.extra,
               '--set', f'onboard.autopilot=udpin:127.0.0.1:{self.cable.b.getpeername()[1]}', 'onboard.kill_ok_gpio=null', *self.tiers]
        self.proc = subprocess.Popen([str(c) for c in cmd], cwd=ROOT, stdout=self.out, stderr=subprocess.STDOUT,
                                     env={**os.environ, 'PYTHONPATH': str(ROOT), 'PYTHONUNBUFFERED': '1', 'SIM_CAMERA_PORT': str(self.port)})

    def said(self) -> str:
        return (self.dir / 'helm.out').read_text()

    def hand_over(self) -> None:
        self.s.boat.held = False
        self.s.stick(ch7=1000)
        self.s.run(0.5)
        self.s.stick(ch7=2000)

    def run(self, seconds: float, until=lambda: False) -> bool:
        return self.s.run_until(until, seconds)

    def pwm(self): return self.s.bridge.pwm[:4]

    def lamp(self) -> str:
        """What the kill board shows: green = the boat may move by itself."""
        return 'green' if self.s.bridge.pwm[7] >= 1800 else 'amber'

    def speed(self) -> float: return math.hypot(self.s.boat.u, self.s.boat.v)

    def neutral(self) -> bool: return all(abs(p - 1500) < 2 for p in self.pwm())

    def busy_after(self, t0: float) -> float:
        """Seconds from t0 until the thrusters are neutral for good."""
        late = [r[0] for r in self.track if r[0] >= t0 and any(abs(p - 1500) > 2 for p in r[6:10])]
        return late[-1] - t0 if late else 0.0

    def tasking(self, kind: str, x=None, y=None, **fields) -> None:
        d = {'seq': fields.pop('seq', 1), 'kind': kind, 'ack': True, **fields}
        if x is not None:
            d['lat'], d['lon'] = self.frame.to_latlon(x, y)
        self.relay.rc.transport.push(json.dumps(d).encode())

    def at_server(self, kind: str) -> list:
        return [m['body'] for _, b in self.relay.rc.transport.sent if (m := json.loads(b))['body']['kind'] == kind]

    def score(self, k: int = 0):
        return self.ref.score(self.world.scenes[k])

    def logs(self) -> list:
        return sorted((self.dir / 'logs').glob('*.gz'))

    def close(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(8)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.cable.stop = True
        self.cable.join(1.0)
        self.s.close()
        self._shore = False
        self._shore_thread.join(1.0)
        self.relay.close()
