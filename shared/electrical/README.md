# Electrical system

Everything is generated from four data files: `kill_board.yaml` here, `netlist.yaml` in `pep/electrical/` and `roboboat/electrical/`, and `pep/electrical/isolator.yaml`. Edit those, then run

    nice -n 5 python shared/electrical/build.py                       # drawings, tables, rule checks; about a minute
    nice -n 5 python engineering/validation/electrical/run.py         # simulations and report

The build stops with an error if a wire is missing, a fuse is too large for its wire, a part is below its voltage, the board tracks do not match the circuit, or anything joins PEP's two supplies.

| To build from | |
|---|---|
| `*/electrical/out/schematic.pdf` | three sheets per boat |
| `*/electrical/out/harness.csv` | every wire: from, to, gauge, length, colour, ends, fuse, in-line parts, voltage drop, temperature |
| `*/electrical/out/pinouts.csv` | every connector, pin by pin |
| `*/electrical/out/packaging.pdf` | where each part sits in the cases; positions are in `packaging.yaml` |
| `*/electrical/out/power_budget.csv` | loads, energy, what stays on after a stop |
| `shared/electrical/out/kill_board_schematic.pdf`, `kill_board_layout.pdf` | the board, for 100 x 160 mm perfboard |
| `pep/electrical/out/isolator_schematic.pdf` | the PEP isolator board, five optocouplers on 70 x 50 mm perfboard. Keep a 6 mm strip without copper under the row of optocouplers |
| `bom_delta.yaml` | what the bill of materials still needs |

## How a stop works

Two independent channels, on both boats:

1. **Contactor.** Its coil current passes through the red button and two transistors in series. The transistors stay on only while the radio receiver's program keeps sending a square wave.
2. **Throttle gate.** The motor signals pass through a chip that is enabled by the receiver and by the second contact of the red button. If the contactor is welded, the motors still stop.

Computer, autopilot and radio are fed from ahead of the contactor and stay on. Nothing restarts by itself after the red button, STOP or a lost radio link: a person has to hold the reset button on the boat.
On PEP the autopilot also has to send permission pulses. After a reset the receiver waits for the first permission (red lamp blinks, handheld shows `WAIT PILOT`) and closes when it comes. From then on any loss of permission opens the contactor **and it stays open, also when the permission returns**, until a person holds the reset button on the boat again.
The pulses only get through while the main battery and the rudder servo supply are both there: with the main disconnect off, or the servo supply dead, the contactor opens in about 0.3 s and stays open.
The panel lamps and the green light on the handheld show what the receiver commands, not what the contactor does. A welded contactor also shows a red lamp. Listen for the clack or measure.

## PEP has two supplies that never touch

The rules want judges to see that the 12 V system is not connected to the main battery. The main packs feed the contactor, the motor controller and the battery monitor. A separate 12 V 6 Ah LiFePO4 battery with its own switch on deck feeds everything else, the contactor coil included.
Four parts sit across the gap, each with insulation inside: contactor, precharge relay, isolator board, I2C isolator.

**Meter check, before every event and for the judges**

1. Unplug the main packs and the 12 V battery. Main disconnect ON, 12 V switch ON.
2. Ohms, highest range, between the black boat-side contacts of the two battery plugs: overload, or over 1 megohm.
3. The same between the two red contacts, and red to black both ways.

Never plug a laptop into the motor controller and the autopilot at the same time: the USB cables join the two supplies. The same holds for an oscilloscope clip on one side and a laptop or a grounded bench supply on the other.

## Pack plugs: which one first

The pack side always gets the plug half whose contacts sit in holes. Keep a cap or tape on every plug that is not connected. STOP pressed and red button in before any plug moves.

- **PEP, packs in series. In: disconnect OFF, upper pack, then lower pack. Out: disconnect OFF, lower pack, then upper pack.** With only the upper pack in and the disconnect OFF, the open plug of the lower pack is dead. The other way round, one contact of the open upper plug carries 25 V against every minus wire of the 50 V side, with only the 80 A fuse behind it.
- **RoboBoat, packs in parallel.** As soon as one pack is in, both contacts of the other pack's plug are live: up to 16.8 V behind the 40 A fuses. Leave its cap on until that pack goes in, and put the cap back as soon as it is out. Join the packs only within 0.05 V of each other.
- After a stop the controllers' capacitors still hold voltage. Wait 30 s, then measure under 5 V at the controller before you touch it or the motor leads.

## Batteries, fuses, wire

The precharge relay fills the controller capacitors through a resistor before the contactor closes: 33 ohm on PEP, 6.8 ohm on RoboBoat.

| | PEP | RoboBoat |
|---|---|---|
| Battery | 2 x 6S 8 Ah in series, 50.4 V. Two sets, one per run: no charging on site | 2 x 4S 10 Ah in parallel, 16.8 V |
| 12 V supply | own LiFePO4 battery, 6 Ah. Good for both runs, charge at night with its own 14.6 V charger | from the main packs |
| Main fuse | class T 80 A between the packs | MRBF 40 A on each pack |
| Disconnect | rotary switch on deck, and a 12 V switch next to it | pull both pack plugs |
| Branch fuses | gPV 10 A for precharge and battery monitor. 12 V side: blade 15 A at its battery, then 3 A kill board, 3 A autopilot, 7.5 A servo, 5 A pump | gPV 20 A per thruster, 15 A computers, 10 A pump and servos, 5 A kill board |
| Main wire | 8 AWG | 8 AWG, thrusters 12 AWG |

## Settings the design relies on

- **PEP motor controller:** battery regeneration 0 A, motor brake current 0 A, PPM timeout 250 ms with 0 A timeout brake, battery limit 80 A. With braking left on, an opening contactor destroys the controller. Read these back before every event **and after every motor detection**: the setup wizards can write their own limits over ours.
- **PEP motor controller, continued:** use its own motor and transistor temperature limits; there is no data link to the autopilot any more. Run its throttle calibration through the isolator board, which makes pulses up to 0.02 ms longer.
- **PEP autopilot:** `BATT_CAPACITY` 8000, INA228 battery monitor, permission output on S9. The board's own voltage input (`BATT2`, pin 10) reads the 12 V battery. The autopilot refuses to arm under 12.8 V (`BATT2_ARM_VOLT`) and only warns under 12.4 V for 10 s (`BATT2_LOW_VOLT`); it does not stop the boat for it. It also refuses to arm with the main packs under 48.0 V (`BATT_ARM_VOLT`). Bench supplies in place of the batteries: 13.2 V and 49 V, not 12 and 48. Serial port 2 is free.
- **PEP servo supply:** jumper on 8.4 V, measured before the servo is connected. At 6.0 V the boat will not arm.
- **RoboBoat thruster controllers:** brake on stop off.
- **5 V supplies:** the small converter on the kill board to 5.0 V, before the radio board goes into its sockets. RoboBoat's supplies for computer, router and servos to 5.2 V, before anything is connected.

## The stop handheld

One per boat, the same build for both. Only the firmware differs. It sends "run" ten times a second; the boat stops when that ends. A broken wire, a dead cell or a crash in the handheld therefore stops the boat. Pin numbers: `firmware/README.md`.

**2 people, 4 h** and one of them has soldered before.

| Part (one handheld) | In the parts list |
|---|---|
| Radio board, Heltec WiFi LoRa 32 V3. A pack of two is one boat: one in the handheld, one on the kill board | `estop_heltec_v3_2pk` |
| Box 190 x 110 x 60, cell 2500 mAh with protection (Adafruit 328), battery pigtail 1.25 mm (4922), buzzer (1536), slide switch (805) | `e_handheld` |
| Green and red LED, transistor PN2222, resistors 2 x 330 ohm, 2 x 1 kohm, 1 x 10 kohm | `e_handheld_small` |
| Red mushroom button, latching, two normally closed contacts | `estop_button_2nc`, 2-pack |
| 915 MHz antenna with u.FL to SMA pigtail | `rm_antenna_915`, 4-pack |

| From | Through | To |
|---|---|---|
| GPIO 4 | 1 kohm, then both contacts of the STOP button in series | GPIO 5 |
| GPIO 5 | 10 kohm | GND |
| GPIO 38 | 330 ohm, green LED (long leg to the resistor) | GND |
| GPIO 39 | 330 ohm, red LED | GND |
| GPIO 42 | 1 kohm | base of the PN2222; emitter to GND |
| 3V3 | buzzer, plus side to 3V3 | collector of the PN2222 |
| Cell plus | slide switch | plus of the battery pigtail; cell minus straight to its minus |

1. **Antenna first.** Screw it on before the board ever gets power. Transmitting without one can destroy the radio.
2. Flash it over USB, cell not connected: `pio run -e tx_pep -t upload` or `tx_roboboat`, after `tools/pair.py` (`firmware/README.md`). The display shows the name of the boat. Label board and box with that name.
3. Meter on beep at the STOP button: closed when it is out, open when it is pressed, on both contacts. Look up which leg of the transistor is which: it differs between makers.
4. Solder the wires, sleeve every joint. Pull each one.
5. **Cell last.** Its plug does not fit the board. Cut its leads **one at a time** and cover the first end before you cut the second: a shorted cell burns. Solder pigtail and switch, switch OFF. Then compare the polarity at the pigtail, by meter, with the plus mark at the socket of the board. The socket has no standard: wrong way round kills the board.
6. Holes in the box: button in the middle of the lid, antenna upright in the short side at the top, both LEDs where the thumb does not cover them, display behind a clear window. Cell and board fixed with foam tape, no loose metal. A lanyard on the box: it goes in the chase boat.
7. Charge it over USB with the slide switch ON, not alone and not overnight. A full cell lasts a day and more.

**First test, on the table. No boat needed for 1 to 3.** Every line first shows the "on" state, then the stop.

| | Do | See |
|---|---|---|
| 1 | Switch on with STOP pressed. Pull STOP out. Press it again | `STOP`, then `NO BOAT`, then `STOP`. Red LED blinks. Stays on `STOP`: button or its wires are wrong |
| 2 | STOP out, `NO BOAT` on the display. Take one wire off the button. Put it back. Touch GPIO 5 to 3V3, then to GND | `NO BOAT` changes to `STOP` each time and comes back |
| 3 | Bench supply instead of the cell, 3.8 V, limit 0.5 A, no USB. Down to 3.5 V, then 3.3 V, then back to 3.8 V | chirps every 2 s, then `BATTERY LOW` after 2 s. It stays there until you switch it off and on |
| 4 | Kill board on its 12 V bench supply, red button out, STOP out | `PRESS RESET`, red LED steady. The other boat's handheld still shows `NO BOAT` |
| 5 | Hold reset on the boat until the red lamp blinks | PEP: `WAIT PILOT`. RoboBoat: `PRECHARGE` for a second, then `PRESS RESET` again, because there is no pack. That is the proof that it can arm |
| 6 | PEP, at `WAIT PILOT`: press STOP. Pull it out. Reset again, then slide switch off | red lamp goes from blinking to steady, at once with STOP, after about 0.8 s with the switch. `PRESS RESET` after STOP is pulled out, with the reason `STOP` below it |

Then the tests with the contactor closing and opening: T-02, T-03 and T-04 in the [test plan](../../docs/05-test-plan.md). For "handheld battery out" use the slide switch: the tiny battery plug does not survive 20 pulls.
A second handheld for the same boat stays switched off: in STOP it stops the boat, in RUN the two disturb each other.

## Building notes

- Coat the finished kill board on both sides, three coats, connectors masked. A water film on a bare board can switch it on, and a heavy one also disables STOP on the handheld; only the red button then works.
- RoboBoat: 10 ohm 0.5 W resistors go in the signal ground at each motor controller. If a controller's power negative comes off, the resistor opens instead of the thin signal wire burning. PEP needs none: its isolator board leaves no such path.
- Twist each plus and minus pair, above all the two leads to PEP's deck switch: apart by 30 mm they turn the compass several degrees.
- PEP: two shorts no fuse can see are the two leads of one pack touching each other: P1 to P6 at the lower pack, P2 to P3 at the upper one (both red). Sleeve each of the four on its own.
- PEP: two different minus sides, both black. The harness list marks the eight minus wires of the 50 V side: yellow tape on both ends. A yellow-marked wire never goes to the 12 V minus bar.
- PEP's contactor is polarised: battery on A1.
- Kill board: R3 is 47 kohm on the PEP board and 470 kohm on the RoboBoat board, R5 is a wire link on PEP and 22 ohm 3 W on RoboBoat. Mark the boards.
- PEP servo lead: 16 AWG pair with an XT30 plug and a separate signal wire. The pins of a servo plug carry about 5 A, the stalled servo takes 7.
- PEP 12 V battery: foam and a strap in the front part of the case. It is not waterproof by itself. Its plugs carry the full battery voltage: tape them when unplugged.
- Fuse holders with 10x38 links are isolators, not switches. Pull them only with the packs unplugged.
- Both RoboBoat cases must be white or shaded. Black ones pass 60 C inside.
- First power-up: bench supply with a 1 A limit, no packs, propellers off. PEP needs two supplies that are not joined, neither of them tied to earth: first the 12 V side alone at 13.2 V, then the 50 V side at 49 V.

## Before every launch

**See it switch on before you believe that it switches off.** A dead board passes every stop test. So each test starts with power on: contactor closed with a clack, lamp amber, voltage at the controller. If it does not close, the test has not failed and has not passed: find out why.
Closing it, on PEP: reset held until the red lamp blinks, everybody steps back, then arm the autopilot from the radio control. After every stop the autopilot disarms itself too, so do both again.

1. Propellers clear, red button pulled out, handheld on. PEP: 12 V switch ON. Plug in the packs, PEP: then disconnect ON. **The contactor must not click.** Then arm once and see it close.
2. Arm. Red button: thrust stops, contactor drops. Pull it out: nothing may restart.
3. Arm. STOP on the handheld: the same.
4. Arm. Hold TEST A, then arm again and hold TEST B: each alone must drop the contactor.
5. With the contactor open, the lamp must be red and the receiver must not show WELDED after 10 s.
6. PEP: arm in MANUAL, switch to HOLD, unplug the GNSS: the contactor drops within a second. Plug it in again: it stays open. Use HOLD, not GUIDED or AUTO: the supervisor watches navigation in all three, but in HOLD the motor stands still. The shaft bushes must not run dry.
7. PEP, throttle at zero: arm, turn the main disconnect off: the contactor drops at once. Turn it on again: it stays open. Reset, arm, pull the servo fuse F5: it drops at once. Put the fuse back: it stays open.
8. PEP: arm, disarm from the radio control: the contactor drops. Arm again without touching reset: it stays open.
9. Signal test, once a day: meter on dc volts at the throttle output J6, terminal 1 against terminal 5 (RoboBoat: also 2, 3 and 4 against 5). Armed, throttle at zero: 0.3 to 0.5 V. Red button in: 0 V. Armed again, then STOP: 0 V.

TEST A and TEST B are on the board inside the case, next to bare terminals with battery voltage (50 V on PEP). Press them with a plastic or wooden stick, one hand only.

## Bench tests

E1 to E8 are in `firmware/README.md`. In addition, none of them done yet. Each one starts with the contactor closed, or ends by closing it once:

| | Test | Pass |
|---|---|---|
| E9 | Pull the coil plug off after closing the contactor by hand with a 12 V supply (a welded contactor), then press STOP | motors stop within 0.5 s |
| E10 | PEP: halt the autopilot in the debugger while armed in HOLD (the motor stands still) | contactor drops, expected 0.6 s, and stays open when the program runs on |
| E11 | Mist the coated kill board with salt water, power on, everything released | contactor and precharge relay stay off for 10 minutes, and each gate stays under 0.5 V (meter across TEST A, then across TEST B). Rinsed and dried, it still arms and still stops |
| EB1 | Pack resistance on arrival: voltage at 5 A and 40 A | note it; under 0.8 mohm per cell means redo the short-circuit check |
| EB2 | Six minutes at race power on the stand, thermocouples on the main lead and fuse | lead under 90 C, drop to the controller under 1.3 V (PEP) |
| EB3 | RoboBoat: full reverse on all thrusters at 30 % charge, scope on the 5 V rail and both grounds | computer rail over 4.9 V, ground shift under 0.8 V |
| EB4 | Spin PEP's motor up without propeller, press STOP, scope on the switched bus | never over 55.5 V |
| EB5 | Precharge with the real controller: bus voltage just before closing | over 36 V at 42 V (the receiver refuses under 34 V) |
| EB6 | Closed white case in full sun for two hours with everything running | air under 60 C, processor under 80 C |
| EB8 | PEP: meter check between the two supplies, boat dry and after a wet run. Battery monitor supply | over 1 megohm; 5.0 to 5.2 V at the monitor; compass and monitor both found by the autopilot |
| EB9 | PEP: 12 V battery alone for two hours, then hold the rudder by hand at full command with the pump running | over 12.8 V at rest after two hours; under 12 A; autopilot log shows no reset |
| EB7 | Overload a 20 A link with 40 A through 0.5 m of 12 AWG | link opens, wire under 105 C |
| EW1 | Compass-motor calibration on the water | under 5 degrees at full current |
| EW2 | Log the case temperature on the first race-length run | under 60 C |
