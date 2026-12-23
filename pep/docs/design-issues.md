# Monongahela: design issues found while drawing and planning the build

Found by checking the CAD (`pep/cad/build.py`), the parts list and the build order against each other. Nothing here has been changed in the design.
Positions are in the boat frame: x forward from the transom, y to port, z up from the keel, mm. `s` is distance along the shaft, forward from the propeller centre.
"Proposed" fixes need a yes from whoever owns `design.yaml`. The drawings show the fix where the drawn part cannot be made, and say so on the sheet.

Checked against the parts list of 23 December, with the 3/8 in shaft line.

**A** = cannot be built, fitted or run safely as drawn. **B** = needs a decision or a part before that build step. **C** = tidy up.

## A. Fix before ordering or cutting

| # | Problem | Evidence | Proposed fix |
|---|---|---|---|
| A1 | **Two shaft sizes.** The parts list has a 3/8 in line (9.525 mm). `design.yaml`, the CAD and the strength study's baseline have 10 mm. | `bom/sources/shaftline.yaml` against `components.shaft.dia_mm`. The study fails 3/8 in at 12 m/s (factor 1.91) and in turns (1.82; needs 2). It passes with run-out under 0.1 mm and the strut 36 mm from the propeller instead of 42. | Put 3/8 in into `design.yaml`, and `from_prop_mm` 36 only if B2 is solved too. Or go back to 10 mm everywhere. The drawings follow the parts list: 3/8 in. Limit run-out to 0.1 mm. |
| A2 | **Nothing holds the thrust.** The thrust block floats between the engine beds and touches nothing. | Block x 672 to 696, y ±22. Beds are at y ±60 to 72. Gap 38 mm each side, 8 mm below. Load 260 N. | 12 mm plywood web across the V in front of the block, 410 wide, top at z 95, glued to the bottom (F-05). Bolt the block to it with 4 x M5. The structure study already recommends two such webs for motor vibration. The second one, at the front of the motor, clashes with the battery packs at x 880; x 905 to 917 is free. |
| A3 | **The shaft collars may slip.** They were missing; the parts list now has two set-screw collars. | A set screw does not bite into a 40 HRC shaft. The aft collar carries the full thrust, 260 N, and more in a slam. | Grind a 0.5 mm flat under each set screw, or buy two-piece clamping collars. Pull test at 520 N. The CAD block sits at s 682; move it to s 664 to 686 to make room. |
| A4 | **The V-strut cannot be put in.** The bearing barrel must stay outside the hull and the pads inside, but it is one piece. | Pads 48 x 34 mm; leg slots about 35 x 7 mm. The barrel is Ø24 x 44. Neither end passes the slot. | Leave the pads off. The legs pass up through the slots and bolt to angle brackets on the strut web, two M5 per leg. |
| A5 | **Coupling: solved by the parts list, but not rated.** An L075 (44 mm) did not fit the 36 mm plate hole. The D30-L35 now listed (30 mm) does. | The seller gives no torque rating. It has to carry 6.9 Nm steadily and 13 to 18 Nm when the pin breaks. | Ask the seller, or test: 20 Nm on the bench, ten times, no crack or slip. |
| A6 | **Shaft length depends on parts nobody has measured.** | CAD: 783 mm, with a 40 mm coupling. The real one is 35 mm. Hub bore depth and motor shaft length are not published. | Cut last. The drawing says 777 mm for 11 mm of bore in each hub. |
| A7 | **The shear pin is on the parts list but nothing takes it.** No hole in the shaft, no slot in the hub, in `design.yaml` or the CAD. Without the pin a jammed propeller breaks the shaft. | Structure study: 134 Nm from the rotor against 86 Nm yield. A 3 mm brass pin breaks at 13 to 18 Nm. | Closed slot in the front face of the hub, hole through the shaft (M-05, M-06). The pin also takes the thrust from the hub, which has nothing else to push on. |
| A8 | **The tail cone has no thread and no lock.** With a right-hand propeller and a right-hand thread, drag on the cone unscrews it, most of all after the pin breaks. | CAD cone is a plain 10.1 mm bore, 16 mm deep. | Thread 3/8-24 and a 2 mm stainless split pin through cone and shaft. Check it before every run. |
| A9 | **The hull tube on the parts list is too short.** It is 5 in (127 mm). The CAD tube (110 mm) is shorter still. | It must start at s 440 to cover the slot in the bottom. At 127 mm it ends at s 567. A 26 mm housing for the 20 mm seal needs 13 mm of radius from s 580 to 602. At s 557 only 11.7 mm is free above the keel. | Order 6 in and cut to 150 mm (s 440 to 590). Turn the seal housing from the bearing-block bar (M-03). |
| A10 | **The rudder stock is thicker than the blade, and the joint is not designed.** | Stock 12 mm, blade 8 mm, stock runs 30 mm into the blade. 17-4PH cannot be welded to 6061. The 3/8 in bar on the parts list makes the blade but leaves no metal round a 12 mm stock. | Mill the blade from 3/4 in 6061 bar with a boss at the top 30 mm, 12 mm bore, stock bonded and held with two M4 cross bolts (M-08). The structure study treated blade and stock as one piece: check the joint. |
| A11 | **The rudder bracket weighs 0.87 kg as drawn, not 0.25 kg.** | CAD volume 321 cm³ of solid aluminium. | Mill it as a base plate, two lugs and a web (drawing M-09). Fit two flanged polymer bushes; the CAD has none. |
| A12 | **Rudder pushrod: no hole, and the obvious place breaks the flooding rule.** | Tiller is at z 144, static waterline at the transom is z 110. An open hole there is 34 mm above the water. PEP rule 12 asks for 76 mm. | Lengthen the stock from 130 to 205 mm so the tiller sits at z 219, level with the servo. Put the hole at z 190 or higher and fit a rubber bellows. |
| A13 | **Lower rudder bracket bolts cannot be reached with a wrench.** | Study pattern 30 x 50: lower bolts at z 55, inside face x 14. The strut web starts at x 35 and is 85 high. 21 mm is left, 18 with the backing plate. | Tap the backing plate M6, make it 70 x 110 x 6 mm, and bond it in before the strut web. Bolts then go in from outside. Spread them to 30 x 86 so a socket clears the lugs (M-09). |
| A14 | **Battery pack 1 touches the edge of the motor plate.** | Both are at y -80, x 743 to 763, z 73 to 95. Clearance 0.0 mm. A metal edge against a lithium pack is a fire risk. | Move both packs so the inner face is at y -90 or beyond, or trim the plate to y ±74. Add a plywood side to the tray. |
| A15 | **No hold-downs for the hatch cover, and nowhere to seat its seal.** | No latches or hinges in CAD or BOM. The coaming edge is 4 mm wide, the seal strip 9.5 mm. The opening is 1060 x 330 mm. | Glue a 12 x 12 mm strip round the outside of the coaming top. Seal lands on 16 mm. Eight small stainless draw latches, about 300 mm apart. |
| A16 | **Batteries, payload, controller and power box have no supports.** | Nothing holds them up in the CAD: gaps to the hull are 22 to 26 mm at the packs and the controller. The payload trays touch at one edge only. | Two plywood cross-bearers under each item, cut to the V. Glue in before the deck. Four 40 x 40 mm feet per payload tray, one 20 mm strap per pack, as in the structure study. |
| A17 | **The propeller in the CAD is left-handed.** The code says right-handed. Port and starboard were swapped when it was written, the same mistake as in iteration 4. | In `propeller()` with `hand=1`, the front edge of the top blade is at +y, which is port. So it has to turn anticlockwise seen from aft to push forward. Its torque then heels the boat to starboard, and the design puts the balancing weight on that same side. | Fix the sign in `shared/cad/propeller.py` so that `hand=1` is right-handed. Until then do not mill `pep/cad/out/print/propeller.stl`. `pep/drawings/full_size/M-06-propeller.step` is right-handed: the drawings check the hand from the shape every time they are made. Set the motor to turn clockwise seen from aft. |

## B. Decide before that step

| # | Problem | Evidence | Proposed fix |
|---|---|---|---|
| B1 | The strut is now stainless, and twice its weight allowance. | Parts list: 316 legs, 304 barrel, welded. That is 0.55 kg; `design.yaml` says 0.25. The strength check used 6061. It needs a TIG welder. | Accept 0.3 kg more at the stern and trim for it, or mill it from 2 in 6061 plate (0.18 kg). Ask the shop which it can do. |
| B2 | Propeller to strut clearance is 2.5 mm. | Blade edge at s 17.5, barrel at s 20. | Shorten the barrel's aft end by 3 mm or accept 2.5 mm and check it with a feeler gauge with the shaft pushed forward. End play must stay under 0.2 mm. |
| B3 | Propeller blank: thickness solved, rim still tight. | The parts list now says to order 2 in (50.8 mm) for a propeller 38.0 long. The bar is 133.4 mm round for a 130 mm propeller: 1.7 mm at the rim. | Hold it by the bore and the pin slot, as on M-06. |
| B4 | The engine beds are too low to bolt anything to. | 14 mm of wood: z 30 to 44. An M6 bolt with an 18 mm washer does not fit. | Raise the top to z 60 (F-05). |
| B5 | Bow eye does not touch the bow, and the bolt on the BOM is too weak. | Eye centre x 2190, z 215. The keel line is at z 238 there. The CAD hull stops at x 1985; the last 215 mm are missing. A 5/16 in U-bolt has a factor of 1.27 at a 3 g snatch, needs 3. | 3/8 in U-bolt through the keel line at about x 2100 with an 18 x 60 x 120 mm block inside. Add the bow to the CAD. |
| B6 | Fasteners in the bow can never be reached after decking. | Mast (x 1720), antenna and status light (x 1650) and the bow eye are forward of the closed bulkhead at x 1620. | 4 to 5 in screw-in inspection plate in the foredeck near x 1840, or captive nuts bonded in first. Seal the cables where they cross the bulkhead. |
| B7 | Frames stop 4.6 mm short of the deck. | `frame()` insets the whole outline, top edge included: top at z 295.4, deck at z 300. Same for the bulkhead, which must be watertight. | Drawings F-01 to F-03 raise the top edge to z 300. |
| B8 | The 4 mm transom is missing from the 3-D model. | `hull_solid(PLY)` is open at x 0. The panel is only in the DXF. Area 0.124 m², about 0.35 kg. | Add it. |
| B9 | The bottom frames are cut straight but the bottom is slightly round forward. | Developed surface against a straight line: 2.2 mm at the bulkhead, 2.6 mm at x 1400. | Fit the bulkhead by scribing. Fill with thickened epoxy. |
| B10 | Stitch holes in the DXF do not match across a seam. | Each panel is drilled every 150 mm along its own outline from its own start point. The station marks in `cut_files` are an empty loop. | Use the holes and station marks on H-02. Do not drill from the DXF. |
| B11 | Plywood as ordered is too narrow for the deck and frames. | BOM note: sheets ripped to 16 in (406 mm) for shipping. Deck is 550 wide, frames 538. Hull panels are 224 and 233 and fit. | Collect full sheets, or join deck and frames on the centreline with a 60 mm butt strap. |
| B12 | The rudder servo has the wrong supply. | Full deflection needs 3.5 Nm at 10 m/s and 5.0 Nm at 12 m/s. The new servo gives 4.4 Nm, but at 8.4 V with 7 A. `pep/electrical/netlist.yaml` gives it 5.2 V from a 5 A supply behind a 5 A fuse. | An 8.4 V, 7 A or more supply and a larger fuse. Check the wire. The autopilot already cuts the rudder angle above 6.5 m/s. Test with a spring scale at the tiller. |
| B13 | Water pick-up, pipe run and outlet for the cooling are not drawn. The 80 mm fan has no place. | Only "5 mm copper tube, plate, fan" in the BOM. Thermal study needs 0.3 m of tube in the plate and a 5 mm bore pick-up. | Scoop aft of frame A, outlet through the transom at z 190 or higher so a loose hose cannot flood the boat from outside by siphon. Clip the fan to frame B, blowing aft on the motor. |
| B14 | No bilge pump position or outlet, and it is not in the mass table. | Netlist puts the pump at the battery. | Pump at the keel, x about 300: the shaft is still outside the hull there, and water runs aft at rest. Forward of x 450 the shaft is in the way. Outlet through the side at z 230. |
| B15 | Motor bolt circle, thread, shaft length and register are unknown. | The structure study assumed 50 mm. The seller publishes only 80 x 107 mm and a 12 mm shaft. No drawing was found. | Do not cut the plate until the motor is measured. |
| B16 | The plate has no fixing to the beds. | It crosses the bed tops by about 5 mm. No bolts or brackets in CAD. | One 50 x 50 x 6 mm angle on each side, slotted for alignment, M6 to the bed, M6 to the plate. |
| B17 | A foredeck doubler (5 mm) is in the design log but not in `design.yaml`, CAD or BOM. | Tow at 3 g: factor 2.99 against 3. | Glue 4 mm offcut under the deck, x 1620 to 2100, from the spare ply. |
| B18 | No strip to glue the deck to. | Side and deck are both 4 mm. The inside of the joint cannot be reached forward of x 1450 once the deck is on. | 12 x 18 mm softwood strip inside the sheer, both sides. About 0.45 kg for the pair in pine; check the weight budget. |
| B19 | Side foam cannot go in as one piece. | One block 1580 mm long passes through two frames in the CAD. | Three lengths a side: x 20 to 166, 174 to 926, 934 to 1600. Two layers of 2 in board. |
| B20 | Trim tab angle cannot be set as drawn. | A 22 mm flange lies flat on the transom, so the tab is fixed. No tab sheet in the BOM. | Wedge shims 0 to 4 degrees behind the flange, printed. Tab in 2 mm 5052 or 316 sheet. |

## C. Smaller points and missing parts

- **Not on the parts list:** see the table below.
- **Heat treatment:** two 17-4PH bars on the list come in condition A, which is soft. They must be aged (H900 or H1025) in a furnace before use. Ask the machine shop.
- **Motor plate thickness:** design 6 mm, BOM "5 mm plate". Use 6 mm or 1/4 in.
- **Laminated 12 mm parts:** engine beds, strut web, transom pad and the new webs need three layers of 4 mm. Nothing else on the order is 12 mm thick.
- **Masses that are guesses.** `design.yaml` against CAD volume: motor plate 0.40 / 0.16 kg, each engine bed 0.22 / 0.03, frames about double their plywood, hatch cover 0.75 / 1.03. The motor plate and beds may include brackets that are not drawn.
- **Weight will grow.** The items in A2, A5, A15, A16, B8, B14 and B18 are not in the 38.1 kg. Estimate 2 to 3 kg. Weigh every part and update `design.yaml`.
- **Two different sideways centres of gravity:** the CAD gives 4 mm to starboard, the design log says 6 mm.
- **Shaft can only be drawn out aft, with the rudder off.** The rudder drops down, so the stand must leave 350 mm under the keel at the transom.
- **Battery pack 2 is partly under the deck edge** (y -170, opening to -165). Tilt it in, before pack 1.
- **Power box is 6 mm from frame B and 2 mm from the hull.** Lift 5 mm for the bearers.
- **Metals:** stainless in aluminium corrodes in brackish water at Portsmouth. Use anti-seize on every bolt and rinse with fresh water.
- **Motor vibration:** the motor rocks near 62 Hz with a dry hull and the shaft turns at 66 Hz at cruise. No long bench runs near 4,000 rpm. Do the tap test afloat.

## Parts missing from the parts list

Checked against `bom/select.yaml`, PEP and shared sections, on 23 December. Quantities are for one boat, from the drawings, without spares unless noted. No prices: none have been looked up.
"Shop" means a university shop may have it. Ask first.

| Item | Quantity | Where used |
|---|---|---|
| Hull tube 304, 5/8 in x 0.065 in, **6 in** long (the list has 5 in) | 1 | M-03 |
| 6061 bar 3/4 x 2-1/2 in, 7 in long | 1 | rudder blade with boss, M-08 |
| 6061 bar 2 x 4 in, 110 mm long | 1 | rudder bracket, M-09 |
| 6061 plate 6 mm: 112 x 78, 110 x 65, 110 x 70 mm | 1 each | motor plate, controller plate, rudder backing plate. The list has one unsized 5 mm plate |
| 6061 angle 50 x 50 x 6 mm, 100 mm | 1 | motor plate angles, M-04 |
| 6061 angle 25 x 25 x 3 mm, 80 mm | 1 | strut angles, M-02 |
| 6061 round 1 in, 40 mm (shop) | 1 | tail cone, M-06 |
| Sheet 2 mm, 5052 or 316: 130 x 100 mm (shop) | 1 | trim tabs, M-10 |
| Flanged polymer bush, 12 mm bore, 14 mm outside, 10 long | 2 | rudder bracket, M-09 |
| Split pin 2 x 25 mm, stainless | 10 | tail cone, a new one each time |
| M5 T-nuts, stainless | 4 | strut web, F-05 |
| M6 x 35 A4 screws | 8 | rudder bracket 4, engine beds 4. Check the M6 kit first |
| M5 x 45 A4 screws with nyloc nuts | 4 | thrust block, M-03 |
| M4 x 25 A4 screws | 8 | trim tabs 6, rudder stock 2. Check the small kit first |
| 3/8 in U-bolt, 2 in inside, with plate 100 x 40 x 3 mm | 1 | tow eye, M-11. The two 5/16 in U-bolts on the list are too weak |
| Hardwood block 120 x 60 x 18 mm (shop) | 1 | behind the tow eye |
| Tiller arm, clamping, 12 mm bore | 1 | rudder stock |
| Push rod 3 mm, 250 mm, with two ball ends | 1 set | servo to tiller |
| Rubber bellows for the push rod | 1 | transom, z 219 |
| Small stainless draw latches | 8 | hatch, H-04 |
| Softwood strip 12 x 18 mm, 2.2 m | 2 | sheer strips |
| Softwood strip 12 x 12 mm, 3 m | 1 | hatch ledge |
| Softwood strip 12 x 18 mm, 1 m | 1 | hatch cover stiffeners |
| Screw-in inspection plate, 4 in | 1 | foredeck, B6 |
| Straps: 20 mm / 25 mm with quick buckle | 4 / 4 | packs 4; payload 2, power case 2 |
| Silicone hose, 6 mm bore | 3 m | cooling, M-07 |
| Small hose clamps | 10 | cooling, two at the scoop |
| Tube 6 mm outside, 5 bore or as near, copper or stainless, 100 mm | 1 | scoop and outlet |
| Bilge hose 1-1/8 in, 1.5 m, with skin fitting | 1 | bilge pump, B14 |
| Straight 3/8 in bar, 1 m | 1 | alignment. It is not the shaft |
| Copper wire 18 ga, 25 ft | 1 more | stitching needs 11 m, one roll is 7.6 m |
| Glass tape 3 in, 10 yd | 1 more | the PEP share of the roll is just short |
| Mixing cups 300 ml and sticks | 60 | epoxy |
| 120 and 220 grit discs, 5 in | 20 and 10 | fairing, paint |
| Paint primer, 1 qt | 1 | under the topcoat |
| Plastic sheet 10 m², packing tape, masking tape | 1, 2, 2 rolls | laminating |
| Squeegees | 4 | laminating |
| Thermally conductive epoxy, small pack | 1 | cooling tube |
| Thread locker medium, anti-seize, marine grease (shop) | 1 each | running gear |

Tools to borrow or buy: digital scales (5 kg by 1 g, 50 kg), dial gauge with magnetic base, V-blocks, feeler gauges, torque wrench 2 to 25 Nm, 1/2 in and 3/8 in reamers, taps M5, M6 and 3/8-24, dye-penetrant kit, accelerometer that records at 200 Hz or faster.

Not listed because the design is still open: the 8.4 V servo supply (B12), the 12 V side, and motor screws (B15).

## Tolerances that matter

| Feature | Limit | Why |
|---|---|---|
| Shaft run-out over 777 mm | 0.1 mm for 3/8 in (0.2 for 10 mm) | bare span of 419 mm between bushes |
| Shaft to motor offset at the coupling | 0.2 mm, tilt 0.5 degree | jaw coupling allows about 0.4 mm short-time offset in a slam |
| Gap at the coupling spider | 1 mm | the shaft grows 0.3 mm when warm |
| Strut bore to shaft line | 0.3 mm after the glue sets | bushes run on the edge otherwise |
| Propeller hand | right | see A17 |
| Propeller bore | 9.525 H7 | balance and pin load |
| Hull twist, transom to frame B | 2 mm across the chines | a twisted bottom steers and heels the boat |
| Bottom flatness, aft 900 mm, along the boat | 1 mm under a 600 mm straightedge | a hook or bump changes the trim |

## Build order check

As drawn, assembly stops at four places: the strut (A4), the thrust block (A2), the seal (A9) and the rudder bracket bolts (A13).
With the fixes above this order works, and it is the one in the [build manual](build-manual.md):

panels, transom, frames, inside glass, **rudder backing plate, strut web, engine webs and beds, bearers, bow block and eye, side foam, wiring for the bow**, deck, outside glass, coaming, paint,
strut, tube and seal, shaft from aft, thrust block, motor, propeller, rudder last.

Reach after decking, checked against the CAD:

| Place | Reach from the hatch | Result |
|---|---|---|
| Thrust block, coupling, motor bolts | directly under the opening | hand and wrench fit; payload blocks out first |
| Seal housing, x 560 | under the opening, 130 mm wide between the payload trays | hand fits |
| Strut bolts, x 40 | 190 mm aft of the opening, through frame A (340 x 160 mm) | arm and ratchet fit; nuts must be captive on the aft side |
| Rudder servo, x 70 | same | fits; screws from the front |
| Red button and disconnect, x 1450 | 160 mm forward, through frame B or over it | fits if the power box is out |
| Mast, antenna, bow eye | behind the bulkhead | **no access** (B6) |
