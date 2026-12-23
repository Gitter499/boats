> **Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.
> **DRAFT for the team to verify and rewrite.** Not submitted. Numbers are **simulated or calculated** unless marked MEASURE. The boat does not exist yet. Remove this box before use.
> Limit: 15 pages, title page not counted. This draft fills about 11 pages at 12 point, so there is room for photographs and test results.

# PEP27 White Paper Submission

*(Title page. Use ASNE's form on the last page of the rules file. It does not count toward the limit.)*

| | |
|---|---|
| School name | [TEAM: name agreed with the university] |
| Team name | [TEAM] |
| Craft | Monongahela |
| Division | Uncrewed - Autonomy |
| Photo of team with boat | [TEAM: photo] |
| Members | [TEAM: every student's name] |

<!--BODY-->

# Monongahela: finish first, then go fast

## Summary

Monongahela is a 2.2 m electric planing boat that steers itself around a two-mile course with a 30 lb payload. It is the first boat of a new team. The 2026 results showed us that most boats lose on reliability, so the design
aims to finish every time, then to win on speed. One motor turns one propeller directly. An autopilot steers. Two independent circuits cut the power. In simulation the fast settings finish two miles in 6:55 (middle of 10 runs in random weather) and the careful settings in 7:33 (6 runs). The winner of 2026 needed 7:15. In tests it finished in [MEASURE: two-mile time, test T-51].

## 1. Background research

### 1.1 What the race asks

The course is two marks a quarter mile apart, four laps, always turning left. That is eight straights and seven turns [1]. The payload is 30 lb. Voltage may not pass 55.5 V. No charging is possible on site.

The 2026 Autonomy results are public [2]. William & Mary won in 7:15 with 88.7 points. Virginia Commonwealth was second in 38:26 with 73.0. The other teams have no published time, and third place scored 51.5 points. We read two lessons.
A boat that finishes at walking pace can reach the podium. A boat that wants to win must average about 7.4 m/s, turns included.

### 1.2 What others have learned about uncrewed craft

Uncrewed surface craft have moved from remote control to following a planned path [3]. Path following on small craft is well understood: the boat steers toward a point on the line ahead of it, which keeps it stable without
sideways thrusters [4]. A simple chain of navigation, guidance and control, with cheap sensors, is enough for this task [5]. The hard part is what the boat does when a sensor lies. That is why rule 18 exists, and why most of our autonomy work is
about noticing bad data.

[TEAM: add two or three sources you have read, and one sentence on what each changed in your design. Look at the PEP research summaries on the ASNE page.]

### 1.3 Planing at small size

At 10 m/s this boat rides on its bottom, not in the water. Savitsky's method gives drag and trim for such hulls [6]. Small, light planing boats can start to bounce, called porpoising. Celano measured where it starts [7]. The propeller data come from the
Wageningen B-series [8].

### 1.4 Why this design is ours

| Question | Usual answer | Ours | Reason |
|---|---|---|---|
| Hull | a bought hull or a kayak | our own hard-chine hull in 4 mm plywood and glass | shaped for this payload and speed |
| Drive | an outboard or trolling motor | motor, shaft, strut, propeller and rudder chosen and joined by us | rules forbid kits; matching them gives the speed |
| Propeller | a printed or catalogue part | our own blade shape, milled in aluminium | printed blades fail in fatigue; none sold fits 4,000 rpm |
| Stop | one relay | two independent routes and a pulse that must keep moving | one fault must never leave the motor running |
| Losing GNSS | the boat stops the autopilot | the boat opens the main contactor | rule 18 asks for the kill switch, not a pause |

## 2. Design and analysis

### 2.1 From the race to the numbers

| Step | Sum | Result |
|---|---|---|
| Speed needed to win | better than 7:15 over 3,219 m with seven turns | 9-10 m/s on the straights |
| Drag at 10 m/s | hull 91 N; 122 N with running gear, spray and air; then a margin | 142 N |
| Useful power | 142 N x 10 m/s | 1,420 W |
| Shaft power | divided by propeller and hull efficiency, 0.70 | 2,029 W |
| Torque | 2,029 W / (4,013 rpm x 2 pi / 60) | 4.8 Nm |
| Battery power | plus motor and controller losses | 2,383 W |
| Energy for the race | from the drive study, 20 m turns | 249 Wh |
| Battery | 12 cells in series, 8 Ah | 355 Wh, 30 % left |

All of these are calculated. The drag below 6 m/s, where the boat climbs onto the plane, is an estimate. [MEASURE: drag at four speeds, test T-40] and [MEASURE: power against speed, test T-41] replace this table.

### 2.2 Hull matched to the propulsion

The hull is 2.20 m long with a chine beam of 0.42 m and a V of 20 degrees. We tried five versions on paper. Two lessons decided the shape.

*Too narrow fails.* Our third version had a 0.37 m beam and lower drag. It passed the published porpoising limits by half a degree. A model that follows the motion in time showed it bouncing from about 9.5 m/s, and rolling 54 degrees in a hard turn.
We went back to 0.42 m.

*Strakes can wait.* Spray strakes are thin strips under the hull. We compared the bottom with and without one pair in a flow simulation at 10 m/s. They saved 0.6 N of 92 N of drag, less than the error of the method. They did add 20 to 35 % to the moment that rights the boat at 5 degrees of heel. We did not study sudden slides or waves. So the first boat has a plain bottom, and one pair is our first upgrade, tested with the same turns and speed runs before and after (`engineering/validation/cfd/STRAKES.md`).

*A second method checks the first.* We computed the flow around the bare hull at five speeds (Fig. 1). At 10 m/s it gives 94 N of drag and 3.0 degrees of trim; Savitsky's formula gives 91 N and 3.2. Between 3 and 6 m/s the two stay within 8 %, and neither shows a drag peak that the motor could not climb over. First we ran the same method on a planing hull with published tank data. Its drag was within 7 %, but one rise was 18 % off, and a slow displacement hull came out 14 % low. We therefore size the motor with 142 N, above both methods.

![Drag](../../engineering/validation/cfd/figs/pep_drag.png)

*Fig. 1. Drag and trim of the bare hull: flow simulation and formula. Calculated, not measured.*

*Balance is a tuning tool.* The centre of gravity sits 0.721 m from the stern in the CAD. Small tabs at the stern, 0 to 4 degrees, move the trim. They are not optional: with the tabs flat our motion model bounces at 41.8 kg, and with them 2 degrees down the motion dies out. The centre of gravity must stay between 0.710 and 0.728 m. The propeller's torque makes the boat lean. The weight sits about 7
millimetres to starboard, which cancels only part of it; the rest shows as a small steady heel.

The mass is 41.8 kg with payload and 27.9 kg without, in CAD, against our limit of 42.0 kg. The built boat weighs [MEASURE: mass, test T-20].

| Hull check | Needed | Calculated | Measured |
|---|---|---|---|
| Water to downflooding point, loaded | 3 in / 76 mm | 191 mm in the worst loading | [MEASURE: T-21] |
| Buoyancy when full of water | over 1.25 times weight (our limit) | 1.52 times | [MEASURE: T-23] |
| Level when full of water | trim under 10 degrees | 1.9 degrees | [MEASURE: T-23] |
| Righting range with payload | over 90 degrees | 122 degrees | not tested |
| Rights itself when upside down | hoped for | **no** | [MEASURE: T-24] |

The boat stays upside down if it turns over. We could not fix that within the size and weight, so we strap the battery and payload, reduce power at 30 degrees of roll, open the contactor at 45, and plan how to recover it.

### 2.3 Staying upright in waves

This is the risk we worry about most. A planing boat keeps upright partly by the lift on its bottom. Two formulas disagree about how much: 25 and 61 newton metres per radian at 10 m/s. Published tank tests of heeled planing
surfaces (NACA TN 4187) put our boat at about 32. Rudder and strut take part of that away. With a plain autopilot the boat rolled over in 3 of 8 simulated half-minute runs through 0.10 m waves from the side at 10 m/s.

We answer in three steps. The autopilot steers against the roll as well as along the course; with that, no simulated race capsized. If roll still passes 30 degrees beyond the normal lean of a turn, the throttle shuts and the boat goes on at 6 m/s. At 45 degrees the contactor opens. These functions are programmed and have run in simulation. If neither is proven on the water, the
boat stays at 6 m/s. Our crew table gives a top speed for each wave height and direction, down to 5 m/s in 0.15 m waves on the bow quarter. Side balance matters. With 2 kg out of place, full rudder rolls the simulated boat to 29 degrees by our best estimate and 45 in the worst case. A race turn in 0.10 m chop reaches 40. With 5 kg out of place the worst case capsizes at 10 m/s. So before every run we check the lean at the dock, and a second person checks the straps. *[TEAM: nothing here is proven on water. Say so until T-47 and T-48 have passed.]*
Bench check of direction: [MEASURE: T-47]. Heel under way and wake crossing: [MEASURE: T-48].

### 2.4 Propulsion

**Motor.** We compared five motors with the same thermal model. The race needs 1.9 kW for six minutes. The smaller motor we first chose would overheat. The Flipsky 80100 (130 rpm per volt) turns the propeller directly, with no belt. Its winding stays under 100 C in the model with a
water-cooled plate and a fan (Fig. 2). If the real motor has the highest resistance anyone has reported, it reaches 111 C, over our 100 C limit. So we measure each motor on arrival: 35 milliohms line to line or less, or we race slower. We start at 9.5 m/s and go to 10 only when that and a full-distance energy run are measured. Ours measured [MEASURE: T-19].

![Temperatures](../../engineering/validation/propulsion/figs/thermal.png)

*Fig. 2. Calculated temperatures during the race.*

**Propeller.** Three blades, 130 mm diameter, 1.30 pitch ratio. We searched 90 shapes and checked the result with two methods, the B-series and our own lattice code. They agree on speed within 1.5 % at race speed. The model says it will show some cavitation near the blade root because the shaft is inclined, so we inspect for pitting.
Printed plastic blades break after too few turns (safety factors of 0.2 to 0.6 where 2 is needed), so the blade is cut from 6061 aluminium by [TEAM: shop].

**Shaft.** This was our worst first design. An 8 mm shaft would whip near 2,700 rpm, and the race runs near 4,000. We first drew 10 mm, then found no seal, coupling and bushes in stock that fit it. The shaft is now 3/8 in stainless (17-4PH), with parts that fit each other, held at the strut and at both ends of the hull tube. At 10 m/s the closest vibration mode is 28 to 35 % away (two studies) from the rate at which blades pass the hull. In turns it is only 9 to 16 % away. The controller stops at 4,380 rpm. We do not clear 12 m/s. The
model says the shaft survives that, and we pass through quickly. We measure it with an accelerometer before any fast run: [MEASURE: T-15 and T-43].

![Shaft modes](../../engineering/validation/structure/figs/pep_driveline_modes.png)

*Fig. 3. Calculated vibration modes of the shaft line. [TEAM: check that this figure shows the 3/8 in shaft before use.]*

**Weed.** A jammed propeller would stop a heavy spinning motor and could break the shaft. A 3 mm brass pin breaks first. Our two calculations put that at 13.8 to 17.5 Nm, and the coupling should not see more than 15, so three pins are broken on the bench: [MEASURE: T-16]. We carry ten.

### 2.5 Electrical system

The battery is two 6-cell packs in series, 50.4 V when full, under the 55.5 V rule. All battery current passes one class T fuse of 80 A placed between the packs, then a rotary switch on deck, then the contactor. A dead short would draw up to 3,600 A. Common blade fuses can break only 1,000 A, which is why we changed them.

**Second voltage system.** Radios, autopilot, servo and pump run on 12 V from their own lithium iron phosphate battery, with its own fuse and deck switch. No wire joins the two systems (Fig. 4). Relays, optocouplers and one digital isolator pass signals across insulation. A program searches the
wiring list for any path between the two batteries; we planted three mistakes and it found all three. Our first design made 12 V from the main pack and shared its negative. We changed it.

*How a judge can check it with a multimeter.* Unplug both batteries. Turn both deck switches on, so every wire is in the circuit. On the boat side of the two battery plugs, measure ohms between the two negatives, then the two positives, then each positive and the other negative. Each must
show more than 1 megohm. Ours measured [MEASURE: T-49].

![Two supplies](../../engineering/validation/electrical/figs/two_supplies.png)

*Fig. 4. The two supplies share no conductor.*

**Voltage limit.** The steady voltage never passes 50.4 V. We tell the judges about two exceptions we calculated. When the contactor breaks its full 80 A, one terminal rises to about 60 V for 26 microseconds; no multimeter can show it. And if the controller were set to brake the motor, a stop would push the supply to 77 V, so braking and recharging are set to zero and read back before every run. Measured peak: [MEASURE: T-08].

### 2.6 Autonomous control

An ArduRover autopilot holds the route. A script on the same board runs the race: it sets the speed for each straight, slows for each mark, rounds it on a 20 m circle, which leaves rudder in hand to damp the roll, and speeds up again. A second script only watches. It compares GNSS position with
speed and compass, counts satellites, watches battery and course, and gives the kill board permission to stay on. The permission is a pulse that must change every 0.4 s. A frozen computer cannot fake it.

**Simulation.** We run the real autopilot program against a model of the boat, with wind, current, waves and noisy GNSS (Fig. 5).

| | Careful settings | Fast settings |
|---|---|---|
| Random weather, wind 0 to 8 m/s: finished | 6 of 6 | 10 of 10 |
| Two miles, middle and slowest run | 7:33, 7:38 | 6:55, 6:57 |
| Distance from the line, typical and worst | 0.8 m, 3.4 m | 0.8 m, 3.3 m |
| Energy, middle and highest | 201, 231 Wh | 234, 256 Wh |
| Hard weather: 8 m/s wind, 0.4 m/s cross current, 0.10 m waves (5 runs each) | 7:31 to 8:54 | 6:52 to 8:31 |

In the hard weather the roll guard shut the throttle once in about half of the runs. The boat then goes on at 6 m/s, which costs up to two minutes. The largest roll in any race was 41 degrees. No boat capsized and no contactor opened. The 100 m qualifying run takes 24.5 s.

**Wind limit.** 8 m/s is the limit for the careful settings. For the fast settings it is 6 m/s: above that, with the wind about 50 degrees off the bow, the rudder is at its stop too often to hold the lane (`software/pep/results/wind.md`).

![Race](../../software/pep/results/race.png)

*Fig. 5. Simulated race tracks, speed and current in 8 m/s of wind, except where waves alone are named. The drop to 6 m/s is the roll guard.*

**Rule 18.** We injected 29 faults, most of them at race speed. All 29 ended as required. Lost, jammed or denied GNSS opens the contactor in 1.0 to 1.2 s, and the boat slows to walking pace within 30 m. A sudden jump is caught in under 1 s.

Three faults stay unpleasant, and we say so:

- **Slow GNSS drift.** At half a metre per second it took 20 s and about 205 m to notice.
- **Dead rudder servo.** The autopilot cannot feel the rudder. It notices only when the boat leaves its course, usually after 6 to 13 s. If the rudder happens to be straight, the boat runs on to the fence, up to 280 m. So the stop holder does not wait for the autopilot, and we keep 100 m of open water beyond the fence.
- **Rudder jammed hard over at race speed.** The contactor opens in half a second, but the boat still rolls to 70 degrees. It did not capsize in the model.

A person with the stop handheld in the chase boat covers these cases. For the judges we have a switch that denies GNSS on demand. Measured: [MEASURE: T-06].

**Tuning limits.** Full rudder at 10 m/s would roll the boat past 55 degrees in our model, so the allowed rudder angle shrinks as speed grows.

**Will a real boat match?** We built 500 virtual boats with random errors in drag, motor, battery and propeller. 99 % reached 10 m/s. At 10 m/s, 88 % finished two miles within every limit. At 9.5 m/s 96 % did, and at 9 m/s 98 %. Energy says the same: 10 m/s leaves 14 % of the usable charge, under our 15 % target, and 9.5 m/s leaves 17 to 19 %. So 9.5 m/s is our first race speed. We go to 10 only after a full-distance run has been logged.

## 3. Build and fabrication

*[TEAM: this section must describe what you did, with dates and photographs. The text below is the plan. Change each "will" only when it is done.]*

### 3.1 Systems and sources

ASNE asks teams to show that no part of the drive is a kit. Each part has its own source.

| Part | Source | What we do to it |
|---|---|---|
| Motor | Flipsky 80100, 130 KV | mount on our own cooled plate |
| Controller | Flipsky 75100 | set limits, cool, protect |
| Shaft | [TEAM: supplier], 3/8 in 17-4PH bar | hardened, cut, drilled for the pin, threaded |
| Coupling, bearings, seal | Zoro, VXB, Nextpoint and Speedy Metals [TEAM: confirm] | fit in our own housing |
| Strut and rudder | plate and bar | cut and finished by [TEAM] |
| Propeller | aluminium blank | our shape, milled by [TEAM] |
| Drive battery | two Zeee 6S 8 Ah packs | fuse, disconnect, tray and straps are ours |
| 12 V battery | [TEAM: supplier], lithium iron phosphate | own fuse, own switch, isolation board of our design |
| Kill board | parts from Digi-Key | our circuit, hand-built |
| Hull | plywood, glass, epoxy | our design, stitched and glued |

### 3.2 Hull

Panels will be cut from 4 mm okoume, stitched with copper wire, glued with thickened epoxy and taped. The bottom gets 6 oz glass on both sides, the sides and deck 4 oz outside. Foam fills both sides along the length. An early layout with foam in the bow floated, but hung about 76 degrees nose up
when flooded, so we moved it. [TEAM: photos of each stage, hours, and one mistake with its repair.]

### 3.3 Drive line

[TEAM: how the strut was lined up, run-out measured on the shaft (limit 0.2 mm), offset at the coupling (limit 0.2 mm), and how the thrust block is held.]

### 3.4 Electrical and code

The wiring list has 100 wires. A program checks it against eight rules, for example that no copper path reaches the motor without passing the contactor. We planted seven mistakes and it found all seven. [TEAM: bench photographs, first power-up on a 1 A supply.]

Code is kept under version control. Each change runs through tests and the race simulator before it goes on the boat. [TEAM: number of tests that ran on the final version.]

### 3.5 Quality control

Two people check each step on a sheet: one does, one signs. Test records are in our repository, passed and failed alike.

## 4. Risk

### 4.1 Risks we removed by design

| Risk | What we found | What we changed |
|---|---|---|
| Motor cannot be stopped | the first kill board switched on for 0.1 s at plug-in | three parts resized; 105 single faults then tried in a model, none left both stop routes dead |
| Autopilot freezes with power on | thrust stayed on for 2.3 s | the permission pulse must keep changing; 0.57 s |
| Shaft whip | 8 mm shaft fails below race speed | thicker shaft, two supports |
| Propeller breaks | plastic fails in fatigue | aluminium |
| Porpoising | our own limit was read wrongly from a chart, 2 to 3 degrees too kind | corrected, wider hull, tabs |
| Fire from a short | blade fuses cannot break the current | class T and cartridge fuses |
| Sinks at an angle | foam in the bow left it hanging | foam along both sides |

Two of these were our own errors. We list them because finding them is what the checks are for.

### 4.2 Risks we control on race day

| Risk | How likely, how bad | Control | Who acts, when |
|---|---|---|---|
| Boat runs off | rare, severe | two stop routes, fence, chase boat with handheld | stop holder, at once |
| Person near the propeller | rare, severe | propeller off on land, cones, disconnect off | safety officer |
| Battery fire | rare, severe | bags, daily check, no wet pack reused | battery officer |
| GNSS drifts slowly | possible, moderate | track checked against the marks | stop holder |
| Weed | likely, moderate | shear pin, ten spares, "no way on" stop | launch crew |
| Rudder servo dies | rare, severe | roll cut-off, rudder check before launch, spare | pilot |
| Water on the kill board | possible, severe | three coats, sealed case, opened after each run | electrical lead |
| Motor hot | possible, moderate | power cut back at 85 C, off at 100 C, lower speed in the heat | pilot |
| Capsize in waves from the side | possible, severe | roll damping, power reduced at 30 degrees, wave limit, straps, recovery line | pilot, chase boat |
| Wind over the safe limit | possible, minor | careful set, or no launch | run lead |
| Launch takes over 5 minutes | possible, moderate | drilled sequence | launch crew |

The full register and failure tables are in our repository: `docs/06-risk-register.md`.

### 4.3 Real-world testing

*Half of the risk points are for this section. Today it is empty, because the boat is not built. Do not fill it from the simulator.*

| Test | Must reach | Predicted | Measured | Date, record |
|---|---|---|---|---|
| T-02 Stop by handheld, 20 times | 0.3 s | 0.14 s | [MEASURE] | |
| T-03 Handheld dead, 20 times | 0.7 to 1.0 s | 0.85 s | [MEASURE] | |
| T-06 GNSS lost, 10 times | 1.5 s | 1.0 to 1.2 s | [MEASURE] | |
| T-07 Highest voltage, full pack | 55.5 V | 50.4 V | [MEASURE] | |
| T-12 Winding after 6 min at race power | 100 C | under 100 C if the motor passes T-19 | [MEASURE] | |
| T-15, T-43 Vibration gap at race speed | 20 % | 28 to 35 % | [MEASURE] | |
| T-21 Downflooding height | 76 mm | 191 mm | [MEASURE] | |
| T-23 Swamped with payload | floats, 10 degrees | 1.9 degrees | [MEASURE] | |
| T-24 Upside down, battery stays | holds | [TEAM: after the anchor drawing] | [MEASURE] | |
| T-31 Bollard pull | 108 N | about 220 N | [MEASURE] | |
| T-40 Drag at 10 m/s | within 15 % | 142 N | [MEASURE] | |
| T-42 Turn radius at 6 m/s | 20 m | 20.5 m at 14 degrees of rudder, 16.6 m at the 20 degree limit | [MEASURE] | |
| T-44 No porpoising | dies out | dies out with tabs at 2 degrees | [MEASURE] | |
| T-47 Rudder pushes a tilted boat upright | 5 of 5 each side | works in simulation | [MEASURE] | |
| T-48 Roll in a wake at 8 m/s | under 25 degrees | about 21 N m/rad of stiffness | [MEASURE] | |
| T-49 Two supplies separate | over 1 megohm | 50 megohm | [MEASURE] | |
| T-51 Two miles, three in a row | under 45 min | 6:55 fast, 7:33 careful | [MEASURE] | |
| T-53 Launch | 5 min | none | [MEASURE] | |

[TEAM: for each test that failed, one paragraph: what happened, why, what you changed, what the repeat showed. Include photographs and one graph of predicted against measured drag.]

### 4.4 What still worries us

[TEAM: be honest. Today's list: roll in beam waves, shaft vibration in turns, motor resistance, no self-righting, slow GNSS drift, a dead or jammed rudder servo.]

## 5. What we learned

[TEAM: half a page in your own words. Include how AI tools were used and how you checked them.]

<!--END-->

## References

[TEAM: open and read each source before you cite it, and check the details.]

1. American Society of Naval Engineers, "Rules for PEP27 Workforce Development Competition (Autonomy Division)," 2026; and "PEP Office Hours," 14 Sep. 2026.
2. American Society of Naval Engineers, "Results from PEP26." https://www.navalengineers.org/PEP26
3. J. E. Manley, "Unmanned surface vehicles, 15 years of development," in *Proc. OCEANS 2008*, Quebec City, pp. 1-4. doi:10.1109/OCEANS.2008.5152052
4. T. I. Fossen, M. Breivik and R. Skjetne, "Line-of-sight path following of underactuated marine craft," *IFAC Proceedings Volumes*, vol. 36, pp. 211-216, 2003. [TEAM: check the author order; one index lists Breivik first.]
5. M. Caccia, M. Bibuli, R. Bono and G. Bruzzone, "Basic navigation, guidance and control of an unmanned surface vehicle," *Autonomous Robots*, vol. 25, no. 4, pp. 349-365, 2008. doi:10.1007/s10514-008-9100-0
6. D. Savitsky, "Hydrodynamic design of planing hulls," *Marine Technology*, vol. 1, no. 1, pp. 71-95, 1964.
7. T. Celano, "The prediction of porpoising inception for modern planing craft," *SNAME Transactions*, vol. 106, pp. 269-292, 1998.
8. M. W. C. Oosterveld and P. van Oossanen, "Further computer-analyzed data of the Wageningen B-screw series," *International Shipbuilding Progress*, vol. 22, no. 251, 1975.

The details of references 3, 4, 5 and 7 were checked against index records on 23 December 2026. The papers themselves were not read for this draft. Read them, or remove them and the sentences that lean on them.

## Rubric check (delete before use)

| Rubric line | Where | State |
|---|---|---|
| Background is clear, gives a reason for the design, proves it original (2) | 1 | needs the team's own reading |
| Hull matches propulsion and controls, with code, sums and simulation (6) | 2 | drafted |
| Each system described: storage, powertrain, code, controls, propulsion, propeller. Build and testing documented (4) | 2.3-2.5, 3 | **needs photographs and facts** |
| Risks removed and controlled (4 of 8) | 4.1, 4.2 | drafted |
| Real-world testing (4 of 8) | 4.3 | **empty** |

## Where each number comes from (delete before use)

| Number | File |
|---|---|
| Drag, size, mass | `pep/design.yaml`, `pep/cad/out/summary.json` |
| Power, torque, temperatures, propeller, motor choice, 500 boats | `engineering/validation/propulsion/report.md` |
| Race times, energy, line error | `software/pep/results/README.md`, `race.json`, `limit.json`, `montecarlo.json` |
| Flow simulation of the hull, strakes, tank comparison | `engineering/validation/cfd/report.md`, `STRAKES.md` |
| Faults | `software/pep/results/faults.json` |
| Stop times, shorts, 77 V, 105 faults | `engineering/validation/electrical/report.md` |
| Floating, flooding, righting | `engineering/validation/flooding/report.md` |
| Shaft, propeller fatigue, pin | `engineering/validation/structure/parts/21_pep_line.json`, `30_prop.json` |
| Roll in waves, early errors | `docs/03-design-log.md`, iteration 6 |
