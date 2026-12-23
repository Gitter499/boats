--[[ RoboBoat guard: transmitter loss stops the motors even while the computer is steering, and the mode lamp tells the truth.

  ArduPilot restarts its RC timeout on every frame it accepts, and MAVLink overrides count as frames. With the computer sending
  overrides at 20 Hz a dead transmitter is therefore never noticed. The radio sends a square wave on RBG_HB_CH (EdgeTX: logical
  switch L1 = Timer 0.2 s on / 0.2 s off, mixed at +-100 % onto the channel); the last value freezes when the link drops.

  Lamp: the kill board shows green for >= 1800 us on its AP input, amber below. This script sends 2000 us exactly when the boat can move
  without a person: armed, and either in a self-driving flight mode, or in MANUAL with overrides enabled (ch7, as ArduPilot itself has
  latched it) while the computer is alive. If the script dies the output falls back to SERVO8_TRIM = 2000, green.
]]
local KEY = 75
assert(param:add_table(KEY, 'RBG_', 4), 'RBG: param table')
local function P(i, name, default)
  assert(param:add_param(KEY, i, name, default), 'RBG: ' .. name)
  return Parameter('RBG_' .. name)
end
local HB_CH, T_RC, PUMP = P(1, 'HB_CH', 12), P(2, 'T_RC', 1.0), P(3, 'PUMP_CH', 7)
local LAMP = 95                                         -- SERVOx_FUNCTION = Script 2
local OVERRIDE = 46                                     -- RCx_OPTION RC override enable
local HUMAN = {[0]=true, [1]=true, [3]=true, [7]=true}  -- MANUAL, ACRO, STEERING, SIMPLE need a person on the sticks
local MANUAL, HOLD, CRIT, INFO = 0, 4, 2, 6
local last, t_change, seen, lost = 0, millis(), 0, false
local auth = assert(arming:get_aux_auth_id(), 'RBG: no arming slot')

local function update()
  local now, pwm = millis(), rc:get_pwm(HB_CH:get()) or 0
  if math.abs(pwm - last) > 300 then last, t_change, seen = pwm, now, seen + 1 end
  local dead = (now - t_change):tofloat() > T_RC:get() * 1000
  if dead then seen = 0; arming:set_aux_auth_failed(auth, 'no radio heartbeat on ch' .. math.floor(HB_CH:get()))
  elseif seen > 3 then arming:set_aux_auth_passed(auth) end

  if arming:is_armed() and dead and vehicle:get_mode() ~= HOLD then
    vehicle:set_mode(HOLD)                               -- neutral on every thruster; overrides have no effect in HOLD
    if not lost then gcs:send_text(CRIT, 'RC LINK LOST: motors stopped') end
    lost = true
  elseif lost and not dead then
    lost = false; gcs:send_text(INFO, 'RC link back: move the mode switch to resume')
  end
  local computer = gcs:last_seen() > uint32_t(0) and (now - gcs:last_seen()):tofloat() < 2000
  -- computer silent for 2 s, or disarmed: no water
  if not arming:is_armed() or not computer then
    SRV_Channels:set_output_pwm_chan_timeout(PUMP:get() - 1, 1000, 300)
  end
end

local function lamp()
  local mode, auto = vehicle:get_mode(), false
  if arming:is_armed() and mode ~= HOLD then
    if HUMAN[mode] then auto = mode == MANUAL and rc:get_aux_cached(OVERRIDE) == 2 and (millis() - gcs:last_seen()):tofloat() < 2000
    else auto = true end
  end
  SRV_Channels:set_output_scaled(LAMP, 0)               -- lets the output fall back to its TRIM when this script stops
  local ch = SRV_Channels:find_channel(LAMP)
  if ch then SRV_Channels:set_output_pwm_chan_timeout(ch, auto and 2000 or 1500, 500) end
end

local function guarded()
  local ok, err = pcall(function() update(); lamp() end)
  if not ok then gcs:send_text(3, 'RBG: ' .. tostring(err):sub(-44)); vehicle:set_mode(HOLD); return guarded, 1000 end
  return guarded, 100
end
gcs:send_text(INFO, 'RBG: radio guard running')
return guarded, 1000
