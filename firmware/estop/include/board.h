// Pins: Heltec WiFi LoRa 32 V3 (ESP32-S3FN8 + SX1262). The only file to touch for another board.
#pragma once
#include <stdint.h>

namespace pin {
// Fixed on the board
constexpr int LORA_NSS = 8, LORA_SCK = 9, LORA_MOSI = 10, LORA_MISO = 11, LORA_RST = 12, LORA_BUSY = 13, LORA_DIO1 = 14;
constexpr int OLED_SDA = 17, OLED_SCL = 18, OLED_RST = 21, VEXT = 36, VBAT = 1, VBAT_EN = 37;

// Receiver (boat)
constexpr int COIL = 47;        // charge pumps -> two MOSFETs in series -> main contactor coil
constexpr int PRECHARGE = 48;   // charge pump -> MOSFET -> precharge relay coil
constexpr int ESTOP_SENSE = 4;  // ADC1: coil supply after the red button, 100k / 22k
constexpr int BUS_SENSE = 5;    // ADC1: load side of the contactor, 10k + 470k / 22k
constexpr int RESET = 6;        // momentary button to GND, internal pull-up
constexpr int AUTOPILOT = 7;    // servo pulse from the autopilot through 1k, internal pull-down
constexpr int LAMP_RED = 38, LAMP_AMBER = 39, LAMP_GREEN = 40;   // light tower through MOSFETs or ULN2803A
constexpr int POWER_OUT = 41;   // 3.3 V while the contactor is commanded closed: to autopilot or companion through 1k
constexpr int BUZZER = 42;

// Transmitter (handheld)
constexpr int STOP_DRIVE = 4, STOP_SENSE = 5;     // the STOP button's normally-closed contact between them, 1k in series
constexpr int LED_GREEN = 38, LED_RED = 39;       // through 330 ohm
// BUZZER is the same pin on both
}  // namespace pin

constexpr float ESTOP_DIVIDER = (100.0f + 22.0f) / 22.0f;
constexpr float BUS_DIVIDER = (10.0f + 470.0f + 22.0f) / 22.0f;  // 10k at the contactor stud, 470k on the board; 55.5 V -> 2.43 V
constexpr float VBAT_DIVIDER = 4.9f;                             // 390k / 100k on the board
constexpr float TCXO_VOLTAGE = 1.8f;
