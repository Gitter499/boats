--[[ VESC telemetry over UART: polls COMM_GET_VALUES at 5 Hz and publishes it as ESC 1 (motor and MOSFET temperature, rpm, current, voltage),
  which pep_supervisor.lua, the log and the ground station read. Listens only: throttle stays on the PWM wire.
  Port: the first SERIALx_PROTOCOL 28. VESC Tool: App Settings > UART on, 115200 baud.
]]
local POLE_PAIRS = 7                                  -- 80100 outrunner, 14 poles; only scales the rpm that is shown
local port = assert(serial:find_serial(0), 'VESC: no port with protocol 28')
port:begin(115200)
port:set_flow_control(0)
local buf, last_fault, FAULTS = '', 0, {'over voltage', 'under voltage', 'DRV', 'over current', 'FET hot', 'motor hot'}

-- CRC-16/XMODEM, four bits at a time to stay far from the script instruction limit
local NIBBLE = {}
for i = 0, 15 do
  local c = i << 12
  for _ = 1, 4 do c = (c & 0x8000 ~= 0 and (c << 1) ~ 0x1021 or c << 1) & 0xFFFF end
  NIBBLE[i] = c
end
local function crc16(s)
  local c = 0
  for i = 1, #s do
    local b = s:byte(i)
    c = ((c << 4) & 0xFFFF) ~ NIBBLE[(c >> 12) ~ (b >> 4)]
    c = ((c << 4) & 0xFFFF) ~ NIBBLE[(c >> 12) ~ (b & 15)]
  end
  return c
end

local function values(p)
  local fet, mot, _, i_in, _, _, _, erpm, v = string.unpack('>i2i2i4i4i4i4i2i4i2', p, 2)
  local t = ESCTelemetryData()
  t:temperature_cdeg(math.max(-32000, math.min(32000, fet * 10)))
  t:motor_temp_cdeg(math.max(-32000, math.min(32000, mot * 10)))
  t:voltage(v / 10); t:current(i_in / 100)
  esc_telem:update_rpm(0, erpm / POLE_PAIRS, 0)
  esc_telem:update_telem_data(0, t, 0x01 | 0x02 | 0x04 | 0x08)      -- temperature, motor temperature, voltage, current
  local fault = #p >= 54 and p:byte(54) or 0
  if fault ~= last_fault and fault ~= 0 then gcs:send_text(3, 'VESC fault: ' .. (FAULTS[fault] or tostring(fault))) end
  last_fault = fault
end

local function update()
  local n = port:available():toint()
  if n > 0 then buf = (buf .. (port:readstring(math.min(n, 256)) or '')):sub(-256) end
  while true do                                      -- frame: 02, length, payload, crc16, 03
    local a = buf:find('\2', 1, true)
    if not a or #buf < a + 1 then break end
    local len = buf:byte(a + 1)
    if #buf < a + len + 4 then
      if len > 100 then buf = buf:sub(a + 1) else break end
    else
      local p = buf:sub(a + 2, a + 1 + len)
      if len > 28 and buf:byte(a + len + 4) == 3 and crc16(p) == string.unpack('>I2', buf, a + len + 2) then
        if p:byte(1) == 4 then values(p) end
        buf = buf:sub(a + len + 5)
      else buf = buf:sub(a + 1) end
    end
  end
  port:writestring('\2\1\4\64\132\3')
  return update, 200
end

gcs:send_text(6, 'VESC: telemetry polling')
return update, 1500
