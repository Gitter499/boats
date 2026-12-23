"""pep_rolldamp.lua run in a plain Lua interpreter with a made-up autopilot around it: can the damper ever push the rudder past its limit
in the wrong direction? Needs `pip install lupa`; the same script runs in the real autopilot in test_pep_sitl.py."""
import math
import random
from pathlib import Path

import pytest

lupa = pytest.importorskip('lupa')
AP = Path(__file__).resolve().parents[1] / 'ardupilot'
from ardupilot.sitl import read_params  # noqa: E402

MOCK = """
T, par, out, log = 0, {}, nil, {}
local mt = {__sub = function(a, b) return setmetatable({x = a.x - b.x}, getmetatable(a)) end}
mt.__index = {tofloat = function(s) return s.x end}
function micros() return setmetatable({x = T * 1e6}, mt) end
param = {add_table = function() return true end, add_param = function(_, _, n, name, v) local k = 'PRD_' .. name; if par[k] == nil then par[k] = v end; return true end}
function Parameter(k) return {get = function() return par[k] end, set = function(_, v) par[k] = v end} end
gcs = {send_text = function(_, _, s) log[#log + 1] = s end}
logger = {write = function() end}
arming = {is_armed = function() return true end}
p, roll, v, steer = 0, 0, 0, 0
ahrs = {get_gyro = function() return {x = function() return p end} end, get_roll_rad = function() return roll end,
        get_velocity_NED = function() return {xy = function() return {length = function() return v end} end} end}
SRV_Channels = {find_channel = function() return 0 end, get_output_scaled = function() return steer end,
                set_output_pwm_chan_timeout = function(_, _, us) out = us end}
"""


class Rig:
    """Steps the script at 100 Hz. Angles in degrees; + rudder and + roll are to starboard."""
    def __init__(self, **over):
        self.L = L = lupa.LuaRuntime(); L.execute(MOCK); self.g = L.globals()
        for k, x in {**read_params(AP / 'pep.param'), **over}.items(): self.g.par[k] = x
        self.f = L.execute((AP / 'scripts/pep_rolldamp.lua').read_text())[0]; self.g.T = 1.5

    def step(self, v, roll, p, stick, noise=True):
        g = self.g; g.T += .01; base = g.par['MOT_SPD_SCA_BASE']
        g.v, g.roll, g.p = v, math.radians(roll), math.radians(p) + (random.gauss(0, 1e-3) if noise else 0)
        g.steer = 4500 * stick * min(1, base / max(v, .1)); g.out = None        # what ArduRover makes of a stick or loop demand of -1 to 1
        r = self.f(); assert g.out is not None, list(g.log.values())
        self.f = r[0]; return (g.out - 1500) * 30 / 500                         # linkage: 500 us = 30 deg


def limit(v): return min(20, 140 / v)
def extra(v): return max(limit(v), min(30, 195 / v))


EPS = .12


def test_limits_hold_everywhere():
    r = Rig(); random.seed(1); beyond = 0
    for _ in range(40000):
        v, roll, p, stick = random.uniform(1.1, 12), random.uniform(-60, 60), random.uniform(-150, 150), random.choice((-1, 0, 1, random.uniform(-1, 1)))
        d = r.step(v, roll, p, stick)
        low, high = (d, -d) if roll > 0 else (-d, d)                            # rudder towards the low side adds roll
        assert low <= limit(v) + EPS, (v, roll, p, stick, d)
        assert high <= extra(v) + EPS, (v, roll, p, stick, d)
        if high > limit(v) + EPS:
            beyond += 1; assert p * roll > 0, 'only while the boat is still going down'
    assert beyond > 100


@pytest.mark.parametrize('v', (4, 6, 8, 10, 11))
def test_pilot_hard_over_and_no_roll(v):
    r = Rig()
    for stick in (-1, 1):
        assert abs(r.step(v, 0, 0, stick)) == pytest.approx(limit(v), abs=EPS)
        for p in (-150, 150): assert abs(r.step(v, 0, p, stick)) <= limit(v) + EPS, 'upright: no extra to either side'


def test_extra_is_there_and_ends():
    r = Rig(); D = [-r.step(6, 25, 150, 0) for _ in range(200)]
    assert D[0] == pytest.approx(30, abs=.2) and max(D[65:]) <= limit(6) + EPS, 'a roll rate that never ends is a broken sensor'


@pytest.mark.parametrize('roll', (-30, 0, 30))
def test_frozen_gyro_turns_the_damper_off(roll):
    r = Rig(); D = [r.step(6, roll, 100, 0, noise=False) for _ in range(100)]
    assert all(abs(d) < .1 for d in D[12:])


def test_frozen_roll_angle():
    """Roll angle stuck at 30 deg to starboard while the boat really swings +-30 deg: rudder into the real roll may pass the limit only
    while the damper brakes a swing back, and not for longer than 0.6 s."""
    r = Rig(); run = worst = 0
    for i in range(1000):
        a = 2 * math.pi * i / 120; real, p = 30 * math.sin(a), 30 * 2 * math.pi / 1.2 * math.cos(a)
        d = r.step(8, 30, p, 0); into = d if real > 0 else -d
        run = run + 1 if into > limit(8) + EPS else 0; worst = max(worst, run)
    assert worst <= 61


@pytest.mark.parametrize('sign', (1, -1))
def test_sign_belongs_to_roll_and_rate(sign):
    """A board mounted the other way round reports roll and roll rate with the opposite sign; PRD_SIGN -1 must repair both."""
    r = Rig(PRD_SIGN=sign); d = r.step(6, 25 * sign, 150 * sign, 0); assert d == pytest.approx(-30, abs=.2)
    r = Rig(PRD_SIGN=sign); d = r.step(6, 25 * sign, -150 * sign, 0); assert d == pytest.approx(20, abs=.2)
