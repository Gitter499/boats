"""Physics sanity of the 3-DOF boat."""
import math

import pytest

from helm.mission.config import load
from helm.types import Command
from sim.vehicle import SimVehicle

CFG = load()


def settle(cmd, wind=(0, 0), current=(0, 0), t=40.0, psi=0.0):
    v = SimVehicle(CFG, (0, 0, psi))
    v.command(cmd)
    for _ in range(int(t / 0.02)):
        v.step(0.02, wind, current)
    return v


def test_terminal_speed_balances_drag():
    v = settle(Command(surge=0.15), t=15)                         # the bare hull is directionally unstable: rounding noise grows later
    h = CFG['design']['hydro']['surge']
    air = 0.5 * 1.225 * CFG['design']['windage']['cd'] * CFG['design']['windage']['front_area'] * v.u ** 2
    thrust = 0.15 * v.alloc.scale[0] * (1 - v.u * math.cos(math.radians(CFG['design']['propulsion']['toe_deg'])) / v.v0)
    assert (h['lin'] + h['quad'] * v.u) * v.u + air == pytest.approx(thrust, rel=0.01)
    assert abs(v.v) < 1e-6 and abs(v.r) < 1e-6


def test_signs():
    assert settle(Command(yaw=0.2), t=2).r > 0                    # clockwise from above
    assert settle(Command(sway=0.2), t=2).v > 0                   # to starboard
    v = settle(Command(), wind=(0, 6))                            # air moving east
    assert v.y > 1 and abs(v.x) < v.y


def test_current_carries_the_boat_and_makes_no_force_when_drifting():
    v = settle(Command(), current=(0.1, 0.0), t=200)
    assert v.u == pytest.approx(0.1, abs=0.01)


def test_free_boat_turns_beam_to_wind():
    v = settle(Command(), wind=(-6, 0), psi=0.2, t=60)            # wind from ahead: bow-on is not stable
    assert abs(math.cos(v.psi)) < 0.5


def test_thruster_lag():
    v = SimVehicle(CFG)
    v.command(Command(surge=0.5))
    for _ in range(round(CFG['sim']['vehicle']['thruster_tau_s'] / 0.02)):
        v.step(0.02)
    assert 0.55 < v.thrust[0] / v._demand[0] < 0.72


def test_hydro_scale_changes_the_plant():
    a, b = SimVehicle(CFG, hydro=0.7), SimVehicle(CFG, hydro=1.3)
    assert b.dy[1] / a.dy[1] == pytest.approx(1.3 / 0.7) and b.mx > a.mx
