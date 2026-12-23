"""The program on the RoboBoat's computer. systemd starts it at power-on (deploy/helm.service), nobody has to log in.

    python -m helm.run             run until stopped
    python -m helm.run --check     try every device for 15 s, list what is wrong, exit code 0 = ready

It starts harmless and stays so until a person hands over: thrusters move only while the autopilot is armed in MANUAL mode AND the pilot
has switched ch7 from low to high since this program started. ArduRover's GUIDED mode is not used, because it cannot drive sideways.
What stops the boat, fastest first:
    pilot flips ch7                sticks live, whatever this program sends (autopilot, RC7_OPTION)
    loop hangs or program dies     no fresh command for 0.4 s: neutral. Its MAVLink heartbeat stops too, so the lamp turns amber
    camera or navigation fails     hold station / neutral, until it is back (helm/mission/safety.py)
    battery low, time used up      the mission ends, the boat drives to the home point; battery empty: it stops where it is
A hung or crashed program is restarted by systemd and then waits for the pilot again.
"""
from __future__ import annotations
import argparse
import importlib
import math
import os
import signal
import socket
import subprocess
import time
from pathlib import Path

import yaml

from helm.comms import BoatLink, LocalFrame, load_config
from helm.mission.config import ROOT, load, override
from helm.mission.executive import MissionExecutive
from helm.mission.loop import AutonomyLoop
from helm.runlog import RunLog, pack, pack_inputs
from helm.types import Command, PayloadCommand, TaskId


class BoatClock:
    now = staticmethod(time.monotonic)


def load_course(path, frame=None) -> tuple:
    """course.yaml -> (origin frame, fence in local metres, {task: brief in local metres and radians}, home point or None)"""
    raw = yaml.safe_load(Path(path).read_text())
    frame = LocalFrame(*raw.pop('origin'))
    (x0, y0), (x1, y1) = (frame.to_local(*c) for c in raw.pop('fence'))
    home = frame.to_local(*raw.pop('home')) if raw.get('home') else None
    raw.pop('home', None)
    if 'sprint' in raw and raw['sprint'].get('target_color') not in ('red', 'green', 'blue', 'black'):
        raise SystemExit(f'{path}: sprint needs target_color: red, green, blue or black')
    briefs = {}
    for task, b in raw.items():
        briefs[TaskId(task)] = {k.removesuffix('_deg'): frame.to_local(*v) if k.endswith('_hint') else math.radians(v) if k.endswith('_deg') else v
                                for k, v in b.items()}
    return frame, (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)), briefs, home


def make_executive(cfg: dict, fence, briefs: dict, home=None) -> MissionExecutive:
    m = cfg['mission']
    plan = [(TaskId(t), m['tier'][t], briefs[TaskId(t)]) for t in m['order'] if TaskId(t) in briefs]
    idle = None
    if TaskId.DELIVERY in briefs:                                # look around the vessels while there is nothing else to do
        from helm.mission.delivery import Patrol
        idle = lambda c, k: Patrol(c, k, briefs[TaskId.DELIVERY])
    ex = MissionExecutive(cfg, plan, fence, idle, home)
    ex.survey.update(briefs)
    return ex


def notify(text: str) -> None:
    """Tell systemd. Does nothing when started by hand."""
    if path := os.environ.get('NOTIFY_SOCKET'):
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.sendto(text.encode(), '\0' + path[1:] if path[0] == '@' else path)


def kill_ok(pin):
    """The kill board's 'main power is on' wire. The pull-down makes a broken wire read as 'power off'."""
    if pin is None:
        return None
    from gpiozero import DigitalInputDevice
    wire = DigitalInputDevice(pin, pull_up=False)
    return lambda: bool(wire.value)


def cpu_temp() -> float:
    try:
        return int(Path('/sys/class/thermal/thermal_zone0/temp').read_text()) / 1000
    except (OSError, ValueError):
        return math.nan


class Boat:
    """Everything that is opened at the start and closed at the end."""

    def __init__(self, a):
        self.cfg = cfg = override(load(a.config), a.set)
        see = yaml.safe_load(Path(a.perception).read_text())
        if a.detector is None:                                   # the real camera: its geometry, and the tracker limits that belong to it
            cfg['camera'], cfg['tracker'] = {**cfg['camera'], **see['camera']}, {**cfg['tracker'], **see['tracker']}
        self.frame, fence, briefs, home = load_course(a.course)
        self.comms, self.o = load_config(a.comms), cfg['onboard']
        clock, git = BoatClock(), subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        from helm.drivers.mavlink import MavlinkVehicle
        self.vehicle = MavlinkVehicle(self.o['autopilot'], (self.frame.lat0, self.frame.lon0), clock.now, self.o['baud'],
                                      power=kill_ok(self.o['kill_ok_gpio']), need_handover=True,
                                      pan={**self.o['nozzle_servo'], 'max_deg': cfg['design']['payload']['nozzle_pan_deg']})
        if a.detector:
            module, name = a.detector.split(':')
            self.detector = getattr(importlib.import_module(module), name)(cfg)
        else:
            from helm.perception.worker import DetectorProcess
            self.detector = DetectorProcess(see)
        self.link = BoatLink(self.comms, self.frame, clock)
        self.ears, self.deaf = None, False
        if cfg['mission']['tier']['sprint'] != 'core' and TaskId.SPRINT in briefs:
            self.deaf = not see['acoustics'].get('device')
            if not self.deaf:
                from helm.acoustics.source import PingerListener
                self.ears = PingerListener(see['acoustics'], clock.now)
        self.exec = make_executive(cfg, fence, briefs, home)
        self.loop = AutonomyLoop(cfg, clock, self.vehicle, self.detector, self.exec, self.link, self._ping if self.ears else None, strict=False)
        self.log = RunLog(a.logs or ROOT / self.o['log_dir'], {'cfg': cfg, 'origin': [self.frame.lat0, self.frame.lon0], 'fence': fence,
                                                               'briefs': briefs, 'home': home, 'git': git, 'wall': time.time(), 't': clock.now()}, self.o['min_free_gb'])
        self.late = 0                                            # ticks that started more than half a period late
        self._said: dict = {}

    def _ping(self) -> tuple:
        new = self.ears.poll()
        return (new[-1].bearing, new[-1].snr_db) if new else (None, 0.0)

    def tick(self) -> None:
        if att := self.vehicle.attitude():
            self.detector.attitude(*att)
        i = self.loop.read()
        cmd, pay = self.loop.decide(i)
        self.loop.act(cmd, pay)
        self.log.write({'in': pack_inputs(i), 'cmd': pack(cmd), 'pay': pack(pay), 'state': self.exec.label, 'verdict': self.exec.verdict.value,
                        'reports': [pack(r) for r in self.loop.reports if r.kind != 'heartbeat']})
        self._say('task', self.exec.label)
        self._say('safety', f'{self.exec.verdict.value} {self.exec.safety.reason}'.strip())

    def problems(self) -> list[str]:
        """What a person should know. Nothing here moves or stops the boat; helm/mission/safety.py does that."""
        now, out, why = time.monotonic(), [], ''
        if (age := now - self.detector.last_frame_t) > 1.0:
            out.append('no camera picture yet' if math.isinf(age) else 'camera silent')
        if not self.vehicle.state().nav_ok:
            why = getattr(self.vehicle, 'why', '') or 'no data from the autopilot'
            out.append(f'navigation: {why}')
        if not self.link.connected():
            out.append('no link to the shore relay')
        if self.ears and not self.ears.reader.ok(now):
            out.append(f'hydrophones silent {self.ears.reader.error}'.strip())
        if self.deaf:
            out.append('sprint above core needs hydrophones: set acoustics.device in perception.yaml')
        if (temp := cpu_temp()) > self.o['hot_c']:
            out.append(f'computer is hot, {temp:.0f} C')
        if self.log.problem:
            out.append(self.log.problem)
        if self.loop.faults:
            out.append(f'{len(self.loop.faults)} program error(s), see the journal')
        return out

    def health(self) -> None:
        found = self.problems()
        self.log.write({'health': {'t': time.monotonic(), 'problems': found, 'cpu_c': cpu_temp(), 'load': os.getloadavg()[0], 'late': self.late,
                                   'detector_s': getattr(self.detector, 'busy_s', 0.0),
                                   'camera_restarts': getattr(self.detector, 'restarts', 0), 'log_lost': self.log.lost}})
        self._say('problems', ', '.join(found) or 'none')
        while self._said.get('faults', 0) < len(self.loop.faults):
            print(self.loop.faults[self._said.get('faults', 0)][1], flush=True)
            self._said['faults'] = self._said.get('faults', 0) + 1

    def _say(self, what: str, text: str) -> None:
        if self._said.get(what) != text:
            self._said[what] = text
            print(f'{what}: {text}', flush=True)

    def close(self) -> None:
        self.vehicle.command(Command())                          # neutral, pump off, and time for it to go out on the wire
        self.vehicle.payload(PayloadCommand())
        time.sleep(0.15)
        for x in (self.vehicle, self.detector, self.ears, self.log):
            if x is not None:
                x.close()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    c = ROOT / 'config'
    p.add_argument('--config', default=c / 'roboboat.yaml')
    p.add_argument('--course', default=c / 'course.yaml')
    p.add_argument('--perception', default=c / 'perception.yaml')
    p.add_argument('--comms', default=c / 'comms.yaml')
    p.add_argument('--logs', help='directory of the run logs')
    p.add_argument('--detector', metavar='MODULE:CLASS', help='replacement for the camera, for tests on the desk')
    p.add_argument('--set', nargs='+', default=[], metavar='KEY=VALUE', help='override values of roboboat.yaml')
    p.add_argument('--check', action='store_true', help='try every device for 15 s and report')
    a = p.parse_args(argv)
    stop = []
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: stop.append(1))
    boat = Boat(a)
    period, n = boat.loop.period, 0
    start = due = time.monotonic()
    try:
        while not stop and not (a.check and due - start > 15.0):
            boat.tick()
            if n % boat.cfg['rate_hz'] == 0:
                boat.health()
            notify('READY=1\nWATCHDOG=1')                        # only from here: a hung loop is not alive
            n, due = n + 1, due + period
            wait = due - time.monotonic()
            if wait < -period / 2:
                boat.late += 1
                due = time.monotonic()                           # do not try to catch up
            else:
                time.sleep(max(wait, 0.0))
        left = boat.problems()
    finally:
        notify('STOPPING=1')
        boat.close()
    if a.check:
        print('READY' if not left else 'NOT READY: ' + ', '.join(left))
    return int(bool(a.check and left))


if __name__ == '__main__':
    raise SystemExit(main())
