# Monongahela: design issues

What the drawing and build reviews found, and what was done about it. State of 23 December, iteration 6, after the outside review.
Positions are in the boat frame: x forward from the transom, y to port, z up from the keel, mm. `s` is distance along the shaft, forward from the propeller centre.

**The model (`pep/cad/build.py`, `pep/design.yaml`), the drawings and the manual now agree.** Nothing has been built, weighed or tested.

## Where the design stands

| | Model | Target |
|---|---|---|
| All-up mass with 13.9 kg payload | 41.8 kg | 42.0 or less. The limit was 41.5; raised on 23 December to keep the cam buckles. 0.2 kg to spare, see O1 |
| Centre of gravity, from the transom | 721 | 710 to 728, aim for 715 to 726. At 700 the margin against porpoising is too small |
| Above the keel | 125 | 126 or less |
| Sideways | 6.6 to starboard | 3 to 11 to starboard, aim for 6. Lean at the dock 1 to 3.5° to starboard. The study is safe from 0; the 1° is margin for reading a phone |
| Draft at the transom, trim | 116, 1.1° bow up | - |
| Waterline to the hatch edge (marked downflooding point) | 216 | 76.2 by rule 12, 180 wished |
| Waterline to the push rod, cooling outlet, bilge outlet | 139, 143, 139 | 76.2 by rule 12. See O2 |
| Reserve buoyancy, flooded | 17.2 kg | 15 or more |
| Parts that overlap without a reason | none above 0.03 cm³ | none |
| Parts that touch nothing | none | none |
| Parts that cannot be put in (14 paths, 152 pairs checked) | none | none |

Four overlaps are allowed on purpose, each with its reason in `design.yaml`: the cone thread, two hoses pushed over their tubes, the rope round the tow ring.

## Open

| # | Point | What to do |
|---|---|---|
| O1 | **The mass has only 0.2 kg of margin** to the limit of 42.0 kg. Sheer strips were cut to 12 x 14 and the transom pad to 120 wide above z 170 to save weight; the structure study confirmed both. Cam buckles instead of plastic ones cost 0.2 kg (estimated). 41.8 kg rests on plywood at 500 kg/m³ (sheets on sale work out at 457 and 495), on 1.05 kg of wiring (0.73 kg from the wire list, the rest estimated) and on about 0.8 kg of fillets, screws and sealant that are estimates. The weight of the bilge hose (90 g/m) is an estimate too. | Weigh the first sheet, then every part. Do not cut foam to save weight. If it must get lighter: 3 mm hatch cover (0.28 kg) or the milled strut (0.37 kg). |
| O2 | Three holes are 139 to 143 mm above the water, not 180. They count as closed: bellows on the push rod, high vented loops in both hoses (GA-01). The deck itself is only 185 above it at the transom. | Accepted: almost twice the rule. Two clamps on each hose, check the bellows before each run. |
| O3 | **Strength: sizes and joints confirmed.** The study is finished: 128 of 148 checks pass, the other 20 have an answer in [its report](../../engineering/validation/structure/report.md). Last additions, for 9 g wave shocks: wide keel fillet and glass over the payload bearers, 21 g together, not in the model's 41.77 kg. Servo push rod against a stuck rudder (176 N at z 262): transom 2.6, shelf 3.9 with glass tape on both faces, 1.0 without. The new strut was checked with two angles as its foot: the web broke (0.43 when pulled aft at twice full thrust, needs 2; 0.95 when set down hard). With birch knees and 75 mm tape: 2.3 for the wood under the bolts (needs 2), 3.3 in the taped joints (needs 3). Strut web in its 20 mm deep epoxy filler: 3.7. Payload bearers with 75 mm tape: 4.0. Straps: 6. These need the slots round the tangs filled solid. Sizes already include its results so far (taller engine beds, taped thrust web, birch tow block, one cross bolt in the rudder stock). | Pull the rudder blade sideways to twice its load before racing (factor 1.95 hard over at 10 m/s; the autopilot limits the angle). Keep the speed limits by wave height of manual step 25. The 8 mm drain hole in the strut web is approved: within 10 mm of the centreline, edge sealed. The web uses 5 % of its strength there, the joint keeps 4.7. |
| O4 | **Tow strop.** A spliced loop of 8 mm rope needs about 750 mm round to hold its splice. The ring then hangs 330 ahead of the tube. | Tie it up against the stem with a rubber band. Ask the judges if a ring on a rope counts as the 2 in loop of rule 13. |
| O5 | Motor bolt circle, thread, shaft length and register are unknown (was B15). | Measure the motor when it arrives. Do not cut the plate before. |
| O6 | Shaft length depends on the real coupling (was A6). 777 mm assumes 11 mm of bore in each hub. | Measure, then cut. |
| O7 | The coupling has no torque rating from its seller, and the shear pin may break above the 15 Nm it should take (13.8 to 15.8 Nm by calculation; allowed 13.8 to 15). | Bench test: 20 Nm on the coupling, ten times. Break three pins. Over 15 Nm: turn them to 2.9 mm. |
| O8 | The servo horn on the parts list may not fit. | The horn must have a hole at 25 mm radius and fit the servo's teeth: check both. Servo mass is not published; 0.08 kg is assumed. |
| O9 | Plywood may arrive ripped to 406 wide (B11). The deck is 550 and the frames 530 wide. | Collect full sheets, or join deck and frames on the centreline with a 60 mm butt strap. |
| O10 | The blade tips leave 1.7 mm of metal to the rim of the 5-1/4 in bar (B3). | Hold it by the bore and the pin slot, as on M-06. |
| O11 | The bottom is slightly round forward, 2.2 mm at the bulkhead (B9). The frames are cut straight. | Scribe the bulkhead to the hull. Fill with thickened epoxy. |
| O12 | The 17-4PH bars come soft (condition A). | Age them (H900 or H1025) before use. Ask the machine shop. |
| O13 | The welded strut needs a TIG welder. | Ask the shop now. The other version is milled from 2 in 6061 plate in one piece, same outline, same bolts, 0.19 kg instead of 0.56. Its strength is not checked with the new shape. |
| O14 | Parts on `bom/sources/pep_missing.yaml` without a price: the M5 rod ends, the M5 x 45 and the M4 x 12 screws, and shop offcuts. Most other prices there were read in search results, not on the shop page. | Confirm at checkout. |

| O15 | Weight 6.6 mm to starboard **reduces the lean under power, does not remove it**: in simulation 4.5° to port at 10 m/s instead of 6.1°. At rest the boat leans about 1.9° to starboard. | Keep the payload trays at y +48 and -72. |
| O16 | The hatch latches are drawn as boxes. The real ones decide the holes in skirt and catch. | Measure one before you set the studs in the deck (H-04). |
| O17 | **Spray strakes: not on the first boat, recommended first upgrade.** One glue-on strip a side, `strakes: fitted: false` in `design.yaml`, sheet H-05, manual step 15a. Almost no drag saved; about 20 to 35 % more righting moment at 5° of heel in the flow study. They add 0.06 kg and leave 0.15 kg to the mass limit. The part ahead of x 1400, the glue joint and the wear of the edge are not checked by any study. Last flow run, 3° sideways: 10 % less push that rolls the boat inward. Not studied: sudden slides, heel and sideways slide together, waves; all runs were short. | Trials with the plain bottom first (T-42 and speed runs), then strakes, then the same trials again. |
| O18 | **Without the payload, never faster than 6 m/s.** The trim tabs are about twice as strong as the formula said. With 2° and no payload the trim falls to 0.6° at 10 m/s and the bow digs in with waves from behind (6 of 6 simulated runs). With payload 2° is right; 1° fails, and at 3° one of six runs digs in with 0.15 m waves from behind. **No other angle until a trim log on the water shows the real tab strength and the study is run again.** | Box and table in manual step 25. If the real boat balances behind 710, the payload goes forward, up to 45 mm (checked in the model: no clash, lifts out). The front bearer then carries about 70 % of the payload instead of 40 %: not in the strength study yet. |

## Found by the outside review, solved in the model and on the sheets

| # | Problem | Solution |
|---|---|---|
| R1 | **The strut could not be put in:** legs sloped 35° cannot slide through a slot straight up | Legs bend to upright tangs 9 below the skin. One bar each, inside radius 9, no weld at the bend. Upright slots at y ±60. Foot: two 12 mm birch knees between strut web and frame A, two M5 a tang, reached from both sides. The scoop moved to y -92 to clear them. The build now moves every part along its way in and stops if it hits something; the old strut fails that check |
| R2 | The front collar sat inside the thrust block, no key could reach it | Spacer sleeves 13 outside, 4 and 21.7 long. Collars at s 650.5 and 700, both in the open. Flats on M-05 moved |
| R3 | No way to pass a strap | Slots 28 x 4 in all bearers, five equal cam-buckle straps, rated break 900 N or more, on T-01. Battery bearers and packs 2 mm higher, payload 2 mm higher, to leave 6 mm of wood above the slot |
| R4 | Payload was not drawn | T-02: 1-1/2 x 4 x 9 in A36 bar, 6.95 kg, stamped, webbing handle |
| R5 | Bracket holes could not be sealed after the plate was bonded | Drill, fill, drill again on the bench, then bond the plate with waxed screws. Step 3, hold points 3 and 8 |
| R6 | M6 x 35 or 45 hits the strut web | M6 x 30 |
| R7 | No place for reset button, lamps, buzzer; mast not drawn | One row at x 1530, H-04. Mast on M-12 |
| R8 | Lower holes than the marked downflooding point | GA-01 says why they are closed. High loops at x 200 with a 3 mm vent hole. The bilge outlet moved to starboard: there was no room for both loops to port |
| R9 | No step for trays and straps; trays glued over the seal | Step 20a. Trays on M4 screws into inserts. Their holes were 2 from the edge of the bearer: moved to ±21 |
| R10 | Water trapped between the webs | Limber holes in thrust web, motor web and strut knees |
| R13 | Polymer bushes would run dry on the stand | Water on the bushes in every stand run |
| R14 | XT60 on the packs, XT90-S on the harness | Step 22, one lead at a time |
| R15 | Small ones | Split pin 1/16 in with 1.8 holes, rudder stock condition A aged to H1025, hatch skirt and bearers on H-03, push rod z 262 everywhere |

## Solved in this iteration

| # | Problem | Solution in the model |
|---|---|---|
| A1 | Two shaft sizes, 10 mm and 3/8 in | 3/8 in (9.525) everywhere, with bearings, seal, bushes and coupling that fit it. One bush in the strut, one in each end of the hull tube |
| A2 | Nothing held the thrust | 12 mm web across the V in front of the block, 410 wide, top at z 95, taped to the bottom on both faces: a hold point, without it the factor is 1.4 to 2.2 against 3. Block on it with 4 x M5. Second web at x 905 to 917 against motor rocking. Engine beds glued between the two |
| A3 | Collars could slip | Flats under the set screws. Block at s 664 to 686. See also R2 |
| A4 | The strut could not be put in | First try: no pads, legs through slots, angles on the web. Not good enough: see R1 and O3 |
| A5 | Coupling did not fit the plate | D30-L35, 30 mm through a 36 mm hole. Rating: O7 |
| A7 | No place for the shear pin | Pocket in the front face of the hub, hole in the shaft, loose 8.6 mm sleeve that keeps the blades off the strut when the pin breaks |
| A8 | Tail cone could unscrew | 3/8-24 thread and a split pin |
| A9 | Hull tube too short for the seal | 150 mm, s 440 to 590, seal housing on its forward end |
| A10 | No joint between rudder blade and stock | 18 mm boss, 28 mm of stock glued in, one M4 cross bolt 19 below the blade top. Strength: O3 |
| A11 | Rudder bracket 0.87 kg | Milled to base, two lugs and a web: 0.29 kg, with polymer bushes |
| A12 | Push rod hole too low | Stock 240 above the blade, hole at z 262 with a bellows, 140 above the water |
| A13 | Bracket bolts out of reach | Tapped backing plate 70 x 110 x 6, bonded in before the strut web; bolts go in from outside |
| A14 | Battery touched the motor plate | Plate 112 wide. Packs lie flat, one on the other, inner face at y -91. They lift straight out through the hatch |
| A15 | Hatch cover had no latches and no seat for its seal | 12 x 12 ledge round the coaming, 22 mm overhang with skirt, eight latches |
| A16 | Batteries, payload, controller, case unsupported | Two 12 mm cross-bearers under each, trays, straps |
| A17 | The propeller was left-handed | Fixed in `shared/cad/propeller.py`: `hand=1` is right-handed. `engineering/tests/test_propeller.py` reads the hand from the shape and fails on the old code. The exported STEP and STL were checked too |
| B1 | Stainless strut heavier than allowed | Accepted, 0.56 kg |
| B2 | 2.5 mm between propeller and strut | Barrel starts at s 23: 5.5 mm to the barrel, 4 to the bush flange |
| B4 | Engine beds too low for bolts | Top at z 60, and 82 aft of x 755 where the upper bolts are |
| B5 | Bow eye touched nothing; then the 3/8 in U-bolt failed the strength check (1.21 ahead, 0.87 at 30°, needs 3) | 5/8 in tube glued across the bow through a birch plywood block, rope strop, 316 ring 60 mm inside. Factor 3 or better at 1205 N in the strength model. Pull test 1250 N, once, straight ahead, held at the rudder bracket (lowest factor 2.1, transom core). The pull 30° to the side is calculated only. The bow is now in the model |
| B6 | Bow out of reach after decking | 4 in screw-in plate at x 1840 |
| B7 | Frames stopped short of the deck | They reach it, with notches for the sheer strips |
| B8 | Transom missing from the model | Added |
| B10 | Stitch holes did not match | Same spacing along both edges of each seam, frame lines marked |
| B12 | Servo supply too weak | Own 8.4 V, 10 A supply on the separate 12 V side (`pep/electrical`) |
| B13 | Cooling water and fan not drawn | Scoop at x 130, outlet at z 262, hose run and fan in the model. Tube 1/4 in, so the 6 mm hose fits |
| B14 | No bilge pump position | At the keel, x 300, outlet in the starboard side at z 264 |
| B16 | Motor plate not fixed | Two slotted 50 x 50 x 6 angles, M6 to the beds, M5 to the plate |
| B17 | Foredeck doubler missing | 4 mm under the deck, x 1624 to 2080 |
| B18 | Nothing to glue the deck to | 12 x 14 pine strips inside both sides |
| B19 | Foam could not go in | Three lengths a side. Inner face at y 176, 36.5 L |
| B20 | Trim tab angle fixed | Printed wedge shims, 2° only (see O18); tabs from 2 mm 5052. **M-10 had the wedge upside down until this version:** thick edge down bends the tab up. It is thick edge up now, and the build checks the direction |

The payload moved in and down (y +48 and -72, block middle at z 75). That lowers the centre of gravity by about 4 mm and is easy to undo by mistake: keep the trays where T-01 shows them.

## Also know

- **Never run the bushes dry.** Water on the strut bush and into the hull tube whenever the shaft turns on land.
- **Shaft can only be drawn out aft, with the rudder off.** The rudder drops down, so the stand must leave 350 mm under the keel at the transom.
- **Payload trays unscrew** to reach the seal housing at x 580.
- **Metals:** stainless in aluminium corrodes in brackish water at Portsmouth. Use anti-seize on every bolt and rinse with fresh water.
- **Motor vibration:** the last study had the motor rocking near 62 Hz with a dry hull, and the shaft turns at 66 Hz at cruise. The motor web and the taller beds are not in that number yet. No long bench runs near 4,000 rpm. Do the tap test afloat.
- **Parts list:** the small parts are in `bom/sources/pep_missing.yaml` with quantity, shop, link and price. `ubolt_2in` is no longer needed for this boat.
- **Known leftover, turning inertia:** `hydro: izz: 14` in `design.yaml` is too high for the simple turning model. The mass model gives about 9.4 kg m². The race simulations use the right value, and steady turns do not depend on it. Do not use the 14 for new work on how fast the boat starts or stops a turn.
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
| Strut bolts, x 47, z 46 and 64 | 180 mm aft of the opening, through frame A (340 x 160 mm) | arm and spanner fit: 40 mm free inboard, 32 mm outboard of each bolt, checked in the model |
| Rudder servo, x 70 | same | fits |
| Red button and disconnect, x 1450 | 160 mm forward of the opening | fits if the power case is out |
| Mast, antenna, tow block | 4 in inspection plate at x 1840 | one hand |
