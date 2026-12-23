#!/usr/bin/env python3
"""PEP pre-race check over MAVLink. Exit code 0 = go.

    python -m pep.checklist /dev/ttyUSB0 --profile safe [--upload]        telemetry radio or USB
    python -m pep.checklist udpin:0.0.0.0:14550 --profile fast --yes      skip the hands-on questions
    python -m pep.checklist /dev/ttyUSB0 --bench                          on the trailer: is the roll damper working the right way?
    python -m pep.checklist /dev/ttyUSB0 --here                           bench tests away from the race site, see below

Run it with the boat floating at the start point, disarmed, pointing at mark B. --upload writes mission and fence first.

Outside the race fence the autopilot refuses to arm, and that stays so: do not switch the fence off for a bench test. --here writes a
practice course and fence with the boat at its start point, along its present heading. Before the race the normal check fails until
--upload has put the race course and fence back.
"""
from __future__ import annotations
import argparse, math, os, sys, time
from dataclasses import replace
from pathlib import Path
os.environ.setdefault('MAVLINK20', '1')
from pymavlink import mavutil                             # noqa: E402
from ardupilot.sitl import MODES, read_params              # noqa: E402
from pep.mission import from_config, ll, ne                    # noqa: E402

mav = mavutil.mavlink
AP = Path(__file__).resolve().parents[1] / 'ardupilot'
FILES = {'safe': ['pep.param'], 'fast': ['pep.param', 'pep_fast.param'], 'qualify': ['pep.param']}
BY_HAND = ('Kill link: transmitter button pressed, contactor heard to open, then reset',
           'Red button on deck pressed, contactor heard to open, then reset',
           'Range check: kill link and RC both alive at 400 m or in range-test mode',
           'Propeller and rudder clear, rudder follows the right stick the right way',
           'Roll damper: --bench passed, and with the starboard side pushed DOWN the rudder trailing edge kicked to PORT',
           'Hatch sealed, drain plugs in, payload strapped, tow line on',
           'Both marks re-surveyed today and entered in config/pep.yaml')


class Link:
    def __init__(self, url, baud=57600):
        self.m = mavutil.mavlink_connection(url, baud=baud, source_system=255, source_component=190)
        if not self.wait('HEARTBEAT', 15, lambda h: h.autopilot == mav.MAV_AUTOPILOT_ARDUPILOTMEGA): raise SystemExit('no autopilot heartbeat on ' + url)
        self.m.target_system = self.m.target_component = 1
        for i in (mav.MAVLINK_MSG_ID_GPS_RAW_INT, mav.MAVLINK_MSG_ID_EKF_STATUS_REPORT, mav.MAVLINK_MSG_ID_SYS_STATUS, mav.MAVLINK_MSG_ID_RC_CHANNELS,
                  mav.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, mav.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW):
            self.m.mav.command_long_send(1, 1, mav.MAV_CMD_SET_MESSAGE_INTERVAL, 0, i, 5e5, 0, 0, 0, 0, 0)

    def wait(self, kind, timeout=5, cond=lambda m: True):
        end = time.time() + timeout
        while time.time() < end:
            m = self.m.recv_match(type=kind, blocking=True, timeout=.5)
            if m is not None and cond(m): return m

    def param(self, name):
        for _ in range(4):
            self.m.mav.param_request_read_send(1, 1, name.encode(), -1)
            r = self.wait('PARAM_VALUE', 1.5, lambda p: p.param_id == name)
            if r: return r.param_value

    def set(self, name, value):
        for _ in range(4):
            self.m.mav.param_set_send(1, 1, name.encode(), value, mav.MAV_PARAM_TYPE_REAL32)
            if self.wait('PARAM_VALUE', 1.5, lambda p: p.param_id == name and abs(p.param_value - value) < 1e-4): return
        raise SystemExit(f'cannot set {name}')

    def mission(self, kind=0):
        self.m.mav.mission_request_list_send(1, 1, kind)
        n = self.wait('MISSION_COUNT', 4, lambda c: c.mission_type == kind); out = []
        for i in range(n.count if n else 0):
            for _ in range(4):
                self.m.mav.mission_request_int_send(1, 1, i, kind)
                q = self.wait('MISSION_ITEM_INT', 1.5, lambda q: q.seq == i and q.mission_type == kind)
                if q: out.append(q); break
        self.m.mav.mission_ack_send(1, 1, mav.MAV_MISSION_ACCEPTED, kind)
        return out

    def upload(self, items, kind):
        self.m.mav.mission_count_send(1, 1, len(items), kind)
        while True:
            r = self.wait(['MISSION_REQUEST_INT', 'MISSION_REQUEST', 'MISSION_ACK'], 5, lambda q: q.mission_type == kind)
            if r is None: raise SystemExit('mission upload timed out')
            if r.get_type() == 'MISSION_ACK':
                if r.type: raise SystemExit(f'mission rejected: {r.type}')
                return
            q = items[r.seq]
            self.m.mav.mission_item_int_send(1, 1, r.seq, q.get('frame', 6), q['command'], 0, 1, *(float(q.get(f'p{j}', 0)) for j in (1, 2, 3, 4)),
                                             round(q['lat'] * 1e7), round(q['lon'] * 1e7), 0, kind)


def check(link, course, profile, files, say=print, ignore=()):
    """Every automatic check. Returns the failures. ignore: parameters not compared (bench or simulator)."""
    bad = []
    def test(ok, name, detail=''):
        say(f"  {'ok  ' if ok else 'FAIL'}  {name}  {detail}"); bad.extend([] if ok else [name])
    get = lambda k, **kw: link.wait(k, 6, **kw)
    h = get('HEARTBEAT', cond=lambda h: h.autopilot == mav.MAV_AUTOPILOT_ARDUPILOTMEGA)
    test(not h.base_mode & mav.MAV_MODE_FLAG_SAFETY_ARMED and h.custom_mode in (MODES['HOLD'], MODES['MANUAL']), 'disarmed, in HOLD or MANUAL')
    s = get('SERVO_OUTPUT_RAW'); test(s and s.servo9_raw < 1200, 'contactor output off', f'S9 {s and s.servo9_raw} us')

    want = {}
    for f in files: want.update(read_params(AP / f))
    want = {k: v for k, v in want.items() if k not in ignore}
    diff = [f'{k} {v:g} -> {x if x is None else round(x, 4)}' for k, v in want.items() for x in [link.param(k)] if x is None or abs(x - v) > 1e-3 * max(1, abs(v))]
    test(not diff, f'{len(want)} parameters match {" + ".join(files)}', '; '.join(diff[:6]))

    want = course.items(); got = link.mission()
    off = max((math.hypot(*ne((w['lat'], w['lon']), (g.x * 1e-7, g.y * 1e-7))) for w, g in zip(want[1:], got[1:])), default=0)
    test(len(got) == len(want) and off < .5, f'mission is the {profile} course', f'{len(got)}/{len(want)} items, largest offset {off:.1f} m')
    want = course.fence(); got = link.mission(1)
    off = max((math.hypot(*ne((w['lat'], w['lon']), (g.x * 1e-7, g.y * 1e-7))) for w, g in zip(want, got)), default=0)
    on = link.param('FENCE_ENABLE') == 1 and int(link.param('FENCE_TYPE') or 0) & 4
    test(len(got) == len(want) and off < .5 and on, 'geofence of this course loaded and switched on', f"{len(got)} corners, largest offset {off:.1f} m, {'on' if on else 'OFF: set FENCE_ENABLE 1'}")
    if profile != 'qualify': test(abs(course.length - 402.3) < 15, 'marks a quarter mile apart', f'{course.length:.1f} m')

    g, e = get('GPS_RAW_INT'), get('EKF_STATUS_REPORT')
    test(g and g.fix_type >= 3 and g.satellites_visible >= 12 and g.eph < 130, 'GPS', f'fix {g.fix_type}, {g.satellites_visible} satellites, HDOP {g.eph / 100:.2f}, accuracy {g.h_acc / 1000:.1f} m')
    worst = max(e.velocity_variance, e.pos_horiz_variance, e.compass_variance); test(worst < .4, 'EKF settled', f'worst variance {worst:.2f}')
    p = get('GLOBAL_POSITION_INT'); la, lo, brg = course.start_pose()
    d = math.hypot(*ne((la, lo), (p.lat * 1e-7, p.lon * 1e-7))); test(d < 15, 'boat at the start point', f'{d:.1f} m away')
    a = (p.hdg / 100 - brg + 180) % 360 - 180; test(abs(a) < 20, 'compass agrees with the course', f'{a:+.0f} deg off; point the bow at mark B')
    b = get('SYS_STATUS'); v = b.voltage_battery / 1000; test(v > want_v(files), 'main battery', f'{v:.1f} V')
    b2 = get('BATTERY_STATUS', cond=lambda q: q.id == 1); v = b2.voltages[0] / 1000 if b2 else 0; test(v > want_v(files, 'BATT2_ARM_VOLT'), '12 V battery', f'{v:.2f} V')
    test(b.onboard_control_sensors_health & mav.MAV_SYS_STATUS_PREARM_CHECK, 'autopilot pre-arm checks', '' if b.onboard_control_sensors_health & mav.MAV_SYS_STATUS_PREARM_CHECK else 'see messages in the ground station')
    r = get('RC_CHANNELS')
    test(r and abs(r.chan3_raw - 1500) < 40 and r.chan5_raw < 1300 and r.chan6_raw < 1700 and r.chan7_raw < 1300, 'transmitter: throttle centred, disarmed, not in AUTO, GPS switch off',
         ' '.join(str(getattr(r, f'chan{i}_raw')) for i in (1, 3, 5, 6, 7)))
    return bad


def bench(link, say=print, seconds=25):
    """Roll the boat by hand, compare roll rate with the rudder pulse. Checks board orientation, PRD_SIGN and gain; which way the blade
    really moves only a person can see. Returns (ok, measured us per rad/s, expected)."""
    g, sign, rev, hi, lo, trim = (link.param(k) for k in ('PRD_GAIN', 'PRD_SIGN', 'SERVO1_REVERSED', 'SERVO1_MAX', 'SERVO1_MIN', 'SERVO1_TRIM'))
    if not g: say('  FAIL  roll damper missing or PRD_GAIN is 0'); return False, 0, 0
    want = -g / math.radians(20) * (hi - lo) / 2 * (-1 if rev else 1)        # right for PRD_SIGN 1, which is what the boat needs
    link.set('PRD_TEST', 1); p = 0.0; R = []
    try:
        for i in (mav.MAVLINK_MSG_ID_ATTITUDE, mav.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW):
            link.m.mav.command_long_send(1, 1, mav.MAV_CMD_SET_MESSAGE_INTERVAL, 0, i, 5e4, 0, 0, 0, 0, 0)
        say('  Push the STARBOARD side down briskly and let it come back, several times ...')
        end = time.time() + seconds
        while time.time() < end and sum(a * a for a, _ in R) < 8:
            m = link.wait(['ATTITUDE', 'SERVO_OUTPUT_RAW'], 1)
            if m is None: continue
            if m.get_type() == 'ATTITUDE': p = m.rollspeed
            elif abs(p) > .15: R.append((p, m.servo1_raw - trim))
    finally: link.set('PRD_TEST', 0)
    k = sum(a * b for a, b in R) / sum(a * a for a, _ in R) if len(R) > 8 else 0.0
    ok = .5 < k / want < 1.6
    say(f"  {'ok  ' if ok else 'FAIL'}  roll damper: {k:+.0f} us of rudder per rad/s of roll, should be {want:+.0f}" + ('' if R else '. The boat was not rolled') +
        (f'. WRONG SIGN (PRD_SIGN is {sign:.0f}): do not sail' if k * want < 0 else ''))
    return ok, k, want


def move_here(link, c):
    """The same course, moved so that the boat stands at the start point with its bow along the first leg."""
    p = link.wait('GLOBAL_POSITION_INT', 6); at, L = (p.lat * 1e-7, p.lon * 1e-7), c.length; h = math.radians(p.hdg / 100)
    put = lambda a: replace(c, a=a, b=ll(a, L * math.cos(h), L * math.sin(h)))
    return put(ll(at, *ne(put(at).start_pose()[:2], at)))


def want_v(files, name='BATT_ARM_VOLT'):
    return max(read_params(AP / f).get(name, 0) for f in files)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('url'); ap.add_argument('--baud', type=int, default=57600); ap.add_argument('--profile', default='safe', choices=FILES)
    ap.add_argument('--upload', action='store_true'); ap.add_argument('--yes', action='store_true', help='automatic checks only')
    ap.add_argument('--bench', action='store_true', help='only the roll damper check, boat on the trailer')
    ap.add_argument('--here', action='store_true', help='write a practice course around the boat for bench tests, then stop')
    ap.add_argument('--ignore', default='', help='comma-separated parameters not to compare')
    a = ap.parse_args(); c = from_config(a.profile); link = Link(a.url, a.baud)
    if a.bench: sys.exit(not bench(link)[0])
    if a.here: move_here(link, c)
    if a.upload or a.here: link.upload(c.items(), 0); link.upload(c.fence(), 1); print('mission and fence written')
    if a.here: print('PRACTICE COURSE at this place. Before the race: --upload'); return
    bad = check(link, c, a.profile, FILES[a.profile], ignore=a.ignore.split(','))
    if not a.yes: bad += [q for q in BY_HAND if input(f'  {q}? [y/N] ').strip().lower() != 'y']
    print('\nGO' if not bad else '\nNO GO: ' + '; '.join(bad)); sys.exit(bool(bad))


if __name__ == '__main__': main()
