"""One tick of the boat: read, map, decide, act. The simulator, the real boat and the log replay run this same code."""
from __future__ import annotations
import traceback
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

from helm.control import PositionSmoother
from helm.mission.executive import MissionExecutive
from helm.perception import Tracker
from helm.types import Clock, Command, Context, Detection, Detector, NavState, PayloadCommand, Report, RoboCommandLink, TaskId, Tasking, Vehicle


@dataclass
class Inputs:
    """Everything one tick knows about the world. A list of these repeats a run exactly, see tools/debrief.py."""
    t: float
    nav: NavState
    detections: Sequence[Detection] = ()
    t_frame: Optional[float] = None              # capture time of the newest camera frame, None if the detector does not say
    bearing: Optional[float] = None              # of a ping completed since the last tick
    snr: float = 0.0
    taskings: Sequence[Tasking] = ()


class AutonomyLoop:
    def __init__(self, cfg: dict, clock: Clock, vehicle: Vehicle, detector: Detector, executive: MissionExecutive,
                 link: Optional[RoboCommandLink] = None, pinger: Optional[Callable[[], tuple]] = None, tracker=None, strict: bool = True):
        """pinger() -> (bearing or None, snr) of a ping completed since the last call (acoustics.PingerReceiver.feed), None in
        between: repeating a bearing would count it as new evidence. The detector's `last_frame_t`, the capture time of its
        newest frame, is how a dead camera is noticed. strict=False: a program error in a task costs that task, not the run."""
        self.cfg, self.clock, self.vehicle, self.detector = cfg, clock, vehicle, detector
        self.exec, self.link, self.pinger, self.strict = executive, link, pinger, strict
        self.tracker = tracker or Tracker(cfg)
        self.smooth = PositionSmoother(cfg['control']['nav_tau_s'])
        self._t: Optional[float] = None
        self.period = 1.0 / cfg['rate_hz']
        self._t_beat = 0.0                       # when the next heartbeat is due
        self.context: Optional[Context] = None
        self.reports: list[Report] = []          # of this tick
        self.faults: list[tuple[float, str]] = []

    def tick(self) -> Context:
        self.act(*self.decide(self.read()))
        return self.context

    def read(self) -> Inputs:
        t, nav, dets = self.clock.now(), self.vehicle.state(), self.detector.poll()
        bearing, snr = self.pinger() if self.pinger else (None, 0.0)
        return Inputs(t, nav, dets, getattr(self.detector, 'last_frame_t', None), bearing, snr, self.link.poll() if self.link else ())

    def decide(self, i: Inputs) -> tuple[Command, PayloadCommand]:
        dt = self.period if self._t is None else min(max(i.t - self._t, 1e-3), 3 * self.period)
        self._t, self.reports = i.t, []
        try:
            nav = self.smooth(i.nav)
            self.tracker.update(nav, i.detections, camera_ok=i.t_frame is None or i.t - i.t_frame < 0.6)
            self.context = Context(i.t, dt, nav, self.tracker.landmarks(), self.cfg, self._report, i.bearing, i.snr, detections=i.detections, t_frame=i.t_frame)
            out = self.exec.step(self.context, i.taskings, i.t_frame)
        except Exception:
            if self.strict:
                raise
            self.faults.append((i.t, traceback.format_exc()))
            self.exec.abort()
            out = Command(), PayloadCommand()
        self._heartbeat(i.t, i.nav)
        return out

    def act(self, cmd: Command, pay: PayloadCommand) -> None:
        self.vehicle.command(cmd)
        self.vehicle.payload(pay)
        if self.link is not None:
            for r in self.reports:
                self.link.send(r)

    def _heartbeat(self, t: float, gnss: NavState) -> None:
        """Position report, once a second as the rules ask. Carries the receiver's position, not the smoothed map frame."""
        if t < self._t_beat - 1e-6:
            return
        self._t_beat = self._t_beat + 1.0 if 0 <= t - self._t_beat < 0.5 else t + 1.0     # keep the phase, skip what was missed
        job = self.exec.current
        state = f'{self.exec.verdict.value} {self.exec.safety.reason}'.strip()              # for the shore page, RoboCommand has no field for it
        self._report(Report('heartbeat', t, {'nav': gnss, 'task': (job.task if job else TaskId.NONE).value, 'safety': state}))

    def _report(self, r: Report) -> None:
        self.reports.append(r)
