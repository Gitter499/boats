#!/usr/bin/env python3
"""Physics for ArduRover SITL (`--model JSON`), in lock step: one servo packet in, one JSON state line out.

Vessels: PepBoat (planing hull, single screw, rudder; three degrees of freedom) and X4Boat (four toed thrusters). Both read their
design.yaml. strip_boat.py adds the PEP boat in six degrees of freedom with waves, on the hull model of the seakeeping study.
Numbers that design.yaml does not carry are constants in this file with the reason next to them. They are estimates, not
measurements; `Env.scale` perturbs them so a tune can be tested against a boat that is not quite the one we modelled.

Frames: NED earth, FRD body. psi clockwise from North. All SI.
    python json_bridge.py pep  --wind 8 --wind-dir 200 --current 0.4 --current-dir 90
"""
from __future__ import annotations
import argparse, json, math, random, socket, struct, sys, time
from dataclasses import dataclass, field
from pathlib import Path
import yaml

REPO = Path(__file__).resolve().parents[2]
G, RHO, RHO_AIR = 9.80665, 1005.0, 1.225
sin, cos, atan2, hypot = math.sin, math.cos, math.atan2, math.hypot


def clamp(v, lo, hi): return lo if v < lo else hi if v > hi else v


def interp(x, xs, ys):
    """Linear interpolation, clamped. Plain Python because it runs inside a 400 Hz scalar loop."""
    if x <= xs[0]: return ys[0]
    for i in range(1, len(xs)):
        if x < xs[i]:
            f = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
            return ys[i - 1] + f * (ys[i] - ys[i - 1])
    return ys[-1]


@dataclass
class Env:
    """wind_dir: where the wind comes FROM. current_dir: where the water goes TO. Degrees true."""
    wind: float = 0.0
    wind_dir: float = 0.0
    gust: float = 0.15            # rms of gusts as a fraction of mean wind, 4 s correlation
    current: float = 0.0
    current_dir: float = 0.0
    chop: float = 0.5             # 0 flat .. 1 for ~0.25 m chop at 0.4 Hz: made-up motion, for the boats without a wave model
    hs: float | None = None       # significant wave height [m] for StripBoat; None: what the wind raises over 1.2 km of water
    kx: float = 7.0               # N.m/rad added to the roll stiffness of the strip model: 0 lowest estimate, 7 best, 15 high
    kb: float = 136.0             # N.m roll-in moment per rad of drift on top of the strips: 0.79 x weight x beam, from CFD at 10 m/s, 3 deg of
                                  # yaw, and tank tests of upright prisms
    servo_lag: float = 0.06       # s, rudder servo; its speed limit is separate
    seed: int = 1
    scale: dict = field(default_factory=dict)   # multipliers: thrust, drag, side, rudder, izz, mass


class Boat:
    """Common 3-DOF integration, wind, IMU synthesis. Subclasses supply forces()."""
    # Kill board, firmware/estop/include/kill_logic.h: the pulse on kill_channel must be >= 1300 us and move by AP_STEP every AP_ALIVE
    kill_channel = None
    AP_STEP, AP_ALIVE, LINK_TIMEOUT = 25, 0.40, 0.75       # us, s, s without a radio frame
    DEBOUNCE, DROP, PRECHARGE = 0.06, 0.05, 1.5            # s: input filter, contactor release, precharge before closing

    def __init__(self, env: Env, heading_deg=0.0):
        self.env, self.rng, self.t = env, random.Random(env.seed), 0.0
        self.x = self.y = self.u = self.v = self.r = 0.0
        self.psi = math.radians(heading_deg)
        self.gx = self.gy = 0.0
        self.roll = self.pitch = self.lean = self.trim = 0.0
        self.p = 0.0                                 # roll rate, starboard down positive
        self.vib = [0.0, 0.0, 0.0]
        self.i_batt = 0.0
        self.contactor, self.t_cut = True, math.inf      # t_cut: when the kill link or the red button cuts the power
        self._t_perm = self._t_deny = self._ap_ref = self._t_move = 0.0
        self.pulse_gap = 0.0                               # longest time between two moves of the permission pulse while the power was on
        self.reset()
        self.held = False                            # True: someone is holding the boat at the start
        self.energy_wh = 0.0
        self.phase = [self.rng.uniform(0, 6.28) for _ in range(6)]
        c = math.radians(env.current_dir)
        self.cn, self.ce = env.current * cos(c), env.current * sin(c)
        w = math.radians(env.wind_dir + 180)
        self.wn, self.we = env.wind * cos(w), env.wind * sin(w)
        k = env.scale
        self.k = {n: k.get(n, 1.0) for n in ('thrust', 'drag', 'side', 'rudder', 'izz', 'mass')}

    # subclass interface: (X, Y, N) from water-relative ur, vr, actuators already stepped
    def forces(self, ur, vr, dt, pwm): raise NotImplementedError
    def rest_attitude(self): return 0.0, 0.0      # (lean, trim) [rad]

    def wind_load(self, ur_ground, vr_ground, front, side, cd, arm):
        """Wind force on top of the still-air drag, which the resistance table already contains."""
        s, c = sin(self.psi), cos(self.psi)
        wn, we = self.wn + self.gx, self.we + self.gy
        ax, ay = wn * c + we * s - ur_ground, -wn * s + we * c - vr_ground
        q = 0.5 * RHO_AIR * cd
        x = q * front * (ax * abs(ax) + ur_ground * abs(ur_ground))
        y = q * side * ay * hypot(ax, ay)
        return x, y, y * arm

    def reset(self):
        """Somebody holds the reset button on the boat. The kill board waits for permission again."""
        self.permitted = self.latched = False; self._t_deny = self.t

    def kill_board(self, pwm):
        """Permission lost once it has been there: open for good, until reset()."""
        if self.kill_channel is None: return
        us = pwm[self.kill_channel - 1]
        if us < 1300: self._ap_ref = 0; self._t_move = -9.0
        elif not self._ap_ref: self._ap_ref = us
        elif abs(us - self._ap_ref) >= self.AP_STEP:
            if self.permitted: self.pulse_gap = max(self.pulse_gap, self.t - self._t_move)
            self._ap_ref, self._t_move = us, self.t
        if self.t - self._t_move < self.AP_ALIVE and self.t < self.t_cut:
            self._t_perm = self.t; on = self.t - self._t_deny
            if on >= self.DEBOUNCE and not self.latched: self.permitted = True
            if on >= self.DEBOUNCE + self.PRECHARGE and not self.latched: self.contactor = True
        else:
            self._t_deny = self.t; off = self.t - self._t_perm
            if off >= self.DEBOUNCE and self.permitted: self.latched = True
            if off >= self.DEBOUNCE + self.DROP: self.contactor = False

    def gusts(self, dt):
        e = self.env
        a = math.exp(-dt / 4.0); s = e.gust * e.wind * math.sqrt(1 - a * a)
        self.gx, self.gy = a * self.gx + s * self.rng.gauss(0, 1), a * self.gy + s * self.rng.gauss(0, 1)

    def step(self, dt, pwm):
        self.gusts(dt)
        self.kill_board(pwm)
        if self.held:
            self.u = self.v = self.r = 0.0
        sp, cp = sin(self.psi), cos(self.psi)
        ur = self.u - (self.cn * cp + self.ce * sp)
        vr = self.v - (-self.cn * sp + self.ce * cp)
        X, Y, N = self.forces(ur, vr, dt, pwm)
        m = self.m
        ax = (X + (m + self.may) * vr * self.r) / (m + self.max)
        ay = (Y - (m + self.max) * ur * self.r) / (m + self.may)
        # accelerations above are of the water-relative velocity; current is steady so ground velocity shares them
        if self.held: ax = ay = N = 0.0
        self.u += ax * dt; self.v += ay * dt
        self.r += N / (self.izz + self.mrr) * dt
        # current expressed in the rotating body frame changes as the boat yaws
        self.u += (-self.cn * sp + self.ce * cp) * self.r * dt
        self.v -= (self.cn * cp + self.ce * sp) * self.r * dt
        self.psi = (self.psi + self.r * dt + math.pi) % (2 * math.pi) - math.pi
        vn, ve = self.u * cp - self.v * sp, self.u * sp + self.v * cp
        self.x += vn * dt; self.y += ve * dt
        self.t += dt
        self.energy_wh += self.i_batt * self.v_batt * dt / 3600.0
        # inertial acceleration in body axes, for the IMU
        self.abx = ax - vr * self.r; self.aby = ay + ur * self.r
        self.vn, self.ve = vn, ve
        return self.imu(dt)

    def imu(self, dt):
        """Roll, pitch and heave: quasi-static lean/trim plus wave motion with consistent rates; vibration on the accelerometer."""
        e, t = self.env, self.t
        lean, trim = self.rest_attitude()
        a = dt / 0.35
        dl, dtr = (lean - self.lean) * a, (trim - self.trim) * a
        self.lean += dl; self.trim += dtr
        # encounter frequency rises with speed (head sea, 0.4 Hz wind chop, ~10 m wavelength)
        w = 2 * math.pi * (0.4 + max(self.u, 0) / 10.0)
        self.phase[0] += w * dt; self.phase[1] += 1.37 * w * dt; self.phase[2] += 0.61 * w * dt
        A = e.chop
        roll_w, p_w = A * .06 * sin(self.phase[0]), A * .06 * w * cos(self.phase[0])
        pit_w, q_w = A * .035 * sin(self.phase[1]), A * .035 * 1.37 * w * cos(self.phase[1])
        hz = 0.10 * A / (1 + 0.15 * abs(self.u))          # hull rides over short chop as it speeds up
        w3 = 0.61 * w
        z, vz, az = hz * sin(self.phase[2]), hz * w3 * cos(self.phase[2]), -hz * w3 * w3 * sin(self.phase[2])
        roll, pitch = self.lean + roll_w, self.trim + pit_w
        p, q = dl / dt + p_w, dtr / dt + q_w
        self.roll, self.pitch, self.p = roll, pitch, p
        sr, cr, st, ct = sin(roll), cos(roll), sin(pitch), cos(pitch)
        # specific force: level-frame acceleration minus gravity, rotated by pitch then roll
        fx, fy, fz = self.abx, self.aby, az - G
        bx = fx * ct - fz * st
        tz = fx * st + fz * ct
        by, bz = fy * cr + tz * sr, -fy * sr + tz * cr
        return self.sensors(dt, 0.15 + A * 0.22 * abs(self.u), (p - self.r * st, q * cr + self.r * ct * sr, self.r * ct * cr - q * sr),
                            (bx, by, bz), z, vz)        # slamming + motor vibration, 2.3 m/s2 rms at 10 m/s full chop

    def sensors(self, dt, rms, gyro, acc, z, vz):
        """What SITL reads. rms [m/s2]: vibration and slamming on the accelerometer."""
        b = math.exp(-dt / 0.02); g = rms * math.sqrt(1 - b * b); n = self.rng.gauss
        for i in range(3): self.vib[i] = b * self.vib[i] + g * n(0, 1)
        return dict(gyro=[w + n(0, .004) for w in gyro], acc=[a + k * v for a, k, v in zip(acc, (.4, .4, 1), self.vib)],
                    pos=(self.x, self.y, z), att=(self.roll, self.pitch, self.psi), vel=(self.vn, self.ve, vz))


def _load(name): return yaml.safe_load((REPO / name / 'design.yaml').read_text())


class PepBoat(Boat):
    """Planing monohull, one propeller, one rudder. SERVO1 rudder, SERVO3 throttle, SERVO9 contactor permission."""
    kill_channel = 9
    # wetted keel length and transom draft against speed: static hydrostatics below 3 m/s, Savitsky equilibrium above 4 m/s
    VK = [0, 2, 3, 4, 5, 6, 8, 10, 12]
    LK = [1.90, 1.85, 1.50, 1.20, 1.12, 1.10, 1.15, 1.23, 1.33]
    DT = [.086, .095, .13, .160, .131, .107, .078, .061, .051]
    TRIM = [0.5, 1.5, 5.0, 7.7, 6.7, 5.6, 3.9, 2.8, 2.2]

    def __init__(self, env, heading_deg=0.0, design=None):
        super().__init__(env, heading_deg)
        d = design or _load('pep'); h, p = d['hydro'], d['propulsion']; k = self.k
        m = d['mass_kg']['all_up'] if isinstance(d['mass_kg'], dict) else d['mass_kg']
        self.m, self.izz = m * k['mass'], h['izz'] * k['izz']
        self.max, self.may, self.mrr = .05 * self.m, .25 * self.m, .25 * self.izz
        sys.path.insert(0, str(REPO / 'engineering'))
        from navarch import bseries
        self.rv, self.rf = zip(*h['resistance'])
        self.lcg = d['lcg_from_transom']
        self.ar, self.xr = h['rudder_area_m2'] * k['rudder'], p['rudder_x_from_cg']
        self.d_max = math.radians(p.get('rudder_max_deg', 30))
        self.cla = 2.9                                   # /rad, aspect ratio 2 spade under a flat hull (Whicker & Fehlner)
        self.tmax = p['thrust_max_n']
        q = p['prop']; self.D = q['d_mm'] / 1000
        self.duty = self.q = 0.0
        self.J = [i * .05 for i in range(33)]
        self.KT = [float(bseries.kt(j, q['p_d'], q['ear'], q['z'])) for j in self.J]
        self.KQ = [1.055 * float(bseries.kq(j, q['p_d'], q['ear'], q['z'])) for j in self.J]      # small-blade friction, as in the propulsion study
        self.wake, self.cosph = .97, .953 * cos(math.radians(p['shaft_angle_deg']))      # .953: thrust deduction
        b = yaml.safe_load((REPO / 'pep/electrical/netlist.yaml').read_text())['system']
        self.cells, self.cap = b['cells'], b['capacity_ah']
        self.rb = .0036 * self.cells * 8 / self.cap + .006          # 3.6 mohm per 8 Ah cell plus leads (engineering/validation/propulsion)
        self.used_ah, self.v_batt = 0.0, self.cells * 4.2
        self.n = self.thrust = self.delta = 0.0
        self.t_fet = self.t_motor = 30.0                 # deg C
        self.cooling = 1.0                               # 0 = water pick-up blocked
        self.jam = None                                  # rudder linkage stuck at this pulse width
        self.limp = False                                # rudder servo without power: the blade turns with the water
        self._frame, self._us = 0.0, 1500                # servo pulses go out at 50 Hz (SERVO_RATE)

    USED = [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1]                          # LiPo rest voltage per cell, engineering/validation/propulsion/drive.py
    OCV = [4.20, 4.08, 4.02, 3.95, 3.87, 3.82, 3.79, 3.75, 3.71, 3.65, 3.61, 3.27]
    # Flipsky 80100 130KV with a 75100 controller in duty mode; numbers from engineering/validation/propulsion/out/drive.json
    KV, NM_A, RM, I_MOTOR, I_BATT, RAMP = 130 / 60, .0708, .065, 85.0, 80.0, 1.5     # rps/V, Nm/A, ohm, A, A, s from zero to full
    N_MAX = 4380 / 60                                     # rps, limit set in the controller

    def propulsion(self, ur, dt, pwm):
        s = clamp((pwm - 1500) / 500.0, -1, 1) if pwm > 800 else 0.0
        if abs(s) < .03 or not self.contactor: s = 0.0
        up = abs(s) > abs(self.duty)
        self.duty += clamp(s - self.duty, *((-dt / self.RAMP, dt / self.RAMP) if up else (-dt / .2, dt / .2)))
        n0 = self.KV * (self.duty * self.v_batt - self.RM * self.q / self.NM_A)
        n = self.n + (clamp(n0, -self.N_MAX, self.N_MAX) - self.n) * dt / .15                     # rotor + ESC lag 150 ms
        va = max(ur, 0) * self.wake
        an = max(abs(n), 1e-3)
        j = min(va / (an * self.D), 1.6)
        q0 = RHO * n * abs(n) * self.D ** 4
        kt, kq = interp(j, self.J, self.KT), interp(j, self.J, self.KQ)
        if n < 0: kt, kq = .6 * kt, kq                            # astern: blades run backwards
        T, P = q0 * kt, 2 * math.pi * an * abs(q0) * self.D * max(kq, 0)
        T, P = T * self.k['thrust'], P * max(self.k['thrust'], .1)
        q = P / (2 * math.pi * an)
        hot = clamp((100 - max(self.t_motor, self.t_fet)) / 15, .05, 1)      # the controller backs off between 85 and 100 deg C
        f = min(1.0, self.tmax / max(abs(T), 1e-6), hot * self.I_MOTOR * self.NM_A / max(q, 1e-6), self.I_BATT * self.v_batt * .86 / max(P, 1e-6))
        if f < 1: n *= .5 + .5 * math.sqrt(f)                      # current limit: rotor cannot reach the commanded speed
        T, P = T * f, P * f
        if s >= 0: T = max(T, -.02 * RHO * self.D ** 2 * va * va)  # no regeneration: the propeller freewheels
        if self.contactor is False: P = 0.0
        self.n, self.thrust, self.q = n, T, math.copysign(q * f, n)
        # temperatures: 9 % of shaft power stays in a 1.6 kg motor, 3 % in the controller; cooling values are guesses until the bench run
        self.t_motor += (.09 * P - 3.5 * self.cooling * (self.t_motor - 25)) / 720 * dt
        self.t_fet += (.03 * P - 1.6 * self.cooling * (self.t_fet - 25)) / 150 * dt
        ocv = self.cells * interp(self.used_ah / self.cap, self.USED, self.OCV)
        pe = P / .86 + 1.0                                        # motor and controller efficiency; everything else runs on the 12 V battery
        self.i_batt = pe / max(self.v_batt, 20)
        self.v_batt = ocv - self.i_batt * self.rb
        self.used_ah += self.i_batt * dt / 3600
        return T

    RUDDER_RATE = math.radians(240)                      # DFRobot SER0062 under load behind its 1.5:1 gear

    def steer(self, dt, us):
        """Rudder servo: takes a new pulse every 20 ms, then first-order lag and speed limit."""
        if self.t >= self._frame: self._frame, self._us = self.t + .02, us
        if self.limp:
            free = -atan2(self.v + self.xr * self.r, max(self.u, .5)); self.delta += (clamp(free, -self.d_max, self.d_max) - self.delta) * dt / .1; return
        p1 = self.jam or self._us
        cmd = clamp((p1 - 1500) / 500.0, -1, 1) * self.d_max if p1 > 800 else self.delta
        self.delta += clamp((cmd - self.delta) / max(self.env.servo_lag, dt), -self.RUDDER_RATE, self.RUDDER_RATE) * dt

    def forces(self, ur, vr, dt, pwm):
        T = self.propulsion(ur, dt, pwm[2])
        self.steer(dt, pwm[0])
        U, r, k = abs(ur), self.r, self.k
        X = -math.copysign(interp(U, self.rv, self.rf), ur) * k['drag'] + T * self.cosph
        # hull side force: slender-body lift on the triangular wetted profile (acts Lk/3 ahead of the transom) + cross-flow drag
        Lk, dt_ = interp(U, self.VK, self.LK), interp(U, self.VK, self.DT)
        mt = .8 * RHO * math.pi / 2 * dt_ ** 2 * k['side']
        xc = Lk / 3 - self.lcg if U > 3 else (.15 - .10 * U)      # displacement mode: Munk moment moves it forward
        yl = -U * mt * (vr + xc * r)
        Y, N = yl, yl * xc - U * mt * Lk ** 2 / 18 * r
        q = .5 * RHO * .9 * k['side']
        for i in range(6):
            s = (i + .5) / 6
            xi, di = s * Lk - self.lcg, dt_ * (1.6 * (1 - s) + .2)
            vi = vr + xi * r
            f = -q * di * Lk / 6 * vi * abs(vi)
            Y += f; N += f * xi
        # rudder in the propeller race (half the momentum-theory jet, 70% of the span immersed in it)
        va = ur * self.wake
        jet = math.sqrt(max(va * va + max(T, 0) * 8 / (RHO * math.pi * self.D ** 2), 0))
        ue = .3 * va + .7 * (va + .5 * (jet - va))
        ve = vr + self.xr * r
        V2 = ue * ue + ve * ve
        al = self.delta + atan2(ve, max(ue, .05))
        clm = interp(U, [0, 6, 10, 13], [1.05, 1.0, .65, .5])     # surface-piercing foil behind the transom ventilates with speed
        cl = abs(self.cla * al)
        if cl > clm: cl = clm * (1 - .35 * min((cl - clm) / (2 * clm), 1))                  # stalled: loses up to 35%
        cl = math.copysign(cl, al)
        L = .5 * RHO * V2 * self.ar * cl * (1 if ue > 0 else -.6)
        D = .5 * RHO * V2 * self.ar * (cl * cl / 6.0 + .3 * sin(al) ** 2)
        Y -= L * cos(self.delta) if ue > 0 else L; X -= D + abs(L * sin(self.delta)) * .3
        N -= L * self.xr
        wx, wy, wn = self.wind_load(self.u, self.v, .20, .38, .9, .10)
        return X + wx, Y + wy, N + wn

    def rest_attitude(self):
        g = clamp(self.u * self.r / G, -.6, .6)
        return .35 * g, math.radians(interp(abs(self.u), self.VK, self.TRIM))    # leans into the turn


class X4Boat(Boat):
    """Catamaran with four fixed thrusters. SERVO1..4 = ArduRover Omni-X motors 1..4 = FS, AS, AP, FP."""
    ORDER = ('FS', 'AS', 'AP', 'FP')

    def __init__(self, env, heading_deg=0.0, design=None):
        super().__init__(env, heading_deg)
        d = design or _load('roboboat'); h, p, k = d['hydro'], d['propulsion'], self.k
        self.m, self.izz = d['mass_kg'] * k['mass'], h['izz'] * k['izz']
        a = h['added_mass']; self.max, self.may, self.mrr = a['surge'], a['sway'], a['yaw']
        self.h, self.w = h, d['windage']
        t, l, b = math.radians(p['toe_deg']), p['half_l'], p['half_b']
        geo = {'FP': (l, -b, t), 'FS': (l, b, -t), 'AP': (-l, -b, -t), 'AS': (-l, b, t)}
        self.geo = [(cos(g), sin(g), x * sin(g) - y * cos(g)) for x, y, g in (geo[n] for n in self.ORDER)]
        self.tf, self.tr = p['thrust_fwd_n'] * k['thrust'], p['thrust_rev_n'] * k['thrust']
        self.s, self.v_batt = [0.0] * 4, 16.2

    def forces(self, ur, vr, dt, pwm):
        X = Y = N = P = 0.0
        for i, (cx, cy, cn) in enumerate(self.geo):
            c = clamp((pwm[i] - 1500) / 400.0, -1, 1) if pwm[i] > 800 else 0.0     # 1100-1500-1900 us ESC
            c = 0.0 if abs(c) < .0625 or not self.contactor else c                   # +-25 us dead band
            self.s[i] += (c - self.s[i]) * dt / .12
            s = self.s[i]
            T = (.25 * abs(s) + .75 * s * s) * (self.tf if s > 0 else -self.tr)
            T *= clamp(1 - .12 * ur * (1 if s > 0 else -1), .4, 1.2)                 # static thrust falls with inflow
            X += T * cx; Y += T * cy; N += T * cn; P += abs(s) ** 3 * 230
        self.i_batt = (P + 35) / self.v_batt
        h, kd = self.h, self.k['drag']
        X -= kd * (h['surge']['lin'] + h['surge']['quad'] * abs(ur)) * ur
        Y -= kd * (h['sway']['lin'] + h['sway']['quad'] * abs(vr)) * vr
        N -= kd * (h['yaw']['lin'] + h['yaw']['quad'] * abs(self.r)) * self.r
        wx, wy, wn = self.wind_load(self.u, self.v, self.w['front_area'], self.w['side_area'], self.w['cd'], .05)
        return X + wx, Y + wy, N + wn


class Bridge:
    """UDP endpoint for one SITL instance. Call run() in a thread or as a process; `hook(boat)` runs every step."""

    def __init__(self, boat, port=9002, rate=400, hook=None):
        self.boat, self.dt, self.hook, self.stop = boat, 1.0 / rate, hook, False
        self.hung = False                                # True: the autopilot is frozen, its timers repeat the last pulses, the boat sails on
        self.pwm = [0] * 16
        self._clock, self._t_clock = 0, -9.0
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try: self.sock.bind(('127.0.0.1', port))                  # no SO_REUSEADDR: two runs on one port would mix their boats
        except OSError: raise RuntimeError(f'port {port} is taken: another simulator uses instance {(port - 9002) // 10}') from None
        self.sock.settimeout(1.0)

    def run(self):
        last, b, fmt = None, self.boat, struct.Struct('<HHI16H')
        while not self.stop:
            if self.hung:
                b.step(self.dt, self.pwm); time.sleep(self.dt / 10)
                if self.hook: self.hook(b)
                continue
            try: data, addr = self.sock.recvfrom(256)
            except socket.timeout: continue
            except OSError: break
            if len(data) != fmt.size: continue
            magic, _, frame, *pwm = fmt.unpack(data)
            if magic != 18458: continue
            if frame != last:                        # a repeated frame is SITL asking for a resend
                self.pwm = pwm
                # Lua runs in its own thread, which a busy computer starves while simulated time races on. CLOCK_LUA on output 16 shows how far
                # it has come; late means real time for it to catch up.
                if pwm[15] != self._clock: self._clock, self._t_clock = pwm[15], b.t
                if .0125 < b.t - self._t_clock < 1: time.sleep(.001)
                s = b.step(self.dt, pwm); last = frame
                if self.hook: self.hook(b)
            g, a, p, e, v = s['gyro'], s['acc'], s['pos'], s['att'], s['vel']
            self.sock.sendto((
                '\n{"timestamp":%.6f,"imu":{"gyro":[%.5f,%.5f,%.5f],"accel_body":[%.4f,%.4f,%.4f]},'
                '"position":[%.4f,%.4f,%.4f],"attitude":[%.5f,%.5f,%.5f],"velocity":[%.4f,%.4f,%.4f],'
                '"battery":{"voltage":%.3f,"current":%.2f}}\n'
                % (b.t, *g, *a, *p, *e, *v, b.v_batt, b.i_batt)).encode(), addr)
        self.sock.close()


BOATS = {'pep': PepBoat, 'roboboat': X4Boat}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('boat', choices=BOATS)
    for n, d in (('wind', 0), ('wind-dir', 0), ('current', 0), ('current-dir', 0), ('chop', .5), ('heading', 0)):
        ap.add_argument('--' + n, type=float, default=d)
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--port', type=int, default=9002)
    ap.add_argument('--scale', type=json.loads, default={}, help='e.g. \'{"side":0.8}\'')
    a = ap.parse_args()
    env = Env(a.wind, a.wind_dir, .15, a.current, a.current_dir, a.chop, a.seed, a.scale)
    Bridge(BOATS[a.boat](env, a.heading), a.port).run()
