--[[ PEP roll damper: rudder against roll rate, on top of whatever steers (AUTO, GUIDED or the pilot).

  At 10 m/s across 0.10 m chop this hull can capsize; rudder = -PRD_GAIN x roll rate stops the heel-yaw-drift feedback that does it.
  Starboard side going down (positive roll rate) must give rudder to port. The wrong sign drives the roll, hence PRD_TEST for the
  bench (checklist.py). Afloat, pep_supervisor.lua slows the boat when it rolls too far and, past 45 deg, opens the contactor and
  switches the damper off by writing -1 to PRD_BEAT.

  How it fails: SERVO1 keeps its normal function "ground steering". This script only lays a pulse over it that expires after 60 ms, so if
  the script stops, crashes or runs late, plain steering is back on the servo without any code running. pep_supervisor.lua watches PRD_BEAT
  and then slows the boat to a speed that needs no damping.
]]
local HZ, KEY, EXPIRE = 100, 76, 60       -- 1/s, parameter table, ms
assert(param:add_table(KEY, 'PRD_', 8), 'PRD: param table')
local n = 0
local function P(name, default)
  n = n + 1
  assert(param:add_param(KEY, n, name, default), 'PRD: ' .. name)
  return Parameter('PRD_' .. name)
end
local GAIN  = P('GAIN', 0.20)     -- rad of rudder per rad/s of roll. 0 = off
local SIGN  = P('SIGN', 1)        -- 1 or -1; bench check: starboard side down -> trailing edge to port
local V0    = P('V0', 1)          -- m/s, no damping below, full damping 3 m/s above
local TEST  = P('TEST', 0)        -- 1 = work at standstill while disarmed (bench check), 2 = crash, 3 = run at 10 Hz (failure drills)
local OUT   = P('OUT', 195)       -- deg x m/s: damping that steers out of a roll may use OUT / speed, 30 deg at most, from 15 deg of roll. 0 = no extra
local BEAT  = P('BEAT', 0)        -- written here: counts up while working, -2 too slow. -1 = switched off by the supervisor
local BASE  = Parameter('MOT_SPD_SCA_BASE')

local STEER, FULL, DEG = 26, 4500, 20                        -- servo function, its full scale, rudder angle at SERVO1_MAX in degrees
local INFO, CRIT = 6, 2
local last, v, beat, late, dead, tick = micros(), 0, 0, 0, false, 0
local p0, still, over = 0, 0, 0                              -- last roll rate, how long it has not changed, how long the extra was in use
local chan = assert(SRV_Channels:find_channel(STEER), 'PRD: no steering servo')
local S = {}
for _, k in ipairs({'MIN', 'MAX', 'TRIM', 'REVERSED'}) do S[k] = Parameter(string.format('SERVO%d_%s', chan + 1, k)) end

local function clamp(x, lo, hi) return math.max(lo, math.min(hi, x)) end

local function update()
  local now = micros(); local dt = (now - last):tofloat() * 1e-6; last = now
  if dead then return end
  late = dt > EXPIRE * 0.001 and late + 1 or math.max(0, late - 2 * dt)       -- forgets one late pass in half a second
  if late > 5 then
    BEAT:set(-2); dead = true; gcs:send_text(CRIT, string.format('PRD: too slow (%.0f ms), roll damping off', dt * 1000)); return
  end
  if beat > 0 and BEAT:get() < 0 then dead = true; gcs:send_text(CRIT, 'PRD: switched off'); return end
  beat = beat % 10000 + 1; BEAT:set(beat)

  local vel = ahrs:get_velocity_NED()
  v = vel and vel:xy():length() or math.max(0, v - 3 * dt)                     -- navigation lost: assume the boat coasts down
  local p, roll, fade = ahrs:get_gyro():x(), ahrs:get_roll_rad() * SIGN:get(), clamp((v - V0:get()) / 3, 0, 1)
  if TEST:get() == 2 then error('stopped on purpose') end
  if TEST:get() == 1 and not arming:is_armed() and v < 1 then fade = 1 end

  local steer, demand = SRV_Channels:get_output_scaled(STEER), 0
  if fade > 0 then
    still = p == p0 and still + dt or 0; p0 = p                                -- a live gyro never repeats itself for long
    if still > 0.1 then p = 0 end
    demand = -SIGN:get() * GAIN:get() * fade * p / math.rad(DEG) * FULL
    -- Plain steering stays inside SERVO1_MIN/MAX and MOT_SPD_SCA_BASE. The hull banks into a turn, so rudder towards the low side adds
    -- roll and never gets more than that. Damping towards the high side may go further, but not for longer than half a roll takes.
    local into = BASE:get() > 0 and math.min(1, BASE:get() / math.max(v, 1)) or 1
    local away = math.max(into, math.min(30, OUT:get() / math.max(v, 1)) / DEG)
    away = over < 0.6 and into + (away - into) * clamp(math.abs(roll) / math.rad(15), 0, 1) or into
    local out = clamp(clamp(steer / FULL, -into, into) + demand / FULL, roll > 0 and -away or -into, roll < 0 and away or into)
    if math.abs(out) > into + 0.01 then over = over + dt; if over >= 0.6 then over = 3 end else over = math.max(0, over - dt) end
    if S.REVERSED:get() > 0 then out = -out end
    local us = S.TRIM:get() + out * (out > 0 and S.MAX:get() - S.TRIM:get() or S.TRIM:get() - S.MIN:get())
    SRV_Channels:set_output_pwm_chan_timeout(chan, math.floor(us + 0.5), EXPIRE)
  end
  tick = (tick + 1) % 4
  if tick == 0 then logger:write('PRDM', 'P,Str,Dmp,V,Dt', 'fffff', p, steer / FULL, demand / FULL, v, dt) end
end

local function guarded()
  local ok, err = pcall(update)
  if not ok then gcs:send_text(CRIT, 'PRD: ' .. tostring(err):sub(-44)); return end       -- not rescheduled: plain steering, supervisor slows down
  return guarded, TEST:get() == 3 and 100 or 1000 // HZ
end

gcs:send_text(INFO, 'PRD: roll damper running')
return guarded, 1500
