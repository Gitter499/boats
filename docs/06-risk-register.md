# Risk register and failure analysis

**Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.

Written 23 December 2026, before any part was bought. Review it every Friday and after every test that fails.
Likelihood and consequence are **our judgement**, not measurements. Simulated results are named as such. Residual risk is what we expect *after* the action works.

**Likelihood:** 1 rare, 2 unlikely, 3 possible, 4 likely, 5 almost certain. **Consequence:** 1 nuisance, 2 lost day, 3 lost points or part, 4 lost event or boat, 5 injury or whole programme.
Score is the product. **15 or more: act now. 8 to 14: act before the gate. Under 8: watch.**

## What is weakest, said plainly

1. **We are not entered in either event**, both deadlines have passed, and another University of Pittsburgh team already holds a RoboBoat place.
2. **The rules on student work may not allow how this was made.** Design, code and documents were drafted largely with AI tools. The 2026 RoboNation code of conduct says
   products are "solely the creation of student participants' own efforts, ideas, and designs". Ask before submitting anything.
3. **Fifty-seven days, no hull, no water test, and winter.** If the proof of readiness is due on 13 January we miss it.
4. **Two boats is one too many for a small new team.** One boat finished beats two half-built. The cheapest risk reduction in this table is to drop one.
5. **Monongahela may roll over.** At 10 m/s in 0.10 m beam chop, 2 to 3 of 8 simulated runs capsize without roll damping. With damping, now programmed, no simulated race capsized, but the largest roll was 41 degrees and power opens at 45. None of it is proven on water. Other thin margins:
   winding temperature above the limit if the motor is a poor one, trim 0.35 degrees from the porpoising limit against our own 0.5, shaft mode 9 to 16 % from blade rate in turns, and no maker booked for the propeller.
6. **Perception has never seen a photograph.** Every RoboBoat task rests on it.

## Programme risks

| ID | Risk | L | C | Score | Mitigation | Owner role | Trigger to act | After |
|---|---|---|---|---|---|---|---|---|
| P1 | Entry refused by RoboNation or ASNE | 4 | 5 | **20** | Write first. Spend nothing before a written yes. Options in `docs/04-schedule.md` | Team lead | No reply by 5 January: phone. No yes by 12 January (RoboBoat) or 22 January (PEP): stop that boat | 4 x 2 |
| P2 | AI-assisted work breaks a conduct or originality rule, or students cannot defend the design to judges | 3 | 5 | **15** | Ask both organisers in writing. Students redo the key calculations by hand, rewrite every text, and state the help openly | Team lead, advisor [TEAM: name] | Before any submission. Any student who cannot explain their part in two minutes | 2 x 4 |
| P3 | Proof of readiness due before the boat floats | 4 | 4 | **16** | Ask for the date. Plan for 5 February. If it is 13 January, ask to attend with documents only | RoboBoat lead | RoboNation's answer | 3 x 3 |
| P4 | Too few people or hours for two boats | 4 | 4 | **16** | Name leads per boat. Weekly hours count. Drop one boat at Gate 1 if fewer than [TEAM: number] active | Team lead | Two weekly targets missed in a row | 2 x 3 |
| P5 | No open water in winter | 4 | 4 | **16** | Pool for float, thrust and stop tests. Look for open water now. Travel south early | Test lead | No booking by 11 January | 3 x 3 |
| P6 | Thrusters late from Shenzhen (5-20 days) | 3 | 4 | 12 | Order the day of the yes. Price a US-stock spare plan. Test everything else with dummy loads | Purchasing | Not in the USA by 18 January | 2 x 3 |
| P7 | No machine shop for propeller, strut, rudder, shaft end | 4 | 4 | **16** | Ask for a slot this week. Get an outside quote. Backup propeller: 316L print, for low speed only | PEP lead | No slot by 22 January | 2 x 4 |
| P8 | Money: travel is not in the budget | 4 | 3 | 12 | Parts and the entry fee use almost all of the $10,000 (`bom/out/summary.md`). Get travel quotes before Gate 1. New PEP teams were offered $7,000 with sign-up; do not count on it | Treasurer | Travel quote over what is left | 2 x 3 |
| P9 | Rules change: no 2027 RoboBoat handbook found, 2026 rules used for safety and vehicle | 4 | 3 | 12 | Read the 2027 text on the day it appears. Compare line by line with `docs/01-requirements.md` | RoboBoat lead | TeamTime #2, 14 January | 3 x 2 |
| P10 | Makerspace opens late, or bans resin, dust or lithium charging | 3 | 4 | 12 | Written permission and opening date this week. Second place for lamination [TEAM: place] | Build lead | Not open on 4 January | 2 x 3 |
| P11 | Wrong parts ordered from a list with known errors | 4 | 3 | 12 | Close the open items of both design-issue lists first. Second person reads each order | Purchasing | Any order before the lists are closed | 1 x 3 |
| P12 | Confused with Pitt's existing teams | 3 | 3 | 9 | State it in each message, on the website and in both papers. Agree a distinct name | Team lead | Any mail addressed to the wrong team | 1 x 3 |
| P13 | Exams and classes collide with the build | 4 | 2 | 8 | Put class deadlines in the plan [TEAM] | Team lead | | 3 x 2 |

## Rule gaps found while writing

These need an answer from the organisers or a change in the design. The owner decides; nothing was changed here.

| # | Gap | Why it matters | What to do |
|---|---|---|---|
| G1 | **PEP separate 12 V system: closed on paper.** It now has its own battery and shares no conductor with the 50 V packs | The [PEP FAQ](https://www.navalengineers.org/Education/Promoting-Electric-Propulsion-PEP) wants the paper to show how judges can verify it | Measure over 1 megohm (T-49). Never plug one laptop into the motor controller and the autopilot at once: the USB cables join the two sides |
| G2 | **No charging on site.** One slow and one fast run need about 450 Wh in simulation; a pack set holds 355 | ASNE's slides offer second runs only to teams with "extenuating conditions", if time is left | Plan for **one** run. A second pack set is on the parts list |
| G3 | **The cart must have a solid handle, be under 36 in wide and sink** (RoboBoat 2026, 3.1.1) | Deployment uses it every time | The parts list now has a garden cart. **Check in water that it sinks with its bunks** |
| G4 | **PEP voltage peaks.** With motor braking left on, a stop pushes the bus to 77 V. With it off, 60 V for 26 microseconds at one contactor terminal while it breaks 80 A (both calculated). Steady maximum 50.4 V | Rule 10 is 55.5 V, and the FAQ says "at any point" | Read the settings back before every run (T-08). Tell ASNE about the short peak and ask |
| G5 | **RoboBoat packs hold 148 Wh each** and PEP packs 178 Wh each | The [FAA](https://www.faa.gov/hazmat/packsafe/lithium-batteries) allows spares of 101-160 Wh on passenger flights only with airline approval, two per person, and lists none above 160 Wh | Drive. Do not fly with these packs |
| G6 | **Batteries may not be changed with the boat in the water** (RoboBoat 2026, 5.2.2) | The pit crew might try | On the checklist |

## Technical risks

| ID | Boat | Risk | Evidence | L | C | Score | Mitigation | Owner role | Trigger | After |
|---|---|---|---|---|---|---|---|---|---|---|
| T1 | M | Driveline does not go together or line up. The first drawings could not be assembled; the current ones are corrected but never tried | `pep/docs/design-issues.md`, open items | 3 | 4 | 12 | Dry-fit with printed parts. Measure motor and coupling before cutting | PEP lead | Any part that needs force | 2 x 3 |
| T2 | A | Real buoys and lamps are not recognised | Recall 0.91 on **drawn** images only | 4 | 4 | **16** | Early camera days (T-37). Tune colours on site. Use the shared data set. Do Safe Passage first | Autonomy lead | Recall under 0.85 at 10 m | 3 x 3 |
| T3 | M | **Boat rolls over in beam chop above 8 m/s** | 2 to 3 of 8 simulated runs at 10 m/s in 0.10 m beam chop, without damping. Roll stiffness about 32 N m/rad from tank data (`docs/03-design-log.md`, iteration 6). Damping and guard are programmed and simulated, not tested | 4 | 5 | **20** | Rudder roll damping, sign checked on the bench (T-47). Throttle shut past 30 degrees, then 6 m/s; contactor open at 45. No race above 8 m/s of mean wind (fast set 6). Heel test under way (T-48). Speed table by wave height on sheet 5. By hand no full stick above 6 m/s. Side balance checked at the dock before every run. Simulated full rudder with 2 kg off centre: 29 degrees peak (best estimate), 45 (worst case). A 20 m race turn in 0.10 m chop with 2 kg off centre: 40. With 5 kg off centre the worst case capsizes at 10 m/s (`engineering/validation/seakeeping/FADE.md`, `report.md`) | PEP lead | Any roll over 25 degrees; chop over the limit | 2 x 4 |
| T4 | M | Shaft or strut vibration breaks the driveline | 9 to 16 % from blade rate in turns, need 20 %. 12 m/s not cleared: fatigue factor 1.28 against 2 | 3 | 4 | 12 | Wet spin test first. Controller limit 4,380 rpm. Pass quickly through the bad speed | PEP lead | A peak inside 20 % of blade rate at race speed | 2 x 3 |
| T5 | M | Motor overheats | 111 C at 10 m/s if resistance is high; limit 100 (`docs/08-validation.md`) | 3 | 4 | 12 | Measure resistance on arrival. Cut power back from 85 C. Race at 9.5 m/s first | PEP lead | Over 35 mohm line to line | 2 x 3 |
| T6 | M | Cannot make the turns | Race turns are 20 m. The model turns in 20.5 m at 14 degrees of rudder and 16.6 m at the 20 degree limit, so some rudder is left to damp roll | 3 | 3 | 9 | Slow to 5 m/s in turns. Test at the tiller with a spring scale | Autonomy lead | Radius over 20 m at 6 m/s | 2 x 2 |
| T7 | A | Pylon or hard point tears the hull | The first design failed: hull factor 0.71 (needs 1.5) in a strike, hard points 0.60-0.71 (need 3). The CAD was changed on 23 December | 3 | 3 | 9 | Build it as changed: bottom hard points, nylon break-away screws, larger deck blocks, 20 x 40 beams. Prove it in T-18 | RoboBoat lead | Any crack in T-18 | 2 x 2 |
| T8 | A, M | Water on the kill board disables the handheld stop or closes the contactor | Bare board fails in simulation. **The one cause that defeats both channels** | 3 | 5 | **15** | Three coats, both sides. T-10 before any float. Look inside after every run | Electrical lead | Any water in a case | 1 x 5 |
| T9 | A | Computer overheats in Florida sun | 92 C at full load, limit 80 | 3 | 3 | 9 | White cases, fan, cap at about 8 W, heat path to the wall | Electrical lead | Over 75 C on the bench | 2 x 2 |
| T10 | A | Not enough thrust in strong wind | 71 % of maximum at 8 m/s; with one thruster out some headings cannot be held | 3 | 3 | 9 | Point the bow into wind. Skip docking above 8 m/s | RoboBoat lead | Wind over 8 m/s | 2 x 2 |
| T11 | M | Pack runs flat or sags | Two miles leave 14 % of usable energy at 10 m/s (target 15), 17 to 19 % at 9.5. With more drag, an aged pack and more resistance together, 10 m/s falls 20 % short | 2 | 4 | 8 | New warm pack, 9.5 m/s, log every run | PEP lead | Under 15 % of usable energy left in T-51 | 1 x 4 |
| T12 | M | Weight has no margin | 41.8 kg in CAD against a limit of 42.0 (`pep/design.yaml`) | 4 | 3 | 12 | Weigh every part. Do not cut foam | PEP lead | Over 42.0 kg | 3 x 2 |
| T13 | A, M | A model is wrong (drag, wake, heat) | Flow simulation is within 7 % on planing drag but 14 % low on a slow hull; motor data from one forum post; several benchmark cases fail | 4 | 2 | 8 | This is what the test plan is for | Test lead | Any result off by more than the pass line | 2 x 2 |

| T14 | A | **Real runs do worse than simulated ones** | Simulated: 94 to 100 % per Core task, 109 of 120 full runs at 3 to 9 m/s wind (`software/sim/results/montecarlo.md`). The simulator is our own and its world is easy | 4 | 3 | 12 | Core first. Bank Safe Passage, then add one task at a time. Skip docking above 8 m/s | Autonomy lead | Under 7 of 10 at Core on the lake | 3 x 2 |
| T15 | A | The start program for the real boat is new and has only run in simulation | `software/helm/run.py`, `software/README.md` | 3 | 3 | 9 | Run it on the bench on the real computer, then `--check` before each launch | Autonomy lead | Not running on the bench by 22 January | 2 x 2 |

## Safety risks

| ID | Risk | L | C | Score | Mitigation | Owner role | Trigger | After |
|---|---|---|---|---|---|---|---|---|
| S1 | **Someone in cold water.** Winter tests from a dock or kayak | 3 | 5 | **15** | Life jackets on all on or near the water. Pennsylvania requires them from 1 November to 30 April on boats under 16 ft and any kayak ([PFBC](https://www.pa.gov/agencies/fishandboat/boating/regulations/cold-weather-life-jacket)). Two-person rule, throw line, no wading alone, stop below [TEAM: agreed water temperature] without dry suits | Safety officer | Ice, wind over 8 m/s, or fewer than three people | 2 x 5 |
| S2 | **Lithium fire** in charging, transport or after a crash or flood | 2 | 5 | 10 | `docs/07-operations.md`, sheets 7 and 8. Never unattended. Wet packs out of use | Battery officer | Swelling, heat, smell, dent, water inside | 1 x 5 |
| S3 | **Propeller injury.** PEP's propeller is bare metal at about 4,000 rpm | 2 | 5 | 10 | Propeller off on land. Two cones and a call when powered. Disconnect off before hands go near | Safety officer | Anyone within 2 m with the disconnect on | 1 x 5 |
| S4 | **Runaway boat** hits a person: 41.8 kg at 10 m/s carries about 2.1 kJ | 2 | 5 | 10 | Two stop channels, geofence, clear water, stop handheld is one person's only job | Stop holder | Swimmers or boats inside the fence | 1 x 5 |
| S5 | Shock or burn from the 50 V pack; a dead short is 2-3.6 kA (calculated) | 2 | 4 | 8 | Fuse between packs, covered terminals, insulated tools, no rings, one hand rule | Electrical lead | Any bare terminal | 1 x 4 |
| S6 | Resin, dust and solvent harm | 3 | 3 | 9 | Respirators, gloves, ventilation. No solvent on skin. Rags laid flat outside | Build lead | Rash or headache: stop | 1 x 3 |
| S7 | Lifting 41.8 kg | 3 | 2 | 6 | Payload out first: two people, 14 kg each | Launch lead | | 1 x 2 |
| S8 | Tired driving to Florida and back | 3 | 5 | **15** | Two days each way, two drivers per vehicle, no night driving after a contest day | Travel lead | Any driver under seven hours of sleep | 1 x 5 |

## Failure analysis: Allegheny

Effects and times for electrical rows come from the simulated fault injection in `engineering/validation/electrical/report.md`: 105 single faults on this boat, none left both stop channels dead.
**R** is residual risk: L low, M medium, H high.

| Component | Failure | Effect | How we notice | Mitigation | R |
|---|---|---|---|---|---|
| Contactor | Welds shut | STOP and red button still block the throttle; thrust off in 0.36 s | Receiver shows WELDED 10 s after a stop and will not arm | Second channel; spare relay | L |
| Contactor | Will not close, wire off | No thrust | Will not arm | Spare; wire check | L |
| Contactor | Opens an arc: no published dc rating for this part | Contact wear, later weld | Inspect after 20 stops | Replace before Sarasota | M |
| Coil return wire | Chafed to ground | Contactor stays closed; throttle gate stops the boat; red button still opens it | Closes by itself at power-up; TEST A and B fail | Daily test, sleeving | L |
| Kill board | **Wet** | May close the contactor; handheld STOP may fail | Click at power-up | Coating, dry case, T-10 | **M** |
| Kill board | Transistor or gate shorted | Other channel opens in 0.15 s | TEST A or B fails | Daily test | L |
| Handheld | Battery flat, crash, out of range | Power off in 0.86 s, stays off | Handheld display | Rule met by design; spare handheld kept **off** | L |
| Red button | Cable shorted | Handheld still opens; second contact blocks throttle | Button test | Daily test | L |
| Pack fuse | Blows | One pack carries on, or no power | Voltage log | Spare links | L |
| One thruster | Dies or jams | Slower; cannot hold every heading at 8 m/s wind | Heading error, current log | Bow to wind; spare thruster and controller | M |
| Thruster pylon | Struck | Breaks; as first drawn it tears the hull | Visual | Nylon screws, hard point, cord | M |
| Hull skin | Cut or cracked | Foam stays afloat: 3.4 times its weight with both hulls soaked | Weigh the boat | Repair kit | L |
| Frame corner | Lifted or towed by one side | As first drawn, frame twists 55 mm | Slip marks | 20 x 40 beams, four hard points, bridle to U-bolts on both ends of the front crossbeam | M |
| Camera | Glare, spray, blur, wrong colour | Misses or misreads objects; strike or wrong side | Live view, saved frames | Hood, window coating, on-site colour tuning | **H** |
| Computer | Overheats or crashes | Steering orders expire after 0.5 s and thrust goes to zero; the guard script shuts the pump after 2 s | Lamp turns amber, log | Cooling, restart at the dock only | M |
| GNSS | Jumps or drifts by metres | Wrong place reports; poor docking | Position jump check | Camera map for local work; no correction data (rule) | M |
| Compass | Turned by motor current | Crab, circling | Heading against course | Calibrate on water, twist leads | M |
| Autopilot | Resets | Thrust to zero | Lamp | Spare autopilot, saved settings | L |
| RC link | Lost | Zero thrust | Link display | Failsafe tested daily | L |
| Thruster duct | Finger, line or weed gets in: ducted, **no guard fitted** | Injury, jam | Visual | Hands off until both packs are unplugged; optional grille | M |
| Tasking from RoboCommand | 2027 message format is not published | Boat can report in the 2026 format, but **cannot yet receive delivery orders or rally points** | Interop test T-54 | Add the 2027 format the day it appears | **H** |
| RoboCommand link | Lost | Reports late or missing | Shore screen | Messages kept and resent; mission goes on | M |
| Case lid or gland | Leaks | Electronics lost | Water inside | Drip loops, moisture indicator, no floor holes | M |
| Boat | Capsizes: gust over 22 m/s, or heeled over 68 degrees (calculated) | Lost for the day | Visual | Not left afloat in gusts over 17 m/s | L |
| Pump | Stuck on, or wrong target | Lost water, points; stopped by a kill | Visual | Script shuts it; range limit | L |

## Failure analysis: Monongahela

| Component | Failure | Effect | How we notice | Mitigation | R |
|---|---|---|---|---|---|
| Contactor | Welds shut | Throttle gate stops thrust in 0.39 s | WELDED message | Second channel; disconnect on deck | L |
| Kill board | **Wet** | As above | Click at power-up | Coating, T-10 | **M** |
| Motor controller | **Braking left on**, then contactor opens | Bus to 77 V; controller and clamp destroyed; breaks rule 10 | Settings read-back | Read back before each run, T-08 | **M** |
| Main fuse | Blows | Boat dead, floats | No voltage | Spare, tow line | L |
| Autopilot | Hangs with outputs frozen | Power off in 0.57 s | Log | Moving permission pulse | L |
| Supervisor script | Stops | Power off in 0.52 s | Log | Same | L |
| GNSS | Lost, jammed, jumps | Contactor opens in about 1 s (2 s for few satellites); boat runs on up to 36 m | Lamp, handheld | Clear run-off, rule 18 demonstration | L |
| GNSS | **Drifts slowly (0.5 m/s)** | Not noticed for 18 s, 220 m run | Track against the marks | Chase boat, stop holder | **M** |
| Compass | 60 degrees out | Kill in 1.1 to 3.9 s | Log | Pre-race check compares it with the course | L |
| Cooling water | **Blocked** | No alarm and no stop in simulation; motor heats | Winding temperature | Derate from 85 C, cut at 100 C; look for the outlet stream | **M** |
| Rudder or servo | Dead servo or broken wire | **Not detected directly: the autopilot gets no rudder feedback.** No steering and no roll damping; the boat usually runs on for 60 to 110 m, and up to 280 m if the rudder happens to be straight: then only the fence stops it. With thrust left on in beam chop, 1 of 6 simulated runs capsized (2 of 6 in an earlier batch: chance, not progress) | Rudder sweep before launch; first wrong turn | Stop holder presses STOP at the first wrong turn; 100 m clear beyond the fence. Power reduced at 30 degrees: with a cut there none of 6 capsized, highest roll 66 degrees. Simulated at race speed: contactor open after 6 to 13 s in most runs. Jammed hard over: 60 to 70 degrees of roll. Spare servo | **H** until T-47 passes |
| Rudder servo supply | Fails | Servo limp; contactor opens in 0.31 s | Launch check: pull fuse F5 | Permission pulses stop with the supply | L |
| 12 V battery, fuse or switch S2 | Lost | Coil, receiver and throttle die together: off in under 0.2 s | Nothing lights up | Charge it with the main packs; no arming under 12.8 V | L |
| Insulation between 12 V and 50 V | Breaks in one place | Nothing changes, and nobody notices; a second break joins the two | Ohm check T-49 | Measure before each event; never two USB cables at once | L |
| Rudder stock | Bends (12 m/s) | No steering | Visual | 17-4PH with certificate; 10 m/s limit | L |
| Propeller | Weed or strike | Shear pin breaks at 13.8 to 15.8 Nm (one study; another says up to 17.5); kill in 10.9 s (simulated) | No speed, high rpm | Break three on the bench (T-16); ten spares; new coupling spider after any jam | M |
| Propeller | Blade cracks | Vibration, shaft damage | Dye check | Metal only, never printed plastic | L |
| Shaft | Resonance | Fatigue at the strut | Accelerometer | T-15, T-43, speed cap | M |
| Thrust web | Glue lets go under 260 N | Shaft moves forward into the motor | Dry fit, paint marks | Glass tape on both faces, a hold point in the build manual | M |
| Motor | Winding too hot | Magnet or insulation damage, lost race | Sensor | T-19, lower speed | M |
| Tail cone | Unscrews | Propeller lost | Pre-run check | Split pin (issue A8) | M |
| Shaft seal | Leaks | 5 L of water costs 13 % of stability, 20 L 57 % | Bilge check | Pump, inspect after each run | M |
| Hatch | Opens or leaks | Boat fills; still floats at 1.52 times its weight (calculated) | Visual | Eight draw latches and a seal, checked before launch | M |
| Hull bottom | Slam at 12 m/s in 0.15 m chop | Below the factor of 2 | Crack, soft spot | Stay at or under 10 m/s; slow in chop | M |
| Tow strop | Snatch on tow | Strop or bow block tears out | 1,250 N pull test, T-30 | Tube through a glued block, rope strop, steel ring; new rope each season | M |
| Battery | Chafed or crushed against a metal edge | **Fire** | Gap check at each fitting | Tray and strap; anchor drawing to be finished | M |
| Boat | **Capsizes in beam chop** | **Stays upside down** | Roll angle, visual | Roll damping, power reduced at 30 degrees, contactor open at 45, wave limit, recovery line, straps | **H** until T-47 and T-48 pass |
| Payload | Shifts | 8.1 degrees of heel for 5 kg moved 0.14 m | Visual | Tray and strap, checked at the dock | L |

## Top ten actions

1. Send the two messages (P1, P2, P3).
2. Decide one boat or two at Gate 1 (P4).
3. Close the open design issue for a part before buying or cutting that part (T1, P11).
4. Find a machine-shop slot (P7).
5. Find winter water (P5) and set the cold-water rule (S1).
6. Coat and mist-test the kill boards (T8).
7. Close the open items in both design-issue lists (`pep/docs/design-issues.md`, `roboboat/docs/design-issues.md`).
8. Take the first real camera images as soon as a camera and a red ball exist (T2).
9. Prove roll damping and the roll cut-off on the bench and on the water (T3).
10. Get real travel quotes (P8, S8).
