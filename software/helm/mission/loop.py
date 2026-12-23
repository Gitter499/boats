"""One tick of the boat: read, map, decide, act. The simulator and the real boat run this same code."""
from __future__ import annotations
from typing import Callable, Optional

from helm.control import PositionSmoother
from helm.mission.executive import MissionExecutive
from helm.perception import Tracker
from helm.types import Clock, Context, Detector, NavState, Report, RoboCommandLink, TaskId, Vehicle


class AutonomyLoop:
    def __init__(self, cfg: dict, clock: Clock, vehicle: Vehicle, detector: Detector, executive: MissionExecutive,
                 link: Optional[RoboCommandLink] = None, pinger: Optional[Callable[[], tuple]] = None, tracker=None):
        """pinger() -> (bearing or None, snr) of a ping completed since the last call (acoustics.PingerReceiver.feed), None in
        between: repeating a bearing would count it as new evidence. The detector's `last_frame_t`, the capture time of its
        newest frame, is how a dead camera is noticed."""
        self.cfg, self.clock, self.vehicle, self.detector = cfg, clock, vehicle, detector
        self.exec, self.link, self.pinger = executive, link, pinger
        self.tracker = tracker or Tracker(cfg)
        self.smooth = PositionSmoother(cfg['control']['nav_tau_s'])
        self._t: Optional[float] = None
        self.period = 1.0 / cfg['rate_hz']
        self._t_beat = 0.0                       # when the next heartbeat is due
        self.context: Optional[Context] = None

    def tick(self) -> Context:
        t = self.clock.now()
        dt = self.period if self._t is None else min(max(t - self._t, 1e-3), 3 * self.period)
        self._t = t
        gnss = self.vehicle.state()
        nav = self.smooth(gnss)
        dets = self.detector.poll()
        t_frame = getattr(self.detector, 'last_frame_t', None)
        self.tracker.update(nav, dets, camera_ok=t_frame is None or t - t_frame < 0.6)
        bearing, snr = self.pinger() if self.pinger else (None, 0.0)
        ctx = Context(t, dt, nav, self.tracker.landmarks(), self.cfg, self._report, bearing, snr, detections=dets)
        cmd, pay = self.exec.step(ctx, self.link.poll() if self.link else (), t_frame)
        self.vehicle.command(cmd)
        self.vehicle.payload(pay)
        self._heartbeat(t, gnss)
        self.context = ctx
        return ctx

    def _heartbeat(self, t: float, gnss: NavState) -> None:
        """Position report, once a second as the rules ask. Carries the receiver's position, not the smoothed map frame."""
        if t < self._t_beat - 1e-6:
            return
        self._t_beat = self._t_beat + 1.0 if 0 <= t - self._t_beat < 0.5 else t + 1.0     # keep the phase, skip what was missed
        job = self.exec.current
        self._report(Report('heartbeat', t, {'nav': gnss, 'task': (job.task if job else TaskId.NONE).value}))

    def _report(self, r: Report) -> None:
        if self.link is not None:
            self.link.send(r)
