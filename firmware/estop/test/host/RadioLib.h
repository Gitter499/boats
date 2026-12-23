// SX1262 stand-in: half duplex, DIO1 stays high until serviced. The test program carries frames between boards.
#pragma once
#include "Arduino.h"
#define RADIOLIB_ERR_NONE 0
struct Module { Module(int, int, int, int) {} };
struct RadioState { enum { IDLE, RX, TX } mode = IDLE; uint8_t buf[64]; size_t len = 0; uint32_t since = 0; float rssi = 0; int dio1 = 14; bool sent = false; };
extern RadioState radio_state;
struct SX1262 {
  bool standbyXOSC = false;
  SX1262(Module*) {}
  void to(decltype(RadioState::mode) m) { radio_state.mode = m; radio_state.since = host.now_us; host.forced[radio_state.dio1] = 0; }
  int begin(float, float, int, int, uint8_t, int, int, float) { to(RadioState::IDLE); return 0; }
  int setDio2AsRfSwitch(bool) { return 0; }
  int setCRC(int) { return 0; }
  int startReceive() { to(RadioState::RX); return 0; }
  int startTransmit(const uint8_t* d, size_t n) { to(RadioState::TX); memcpy(radio_state.buf, d, n); radio_state.len = n; radio_state.sent = true; return 0; }
  int finishTransmit() { to(RadioState::IDLE); return 0; }
  size_t getPacketLength() { return radio_state.len; }
  int readData(uint8_t* d, size_t n) { memcpy(d, radio_state.buf, n); return 0; }
  float getRSSI() { return radio_state.rssi; }
  uint8_t randomByte() { return uint8_t(esp_random()); }
};
