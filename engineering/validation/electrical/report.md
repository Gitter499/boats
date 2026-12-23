# Electrical validation

85 of 91 checks of the design as built pass, 6 fail. 4 more checks cover variants that are not built. 16 of 16 benchmark cases pass.
Design files: `shared/electrical/`, `pep/electrical/`, `roboboat/electrical/`. Rerun: `nice -n 5 python engineering/validation/electrical/run.py`.

## What fails, and what to do

- **PEP: Bus stays under the controller limit if braking is left on and the contactor opens (156 J).** 76.777 V, limit <= 75 V. Only with braking left on: battery regeneration and brake current are set to 0 in the controller file and read back before every launch, and again after every motor detection, which can write its own limits.
- **PEP: Surge clamp survives that energy.** 153.41 J, limit <= 70.0971 J. Same cause: with braking at 0 the clamp never works.
- **PEP: Voltage at the contactor in the 26 microseconds of breaking peak current.** 60.0893 V, limit <= 55.5 V. Accepted: it lasts tens of microseconds while the contactor breaks full current, every contactor does it, and a multimeter cannot show it; every steady voltage is 50.4 V or less.
- **RoboBoat: Raspberry Pi processor, white case, 100 % load for an hour (10.6 W).** 91.8766 C, limit <= 80 C. Accepted: the vision program draws about 6 W and passes; at full load the computer slows itself down and does not fail. Test EB6 decides.
- **RoboBoat: Boat router inside the case.** 48.3008 C, limit <= 40 C. Accepted for a 30 minute run: the router only carries reports to shore, the boat keeps control without it. Test EB6 decides.
- **PEP: WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 500 m.** 3.4657 dB, limit >= 10 dB. Accepted: video and tuning only. Control uses ELRS and the stop uses LoRa, both with margin at this range.

1. Set VESC battery regeneration, brake current and timeout brake current to 0 and read the settings back before every event: with braking left on, an opening contactor lets the motor push the PEP bus to 77 V and overloads the surge clamp.
2. PEP: before every event measure between the two negatives and the two positives (procedure below), and put that page in the white paper.
3. PEP: never connect the laptop to the motor controller and to the autopilot at the same time. The two USB cables join the two supplies.
4. PEP: set the servo supply to 8.4 V and measure it before the servo is connected; at the 6.0 V setting the boat will not arm.
5. PEP: keep the roll guard of the supervisor switched on (`PKS_ROLL` 30, `PKS_ROLL_KILL` 45). It is the only fast protection against a dead rudder servo or a broken servo wire: above 7 m/s it shuts the throttle past 30 degrees more than the turn needs, and past 45 it opens the contactor. With a cut at 30 degrees none of 6 runs capsized, highest roll 66 degrees.
6. Paint or wrap both RoboBoat cases white. Black fails the 60 C limit.
7. Coat the kill board (silicone conformal coating, both sides, three coats) before it goes afloat and run a bare ground wire around the gate tracks. A water film can switch an uncoated board on and disable STOP on the handheld. This is the one single cause found that defeats both channels.
8. RoboBoat: buy seven 10x38 mm gPV links in DIN holders instead of the blade fuse block. A dead short reaches 1.2 to 2.1 kA and blade fuses are only rated to break 1 kA.
9. Fit the computer with a heat path to the case wall or limit it to about 8 W. Move the WiFi router out of the case or accept running it above its 40 C rating.
10. Twist the two PEP leads to the deck switch: compass error 1.0 instead of 10 degrees at cruise. RoboBoat: twist the pack leads and run the compass-motor calibration (8 degrees at full thrust otherwise).
11. Use the 50 Hz ELRS packet rate on PEP and 5.8 GHz WiFi only.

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
| Handheld dead, battery flat, crashed | No valid frame for 0.75 s: opens and stays open | 0.85 s | Under 3.6 V it will not arm |
| Radio jammed, out of range, antenna off | Same | 0.85 s | Range walk; signal level on the display |
| STOP button wire open or shorted | Reads as STOP | 0.14 s | Cannot arm |
| Receiver program stuck, pin high or low | Square wave stops, gate voltage decays | 0.10 s | Reset held during the test |
| 12 V or 5 V supply of the kill board lost | Coil or square wave dies | < 0.2 s | Will not arm |
| Supply dips during a thruster short | Kill board stays above 12.0 V; no false trip, no false arm | - | EB3 |
| Battery plugged in, nobody arming | Gate kick drives 0.6 mA, pull-in needs 327 mA: contactor stays open. The first design reached 446 mA | - | Plug in with the propeller off; no click |
| Water on the bare kill board | Film under 300 kohm to both gates can close the contactor. Under 30 kohm **STOP on the handheld no longer works**; the red button still opens the contactor | red button only | Coat the board; no click at power-up |
| Navigation data missing or wrong (PEP) | Supervisor withdraws permission: contactor opens and stays open, also when the data come back, until a person holds reset | 0.94 s | Unplug GNSS on the bench |
| Autopilot resets, script crashes | Permission pulses end: opens and stays open until a person holds reset | 0.27 s | Same |
| Autopilot program hangs with its outputs frozen (PEP) | The pulse stops moving; the receiver demands a change every 0.4 s | 0.57 s | Halt the autopilot in the debugger |
| Controller power negative comes off | RoboBoat: return current finds the 10 ohm signal-ground resistor and burns it open. PEP: no other path exists, the motor stops | - | Motor will not run |
| PEP main disconnect opened, main packs or their fuse lost | No light in the optocoupler, permission pulses stop: contactor opens and stays open, also when the packs are back, until a person holds reset | 0.28 s | Step 7 of the launch check |
| PEP 12 V battery, its fuse or its switch lost | Coil, receiver and throttle pulses all die together | < 0.2 s | Nothing lights up |
| PEP rudder servo supply lost | Servo goes limp, no steering, no roll damping. Permission pulses stop: contactor opens and stays open until a person holds reset | 0.31 s | Step 7 of the launch check |
| PEP servo dead or its wire broken behind the supply | Not seen by the board. The supervisor shuts the throttle when roll passes 30 degrees more than the turn needs, opens the contactor past 45 degrees or when the boat leaves its lane | about 0.2 s after the roll limit | Rudder sweep and tilt test before launch |
| PEP insulation between the two supplies broken in one place | No current flows, nothing changes; a second break would short 50 V to 12 V | - | Meter check between the two negatives, before every event |
| Main fuse or pack fuse blows | No power | at once | No bus voltage |

![Plug-in](figs/gate_plug_in.png)

The first board design let the contactor pull in when the battery was plugged in. The coupling capacitors that pass the square wave also passed the edge of the supply. They are now 15 nF into 470 nF with 56 kohm.

## PEP: two supplies that share no conductor

![Two supplies](figs/two_supplies.png)

The 12 V side has its own battery. Four parts touch both sides, each across insulation. `shared/electrical/elec.py` searches the wiring list for a path from the main packs to the 12 V battery and stops the build if it finds one; three planted mistakes were found.
Lowest insulation from the data sheets, all four in parallel: 50 Mohm.

**How a judge checks it with a multimeter**

1. Unplug the main packs and the 12 V battery. Main disconnect ON, 12 V switch ON, so that every wire is in the circuit.
2. Meter on ohms, highest range. One lead on the black boat-side contact of the main battery plug, the other on the black boat-side contact of the 12 V battery plug. Expected: overload, or more than 1 megohm. Under 1 megohm is a fail.
3. The same between the two red contacts, and between each red and the other black.
4. Optional, everything plugged in, disarmed: volts between main plus and 12 V minus with a 10 kohm resistor across the meter leads. Expected: 0 V. Joined supplies would show about 50 V.
5. Main battery voltage at the main fuse: 50.4 V or less with full packs.

Steady voltage nowhere passes 50.4 V. While the contactor breaks 80 A the arc lifts its battery terminal to 60 V for 26 microseconds. A capacitor there would cure it and would add a spark at every plug-in, so it was left out.

**Why a battery and not a converter.** An isolated 72 V converter (Mean Well SD-100C-12: 8.5 A, 199 x 98 x 38 mm) does not fit the case, cannot feed the stalled servo and the pump together, and dies with the main disconnect. The battery keeps the autopilot, the radio stop and the pump alive with the main disconnect off.

![12 V side](figs/twelve_volt_side.png)

| 12 V side | |
|---|---|
| Average load | 16.7 W; two hours and ten minutes of pumping take 40 of 77 Wh; it would last 3.3 h |
| Rudder servo | supply 8.4 V, 10 A. Average 0.8 to 1.0 W while damping roll (5 W budgeted), 0.4 A highest in the record; stalled 7 A, 59 W, 8.1 V left at the servo |
| Everything at once, battery nearly empty | 10.6 A steady, 17 A for milliseconds; autopilot sees 9.6 V, kill board 9.4 V. A stalled servo does not reset the autopilot |
| Dead short at the servo supply | 76 to 135 A, the 7.5 A fuse opens; the 12 V bus falls to 1.7 V meanwhile. Autopilot and receiver restart, the contactor opens and stays open |

**If the servo supply fails**, the servo goes limp: no steering and no roll damping. The rudder pivot lies ahead of its centre of pressure, so the blade trails. The contactor opens after 0.31 s without help from the autopilot. This matters: with thrust left on at 10 m/s in beam chop 1 of 6 simulated runs capsized, the first passing 30 degrees after 3.7 s; with speed cut after 0.5 s none did and roll stayed under 32 degrees.

The board cannot see a dead servo or a wire broken behind the supply. The supervisor's off-course check is too slow for that, so it also guards the roll angle: above 7 m/s the throttle shuts past 30 degrees more than the turn needs, held 0.15 s; past 45 degrees the contactor opens. Runs with a dead servo: with a cut at 20 degrees none of 6 runs capsized, highest roll 36 degrees, at 25 degrees none of 6 runs capsized, highest roll 48 degrees, at 30 degrees none of 6 runs capsized, highest roll 66 degrees (cut 0.3 s after the limit, six runs each; roll with a working servo stayed under 19 degrees in the same waves). A lower limit keeps the boat flatter after this fault, but at 25 the guard also cut the throttle in 5 of 11 healthy races in hard weather, at 30 in 1 of 11 (`software/pep/results/README.md`). So 30 is used, and up to 18 degrees more roll after a dead servo is its price. These runs leave out the contactor, which opens at 45.

Isolator board, 44 single faults: 34 stop the boat or keep it from arming, 7 change nothing. 3 take away one protection without a sign while running: R5 short: a failed precharge is not seen; OC4 short: main disconnect off does not open the contactor; OC5 short: loss of the servo supply does not open the contactor. Step 7 of the launch check finds the last two; the first needs a second fault to matter.

## Shorts and fuses

![Fuses](figs/fuse_and_wire.png)

| Boat | Dead short | Fuse | Current, strongest pack | Fuse can break | Cleared in | Wire after |
|---|---|---|---|---|---|---|
| PEP | across the main fuse outlet | JJN 80 A | 3557 A | 20000 A | 0.5 ms | 90 C |
| PEP | at the deck switch | JJN 80 A | 2849 A | 20000 A | 0.9 ms | 90 C |
| PEP | at the motor controller input | JJN 80 A | 2112 A | 20000 A | 1.5 ms | 90 C |
| PEP | at the precharge relay | gPV 10 A | 1250 A | 10000 A | 0.5 ms | 95 C |
| PEP | on the 12 V side, at the fuse block | ATO 15 A | 235 A | 1000 A | 12.4 ms | 91 C |
| PEP | on the 12 V side, at the servo supply | ATO 7.5 A | 174 A | 1000 A | 4.0 ms | 90 C |
| RoboBoat | at one pack fuse outlet | MRBF 40 A | 2453 A | 9222 A | 2.0 ms | 91 C |
| RoboBoat | at a 20 A holder outlet | gPV 20 A | 1740 A | 10000 A | 0.5 ms | 91 C |
| RoboBoat | at an aft controller | gPV 20 A | 1054 A | 10000 A | 1.1 ms | 91 C |
| RoboBoat | at a forward controller | gPV 20 A | 590 A | 10000 A | 3.3 ms | 91 C |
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
| **FAIL** | PEP | Voltage at the contactor in the 26 microseconds of breaking peak current | 60.0893 V | <= 55.5 V | -8 % | E7: scope across the contactor |
| **FAIL** | PEP | WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 500 m | 3.4657 dB | >= 10 dB | -65 % | EW1: link statistics at twice the range |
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
| pass | PEP | Wiring list passes all 9 electrical rules | 0 failures | <= 0.001 failures | 100 % | Continuity check of every wire against harness.csv |
| pass | PEP | No copper path reaches a propulsion or payload load without passing the contactor | 0 paths | <= 0.001 paths | 100 % | E1: red button, then measure 0 V at every controller |
| pass | PEP | Hottest wire at full continuous power (P1, 50 C air) | 73.3 C | <= 105 C | 30 % | EB2: thermocouple on the main lead during the endurance run |
| pass | PEP | Wire voltage drop, pack to controller, at peak current | 2.3238 % | <= 3 % | 23 % | EB2: measure at the controller input |
| pass | PEP | Every fused wire outlives its fuse at every fault current (worst: P2, 182 A) | 4.6219 x | >= 1 x | 362 % | EB7: overload one 20 A link on sacrificial wire |
| pass | PEP | Pack fuse can break a dead short across the main fuse outlet | 3556.81 A | <= 20000 A | 82 % | EB1: measure pack resistance on arrival |
| pass | PEP | Blade fuse (ATO 15 A) can break a dead short on the 12 V side, at the fuse block | 234.953 A | <= 1000 A | 76 % | EB1 |
| pass | PEP | Branch fuse (gPV 10 A) can break a dead short at the precharge relay | 1250 A | <= 10000 A | 88 % | EB1; EB7 with the real packs behind their pack fuses |
| pass | PEP | Precharge passes the firmware threshold with an empty pack and 5 W idle load | 36.6905 V | >= 34 V | 8 % | E7: scope on the load side |
| pass | PEP | Inrush when the contactor closes | 83.5651 A | <= 200 A | 58 % | E7: current probe or shunt |
| pass | PEP | Arc time when the contactor opens at peak current | 0.0257 ms | <= 1 ms | 97 % | E2: inspect contacts after 20 stops |
| pass | PEP | Plug-in current pulse through the 3 A fuse (kill board, 1000 uF, from the 12 V battery), share of its melting I2t | 13.2646 % | <= 22 % | 40 % | E4 |
| pass | PEP | Hot contactor still pulls in at the lowest supply voltage (12 V battery nearly empty, pump running) | 1.0105 x | >= 1 x | 1 % | E2 with a warm coil and 14.0 V |
| pass | PEP | Compass error from the deck-switch leads at cruise, leads twisted (3 mm) | 1.0029 deg | <= 5 deg | 80 % | EW1: compass-motor calibration, current against heading |
| pass | PEP | Conductive paths between the 50 V side and the 12 V side | 0 joints | <= 0.001 joints | 100 % | Meter between the two negatives and the two positives, before every event |
| pass | PEP | Reading between the two negatives with a multimeter, dry boat | 49.776 Mohm | >= 1 Mohm | 4878 % | EB8 |
| pass | PEP | Highest steady voltage at any point of the boat | 50.4 V | <= 55.5 V | 9 % | Meter at the main fuse with full packs |
| pass | PEP | Throttle pulse width changed by the optocoupler, worst corner | 22.9137 us | <= 50 us | 54 % | E1: read the pulse in VESC Tool, then run its throttle calibration |
| pass | PEP | Throttle line with the controller 5 V missing | 0.0001 V | <= 1 V | 100 % | E1 |
| pass | PEP | Permission pulse at the receiver behind two optocouplers, high level | 3.1104 V | >= 2.475 V | 26 % | E10 |
| pass | PEP | Bus voltage at which the receiver reads "precharged" (28 to 33 V) | 33.3 V | <= 36 V | 8 % | EB5 |
| pass | PEP | Bus voltage from which a welded contactor is seen (11 to 14 V) | 14.2 V | <= 21 V | 32 % | E9 |
| pass | PEP | 44 single faults on the isolator board: boat runs and a welded contactor stays unseen | 0 unsafe | <= 0.001 unsafe | 100 % | Pre-launch check, steps 5 to 7 |
| pass | PEP | Supply current for the battery monitor with empty main packs | 10.8182 mA | >= 7.9 mA | 37 % | EB8: 5.0 to 5.2 V at the monitor |
| pass | PEP | 12 V battery used in 2 h with 10 min of pumping (40 of 77 Wh) | 52.1616 % | <= 80 % | 35 % | EB9: two hours on the bench |
| pass | PEP | 12 V battery current with the servo stalled, the pump running and everything on | 10.6238 A | <= 12 A | 11 % | EB9: hold the rudder by hand at full command |
| pass | PEP | Same, with the servo reversing at full speed and the pump starting (under 50 ms) | 17.3239 A | <= 24 A | 28 % | EB9 |
| pass | PEP | Autopilot supply in that event | 9.6444 V | >= 7 V | 38 % | EB9: autopilot log, no reset |
| pass | PEP | Kill board supply in that event | 9.4385 V | >= 8 V | 18 % | EB9 |
| pass | PEP | Rudder torque at the end of the servo wire (8.1 V at 7 A), against a stalled rudder at 12 m/s | 6.4111 N m | >= 5.03 N m | 27 % | EB9: spring scale on the tiller |
| pass | PEP | Average servo power while damping roll in beam chop | 1.0432 W | <= 5 W | 79 % | EB9 and EW2: supply current log |
| pass | PEP | Red button on the boat: thrust off | 0.07 s | <= 1 s | 93 % | E1 |
| pass | PEP | STOP on the handheld: thrust off | 0.1411 s | <= 1 s | 86 % | E2 |
| pass | PEP | Handheld dead or out of range: thrust off | 0.8501 s | <= 1 s | 15 % | E3 |
| pass | PEP | Receiver program hangs: thrust off | 0.1001 s | <= 1 s | 90 % | E4 |
| pass | PEP | STOP with a welded contactor: thrust off | 0.391 s | <= 1 s | 61 % | E9: pull the coil plug high, press STOP, wheels free |
| pass | PEP | Navigation data bad: thrust off | 0.9351 s | <= 1 s | 6 % | E10: unplug GNSS; halt the autopilot in the debugger |
| pass | PEP | Autopilot resets: thrust off | 0.2651 s | <= 1 s | 73 % | E10: unplug GNSS; halt the autopilot in the debugger |
| pass | PEP | Autopilot program hangs: thrust off | 0.5651 s | <= 1 s | 43 % | E10: unplug GNSS; halt the autopilot in the debugger |
| pass | PEP | Rudder servo supply fails: thrust off | 0.3061 s | <= 1 s | 69 % | Pre-launch check, step 7 |
| pass | PEP | Main disconnect opened: thrust off | 0.2751 s | <= 1 s | 72 % | Pre-launch check, step 7 |
| pass | PEP | Servo supply lost at 10 m/s in 0.10 m beam chop: thrust off before the tested limit of 0.5 s (roll then peaks at 32 degrees; without a cut 1 of 6 runs capsize) | 0.3061 s | <= 0.5 s | 39 % | Pre-launch check, step 7; EW2 |
| pass | PEP | 105 single faults on the kill board and its wires: thrust still stops, by handheld and by red button | 0 unsafe | <= 0 unsafe | 0 % | E5 and the pre-launch check |
| pass | PEP | Electronics case under the hatch: 30 min in the sun, race, 15 min closed | 43.1429 C | <= 60 C | 28 % | EB6 and EW2 |
| pass | PEP | kill link 915 MHz: worst margin out to 500 m | 22.2054 dB | >= 10 dB | 122 % | E8: range walk |
| pass | PEP | RC 2.4 GHz, 50 Hz: worst margin out to 500 m | 13.7724 dB | >= 10 dB | 38 % | EW1: link statistics at twice the range |
| pass | RoboBoat | Wiring list passes all 9 electrical rules | 0 failures | <= 0.001 failures | 100 % | Continuity check of every wire against harness.csv |
| pass | RoboBoat | No copper path reaches a propulsion or payload load without passing the contactor | 0 paths | <= 0.001 paths | 100 % | E1: red button, then measure 0 V at every controller |
| pass | RoboBoat | Hottest wire at full continuous power (P4, 50 C air) | 70.1 C | <= 105 C | 33 % | EB2: thermocouple on the main lead during the endurance run |
| pass | RoboBoat | Wire voltage drop, pack to controller, at peak current | 2.2857 % | <= 3 % | 24 % | EB2: measure at the controller input |
| pass | RoboBoat | Every fused wire outlives its fuse at every fault current (worst: L1, 33 A) | 12.0372 x | >= 1 x | 1104 % | EB7: overload one 20 A link on sacrificial wire |
| pass | RoboBoat | Pack fuse can break a dead short at one pack fuse outlet | 2452.55 A | <= 9222.22 A | 73 % | EB1: measure pack resistance on arrival |
| pass | RoboBoat | Branch fuse (gPV 20 A) can break a dead short at a 20 A holder outlet | 1740.03 A | <= 10000 A | 83 % | EB1; EB7 with the real packs behind their pack fuses |
| pass | RoboBoat | Precharge passes the firmware threshold with an empty pack and 4 W idle load | 11.4569 V | >= 10 V | 15 % | E7: scope on the load side |
| pass | RoboBoat | Inrush when the contactor closes | 63.6637 A | <= 200 A | 68 % | E7: current probe or shunt |
| pass | RoboBoat | Arc time when the contactor opens at peak current | 0.002 ms | <= 1 ms | 100 % | E2: inspect contacts after 20 stops |
| pass | RoboBoat | Bus stays under the controller limit if braking is left on and the contactor opens (11 J) | 22.0577 V | <= 25.2 V | 12 % | EB4: spin down with the bus on a scope; settings read back before every event |
| pass | RoboBoat | Surge clamp survives that energy | 10.41 J | <= 34.0423 J | 69 % | EB4 |
| pass | RoboBoat | Computer supply input while a thruster lead is shorted or all thrusters start | 11.1181 V | >= 9 V | 24 % | EB3: short one branch through its fuse with the computer logging |
| pass | RoboBoat | Kill board supply in the same event | 12.0457 V | >= 8 V | 51 % | EB3 |
| pass | RoboBoat | 5 V at the computer after a 0.8 to 5 A step | 4.9797 V | >= 4.75 V | 5 % | EB3: scope at the computer with stress-ng; add 1000 uF if under 4.9 V |
| pass | RoboBoat | Plug-in current pulse through the 5 A fuse (kill board, 1000 uF), share of its melting I2t | 5.7646 % | <= 22 % | 74 % | E4 |
| pass | RoboBoat | Plug-in current pulse through the 15 A fuse (computer hold-up, 4700 uF), share of its melting I2t | 10.1538 % | <= 22 % | 54 % | E4 |
| pass | RoboBoat | Hot contactor still pulls in at the lowest supply voltage | 1.1221 x | >= 1 x | 12 % | E2 with a warm coil and 14.0 V |
| pass | RoboBoat | Ground shift between kill board and controller at peak current | 0.2709 V | <= 0.8 V | 66 % | EB3: scope across the two grounds |
| pass | RoboBoat | Red button on the boat: thrust off | 0.08 s | <= 1 s | 92 % | E1 |
| pass | RoboBoat | STOP on the handheld: thrust off | 0.1511 s | <= 1 s | 85 % | E2 |
| pass | RoboBoat | Handheld dead or out of range: thrust off | 0.8601 s | <= 1 s | 14 % | E3 |
| pass | RoboBoat | Receiver program hangs: thrust off | 0.1101 s | <= 1 s | 89 % | E4 |
| pass | RoboBoat | STOP with a welded contactor: thrust off | 0.361 s | <= 1 s | 64 % | E9: pull the coil plug high, press STOP, wheels free |
| pass | RoboBoat | 105 single faults on the kill board and its wires: thrust still stops, by handheld and by red button | 0 unsafe | <= 0 unsafe | 0 % | E5 and the pre-launch check |
| pass | RoboBoat | Computer case, white, 2 years old: inside air in full sun at 30 C, highest load | 53.8766 C | <= 60 C | 10 % | EB6: closed case in the sun for 2 h with loggers |
| pass | RoboBoat | Battery box, white, 2 years old: inside air in full sun at 30 C, highest load | 54.315 C | <= 60 C | 9 % | EB6: closed case in the sun for 2 h with loggers |
| pass | RoboBoat | Raspberry Pi processor, white case, vision load (6 W) | 69.8102 C | <= 80 C | 13 % | EB6 with the vision program running |
| pass | RoboBoat | kill link 915 MHz: worst margin out to 150 m | 42.9024 dB | >= 10 dB | 329 % | E8: range walk |
| pass | RoboBoat | RC 2.4 GHz, 50 Hz: worst margin out to 150 m | 34.6079 dB | >= 10 dB | 246 % | EW1: link statistics at twice the range |
| pass | RoboBoat | WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 150 m | 17.3788 dB | >= 10 dB | 74 % | EW1: link statistics at twice the range |

Not built, checked to show why:

| | Boat | Claim | Value | Criterion |
|---|---|---|---|---|
| fails | PEP | Bare board under a water film: leakage at which it can switch on or fail to stop | 300000 ohm | <= 1e4 ohm (assumed tap-water film) |
| fails | RoboBoat | Bare board under a water film: leakage at which it can switch on or fail to stop | 300000 ohm | <= 1e4 ohm (assumed tap-water film) |
| fails | RoboBoat | Computer case, black case: inside air in full sun at 30 C, highest load | 67.4242 C | <= 60 C |
| fails | RoboBoat | Battery box, black case: inside air in full sun at 30 C, highest load | 67.2628 C | <= 60 C |

## Benchmarks

| Case | Reference | Computed | Expected | Error | |
|---|---|---|---|---|---|
| RC charge through 33 ohm into 2.2 mF, voltage at t = RC | V (1 - 1/e) | 31.8589 | 31.8589 | 0.0 % | ok |
| Coil decay against a 24.7 V clamp, time to 0.1 A | L/R ln((I0 + V/R)/(I + V/R)) | 0.00771 | 0.00771 | -0.0 % | ok |
| Uncontrolled inrush into 2.2 mF through 3 uH, 30 mohm: peak | series RLC, V/(wd L) exp(-a t) sin(wd t) | 811.199 | 811.191 | 0.0 % | ok |
| Dead short with an I2t fuse, clearing time | closed-form RL integral against ngspice | 2.31838 | 2.31838 | -0.0 % | ok |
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
| Wiring rule check finds seeded mistakes | 7 kinds planted in the RoboBoat list, 3 joined supplies in the PEP list | 10 | 10 | 0.0 % | ok |
| Optocoupler model, fall time into 100 ohm at 2 mA | EL817 data sheet, 3 us typical, 18 us at most | 4.25 | 3 | 41.67 % | ok |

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
- PEP insulation: the coil-to-contact value of the contactor (100 Mohm) is from its smaller sister, the RXC15; the RXC20 sheet was not found. So is the 16 V coil limit.
- PEP 12 V battery resistance (40 to 100 mohm) is assumed; the maker gives none. Its protection switches off after 2 s above 24 A and needs the charger to wake up.
- Rudder load for the servo power scales the stalled load of the structure track with angle and speed. The servo motor inertia is left out, so 5 W is budgeted against 1 W calculated.
- The servo-loss runs reduce the speed set point to 6 m/s half a second after the loss. An open contactor slows the boat faster.

## Sources

- Fuses: [class T, Bussmann JJN 1025](https://cdn.eicom.ru/media/PDF/593846.pdf), [MRBF](https://www.delcity.net/documents/navico-group/delcity/documents/technical-documents/engineering-drawings/MRBF-XXX-SALES.pdf), [blade, Littelfuse 257](https://www.farnell.com/datasheets/237771.pdf), [gPV, Littelfuse 828](https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/cartridge-fuses/10x38mm-fuses/828/0828010-p) (5, 15 and 20 A values from the [June 2025 sheet](https://www.mouser.com/catalog/specsheets/Littelfuse_6-18-2025_Fuse_828.pdf) as quoted by a search engine; the file itself could not be opened)
- Contactor model: [Albright SW80P data sheet](https://cdn.shopify.com/s/files/1/0612/8493/files/SW80P-Data-Sheet.pdf). Contactor: [Rincon RXC20](https://www.digikey.com/en/products/detail/rincon-power/RXC20P1AX/25675477)
- Computer cooling: [Raspberry Pi](https://www.raspberrypi.com/news/heating-and-cooling-raspberry-pi-5/). Router: [GL-SFT1200, 0 to 40 C](https://docs.gl-inet.com/router/jp/3/specification/gl-sft1200/)
- Radio: [ELRS sensitivity](https://www.expresslrs.org/info/signal-health/), [EAP225-Outdoor](https://www.omadanetworks.com/us/business-networking/omada-wifi-outdoor/eap225-outdoor/), [47 CFR 15.247](https://www.ecfr.gov/current/title-47/section-15.247)
- PEP 12 V side: [battery manual, Bioenno BLF-1206A](https://cdn.shopify.com/s/files/1/0219/0154/files/BLF-1206A_User_Manual_rev_04_23_2019.pdf), [servo supply, Hobbywing UBEC 10A](https://www.hobbywingdirect.com/collections/vendors/products/ubec-10a), [servo, DFRobot SER0062](https://www.dfrobot.com/product-2572.html)
- PEP insulation: [optocoupler EL817](https://www.lcsc.com/product-detail/C181889.html), [ISO1540](https://www.ti.com/product/ISO1540), [INA228](https://www.ti.com/product/INA228); rule text: [PEP questions and answers](https://www.navalengineers.org/Education/Promoting-Electric-Propulsion-PEP)
- Wire: NEC table 310.17; IEC 60364-5-54 annex A
