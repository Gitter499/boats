"""PEP boat in six degrees of freedom with irregular waves: the strip model of engineering/validation/seakeeping steps the hull, PepBoat
supplies propeller, battery, rudder servo and kill board. Needs numba, and cadquery the first time (mass properties come from the CAD).

The seakeeping study found that this hull can capsize across 0.10 m chop at 10 m/s: heel makes it yaw and slip, the drift loads the
rudder and strut below the centre of gravity, and beyond 15 deg the hull rights itself no harder. None of that is in PepBoat.
Model state is relative to the water; a steady current is added on top. Limits: tank data behind it end at 30 deg of heel.
"""
from __future__ import annotations
import importlib.util, math, os, sys
from pathlib import Path
import numpy as np
from .json_bridge import G, REPO, PepBoat, interp

WAVE_DAMP = 3.0                                          # N.m.s/rad: roll damping at rest by the waves the hull makes. The strip model has none; a panel
                                                         # method (capytaine, V bottom 0.47 m wide, 86 mm deep) gives 2.1 at 5 rad/s and 4.6 at 7 rad/s
PLANING = 4.0                                            # m/s: the roll moment from drift was measured on planing hulls; it fades out below, or it would capsize a
                                                         # drifting boat at rest
TCG = 0.0066                                             # m to starboard: centre of gravity in the CAD (pep/build.py prints it)
FETCH = 600.0                                            # m of open water upwind: median over all directions at the PEP site (490 to 610 m at four points of
                                                         # engineering/validation/seakeeping/sites.json). 8 m/s of wind then raises 0.10 m, the accepted limit


def _study():
    """Modules of the study. Its pep.py is loaded under another name because this repository also has a package called pep."""
    d = Path(os.environ.get('BOATS_SEAKEEPING') or REPO / 'engineering/validation/seakeeping')      # another copy, while somebody edits the study
    for p in (str(REPO / 'engineering'), str(d)):
        if p not in sys.path: sys.path.append(p)
    import planing, waves
    if 'seakeeping_pep' not in sys.modules:
        q = importlib.util.spec_from_file_location('seakeeping_pep', d / 'pep.py'); m = importlib.util.module_from_spec(q)
        q.loader.exec_module(m); sys.modules['seakeeping_pep'] = m
    return sys.modules['seakeeping_pep'], planing, waves


class StripBoat(PepBoat):
    def __init__(self, env, heading_deg=0.0, design=None):
        super().__init__(env, heading_deg, design)
        pep, self.P, waves = _study(); P, k = self.P, self.k
        self.B = B = pep.Case(mass=self.m, lcg=self.lcg, tcg=TCG, kx=env.kx, kb=env.kb).B; b = B.b
        b[P.B_TMAX] = b[P.B_PWR] = 1e9                   # PepBoat knows what the motor can do
        b[P.B_G + 2] *= k['rudder']; b[P.B_CLA] *= k['rudder']      # lift slope of the blade
        # the study's drag is lower than design.yaml's resistance table; the difference goes on as a plain force
        V = np.arange(3, 13.); D = [B.equilibrium(v)['drag'] for v in V]
        self.gap = list(V), [np.interp(v, self.rv, self.rf) * k['drag'] - d for v, d in zip(V, D)]
        self.hs, tp = waves.jonswap_fetch(max(env.wind, .1), FETCH) if env.hs is None else (env.hs, 1.25 * math.sqrt(env.hs / .1))
        self.W = waves.train(self.hs, tp, env.wind_dir + 180, 24, env.seed) if self.hs > .005 else P.NOWAVE
        s = np.zeros(14); s[2] = -.05                    # settle at rest
        _, s, _ = B.run(s, 6., P.ctl(0., rudder=0., thrust=0.), dt=.0025, lock=np.array([0, 0, 1., 1, 1, 0]))
        s[:2] = 0; s[5] = self.psi; s[6:12] = 0; self.s, self.ox, self.oy, self.z0 = s, 0.0, 0.0, s[2]
        self.capsized, self.tilt = False, None           # tilt(t): roll angle given to the boat by hand while it is held

    def step(self, dt, pwm):
        P, s = self.P, self.s
        self.gusts(dt); self.kill_board(pwm)
        T = self.propulsion(s[6], dt, pwm[2]); self.steer(dt, pwm[0])
        self.t += dt; self.energy_wh += self.i_batt * self.v_batt * dt / 3600.0
        if self.held or self.capsized:                   # a person at the stern keeps it level until launch
            old = s[3]
            if self.tilt: s[3] = self.tilt(self.t)
            self.u = self.v = self.r = self.vn = self.ve = 0.0; self.p = (s[3] - old) / dt; self.roll, self.pitch = s[3], s[4]
            if not self.capsized:                        # and it floats up and down with the waves, so that letting go is no drop
                a, om, k, c, d, ph = self.W.T; q = k * (s[0] * c + s[1] * d) - om * self.t + ph; s[2] = self.z0 - (a * np.cos(q)).sum(); s[8] = -(a * om * np.sin(q)).sum()
            return self.sensors(dt, .05, (self.p, 0, 0), self._rest(s), self.z0, 0.0)
        gap = interp(s[6], *self.gap) * min(abs(s[6]) / 3, 1) ** 2 * (1 if s[6] > 0 else -1)
        s[12], s[13] = T * self.cosph / math.cos(self.B.b[P.B_EPS]) - gap, self.delta
        c = P.ctl(0., rudder=self.delta, thrust=s[12], wind=(self.wn + self.gx - self.cn, self.we + self.gy - self.ce))
        self.B.b[P.B_KB] = self.env.kb * min(1, max(s[6], 0) / PLANING) ** 2
        log, s, _ = self.B.run(s, 1.5 * dt, c, W=self.W, dt=dt, every=1, lock=P.FREE, t0=self.t - dt)       # one Runge-Kutta step
        s[9] *= 1 - dt * WAVE_DAMP / 1.44 * max(0, 1 - abs(s[6]) / 5)
        self.s = s; o = log[0]; w, a = o[7:13], o[15:21]             # body velocities and their rates at the start of the step
        if not np.isfinite(s).all() or abs(s[3]) > 1.5:
            self.capsized = True; self.s = np.array(o[1:15]); self.s[3] = 1.6; self.s[6:12] = 0; s = self.s
        self.ox += self.cn * dt; self.oy += self.ce * dt
        vn, ve = (s[0] - o[1]) / dt, (s[1] - o[2]) / dt
        self.x, self.y, self.psi = s[0] + self.ox, s[1] + self.oy, (s[5] + math.pi) % (2 * math.pi) - math.pi
        self.vn, self.ve = vn + self.cn, ve + self.ce; sp, cp = math.sin(self.psi), math.cos(self.psi)
        self.u, self.v = self.vn * cp + self.ve * sp, -self.vn * sp + self.ve * cp
        self.r, self.p, self.roll, self.pitch = s[11], s[9], s[3], s[4]
        g = self._rest(o[1:15])
        acc = (a[0] + w[4] * w[2] - w[5] * w[1] + g[0], a[1] + w[5] * w[0] - w[3] * w[2] + g[1], a[2] + w[3] * w[1] - w[4] * w[0] + g[2])
        return self.sensors(dt, .15 + .1 * abs(self.u), s[9:12], acc, s[2], (s[2] - o[3]) / dt)      # vibration; slamming is in the model

    @staticmethod
    def _rest(s):
        """Gravity as an accelerometer reads it at this attitude."""
        sr, cr, st, ct = math.sin(s[3]), math.cos(s[3]), math.sin(s[4]), math.cos(s[4])
        return G * st, -G * sr * ct, -G * cr * ct
