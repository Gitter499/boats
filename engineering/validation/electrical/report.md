# Electrical validation

64 of 74 checks pass, 10 fail. 15 of 15 benchmark cases pass.
Design files: `shared/electrical/`, `pep/electrical/`, `roboboat/electrical/`. Rerun: `nice -n 5 python engineering/validation/electrical/run.py`.

## What fails, and what to do

- **PEP: Bus stays under the controller limit if braking is left on and the contactor opens (156 J).** 76.777 V, limit <= 75 V.
- **PEP: Surge clamp survives that energy.** 153.41 J, limit <= 70.0971 J.
- **PEP: Autopilot program hangs: thrust off.** 2.3131 s, limit <= 1 s.
- **PEP: Bare board under a water film: leakage at which it can switch on or fail to stop.** 300000 ohm, limit <= 1e4 ohm (assumed tap-water film).
- **RoboBoat: Bare board under a water film: leakage at which it can switch on or fail to stop.** 300000 ohm, limit <= 1e4 ohm (assumed tap-water film).
- **RoboBoat: Computer case, black case: inside air in full sun at 30 C, highest load.** 67.4242 C, limit <= 60 C.
- **RoboBoat: Battery box, black case: inside air in full sun at 30 C, highest load.** 67.2628 C, limit <= 60 C.
- **RoboBoat: Raspberry Pi processor, white case, 100 % load for an hour (10.6 W).** 91.8766 C, limit <= 80 C.
- **RoboBoat: Boat router inside the case.** 48.3008 C, limit <= 40 C.
- **PEP: WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 500 m.** 3.4657 dB, limit >= 10 dB.

1. Set VESC battery regeneration, brake current and timeout brake current to 0 and read the settings back before every event: with braking left on, an opening contactor lets the motor push the PEP bus to 77 V and overloads the surge clamp.
2. Paint or wrap both RoboBoat cases white. Black fails the 60 C limit.
3. Coat the kill board (silicone conformal coating, both sides, three coats) before it goes afloat and run a bare ground wire around the gate tracks. A water film can switch an uncoated board on and disable STOP on the handheld. This is the one single cause found that defeats both channels.
4. Firmware: shorten the link timeout from 0.85 to 0.75 s. The dead-handheld stop then has 15 % in hand instead of 5 %.
5. PEP: let the supervisor alternate the permission pulse (for example 1950 and 2000 us on every pass) and let the receiver demand a change within 0.4 s. A hung autopilot is then caught in about 0.6 s instead of 2.3 s.
6. RoboBoat: buy seven 10x38 mm gPV links in DIN holders instead of the blade fuse block. A dead short reaches 1.2 to 2.1 kA and blade fuses are only rated to break 1 kA.
7. Fit the computer with a heat path to the case wall or limit it to about 8 W. Move the WiFi router out of the case or accept running it above its 40 C rating.
8. Twist the two PEP leads to the deck switch: compass error 1.0 instead of 10 degrees at cruise. RoboBoat: twist the pack leads and run the compass-motor calibration (8 degrees at full thrust otherwise).
9. Use the 50 Hz ELRS packet rate on PEP and 5.8 GHz WiFi only.

## Stopping

![Stop times](figs/stop_times.png)

Two independent channels cut thrust: the contactor, and a gate in the throttle signal lines. 105 single faults were injected into the board netlist for PEP and 105 for RoboBoat
(40 of the PEP part faults stop the boat by themselves). Faults that remove one channel without any pre-launch test showing it: none.

| Single fault | What happens | Thrust off after | Found before launch by |
|---|---|---|---|
| Contactor welded | STOP and the red button both block the throttle pulses | 0.39 s / 0.36 s | Receiver sees voltage 10 s after a stop, shows WELDED, refuses to arm |
| Precharge relay welded | Resistor limits the bus to 19 W (PEP) or 10 W; throttle pulses blocked | as above | Same WELDED message |
| Coil or button wire broken, connector off | Coil dead: contactor opens | < 0.1 s | Will not close |
| Coil return wire chafed to ground | Contactor stays closed, throttle gate stops the boat; red button still opens it | 0.39 s | Closes by itself at power-up; TEST A and B fail |
| Red button cable shorted | Handheld still opens the contactor; second button contact blocks the throttle | 0.14 s | Button test: contactor does not drop |
| One transistor or gate drive shorted | The other one in series opens | 0.14 s | TEST A or TEST B fails |
| Handheld dead, battery flat, crashed | No valid frame for 0.85 s: opens and stays open | 0.95 s | Under 3.6 V it will not arm |
| Radio jammed, out of range, antenna off | Same | 0.95 s | Range walk; signal level on the display |
| STOP button wire open or shorted | Reads as STOP | 0.14 s | Cannot arm |
| Receiver program stuck, pin high or low | Square wave stops, gate voltage decays | 0.10 s | Reset held during the test |
| 12 V or 5 V supply of the kill board lost | Coil or square wave dies | < 0.2 s | Will not arm |
| Supply dips during a thruster short | Kill board stays above 12.1 V; no false trip, no false arm | - | EB3 |
| Battery plugged in, nobody arming | Gate kick drives 0.6 mA, pull-in needs 327 mA: contactor stays open. The first design reached 446 mA | - | Plug in with the propeller off; no click |
| Water on the bare kill board | Film under 300 kohm to both gates can close the contactor. Under 30 kohm **STOP on the handheld no longer works**; the red button still opens the contactor | red button only | Coat the board; no click at power-up |
| Navigation data missing or wrong (PEP) | Supervisor withdraws permission | 0.94 s | Unplug GNSS on the bench |
| Autopilot resets, script crashes | Permission pulses end | 0.27 s | Same |
| Autopilot program hangs with its outputs frozen (PEP) | Pulses go on until its 2 s watchdog bites | 2.31 s (over 1 s) | A person with the handheld stops it in 0.2 s |
| Controller power negative comes off | Return current finds the 10 ohm signal-ground resistor and burns it open | - | Motor will not run |
| Main fuse or pack fuse blows | No power | at once | No bus voltage |

![Plug-in](figs/gate_plug_in.png)

The first board design let the contactor pull in when the battery was plugged in. The coupling capacitors that pass the square wave also passed the edge of the supply. They are now 15 nF into 470 nF with 56 kohm.

## Shorts and fuses

![Fuses](figs/fuse_and_wire.png)

| Boat | Dead short | Fuse | Current, strongest pack | Fuse can break | Cleared in | Wire after |
|---|---|---|---|---|---|---|
| PEP | across the main fuse outlet | JJN 80 A | 3557 A | 20000 A | 0.5 ms | 90 C |
| PEP | at the deck switch | JJN 80 A | 2827 A | 20000 A | 0.9 ms | 90 C |
| PEP | at the motor controller input | JJN 80 A | 2146 A | 20000 A | 1.4 ms | 90 C |
| PEP | at the 12 V converter input | gPV 10 A | 1263 A | 10000 A | 0.5 ms | 92 C |
| RoboBoat | at one pack fuse outlet | MRBF 40 A | 2453 A | 9222 A | 2.0 ms | 91 C |
| RoboBoat | at a 20 A holder outlet | gPV 20 A | 1740 A | 10000 A | 0.5 ms | 91 C |
| RoboBoat | at an aft controller | gPV 20 A | 1054 A | 10000 A | 1.1 ms | 91 C |
| RoboBoat | at a forward controller | gPV 20 A | 641 A | 10000 A | 2.8 ms | 91 C |
| RoboBoat | at the computer case | gPV 15 A | 651 A | 10000 A | 1.0 ms | 91 C |

## Precharge, brown-out, heat, radio

![Precharge](figs/precharge.png)

![Brown-out](figs/brown_out.png)

![Case temperature](figs/case_temperature.png)

![Radio](figs/radio_margin.png)

## All checks

| | Boat | Claim | Value | Criterion | Margin | Closed by |
|---|---|---|---|---|---|---|
| **FAIL** | PEP | Bus stays under the controller limit if braking is left on and the contactor opens (156 J) | 76.777 V | <= 75 V | -2 % | EB4: spin down with the bus on a scope; settings read back before every event |
| **FAIL** | PEP | Surge clamp survives that energy | 153.41 J | <= 70.0971 J | -119 % | EB4 |
| **FAIL** | PEP | Autopilot program hangs: thrust off | 2.3131 s | <= 1 s | -131 % | E10: unplug GNSS; halt the autopilot in the debugger |
| **FAIL** | PEP | Bare board under a water film: leakage at which it can switch on or fail to stop | 300000 ohm | <= 1e4 ohm (assumed tap-water film) | -2900 % | E11: mist the coated board, everything released |
| **FAIL** | PEP | WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 500 m | 3.4657 dB | >= 10 dB | -65 % | EW1: link statistics at twice the range |
| **FAIL** | RoboBoat | Bare board under a water film: leakage at which it can switch on or fail to stop | 300000 ohm | <= 1e4 ohm (assumed tap-water film) | -2900 % | E11: mist the coated board, everything released |
| **FAIL** | RoboBoat | Computer case, black case: inside air in full sun at 30 C, highest load | 67.4242 C | <= 60 C | -12 % | EB6: closed case in the sun for 2 h with loggers |
| **FAIL** | RoboBoat | Battery box, black case: inside air in full sun at 30 C, highest load | 67.2628 C | <= 60 C | -12 % | EB6: closed case in the sun for 2 h with loggers |
| **FAIL** | RoboBoat | Raspberry Pi processor, white case, 100 % load for an hour (10.6 W) | 91.8766 C | <= 80 C | -15 % | EB6 with stress-ng |
| **FAIL** | RoboBoat | Boat router inside the case | 48.3008 C | <= 40 C | -21 % | EB6; or move it under the camera shade |
| pass | both | Plugging in the battery cannot switch the contactor: coil current | 0.6421 mA | <= 23.1 mA | 97 % | E4: plug in 20 times with everything released |
| pass | both | Plugging in the battery cannot switch the precharge relay: coil current | 0.819 mA | <= 3 mA | 73 % | E4: plug in 20 times with everything released |
| pass | both | Gate peak at plug-in stays under the lowest threshold of a hot IRLZ44N | 0.8163 V | <= 0.825 V | 1 % | E4 |
| pass | both | Six quick re-plugs in a row: gate peak | 0.7749 V | <= 0.825 V | 6 % | E4 |
| pass | both | Gate voltage while running, worst corner at 9 V | 4.5263 V | >= 4 V | 13 % | E2: scope on the gate |
| pass | both | Coil current gone after the last edge, worst corner | 90.0858 ms | <= 100 ms | 10 % | E4: hold the receiver in reset |
| pass | both | Firmware tests that read the board values pass | 0 failures | <= 0 failures | 0 % | E4 |
| pass | both | Kill link power density | 2.7815 dBm/3kHz | <= 8 dBm/3kHz | 65 % | Buy boards with an FCC ID that covers 500 kHz |
| pass | PEP | Wiring list passes all 8 electrical rules | 0 failures | <= 0.001 failures | 100 % | Continuity check of every wire against harness.csv |
| pass | PEP | No copper path reaches a propulsion or payload load without passing the contactor | 0 paths | <= 0.001 paths | 100 % | E1: red button, then measure 0 V at every controller |
| pass | PEP | Hottest wire at full continuous power (P1, 50 C air) | 74.6 C | <= 105 C | 29 % | EB2: thermocouple on the main lead during the endurance run |
| pass | PEP | Wire voltage drop, pack to controller, at peak current | 2.3036 % | <= 3 % | 23 % | EB2: measure at the controller input |
| pass | PEP | Every fused wire outlives its fuse at every fault current (worst: P2, 182 A) | 4.6087 x | >= 1 x | 361 % | EB7: overload one 20 A link on sacrificial wire |
| pass | PEP | Pack fuse can break a dead short across the main fuse outlet | 3556.81 A | <= 20000 A | 82 % | EB1: measure pack resistance on arrival |
| pass | PEP | Branch fuse (gPV 10 A) can break a dead short at the 12 V converter input | 1262.53 A | <= 10000 A | 87 % | EB1; EB7 with the real packs behind their pack fuses |
| pass | PEP | Precharge passes the firmware threshold with an empty pack and 5 W idle load | 36.6905 V | >= 34 V | 8 % | E7: scope on the load side |
| pass | PEP | Inrush when the contactor closes | 84.6884 A | <= 200 A | 58 % | E7: current probe or shunt |
| pass | PEP | Arc time when the contactor opens at peak current | 0.027 ms | <= 1 ms | 97 % | E2: inspect contacts after 20 stops |
| pass | PEP | Plug-in current pulse through the 10 A fuse (12 V converter, 470 uF assumed), share of its melting I2t | 5.1317 % | <= 22 % | 77 % | E4 |
| pass | PEP | Hot contactor still pulls in at the lowest supply voltage | 1.1006 x | >= 1 x | 10 % | E2 with a warm coil and 14.0 V |
| pass | PEP | Ground shift between kill board and controller at peak current | 0.4208 V | <= 0.8 V | 47 % | EB3: scope across the two grounds |
| pass | PEP | Compass error from the deck-switch leads at cruise, leads twisted (3 mm) | 1.0312 deg | <= 5 deg | 79 % | EW1: compass-motor calibration, current against heading |
| pass | PEP | Red button on the boat: thrust off | 0.07 s | <= 1 s | 93 % | E1 |
| pass | PEP | STOP on the handheld: thrust off | 0.1411 s | <= 1 s | 86 % | E2 |
| pass | PEP | Handheld dead or out of range: thrust off | 0.9501 s | <= 1 s | 5 % | E3 |
| pass | PEP | Receiver program hangs: thrust off | 0.1001 s | <= 1 s | 90 % | E4 |
| pass | PEP | STOP with a welded contactor: thrust off | 0.391 s | <= 1 s | 61 % | E9: pull the coil plug high, press STOP, wheels free |
| pass | PEP | Navigation data bad: thrust off | 0.9351 s | <= 1 s | 6 % | E10: unplug GNSS; halt the autopilot in the debugger |
| pass | PEP | Autopilot resets: thrust off | 0.2651 s | <= 1 s | 73 % | E10: unplug GNSS; halt the autopilot in the debugger |
| pass | PEP | 105 single faults on the kill board and its wires: thrust still stops, by handheld and by red button | 0 unsafe | <= 0 unsafe | 0 % | E5 and the pre-launch check |
| pass | PEP | Electronics case under the hatch: 30 min in the sun, race, 15 min closed | 43.8704 C | <= 60 C | 27 % | EB6 and EW2 |
| pass | PEP | kill link 915 MHz: worst margin out to 500 m | 22.2054 dB | >= 10 dB | 122 % | E8: range walk |
| pass | PEP | RC 2.4 GHz, 50 Hz: worst margin out to 500 m | 13.7724 dB | >= 10 dB | 38 % | EW1: link statistics at twice the range |
| pass | RoboBoat | Wiring list passes all 8 electrical rules | 0 failures | <= 0.001 failures | 100 % | Continuity check of every wire against harness.csv |
| pass | RoboBoat | No copper path reaches a propulsion or payload load without passing the contactor | 0 paths | <= 0.001 paths | 100 % | E1: red button, then measure 0 V at every controller |
| pass | RoboBoat | Hottest wire at full continuous power (P4, 50 C air) | 70.1 C | <= 105 C | 33 % | EB2: thermocouple on the main lead during the endurance run |
| pass | RoboBoat | Wire voltage drop, pack to controller, at peak current | 2.0743 % | <= 3 % | 31 % | EB2: measure at the controller input |
| pass | RoboBoat | Every fused wire outlives its fuse at every fault current (worst: L1, 33 A) | 12.0372 x | >= 1 x | 1104 % | EB7: overload one 20 A link on sacrificial wire |
| pass | RoboBoat | Pack fuse can break a dead short at one pack fuse outlet | 2452.55 A | <= 9222.22 A | 73 % | EB1: measure pack resistance on arrival |
| pass | RoboBoat | Branch fuse (gPV 20 A) can break a dead short at a 20 A holder outlet | 1740.03 A | <= 10000 A | 83 % | EB1; EB7 with the real packs behind their pack fuses |
| pass | RoboBoat | Precharge passes the firmware threshold with an empty pack and 4 W idle load | 11.4571 V | >= 10 V | 15 % | E7: scope on the load side |
| pass | RoboBoat | Inrush when the contactor closes | 68.2608 A | <= 200 A | 66 % | E7: current probe or shunt |
| pass | RoboBoat | Arc time when the contactor opens at peak current | 0.002 ms | <= 1 ms | 100 % | E2: inspect contacts after 20 stops |
| pass | RoboBoat | Bus stays under the controller limit if braking is left on and the contactor opens (11 J) | 22.0577 V | <= 25.2 V | 12 % | EB4: spin down with the bus on a scope; settings read back before every event |
| pass | RoboBoat | Surge clamp survives that energy | 10.41 J | <= 34.0423 J | 69 % | EB4 |
| pass | RoboBoat | Computer supply input while a thruster lead is shorted or all thrusters start | 11.2529 V | >= 9 V | 25 % | EB3: short one branch through its fuse with the computer logging |
| pass | RoboBoat | Kill board supply in the same event | 12.1258 V | >= 8 V | 52 % | EB3 |
| pass | RoboBoat | 5 V at the computer after a 0.8 to 5 A step | 5.0075 V | >= 4.75 V | 5 % | EB3: scope at the computer with stress-ng; add 1000 uF if under 4.9 V |
| pass | RoboBoat | Plug-in current pulse through the 5 A fuse (kill board, 1000 uF), share of its melting I2t | 5.7646 % | <= 22 % | 74 % | E4 |
| pass | RoboBoat | Plug-in current pulse through the 15 A fuse (computer hold-up, 4700 uF), share of its melting I2t | 10.1538 % | <= 22 % | 54 % | E4 |
| pass | RoboBoat | Hot contactor still pulls in at the lowest supply voltage | 1.1221 x | >= 1 x | 12 % | E2 with a warm coil and 14.0 V |
| pass | RoboBoat | Ground shift between kill board and controller at peak current | 0.2413 V | <= 0.8 V | 70 % | EB3: scope across the two grounds |
| pass | RoboBoat | Red button on the boat: thrust off | 0.08 s | <= 1 s | 92 % | E1 |
| pass | RoboBoat | STOP on the handheld: thrust off | 0.1511 s | <= 1 s | 85 % | E2 |
| pass | RoboBoat | Handheld dead or out of range: thrust off | 0.9601 s | <= 1 s | 4 % | E3 |
| pass | RoboBoat | Receiver program hangs: thrust off | 0.1101 s | <= 1 s | 89 % | E4 |
| pass | RoboBoat | STOP with a welded contactor: thrust off | 0.361 s | <= 1 s | 64 % | E9: pull the coil plug high, press STOP, wheels free |
| pass | RoboBoat | 105 single faults on the kill board and its wires: thrust still stops, by handheld and by red button | 0 unsafe | <= 0 unsafe | 0 % | E5 and the pre-launch check |
| pass | RoboBoat | Computer case, white, 2 years old: inside air in full sun at 30 C, highest load | 53.8766 C | <= 60 C | 10 % | EB6: closed case in the sun for 2 h with loggers |
| pass | RoboBoat | Battery box, white, 2 years old: inside air in full sun at 30 C, highest load | 54.315 C | <= 60 C | 9 % | EB6: closed case in the sun for 2 h with loggers |
| pass | RoboBoat | Raspberry Pi processor, white case, vision load (6 W) | 69.8102 C | <= 80 C | 13 % | EB6 with the vision program running |
| pass | RoboBoat | kill link 915 MHz: worst margin out to 150 m | 42.9024 dB | >= 10 dB | 329 % | E8: range walk |
| pass | RoboBoat | RC 2.4 GHz, 50 Hz: worst margin out to 150 m | 34.6079 dB | >= 10 dB | 246 % | EW1: link statistics at twice the range |
| pass | RoboBoat | WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 150 m | 17.3788 dB | >= 10 dB | 74 % | EW1: link statistics at twice the range |

## Benchmarks

| Case | Reference | Computed | Expected | Error | |
|---|---|---|---|---|---|
| RC charge through 33 ohm into 2.2 mF, voltage at t = RC | V (1 - 1/e) | 31.8589 | 31.8589 | 0.0 % | ok |
| Coil decay against a 24.7 V clamp, time to 0.1 A | L/R ln((I0 + V/R)/(I + V/R)) | 0.00771 | 0.00771 | -0.0 % | ok |
| Uncontrolled inrush into 2.2 mF through 3 uH, 30 mohm: peak | series RLC, V/(wd L) exp(-a t) sin(wd t) | 811.199 | 811.191 | 0.0 % | ok |
| Dead short with an I2t fuse, clearing time | closed-form RL integral against ngspice | 2.26669 | 2.26669 | -0.0 % | ok |
| Wire heating: 12 AWG, 90 C in 30 C free air | NEC table 310.17, 40 A | 44.1727 | 40 | 10.43 % | ok |
| Adiabatic wire factor, 70 to 160 C | IEC 60364-5-54, k = 115 | 115.004 | 115 | 0.0 % | ok |
| Sealed steel cabinet, 300 W on 42 ft2: air rise | Elliott Electric Supply worked example (Hoffman chart), 30 F | 17.4676 | 16.6667 | 4.81 % | ok |
| Grey cabinet in 97 W/ft2 sun, no load: air rise | nVent Hoffman catalogue, solar rise about 40 F for ANSI 61 grey | 21.3115 | 22.2222 | -4.1 % | ok |
| Temperature drop across a 1 m wall of k = 0.2 W/mK | q d/(k A) = 50 K | 50 | 50 | 0.0 % | ok |
| Two-ray received power, 900 MHz, 5 km, 50 m and 1.5 m | Rappaport, Wireless Communications, example 4.6: -92.7 dBm (approximate form) | -92.7959 | -92.7 | 0.1 % | ok |
| Free-space loss at 100 m, 900 MHz | 20 log(lambda / 4 pi d) | -71.5324 | -71.5324 | 0.0 % | ok |
| Far two-ray loss, 20 km, 2 m and 1 m | 20 log(h1 h2 / d2) | -166.021 | -166.021 | 0.0 % | ok |
| Angle of least reflection, vertical polarisation, eps 80 | asin(1/sqrt(81)) | 6.37834 | 6.37937 | -0.02 % | ok |
| Contactor release with a 24 V clamp, model fitted to the 50 ms diode figure | Albright SW80P: 5 ms without, 8 to 20 ms with diode and resistor | 13.2 | 14 | -5.5 % | ok |
| Wiring rule check finds seeded mistakes | 7 kinds planted in the RoboBoat list | 7 | 7 | 0.0 % | ok |

Time-step convergence, RC case: 2 ms 31.8616 V, 0.5 ms 31.8591 V, 0.1 ms 31.8589 V, 0.02 ms 31.8589 V. Fault survey: 50 us steps against 12.5 us change the release time by under 0.1 ms.

## Limits

- Pack resistance is not published. Shorts use 0.8 to 3.6 mohm per cell; measure on arrival.
- Controller capacitance (1 to 4 mF PEP, 220 to 1000 uF each RoboBoat), idle power, rotor inertia and the 200 A relay release time are estimates.
- Data sheets give no dc total-clearing I2t for class T, blade or gPV fuses. The slow limit is twice the average melting value (assumption); the smallest margin leaves a factor 4.6.
- The water check assumes one film from 12 V to all gates at once; the 10 kohm target for tap water on a bare board is an assumption.
- The fault survey opens and shorts one part at a time with typical transistors. It does not cover drift, intermittent joints or two faults at once.
- The contactor arc model is a lower-bound voltage model without magnetic blowout. The 200 A relay on RoboBoat has no published dc voltage rating.
- Radio figures use typical antenna gains and vendor sensitivities; the boards may be clones.
- The 5 V supply droop uses an assumed converter bandwidth.

## Sources

- Fuses: [class T, Bussmann JJN 1025](https://cdn.eicom.ru/media/PDF/593846.pdf), [MRBF](https://www.delcity.net/documents/navico-group/delcity/documents/technical-documents/engineering-drawings/MRBF-XXX-SALES.pdf), [blade, Littelfuse 257](https://www.farnell.com/datasheets/237771.pdf), [gPV, Littelfuse 828](https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/cartridge-fuses/10x38mm-fuses/828/0828010-p) (5, 15 and 20 A values from the [June 2025 sheet](https://www.mouser.com/catalog/specsheets/Littelfuse_6-18-2025_Fuse_828.pdf) as quoted by a search engine; the file itself could not be opened)
- Contactor model: [Albright SW80P data sheet](https://cdn.shopify.com/s/files/1/0612/8493/files/SW80P-Data-Sheet.pdf). Contactor: [Rincon RXC20](https://www.digikey.com/en/products/detail/rincon-power/RXC20P1AX/25675477)
- Computer cooling: [Raspberry Pi](https://www.raspberrypi.com/news/heating-and-cooling-raspberry-pi-5/). Router: [GL-SFT1200, 0 to 40 C](https://docs.gl-inet.com/router/jp/3/specification/gl-sft1200/)
- Radio: [ELRS sensitivity](https://www.expresslrs.org/info/signal-health/), [EAP225-Outdoor](https://www.omadanetworks.com/us/business-networking/omada-wifi-outdoor/eap225-outdoor/), [47 CFR 15.247](https://www.ecfr.gov/current/title-47/section-15.247)
- Wire: NEC table 310.17; IEC 60364-5-54 annex A
