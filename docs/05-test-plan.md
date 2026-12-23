# Test plan

**Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.

Every number in this repository about how the boats behave is **simulated or calculated**. All checks and their state are in `docs/08-validation.md`. No boat exists yet and no test has been run.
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

**See it switch on before you believe it switches off.** Every stop test starts with the contactor closed: clack, amber lamp, voltage on the outgoing side. A dead board passes every stop test.

These come first. No boat goes near water, and no propeller is fitted, until T-01 to T-06 pass.

| ID | Boat | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|---|
| T-01 | A, M | Wiring is as drawn; first power-up is safe | Check every wire against `harness.csv`. Then bench supply with a 1 A limit, no packs. Then switch on the propulsion side too (bench supply, 1 A). Close the contactor once and read the voltage at each motor controller. Press the red button and read again. M: with 12 V alone the contactor must stay **open**; it also needs over 34 V on the main side and the autopilot's permission | Multimeter, bench supply | Every wire right. 5.2 V supplies set. **0 V at every controller** with the button in | 0 paths past the contactor | E1; R5, P2, P3 | A 20 Jan, M 1 Mar |
| T-02 | A, M | STOP and red button cut power | Dry, thrusters or motor turning slowly, no propeller. Press STOP 20 times, red button 20 times. Film the handheld and a **test LED on the outgoing side of the contactor** (10 kohm in series) at 240 frames/s. The board's own lamp shows only the command. In the boat, listen for the clack | Phone at 240 fps or scope | Each STOP under **0.3 s**. Each red button under **0.3 s** (set here). Nothing restarts when released | STOP 0.14 s (M), 0.15 s (A); button 0.07 and 0.08 s | E1, E2; R5, R6, R7 | A 20 Jan and 27 Jan, M 2 Mar |
| T-03 | A, M | Dead handheld stops the boat | Pull the handheld battery 20 times. Then feed it from a bench supply and turn the voltage down | Same, bench supply | 20 of 20 between **0.7 and 1.0 s** (rule: under 2 s). Will not arm under 3.6 V; trips under 3.4 V | 0.85 s (M), 0.86 s (A) | E3, E6; R6 | same |
| T-04 | A, M | Kill link range | Boat afloat or on a wet shore at deck height. Walk away until it trips. Repeat with bodies in the way | GNSS phone, signal reading on the handheld | Trips beyond **1 km**, or twice the course length (M: 805 m) | 22.2 dB margin at 500 m (M), 42.9 dB at 150 m (A) | E8 | A 30 Jan, M 7 Mar |
| T-05 | A, M | No single failure defeats a stop | Hold receiver in reset. TEST A, then TEST B. Plug in 20 times with all released. Hold the contactor closed by hand supply (welded), press STOP | Scope on gate and coil | Each test alone opens. **Never clicks at plug-in.** Welded case: motors stop within **0.5 s** | Welded 0.39 s (M), 0.36 s (A). 105 injected faults per boat, 0 unsafe | E4, E5, E9 | A 21 Jan, M 2 Mar |
| T-06 | M | Kill on lost or bad navigation; hung autopilot | Arm in MANUAL, switch to **HOLD** (AUTO would run the motor on dry bushes), wait 10 s: it stays closed. Away from the race site first run `pep.checklist --here`, and `--upload` before the race; never switch the fence off. Then: Unplug GNSS 10 times. Use the RC "deny GPS" switch 5 times. Halt the autopilot in the debugger 5 times. Each time give navigation back and wait 20 s | Autopilot log, video | GNSS loss under **1.5 s** (set here; the rule gives no number). Halt under **1.0 s**. **Contactor stays open until reset is pressed**. Also 5 times: disarm by RC, arm again without reset: **stays open** | GNSS 0.95-1.22 s (`software/pep/results/faults.json`), 0.94 s in the electrical report; halt 0.57 s | E10; P9 (rule 18) | 3 Mar |

The two reports disagree on navigation loss because the race simulation includes the time the GNSS receiver takes to report the loss.

## 2. Bench: power, heat and strength

| ID | Boat | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|---|
| T-07 | M | Legal voltage | Charge fully, rest 10 min. Measure pack, bus, every converter output | Multimeter, checked against a second one | **55.5 V or less everywhere** | 50.4 V | P1 (rule 10) | 8 Feb |
| T-08 | M | Voltage when power is cut | Propeller off, full pack, settings read back first. Throttle chop, then STOP, at three speeds | Scope on the switched bus | Never over **55.5 V** | 50.4 V with braking off. **76.8 V if braking is left on** | EB4, B2 | 9 Feb |
| T-09 | A, M | Precharge and discharge | Scope the load side while arming; time the fall after STOP | Scope | Over 90 % of pack before closing. 10 s after a kill under 5 V (A) or 12 V (M). M: over 36 V at 42 V | see `engineering/validation/electrical/report.md` | E7, EB5 | A 21 Jan, M 9 Feb |
| T-10 | A, M | A wet board stays safe | Mist the **coated** board with salt water, everything released, 10 min. Then try STOP | Spray bottle, meter | Contactor and precharge stay off. STOP still works | A **bare** board fails | E11 | A 21 Jan, M 10 Feb |
| T-11 | A | Thruster current and supply dip | Test tank. One thruster at full signal, full pack. Then all four full reverse at 30 % charge | Clamp meter, scope on 5 V and both grounds | Under **31.5 A** per controller (70 % of 45 A). 5 V rail over **4.9 V**. Ground shift under **0.8 V** | 11.8 A; 5.01 V; 0.24 V | EB3, B6 | 26 Jan |
| T-12 | M | Heat at race power | Boat tethered in a tank or on a load stand, cooling water on. Six minutes at 48 A battery current, then ten minutes standing | Thermocouples on winding, controller, main lead, fuse; logs | Winding **100 C** or less, controller 65, cells 55, case air 60, main lead 90. Voltage drop to controller under 1.3 V | See the propulsion report. **Winding 111 C at 10 m/s if motor resistance is at the high end** | EB2, B2; `therm-*` | 15 Feb |
| T-13 | A, M | Pack health on arrival | Voltage at 5 A and 40 A for each pack. Weigh it. Repeat before each event | Load, meter, scale | Note it. **Under 0.8 mohm per cell: redo the short-circuit check.** Cells within 0.02 V (set here) | assumed 0.8 to 3.6 mohm | EB1, B1 | on arrival |
| T-14 | A, M | A fuse opens before a wire burns | 40 A through a 20 A link and 0.5 m of 12 AWG, outdoors, extinguisher ready | Supply or load, thermocouple | Link opens. Wire under **105 C** | 91 C at worst short | EB7 | 10 Feb |
| T-15 | M | Shaft modes, wet | **Always in water: the bushes must never run dry.** Propeller off, then on, in a tank. Check the coupling spider with a durometer first: 92A. Accelerometer on strut and thrust block. Sweep 0 to 3,200 rpm slowly. **Do not dwell near 3,700-4,000 rpm on a dry stand**: the motor plate rocks at 62 Hz | 3-axis accelerometer at 1 kHz or faster, rpm log | No peak within **20 %** of shaft or blade rate at the race rpm chosen. Run-out at the propeller 0.1 mm or less. Controller limited to 4,380 rpm. After 30 min: bush wear measured | 28 to 35 % clear at 10 m/s; **9 to 16 % in turns** (two studies). 12 m/s is not cleared (fatigue factor 1.28, needs 2) | B3; `gear-whirl` | 11 Feb |
| T-16 | M | Propeller and driveline strength | Pull one blade to twice peak load. Balance. Break three 3 mm brass shear pins. Pull the rudder blade sideways with 980 N at mid-blade, both ways (manual hold point 18) | Spring scale, dial gauge, torque wrench | No set after release. Three pins break between **13.8 and 15 Nm**. Over 15: turn them to 2.9 mm | Pin 13.8 to 15.8 Nm in one study, up to 17.5 in another: the test decides | B4, B5 | 16 Feb |
| T-17 | A | Cases in the sun | Closed white cases, everything running, full sun or heat lamps for 2 h | Loggers, processor temperature | Air under **60 C**, processor under **80 C** | 53.9 and 54.3 C air. **Processor 92 C at full load**; 70 C at vision load. Router 48 C against its 40 C rating | EB6 | 22 Jan |
| T-18 | A | Joints and pylons | Pull a pylon at 120 N each way. Pull one hard point in a test block to 3 times load. Load one corner with twice the boat's weight | Spring scale, weights, dial gauge | No crack or slip. Corner moves under **35 mm** (2 % of length) | The first frame failed. Current result: `docs/08-validation.md` | `41_rb_frame.json`, `40_rb_local.json` | 23 Jan |
| T-19 | M | Motor accepted | Controller detection at 20 C, three times. Repeat after each water day | VESC Tool | **35 mohm or less line to line** (18 per phase) to go to 10 m/s. Above: cruise at 9 m/s. Over 46 (23 per phase): reject | not known; one forum value | Propulsion report, recommendations | on arrival |

## 3. Tank or pool: floating, flooding, inversion

Shallow water, shore line on the boat, no motor power except T-31.

| ID | Boat | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|---|
| T-20 | A, M | Mass, balance, size | Weigh ready to race. Find the balance point on a pipe, each way. A: slide it into a 6 x 3 x 3 ft frame | Scale, tape, frame | A: box fits, **under 140 lb** (aim under 70 lb). M: all up **42.0 kg** at most. Centre of gravity **0.710 to 0.728 m** from the transom (`engineering/validation/seakeeping/report.md`), 0 to 11 mm to starboard | A 25.0 kg in CAD (`roboboat/cad/out/summary.json`). M 41.8 kg with payload, 27.9 without, centre of gravity 0.721 m | R1, R2, P11 | A 28 Jan, M 6 Mar |
| T-21 | M | Freeboard and downflooding | Load fully. Mark the lowest point where water can enter. Measure to the water at four places | Ruler | **76.2 mm (3 in) or more** | 191 mm in the worst loading, 216 mm in the CAD | F3; P5 (rule 12) | 6 Mar |
| T-22 | A | Draft, trim, level | Float ready to race. Heel it with 5 kg on one side | Ruler, inclinometer | Draft within **15 mm** of 70 mm (set here). Level within 1 degree | Draft 70 mm, trim -0.4 degrees, GM 1.50 m | F11 | 28 Jan |
| T-23 | A, M | Floats when full of water | **Electronics and batteries out, equal dead weight in.** Open the hatch, fill, push down, wait 10 min | Scale weights, inclinometer | Floats. M: trim **10 degrees** or less, deck above water, upright | M: 1.52 times its weight, 1.9 degrees. A: 3.4 times | F9, F10, F10b, F13; R3, P7 (rule 16) | A 28 Jan, M 6 Mar |
| T-24 | M | Upside down | Dummy weights in the battery tray. Turn over, shake, hold 5 min. Then find how it is recovered | Spring scale, video | Battery and payload stay put. Water in the hull under **5 L** (set here: 5 L costs 13 % of stability) | **The boat will not right itself** (F6 fails). Strap strength waits for the anchor drawing | F6, F8; P4 (rule 8) | 7 Mar |
| T-25 | M | Stability | First read the lean at rest, loaded: **1 to 3.5 degrees to starboard**. Read twice, phone turned round the second time. Planned 2; 2 kg on the wrong side moves it by 2.4. Move 5 kg sideways in steps. Read heel. Repeat with 5 L of water inside | Inclinometer, weights | Heel under **10 degrees** for 5 kg moved 0.14 m | 8.1 degrees; GM 0.182 m | F5, F8 | 6 Mar |
| T-30 | A, M | Tow points and lifting | A: pull the ring with 520 N ahead, 30 degrees up, 30 degrees to each side. **Then each leg alone, 30 degrees up, slowly to 755 N (77 kg), one minute** (`roboboat/docs/build-manual.md`, HOLD 19). M: hold the hull at the rudder bracket (12 mm rod through the lugs, strap aft). Pull the tow ring **straight ahead only**: 200 N, **1,250 N once for one minute**, back to 200 N. Nobody in line with the rope. A: also one leg only | Crane scale, dial gauge | A: no movement left after release. M: tube end moves under 1 mm under load and 0.3 mm or less after release, transom bulge under 2 mm, no cracking noise. A 0.5 in line fits the 2 in loop (M) | M: tube, rope strop and ring; 1,250 N is the full 3 g snatch. A: one slack leg failed on the first frame, passes on the recommended one | `21_pep_line.json`, `41_rb_frame.json`; R10, P6 | A 23 Jan, M 5 Mar |
| T-31 | A, M | Bollard pull | Boat tied to a spring scale on a long line. Hold each step 10 s, twice, both directions. A: ahead, astern, sideways, turning | Crane scale, current log, rpm log | A: **75 N** ahead, **42 N** sideways. M: **108 N** or more (hump drag 94 N plus 15 %) within the 80 A limit | A 75.0 and 41.9 N with vendor thrust cut by 20 %. M about 220 N | `rb-surge`, `drive-hump`; B2, W1 | A 28 Jan, M 7 Mar |

## 4. Lake: Allegheny

| ID | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|
| T-32 | Coast-down drag | Bring to 2 m/s, cut thrust, let it coast. Six runs, both ways. Fit drag from the log | IMU and GNSS log | Drag at 2 m/s within **25 %** of model (set here) | 12.6 N (`roboboat/cad/out/summary.json`) | `rb-surge`; CFD | 29 Jan |
| T-33 | Station keeping, side-slip | Hold a point 5 min in each quarter of the wind. Then slide 5 m sideways. Repeat with one thruster unplugged | Wind meter, log | Within **0.5 m** for 95 % of the time up to 6 m/s wind (set here) | 71 % of thrust needed at 8 m/s wind (limit 70 %). **One thruster out: cannot hold every heading at 8 m/s** | `rb-station-8`, `rb-one-out-*`; W6 | 9 Feb |
| T-34 | Compass | Compass-motor calibration. Then circle slowly and compare with GNSS course | Autopilot log | Under **5 degrees** at full current | 8 degrees untwisted leads at full thrust, before calibration | EW1 | 30 Jan |
| T-35 | Endurance | 30 min of the worst mission mix | Battery monitor, charger Ah | At least **20 %** of usable energy left | **16.7 % (fails)** for the worst mix; typical mission 40 of 296 Wh in 25 min | `rb-energy` | 7 Feb |
| T-36 | Heat afloat | Log both cases during T-35 | Loggers | Air under **60 C** | 54 C at 30 C air in full sun | EW2 | 7 Feb |
| T-37 | Perception | Record 1,000 frames or more at the race mount height, in sun, overcast, low sun, rain. Each object at 2, 4, 8, 12 and 16 m, taped. One hour with no targets | Race camera, tape, `software/tools/dataset.py` | Recall **0.85** to 10 m, colour right **0.98**, false finds **0.25** per frame, range error 15 % (set here) | On drawn images only: 0.91, 0.99, 0.24, about 8 %. **No real photograph has been tested** | R14; `software/helm/perception/results/detector.md` | 31 Jan to 7 Feb |
| T-38 | RC and WiFi | RC range walk. Turn the transmitter off under way, 5 times | Link statistics | Thrust to **zero** each time. Over 10 dB in hand at 150 m | RC 34.6 dB, WiFi 17.4 dB | R8; EW1 | 29 Jan |
| T-39 | Water jet | Spray a 0.4 m target at 1.5 to 4 m in wind | Tape, video | 3 s on target, 8 of 10 (set here) | [MEASURE] sets the model | mission config | 10 Feb |

## 5. Lake: Monongahela

Speed goes up one step at a time: 4, 6, 8, 9, 9.5 m/s. **10 m/s only after T-19 and a full-distance energy run.** 12 m/s is not cleared.
**Speed by wave height: table on sheet 5 of `docs/07-operations.md`.** Until T-47 and T-48 have passed, or with no roll damping: 6 m/s at most. **Wind:** fast set up to 6 m/s mean, conservative set up to 8, no race above.
**Without the payload, or the same weight in the same place: 6 m/s at most.** The model digs its bow in when waves come from behind.
**Driving by hand: no full stick above 6 m/s.** On a "no roll damping" message slow to 6 m/s at once, no sharp turns, come in: MANUAL does not slow by itself.
**First fast runs need 100 m of clear water beyond the fence on every side, and a stop holder** who presses STOP at the first wrong turn. Each step is run twice each way, then the log is read **on shore** before the next. Stop at any bounce,
a lean over 25 degrees in calm water up to 6 m/s, above that a lean that grows or does not come back within 2 seconds, new noise or a temperature over 85 C. A chase boat with the stop handheld is on the water for every run over 4 m/s.

| ID | Purpose | Set-up and method | Instrument | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|
| T-40 | Coast-down drag | Cut throttle at 10, 8, 6 and 3 m/s. Subtract the turning propeller (repeat with it off, towed) | IMU and GNSS log | Drag at 10 m/s within **15 %** of model (set here) | 142 N at 10 m/s, 94 N at 5 m/s (`pep/design.yaml`). Flow simulation, bare hull: 94 N at 10 m/s, 60 N at 5 (`engineering/validation/cfd/report.md`), so expect to measure less than the table | `hydro.resistance`; CFD | 9 Mar |
| T-41 | Speed and power | **Accelerometer on the motor plate from the first motor run: stop at 2 g at shaft rate and rebalance the motor.** Steady 400 m runs at each step, full payload | Controller log, GNSS | 9.5 m/s reached; 10 m/s under **2,750 W** (set here, 15 % over model) | 2,383 W and 4,013 rpm at 10 m/s | `drive-design`, W3; P14 | 8-11 Mar |
| T-42 | Turning circle | Full circles at 4, 5, 6 m/s at 50 and 75 % rudder, **to port first**, then starboard | GNSS track, IMU roll | Radius **20 m** or less at 6 m/s with the rudder inside its 20 degree limit. Roll 25 degrees or less | 20.5 m at 14 degrees of rudder, 16.6 m at 20 (`software/pep/results/README.md`) | `gear-rudder-turn`, W4 | 11 Mar |
| T-42, optional repeat | Spray strakes, the first upgrade | Only after the first trials, which run with a plain bottom. Fit one pair. Repeat T-42 and the T-41 speed runs on the same day, before and after | As T-41 and T-42 | Keep them if the boat rolls less in the same turns and is no slower | Simulated at 10 m/s: drag 0.6 N of 92 less, which is within the error; 20 to 35 % more righting moment at 5 degrees of heel. Sudden slides and waves not studied | `engineering/validation/cfd/STRAKES.md` | after the first trials |
| T-43 | Shaft vibration afloat | Accelerometer on strut floor and thrust block. Slow sweep to race rpm, and in turns | Accelerometer, rpm | As T-15. Note the turning speed where it is worst and do not dwell there | Turn speed is 9 to 16 % from a shaft mode | B3; `21_pep_line.json` | 10 Mar |
| T-44 | Porpoising | From 6 m/s up in 0.5 m/s steps. Kick the trim with a short throttle dip. Repeat with the payload 20 mm aft | IMU pitch and heave, video | Pitching **dies out** at every speed up to race speed plus 1 m/s. If it does not: slow down below that speed. Do not add tab angle without a trim log and a new calculation | Dies out with the tabs at 2 degrees; **grows with the tabs at 0** (`engineering/validation/seakeeping/report.md`). Trim is 0.35 degrees under the published limit, less than our own 0.5, and the flow model runs too flat: not a proven margin | seakeeping S1 to S4 | 15 Mar |
| T-45 | Crash stop and inertia | STOP at each speed step | GNSS, video | No swamping, no capsize. Distance recorded | 20 m from 9.4 m/s to walking pace | S12; `faults.json` | 11 Mar |
| T-47 | Roll damping and roll cut-off, bench | On the stand, propeller off, **disarmed, with `python -m pep.checklist <port> --bench`** (the damper does nothing below 1 m/s, and AUTO would run the motor dry). Tilt the boat quickly to starboard, then to port, and watch the rudder. Then, in HOLD, tilt slowly past 45 degrees. Servo supply at 8.4 V. Hold the rudder at full command | Inclinometer, video, log | **The rudder moves the way that pushes the boat back upright**, 5 of 5 each side. Contactor open at **45 degrees** and stays open. At 30 degrees the throttle shuts: it works on the stand only with PRD_TEST at 1, armed. **Set PRD_TEST back to 0** | Programmed; works in simulation. With the wrong sign the contactor opened in 3 of 3 runs, with rolls of 61 to 63 degrees (`software/pep/results/README.md`) | S10, S14; electrical report, item 5 | before any run over 8 m/s |
| T-48 | Heel under way, then beam chop | Move 5 kg 0.14 m sideways at 4, 6, 8 m/s and read the steady heel. Then cross a chase boat's wake on the beam, one step in speed at a time, damping on | IMU log, inclinometer, wave staff | Roll stiffness **15 N m/rad** or more (S9). Roll under 25 degrees and dying out in every crossing | About 21 N m/rad after rudder and shaft are counted (seakeeping report, S9). With a plain autopilot 3 of 8 half-minute runs capsize in 0.10 m beam chop at 10 m/s | S9, S14 | 12-14 Mar |
| T-49 | Two supplies share no conductor | Both batteries unplugged, main disconnect and 12 V switch **on**. Ohms between the two negatives, the two positives, and each red to the other black, on the boat side. Dry, then after a wet run | Multimeter, highest range | Over **1 megohm** each time | 50 Mohm from data sheets | EB8; PEP FAQ | 3 Mar, and before each event |
| T-46 | Steering lost, wind | Rudder locked at 5 m/s: confirm the off-course kill. Then hold a line across a 5 m/s wind | Log | Kill within 15 m of the lane | Dead servo at 9.5 to 9.7 m/s: usually 6 to 13 s and 57 to 112 m to a stop. Rudder straight when it dies: up to 277 m, stopped by the fence. Jammed hard over at 9.6 m/s: 0.5 s, 19 to 21 m outside, 60 to 70 degrees of roll. Not run at 5 m/s | `faults.json` | 16 Mar |

## 6. Whole missions

| ID | Boat | Purpose | Method | Pass | Simulated | Closes | When |
|---|---|---|---|---|---|---|---|
| T-50 | A | Proof of readiness | Boat drives itself through both gate sets. Camera on shore, one uncut take, handheld visible | **8 of the last 10** runs with no strike, and one clean video | see section 7 | R11, R14 | 31 Jan to 5 Feb |
| T-51 | M | Two miles | Marks 402 m apart, four laps, left turns, payload on. Conservative set first | **3 in a row**; under 45 min (rule); winding 85 C or less; **15 %** of usable energy left (usable = down to 80 % discharged). Less: race slower | Simulated 6:55 (fast) and 7:33 (conservative); up to 9:27 in 8 m/s of wind. **Random builds that finish: 88 % at 10 m/s, 96 % at 9.5, 98 % at 9. Usable energy left: 14 % at 10 m/s (fails), 17 to 19 % at 9.5**. | `batt-energy`, `mc-finish`, W5; P14 | 17-18 Mar |
| T-52 | A | Each task | Practice buoys laid from the primer drawings. 10 runs per task | **7 of 10** at Core before trying the next tier (set here) | see section 7 | R13, strategy | 6-11 Feb |
| T-53 | A, M | Launch drill | Cart to water, weigh payload, arm, leave the dock. Then recover | Under **5 min** (PEP), 3 of 3 | none | P8, P11 | A 12 Feb, M 5-9 Apr |
| T-54 | A | RoboCommand | Against RoboNation's own test server; then with WiFi cut for 30 s. Uses the 2026 format until 2027 is published | Every report arrives once. **Orders to the boat cannot be tested before the 2027 format exists.** No control data in auto | interop tests in `software/tests/` | R12, R13 | 11 Feb |
| T-55 | A, M | Full rehearsal | Use `docs/07-operations.md` word for word, with spares and roles. One planned fault | No missing item, no skipped line | none | R15, R16, P12 | A 12 Feb, M 9 Apr |

## 7. What the simulator says about the tasks today

**Simulated**, with random courses, noise and boat errors. The course geometry is guessed. Source, with failure causes and all tiers: `software/sim/results/montecarlo.md`.

| Task, tier Core, 100 runs each | 3 m/s wind | 6 m/s | 9 m/s |
|---|---|---|---|
| Safe Passage | 99 % | 99 % | 100 % |
| Sprint | 99 % | 99 % | 99 % |
| Navigate the Marina | 98 % | 98 % | 94 % |
| Delivery Run, water | 99 % | 100 % | 100 % |
| Dynamic Response | 98 % | 99 % | 99 % |

**All five tasks in one run**, Core, 3 to 9 m/s wind: 109 of 120 runs, 91 %. In 2 of them the boat crossed the edge of the course: enter a fence that lies 1.5 m inside the real edge.

- The weakest point is docking in 9 m/s wind. Test that first in T-33 and T-52.
- The boat carries no balls. The top Marina tier succeeds only on courses that ask for water; more than half of the simulated courses asked for a ball.
- **These are good scores in an easy world.** The simulator, the drawn pictures and the software come from the same source. Real light, waves and buoys are missing. Expect worse, and use the table to see which claim breaks first.

`software/config/roboboat.yaml` starts at Core for all tasks. Raise a tier only after seven passes in ten on the water.

## 8. Claims no test here can close

- **5 g collision and slam at 12 m/s.** We do not test to destruction. Stay at or under 10 m/s; the bottom has no margin at 12 m/s in 0.15 m chop.
- **Pitting of the propeller.** Some cavitation is expected near the root. Look at the blades after one hour of running, then daily.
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
