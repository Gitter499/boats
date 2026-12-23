# Firmware: wireless kill link

One firmware for both boats, on Heltec WiFi LoRa 32 V3 boards (ESP32-S3, SX1262, 915 MHz). Each boat has a receiver on its kill
board and a handheld transmitter. Nothing here shares a radio, a processor or a power path with the autopilot or the computer.

There is no payload firmware. The autopilot switches the pump (S7) and the nozzle servo (S5) directly, and
`roboboat_guard.lua` shuts the pump off when the computer goes silent. A second board would add a part, a link and a failure mode
and remove none. The payload supply is on the switched side of the contactor, so a kill stops the payload too (RoboBoat 2026 rule 5.3.1).

## How it behaves

| Situation | Result |
|---|---|
| STOP pressed, its cable cut or shorted | contactor opens, stays open |
| Transmitter dead, out of range, jammed | opens after 0.75 s without a valid frame, stays open |
| Transmitter battery under 3.4 V for 2 s | opens, stays open. Under 3.6 V it will not arm |
| Red button on the boat | cuts the coil current itself; the receiver also latches |
| Receiver crashed, resetting or unpowered | gate drive decays, opens, stays open |
| PEP autopilot withdraws permission or goes silent with power on | opens, stays open, also when the permission returns |
| PEP autopilot hangs and repeats its last pulse | opens after 0.4 s without a change, stays open: the supervisor script moves the pulse by 50 us on every pass |

"Stays open" means until a person holds the reset button on the boat for 1 s with the transmitter in RUN. No radio message, recorded
or live, and no autopilot output can arm the boat. One case needs care: after reset the PEP receiver waits for the autopilot's
permission ("WAIT PILOT") and closes the contactor when it comes. So press reset last, when everybody is clear of the propeller.

The green LED and `POWER ON` on the handheld are the boat's own report of its contactor command. `RADIO FAULT` or a blank screen
means the handheld is not protecting anyone.

## Pins

| Receiver | GPIO | | Handheld | GPIO |
|---|---|---|---|---|
| Contactor drive, 2 kHz square wave | 47 | | STOP contact, drive side, through 1 kohm | 4 |
| Precharge drive, 2 kHz square wave | 48 | | STOP contact, sense side, 10 kohm to GND | 5 |
| Coil supply after the red button, 100k / 22k | 4 | | Green LED, 330 ohm | 38 |
| Contactor load side, 10k + 470k / 22k | 5 | | Red LED, 330 ohm | 39 |
| Reset button to GND | 6 | | Buzzer, through a 2N3904 | 42 |
| Autopilot pulse, 1 kohm | 7 | | Li-ion cell, 1000 mAh or more | battery socket |
| Lamps red / amber / green (ULN2803A) | 38 / 39 / 40 | | | |
| Power-on signal out, 1 kohm | 41 | | | |
| Buzzer | 42 | | | |

The pins are set in `estop/include/board.h`. The receiver circuit is `shared/electrical/kill_board.yaml`. Check the polarity of the
cell plug against the board before plugging it in: the socket has no standard. Never connect USB while the kill board feeds 5 V.

The contactor pin carries a square wave made by the main loop, not a level. A stuck pin therefore cannot hold the contactor.
The gate drives must stay off when 12 V is first applied: 15 nF coupling, 470 nF storage, 56 kohm bleed.
`test_firmware_boards.py` checks the values in the board file against this.

## Build and flash

    pip install platformio
    cd firmware/estop
    python tools/pair.py                      # once: random ID and key per boat -> include/secrets.h (not in git, keep a copy)
    pio run -e rx_roboboat -t upload          # also tx_roboboat, rx_pep, tx_pep
    pio device monitor                        # one status line every 0.5 s

Label each board with its boat. A spare handheld flashed from the same `secrets.h` works at once, but keep it switched off: any paired
handheld in STOP stops the boat, and two in RUN disturb each other.

Per-boat settings are in `estop/include/boat_config.h`: RoboBoat on 904.6 MHz, PEP on 911.0 MHz. If another team sits on a channel, change it and
flash both ends. Keep other 902-928 MHz transmitters off the boats; RC is on 2.4 GHz.

## Arming

1. Handheld on, STOP pulled out. The screen shows `PRESS RESET`.
2. Red button on the boat pulled out. People clear of the propellers.
3. Hold reset for 1 s; the buzzer sounds while it is held. RoboBoat closes after 1 s of precharge.
4. PEP: the red lamp blinks and the handheld shows `WAIT PILOT` until the autopilot is armed, then the contactor closes after 1.5 s.

The lamp is red when power is off, amber when on, green when on and autonomous. If reset is refused, the USB status line gives the reason.

## Bench and water tests

None of these has been done yet. Do E1 to E5 with propellers off, then E2, E3 and E5 again before every launch.

| | Test | Pass |
|---|---|---|
| E1 | Red button with thrusters running | power gone at once, no restart when it is pulled out |
| E2 | STOP, 20 times, scope or phone video at 240 fps on contactor and handheld | under 0.3 s each |
| E3 | Pull the handheld's battery, 20 times | 0.7 to 1.0 s each |
| E4 | Hold the receiver in reset (RST) while power is on; plug in the boat battery with everything released | opens; never closes, not even for an instant |
| E5 | TEST A and TEST B on the kill board, one at a time, while power is on | each one alone opens the contactor. If not, that transistor is shorted |
| E6 | Transmitter battery replaced by a bench supply, turned down | will not arm under 3.6 V, trips under 3.4 V |
| E7 | Precharge: scope on the load side | over 90 % of the pack voltage before the contactor closes; 10 s after a kill under 5 V (RoboBoat) or 12 V (PEP) |
| E8 | Range over water: walk away with the boat afloat until it trips | over 1 km, or twice the course length |

By calculation (two-ray model, antennas 1.2 m and 0.6 m above the water) the link has 14 dB in hand at 1 km. The boat's antenna must be
outside carbon and metal, above deck.

## Radio rules (US)

47 CFR 15.247 allows 1 W for digital modulation in 902-928 MHz if the 6 dB bandwidth is at least 500 kHz. That is why the link uses 500 kHz LoRa,
at 22 dBm (0.16 W), with antennas up to 6 dBi. No duty-cycle limit applies; ours is 13 % from the handheld. The boards in the BOM may be clones. We
found no FCC grant for them, so buy boards with an FCC ID that covers 500 kHz LoRa, or rely on 15.23 (home-built, up to five, not from a kit)
knowingly. RoboNation may ask for the frequency plan: 904.6 and 911.0 MHz, 500 kHz wide.

## Tests on a PC

    cd software && python -m pytest -q -s tests/test_firmware_*.py
    PIO=pio python -m pytest -q -s tests/test_firmware_build.py        # compiles all four images, about 1 GB of downloads

`kill_logic.h` holds every decision and has no hardware in it. `rx.cpp` and `tx.cpp` also run unmodified against each other on stub hardware in
virtual time. `-s` prints the measured cut-off times.
