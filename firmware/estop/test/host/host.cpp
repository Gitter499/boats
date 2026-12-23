// C interface used by software/tests/test_firmware_glue.py. One shared library per board.
#include "Arduino.h"
#include "RadioLib.h"
#include "kill_logic.h"

Host host;
RadioState radio_state;
static uint32_t seed = 1, ms_base = 0;
void setup();
void loop();

uint32_t esp_random() { seed = seed * 1664525u + 1013904223u; return seed ^ seed >> 13; }
uint32_t millis() { return ms_base + host.now_us / 1000; }

extern "C" {
void h_seed(uint32_t s, uint32_t base) { seed = s; ms_base = base; }
void h_setup() { setup(); }
void h_loop(uint32_t us) { host.now_us = us; loop(); }
void h_force(int p, int v) { host.forced[p] = v; }
void h_wire(int p, int to) { host.wire[p] = to; }
void h_mv(int p, uint32_t mv) { host.mv[p] = mv; }
void h_edge(int p, int v, uint32_t us) { host.now_us = us; host.forced[p] = v; if (host.isr[p]) host.isr[p](); }
int h_level(int p) { return host.level[p]; }
uint32_t h_edges(int p) { return host.edges[p]; }
uint32_t h_last_edge(int p) { return host.last_edge_us[p]; }
const char* h_text() { return host.text.c_str(); }
const char* h_screen() { return host.screen.c_str(); }
int h_restarted() { return host.restarted; }
uint32_t h_airtime() { return estop::airtime_us(7, 500, estop::FRAME_LEN); }
// Radio: h_sent() returns the frame length once per transmission; h_tx_done() ends it; h_listening() is true if the board
// has been receiving without a break since `us`.
int h_sent(uint8_t* out) {
  if (!radio_state.sent) return 0;
  radio_state.sent = false;
  memcpy(out, radio_state.buf, radio_state.len);
  return int(radio_state.len);
}
void h_tx_done() { if (radio_state.mode == RadioState::TX) host.forced[radio_state.dio1] = 1; }
int h_listening(uint32_t us) { return radio_state.mode == RadioState::RX && int32_t(us - radio_state.since) >= 0 && host.forced[radio_state.dio1] == 0; }
void h_deliver(const uint8_t* d, int n, float rssi) {
  memcpy(radio_state.buf, d, n); radio_state.len = n; radio_state.rssi = rssi; host.forced[radio_state.dio1] = 1;
}
}
