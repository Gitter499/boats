--[[ PEP race follower: sails the uploaded race mission in GUIDED with constant-g turns.

  Why it exists: ArduRover's own AUTO slows to 3-4 m/s at each square corner and drops the hull off the plane, or, tuned for speed, rolls
  it past 40 deg (6-DOF model). This follower treats every short mission leg as a half circle and carries PRC_V_TURN through it.
  If this script stops, ArduRover ends GUIDED turn-rate control after 3 s and pep_supervisor.lua is unaffected.
]]
local HZ, KEY = 25, 74
assert(param:add_table(KEY, 'PRC_', 12), 'PRC: param table')
local n = 0
local function P(name, default)
  n = n + 1
  assert(param:add_param(KEY, n, name, default), 'PRC: ' .. name)
  return Parameter('PRC_' .. name)
end
local V_CRUISE = P('V_CRUISE', 10.0)  -- m/s over ground on the straights
local V_TURN   = P('V_TURN', 6.2)     -- m/s in the turns
local DECEL    = P('DECEL', 1.6)      -- m/s2 used to plan braking before a turn
local LOOK     = P('LOOK', 14)        -- m, cross-track lookahead: larger = calmer, slower to regain the line
local K_CRS    = P('K_CRS', 0.9)      -- 1/s, turn rate per radian of course error
local T_LEAD   = P('T_LEAD', 0.45)    -- s, starts turning this early to cover rudder and yaw lag
local G_MAX    = P('G_MAX', 0.28)     -- g, turn-rate clamp

local GUIDED, HOLD, INFO = 15, 4, 6
local path, seg, active, t0, t_done = nil, 1, false, 0, 0

local function now() return millis():tofloat() * 0.001 end
local function wrap(a) return (a + math.pi) % (2 * math.pi) - math.pi end

-- mission waypoints -> alternating straight and half-circle segments, metres from the EKF origin
local function build()
  local origin, pts = ahrs:get_origin(), {}
  if not origin then return nil, 'no origin' end
  for i = 1, mission:num_commands() - 1 do
    local m = mission:get_item(i)
    if m and m:command() == 16 then
      local l = Location(); l:lat(m:x()); l:lng(m:y())
      local d = origin:get_distance_NE(l)
      pts[#pts + 1] = {d:x(), d:y()}
    end
  end
  if #pts < 2 then return nil, 'mission too short' end
  local out, dn, de = {}, nil, nil
  for i = 1, #pts - 1 do
    local a, b = pts[i], pts[i + 1]
    local n_, e_ = b[1] - a[1], b[2] - a[2]
    local len = math.sqrt(n_ * n_ + e_ * e_)
    local cross = dn and (dn * e_ - de * n_) or 0           -- lateral offset of b from the previous straight, + = starboard
    if dn and math.abs(cross) > 0.7 * len then              -- short sideways hop: a turn
      local r, k = len * len / (2 * math.abs(cross)), cross > 0 and 1 or -1
      local cn, ce = a[1] - k * r * de, a[2] + k * r * dn
      out[#out + 1] = {arc = true, r = r, k = k, cn = cn, ce = ce, a0 = math.atan(a[2] - ce, a[1] - cn), len = math.pi * r}
    else
      dn, de = n_ / len, e_ / len
      out[#out + 1] = {n = a[1], e = a[2], dn = dn, de = de, len = len, crs = math.atan(de, dn)}
    end
  end
  return out
end

-- along-track distance, cross-track error (+ = right of path), path course at s + ahead, curvature there
local function project(g, pn, pe)
  if g.arc then
    local n_, e_ = pn - g.cn, pe - g.ce
    local a = g.k * wrap(math.atan(e_, n_) - g.a0)
    if a < -math.pi / 2 then a = a + 2 * math.pi end
    return a * g.r, g.k * (g.r - math.sqrt(n_ * n_ + e_ * e_))
  end
  local n_, e_ = pn - g.n, pe - g.e
  return n_ * g.dn + e_ * g.de, e_ * g.dn - n_ * g.de
end

local function course_at(i, s)
  local g = path[i]
  while s > g.len and path[i + 1] do s = s - g.len; i = i + 1; g = path[i] end
  if g.arc then return g.a0 + g.k * (s / g.r + math.pi / 2), g.k / g.r end
  return g.crs, 0
end

local function stop(why)
  active = false
  vehicle:set_mode(HOLD)
  gcs:send_text(INFO, 'PRC: ' .. why)
end

local function update()
  if not (arming:is_armed() and vehicle:get_mode() == GUIDED) then
    if active then t_done = now() end
    active = false
    return
  end
  if not active then
    local p, err = build()
    if not p then return stop(err) end
    -- a short excursion out of GUIDED resumes where it left off; anything longer starts the race again
    if not (path and #p == #path and now() - t_done < 60 and seg < #path) then seg, t0 = 1, now() end
    path, active = p, true
    gcs:send_text(INFO, string.format('PRC: %d segments, starting at %d', #path, seg))
  end
  local pos, vel = ahrs:get_relative_position_NED_origin(), ahrs:get_velocity_NED()
  if not pos or not vel then return end                    -- supervisor kills; GUIDED times out meanwhile
  local pn, pe, vn, ve = pos:x(), pos:y(), vel:x(), vel:y()
  local v = math.sqrt(vn * vn + ve * ve)
  local s, e = project(path[seg], pn, pe)
  while s >= path[seg].len and seg < #path do
    seg = seg + 1; s, e = project(path[seg], pn, pe)
  end
  if seg == #path and s >= path[seg].len then
    local t = now() - t0
    return stop(string.format('finished, stopped after %d:%04.1f', t // 60, t % 60))
  end

  -- speed: cruise, brake for the next turn, constant through it
  local vc, vt = V_CRUISE:get(), V_TURN:get()
  local ref = vc
  if path[seg].arc then ref = (path[seg].len - s < v * T_LEAD:get()) and vc or vt
  elseif path[seg + 1] and path[seg + 1].arc then
    ref = math.min(vc, math.sqrt(vt * vt + 2 * DECEL:get() * math.max(path[seg].len - s - 0.3 * v, 0)))
  end
  -- Blown off the line with the rudder at its limit: slower gives more rudder angle. In 8 m/s of beam wind 9.5 m/s takes 11 of the 14 deg.
  if not path[seg].arc then ref = math.min(ref, math.max(vc - 0.6 * math.max(math.abs(e) - 2.5, 0), 6)) end
  local lim = param:get('PKS_VLIM') or 0
  if lim > 0 then ref = math.min(ref, lim) end

  -- steering: path course plus correction towards the line, as a turn rate with curvature feed-forward
  local crs, kappa = course_at(seg, s + v * T_LEAD:get())
  crs = crs - math.atan(e / math.max(LOOK:get(), 1.5 * v))
  local have = v > 2 and math.atan(ve, vn) or ahrs:get_yaw_rad()
  local rate = v * kappa + K_CRS:get() * wrap(crs - have)
  local rmax = G_MAX:get() * 9.81 / math.max(v, 3)
  rate = math.max(-rmax, math.min(rmax, rate))
  vehicle:set_desired_turn_rate_and_speed(math.deg(rate), ref)
  logger:write('PRCE', 'Seg,S,XT,Vref,V', 'Bffff', seg, s, e, ref, v)
end

local function guarded()
  local ok, err = pcall(update)
  if not ok then gcs:send_text(3, 'PRC: ' .. tostring(err):sub(-44)); return guarded, 1000 end
  return guarded, 1000 // HZ
end

gcs:send_text(INFO, 'PRC: race follower ready')
return guarded, 2500
