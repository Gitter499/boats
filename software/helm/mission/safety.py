"""Software safety supervisor. It outranks every behaviour, but it is not the kill system: that is hardware and separate."""
from __future__ import annotations
import math
from enum import Enum
from typing import Optional

from helm.types import Context, Mode, NavState


class Verdict(str, Enum):
    OK = 'ok'
    STOP = 'stop'            # zero thrust: we do not know where we are, so any thrust is a guess
    HOLD = 'hold'            # keep station: we know where we are, but should not go on
    RETURN = 'return'        # outside the fence: come back in
    HOME = 'home'            # run time used up or battery low: end the mission and drive to the home point


class SafetySupervisor:
    def __init__(self, cfg: dict, fence: Optional[tuple] = None):
        """fence = (xmin, xmax, ymin, ymax) of the course in local coordinates."""
        self.s, self.fence = cfg['mission']['safety'], fence
        self.run_time = cfg['mission']['run_time_s']
        self.t0: Optional[float] = None
        self._low: dict = {}                                     # voltage limit -> since when we are below it
        self._weak: set = set()                                  # limits undercut for good
        self._nav: Optional[NavState] = None
        self._t_seen: Optional[float] = None
        self.reason = ''

    def inner_fence(self) -> Optional[tuple]:
        """Fence the planner must respect, inside the one that triggers RETURN."""
        if self.fence is None:
            return None
        m = self.s['geofence_margin_m'] + 1.0
        a, b, c, d = self.fence
        return a + m, b - m, c + m, d - m

    def check(self, ctx: Context, t_frame: Optional[float] = None) -> Verdict:
        """t_frame = capture time of the newest camera frame, None if the detector does not report it."""
        n, t, s = ctx.nav, ctx.t, self.s
        if n.mode != Mode.AUTO:
            return self._say(Verdict.STOP, f'mode {n.mode.value}')
        self.t0 = t if self.t0 is None else self.t0              # the run starts when the pilot first hands over, not at power-on
        bad = not n.nav_ok or t - n.t > s['nav_timeout_s'] or not all(map(math.isfinite, (n.x, n.y, n.psi, n.u, n.v, n.r)))
        if bad:
            return self._say(Verdict.STOP, 'navigation stale or unhealthy')
        # a position that leaps further than the boat can travel means the filter was reset or spoofed
        p, self._nav = self._nav, n
        if p is not None and math.hypot(n.x - p.x, n.y - p.y) > 2.0 + 4.0 * max(n.t - p.t, 0.0):
            return self._say(Verdict.HOLD, 'position jump')
        for limit in (s['battery_home_v'], s['battery_min_v']):
            if not 0.0 < n.battery_v < limit:
                self._low.pop(limit, None)
            elif t - self._low.setdefault(limit, t) > s['battery_sag_s']:
                self._weak.add(limit)                            # for good: the voltage recovers as soon as the motors rest
        if s['battery_min_v'] in self._weak:
            return self._say(Verdict.HOLD, 'battery empty')
        if self.fence is not None:
            m, (a, b, c, d) = s['geofence_margin_m'], self.fence
            out = math.hypot(max(a - n.x, n.x - b, 0.0), max(c - n.y, n.y - d, 0.0))
            if out > s['far_outside_m']:                         # never set off across the lake because of a wrong course file
                return self._say(Verdict.HOLD, f'{out:.0f} m outside the fence: wrong config/course.yaml?')
            if not (a + m < n.x < b - m and c + m < n.y < d - m):
                return self._say(Verdict.RETURN, 'at the geofence')
        if t_frame is not None and t - t_frame > s['detector_timeout_s']:
            return self._say(Verdict.HOLD, 'camera silent')      # no tracking: do not drive blind among obstacles
        if self._weak:
            return self._say(Verdict.HOME, 'battery low')
        if t - self.t0 > self.run_time:
            return self._say(Verdict.HOME, 'run time used up')
        return self._say(Verdict.OK, '')

    def _say(self, v: Verdict, why: str) -> Verdict:
        self.reason = why
        return v
