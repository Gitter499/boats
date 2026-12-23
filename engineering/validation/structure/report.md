# Structure

**129 of 152 checks on the chosen design pass; 23 fail and each has an answer below.** Another 111 checks are variants that were not chosen.
Calculated only; nothing has been built or measured. Design hash `e7fe6293f74d`, inputs frozen at commit `874e2ea` (PEP) and `bd4fed9` (RoboBoat). Rerun with `python engineering/validation/structure/run_all.py`. The servo shelf is checked with 75 mm tape, which was agreed but not yet in the model at that commit. Motor shaking ran one commit earlier, at 41.7 instead of 41.8 kg. PEP design.yaml has changed since in the text and lower limit of the CG window only. RoboBoat was rerun on 23 December on the approved corrections: 25.56 kg with every printed part, pylons from their STEP files, brackets as on RB-06.

## What fails, and what is done

| Load case | Value | Factor | Needed | What we do |
|---|---|---|---|---|
| PEP motor hanging from its front plate, webs as drawn: no rocking mode near shaft rate at 10 m/s, afloat or on the stand | 0 % gap | - | >= 20 % from shaft rate | Cannot be tuned away: water on the bottom moves the mode from 47 to 105 Hz and the motor can only be held by its front plate. Accepted on the forced-vibration result, see `motor shaking`: even right on the mode the lowest fatigue factor is 2.8 (2 needed). Accelerometer on the motor plate and the thrust block in the first run-up decides; stop if a peak shows. |
| RoboBoat thruster pylon survives hitting a 10 kg log at 2 m/s without breaking off | 6.2e+03 N | 0.09 | FoS >= 2.0 | Accepted: the nylon screws are meant to part before the hull is damaged; a cord keeps the thruster and spare screws are carried. |
| PEP the plywood above the strap slot holds when the payload bounces up after a 9 g vertical peak | 16.8 MPa | 1.11 | FoS >= 2.0 | Proposed, not yet drawn: three layers of 6 oz tape, 60 mm long, over the top of the payload bearers above each strap slot (7 g). |
| PEP bottom plywood core does not shear in a slam at 12 m/s in 0.15 m chop | 0.828 of strength | 1.21 | FoS >= 2.0 | Accepted with a speed limit by chop height: 10.9 m/s (the rpm limit) to 0.10 m, 10 m/s to 0.12 m, 8 m/s to 0.15 m, 6 m/s to 0.20 m. Short-beam shear strips decide if it can be raised. |
| PEP rudder: no sideways bending mode near blade rate of the propeller ahead of it, 10 m/s | 12.3 % gap | - | >= 20 % from blade rate | Accepted: the stock is checked right on this mode, see `rudder shaken on its mode`. Accelerometer on the tiller in the run-up. |
| PEP 6061 rudder blade does not bend below its boss, hard over at 12 m/s | 177 MPa | 1.35 | FoS >= 2.0 | Accepted: the autopilot shrinks full rudder above 6.5 m/s, which cuts the load. A longer boss would cost several newtons of drag. Side pull on the blade to 2x before racing. |
| PEP 3/8 in propeller shaft: no bending mode near blade rate in 6 m/s turns | 15.7 % gap | - | >= 20 % from blade rate | Accepted: a turn lasts about 8 s, and the shaft is also checked right on that mode, see `shaken on the mode, turns`. Accelerometer on the motor plate and the thrust block in the first run-up decides; stop if a peak shows. |
| PEP rudder servo can hold a fully stalled rudder at 12 m/s | 5.03 N m | - | <= 60 % of the servo through the 1:1.5 linkage (4.0 N m at 8.4 V) | Accepted: the software shrinks full rudder above 6.5 m/s (16 degrees at 12 m/s, stall is near 20). A spring scale at the tiller confirms it. |
| PEP the 18 mm boss of the 6061 rudder blade does not open round the stock, hard over at 12 m/s | 145 MPa | 1.66 | FoS >= 2.0 | Accepted at full stall only for a moment: the autopilot limits the rudder to 19 degrees at 10 m/s and 16 at 12 m/s. Side pull on the blade to 2x before racing. |
| PEP 6061 rudder blade does not bend at 12 m/s with the rudder angle that the autopilot allows | 141 MPa | 1.70 | FoS >= 2.0 | Accepted: the autopilot shrinks full rudder above 6.5 m/s, which cuts the load. A longer boss would cost several newtons of drag. Side pull on the blade to 2x before racing. |
| PEP 3 mm brass shear pin breaks before the D30 coupling reaches its 15 N m limit | 17.5 N m | - | <= 15 N m | Same pin test: only rod that parts below 15 N m is used, whatever its data sheet says. After a jam, replace the coupling spider. |
| RoboBoat hull bottom with its plywood hardpoint survives when a struck pylon comes off | 635 N | 1.34 | FoS >= 1.5 | Open until one pylon is pulled to failure on a test block: the hull holds, but with 1.3 instead of 1.5 against the highest estimate of the screws. If they part above 560 N, use M2.5 nylon screws and inserts. |
| PEP 3/8 in propeller shaft survives running right on the bending resonance, turns | 93 MPa | 1.79 | FoS >= 2.0 | Accepted: 1.79 against 2.0 for endless life, while turns last about 8 s each. Accelerometer on the motor plate and the thrust block in the first run-up decides; stop if a peak shows. |
| RoboBoat bolted joints between beams and rails do not slip in a 3 g tow pull on one leg only, 30 degrees upward | 5.43 N m | 2.71 | FoS >= 3.0 | The aft joints decide here, so the third bracket at the forward ones does not help. The same four extra brackets as for the level pull are proposed, not drawn; then 4.1. |
| RoboBoat bolted joints between beams and rails do not slip in one bow hitting a dock at 1.5 m/s | 8.57 N m | 1.85 | FoS >= 2.0 | Proposed, not drawn: a third bracket at the two aft rail joints as well; then 2.9. A joint that slips skews the frame but does not break it: measure the diagonals after a hard knock. |
| RoboBoat aluminium crossbeams and rails stay elastic in a 3 g tow pull on one leg only, 30 degrees upward | 51.4 MPa | 2.82 | FoS >= 3.0 | Accepted: still far from bending, and only when one leg takes 3 g outward and upward at once. Lift the boat by all four U-bolts, never by the tow rope. |
| PEP bottom plywood and glass hold a slam at 12 m/s in 0.15 m chop | 24.4 kPa | 1.90 | FoS >= 2.0 | Accepted with a speed limit by chop height: 10.9 m/s (the rpm limit) to 0.10 m, 10 m/s to 0.12 m, 8 m/s to 0.15 m, 6 m/s to 0.20 m. 5 mm bottom ply would not lift it: the core shear stays the weak point. |
| PEP the bottom carries payload, packs, case and motor through a 9 g vertical peak | 0.521 of strength | 1.92 | FoS >= 2.0 | Proposed, not yet drawn: pull the keel fillet 30 mm wide between the payload bearers (x 410 to 570, 14 g). The load is the upper estimate of a strip model; an accelerometer in the first run in chop shows the real peak. |
| PEP 3 mm brass shear pin in the 3/8 in shaft holds twice the largest running torque and thrust | 7 N m | 1.92 | FoS >= 2.0 | Break three pins from the bought rod; use it if they part between 13.8 and 15 N m. Calculated with the weakest brass. |
| PEP 6061 rudder blade does not bend below its boss, hard over at 10 m/s | 123 MPa | 1.95 | FoS >= 2.0 | Accepted: the autopilot shrinks full rudder above 6.5 m/s, which cuts the load. A longer boss would cost several newtons of drag. Side pull on the blade to 2x before racing. |
| RoboBoat bolted joints between beams and rails do not slip in a 3 g tow pull on one leg only | 7.93 N m | 2.93 | FoS >= 3.0 | The third bracket raised it from 2.1. Proposed, not drawn: a fourth bracket at each forward rail joint, behind the beam, and a third at each aft one (four brackets in all); then 4.0. The 520 N proof pull of the manual is within what the joints hold as drawn. |
| PEP 3/8 in shaft with its 3 mm cross hole stays elastic when the shear pin breaks | 17.5 N m | 1.98 | FoS >= 2.0 | Same pin test: at 15 N m the factor is 2.3. |
| PEP D30-L35 jaw coupling: the gap in 6 m/s turns survives any one wrong input | 20 % gap | - | >= 20 % | Accepted: only one input, 30 to 40 % wrong, closes the gap, and only in turns of about 8 s. The ripple of the motor current in the run-up shows the real mode. |

## What to build

1. PEP skins, per zone, as drawn: bottom 4 mm okoume with 6 oz glass on both faces from transom to stem; sides and deck 4 mm with 4 oz outside; 4 mm doubler under the foredeck from x = 1624 mm; transom 4 mm with a 12 mm pad behind the rudder. Shell-model structure 8.83 kg. Keep it. Without the doubler the 5 g collision falls to 1.62 (2 needed).
2. PEP lightest layout that passes every panel and whole-boat check: light kit with a 4 mm deck, 4 oz in, 8.09 kg, 0.74 kg less than drawn, about 1.1 N of drag. Lighter still fails: light kit, 6 oz in, slam forward 1.70; light kit, 4 oz in, slam forward 1.69. Cut sides in 3 mm only after a dock-hit test on an offcut. Without frame A the aft deck falls to 1.13; more frames add mass and do not raise the shear factor.
3. PEP bottom between frame B and the bulkhead holds: plate 3.42, core shear 2.09 at 16 kPa, set by a 10 g bow impact.
4. PEP speed limit by chop height: 10.9 m/s (the rpm limit) to 0.10 m, 10 m/s to 0.12 m (2.5), 8 m/s to 0.15 m (2.6), 6 m/s to 0.20 m (2.6). At 12 m/s in 0.15 m chop the bottom has 1.21, governed by rolling shear in the plywood.
5. PEP strut: keep the 34 x 6 mm bar, 9 mm inside bend radius, tangs to z 76 and the two 12 mm birch knees as drawn. Joints, changed on 23 December: 75 mm tape on the knees (3.3; 50 mm gives 2.8, 3 needed), and fill the 8 mm gap between strut web and transom with thickened epoxy, 20 mm deep over the full web width, 74 g in the model (3.7; 8 mm of tape there gives 2.0). Lay the bead before the web goes down. The 8 mm drain hole on the centreline above the filling is harmless; keep it within 10 mm of the centreline. Fill the tang slots with epoxy cast against waxed tangs. Two angles on the web instead of knees reach 1.2 when the boat is set down at 2 g and 0.4 when a line pulls the strut aft with 520 N (2 needed).
6. PEP servo shelf: tape it and its web to the transom with 75 mm tape. A stalled servo pulls 18 N/mm at the foot of the web: 3.9 with tape, 1.0 with fillets alone (3 needed). The transom itself has 2.6.
7. PEP strut milled from 6061 without pads is a sound option: lowest factor 4.5, same modes within 1 %, 0.19 kg against 0.56 kg in stainless.
8. PEP coupling: the D30-L35 passes. Its twisting mode is 102 to 105 Hz. Blade rate in 6 m/s turns decides (28 % above the mode); any stiffness from 75 to 650 N m/rad clears that and shaft rate at 10 m/s.
9. PEP tow proof test: 1250 N once, straight ahead, hull held by a strap on a 12 mm rod through both lugs of the rudder bracket, rope and strap in one line. Lowest factor 2.1 in the hull. The tube should move 0.1 mm; stop at 1 mm. Not over the transom top and not with a yoke on the bow: both overload thin plywood.
10. PEP shear pin: break three pins from the bought 3 mm brass rod in the 3/8 in shaft. Use it if they part between 13.8 and 15 N m: below that it may fail in service, above it the coupling is past its 15 N m limit.
11. PEP thrust web: glass tape on both faces, where it meets the bottom (8.2); epoxy fillets alone give 2.19 where 3 is needed. Round the web ends and carry fillet and tape 25 mm past them.
12. PEP motor: accept its modes, no stays or stiffener needed. With G6.3 unbalance the lowest fatigue factor is 4.0 up to the rpm limit and 2.8 if the mode sat right on shaft rate (2 needed). The motor plate then shakes with 0.7 and 1.9 g, the coupling moves 0.02 and 0.05 mm (0.15 allowed). Accelerometer on the motor plate in the run-up: stop at 2 g at shaft rate and rebalance the can.
13. PEP bow: birch block 100 x 100 x 55 mm, tube 33 mm above the keel and 40 mm behind the front face, as drawn (4.2, 3 needed). Not okoume (2.4) and not solid hardwood (0.4).
14. PEP stowage: straps and slots hold as drawn. The payload straps see 148 N at 3 g upside down, so 900 N breaking load gives 6.1. Tape the two payload bearers with 75 mm tape (4.0); 50 mm tape cut out at the slots gives 2.9 where 3 is needed. Keep fillet and tape out of the starboard slot, which starts 6 mm above the skin.
15. PEP inside parts at a 9 g vertical peak: the peaks of the seakeeping model are 8 to 10 ms wide at 10 m/s and the parts sit on the bottom at 46 to 97 Hz, so they feel more than the peak, up to 14.4 g. Checked with 15.2 g. Glue lines, motor plate, beds, packs and electronics case hold. Two small fixes under the payload, 21 g together: pull the keel fillet 30 mm wide between the payload bearers (1.92 to 2.4, 2 needed), and lay three layers of 6 oz tape, 60 mm long, over the bearer top above each payload strap slot, because the payload bounces up into its strap (1.11 to 2.4). Put foam under the 12 V battery; the floor of the bought case is not checked.
16. RoboBoat frame: 20x40 crossbeams on edge are needed over 20x20, and only work together with the 140 mm full-width hardpoints (+0.80 kg for both). 20x40 with short hardpoints reaches 17% of what is needed, 20x20 with full-width ones 42%.
17. RoboBoat rail joints: with the third bracket forward, as drawn, a 3 g pull on one tow leg leaves 2.93 (3 needed; two brackets gave 2.06). Now the forward joint itself and the aft joints, which still have two brackets, are the weak points: 2.71 for the same pull 30 degrees up, 1.85 in a dock hit at 1.5 m/s (2 needed). Four more brackets, a third at each aft joint and a fourth behind the beam at each forward one, were checked for space in the assembly and bring all of them to 2.9 or more. No weak link is needed.
18. RoboBoat pylons as printed (RB-08, PA6-CF, A and B): fatigue factor 4.9 when soaked, strength 19 in a sudden reversal (2 needed). ASA has 3.8 in fatigue in this shape, so ASA prints also do. In a log strike the nylon M3 screws part first, at 530 to 635 N; the wet pylon breaks at 1118 N and the hull bottom holds 848 N. Never use steel screws.
19. RoboBoat ball ramp, optional: its posts need no crossbar (17 MPa at 3 g sideways, factor 14.2). With it on, the boat weighs 26.1 kg and a lift by one bow corner leaves 2.97 in the aft rail joints (3 needed); with the four extra brackets it is 4.9.

## Drive line and propeller

![shaft line](figs/pep_shaft_line.png)

3/8 in shaft: first mode 6832 rpm, 35 % from blade rate at 10 m/s (28 % with the worst single input error), 25 % at the rpm limit of 4380. Without that limit it would be 15 % at 12 m/s, and the shaft would not survive the shaking.

![rudder, motor plate and strut](figs/pep_rudder_motor_plate.png)

**A printed propeller is not acceptable for racing.** The shaft is inclined 10 degrees, so each blade load swings by 39 N around a mean of 53 N every turn. PETG has a fatigue factor of 0.31 and wet PA6-CF 0.52; 2.0 is needed. Published PETG fatigue data at this stress range (15 MPa) gives a life of about 4 minutes at 10 m/s. Machined 6061 has 5.0. For fit checks with a printed propeller: stay below half thrust, run it only under water, keep people 5 m away and out of the propeller plane, and scrap it after 10 minutes.

![propeller](figs/pep_propeller.png)

## What passes with the least margin, 14 of 129

| Load case | Value | Factor | Needed |
|---|---|---|---|
| PEP rudder servo is fed inside the 6.0 to 8.4 V its maker allows | 8.4 V | - | 6.0 to 8.4 V |
| PEP the bottom holds a 9 g vertical peak when only one side of the V lands | 0.496 of strength | 2.01 | FoS >= 2.0 |
| PEP 6061 rudder blade does not bend at 10 m/s with the rudder angle that the autopilot allows | 118 MPa | 2.04 | FoS >= 2.0 |
| RoboBoat bolted joints between beams and rails do not slip in a lift by one bow corner at 2 g | 4.15 N m | 3.07 | FoS >= 3.0 |
| PEP both bolts of each motor plate angle pass through the engine bed with at least 12 mm of wood above them | 12.4 mm of wood | - | >= 12 mm above the upper slot |
| RoboBoat foam and skin around the deck hardpoints hold in a lift by one bow corner at 2 g | 0.321 use | 3.12 | FoS >= 3.0 |
| PEP bottom between 0.93 and 1.62 m from the transom holds its slam pressure at 10 m/s | 15.5 kPa | 2.09 | FoS >= 2.0 |
| PEP the bottom and the epoxy collar do not crush where the strut tang pushes on them | 668 N | 2.12 | FoS >= 2.0 |
| PEP the hull holds a 1250 N pull on the tow ring while a strap on the rudder bracket holds it back | 1.25e+03 N | 2.13 | FoS >= 2.0 |
| PEP strut on two 12 mm birch knees from the strut web to frame A: taped joints to the bottom hold, line pulls it aft | 30.4 % of strength | 3.29 | FoS >= 3.0 |
| PEP bottom plywood core does not shear in a slam at 10 m/s in 0.12 m chop | 0.455 of strength | 2.20 | FoS >= 2.0 |
| PEP bottom between 0.17 and 0.93 m from the transom holds its slam pressure at 10 m/s | 13.4 kPa | 2.20 | FoS >= 2.0 |
| PEP the two M5 bolts of each strut tang do not crush the birch knee | 15.1 MPa | 2.26 | FoS >= 2.0 |
| RoboBoat aluminium crossbeams and rails stay elastic in a 3 g tow pull on one leg only | 42.1 MPa | 3.44 | FoS >= 3.0 |

Every check, with method and the test that would close it, is in `results.json`; variants carry `applies_to: option`.

## Verification

| Case | Reference | Error |
|---|---|---|
| Cantilever tip deflection, C3D10 solid (ccx) | Timoshenko beam | -0.63 % |
| Cantilever mid-span bending stress, C3D10 (ccx) | Mc/I | +0.00 % |
| Cantilever tip deflection, in-house beam | Timoshenko beam | +0.00 % |
| SS square plate, centre deflection, in-house MITC4 | Timoshenko plate table | +0.07 % |
| SS square plate, centre stress, in-house MITC4 | Timoshenko plate table | +0.05 % |
| SS square plate, 1st frequency, in-house MITC4 | Kirchhoff plate | +0.13 % |
| SS square plate, centre deflection, ccx S8R | Timoshenko plate table | +0.53 % |
| SS square plate, centre stress, ccx S8R | Timoshenko plate table | +0.80 % |
| SS square plate, 1st frequency, ccx S8R | Kirchhoff plate | -0.27 % |
| SS 4 mm okoume plywood panel, deflection, in-house | Navier series, orthotropic | +0.40 % |
| Pinned 8 mm shaft first whirl/bending mode, in-house beam | pi/2L2*sqrt(EI/m) | -0.02 % |
| Two-inertia torsional mode, in-house beam | sqrt(k(1/J1+1/J2)) | +0.00 % |
| Clamped bottom panel, real laminate, deflection: ccx composite S8R against in-house | independent code | -3.35 % |
| Whole hull, one slammed bay, panel deflection: ccx S4/S3 against in-house MITC4 | independent code, same mesh | -0.76 % |
| Rudder stock bending 10 mm below the bracket: ccx C3D10, steel stock glued into the 6061 blade, against beam theory | Mc/I | -1.60 % |
| Propeller blade mesh, 1.9 to 1.3 mm at the root, peak principal stress 2 mm above the hub | finer mesh | +5.87 % |
| Propeller blade root stress against beam theory (Taylor type) | M / (0.10 c t2) | -3.27 % |
| Foam strength used at the hardpoint, 9 mm against 6.5 mm elements | finer mesh | -2.52 % |
| Printed pylon A, peak stress under thrust, 3.2 mm against 2.5 mm elements | finer mesh | -6.31 % |
| Printed pylon B against its mirror image A, peak stress under thrust | pylon A, same mesh size | +11.39 % |
| T-slot 2020 pixel section: second moment of area | published 0.67 to 0.74 cm4 (two makers) | +8.88 % |
| Rail joint, two brackets, yaw moment at first slip, elastic share-out | even pressure on both beam legs, closed form | +3.54 % |

![convergence](figs/verify_convergence.png)

Changed after a first result, or wrong in an earlier message:

- The first CalculiX plate case missed its 1 % tolerance by 0.08 % because the plate was thick enough for edge shear to matter. A thinner reference plate (width 150 times thickness) passed.
- Steady and shaken bending moments in the shaft are added where they act, not peak to peak. The blade-rate side force was raised from 5 to 10 % of thrust to match the propulsion track.
- The set-down check on the strut gave 2.46 until the tang slots were cut out of the web model and its glue line was looked at. The drawn angles then failed, which led to the knees. The skin between transom and web, and within 12 mm of the tangs, counts as one solid 12 mm strip there because fillets fill it.
- Load on the filled strut slot: a rigid filling would put more on the slot than it holds at a factor of 2 (942 N). The check uses the softer split between slot and bolts, for both.
- Bottom rolling shear leaves out the elements that touch inside webs and beds. At the blunt ends of the thrust web the linear model gives 1.4 of strength, and more on a finer mesh.
- Bow block stresses are averaged over 12 mm, after single points at sharp edges gave lower factors. An earlier U-bolt with a factor of 3.5 was wrong; beam FEA gives 0.85.
- Strap slots: the first run put the whole strap load on the middle of the strip above the slot and asked for a factor of 3 (it gave 1.3). The webbing is 25 mm wide in a 28 mm slot, so the load is now spread, and plywood in bending needs 2.
- Propeller factors sent in earlier messages (6061 3.6, printed PETG 0.22, wet PA6-CF 0.37) were for a blade 15 % thinner than the one now drawn.
- Vertical peak of 9 g: the bottom check uses the harder of two meshes (1.92; the standard mesh gives 2.03). With the hardest pulse of the seakeeping model instead of the worst half sine it would be 2.03. It is listed as a failure.
- The strut knees use the rolling shear of birch, as the bow block does (1.77 MPa against 1.0 for okoume). With okoume knees a line pulling the strut aft leaves 1.6.
- Strut joints were first averaged over about 140 mm on a coarse mesh and passed with 50 mm tape. On a mesh half as wide, averaged over 50 mm, the knees fell to 2.8, which led to the wider tape.
- The 3 mm sides and deck were first called the lightest hull that passes. That was wrong: with the 10 g bow impact on the whole boat the 3 mm deck fails the forward slam.
- The motor was once thought to pass with feet along its body. It is an outrunner and can only be held by its front plate, so that result was withdrawn.
- RoboBoat rail joints were first checked against a flat 20 N m per joint. That was wrong in pitch, where two brackets hold only 16 N m before they slip. The joints are now checked bracket by bracket, with force and moment together (`lib/slip.py`). The masses in the beam model were also shifted to the drawn centre of gravity.
- The hull in a log strike was first compared with the lowest estimate of the nylon screws (1.6). To protect the hull the highest one counts, so the factor is now lower and misses 1.5.

## Limits

- Bottom shear at the ends of the thrust web: the linear model shows a point of high shear there (1.4 of strength, 2.1 on a finer mesh). It lies under the fillet. Round the web ends, carry the fillet and tape 25 mm past them, and look there first after the pressure-bag test.
- Slam pressures use a 2004 public draft of ISO 12215-5 plus a direct Wagner model; the rule is written for hulls of 2.5 m and longer.
- Hull FEA is linear and leaves out fillet radii, screws and flotation foam. In one trial with the side foam bonded, the foam itself governed the side panel at a factor near 2.1, so the foam is not counted as structure.
- Strut stresses come from a beam frame. Against a solid model of the drawn strut (ccx, 63678 nodes, same rigid supports) its stress at the bend is 1.5 times higher and its movement 27% to 55% larger, both on the safe side. The strut modes hardly notice, because the hull gives way far more than the steel.
- Motor rotor inertia, bush stiffness (50 kN/mm each), 3 % damping and the blade-rate side force (10 % of thrust) are estimates; whirl and torsion results move with them. A run-up with an accelerometer closes both.
- Brass pin strength (200 to 260 MPa), weld yield (170 MPa), strap strength (900 N asked for) and the glass-tape lap are handbook-type values from memory; break three pins and pull one rudder to close them.
- Bow block: the solid model shows about 1 MPa pulling the block off the skin at the edge of its glue line, where linear stress has no clear limit. Fillets and glass over the block, and the pull test, have to cover it.
- Motor shaking: 3 % damping, the 5 % thrust ripple and the wetted length are assumptions. The motor plate accelerometer in the first run-up replaces them.
- Vertical peaks: no credit is taken for a short pulse. The parts sit on the bottom at 46 to 97 Hz and the peaks of the seakeeping model are 8 to 10 ms wide at half height at 10 m/s, so the parts feel more than the peak: 14.4 g for its hardest pulse of 9.0 g. 15.2 g (1.69 x 9 g, the most any half-sine pulse can do) is used everywhere. The floor of the bought electronics case under the 12 V battery is not checked: put foam under the battery.
- Propeller load distribution is a generic span loading scaled to B-series thrust and torque, with 80 % of the quasi-steady once-per-turn load. The propulsion track can replace it with computed blade pressures.
- T-slot joints: friction 0.15, 3.7 kN preload for an M5 at 4.5 N m, and a stiffness of 1 kN m/rad for two brackets are handbook-type assumptions. The slip factor goes with preload and friction one to one, so torque every bolt. It also depends on the stiffness: with joints twice as stiff, the joints as drawn have 2.5 in a lift by one bow corner and 2.1 in the one-leg tow (3 needed), and 1.5 in a dock hit (2 needed). So the pass of the corner lift is not certain. With the four extra brackets the same numbers are 4.5, 3.3 and 2.3. A loaded joint test closes it.
- Material strengths are data-sheet or typical values with knock-downs, not coupons from this build. A handful of glassed plywood strips broken in three-point bending would replace the largest assumption.
- Read in full: ISO/DIS draft, PETG and PA6-CF data sheets, XPS and fatigue papers. Known only from search extracts: okoume data, metals, epoxy, extrusion section. From memory, without a source at hand: rolling-shear fraction, Savitsky-Brown, Whicker-Fehlner, entrained-water coefficients, nylon screw strength, 17-4PH H1025 yield, jaw coupling offset limit, strap strength, weld class, and SLA resin, ABS, bronze and printed 316L strengths.
- The 3 mm sides and deck are checked for pressure, lifting and towing, not for puncture or a dock corner. Drop a 1 kg steel corner from 0.5 m on a glassed offcut before cutting the kit in 3 mm.

## Appendix: variants that were compared

### PEP hull layouts

Design slam: 15.5 kPa at 10 m/s in 0.12 m chop (the forward bay is set by the 10 g bow impacts of the seakeeping track). The corner case is 24 kPa at 12 m/s in 0.15 m chop.
Face grain runs along the boat, so the bottom bends across the weak direction of the plywood. Cloth inside fixes that; more transverse frames do not. All layouts but R have the foredeck doubler. "Light kit" means 3 mm sides and deck, opened frames and a narrower transom pad. "Meets 10 m/s" covers the panels; the lightest ones were then checked as a whole boat.

| Layout | Build | Mass kg | Plate | Rolling shear | Deflection % | Side | Deck | Plate at 12 m/s | Shear at 12 m/s | Meets 10 m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| A | as drawn: 4 mm, 6 oz out and in | 8.83 | 3.42 | 2.09 | 1.58 | 4.25 | 5.47 | 1.90 | 1.21 | yes |
| R | A without the foredeck doubler | 8.53 | 3.42 | 2.09 | 1.58 | 4.25 | 5.47 | 1.90 | 1.21 | yes |
| B | A with 4 oz in | 8.71 | 3.25 | 2.14 | 1.78 | 4.23 | 5.46 | 1.74 | 1.20 | yes |
| C | A without inside cloth | 8.47 | 1.86 | 2.18 | 2.51 | 4.15 | 5.45 | 0.87 | 1.02 | no |
| D | 5 mm bottom, 6 oz out only | 8.94 | 2.90 | 3.04 | 1.47 | 4.28 | 5.47 | 1.61 | 1.77 | yes |
| E | A + 12x25 stringer a side | 9.30 | 4.01 | 2.28 | 1.97 | 3.50 | 5.48 | 2.07 | 1.18 | yes |
| F | A + two extra frames | 9.23 | 3.52 | 1.94 | 1.44 | 5.39 | 5.76 | 2.28 | 1.34 | no |
| G | A without frame A | 8.68 | 3.39 | 2.09 | 1.70 | 3.59 | 1.13 | 1.85 | 1.22 | no |
| H | A without frames A and B | 8.48 | 2.55 | 2.22 | 1.72 | 3.23 | 0.80 | 1.54 | 1.34 | no |
| J | light kit, 6 oz in | 7.85 | 3.30 | 2.05 | 1.70 | 2.52 | 3.63 | 1.83 | 1.18 | yes |
| K | light kit, 6 oz in, aft 2/3 only | 7.67 | 1.89 | 2.14 | 2.33 | 2.52 | 3.63 | 1.03 | 1.18 | no |
| L | light kit, 4 oz in | 7.73 | 3.11 | 2.10 | 1.92 | 2.58 | 3.63 | 1.66 | 1.16 | yes |
| M | light kit, no inside cloth, grain across | 7.48 | 2.63 | 1.82 | 1.40 | 2.49 | 3.63 | 1.48 | 1.14 | no |
| N | light kit, 4 oz both, grain across | 7.61 | 2.71 | 1.86 | 1.27 | 2.43 | 3.64 | 1.68 | 1.20 | no |
| P | light kit, 5 mm bottom | 8.31 | 4.19 | 2.55 | 1.06 | 2.31 | 3.64 | 2.44 | 1.60 | yes |
| S | light kit with a 4 mm deck, 6 oz in | 8.20 | 3.31 | 2.05 | 1.69 | 2.76 | 5.10 | 1.83 | 1.18 | yes |
| T | light kit with a 4 mm deck, 4 oz in | 8.09 | 3.12 | 2.10 | 1.91 | 2.83 | 5.10 | 1.67 | 1.17 | yes |
| Q | light kit in 4 mm ply throughout | 8.68 | 3.42 | 2.09 | 1.58 | 4.25 | 5.44 | 1.90 | 1.21 | yes |

Bays of the hull as drawn: 170-930 mm plate 3.46, shear 2.20, deflection 1.58 %; 930-1620 mm plate 3.42, shear 2.09, deflection 1.46 %.

![options](figs/pep_hull_options.png)
![hull load cases](figs/pep_hull_cases.png)
![slam pressure](figs/pep_slam_pressure.png)

### Motor mount

Lowest modes with the bottom from fully wet to dry: motor rocking on its plate, beds and webs 47 to 105 Hz; no motor web, motor rocking 47 to 102 Hz. The shaft turns at 68 Hz at 10 m/s.

### RoboBoat frame options

| Frame | Mass kg | Lowest factor (2.0 meets all) | Governing case | Corner warp mm |
|---|---|---|---|---|
| as drawn: 20x40, full-width hardpoints | 2.79 | 1.81 | tow with one leg slack, 3 g, 30 degrees up | 30 |
| 20x20, short hardpoints (iteration 5b) | 1.98 | 0.34 | lifted by one bow corner, 2 g | 63 |
| 20x40, short hardpoints | 2.49 | 0.34 | lifted by one bow corner, 2 g | 39 |
| 20x20, full-width hardpoints | 2.28 | 0.84 | lifted by one bow corner, 2 g | 54 |
| as drawn + flat X-brace | 3.12 | 1.55 | tow with one leg slack, 3 g | 30 |
| two brackets at every rail joint | 2.79 | 1.37 | tow with one leg slack, 3 g | 30 |
| three brackets at every rail joint | 2.79 | 1.89 | tow with one leg slack, 3 g, 30 degrees up | 30 |
| three brackets aft, four forward | 2.79 | 1.92 | tow with one leg slack, 3 g, 30 degrees up | 30 |
| as drawn, with the ball ramp fitted | 2.79 | 1.77 | tow with one leg slack, 3 g, 30 degrees up | 31 |

![frame](figs/rb_frame.png)
![local](figs/rb_local.png)

## Sources

- CIRAD Tropix data sheet for okoume (mean, 12 % moisture): density 440 kg/m3, bending strength 62, crushing 36, E 9690 MPa. Multiplied by 0.8 as ISO/DIS 12215-5.2 E.2.2 asks for untested wood. [tropix.cirad.fr](https://tropix.cirad.fr/FichiersComplementaires/EN/Africa/OKOUME%202024.pdf)
- Joubert 4 mm okoume is listed with 11/10 mm face veneers, so the core veneer is 1.8 mm. [internationaltimber.com](https://internationaltimber.com/wp-json/productToPDF/v1/output?id=7645)
- ISO/DIS 12215-5.2 (2004 public draft hosted by NMMA): bottom pressure eq. 1-7, plywood table E.2, design stress 0.5 of ultimate, GRP table C.1. The published 2008/2019 editions must be bought and re-checked. [www.nmma.org](https://www.nmma.org/assets/cabinets/Cabinet55/DIS_12215-5.2_with_fig-2004-03-25.doc)
- PROTA okoume: shear parallel to grain 4-8 MPa. Rolling shear taken as about 20 % of it (USDA Wood Handbook ch. 5: 18-28 %). [uses.plantnet-project.org](https://uses.plantnet-project.org/en/Aucoumea_klaineana_(PROTA))
- Prusament PETG data sheet: yield 47 MPa in plane, 30 +/- 5 MPa across layers, E 1.5/1.4 GPa. [cdn.shopify.com](https://cdn.shopify.com/s/files/1/1745/6181/files/PETG_TechSheet_ENG.pdf)
- Martins et al., Polymers 2024, 16, 1868: FFF PETG, R=0.2: 16.3 MPa range fails at ~13 000 cycles, 12.2 at ~31 000, 8.2 at ~130 000. No run-out seen. [www.mdpi.com](https://www.mdpi.com/2073-4360/16/13/1868)
- FFF fatigue limits at 1e6 cycles, R=0.05: ASA 8 MPa range (25 % of 31.7 MPa), Nylon 12 7.4 MPa, PC 3.6 MPa. [pmc.ncbi.nlm.nih.gov](https://pmc.ncbi.nlm.nih.gov/articles/PMC12845617/)
- Fiberon PA6-CF20 data sheet V1.1: dry 109/54 MPa (in plane/across layers), E 8.6/3.8 GPa; WET 54.7/25.5 MPa, E 2.5/1.06 GPa. [fiberon.polymaker.com](https://fiberon.polymaker.com/wp-content/uploads/TDS_FIBERON-PA6-CF20_V1.1_EN.pdf)
- Yoshihara & Maruta, Polymers 2019: XPS at 26 kg/m3, weakest direction: shear strength 0.157 MPa, G 4.5 MPa. [pmc.ncbi.nlm.nih.gov](https://pmc.ncbi.nlm.nih.gov/articles/PMC7023555/)
- Owens Corning bulletin 10015702 (ASTM C578): Type X (Foamular 150) 104 kPa, Type IV (250) 173 kPa compressive, 276/345 kPa flexural. [www.owenscorning.com](https://www.owenscorning.com/dms/10015702)
- DuPont Panel Core 30 XPS: C273 shear 35 psi, D1623 tension 65 psi, shear modulus 400 psi minimum. [www.dupont.com](https://www.dupont.com/products/styrofoam-brand-panel-core-30.html)
- 6061-T6: yield 276 typical, 240 MPa minimum; fatigue 96.5 MPa at 5e8 cycles (MatWeb/AA). 6105-T5 extrusion taken the same. [www.aerospacemetals.com](https://www.aerospacemetals.com/wp-content/uploads/2023/06/Aluminum-6061-T6-6061-T651.pdf)
- 316 annealed: 0.2 % yield 205 MPa minimum. [www.upmet.com](https://www.upmet.com/sites/default/files/products/datasheet/316316l-datasheet.pdf)
- 17-4PH: 760 MPa yield used here (Protolabs sheet, 110 ksi); H1025 bar is higher. Endurance 517 MPa in air (Xometry), knocked down to 200 MPa wet. [www.protolabs.com](https://www.protolabs.com/media/emjmi1sa/2025-043-stainless-steel-17-4-ph_data-sheet.pdf)
- RS PRO 20x20 slot-5 profile: I = 0.74 cm4. [docs.rs-online.com](https://docs.rs-online.com/d7d9/A700000016255268.pdf)
- WEST SYSTEM 105/206: tension 50 MPa. Bonded wood and foam joints are governed by the wood or foam, never by the epoxy. [cdn.shopify.com](https://cdn.shopify.com/s/files/1/1078/5560/files/WEST_SYSTEM_105_Resin_with_206_Slow_Hardener_TDS.pdf)
