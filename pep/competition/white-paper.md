> **DRAFT for the team to verify and rewrite.** Not submitted. Numbers are **simulated or calculated** unless marked MEASURE. The boat does not exist yet. Remove this box before use.
> Limit: 15 pages, title page not counted. This draft fills about 6 pages at 12 point, so there is room for photographs and test results.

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
aims to finish every time, then to win on speed. One motor turns one propeller directly. An autopilot steers. Two independent circuits cut the power. In our race simulation the boat finishes in 6 min 54 s with careful settings and
6 min 18 s with fast ones. In tests it finished in [MEASURE: two-mile time, test T-51].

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
| Drag at 10 m/s | hull 111 N + shaft, strut and rudder 25 N | 136 N |
| Useful power | 136 N x 10 m/s | 1,360 W |
| Shaft power | divided by propeller and hull efficiency, 0.71 | 1,923 W |
| Torque | 1,923 W / (3,978 rpm x 2 pi / 60) | 4.6 Nm |
| Battery power | plus motor and controller losses | 2,254 W |
| Energy for the race | from the race simulation | 238 Wh |
| Battery | 12 cells in series, 8 Ah | 355 Wh, 33 % left |

All of these are calculated. The drag below 6 m/s, where the boat climbs onto the plane, is an estimate. [MEASURE: drag at four speeds, test T-40] and [MEASURE: power against speed, test T-41] replace this table.

### 2.2 Hull matched to the propulsion

The hull is 2.20 m long with a chine beam of 0.42 m and a V of 20 degrees. We tried five versions on paper. Two lessons decided the shape.

*Too narrow fails.* Our third version had a 0.37 m beam and lower drag. It passed the published porpoising limits by half a degree. A model that follows the motion in time showed it bouncing from about 9.5 m/s, and rolling 54 degrees in a hard turn.
We went back to 0.42 m.

*Balance is a tuning tool.* The centre of gravity sits 0.72 m from the stern. Small tabs at the stern, 0 to 4 degrees, move the trim. One degree does the work of sliding the payload about 60 mm. The motor turns the propeller one way, so the boat leans the other way; the weight sits a few
millimetres to one side to balance it.

The mass is 38.1 kg with payload and 24.5 kg without, in CAD. We expect [MEASURE: mass, test T-20], because brackets and latches were added later.

| Hull check | Needed | Calculated | Measured |
|---|---|---|---|
| Water to downflooding point, loaded | 3 in / 76 mm | 201 mm | [MEASURE: T-21] |
| Buoyancy when full of water | over 1.25 times weight (our limit) | 1.68 times | [MEASURE: T-23] |
| Level when full of water | trim under 10 degrees | 2.2 degrees | [MEASURE: T-23] |
| Righting range with payload | over 90 degrees | 121 degrees | not tested |
| Rights itself when upside down | hoped for | **no** | [MEASURE: T-24] |

The boat stays upside down if it turns over. We could not fix that within the size and weight, so we strap the battery and payload for it, cut power at 60 degrees of roll, and plan how to recover it.

### 2.3 Propulsion

**Motor.** We compared five motors with the same thermal model. The race needs 1.9 kW for six minutes. The smaller motor we first chose would overheat. The Flipsky 80100 (130 rpm per volt) turns the propeller directly, with no belt. Its winding should reach 78 C with a
water-cooled plate and a fan (Fig. 1). If the real motor has the highest resistance anyone has reported, it reaches 102 C, over our 100 C limit. So we measure each motor on arrival: 19 milliohms per phase or less, or we race slower. Ours measured [MEASURE: T-19].

![Temperatures](../../engineering/validation/propulsion/figs/thermal.png)

*Fig. 1. Calculated temperatures during the race.*

**Propeller.** Three blades, 130 mm diameter, 1.30 pitch ratio. We searched 90 shapes and checked the result with two methods, the B-series and our own lattice code. They agree on speed within 1.5 % at race speed. The model says it will show some cavitation near the blade root because the shaft is inclined, so we inspect for pitting.
Printed plastic blades break after too few turns (safety factors of 0.2 to 0.6 where 2 is needed), so the blade is cut from 6061 aluminium by [TEAM: shop].

**Shaft.** This was our worst first design. An 8 mm shaft would whip near 2,700 rpm, and the race runs near 4,000. We changed to a stainless shaft (17-4PH) of [TEAM: 10 mm or 3/8 in; the CAD and the parts list differ today] held at the strut and at the hull (Fig. 2). At race speed the closest vibration mode is 24 to 29 % away, depending on that choice, from the rate at which blades pass the hull. In turns it is only 5 % away. The
model says the shaft survives that, and we pass through quickly. We measure it with an accelerometer before any fast run: [MEASURE: T-15 and T-43].

![Shaft modes](../../engineering/validation/structure/figs/pep_driveline_modes.png)

*Fig. 2. Calculated vibration modes of the shaft line.*

**Weed.** A jammed propeller would put 134 Nm into a shaft that yields at 86. A 3 mm brass pin breaks first at about 15 Nm. We carry ten.

### 2.4 Electrical system

The battery is two 6-cell packs in series, 50.4 V when full, under the 55.5 V rule. All battery current passes one class T fuse of 80 A placed between the packs, then a rotary switch on deck, then the contactor. A dead short would draw up to 3,600 A. Common blade fuses can break only 1,000 A, which is why we changed them.

**Second voltage system.** Radios, autopilot, servo and pump run on 12 V. A converter makes it from the main pack. *[TEAM: the FAQ asks how judges can verify that the two systems are not connected. In the present design they share a negative. Agree the answer with ASNE, change
the design if needed, and describe the check here: which two points, which meter, what reading.]*

**No part passes 55.5 V.** One setting could break this. If the controller brakes the motor when the contactor opens, the model shows 77 V. Braking and recharging are set to zero and read back before every run. Measured peak: [MEASURE: T-08].

### 2.5 Autonomous control

An ArduRover autopilot holds the route. A script on the same board runs the race: it sets the speed for each straight, slows for each mark, rounds it on a 15 m circle and speeds up again. A second script only watches. It compares GNSS position with
speed and compass, counts satellites, watches battery and course, and gives the kill board permission to stay on. The permission is a pulse that must change every 0.4 s. A frozen computer cannot fake it.

**Simulation.** We run the real autopilot program against a model of the boat, with 8 m/s wind, 0.4 m/s of cross current and noisy GNSS (Fig. 3).

| | Careful settings | Fast settings |
|---|---|---|
| Two miles | 6:54 | 6:18 |
| Distance from the line, typical and worst | 0.8 and 1.9 m | 0.8 and 2.2 m |
| Slowest in turns | 5.0 m/s | 5.5 m/s |
| Energy | 210 Wh | 238 Wh |

![Race](../../software/pep/results/race.png)

*Fig. 3. Simulated race tracks. Both come from `race.json`.*

**Rule 18.** We injected 19 faults at race speed. Lost, jammed or denied GNSS opens the contactor in 1.2 to 1.3 s, and the boat coasts to walking pace in about 40 m. A sudden jump is caught in under 1 s. **A slow drift is the weak spot:** at half a metre per second it took 18 s and
220 m to notice. A person with the stop handheld in the chase boat covers that case. For the judges we have a switch that denies GNSS on demand. Measured: [MEASURE: T-06].

**Tuning limits.** Full rudder at 10 m/s would roll the boat past 55 degrees in our model, so the allowed rudder angle shrinks as speed grows.

**Will a real boat match?** We built 500 virtual boats with random errors in drag, motor, battery and propeller. All but one reached 10 m/s. At 10 m/s, 94 % finished within every limit. At 9.5 m/s, 98 % did. The careful set runs at 9 m/s.

## 3. Build and fabrication

*[TEAM: this section must describe what you did, with dates and photographs. The text below is the plan. Change each "will" only when it is done.]*

### 3.1 Systems and sources

ASNE asks teams to show that no part of the drive is a kit. Each part has its own source.

| Part | Source | What we do to it |
|---|---|---|
| Motor | Flipsky 80100, 130 KV | mount on our own cooled plate |
| Controller | Flipsky 75100 | set limits, cool, protect |
| Shaft | [TEAM: supplier], 17-4PH bar | cut, drill for the pin, thread |
| Coupling, bearings, seal | Zoro, VXB, Nextpoint and Speedy Metals [TEAM: confirm] | fit in our own housing |
| Strut and rudder | plate and bar | cut and finished by [TEAM] |
| Propeller | aluminium blank | our shape, milled by [TEAM] |
| Battery | two Zeee 6S 8 Ah packs | fuse, disconnect, tray and straps are ours |
| Kill board | parts from Digi-Key | our circuit, hand-built |
| Hull | plywood, glass, epoxy | our design, stitched and glued |

### 3.2 Hull

Panels will be cut from 4 mm okoume, stitched with copper wire, glued with thickened epoxy and taped. The bottom gets 6 oz glass on both sides, the sides and deck 4 oz outside. Foam fills both sides along the length. An early layout with foam in the bow floated, but hung 78 degrees nose up
when flooded, so we moved it. [TEAM: photos of each stage, hours, and one mistake with its repair.]

### 3.3 Drive line

[TEAM: how the strut was lined up, run-out measured on the shaft (limit 0.2 mm), offset at the coupling (limit 0.2 mm), and how the thrust block is held.]

### 3.4 Electrical and code

The wiring list has 78 wires. A program checks it against eight rules, for example that no copper path reaches the motor without passing the contactor. We planted seven mistakes and it found all seven. [TEAM: bench photographs, first power-up on a 1 A supply.]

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
| Water on the kill board | possible, severe | three coats, sealed case, opened after each run | electrical lead |
| Motor hot | possible, moderate | power cut back at 85 C, off at 100 C, lower speed in the heat | pilot |
| Capsize | possible, severe | rudder limit, straps, recovery line | chase boat |
| Wind over the safe limit | possible, minor | careful set, or no launch | run lead |
| Launch takes over 5 minutes | possible, moderate | drilled sequence | launch crew |

The full register and failure tables are in our repository: `docs/06-risk-register.md`.

### 4.3 Real-world testing

*Half of the risk points are for this section. Today it is empty, because the boat is not built. Do not fill it from the simulator.*

| Test | Must reach | Predicted | Measured | Date, record |
|---|---|---|---|---|
| T-02 Stop by handheld, 20 times | 0.3 s | 0.14 s | [MEASURE] | |
| T-03 Handheld dead, 20 times | 0.7 to 1.0 s | 0.85 s | [MEASURE] | |
| T-06 GNSS lost, 10 times | 1.5 s | 1.2 to 1.3 s | [MEASURE] | |
| T-07 Highest voltage, full pack | 55.5 V | 50.4 V | [MEASURE] | |
| T-12 Winding after 6 min at race power | 100 C | 78 C | [MEASURE] | |
| T-15, T-43 Vibration gap at race speed | 20 % | 29 % | [MEASURE] | |
| T-21 Downflooding height | 76 mm | 201 mm | [MEASURE] | |
| T-23 Swamped with payload | floats, 10 degrees | 2.2 degrees | [MEASURE] | |
| T-24 Upside down, battery stays | holds | factor over 3 | [MEASURE] | |
| T-31 Bollard pull | 101 N | about 220 N | [MEASURE] | |
| T-40 Drag at 10 m/s | within 15 % | 136 N | [MEASURE] | |
| T-42 Turn radius at 6 m/s | 15 m | 14.9 m | [MEASURE] | |
| T-44 No porpoising | dies out | [TEAM: add when the motion study is published] | [MEASURE] | |
| T-51 Two miles, three in a row | under 45 min | 6:54 | [MEASURE] | |
| T-53 Launch | 5 min | none | [MEASURE] | |

[TEAM: for each test that failed, one paragraph: what happened, why, what you changed, what the repeat showed. Include photographs and one graph of predicted against measured drag.]

### 4.4 What still worries us

[TEAM: be honest. Today's list: the turn radius has 1 % in hand, shaft vibration in turns, motor resistance, no self-righting, slow GNSS drift.]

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
| Race times, energy, line error | `software/pep/results/race.json`. **The table in that folder's `README.md` is older (5:50 and 190 Wh) and used a lower drag** |
| Faults | `software/pep/results/faults.json`; also made with the older design file |
| Stop times, shorts, 77 V, 105 faults | `engineering/validation/electrical/report.md` |
| Floating, flooding, righting | `engineering/validation/flooding/report.md` |
| Shaft, propeller fatigue, pin | `engineering/validation/structure/parts/20_pep_drive.json`, `30_prop.json` |
| Early errors | `docs/03-design-log.md` |
