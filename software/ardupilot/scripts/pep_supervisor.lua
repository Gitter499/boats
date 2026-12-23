--[[ PEP kill supervisor (PEP27 Autonomy rule 18: kill engages when navigation information is missing or corrupted).

  Drives the contactor-permission output (SERVOx, x = PKS_CHAN), wired to the kill board's AP input, with a pulse that expires after 300 ms:
      1000 us or no pulse = contactor opens    1500/1550 us = power, amber lamp (a person steers)    1950/2000 us = power, green lamp
  The pulse alternates by 50 us on every pass, and the kill board opens when it stands still for 400 ms: a hung autopilot repeats its last
  pulse for ever. Reset, script crash, script stall, missing SD card and disarm all remove the permission without any code running.

  Watched while armed in HOLD, LOITER, AUTO, GUIDED, RTL (not in MANUAL/ACRO/STEERING: a person is steering and needs power
  to bring the boat home). A kill disarms, latches, and announces its reason. Reset: MANUAL or a healthy nav state, then arm again.
  The kill board reports main power on PKS_OK_PIN. If the kill link or the red button cuts it, the autopilot disarms too, so the boat
  cannot drive off when somebody re-arms the kill board with the mode switch still in AUTO.
]]
local HZ, KEY = 20, 73
assert(param:add_table(KEY, 'PKS_', 24), 'PKS: param table')
local n = 0
local function P(name, default)
  n = n + 1
  assert(param:add_param(KEY, n, name, default), 'PKS: ' .. name)
  return Parameter('PKS_' .. name)
end
local CHAN   = P('CHAN', 9)       -- servo output driving the contactor permission switch
local T_NAV  = P('T_NAV', 0.7)    -- s a navigation fault must persist (GPS missing, EKF, DOP, heading)
local T_GLI  = P('T_GLITCH', 0.3) -- s a position disagreement must persist
local HDOP   = P('HDOP', 2.5)
local SATS   = P('SATS', 7)
local HACC   = P('HACC', 5.0)     -- m, receiver's own accuracy estimate
local GLITCH = P('GLITCH', 7.0)   -- m between GPS and EKF position
local DRIFT  = P('DRIFT', 6.0)    -- m that GPS position may wander away from integrated GPS velocity in 20 s
local HDG    = P('HDG', 40)       -- deg between GPS course and heading above 3 m/s
local EKF    = P('EKF', 0.9)      -- EKF variance ratio (1 = innovation gate)
local STUCK  = P('T_STUCK', 5)    -- s at > 60 % throttle without reaching 2.5 m/s
local VLOW   = P('V_LOW', 42.0)   -- V under load: slow down (12S: 3.5 V/cell)
local VCRT   = P('V_CRIT', 39.0)  -- V: stop
local TWARN  = P('T_WARN', 85)    -- deg C motor or ESC: slow down
local TMAX   = P('T_MAX', 105)    -- deg C: stop
local VLIMP  = P('V_LIMP', 5.0)   -- m/s, slowest it slows down to
local LAPS   = P('LAPS', 4)       -- finish count; one lap = out and back
local T_LEG  = P('T_LEG', 110)    -- s without crossing the next line: circling, jammed rudder, lost
local LANE   = P('LANE', 10)      -- m off the lane on a straight: steering failure or a wrong mission
local OK_PIN = P('OK_PIN', 59)    -- GPIO that is high while the contactor is closed (S10 on MicoAir H743 V2); 0 = not wired
local AIM    = P('AIM', 35)       -- deg between bow and first leg at launch: boat pointed wrong, or compass wrong
local VLIM   = P('VLIM', 0)       -- m/s, written here and obeyed by pep_race.lua; 0 = no limit

local WATCHED = {[4]='HOLD', [5]='LOITER', [10]='AUTO', [11]='RTL', [15]='GUIDED'}
local EMERG, WARN, INFO = 0, 4, 6
local timers, killed, was_armed, limp, next_say, t_armed, had_power = {}, nil, false, nil, 0, 0, false
local auth = assert(arming:get_aux_auth_id(), 'PKS: no arming slot')

-- contactor permission for the next 300 ms. set_output_scaled() matters: without it ArduPilot treats the channel as "PWM set by hand" and
-- keeps the last pulse after the timeout, so a stopped script would leave the contactor closed (found in simulation).
local FUNC, tick = 94, 0                -- SERVOx_FUNCTION = Script 1
local function permit(us)
  tick = 50 - tick
  SRV_Channels:set_output_scaled(FUNC, 0)
  SRV_Channels:set_output_pwm_chan_timeout(CHAN:get() - 1, us > 1300 and us + tick or us, 300)
end

local function now() return millis():tofloat() * 0.001 end
local function wrap(a) a = a % 360; return a > 180 and a - 360 or a end

-- true once cond has held for `hold` seconds; a good sample drains the timer at the same rate, so flicker still trips it
local function held(key, cond, hold)
  local t = timers[key] or 0
  t = cond and t + 1 / HZ or math.max(0, t - 1 / HZ)
  timers[key] = t
  return t >= hold
end

-- Slow drift is invisible to the EKF. Position (code) and velocity (Doppler) are measured separately by the receiver, so a position
-- that moves while the velocity says otherwise is wrong. Leaky sum of the difference, 20 s memory.
local dn, de, fix_loc, fix_t = 0, 0, nil, 0
local function gps_drift()
  local t = gps:last_fix_time_ms(0)
  if fix_loc and t == fix_t then return math.sqrt(dn * dn + de * de) end
  local loc, v = gps:location(0), gps:velocity(0)
  local dt = fix_loc and (t - fix_t):tofloat() * 0.001 or 0
  if dt <= 0 or dt > 1 then dn, de = 0, 0
  else
    local d, k = fix_loc:get_distance_NE(loc), 1 - dt / 20
    dn, de = k * (dn + d:x() - v:x() * dt), k * (de + d:y() - v:y() * dt)
  end
  fix_loc, fix_t = loc, t
  return math.sqrt(dn * dn + de * de)
end

-- nil when navigation is good, else (key, reason, hold time)
local function nav_faults()
  local f = {}
  local function bad(key, why, hold) f[key] = {why, hold} end
  local st = gps:status(0)
  local age = (millis() - gps:last_message_time_ms(0)):tofloat() * 0.001
  local hacc = gps:horizontal_accuracy(0) or 0
  if age > 0.4 then bad('gps', 'GPS silent', T_NAV:get() - 0.4)
  elseif st < 3 then bad('gps', 'GPS no 3D fix', T_NAV:get()) end
  if st >= 3 then
    local dr = gps_drift()
    if dr > DRIFT:get() then bad('dri', string.format('GPS position drifts %.0fm', dr), T_GLI:get()) end
    if gps:num_sats(0) < SATS:get() or gps:get_hdop(0) * 0.01 > HDOP:get() or hacc > HACC:get() then
      bad('dop', string.format('GPS poor %dsat %.1fm', gps:num_sats(0), hacc), T_NAV:get() * 2)
    end
  end
  local loc, vel = ahrs:get_location(), ahrs:get_velocity_NED()
  if not ahrs:healthy() or not loc or not vel or vehicle:has_ekf_failsafed() then
    bad('ekf', 'EKF unhealthy', T_NAV:get())
  else
    local vv, pv, _, mv = ahrs:get_variances()
    if vv and (vv > EKF:get() or pv > EKF:get() or mv:length() > EKF:get()) then
      bad('var', string.format('EKF variance v%.1f p%.1f m%.1f', vv, pv, mv:length()), T_NAV:get())
    end
    if st >= 3 and age < 0.4 then
      local d, spd = loc:get_distance(gps:location(0)), vel:xy():length()
      if d > GLITCH:get() then bad('gli', string.format('position jump %.0fm', d), T_GLI:get()) end
      if math.abs(gps:ground_speed(0) - spd) > 3 then bad('spd', 'speed disagrees', T_NAV:get()) end
      if gps:ground_speed(0) > 3 then
        local e = math.abs(wrap(gps:ground_course(0) - math.deg(ahrs:get_yaw_rad())))
        if e > HDG:get() + 0.3 * math.abs(math.deg(ahrs:get_gyro():z())) then
          bad('hdg', string.format('heading off %.0fdeg', e), T_NAV:get())
        end
      end
    end
  end
  return f
end

local function kill(why)
  killed = why
  permit(1000)
  arming:disarm()
  gcs:send_text(EMERG, 'KILL: ' .. why)
  logger:write('PKIL', 'Why', 'N', why:sub(1, 16))
end

local function max_temp()
  local t
  for i = 0, 3 do
    for _, v in ipairs({esc_telem:get_motor_temperature(i) or -1, esc_telem:get_temperature(i) or -1}) do
      if v > 0 and v < 20000 then t = math.max(t or 0, v / 100) end      -- no thermistor reads as nonsense
    end
  end
  return t
end

-- half-lap counter: 10 points per completed half mile. Geometry only, so it works for AUTO and pep_race.lua alike.
local axis, half, t_start, t_half, at_far = nil, 0, 0, 0, false
local function count_laps(loc)
  if not axis then
    local p = {}
    for i = 1, mission:num_commands() - 1 do
      local m = mission:get_item(i)
      if m and m:command() == 16 and #p < 3 then
        local l = Location(); l:lat(m:x()); l:lng(m:y()); p[#p + 1] = l
      end
    end
    if #p < 3 then return 'no race mission loaded' end
    local d, w = p[1]:get_distance_NE(p[2]), p[1]:get_distance_NE(p[3])
    local len = d:length()
    axis = {o = p[1], n = d:x() / len, e = d:y() / len, len = len}
    axis.back = w:y() * axis.n - w:x() * axis.e          -- lateral position of the return lane, + = starboard of the first
    local aim = math.abs(wrap(math.deg(ahrs:get_yaw_rad() - math.atan(axis.e, axis.n))))
    if aim > AIM:get() and gps:ground_speed(0) < 1.5 then return string.format('bow %.0fdeg off the course', aim) end
    half, t_start, at_far = 0, now(), false
    t_half = t_start
  end
  local d = axis.o:get_distance_NE(loc)
  local s, o = d:x() * axis.n + d:y() * axis.e, d:y() * axis.n - d:x() * axis.e
  if (not at_far and s >= axis.len - 15) or (at_far and s <= 0) then     -- 15 m: AUTO cuts the corner beyond the far mark
    at_far, half, t_half = not at_far, half + 1, now()
    local t = now() - t_start
    if half % 2 == 0 then gcs:send_text(INFO, string.format('LAP %d/%g  %d:%04.1f', half // 2, LAPS:get(), t // 60, t % 60)) end
    logger:write('PLAP', 'Half,T', 'Bf', half, t)
    if half > 2 * LAPS:get() then return 'lap count exceeded' end
  end
  -- on the straights, clear of the turn just made
  local gone = at_far and axis.len - s or s
  if held('lane', gone > math.min(50, axis.len / 3) and s > 0 and s < axis.len - 15 and math.abs(o - (at_far and axis.back or 0)) > LANE:get(), 0.5) then
    return string.format('off course by %.0fm', math.abs(o - (at_far and axis.back or 0)))
  end
  if now() - t_half > T_LEG:get() * (limp and 2 or 1) then return 'no progress along the course' end
end

-- 1 m/s at a time, so a tired battery costs seconds and not the race
local function slow_down(key, why)
  timers[key] = 0
  local v = VLIM:get()
  if v <= 0 then v = param:get(vehicle:get_mode() == 15 and 'PRC_V_CRUISE' or 'WP_SPEED') or 9 end
  if v <= VLIMP:get() then return end
  limp = why; VLIM:set(math.max(VLIMP:get(), v - 1))
  gcs:send_text(WARN, string.format('LIMP: %s, %.0f m/s', why, VLIM:get()))
end

local function update()
  local armed, mode = arming:is_armed(), vehicle:get_mode()
  local watched = WATCHED[mode]
  local f = nav_faults()
  local first = next(f)
  if watched and first then arming:set_aux_auth_failed(auth, 'PKS: ' .. f[first][1])
  else arming:set_aux_auth_passed(auth) end

  if armed and not was_armed then
    timers, killed, limp, axis = {}, nil, nil, nil
    t_armed, had_power = now(), false
    VLIM:set(0)
    gcs:send_text(INFO, 'PKS: main power permitted')
  end
  was_armed = armed
  if not armed then
    if killed and now() > next_say then next_say = now() + 5; gcs:send_text(WARN, 'KILLED: ' .. killed) end
    return                                   -- the pulse expires: contactor open
  end
  if killed then arming:disarm(); return end -- latched until the next arming, even if the first disarm was refused
  if OK_PIN:get() > 0 then
    local on = gpio:read(math.floor(OK_PIN:get()))
    had_power = had_power or on
    if held('power', had_power and not on, 0.3) then return kill('power cut by kill link or red button') end
    if not had_power and now() - t_armed > 5 then return kill('no main power: arm the kill link first') end
  end

  if watched then
    for key in pairs(timers) do if #key == 3 and not f[key] then held(key, false, 1) end end
    for key, v in pairs(f) do if held(key, true, v[2]) then return kill(v[1]) end end
    if fence:get_breaches() ~= 0 then return kill('geofence') end
    local vel, thr = ahrs:get_velocity_NED(), SRV_Channels:get_output_scaled(70)
    local moving = vel and vel:xy():length() > 2.5
    if held('stuck', thr > 60 and not moving, STUCK:get()) then return kill('no way on: weed, grounding or prop') end
    if mode == 10 or mode == 15 then
      local over = count_laps(ahrs:get_location())
      if over then return kill(over) end
    end
  end

  if battery:healthy(0) then
    local v = battery:voltage(0)
    if held('v_crit', v < VCRT:get(), 3) then return kill('battery critical') end
    if held('v_low', v < VLOW:get(), 3) then slow_down('v_low', 'battery low') end
  end
  local temp = max_temp()
  if temp then
    if held('t_max', temp > TMAX:get(), 2) then return kill('motor/ESC overheated') end
    if held('t_warn', temp > TWARN:get(), 8) then slow_down('t_warn', 'motor/ESC hot') end
  end
  if limp and mode == 10 then vehicle:set_desired_speed(VLIM:get()) end

  permit(watched and mode ~= 4 and 1950 or 1500)
end

-- an error inside update() must open the contactor, not leave a half-working supervisor running
local function guarded()
  local ok, err = pcall(update)
  if not ok then
    permit(1000)
    arming:disarm(); gcs:send_text(EMERG, 'KILL: script ' .. tostring(err):sub(-38))
    return guarded, 1000
  end
  return guarded, 1000 // HZ
end

if OK_PIN:get() > 0 then gpio:pinMode(math.floor(OK_PIN:get()), 0) end
gcs:send_text(INFO, 'PKS: kill supervisor running')
return guarded, 2000
