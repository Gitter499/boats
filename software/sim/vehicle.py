"""3-DOF surge/sway/yaw boat: rigid body plus added mass with Coriolis terms, linear and quadratic damping relative to the
water, lagged thrusters whose thrust falls with inflow speed, and wind load from the relative wind. Implements helm Vehicle.

Coefficients come from roboboat/design.yaml. `param_spread` perturbs them per seed, because the real boat will not match
the estimates and a controller tuned on the exact model would prove nothing.
"""
from __future__ import annotations
import math
from typing import Callable, Optional

from helm.control.allocation import Allocator
from helm.mission.config import merge
from helm.types import Command, NavState, PayloadCommand

RHO_AIR = 1.225


class SimVehicle:
    """step(dt, wind, current) advances truth; state() is what the autopilot reports (truth if no nav sensor is given)."""

    def __init__(self, cfg: dict, pose=(0.0, 0.0, 0.0), rng=None, nav_sensor: Optional[Callable[['SimVehicle'], NavState]] = None,
                 hydro: float = 1.0):
        d, v = cfg['design'], cfg['sim']['vehicle']
        self.alloc = Allocator(d)
        h = merge(d['hydro'], v['hydro'])                        # v['hydro']: what the simulated boat has and the controller does not know
        k = (lambda x, s=v['param_spread']: x * hydro * (1 + rng.uniform(-s, s))) if rng is not None else (lambda x: x * hydro)
        self.mx = d['mass_kg'] + k(h['added_mass']['surge'])
        self.my = d['mass_kg'] + k(h['added_mass']['sway'])
        self.iz = h['izz'] + k(h['added_mass']['yaw'])
        self.m = d['mass_kg']
        self.dx = (k(h['surge']['lin']), k(h['surge']['quad']))
        self.dy = (k(h['sway']['lin']), k(h['sway']['quad']))
        self.dn = (k(h['yaw']['lin']), k(h['yaw']['quad']))
        s = v['thruster_spread']
        self.gain = [1 + rng.uniform(-s, s) if rng is not None else 1.0 for _ in range(4)]
        self.B = self.alloc.B.tolist()
        self.tau, self.v0 = v['thruster_tau_s'], v['thruster_v0']
        w = d['windage']
        self.qx, self.qy = 0.5 * RHO_AIR * w['cd'] * w['front_area'], 0.5 * RHO_AIR * w['cd'] * w['side_area']
        self.cp_x, self.cp_s = v['wind_cp_x'], v['wind_cp_sin2'] * d['hull']['loa']
        self.x, self.y, self.psi = map(float, pose)
        self.u = self.v = self.r = 0.0
        self.t = 0.0
        self.thrust = [0.0] * 4
        self._demand = [0.0] * 4
        self.payload_cmd = PayloadCommand()
        self.nav_sensor = nav_sensor
        self.energy_j = 0.0                                      # rough: 0.07 N/W (7 gf/W) at every thrust level
        self.killed = False

    # -- helm.types.Vehicle ----------------------------------------------------------------------------------------
    def state(self) -> NavState:
        if self.nav_sensor is not None:
            return self.nav_sensor(self)
        return NavState(self.t, self.x, self.y, self.psi, self.u, self.v, self.r, battery_v=15.5)

    def command(self, cmd: Command) -> None:
        self._demand = self.alloc.thrusts(cmd)

    def payload(self, cmd: PayloadCommand) -> None:
        self.payload_cmd = cmd

    # -- physics ---------------------------------------------------------------------------------------------------
    def step(self, dt: float, wind=(0.0, 0.0), current=(0.0, 0.0)) -> None:
        """wind and current are the velocities [m/s, north, east] that the air and the water move with."""
        c, s = math.cos(self.psi), math.sin(self.psi)
        u, v, r = self.u, self.v, self.r
        ur = u - (c * current[0] + s * current[1])
        vr = v - (-s * current[0] + c * current[1])
        # thrusters
        a = min(dt / self.tau, 1.0)
        X = Y = N = 0.0
        for i in range(4):
            self.thrust[i] += a * ((0.0 if self.killed else self._demand[i]) - self.thrust[i])
            axx, ayy, ann = self.B[0][i], self.B[1][i], self.B[2][i]
            inflow = axx * ur + ayy * vr + ann * r               # water speed along the thruster axis
            f = self.thrust[i]
            f *= self.gain[i] * max(0.0, 1.0 - max(0.0, inflow if f > 0 else -inflow) / self.v0)
            X += axx * f; Y += ayy * f; N += ann * f
            self.energy_j += abs(self.thrust[i]) / 0.07 * dt
        # relative wind
        wu = c * wind[0] + s * wind[1] - u
        wv = -s * wind[0] + c * wind[1] - v
        w = math.hypot(wu, wv)
        fy = self.qy * w * wv
        X += self.qx * w * wu
        Y += fy
        # pressure centre moves towards the end the wind comes from; sin(2*angle) term as in Isherwood-type fits
        N += fy * self.cp_x - self.cp_s * self.qy * 2 * wu * wv
        # added-mass and rigid-body coupling, damping relative to the water
        xa, ya = self.mx - self.m, self.my - self.m
        X += self.m * v * r + ya * vr * r - (self.dx[0] + self.dx[1] * abs(ur)) * ur
        Y += -self.m * u * r - xa * ur * r - (self.dy[0] + self.dy[1] * abs(vr)) * vr
        N += -(ya - xa) * ur * vr - (self.dn[0] + self.dn[1] * abs(r)) * r
        self.u += dt * X / self.mx
        self.v += dt * Y / self.my
        self.r += dt * N / self.iz
        # semi-implicit: new velocities, mid-step heading
        psi = self.psi + 0.5 * dt * self.r
        c, s = math.cos(psi), math.sin(psi)
        self.x += dt * (c * self.u - s * self.v)
        self.y += dt * (s * self.u + c * self.v)
        self.psi += dt * self.r
        self.t += dt
