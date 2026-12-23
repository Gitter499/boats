#pragma once
#include "Arduino.h"
#define U8G2_R0 0
static const uint8_t u8g2_font_helvB14_tr[1] = {0};
struct U8G2_SSD1306_128X64_NONAME_F_HW_I2C {
  std::string page;
  U8G2_SSD1306_128X64_NONAME_F_HW_I2C(int, int, int, int) {}
  void begin() {}
  void setFont(const uint8_t*) {}
  void clearBuffer() { page.clear(); }
  void drawStr(int, int, const char* s) { page += std::string(s) + "\n"; }
  void sendBuffer() { host.screen = page; }
};
