# Monongahela: design issues

What the drawing and build reviews found, and what was done about it. State of 23 December, iteration 6.
Positions are in the boat frame: x forward from the transom, y to port, z up from the keel, mm. `s` is distance along the shaft, forward from the propeller centre.

**The model (`pep/cad/build.py`, `pep/design.yaml`), the drawings and the manual now agree.** Nothing has been built, weighed or tested.

## Where the design stands

| | Model | Target |
|---|---|---|
| All-up mass with 13.6 kg payload | 41.5 kg | under 41. **Missed by 0.5 kg**, see O1 |
| Centre of gravity, from the transom | 726 | 710 to 725. Keep it at 725 or a little more: 20 further aft makes the boat porpoise |
| Above the keel | 124 | 126 or less |
| Sideways | 2 to starboard | 0 to 5 to starboard |
| Draft at the transom, trim | 114, 1.0° bow up | - |
| Waterline to the hatch edge (marked downflooding point) | 218 | 76.2 by rule 12, 180 wished |
| Waterline to the push rod, cooling outlet, bilge outlet | 146, 145, 140 | 76.2 by rule 12. See O2 |
| Reserve buoyancy, flooded | 17.6 kg | 15 or more |
| Parts that overlap without a reason | none above 0.03 cm³ | none |
| Parts that touch nothing | none | none |

Four overlaps are allowed on purpose, each with its reason in `design.yaml`: the cone thread, two hoses pushed over their tubes, the rope round the tow ring.

## Open

| # | Point | What to do |
|---|---|---|
| O1 | **The mass has no margin.** 41.5 kg rests on plywood at 500 kg/m³ (sheets on sale work out at 457 and 495), on 1.05 kg of wiring (0.73 kg from the wire list, the rest estimated) and on about 0.9 kg of fillets, screws and straps that are estimates. | Weigh the first sheet, then every part. Do not cut foam to save weight. If it must get lighter: 3 mm hatch cover (0.28 kg) or the milled strut (0.36 kg). |
| O2 | Three sealed holes are 140 to 145 mm above the water, not 180. The deck itself is only 185 above it at the transom. | Accepted: almost twice the rule. Two clamps on each hose, check the bellows before each run. |
| O3 | **Rudder joint, webs and shaft: final strength run still going.** Sizes already include its results so far (taller engine beds, taped thrust web, birch tow block, one cross bolt in the rudder stock). | Wait for the structure report before cutting M-08 and the shaft. |
| O4 | **Tow strop.** A spliced loop of 8 mm rope needs about 750 mm round to hold its splice. The ring then hangs 330 ahead of the tube. | Tie it up against the stem with a rubber band. Ask the judges if a ring on a rope counts as the 2 in loop of rule 13. |
| O5 | Motor bolt circle, thread, shaft length and register are unknown (was B15). | Measure the motor when it arrives. Do not cut the plate before. |
| O6 | Shaft length depends on the real coupling (was A6). 777 mm assumes 11 mm of bore in each hub. | Measure, then cut. |
| O7 | The coupling has no torque rating from its seller, and the shear pin may break above the 15 Nm it should take (13.8 to 15.8 Nm). | Bench test: 20 Nm on the coupling, ten times. Break three pins. Over 15 Nm: turn them to 2.9 mm. |
| O8 | The servo horn on the parts list may not fit. | The horn must have a hole at 25 mm radius and fit the servo's teeth: check both. Servo mass is not published; 0.08 kg is assumed. |
| O9 | Plywood may arrive ripped to 406 wide (B11). The deck is 550 and the frames 530 wide. | Collect full sheets, or join deck and frames on the centreline with a 60 mm butt strap. |
| O10 | The blade tips leave 1.7 mm of metal to the rim of the 5-1/4 in bar (B3). | Hold it by the bore and the pin slot, as on M-06. |
| O11 | The bottom is slightly round forward, 2.2 mm at the bulkhead (B9). The frames are cut straight. | Scribe the bulkhead to the hull. Fill with thickened epoxy. |
| O12 | The 17-4PH bars come soft (condition A). | Age them (H900 or H1025) before use. Ask the machine shop. |
| O13 | The welded strut needs a TIG welder. | Ask the shop now. The other version is milled from 2 in 6061 plate in one piece, same outline, same bolts, 0.19 kg instead of 0.55. Its strength was checked, but with the old mounting pads: check it again before using it. |
| O14 | Two parts on `bom/sources/pep_missing.yaml` have no price: the M5 rod ends and the M5 x 45 screws. Most other prices there were read in search results, not on the shop page. | Confirm at checkout. |

## Solved in this iteration

| # | Problem | Solution in the model |
|---|---|---|
| A1 | Two shaft sizes, 10 mm and 3/8 in | 3/8 in (9.525) everywhere, with bearings, seal, bushes and coupling that fit it. One bush in the strut, one in each end of the hull tube |
| A2 | Nothing held the thrust | 12 mm web across the V in front of the block, 410 wide, top at z 95, taped to the bottom on both faces: a hold point, without it the factor is 1.4 to 2.2 against 3. Block on it with 4 x M5. Second web at x 905 to 917 against motor rocking. Engine beds glued between the two |
| A3 | Collars could slip | Flats under the set screws. Block at s 664 to 686 |
| A4 | The strut could not be put in | No pads. The legs pass up through slots and bolt to angles on the strut web |
| A5 | Coupling did not fit the plate | D30-L35, 30 mm through a 36 mm hole. Rating: O7 |
| A7 | No place for the shear pin | Pocket in the front face of the hub, hole in the shaft, loose 8.6 mm sleeve that keeps the blades off the strut when the pin breaks |
| A8 | Tail cone could unscrew | 3/8-24 thread and a split pin |
| A9 | Hull tube too short for the seal | 150 mm, s 440 to 590, seal housing on its forward end |
| A10 | No joint between rudder blade and stock | 18 mm boss, 28 mm of stock glued in, one M4 cross bolt 19 below the blade top. Strength: O3 |
| A11 | Rudder bracket 0.87 kg | Milled to base, two lugs and a web: 0.29 kg, with polymer bushes |
| A12 | Push rod hole too low | Stock 248 above the blade, hole at z 267 with a bellows, 145 above the water |
| A13 | Bracket bolts out of reach | Tapped backing plate 70 x 110 x 6, bonded in before the strut web; bolts go in from outside |
| A14 | Battery touched the motor plate | Plate 112 wide. Packs lie flat, one on the other, inner face at y -91. They lift straight out through the hatch |
| A15 | Hatch cover had no latches and no seat for its seal | 12 x 12 ledge round the coaming, 22 mm overhang with skirt, eight latches |
| A16 | Batteries, payload, controller, case unsupported | Two 12 mm cross-bearers under each, trays, straps |
| A17 | The propeller was left-handed | Fixed in `shared/cad/propeller.py`: `hand=1` is right-handed. `engineering/tests/test_propeller.py` reads the hand from the shape and fails on the old code. The exported STEP and STL were checked too |
| B1 | Stainless strut heavier than allowed | Accepted, 0.55 kg |
| B2 | 2.5 mm between propeller and strut | Barrel starts at s 23: 5.5 mm to the barrel, 4 to the bush flange |
| B4 | Engine beds too low for bolts | Top at z 60, and 82 aft of x 755 where the upper bolts are |
| B5 | Bow eye touched nothing; then the 3/8 in U-bolt failed the strength check (1.21 ahead, 0.87 at 30°, needs 3) | 5/8 in tube glued across the bow through a birch plywood block, rope strop, 316 ring 60 mm inside. Factor 3 or better at 1205 N in the strength model. Pull test 2400 N. The bow is now in the model |
| B6 | Bow out of reach after decking | 4 in screw-in plate at x 1840 |
| B7 | Frames stopped short of the deck | They reach it, with notches for the sheer strips |
| B8 | Transom missing from the model | Added |
| B10 | Stitch holes did not match | Same spacing along both edges of each seam, frame lines marked |
| B12 | Servo supply too weak | Own 8.4 V, 10 A supply on the separate 12 V side (`pep/electrical`) |
| B13 | Cooling water and fan not drawn | Scoop at x 130, outlet at z 262, hose run and fan in the model. Tube 1/4 in, so the 6 mm hose fits |
| B14 | No bilge pump position | At the keel, x 300, outlet in the port side at z 264 |
| B16 | Motor plate not fixed | Two slotted 50 x 50 x 6 angles, M6 to the beds, M5 to the plate |
| B17 | Foredeck doubler missing | 4 mm under the deck, x 1624 to 2080 |
| B18 | Nothing to glue the deck to | 12 x 18 pine strips inside both sides |
| B19 | Foam could not go in | Three lengths a side. Inner face at y 176, 36.5 L |
| B20 | Trim tab angle fixed | Printed wedge shims, 2° as standard, 0.5 flat, 1, 3 and 4° as spares; tabs from 2 mm 5052. **M-10 had the wedge upside down until this version:** thick edge down bends the tab up. It is thick edge up now, and the build checks the direction |

The payload moved in and down (y ±62, block middle at z 73). That lowers the centre of gravity by about 4 mm and is easy to undo by mistake: keep the trays where T-01 shows them.

## Also know

- **Shaft can only be drawn out aft, with the rudder off.** The rudder drops down, so the stand must leave 350 mm under the keel at the transom.
- **Payload trays unscrew** to reach the seal housing at x 580.
- **Metals:** stainless in aluminium corrodes in brackish water at Portsmouth. Use anti-seize on every bolt and rinse with fresh water.
- **Motor vibration:** the last study had the motor rocking near 62 Hz with a dry hull, and the shaft turns at 66 Hz at cruise. The motor web and the taller beds are not in that number yet. No long bench runs near 4,000 rpm. Do the tap test afloat.
- **Parts list:** the small parts are in `bom/sources/pep_missing.yaml` with quantity, shop, link and price. `ubolt_2in` is no longer needed for this boat.
- **Tools to borrow or buy:** digital scales (5 kg by 1 g, 50 kg), dial gauge with magnetic base, V-blocks, feeler gauges, torque wrench 2 to 25 Nm, taps M5 and M6, dye-penetrant kit, accelerometer that records at 200 Hz or faster.

## Tolerances that matter

| Feature | Limit | Why |
|---|---|---|
| Shaft run-out over 777 mm | 0.1 mm | bare span of about 418 mm between bushes |
| Shaft to motor offset at the coupling | 0.2 mm, tilt 0.5 degree | jaw coupling allows about 0.4 mm short-time offset in a slam |
| Gap at the coupling spider | 1 mm | the shaft grows 0.3 mm when warm |
| Strut bore to shaft line | 0.3 mm after the glue sets | bushes run on the edge otherwise |
| Propeller hand | right: clockwise seen from aft | its torque heels the boat to port, the weight is to starboard |
| Propeller bore | 9.525 H7 | balance and pin load |
| Hull twist, transom to frame B | 2 mm across the chines | a twisted bottom steers and heels the boat |
| Bottom flatness, aft 900 mm, along the boat | 1 mm under a 600 mm straightedge | a hook or bump changes the trim |

## Build order

This order works on the model, and it is the one in the [build manual](build-manual.md):

panels, transom, frames, inside glass, rudder backing plate, strut web, thrust web, beds, motor web, bearers, servo shelf, bow block and tow tube, sheer strips, side foam, wiring for the bow, deck, outside glass, coaming, paint,
strut, tube and seal, shaft from aft, thrust block, motor, propeller, rudder last.

Reach after decking, from the model:

| Place | Reach from the hatch | Result |
|---|---|---|
| Thrust block, coupling, motor bolts | directly under the opening | hand and wrench fit |
| Seal housing, x 580 | under the opening, between the payload trays | payload and trays out first |
| Strut bolts, x 47 | 180 mm aft of the opening, through frame A (340 x 160 mm) | arm and ratchet fit; T-nuts on the aft side |
| Rudder servo, x 70 | same | fits |
| Red button and disconnect, x 1450 | 160 mm forward of the opening | fits if the power case is out |
| Mast, antenna, tow block | 4 in inspection plate at x 1840 | one hand |
