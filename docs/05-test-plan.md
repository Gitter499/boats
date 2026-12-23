# Test plan

Every number in this repository about how the boats behave is **simulated or calculated**. No boat exists yet and no test has been run.
Each test below turns one group of claims into measurements. If a test fails, the claim is wrong, not the test.

## How to use it

- Each test has an ID (T-xx). Reports quote it, for example `[MEASURE: bollard pull, test T-31]`.
- Record sheets are in `docs/test-records/`, one CSV per test. Copy the file, add the date to its name, fill it in during the test. Never edit it afterwards.
- "Simulated" is what the model says. "Pass" is the line that decides. Pass lines come from the rules, `design.yaml`, a `results.json` file or a safety limit.
  Lines marked **(set here)** are our own choice and need the team's agreement.
- Bench tests run with **propellers off** unless the test needs them. Two people minimum. One holds the stop and does nothing else.
- Order matters: stop tests, then floating tests, then thrust, then speed, then autonomy.
- "Closes" gives the check or requirement ID. E, EB and EW tests are written out in `firmware/README.md` and `shared/electrical/README.md`. B and W codes appear in
  `engineering/validation/propulsion/results.json`. F codes are in `engineering/validation/flooding/report.md`. R and P are in `docs/01-requirements.md`.

**A** = Allegheny (RoboBoat). **M** = Monongahela (PEP). Dates follow `docs/04-schedule.md` and move with it.

## 1. Bench: stop systems

These come first. No boat goes near water, and no propeller is fitted, until T-01 to T-06 pass.

| ID | Boat | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|---|
| T-01 | A, M | Wiring is as drawn; first power-up is safe | Check every wire against `harness.csv`. Then bench supply with a 1 A limit, no packs. Press the red button and measure at each motor controller | Multimeter, bench supply | Every wire right. 5.2 V supplies set. **0 V at every controller** with the button in | 0 paths past the contactor | E1; R5, P2, P3 | A 20 Jan, M 1 Mar |
| T-02 | A, M | STOP and red button cut power | Dry, thrusters or motor turning slowly, no propeller. Press STOP 20 times, red button 20 times. Film contactor lamp and handheld at 240 frames/s | Phone at 240 fps or scope | Each STOP under **0.3 s**. Each red button under **0.3 s** (set here). Nothing restarts when released | STOP 0.14 s (M), 0.15 s (A); button 0.07 and 0.08 s | E1, E2; R5, R6, R7 | A 20 Jan and 27 Jan, M 2 Mar |
| T-03 | A, M | Dead handheld stops the boat | Pull the handheld battery 20 times. Then feed it from a bench supply and turn the voltage down | Same, bench supply | 20 of 20 between **0.7 and 1.0 s** (rule: under 2 s). Will not arm under 3.6 V; trips under 3.4 V | 0.85 s (M), 0.86 s (A) | E3, E6; R6 | same |
| T-04 | A, M | Kill link range | Boat afloat or on a wet shore at deck height. Walk away until it trips. Repeat with bodies in the way | GNSS phone, signal reading on the handheld | Trips beyond **1 km**, or twice the course length (M: 805 m) | 22.2 dB margin at 500 m (M), 42.9 dB at 150 m (A) | E8 | A 30 Jan, M 7 Mar |
| T-05 | A, M | No single failure defeats a stop | Hold receiver in reset. TEST A, then TEST B. Plug in 20 times with all released. Hold the contactor closed by hand supply (welded), press STOP | Scope on gate and coil | Each test alone opens. **Never clicks at plug-in.** Welded case: motors stop within **0.5 s** | Welded 0.39 s (M), 0.36 s (A). 105 injected faults per boat, 0 unsafe | E4, E5, E9 | A 21 Jan, M 2 Mar |
| T-06 | M | Kill on lost or bad navigation; hung autopilot | Armed in AUTO on the stand, propeller off. Unplug GNSS 10 times. Use the RC "deny GPS" switch 5 times. Halt the autopilot in the debugger 5 times | Autopilot log, video | GNSS loss under **1.5 s** (set here; the rule gives no number). Halt under **1.0 s** | GNSS 1.15-1.31 s (`software/pep/results/faults.json`), 0.94 s in the electrical report; halt 0.57 s | E10; P9 (rule 18) | 3 Mar |

The two reports disagree on navigation loss because the race simulation includes the time the GNSS receiver takes to report the loss.
`shared/electrical/README.md` test E10 still says "Expected 2.3 s"; that was before the pulse check was added (`docs/03-design-log.md`, iteration 5).

## 2. Bench: power, heat and strength

| ID | Boat | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|---|
| T-07 | M | Legal voltage | Charge fully, rest 10 min. Measure pack, bus, every converter output | Multimeter, checked against a second one | **55.5 V or less everywhere** | 50.4 V | P1 (rule 10) | 8 Feb |
| T-08 | M | Voltage when power is cut | Propeller off, full pack, settings read back first. Throttle chop, then STOP, at three speeds | Scope on the switched bus | Never over **55.5 V** | 50.4 V with braking off. **76.8 V if braking is left on** | EB4, B2 | 9 Feb |
| T-09 | A, M | Precharge and discharge | Scope the load side while arming; time the fall after STOP | Scope | Over 90 % of pack before closing. 10 s after a kill under 5 V (A) or 12 V (M). M: over 36 V at 42 V | 36.7 V (M), 11.5 V (A), empty pack | E7, EB5 | A 21 Jan, M 9 Feb |
| T-10 | A, M | A wet board stays safe | Mist the **coated** board with salt water, everything released, 10 min. Then try STOP | Spray bottle, meter | Contactor and precharge stay off. STOP still works | A **bare** board fails | E11 | A 21 Jan, M 10 Feb |
| T-11 | A | Thruster current and supply dip | Test tank. One thruster at full signal, full pack. Then all four full reverse at 30 % charge | Clamp meter, scope on 5 V and both grounds | Under **31.5 A** per controller (70 % of 45 A). 5 V rail over **4.9 V**. Ground shift under **0.8 V** | 11.8 A; 5.01 V; 0.24 V | EB3, B6 | 26 Jan |
| T-12 | M | Heat at race power | Boat tethered in a tank or on a load stand, cooling water on. Six minutes at 48 A battery current, then ten minutes standing | Thermocouples on winding, controller, main lead, fuse; logs | Winding **100 C** or less, controller 65, cells 55, case air 60, main lead 90. Voltage drop to controller under 1.3 V | 78 / 39 / 45 / 37 C. **102 C winding if motor resistance is at the high end** | EB2, B2; `therm-*` | 15 Feb |
| T-13 | A, M | Pack health on arrival | Voltage at 5 A and 40 A for each pack. Weigh it. Repeat before each event | Load, meter, scale | Note it. **Under 0.8 mohm per cell: redo the short-circuit check.** Cells within 0.02 V (set here) | assumed 0.8 to 3.6 mohm | EB1, B1 | on arrival |
| T-14 | A, M | A fuse opens before a wire burns | 40 A through a 20 A link and 0.5 m of 12 AWG, outdoors, extinguisher ready | Supply or load, thermocouple | Link opens. Wire under **105 C** | 91 C at worst short | EB7 | 10 Feb |
| T-15 | M | Shaft modes on the stand | Propeller off, then on in a tank. Accelerometer on strut and thrust block. Sweep 0 to 3,200 rpm slowly. **Do not dwell near 3,700-4,000 rpm on a dry stand**: the motor plate rocks at 62 Hz | 3-axis accelerometer at 1 kHz or faster, rpm log | No peak within **20 %** of shaft or blade rate at the race rpm chosen. Shaft run-out under 0.2 mm | 29 % clear at 10 m/s; **4.9 % in turns; 9.5 % at 12 m/s** | B3; `gear-whirl` | 11 Feb |
| T-16 | M | Propeller and driveline strength | Pull one blade to twice peak load. Balance. Break three 3 mm brass shear pins. Pull the rudder sideways to twice load at mid-blade | Spring scale, dial gauge, torque wrench | No set after release. Pins break between **8 and 19 Nm** | Pin 14.8 Nm; blade 41 MPa against 120 allowed | B4, B5 | 16 Feb |
| T-17 | A | Cases in the sun | Closed white cases, everything running, full sun or heat lamps for 2 h | Loggers, processor temperature | Air under **60 C**, processor under **80 C** | 53.9 and 54.3 C air. **Processor 92 C at full load**; 70 C at vision load. Router 48 C against its 40 C rating | EB6 | 22 Jan |
| T-18 | A | Joints and pylons | Pull a pylon at 120 N each way. Pull one hard point in a test block to 3 times load. Load one corner with twice the boat's weight | Spring scale, weights, dial gauge | No crack or slip. Corner moves under **35 mm** (2 % of length) | First frame **failed**: 55 mm. The frame now in the CAD follows the recommended one: 25 mm | `41_rb_frame.json`, `40_rb_local.json` | 23 Jan |
| T-19 | M | Motor accepted | Controller detection at 20 C, three times. Repeat after each water day | VESC Tool | **19 mohm or less per phase.** 19 to 25: cruise at 9 m/s. Over 25: reject | not known; one forum value | Propulsion report, recommendations | on arrival |

## 3. Tank or pool: floating, flooding, inversion

Shallow water, shore line on the boat, no motor power except T-31.

| ID | Boat | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|---|
| T-20 | A, M | Mass, balance, size | Weigh ready to race. Find the balance point on a pipe, each way. A: slide it into a 6 x 3 x 3 ft frame | Scale, tape, frame | A: box fits, **under 140 lb** (aim under 70 lb). M: centre of gravity 0.718 m from transom within **10 mm** (set here) | A 25.8 kg. M 38.1 kg with payload, 24.5 without | R1, R2, P11 | A 28 Jan, M 6 Mar |
| T-21 | M | Freeboard and downflooding | Load fully. Mark the lowest point where water can enter. Measure to the water at four places | Ruler | **76.2 mm (3 in) or more** | 201 mm, worst loading | F3; P5 (rule 12) | 6 Mar |
| T-22 | A | Draft, trim, level | Float ready to race. Heel it with 5 kg on one side | Ruler, inclinometer | Draft within **15 mm** of 71 mm (set here). Level within 1 degree | Draft 71 mm, trim -0.5 degrees, GM 1.62 m | F11 | 28 Jan |
| T-23 | A, M | Floats when full of water | **Electronics and batteries out, equal dead weight in.** Open the hatch, fill, push down, wait 10 min | Scale weights, inclinometer | Floats. M: trim **10 degrees** or less, deck above water, upright | M: 1.68 times its weight, 2.2 degrees. A: 3.65 times | F9, F10, F10b, F13; R3, P7 (rule 16) | A 28 Jan, M 6 Mar |
| T-24 | M | Upside down | Dummy weights in the battery tray. Turn over, shake, hold 5 min. Then find how it is recovered | Spring scale, video | Battery and payload stay put. Water in the hull under **5 L** (set here: 5 L costs 14 % of stability) | **The boat will not right itself** (F6 fails). Strap factor over 3 | F6, F8; P4 (rule 8) | 7 Mar |
| T-25 | M | Stability | Move 5 kg sideways in steps. Read heel. Repeat with 5 L of water inside | Inclinometer, weights | Heel under **10 degrees** for 5 kg moved 0.14 m | 6.9 degrees; GM 0.193 m | F5, F8 | 6 Mar |
| T-30 | A, M | Tow points and lifting | Pull each tow eye to twice boat weight (A 52 kg, M 76 kg), ahead, 30 degrees up, 30 degrees sideways. A: also one leg only | Crane scale, dial gauge | No movement left after release. A 0.5 in line fits the 2 in loop (M) | M: **the 5/16 in U-bolt on the parts list fails** its factor of 3; 3/8 in passes. A: one slack leg failed on the first frame, passes on the recommended one | `20_pep_drive.json`, `41_rb_frame.json`; R10, P6 | A 23 Jan, M 5 Mar |
| T-31 | A, M | Bollard pull | Boat tied to a spring scale on a long line. Hold each step 10 s, twice, both directions. A: ahead, astern, sideways, turning | Crane scale, current log, rpm log | A: **75 N** ahead, **42 N** sideways. M: **101 N** or more (hump drag 88 N plus 15 %) within the 80 A limit | A 75.0 and 41.9 N with vendor thrust cut by 20 %. M about 220 N | `rb-surge`, `drive-hump`; B2, W1 | A 28 Jan, M 7 Mar |

## 4. Lake: Allegheny

| ID | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|
| T-32 | Coast-down drag | Bring to 2 m/s, cut thrust, let it coast. Six runs, both ways. Fit drag from the log | IMU and GNSS log | Drag at 2 m/s within **25 %** of model (set here) | 9.9 N (CAD table), 9.6 N (`design.yaml`) | `rb-surge`; CFD | 29 Jan |
| T-33 | Station keeping, side-slip | Hold a point 5 min in each quarter of the wind. Then slide 5 m sideways. Repeat with one thruster unplugged | Wind meter, log | Within **0.5 m** for 95 % of the time up to 6 m/s wind (set here) | 71 % of thrust needed at 8 m/s wind (limit 70 %). **One thruster out: cannot hold every heading at 8 m/s** | `rb-station-8`, `rb-one-out-*`; W6 | 9 Feb |
| T-34 | Compass | Compass-motor calibration. Then circle slowly and compare with GNSS course | Autopilot log | Under **5 degrees** at full current | 8 degrees untwisted leads at full thrust, before calibration | EW1 | 30 Jan |
| T-35 | Endurance | 30 min of the worst mission mix | Battery monitor, charger Ah | At least **20 %** of usable energy left | **16.7 % (fails)** for the worst mix; typical mission 40 of 296 Wh in 25 min | `rb-energy` | 7 Feb |
| T-36 | Heat afloat | Log both cases during T-35 | Loggers | Air under **60 C** | 54 C at 30 C air in full sun | EW2 | 7 Feb |
| T-37 | Perception | Record 1,000 frames or more at the race mount height, in sun, overcast, low sun, rain. Each object at 2, 4, 8, 12 and 16 m, taped. One hour with no targets | Race camera, tape, `software/tools/dataset.py` | Recall **0.85** to 10 m, colour right **0.98**, false finds **0.25** per frame, range error 15 % (set here) | On drawn images only: 0.91, 0.99, 0.24, about 8 %. **No real photograph has been tested** | R14; `software/helm/perception/results/detector.md` | 31 Jan to 7 Feb |
| T-38 | RC and WiFi | RC range walk. Turn the transmitter off under way, 5 times | Link statistics | Thrust to **zero** each time. Over 10 dB in hand at 150 m | RC 34.6 dB, WiFi 17.4 dB | R8; EW1 | 29 Jan |
| T-39 | Water jet and ball | Spray a 0.4 m target at 1.5 to 4 m in wind. Launch 20 balls | Tape, video | 3 s on target, 8 of 10. Balls 7 of 10 (set here) | [MEASURE] sets the model | mission config | 10 Feb |

## 5. Lake: Monongahela

Speed goes up one step at a time: 4, 6, 8, 9, 10 m/s. Each step is run twice each way, then the log is read **on shore** before the next. Stop at any bounce,
roll over 30 degrees, new noise or a temperature over 85 C. A chase boat with the stop handheld is on the water for every run over 4 m/s.

| ID | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|
| T-40 | Coast-down drag | Cut throttle at 10, 8, 6 and 3 m/s. Subtract the turning propeller (repeat with it off, towed) | IMU and GNSS log | Drag at 10 m/s within **15 %** of model (set here) | 136 N at 10 m/s, 88 N at 5 m/s. The hump value is an estimate; CFD is not finished | `hydro.resistance`; CFD | 9 Mar |
| T-41 | Speed and power | Steady 400 m runs at each step, full payload | Controller log, GNSS | 9.5 m/s reached; 10 m/s under **2,600 W** (set here, 15 % over model) | 2,254 W and 3,978 rpm at 10 m/s | `drive-design`, W3; P14 | 8-11 Mar |
| T-42 | Turning circle | Full circles at 4, 5, 6 m/s at 50 and 75 % rudder, **to port first**, then starboard | GNSS track, IMU roll | Radius **15 m** or less at 6 m/s and 75 % rudder. Roll 30 degrees or less | 14.88 m. **1 % margin** | `gear-rudder-turn`, W4 | 11 Mar |
| T-43 | Shaft vibration afloat | Accelerometer on strut floor and thrust block. Slow sweep to race rpm, and in turns | Accelerometer, rpm | As T-15. Note the turning speed where it is worst and do not dwell there | Turn speed is 4.9 % from a shaft mode | B3; `20_pep_drive.json` | 10 Mar |
| T-44 | Porpoising | From 6 m/s up in 0.5 m/s steps. Kick the trim with a short throttle dip. Repeat with the payload 20 mm aft | IMU pitch and heave, video | Pitching **dies out** at every speed up to race speed plus 1 m/s | No published result in this repository yet for the current hull. Iteration 3 porpoised at 9.5 m/s | seakeeping S1 to S4 | 15 Mar |
| T-45 | Crash stop and inertia | STOP at each speed step | GNSS, video | No swamping, no capsize. Distance recorded | 27 m from 10.5 m/s to walking pace | S12; `faults.json` | 11 Mar |
| T-46 | Steering lost, wind | Rudder locked at 5 m/s: confirm the off-course kill. Then hold a line across a 5 m/s wind | Log | Kill within 15 m of the lane | 2.96 s, 20 m outside the lane at 10.6 m/s | `faults.json` | 16 Mar |

## 6. Whole missions

| ID | Boat | Purpose | Method | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|
| T-50 | A | Proof of readiness | Boat drives itself through both gate sets. Camera on shore, one uncut take, handheld visible | **8 of the last 10** runs with no strike, and one clean video | see section 7 | R11, R14 | 31 Jan to 5 Feb |
| T-51 | M | Two miles | Marks 402 m apart, four laps, left turns, payload on. Conservative set first | **3 in a row**; under 45 min (rule); winding 85 C or less; 20 % of energy left | 6:54 conservative, 6:18 fast, in 8 m/s wind. **94 % of random builds finish at 10 m/s, 98 % at 9.5** | `batt-energy`, `mc-finish`, W5; P14 | 17-18 Mar |
| T-52 | A | Each task | Practice buoys laid from the primer drawings. 10 runs per task | **7 of 10** at Core before trying the next tier (set here) | see section 7 | R13, strategy | 6-11 Feb |
| T-53 | A, M | Launch drill | Cart to water, weigh payload, arm, leave the dock. Then recover | Under **5 min** (PEP), 3 of 3 | none | P8, P11 | A 12 Feb, M 5-9 Apr |
| T-54 | A | RoboCommand | Against RoboNation's own test server; then with WiFi cut for 30 s | Every report arrives once. No control data in auto | interop tests in `software/tests/` | R12, R13 | 11 Feb |
| T-55 | A, M | Full rehearsal | Use `docs/07-operations.md` word for word, with spares and roles. One planned fault | No missing item, no skipped line | none | R15, R16, P12 | A 12 Feb, M 9 Apr |

## 7. What the simulator says about the tasks today

40 runs per cell with random courses, noise and boat errors. **Simulated**, in `roboboat/competition/evidence/sim-task-success.md`. The course geometry is guessed.

| Task | Tier | 3 m/s wind | 6 m/s | 9 m/s | Runs with contact, of 120 |
|---|---|---|---|---|---|
| safe passage | core | 95 % | 100 % | 92 % | 4 |
| safe passage | advanced | 98 % | 100 % | 92 % | 3 |
| safe passage | disruptive | 95 % | 82 % | 85 % | 8 |
| sprint | core | 90 % | 92 % | 82 % | 1 |
| sprint | advanced | 78 % | 72 % | 65 % | 8 |
| sprint | disruptive | 72 % | 78 % | 70 % | 7 |
| marina | core | 100 % | 100 % | 92 % | 3 |
| marina | advanced | 100 % | 100 % | 90 % | 4 |
| marina | disruptive | 98 % | 98 % | 85 % | 7 |
| delivery | core | 100 % | 98 % | 100 % | 1 |
| delivery | advanced | 100 % | 100 % | 100 % | 0 |
| delivery | disruptive | 100 % | 100 % | 100 % | 0 |
| dynamic response | core | 98 % | 100 % | 100 % | 0 |

With 40 runs, 100 % means "at least 91 %" at 95 % confidence and 95 % means "83 to 99 %". Sprint is the weakest task: the boat loops the wrong ball. Safe Passage
falls to 82 % at the Disruptive tier in 6 m/s wind. These numbers set what to test first, not what will happen in Sarasota.

**All five tasks in one run** (20 runs per tier, 6 m/s wind; success means every task done): Core **60 %** (39 to 78 %), Advanced **20 %** (8 to 42 %), Disruptive **15 %** (5 to 36 %).
Small failures add up. Passing a red or green buoy on the wrong side is the main cause. `software/config/roboboat.yaml` is set to Disruptive for Safe Passage and Marina;
set `mission.tier` to `core` for the first water runs.

## 8. Claims no test here can close

- **5 g collision and slam at 12 m/s.** We do not test to destruction. Stay at or under 10 m/s; the bottom has no margin at 12 m/s in 0.15 m chop.
- **Fatigue over a season.** Inspect the propeller root, the shaft at the strut and the pylons with dye after each water day.
- **Lightning, collision with other craft, theft.** Procedures only.
- **Course details that are not published for 2027.** Every key under `assume:` in `software/config/roboboat.yaml` is a guess.

## 9. Instruments

| Need | Have? |
|---|---|
| Multimeter, clamp meter, scope, bench supply | [TEAM: makerspace list] |
| Crane scale to 100 kg, spring scale, luggage scale | [TEAM] |
| Accelerometer at 1 kHz or faster | [TEAM]. The autopilot's own IMU may do if batch logging is set up |
| Thermocouples and logger, winding sensor lead | [TEAM] |
| Phone at 240 fps, inclinometer, tape, wind meter | [TEAM] |
| Dial gauge, torque wrench, V-blocks | [TEAM] |

None of these is in the bill of materials (`bom/select.yaml`). Borrow them or budget for them.
