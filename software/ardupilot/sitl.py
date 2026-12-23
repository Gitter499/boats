#!/usr/bin/env python3
"""Start the official ArduRover SITL binary against json_bridge physics and drive it over MAVLink.

    with Sitl('pep', params=['pep.param'], env=Env(wind=8)) as s:
        s.wait_ready(); s.upload(items); s.mode('AUTO'); s.arm(); s.run_until(lambda: ..., timeout=600)

All waits are in simulated seconds, so speedup changes nothing but wall time. The binary is downloaded once into a cache
directory and checked against a pinned SHA-256; it is never part of the repository.
"""
from __future__ import annotations
import ctypes, fcntl, hashlib, math, os, shutil, signal, socket, struct, subprocess, tempfile, threading, time, urllib.request
from pathlib import Path
os.environ.setdefault('MAVLINK20', '1')
from pymavlink import mavutil, mavwp            # noqa: E402
from .json_bridge import BOATS, Bridge, Env     # noqa: E402

mav = mavutil.mavlink
HERE = Path(__file__).resolve().parent
URL = 'https://firmware.ardupilot.org/Rover/stable-4.7.3/SITL_x86_64_linux_gnu/ardurover'
SHA = 'dd30abdc809bc37fcf4f7319afe44f7b1e4ccb6019193e1914fcf9bd72d19ebc'
CACHE = Path(os.environ.get('ARDUROVER_CACHE', Path.home() / '.cache' / 'boats-sitl'))
MODES = dict(MANUAL=0, ACRO=1, STEERING=3, HOLD=4, LOITER=5, CIRCLE=9, AUTO=10, RTL=11, SMART_RTL=12, GUIDED=15, INITIALISING=16)
_PRCTL = ctypes.CDLL(None).prctl
HOME = (36.8585, -76.3480)                      # placeholder near Portsmouth City Park, VA


def binary(download=True) -> Path:
    """Path to a verified ardurover binary. ARDUROVER_SITL overrides; otherwise cache, then download."""
    for p in (os.environ.get('ARDUROVER_SITL'), CACHE / 'ardurover-4.7.3'):
        if p and Path(p).exists():
            if hashlib.sha256(Path(p).read_bytes()).hexdigest() != SHA: raise RuntimeError(f'{p}: SHA-256 mismatch')
            return Path(p)
    if not download: raise FileNotFoundError('ardurover SITL binary not cached; run `python -m ardupilot.sitl --fetch`')
    data = urllib.request.urlopen(URL, timeout=60).read()
    if hashlib.sha256(data).hexdigest() != SHA: raise RuntimeError('downloaded binary: SHA-256 mismatch')
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / 'ardurover-4.7.3'; p.write_bytes(data); p.chmod(0o755)
    return p


def read_params(path) -> dict:
    """NAME VALUE [# comment] lines, the format Mission Planner and SITL --defaults both accept."""
    rows = (l.split('#')[0].replace(',', ' ').split() for l in Path(path).read_text().splitlines())
    return {r[0]: float(r[1]) for r in rows if r}


def _slot():
    """Machine-wide limit on simulators running at once (SITL_SLOTS, default 2). An overloaded CPU distorts link timing."""
    n = int(os.environ.get('SITL_SLOTS', 2)); d = Path(tempfile.gettempdir())
    while True:
        for i in range(n):
            f = open(d / f'boats-sitl-slot{i}.lock', 'w')
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
            except OSError: f.close()
        time.sleep(.5)


def available() -> bool:
    try: binary(download=False); return True
    except (FileNotFoundError, RuntimeError): return False


OWNER = {'PKS_': 'pep_supervisor.lua', 'PRC_': 'pep_race.lua', 'RBG_': 'roboboat_guard.lua'}      # script that creates the parameters


def crc16(b):
    c = 0
    for x in b:
        c ^= x << 8
        for _ in range(8): c = (c << 1 ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return c


class FakeVesc(threading.Thread):
    """Answers COMM_GET_VALUES on SERIAL2 with the physics' temperatures, rpm and current. Silent without main power, like the real one."""
    def __init__(self, boat, port):
        super().__init__(daemon=True); self.b, self.stop = boat, False
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); self.s.bind(('127.0.0.1', port)); self.s.settimeout(.5); self.start()

    def run(self):
        while not self.stop:
            try: q, a = self.s.recvfrom(256)
            except socket.timeout: continue
            except OSError: break
            if b'\x02\x01\x04\x40\x84\x03' not in q or not self.b.contactor: continue
            b = self.b; i = int(100 * b.i_batt)
            p = b'\x04' + struct.pack('>hhiiiihih', int(10 * b.t_fet), int(10 * b.t_motor), i, i, 0, 0, 0, int(b.n * 60 * 7), int(10 * b.v_batt)) + bytes(24) + b'\0' + bytes(20)
            self.s.sendto(b'\x02' + bytes([len(p)]) + p + struct.pack('>H', crc16(p)) + b'\x03', a)

    def close(self): self.stop = True; self.s.close(); self.join(2)


class Sitl:
    def __init__(self, boat='pep', params=(), env=None, home=HOME, heading=0.0, speedup=30, instance=0, workdir=None,
                 scripts=(), overrides=None, log_hz=10, hook=None, rc=None, scale=None):
        self.slot = _slot()                                   # released by close() or by the process ending
        self.boat = BOATS[boat](env or Env(), heading)
        self.home, self.i, self.speedup = home, instance, speedup
        self.dir = Path(workdir or tempfile.mkdtemp(prefix='sitl_')); self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / 'scripts').mkdir(exist_ok=True)
        for s in scripts: shutil.copy(HERE / 'scripts' / s, self.dir / 'scripts')
        files = [HERE / p if not Path(p).is_absolute() else Path(p) for p in params] + [HERE / 'sitl.param']
        if overrides:
            f = self.dir / 'overrides.param'; f.write_text(''.join(f'{k} {v}\n' for k, v in overrides.items())); files.append(f)
        self.script_params = {k: v for f in files for k, v in read_params(f).items() if OWNER.get(k[:4]) in scripts}
        self.track, self._every, self._k, self.user_hook = [], max(1, int(400 / log_hz)), 0, hook
        self.rc = (list(rc or [1500, 1500, 1500, 1500, 1000, 1000, 1000, 1000]) + [1500] * 8)[:16]
        self.heartbeat_ch, self._t_beat = None, 0.0           # radio heartbeat channel (roboboat_guard.lua), None = steady
        self.events, self.msgs = [], {}
        o = 10 * instance
        self.bridge = Bridge(self.boat, 9002 + o, hook=self._hook)
        self.thread = threading.Thread(target=self.bridge.run, daemon=True); self.thread.start()
        self.gcs_port, self.companion_port, self.rc_port = 14550 + o, 14551 + o, 5501 + o
        self.m = mavutil.mavlink_connection(f'udpin:127.0.0.1:{self.gcs_port}', source_system=254, source_component=190)     # a laptop; 255 is the companion
        self.out = open(self.dir / 'sitl.log', 'w')
        self.p = subprocess.Popen(
            [str(binary()), '--model', 'JSON:127.0.0.1', '-I', str(instance), '--speedup', str(speedup), '--wipe',
             '--home', f'{home[0]},{home[1]},0,{heading}', '--defaults', ','.join(map(str, files)),
             *(['--serial2', f'udpclient:127.0.0.1:{14552 + 10 * instance}'] if boat == 'pep' else []),
             '--serial0', f'udpclient:127.0.0.1:{self.gcs_port}', '--serial1', f'udpclient:127.0.0.1:{self.companion_port}'],
            cwd=self.dir, stdout=self.out, stderr=subprocess.STDOUT, preexec_fn=lambda: _PRCTL(1, signal.SIGKILL))    # never outlive us
        self.vesc = FakeVesc(self.boat, 14552 + 10 * instance) if boat == 'pep' else None
        self._power = None
        self.rs = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # -- lifecycle
    def __enter__(self): return self
    def __exit__(self, *a): self.close()
    def close(self):
        self.p.send_signal(signal.SIGCONT); self.p.terminate()
        try: self.p.wait(5)
        except subprocess.TimeoutExpired: self.p.kill()
        if self.vesc: self.vesc.close()
        self.bridge.stop = True; self.thread.join(3); self.m.close(); self.rs.close(); self.out.close(); self.slot.close()

    @property
    def t(self): return self.boat.t

    def _hook(self, b):
        self._k += 1
        if self._k % self._every == 0:
            w = self.bridge.pwm
            self.track.append((b.t, b.x, b.y, b.psi, b.u, b.v, b.r, w[0], w[2], w[8], b.i_batt, b.v_batt, b.energy_wh, int(b.contactor)))
        if self.user_hook: self.user_hook(self, b)

    # -- MAVLink
    def pump(self, wall=0.002):
        """Process everything received; keeps the GCS heartbeat going (once per simulated second)."""
        while True:
            m = self.m.recv_match(blocking=False)
            if m is None: break
            k = m.get_type()
            if k == 'BAD_DATA' or m.get_srcSystem() != 1: continue
            self.msgs[k] = m
            if k == 'STATUSTEXT': self.events.append((round(self.t, 2), m.severity, m.text))
        if getattr(self, '_hb', -9) + 1 <= self.t and self.m.target_system:
            self._hb = self.t; self.m.mav.heartbeat_send(mav.MAV_TYPE_GCS, mav.MAV_AUTOPILOT_INVALID, 0, 0, 0)
        if self.vesc and self.m.target_system and self._power != self.boat.contactor:      # kill board's KILL_OK wire, on simulated pin 8
            self._power = self.boat.contactor; self.set_fast('SIM_PIN_MASK', 256 * self._power)
        if self.heartbeat_ch and self.t - self._t_beat > .2:
            self._t_beat = self.t; self.stick(**{f'ch{self.heartbeat_ch}': 1000 if self.rc[self.heartbeat_ch - 1] > 1400 else 2000})
        if self.p.poll() is not None: raise RuntimeError(f'SITL exited, see {self.dir}/sitl.log')
        time.sleep(wall)

    def run(self, seconds): return self.run_until(lambda: False, seconds)

    def run_until(self, cond, timeout, wall_limit=900):
        t0, w0 = self.t, time.time()
        while self.t - t0 < timeout:
            self.pump()
            if cond(): return True
            if time.time() - w0 > wall_limit: raise TimeoutError(f'simulation stalled at t={self.t:.1f}')
        return False

    def said(self, text, since=0.0): return next((e for e in self.events if text.lower() in e[2].lower() and e[0] >= since), None)

    def param(self, name, value=None):
        n = name.encode()
        if value is not None:
            self.m.mav.param_set_send(1, 1, n, float(value), mav.MAV_PARAM_TYPE_REAL32)
        else: self.m.mav.param_request_read_send(1, 1, n, -1)
        got = {}
        def ok():
            m = self.msgs.pop('PARAM_VALUE', None)
            if m and m.param_id == name: got['v'] = m.param_value
            return 'v' in got
        for _ in range(5):
            if self.run_until(ok, 2): return got['v']
            self.m.mav.param_request_read_send(1, 1, n, -1)
        raise KeyError(name)

    def set_fast(self, name, value):
        """Fire-and-forget parameter write, for injecting GNSS error every few hundred milliseconds."""
        self.m.mav.param_set_send(1, 1, name.encode(), float(value), mav.MAV_PARAM_TYPE_REAL32)

    def cmd(self, c, *p, confirm=5):
        p = list(p) + [0] * (7 - len(p)); self.msgs.pop('COMMAND_ACK', None)
        self.m.mav.command_long_send(1, 1, c, 0, *p)
        ok = self.run_until(lambda: 'COMMAND_ACK' in self.msgs and self.msgs['COMMAND_ACK'].command == c, confirm)
        return self.msgs['COMMAND_ACK'].result if ok else None

    def connect(self):
        """First heartbeat, then ask for the message rates the tests need."""
        if self.m.target_system: return
        if not self.run_until(lambda: 'HEARTBEAT' in self.msgs, 60): raise TimeoutError('no heartbeat')
        self.m.target_system = self.m.target_component = 1
        for g, hz in ((mav.MAVLINK_MSG_ID_GLOBAL_POSITION_INT, 10), (mav.MAVLINK_MSG_ID_EKF_STATUS_REPORT, 5),
                      (mav.MAVLINK_MSG_ID_SYS_STATUS, 4), (mav.MAVLINK_MSG_ID_NAV_CONTROLLER_OUTPUT, 5),
                      (mav.MAVLINK_MSG_ID_MISSION_CURRENT, 5), (mav.MAVLINK_MSG_ID_GPS_RAW_INT, 5),
                      (mav.MAVLINK_MSG_ID_RC_CHANNELS, 5)):
            self.cmd(mav.MAV_CMD_SET_MESSAGE_INTERVAL, g, 1e6 / hz)

    def wait_ready(self, timeout=90):
        """EKF has an absolute position and every pre-arm check passes. Upload mission and fence before this."""
        self.connect()
        # parameters a script creates do not exist while --defaults is read (same on the boat: load the file a second time)
        if self.script_params: self.run_until(lambda: self.t > 12, 12)
        for k, v in self.script_params.items(): self.param(k, v)
        need = mav.EKF_POS_HORIZ_ABS | mav.EKF_ATTITUDE | mav.EKF_VELOCITY_HORIZ
        def ok():
            e, s = self.msgs.get('EKF_STATUS_REPORT'), self.msgs.get('SYS_STATUS')
            return e and s and (e.flags & need) == need and not e.flags & mav.EKF_CONST_POS_MODE \
                and s.onboard_control_sensors_health & mav.MAV_SYS_STATUS_PREARM_CHECK
        if not self.run_until(ok, timeout):
            raise TimeoutError('not ready: ' + '; '.join(e[2] for e in self.events[-12:]))

    def mode(self, name):
        self.m.mav.set_mode_send(1, 1, MODES[name])
        return self.run_until(lambda: self.msgs.get('HEARTBEAT') and self.msgs['HEARTBEAT'].custom_mode == MODES[name], 5)

    def mode_now(self):
        n = self.msgs['HEARTBEAT'].custom_mode
        return next((k for k, v in MODES.items() if v == n), str(n))

    def armed(self): return bool(self.msgs['HEARTBEAT'].base_mode & mav.MAV_MODE_FLAG_SAFETY_ARMED)
    def arm(self, on=True, force=False):
        self.cmd(mav.MAV_CMD_COMPONENT_ARM_DISARM, int(on), 21196 if force else 0)
        return self.run_until(lambda: self.armed() == on, 5)

    def upload(self, items, kind=mav.MAV_MISSION_TYPE_MISSION, retry=4):
        """items: list of dicts from pep.mission (command, frame, p1..p4, lat, lon)."""
        w = self.m; self.msgs.pop('MISSION_ACK', None); w.mav.mission_count_send(1, 1, len(items), kind)
        def step():
            for k in ('MISSION_REQUEST_INT', 'MISSION_REQUEST'):
                r = self.msgs.pop(k, None)
                if r and r.mission_type == kind:
                    q = items[r.seq]
                    w.mav.mission_item_int_send(1, 1, r.seq, q.get('frame', mav.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT), q['command'], 0, 1,
                                                *(float(q.get(f'p{j}', 0)) for j in (1, 2, 3, 4)),
                                                int(round(q.get('lat', 0) * 1e7)), int(round(q.get('lon', 0) * 1e7)), 0, kind)
            a = self.msgs.get('MISSION_ACK'); return a is not None and a.mission_type == kind
        if not self.run_until(step, 30): raise TimeoutError('mission upload')
        if self.msgs['MISSION_ACK'].type != mav.MAV_MISSION_ACCEPTED:
            if retry: self.run(3); return self.upload(items, kind, retry - 1)      # storage is not ready in the first seconds after boot
            raise RuntimeError(f"mission rejected: {self.msgs['MISSION_ACK']}")

    # -- radio: the physical transmitter, injected at SITL's receiver port
    def stick(self, **ch):
        """stick(ch1=1500, ch5=1900): what the pilot's transmitter sends. Works like a real receiver, not like an override."""
        for k, v in ch.items(): self.rc[int(k[2:]) - 1] = v
        for _ in range(2): self.rs.sendto(struct.pack('<16H', *self.rc), ('127.0.0.1', self.rc_port))

    def radio_loss(self, lost=True): self.param('SIM_RC_FAIL', int(lost))

    def dataflash(self):
        logs = sorted((self.dir / 'logs').glob('*.BIN')); return logs[-1] if logs else None


def offset(lat, lon, north, east):
    return lat + north / 111319.49, lon + east / (111319.49 * math.cos(math.radians(lat)))


if __name__ == '__main__':
    print(binary())
