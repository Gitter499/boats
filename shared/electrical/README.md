# Electrical system

Everything is generated from three data files: `kill_board.yaml` here, and `netlist.yaml` in `pep/electrical/` and `roboboat/electrical/`. Edit those, then run

    nice -n 5 python shared/electrical/build.py                       # drawings, tables, rule checks; about a minute
    nice -n 5 python engineering/validation/electrical/run.py         # simulations and report

The build stops with an error if a wire is missing, a fuse is too large for its wire, a part is below its voltage, or the board tracks do not match the circuit.

| To build from | |
|---|---|
| `*/electrical/out/schematic.pdf` | three sheets per boat |
| `*/electrical/out/harness.csv` | every wire: from, to, gauge, length, colour, ends, fuse, in-line parts, voltage drop, temperature |
| `*/electrical/out/pinouts.csv` | every connector, pin by pin |
| `*/electrical/out/packaging.pdf` | where each part sits in the cases; positions are in `packaging.yaml` |
| `*/electrical/out/power_budget.csv` | loads, energy, what stays on after a stop |
| `shared/electrical/out/kill_board_schematic.pdf`, `kill_board_layout.pdf` | the board, for 100 x 160 mm perfboard |
| `bom_delta.yaml` | what the bill of materials still needs |

## How a stop works

Two independent channels, on both boats:

1. **Contactor.** Its coil current passes through the red button and two transistors in series. The transistors stay on only while the radio receiver's program keeps sending a square wave.
2. **Throttle gate.** The motor signals pass through a chip that is enabled by the receiver and by the second contact of the red button. If the contactor is welded, the motors still stop.

Computer, autopilot and radio are fed from ahead of the contactor and stay on. Nothing restarts by itself after the red button, STOP or a lost radio link: a person has to hold the reset button on the boat.
On PEP the autopilot also has to send permission pulses. When permission comes back, the contactor closes again.

The precharge relay fills the controller capacitors through a resistor before the contactor closes: 33 ohm on PEP, 6.8 ohm on RoboBoat.

| | PEP | RoboBoat |
|---|---|---|
| Battery | 2 x 6S 8 Ah in series, 50.4 V | 2 x 4S 10 Ah in parallel, 16.8 V |
| Main fuse | class T 80 A between the packs | MRBF 40 A on each pack |
| Disconnect | rotary switch on deck | pull both pack plugs |
| Branch fuses | gPV 10 A to the 12 V converter, blade fuses after it | gPV 20 A per thruster, 15 A computers, 10 A pump and servos, 5 A kill board |
| Main wire | 8 AWG | 8 AWG, thrusters 12 AWG |

## Settings the design relies on

- **PEP motor controller:** battery regeneration 0 A, motor brake current 0 A, PPM timeout 250 ms with 0 A timeout brake, battery limit 80 A. With braking left on, an opening contactor destroys the controller. Read these back before every event.
- **PEP autopilot:** `BATT_CAPACITY` 8000, INA228 battery monitor, permission output on S9.
- **RoboBoat thruster controllers:** brake on stop off.
- **5 V supplies:** set to 5.2 V with a meter before anything is connected.

## Building notes

- Coat the finished kill board on both sides, three coats, connectors masked. A water film on a bare board can switch it on, and a heavy one also disables STOP on the handheld; only the red button then works.
- 10 ohm 0.5 W resistors go in the signal ground at each motor controller. If a controller's power negative comes off, the resistor opens instead of the thin signal wire burning.
- Twist each plus and minus pair, above all the two leads to PEP's deck switch: apart by 30 mm they turn the compass several degrees.
- PEP's contactor is polarised: battery on A1.
- Fuse holders with 10x38 links are isolators, not switches. Pull them only with the packs unplugged.
- Both RoboBoat cases must be white or shaded. Black ones pass 60 C inside.
- First power-up: bench supply with a 1 A limit, no packs, propellers off.

## Before every launch

1. Propellers clear, red button pulled out, handheld on. Plug in the packs. **The contactor must not click.**
2. Arm. Red button: thrust stops, contactor drops. Pull it out: nothing may restart.
3. Arm. STOP on the handheld: the same.
4. Arm. Hold TEST A, then arm again and hold TEST B: each alone must drop the contactor.
5. With the contactor open, the lamp must be red and the receiver must not show WELDED after 10 s.
6. PEP: arm, unplug the GNSS in AUTO on the stand: the contactor drops within a second.
7. Signal test, once a day: meter on the throttle output (J6). No pulses while the red button is in, and none while STOP is pressed.

## Bench tests

E1 to E8 are in `firmware/README.md`. In addition, none of them done yet:

| | Test | Pass |
|---|---|---|
| E9 | Pull the coil plug off after closing the contactor by hand with a 12 V supply (a welded contactor), then press STOP | motors stop within 0.5 s |
| E10 | PEP: halt the autopilot in the debugger while armed in AUTO | contactor drops. Expected 2.3 s |
| E11 | Mist the coated kill board with salt water, power on, everything released | contactor and precharge relay stay off for 10 minutes |
| EB1 | Pack resistance on arrival: voltage at 5 A and 40 A | note it; under 0.8 mohm per cell means redo the short-circuit check |
| EB2 | Six minutes at race power on the stand, thermocouples on the main lead and fuse | lead under 90 C, drop to the controller under 1.3 V (PEP) |
| EB3 | RoboBoat: full reverse on all thrusters at 30 % charge, scope on the 5 V rail and both grounds | computer rail over 4.9 V, ground shift under 0.8 V |
| EB4 | Spin PEP's motor up without propeller, press STOP, scope on the switched bus | never over 55.5 V |
| EB5 | Precharge with the real controller: bus voltage just before closing | over 36 V at 42 V (the receiver refuses under 34 V) |
| EB6 | Closed white case in full sun for two hours with everything running | air under 60 C, processor under 80 C |
| EB7 | Overload a 20 A link with 40 A through 0.5 m of 12 AWG | link opens, wire under 105 C |
| EW1 | Compass-motor calibration on the water | under 5 degrees at full current |
| EW2 | Log the case temperature on the first race-length run | under 60 C |
