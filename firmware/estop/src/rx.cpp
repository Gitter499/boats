// Kill receiver on the boat. Decisions are in kill_logic.h; this file only moves signals.
//
// The contactor output is not a level but a square wave made by this loop. A charge pump (firmware/README.md) turns edges into gate
// voltage, so a hung, crashed, resetting or unpowered processor opens the contactor within about 0.1 s even if the pin is
// stuck high. For that reason the edge must stay here, after the decision, and must never move to a timer or PWM unit.
#include <Arduino.h>
#include <RadioLib.h>
#include <esp_task_wdt.h>

#include "board.h"
#include "boat_config.h"

static SX1262 radio = new Module(pin::LORA_NSS, pin::LORA_DIO1, pin::LORA_RST, pin::LORA_BUSY);
static estop::Receiver* rx;
static estop::Inputs in;

static volatile uint32_t pulse_rise, pulse_us, pulse_at;
static void IRAM_ATTR on_autopilot() {
  const uint32_t t = micros();
  if (digitalRead(pin::AUTOPILOT)) pulse_rise = t;
  else { pulse_us = t - pulse_rise; pulse_at = millis(); }
}

static uint32_t rnd() { return esp_random() ^ micros() * 2654435761u; }

static void radio_start() {
  radio.standbyXOSC = true;                                   // keep the 32 MHz reference running: no 5 ms start-up per turnaround
  const int st = radio.begin(RADIO.mhz, RADIO.bw_khz, RADIO.sf, 5, RADIO.sync, RADIO.power_dbm, 8, TCXO_VOLTAGE);
  if (st == RADIOLIB_ERR_NONE && radio.setDio2AsRfSwitch(true) == RADIOLIB_ERR_NONE && radio.setCRC(2) == RADIOLIB_ERR_NONE &&
      radio.startReceive() == RADIOLIB_ERR_NONE) return;
  Serial.printf("radio failed: %d, restarting\n", st);
  delay(1000);
  ESP.restart();                                              // never reaches the loop, so the contactor stays open
}

void setup() {
  for (int p : {pin::COIL, pin::PRECHARGE, pin::LAMP_RED, pin::LAMP_AMBER, pin::LAMP_GREEN, pin::POWER_OUT, pin::BUZZER}) {
    digitalWrite(p, LOW);
    pinMode(p, OUTPUT);
  }
  digitalWrite(pin::LAMP_RED, HIGH);
  pinMode(pin::RESET, INPUT_PULLUP);
  pinMode(pin::AUTOPILOT, INPUT_PULLDOWN);
  attachInterrupt(digitalPinToInterrupt(pin::AUTOPILOT), on_autopilot, CHANGE);
  Serial.begin(115200);
  SPI.begin(pin::LORA_SCK, pin::LORA_MISO, pin::LORA_MOSI, pin::LORA_NSS);
  radio_start();
  uint32_t seed = rnd();
  for (int i = 0; i < 4; i++) seed = seed << 8 ^ seed >> 24 ^ radio.randomByte();   // receiver noise: truly random
  radio.startReceive();
  rx = new estop::Receiver(boat_config(), seed);
  esp_task_wdt_init(1, true);                                 // 1 s without a loop pass -> panic -> reset -> killed
  esp_task_wdt_add(nullptr);
}

static bool transmitting, status_due;
static uint32_t t_radio;

static void service_radio(uint32_t now) {
  if (digitalRead(pin::LORA_DIO1)) {                          // stays high until the interrupt flags are cleared
    if (transmitting) {
      radio.finishTransmit();
    } else {
      uint8_t buf[estop::FRAME_LEN];
      const size_t n = radio.getPacketLength();
      if (n == sizeof buf && radio.readData(buf, n) == RADIOLIB_ERR_NONE)
        status_due |= rx->on_frame(buf, n, now, rnd(), int8_t(constrain(radio.getRSSI(), -128.0f, 0.0f)));
    }
    transmitting = false;
    radio.startReceive();
    t_radio = now;
  } else if (transmitting ? now - t_radio > 100 : now - t_radio > 5000) {      // lost interrupt or a deaf radio
    transmitting = false;
    radio.startReceive();
    t_radio = now;
  }
  if (status_due && !transmitting) {
    status_due = false;
    static uint8_t out[estop::FRAME_LEN];
    transmitting = radio.startTransmit(out, rx->build_status(out, now)) == RADIOLIB_ERR_NONE;
    if (!transmitting) radio.startReceive();
    t_radio = now;
  }
}

static void sample_inputs(uint32_t now) {
  in.reset_pressed = !digitalRead(pin::RESET);
  in.estop_mv = analogReadMilliVolts(pin::ESTOP_SENSE) * ESTOP_DIVIDER;
  in.bus_mv = analogReadMilliVolts(pin::BUS_SENSE) * BUS_DIVIDER;
  noInterrupts();
  const uint32_t us = pulse_us, at = pulse_at;
  interrupts();
  in.ap_us = us > 800 && us < 2300 && now - at < 100 ? us : 0;
}

static void show(uint32_t now) {
  const bool power = rx->main_on(now);
  const estop::Lamp lamp = rx->lamp(now);
  const bool blink = now / 250 % 2;                           // red blinking: latched on, waiting for precharge or autopilot
  digitalWrite(pin::LAMP_RED, lamp == estop::Lamp::KILLED && (!rx->armed() || blink));
  digitalWrite(pin::LAMP_AMBER, lamp == estop::Lamp::MANUAL);
  digitalWrite(pin::LAMP_GREEN, lamp == estop::Lamp::AUTO);
  digitalWrite(pin::POWER_OUT, power);
  digitalWrite(pin::BUZZER, (rx->holding() && !power) || rx->precharge_on(now) || (rx->welded() && blink));
}

void loop() {
  esp_task_wdt_reset();
  const uint32_t now = millis();
  service_radio(now);

  static uint32_t t_sample, t_print;
  if (now - t_sample >= 5) { t_sample = now; sample_inputs(now); show(now); }
  rx->tick(now, in, rnd());

  static uint32_t t_edge;
  static bool level;
  if (micros() - t_edge >= 250) {                             // 2 kHz square wave
    t_edge = micros();
    level = !level;
    digitalWrite(pin::COIL, level && rx->main_on(now));
    digitalWrite(pin::PRECHARGE, level && rx->precharge_on(now));
  }

  if (now - t_print >= 500 && Serial.availableForWrite() > 100) {
    t_print = now;
    const char* b = rx->blocker();
    Serial.printf("KILL,%s,%s,%s,rssi=%.0f,tx_mv=%u,estop_mv=%u,bus_mv=%u,ap_us=%u\n", rx->main_on(now) ? "ON" : rx->armed() ? "WAIT" : "OFF",
                  name(rx->reason()), b ? b : "ready", radio.getRSSI(), rx->tx_batt_mv(), unsigned(in.estop_mv), unsigned(in.bus_mv), in.ap_us);
  }
}
