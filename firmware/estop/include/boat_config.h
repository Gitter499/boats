// Per-boat settings. BOAT is set by the PlatformIO environment. IDs and keys come from secrets.h (tools/pair.py).
#pragma once
#include "kill_logic.h"

#if !__has_include("secrets.h")
#error "include/secrets.h is missing: run  python tools/pair.py  once, then flash both ends of each link from it"
#endif
#include "secrets.h"

// 500 kHz LoRa channels, 903.0 + 1.6 n MHz. If another team sits on ours, change it here and flash both ends.
constexpr float channel_mhz(int n) { return 903.0f + 1.6f * n; }

struct Radio {
  float mhz;
  int bw_khz = 500, sf = 7, power_dbm = 22;     // 500 kHz so that it counts as digital modulation, 47 CFR 15.247(a)(2)
  uint8_t sync = 0x4B;
};

#define ROBOBOAT 1
#define PEP 2

inline estop::Config boat_config() {
  estop::Config c;
#if BOAT == ROBOBOAT
  c.pair_id = ROBOBOAT_ID; memcpy(c.key, ROBOBOAT_KEY, 16);
  c.precharge_ms = 1000;                        // 6.8 ohm into four speed controllers and the servo supply, 4S bus
  c.precharge_min_mv = 10000;                   // 71 % of the 14.0 V cut-off voltage; less means a short or an open fuse
  c.weld_mv = 5000;                             // must have collapsed 10 s after a kill (470 ohm bleed resistor)
#elif BOAT == PEP
  c.pair_id = PEP_ID; memcpy(c.key, PEP_KEY, 16);
  c.precharge_ms = 1500;                        // 33 ohm into the motor controller's capacitors, 12S bus, 50.4 V maximum
  c.precharge_min_mv = 34000;                   // 81 % of the 42.0 V cut-off voltage
  c.weld_mv = 12000;
  c.ap_required = true;                         // the autopilot script withdraws permission when navigation data is bad
#else
#error "set BOAT to ROBOBOAT or PEP"
#endif
  return c;
}
#if BOAT == ROBOBOAT
constexpr Radio RADIO{channel_mhz(1)};          // 904.6 MHz
#else
constexpr Radio RADIO{channel_mhz(5)};          // 911.0 MHz
#endif
