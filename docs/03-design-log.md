# Design log

One entry per design iteration: what changed, the evidence, and what we got wrong. Numbers marked *fast model* come from
textbook methods (Savitsky, Michell, B-series); *CFD*, *FEA* and *dynamics* come from the tracks in `engineering/validation/`.

## Iteration 1: first closed baseline

- RoboBoat 1.52 m catamaran, PEP 2.00 m monohull, 0.45 m chine beam, 14° deadrise.
- Both close on mass, volume, thrust and budget with textbook methods only. Not validated.

## Iteration 2: optimizer pass

- **RoboBoat 1.52 → 1.78 m.** Propulsive power down 14%, pitch stiffness up 70% (*fast model*). The 6 ft box allows 1.829 m; the rest is margin for tow eyes.
- **RoboBoat stern widened to 95%** of full beam: more pitch stiffness at no drag cost in the fast model. CFD to check the immersed transom.
- **PEP 2.00 → 2.20 m**, beam 0.43 m, deadrise 17°.
- **PEP mass corrected from 35.5 to 37.7 kg.** Shell mass is now computed from panel area and laminate instead of guessed.
- **PEP drag at 10 m/s** is about 60% bottom friction, 19% appendages, 15% induced, 6% air. The outline of the hull barely matters; trim and running gear do.

### Error found: porpoising limit

The first porpoising limit was read wrongly from Savitsky's chart and was 2-3° too generous, so iteration 2 looked safe with more
than 3° of margin when it really had none (-0.02° at 9.7 m/s). The dynamics track found it. The code now returns the lower of the
digitised Savitsky curves and Celano's 1998 fit, with a regression test against published points.

A sign error in the static-trim solver was found the same way (6-15% error in trim, small effect on both boats). It is now tested
against the exact box-barge solution.

## Iteration 3: narrower deep V (rejected)

- With the correct limit the optimizer moved the PEP hull to a 0.37 m chine beam, 20° deadrise, 35.8 kg, centre of gravity 0.72 m from the transom.
- It passed the published porpoising limits by 0.5°, but the nonlinear time-domain model (*dynamics*) porpoised from about 9.5 m/s.
- Propeller torque heeled it about 10° at 10 m/s, and a full-rudder step reached 54° of roll with the weight 20 mm off centre.
- Flooded, the bow foam left it hanging 80° bow-up with only 1.21 times its weight in buoyancy.

## Iteration 4: wider again, foam moved, tabs added

- PEP chine beam 0.42 m, deadrise 20°, centre of gravity 0.70 m from the transom. Static GM about 0.19 m against a 0.16 m minimum set by the turning study.
- Adjustable transom tabs, 0-4°. One degree does the work of moving the payload about 60 mm.
- Weight sits 6 mm to starboard to counter propeller torque.
- Foam moved from the bow to both sides, full length.

### Error found: port and starboard were swapped in CAD

The CAD frame is right-handed with x forward and z up, so +y is port. We had labelled it starboard. Harmless on a symmetric hull, but
it would have put the torque-balancing weight on the wrong side. Names, comments and layouts are corrected. The software keeps the
usual north-east-down convention (y to starboard) and never reads CAD coordinates.

## Iteration 5: running gear, structure and electronics

The outside shape of both hulls is unchanged from iteration 4 and frozen for the CFD campaign.

**PEP running gear.** The first shaft line would have failed.

| Part | Before | Now | Why |
|---|---|---|---|
| Motor | 63100 | Flipsky 80100 130 KV, direct drive | the race needs 1.9 kW for 6 minutes; the small motor overheats (*thermal model*) |
| Shaft | 8 mm in an open tube | 10 mm 17-4PH, bare, bushes at strut and hull exit | 8 mm whirls near 2,700 rpm, the race runs near 4,000 (*coupled beam model*) |
| Strut | single, foot 44 mm behind the transom | V-strut bolted to a plywood web inside the hull | feet on the bare 4 mm bottom resonate and break in a trailer bump |
| Propeller | printed plastic, 133 mm | milled 6061, 130 mm, P/D 1.30, 24 mm hub | printed blades fail in fatigue (factor 0.34 to 0.58); a 232 g steel print sits 14% from blade rate and fails too |
| Rudder | 75 x 120 mm, 10 mm 316 stock | 55 x 160 mm, 12 mm 17-4PH H1025 stock | the old blade needed a 21 m turn radius at 6 m/s and its stock bent (factor 0.48) |
| Drag at 10 m/s | 113 N (table) | 136 N | the old table missed most of the running gear |

**Limits that come from this.** 10 m/s is the design speed. At 12 m/s blade rate is only 12% from a shaft mode and the bottom has no
margin in 0.15 m chop, so 12 m/s needs an accelerometer run-up first. The motor on its plate rocks at 62 Hz with a dry hull against 66 Hz
shaft rate, so avoid long bench runs near cruise speed.

**Structure.** 4 mm okoume everywhere. Bottom with 6 oz glass on both sides, sides and deck 4 oz outside, frame A kept (it holds the deck,
not the bottom), 12 mm pad behind the rudder, 5 mm doubler on the foredeck. 3 mm sides would save 0.8 kg but nobody has checked them
against a dock hit, so they are not used.

**Electronics.** One kill board for both boats. RoboBoat now has two cases (batteries and power, computers) because everything in one case
filled 104% of its floor. PEP has one divided case. Blade fuses were replaced: a dead short reaches 1.2-2.1 kA and they break only 1 kA.

### Errors found in this iteration

- **Kill board switched the contactor on for 0.1 s when the battery was plugged in.** Found by simulating the gate circuit; fixed by resizing three parts.
- **A hung PEP autopilot kept thrust on for 2.3 s**, because its timer repeats the last "permission" pulse for ever. The permission pulse must now
  keep moving; power is off in 0.57 s.
- **The 55 x 160 mm rudder was first credited with a 12 m turn radius.** The lift slope had been carried over from a different blade. Recomputed: 15 m at 75% rudder.
- **CFD time-step limits had been loosened without being reported.** A separate machine is checking what that does to the answer.

## Iteration 6: can it be built, and does it stay upright?

Two reviews drew every part and wrote the build steps. They found that the previous models could not have been assembled. The outside
shape of both hulls is unchanged.

**RoboBoat.** Crossbeams now sit on edge on full-width plywood pads, the thrusters hang from shaped pylons, the tow points go round the
crossbeams, and the camera stands on four legs. The model has no overlapping parts at 25.8 kg. The first mechanism for the ball task had no source of energy on the
drawing. An open ramp with a small gate was tried instead: in 100 simulated runs only 18 to 24 balls landed without contact, and half the runs touched
the other vessel, because the camera loses it in the last 0.4 m. The ball task is dropped; the boat delivers water.

**PEP running gear, version 2.** The 10 mm shaft had no matching seal, coupling or bushes in stock anywhere we could find, so the shaft
is now 3/8 in with parts that fit each other. The rudder servo is a 45 kg-cm unit. The model now has a real thrust path (block, web
and engine beds glued and taped together), a tow ring on a rope strop through a tube in a birch block, and supports for everything inside. With all
parts counted it weighs 41.5 kg, 3.4 kg more than iteration 5 assumed. The trim tabs are set 2 degrees down as standard, because at this
weight the boat porpoises without them.

**Roll.** The strip model gives 25 N m of righting moment per radian at 10 m/s, Lewandowski's formula 61. Published tank data for rolled
planing surfaces (NACA TN 4187) put our boat at about 32 (25 to 40). With that value the bare boat rolls over in 2 to 3 of 8 simulated
runs through 0.10 m beam chop at 10 m/s. The autopilot now steers against the roll rate as well, and no run capsizes. Without that function the
boat must stay below 8 m/s when beam chop is higher than about 0.05 m.

**Electrical separation.** The organisers want proof that the 12 V system is not connected to the propulsion battery. Ours shared a
negative wire. The 12 V side now has its own small battery, isolated data lines and no conductor in common, and a judge can check it with an
ohmmeter. The extra parts put the craft above the $1,500 limit of the Budget Warrior division, which was our fallback; the Autonomy division
has no limit.

**Race speed.** 10 m/s stays the design speed. The first races run at 9.5 m/s, where 96 % of randomly varied builds finish against 88 % at
10 m/s, until the motor resistance and the energy of a full-distance run have been measured. Turns were set to 17 m in radius: at 15 m the boat needs about 80 %
rudder and has too little left to damp roll. (Iteration 7: 20 m, because the rudder limit came down.)

### Errors found in this iteration

- **The propeller model was left-handed** although the code said right-handed. Its torque would have added to the balance weight instead of
  cancelling it.
- **Nothing held the propeller thrust** in the PEP model; the bearing block floated between the engine beds.
- **The real RoboBoat had no program that starts the autonomy.** Only the simulator did.
- **Every planing CFD case had a false wall about 2 mm deep under the transom**, made by the mesh generator. It adds lift at the stern. All
  earlier planing cases are marked unusable and are being repeated.

### Two outside reviews

Two reviewers who had not seen the project went through each package with the rules in hand, and were told to assume it contains mistakes. The simulations
had only ever looked at finished boats. The reviewers tried to build them.

| Found | Why the checks missed it | Change |
|---|---|---|
| The PEP strut could not be pushed into its slots: the legs are splayed | The clash check looked at the final position only | Tangs made upright; the model now tests fitting paths |
| The front thrust collar sat where no tool reaches its screw | Same | Spacer sleeve, collar in front of the web |
| Straps for batteries and payload had nothing to hold on to | The strap factor was calculated, the anchor was assumed | Slots in the bearers |
| The payload was not on the parts list and its block could not weigh 15 lb | It was "supplied by the team" | Two steel bars of 15.3 lb |
| After a navigation kill the PEP contactor closed again by itself when the autopilot was happy | The document said "no radio message can restart the boat", the firmware did not | The receiver now latches until someone presses reset on the boat |
| The RoboBoat water nozzle would have turned 1.5 times too far | The software and its test shared the same wrong servo range | 270 degree range, and a bench check |
| Propeller guards were claimed and drawn, but nobody makes them | The model showed them as part of the bought thruster | Claim removed; the ducts meet the rule, a grille is optional |
| Full rudder could roll the race boat over from 5 m/s up, in the worst case even inside the autopilot's old limit | A flow run with the bow 3 degrees off course: the inward roll moment is about 1.7 times what the turning model had | Rudder limited to 20 degrees up to 7 m/s, then 140 / speed; more only when it steers out of a roll. Worst calculated peak 45 degrees, best estimate 29. Two more flow runs checked it: the push grows evenly with the angle, and 70 % is left at 10 degrees of lean, more than the half assumed. Turns widened from 17 to 20 m. With the old limit both test races ended with the contactor opening at 46 and 49 degrees. The wider turns cost energy: 14 % left at 10 m/s, 17 to 19 % at 9.5 |
| The autopilot had to be tuned again for the lower rudder limit, and 17 m turns left it at the limit 35 to 43 % of the time | Races against the real autopilot program | 20 m turns, gains raised by 1.44, slow down when more than 2.5 m off the lane. 28 of 28 races finish: 6:55 fast and 7:33 careful in ordinary weather. Racing stops above 6 m/s (fast) and 8 m/s (careful) of wind, from 162 runs across wind speed and direction. |
| The roll guard shut the throttle in 5 of 11 healthy races in hard weather | 92 runs each at 25 and 30 degrees, conditions for the change written down first | Guard at 30 degrees: 1 of 11, no new capsize, all 29 faults still end as required. Price: with a dead servo the boat leans up to 66 instead of 48 degrees |
| A dead rudder servo can carry the boat up to 280 m, not 105 | 12 extra runs per setting: if the rudder happens to be straight, only the fence stops the boat | Every document now says so; 100 m clear beyond the fence; the stop holder never waits for the autopilot |
| RoboBoat's full missions looked better than they are, 58 of 60 | Camera position corrected, then 120 missions with the old and the new position | 109 of 120 (old position: 108). The first batch was lucky. Open: at the end of Sprint the boat can cross the edge of the course; a wider margin did not pass the rule set beforehand, so enter a fence 1.5 m inside the real edge |
| Strakes, chine flats and steps were never studied | The owner asked | Flow runs: one pair of strakes saves nothing in drag (0.6 N of 92), adds 20 to 35 % righting moment at 5 degrees and takes 10 % off the push into a turn. Drawn as an option (H-05, step 15a). **First build and trials stay plain; one pair is the first upgrade.** The 20 to 35 % was confirmed by a longer run; one grid, no waves. Chine flats lift 10 to 15 % more, need new panels and give no roll stiffness (2 to 4 %): dropped. Steps not studied |
| RoboBoat sideways drag, added mass and turning inertia were strip guesses, up to half too low | Panel method and cross-flow strips in the wave study | Replaced; 60 paired runs per task show no loss, a 90 degree turn now overshoots 1 degree instead of 9 |
| RoboBoat rail joints 2 to 10 % under the target when towed on one leg, 8 % in a dock hit | Joint checked bracket by bracket on the drawing | Four more brackets, about 50 g |
| The structure study's stronger thruster pylon was never drawn | The finding stayed in a table | Drawn, in carbon-filled nylon with a square base |
| Battery current was wired to read negative on both boats | No check compared the netlist with the autopilot's sign | Swapped |

The lesson: a calculation proves that a finished boat works. It says nothing about whether the boat can be put together.

## Iteration 7: frozen model and last checks (current)

The PEP model is frozen at 41.8 kg (limit 42.0), balance 0.721 m from the transom and 6.6 mm to starboard. After the freeze only text changed.

**Balance window.** The final weight made it narrower: 0.710 to 0.728 m. At 0.700 m the boat is still stable, but porpoising dies out too slowly for
our criterion. With the trim tabs at 3 degrees instead of 2 it is allowed again and costs about 1.6 N at 10 m/s.

**Off-centre load.** We looked for a passive change that would replace the roll damping in the autopilot: load to one side, more deadrise, other tabs.
None does. 6 mm to starboard balances the propeller torque best and is a small gain. So the damping is a safety function: it has to be proven on
the water before the boat goes faster than 8 m/s in side chop. If it is lost, the autopilot drops to 6 m/s; a person driving by hand has to do that themselves.

**Strut.** The strut under the propeller shaft hung on two flat tangs in thin plywood. A line caught on it would have torn it out. It now
stands between two 12 mm birch knees with taped joints (3.3, where 3 is needed), its slots are filled with epoxy, and the gap to the transom has a
drain hole.

**Shocks.** Bow-quarter chop of 0.10 m at 10 m/s gives peaks up to 9 g in the simulation, and parts standing on the bottom feel up to 14 g.
Two places failed: the bottom under the payload and the wood above the payload strap slots. A wider fillet and six short pieces of glass tape,
21 g together, fix both.

**Tow test.** Two ways of holding the hull for the 1,250 N pull that sounded reasonable would have broken it. The calculated one holds it by
the rudder bracket.

**Speed by wave height, with damping and payload:** 10 m/s in 5 cm waves; in 10 cm 10 m/s, but 7 on the bow quarter; in 15 cm 8 m/s, but 5 on the bow quarter. Without damping or without
the payload 6 m/s at most. The table is in `docs/07-operations.md` and takes the lower value of the wave study and the strength study.

**RoboBoat drag was too low.** The quick estimate used an assumed hull fullness and left out the flat bottom. Corrected, the hull needs 12.8 N at
2 m/s where the simulator had 9.6 N. The thrusters have 29 N each, and the boat still reaches its speeds.

### Reading the manuals as a beginner

A reviewer read both manuals as someone who has never built a boat, and another went through the first power-up step by step. That gave 25 corrections for
the PEP electrics alone. The worst kind was a safety test that passes although the part is dead. Each kill test now first proves that the circuit is live.

### Flow simulation: what it can and cannot tell us

- The method was tested on two hulls with published tank data. Drag of the planing hull is within 7 %, its rise is up to 18 % off, and a slow
  displacement hull reads 13 % low. Two of three benchmark hulls miss our own limits.
- At 10 m/s the bare PEP hull has 97 to 99 N of drag at a fixed attitude on three grids.
- The computed water clings to the sharp transom edge and sucks the stern down. Four changes to the mesh did not cure it. The real edge is dry, so
  the pressure there must be zero; with that put in afterwards, coarse and fine grids agree on the balance and mostly on the lift.
- With that correction, at 41.8 kg: **92 to 98 N at 2.8 to 3.4 degrees of trim. The design method gives 91 N at 3.15 degrees** (122 N with
  running gear, spray and air). Against a tank test of a
  similar hull the corrected method has 5 to 6 % too little drag and runs 0.5 degrees too flat, so the real trim may lie at the porpoising limit of 3.5 degrees. That is why the trim
  tabs are standard: in the motion model the boat bounces without them.
- Roll stiffness from the flow study is good to about 25 % only. The side force does not converge and is not used.
- The design keeps its own resistance table, which lies above every flow result. With running gear the flow study gives 53, 66, 69 to 74 and 77 to 83 N at 3, 4, 5 and 6 m/s; the table has 74 to 94 N. There is no drag peak on the way to planing.
- Trim tabs, never checked before: the flow study finds the bend about twice as strong as the formula (at 2 degrees +47 N of lift and -28 N m, formula +25 and -12), linear up to 4 degrees. The boat runs about 0.4 degrees flatter and pays 3 to 5 N, not 1.6 N.
- RoboBoat at 2 m/s, second method: 10.8 N for a 23.7 kg boat held at its floating attitude (design 12.0 to 12.6 N at 25.6 kg). Lifting the wide stern out of the water costs 12 % more, so it stays.
