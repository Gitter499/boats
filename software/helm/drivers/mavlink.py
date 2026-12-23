"""MavlinkVehicle: the helm Vehicle interface on ArduRover 4.7 (parameters in ardupilot/roboboat.param).

Motion goes out as RC_CHANNELS_OVERRIDE on the yaw, surge and sway channels in MANUAL mode, so ArduRover's Omni-X mixer drives the
thrusters. Four things stop the boat, in this order of speed:
  pilot       ch7 low: the autopilot ignores overrides and the sticks are live at once. The computer cannot override ch7.
  helm hangs  no command() for `command_timeout` (0.4 s): overrides are released and the centred sticks mean zero thrust. The link then
              falls silent (no heartbeat, no overrides), so roboboat_guard.lua turns the lamp to amber and the pump off 2 s later.
  crash       process dead or cable out: RC_OVERRIDE_TIME (0.5 s) expires on the autopilot, same result.
  radio lost  scripts/roboboat_guard.lua puts the autopilot in HOLD.
None of them is the kill switch; that is separate hardware. Its KILL_OK wire (Pi GPIO) can be given as `power`: after a power cut the
mode stays KILLED until the pilot turns ch7 off and on again, so re-arming the kill board never sends the boat away by itself.
need_handover=True starts in that same state: a program restarted in mid-run waits for the pilot.

Reference point: positions and speeds are those of ArduPilot's body origin, the middle of the boat. The antenna's lever arm is corrected
there (GPS1_POS_*, INS_POS*), so nothing is added here: a second correction would be as wrong as none.
"""
from __future__ import annotations
import math, os, threading, time
from typing import Callable, Optional
os.environ.setdefault('MAVLINK20', '1')
from pymavlink import mavutil                              # noqa: E402
from helm.comms.geo import LocalFrame                      # noqa: E402
from helm.types import Command, Mode, NavState, PayloadCommand   # noqa: E402

mav = mavutil.mavlink
YAW, SURGE, SWAY, MODE_SWITCH = 1, 3, 4, 7                  # RC channels, as in roboboat.param
PAN, BALL_GATE, PUMP = 5, 6, 7                               # servo outputs; gate_us (closed, open) and gate_s must let exactly one ball off the ramp
MANUAL = 0
# nozzle servo, onboard.nozzle_servo in roboboat.yaml: a 270 degree one moves 7.4 us per degree, a 180 degree one 11.1
PAN_SERVO = dict(centre_us=1500, us_per_deg=2000 / 270, sign=1, limits_us=(500, 2500), max_deg=60)
DEFAULTS = dict(rate_hz=20, command_timeout=0.4, state_timeout=0.5, dead_zone=10, pan=PAN_SERVO,
                gate_us=(1000, 2000), gate_s=0.6, max_effort=1.0, ekf_max=0.8, min_sats=6, sysid=1, need_handover=False)
RATES = {mav.MAVLINK_MSG_ID_GLOBAL_POSITION_INT: 20, mav.MAVLINK_MSG_ID_LOCAL_POSITION_NED: 20, mav.MAVLINK_MSG_ID_ATTITUDE: 20,
         mav.MAVLINK_MSG_ID_EKF_STATUS_REPORT: 5, mav.MAVLINK_MSG_ID_GPS_RAW_INT: 5, mav.MAVLINK_MSG_ID_RC_CHANNELS: 10,
         mav.MAVLINK_MSG_ID_SYS_STATUS: 2, mav.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW: 5}


def limit(c: Command, m: float = 1.0) -> Command:
    """Keep |yaw| + |sway| + |surge| <= 1, giving up surge first and yaw last. Every Omni-X motor sees a sum of the three with
    unit factors, so ArduRover then never rescales them against each other."""
    clip = lambda v, a: max(-a, min(a, v)) if math.isfinite(v) else 0.0
    n = clip(c.yaw, m); y = clip(c.sway, m - abs(n)); x = clip(c.surge, m - abs(n) - abs(y))
    return Command(x, y, n)


class MavlinkVehicle:
    def __init__(self, url: str, origin: tuple, clock: Callable[[], float] = time.monotonic, baud: int = 921600,
                 power: Optional[Callable[[], bool]] = None, **options):
        """url: '/dev/ttyAMA0' or 'udpin:0.0.0.0:14551'. origin: (lat, lon) of the local frame. clock: same one the mission uses.
        power(): True while the kill board reports main power on."""
        self.o = {**DEFAULTS, **options}
        self.o['pan'] = {**PAN_SERVO, **self.o['pan']}
        self.frame, self.clock = LocalFrame(*origin), clock
        self.m = mavutil.mavlink_connection(url, baud=baud, source_system=255, source_component=mav.MAV_COMP_ID_ONBOARD_COMPUTER)
        self.lock = threading.Lock()
        self.msg: dict = {}                                 # type -> (arrival time, message)
        self._cmd, self._t_cmd = Command(), -math.inf
        self._pay, self._t_fire, self._armed_ball = PayloadCommand(), -math.inf, True
        self._offset: Optional[float] = None                # clock() minus autopilot boot time
        self.power, self._cut = power, bool(self.o['need_handover'])     # _cut: ch7 must go low before it counts again
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name='mavlink', daemon=True); self._thread.start()

    # -- helm.types.Vehicle ---------------------------------------------------------------------------------------------------
    def command(self, cmd: Command) -> None:
        with self.lock: self._cmd, self._t_cmd = limit(cmd, self.o['max_effort']), self.clock()

    def payload(self, cmd: PayloadCommand) -> None:
        with self.lock:
            if cmd.drop_ball and self._armed_ball: self._t_fire = self.clock()
            self._armed_ball = not cmd.drop_ball          # one ball per rising edge
            self._pay = cmd

    def state(self) -> NavState:
        now = self.clock()
        with self.lock: g, a, s = (self.msg.get(k, (-math.inf, None)) for k in ('GLOBAL_POSITION_INT', 'ATTITUDE', 'SYS_STATUS'))
        if g[1] is None or a[1] is None:
            return NavState(now, 0.0, 0.0, 0.0, mode=self.mode(), nav_ok=False)
        p, att = g[1], a[1]
        lat, lon, vn, ve = p.lat * 1e-7, p.lon * 1e-7, p.vx * .01, p.vy * .01
        c, d = math.cos(att.yaw), math.sin(att.yaw)
        x, y = self.frame.to_local(lat, lon)
        ok, self.why = self._nav_ok(now)
        return NavState(t=min(p.time_boot_ms * 1e-3 + self._offset, now), x=x, y=y, psi=att.yaw, u=vn * c + ve * d, v=-vn * d + ve * c, r=att.yawspeed, lat=lat, lon=lon, mode=self.mode(), nav_ok=ok,
                        battery_v=s[1].voltage_battery * 1e-3 if s[1] and s[1].voltage_battery < 65535 else 0.0)

    def attitude(self) -> Optional[tuple]:
        """(t on clock(), roll, pitch) [s, rad] from the last ATTITUDE message, None before the first."""
        with self.lock: a = self.msg.get('ATTITUDE')
        if a is None or self._offset is None: return None
        return min(a[1].time_boot_ms * 1e-3 + self._offset, self.clock()), a[1].roll, a[1].pitch

    # -- health ---------------------------------------------------------------------------------------------------------------
    def mode(self) -> Mode:
        """AUTO only when armed, in MANUAL flight mode and the pilot has handed over with ch7."""
        now = self.clock()
        with self.lock: h, r = self.msg.get('HEARTBEAT'), self.msg.get('RC_CHANNELS')
        if not h or now - h[0] > 2.5 or not h[1].base_mode & mav.MAV_MODE_FLAG_SAFETY_ARMED or h[1].custom_mode != MANUAL: return Mode.KILLED
        sw = getattr(r[1], f'chan{MODE_SWITCH}_raw') if r and now - r[0] < 1.0 else 0
        hand_over = sw != 65535 and sw > 1800
        if self.power and not self.power(): self._cut = True; return Mode.KILLED
        return Mode.MANUAL if not hand_over else Mode.KILLED if self._cut else Mode.AUTO

    def _nav_ok(self, now) -> tuple:
        with self.lock: m = dict(self.msg)
        for k, age in (('GLOBAL_POSITION_INT', self.o['state_timeout']), ('ATTITUDE', self.o['state_timeout']), ('EKF_STATUS_REPORT', 1.5), ('GPS_RAW_INT', 1.5)):
            if k not in m or now - m[k][0] > age: return False, f'{k} stale'
        e, g = m['EKF_STATUS_REPORT'][1], m['GPS_RAW_INT'][1]
        need = mav.EKF_ATTITUDE | mav.EKF_VELOCITY_HORIZ | mav.EKF_POS_HORIZ_ABS
        if e.flags & need != need or e.flags & mav.EKF_CONST_POS_MODE: return False, 'EKF has no position'
        worst = max(e.velocity_variance, e.pos_horiz_variance, e.compass_variance)
        if worst > self.o['ekf_max']: return False, f'EKF variance {worst:.1f}'
        if g.fix_type < 3 or g.satellites_visible < self.o['min_sats']: return False, f'GPS fix {g.fix_type}, {g.satellites_visible} satellites'
        return True, ''

    # -- link thread: the only place that touches the port ------------------------------------------------------------------------
    def _loop(self):
        period, next_tx, next_hb, next_rate, sent = 1.0 / self.o['rate_hz'], 0.0, 0.0, 0.0, {}
        while not self._stop.is_set():
            try:
                m = self.m.recv_match(blocking=True, timeout=0.005)
                if m is not None: self._receive(m)
                now, quiet = time.monotonic(), self.clock() - self._t_cmd
                if now >= next_hb and quiet < self.o['command_timeout']:
                    next_hb = now + 1.0
                    self.m.mav.heartbeat_send(mav.MAV_TYPE_ONBOARD_CONTROLLER, mav.MAV_AUTOPILOT_INVALID, 0, 0, 0)
                if 'HEARTBEAT' not in self.msg: continue
                if now >= next_rate:                          # repeated, so an autopilot reboot in mid-run recovers by itself
                    next_rate = now + 5.0
                    for i, hz in RATES.items(): self._long(mav.MAV_CMD_SET_MESSAGE_INTERVAL, i, 1e6 / hz)
                if now >= next_tx:
                    next_tx = now + period; auto = self.mode() == Mode.AUTO and quiet < self.o['command_timeout']
                    if quiet < self.o['command_timeout'] + 0.5: self._send_motion(auto)       # overrides count as a sign of life too
                    self._send_payload(auto, sent, now)
            except (OSError, mavutil.mavlink.MAVError): time.sleep(0.05)      # cable pulled: keep trying, the autopilot has already stopped

    def _receive(self, m):
        if m.get_type() == 'BAD_DATA' or m.get_srcSystem() != self.o['sysid']: return      # forwarded laptop traffic
        k, now = m.get_type(), self.clock()
        if k == 'HEARTBEAT':
            if m.autopilot != mav.MAV_AUTOPILOT_ARDUPILOTMEGA: return
            self.m.target_system, self.m.target_component = m.get_srcSystem(), m.get_srcComponent()
        if k == 'GLOBAL_POSITION_INT':                        # smallest delay seen so far = transport delay; creep handles clock drift
            d = now - m.time_boot_ms * 1e-3
            self._offset = d if self._offset is None or abs(d - self._offset) > 1.0 else min(d, self._offset + 1e-5)
        if k == 'RC_CHANNELS' and 800 < getattr(m, f'chan{MODE_SWITCH}_raw') <= 1800: self._cut = False
        with self.lock: self.msg[k] = (now, m)

    def _us(self, v):
        """Effort to stick position, stepping over the autopilot's dead zone."""
        dz = self.o['dead_zone']
        return 1500 if abs(v) < 1e-3 else int(round(1500 + math.copysign(dz + abs(v) * (500 - dz), v)))

    def _send_motion(self, auto):
        with self.lock: c = self._cmd
        ch = [65535] * 18                                     # 65535 leaves a channel alone, 0 gives it back to the radio
        for n, v in ((YAW, c.yaw), (SURGE, c.surge), (SWAY, c.sway)): ch[n - 1] = self._us(v) if auto else 0
        for i in range(8, 18): ch[i] = 0                      # channels 9-18 use 0 for "leave alone"
        self.m.mav.rc_channels_override_send(self.m.target_system, self.m.target_component, *ch)

    def _pan_us(self, pan):
        s = self.o['pan']
        deg = max(-s['max_deg'], min(s['max_deg'], math.degrees(pan)))
        return int(round(max(s['limits_us'][0], min(s['limits_us'][1], s['centre_us'] + s['sign'] * s['us_per_deg'] * deg))))

    def _send_payload(self, live, sent, now):
        with self.lock: p, t_fire = self._pay, self._t_fire
        want = {PAN: self._pan_us(p.nozzle_pan),
                PUMP: 2000 if p.pump and live else 1000,
                BALL_GATE: self.o['gate_us'][live and self.clock() - t_fire < self.o['gate_s']]}
        for n, us in want.items():                            # on change, and every second in case one got lost
            if sent.get(n, (None, 0))[0] != us or now - sent[n][1] > 1.0:
                sent[n] = (us, now); self._long(mav.MAV_CMD_DO_SET_SERVO, n, us)

    def _long(self, cmd, *p): self.m.mav.command_long_send(self.m.target_system, self.m.target_component, cmd, 0, *p, *[0] * (7 - len(p)))

    def close(self):
        self._stop.set(); self._thread.join(1.0); self.m.close()
