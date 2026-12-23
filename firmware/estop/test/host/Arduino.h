// Just enough of the Arduino API to run rx.cpp and tx.cpp unmodified on a PC under virtual time (see host.cpp).
#pragma once
#include <math.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include <algorithm>
#include <string>
using std::max;
using std::min;

#define LOW 0
#define HIGH 1
#define INPUT 1
#define OUTPUT 3
#define INPUT_PULLUP 5
#define INPUT_PULLDOWN 9
#define CHANGE 3
#define IRAM_ATTR
#define constrain(x, a, b) ((x) < (a) ? (a) : (x) > (b) ? (b) : (x))
#define digitalPinToInterrupt(p) (p)

struct Host {
  uint32_t now_us = 0;
  int level[64] = {}, mode[64] = {}, forced[64], wire[64];   // forced: -1 = not driven from outside; wire: pin it is connected to
  uint32_t mv[64] = {}, edges[64] = {}, last_edge_us[64] = {};
  void (*isr[64])() = {};
  bool restarted = false;
  std::string text, screen;
  Host() { for (int i = 0; i < 64; i++) forced[i] = wire[i] = -1; }
};
extern Host host;

inline uint32_t micros() { return host.now_us; }
uint32_t millis();
inline void delay(uint32_t) {}
inline void delayMicroseconds(uint32_t) {}
inline void pinMode(int p, int m) { host.mode[p] = m; }
inline void digitalWrite(int p, int v) {
  v = v != 0;
  if (host.level[p] != v) { host.edges[p]++; host.last_edge_us[p] = host.now_us; }
  host.level[p] = v;
}
inline int digitalRead(int p) {
  if (host.forced[p] >= 0) return host.forced[p];
  if (host.wire[p] >= 0) return host.level[host.wire[p]];
  return host.mode[p] == INPUT_PULLUP;
}
inline uint32_t analogReadMilliVolts(int p) { return host.mv[p]; }
inline void attachInterrupt(int p, void (*f)(), int) { host.isr[p] = f; }
inline void noInterrupts() {}
inline void interrupts() {}
inline void setCpuFrequencyMhz(int) {}
uint32_t esp_random();
struct EspStub { void restart() { host.restarted = true; } };
inline EspStub ESP;
struct SerialStub {
  void begin(int) {}
  int availableForWrite() { return 128; }
  void printf(const char* f, ...) {
    char b[256]; va_list a; va_start(a, f); vsnprintf(b, sizeof b, f, a); va_end(a);
    host.text = b;
  }
};
inline SerialStub Serial;
struct SpiStub { void begin(int, int, int, int) {} };
inline SpiStub SPI;
