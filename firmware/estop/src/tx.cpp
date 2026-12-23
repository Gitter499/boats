// Handheld kill transmitter. The STOP mushroom button has a normally-closed contact wired from STOP_DRIVE to STOP_SENSE;
// the sense pin must follow the drive pin both high and low, so an open wire, a short to ground and a short to 3.3 V all
// read as STOP. A dead battery, a crash or a lost antenna is silence, which the boat treats as STOP after 0.75 s.
#include <Arduino.h>
#include <RadioLib.h>
#include <U8g2lib.h>
#include <esp_task_wdt.h>

#include "board.h"
#include "boat_config.h"

static SX1262 radio = new Module(pin::LORA_NSS, pin::LORA_DIO1, pin::LORA_RST, pin::LORA_BUSY);
static U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, pin::OLED_RST, pin::OLED_SCL, pin::OLED_SDA);
static estop::Transmitter* tx;
static const char* const BOAT_NAME = BOAT == ROBOBOAT ? "ROBOBOAT" : "PEP";

static bool stop_circuit_closed() {
  digitalWrite(pin::STOP_DRIVE, HIGH); delayMicroseconds(20);
  const bool high = digitalRead(pin::STOP_SENSE);
  digitalWrite(pin::STOP_DRIVE, LOW); delayMicroseconds(20);
  return high && !digitalRead(pin::STOP_SENSE);
}

// The divider switch is active-low on V3.0/V3.1 and active-high on V3.2. The wrong polarity reads near zero.
static uint16_t battery_mv() {
  uint32_t best = 0;
  for (int level : {LOW, HIGH}) {
    digitalWrite(pin::VBAT_EN, level); delayMicroseconds(200);
    best = max(best, uint32_t(analogReadMilliVolts(pin::VBAT)));
  }
  static float avg = 0;
  const float mv = best * VBAT_DIVIDER;
  avg = avg == 0 ? mv : avg + 0.1f * (mv - avg);
  return avg;
}

void setup() {
  setCpuFrequencyMhz(80);                                     // about 12 h from 1000 mAh
  for (int p : {pin::LED_GREEN, pin::LED_RED, pin::BUZZER, pin::STOP_DRIVE, pin::VBAT_EN, pin::VEXT}) pinMode(p, OUTPUT);
  pinMode(pin::STOP_SENSE, INPUT);                            // 10k to ground outside: open = low
  digitalWrite(pin::LED_RED, HIGH);
  digitalWrite(pin::VEXT, LOW);                               // display power on
  Serial.begin(115200);
  oled.begin();
  oled.setFont(u8g2_font_helvB14_tr);
  SPI.begin(pin::LORA_SCK, pin::LORA_MISO, pin::LORA_MOSI, pin::LORA_NSS);
  radio.standbyXOSC = true;                                   // keep the 32 MHz reference running: no 5 ms start-up per turnaround
  const int st = radio.begin(RADIO.mhz, RADIO.bw_khz, RADIO.sf, 5, RADIO.sync, RADIO.power_dbm, 8, TCXO_VOLTAGE);
  if (st != RADIOLIB_ERR_NONE || radio.setDio2AsRfSwitch(true) != RADIOLIB_ERR_NONE || radio.setCRC(2) != RADIOLIB_ERR_NONE) {
    oled.drawStr(0, 40, "RADIO FAULT"); oled.sendBuffer();
    delay(2000);
    ESP.restart();
  }
  tx = new estop::Transmitter(boat_config());
  esp_task_wdt_init(1, true);
  esp_task_wdt_add(nullptr);
}

static const char* headline() {
  const estop::Frame& s = tx->status();
  if (tx->low()) return "BATTERY LOW";
  if (!tx->running()) return "STOP";
  if (!tx->heard()) return "NO BOAT";
  if (s.flags & estop::WELDED) return "WELDED!";
  if (s.flags & estop::POWER_ON) return "POWER ON";
  if (s.flags & estop::WAIT_AUTOPILOT) return "WAIT PILOT";
  return s.flags & estop::ARMED ? "PRECHARGE" : "PRESS RESET";
}

static void show(uint32_t now, uint16_t mv) {
  const estop::Frame& s = tx->status();
  char line[24];
  oled.clearBuffer();
  oled.drawStr(0, 15, BOAT_NAME);
  oled.drawStr(0, 38, headline());
  if (tx->heard() && !(s.flags & estop::ARMED)) snprintf(line, sizeof line, "%s", name(estop::Reason(min<int>(s.a, 7))));
  else snprintf(line, sizeof line, "%u.%02uV %ddBm", mv / 1000, mv / 10 % 100, tx->heard() ? -s.b : 0);
  oled.drawStr(0, 62, line);
  oled.sendBuffer();                                          // about 25 ms at 400 kHz
  Serial.printf("TX,%s,%s,%s,%umV,rssi_at_boat=-%u,t=%lu\n", BOAT_NAME, headline(), name(estop::Reason(min<int>(s.a, 7))), mv, s.b, (unsigned long)now);
}

void loop() {
  esp_task_wdt_reset();
  const uint32_t now = millis();
  static bool sending;
  static uint32_t t_radio, t_batt, t_show;
  static uint16_t mv = 0;
  if (now - t_batt >= 100 || mv == 0) { t_batt = now; mv = battery_mv(); }

  if (digitalRead(pin::LORA_DIO1)) {
    if (sending) {
      radio.finishTransmit();
    } else {
      uint8_t buf[estop::FRAME_LEN];
      const size_t n = radio.getPacketLength();
      if (n == sizeof buf && radio.readData(buf, n) == RADIOLIB_ERR_NONE) tx->on_frame(buf, n, now);
    }
    sending = false;
    radio.startReceive();
  } else if (sending && now - t_radio > 60) {
    sending = false;
  }
  tx->tick(now);
  if (!sending && tx->due(now, stop_circuit_closed(), mv)) {
    static uint8_t out[estop::FRAME_LEN];
    sending = radio.startTransmit(out, tx->build(out)) == RADIOLIB_ERR_NONE;
    t_radio = now;
  }

  const bool power = tx->running() && tx->heard() && (tx->status().flags & estop::POWER_ON);
  digitalWrite(pin::LED_GREEN, power);
  digitalWrite(pin::LED_RED, !power && (tx->heard() || now / 250 % 2));
  static bool was_power;
  static uint32_t t_beep;
  if (was_power && !power) t_beep = now | 1;                  // one long beep whenever power is lost
  was_power = power;
  if (t_beep && now - t_beep > 1500) t_beep = 0;
  digitalWrite(pin::BUZZER, t_beep != 0 || (mv < boat_config().batt_warn_mv && now % 2000 < 60));

  if (!sending && now - t_show >= 500) { t_show = now; show(now, mv); }
}
