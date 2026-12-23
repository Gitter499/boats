# Monongahela: design issues found while drawing and planning the build

Found by checking the CAD (`pep/cad/build.py`), the parts list and the build order against each other. Nothing here has been changed in the design.
Positions are in the boat frame: x forward from the transom, y to port, z up from the keel, mm. `s` is distance along the shaft, forward from the propeller centre.
"Proposed" fixes need a yes from whoever owns `design.yaml`. The drawings show the fix where the drawn part cannot be made, and say so on the sheet.

**A** = cannot be built, fitted or run safely as drawn. **B** = needs a decision or a part before that build step. **C** = tidy up.

## A. Fix before ordering or cutting

| # | Problem | Evidence | Proposed fix |
|---|---|---|---|
| A1 | **The shaft on the parts list does not fit its bearings.** | BOM: 3/8 in rod = 9.525 mm. Bearings 7200B, seal, bushes and propeller bore are 10 mm: 0.475 mm loose. The structure study fails 3/8 in at 12 m/s (factor 1.91 and 1.82, needs 2). | Buy 10 mm h6 or h9 ground 17-4PH rod, 800 mm or longer, with a certificate. |
| A2 | **Nothing holds the thrust.** The thrust block floats between the engine beds and touches nothing. | Block x 672 to 696, y ±22. Beds are at y ±60 to 72. Gap 38 mm each side, 8 mm below. Load 260 N. | 12 mm plywood web across the V in front of the block, 410 wide, top at z 95, glued to the bottom (F-05). Bolt the block to it with 4 x M5. The structure study already recommends two such webs for motor vibration. The second one, at the front of the motor, clashes with the battery packs at x 880; x 905 to 917 is free. |
| A3 | **Nothing locates the shaft lengthways.** It is a plain rod: no shoulder, no collar. | `build.py` draws one cylinder. No collars in the BOM. | Two 10 mm clamping collars, one each side of the bearing pair. Move the block 18 mm aft (s 664 to 686) to make room. |
| A4 | **The V-strut cannot be put in.** The bearing barrel must stay outside the hull and the pads inside, but it is one piece. | Pads 48 x 34 mm; leg slots about 35 x 7 mm. The barrel is Ø24 x 44. Neither end passes the slot. | Leave the pads off. The legs pass up through the slots and bolt to angle brackets on the strut web, two M5 per leg. |
| A5 | **The coupling does not fit through the motor plate.** | L075 hub: 44.45 mm diameter, 54.1 mm long ([Timken L-type data](https://cad.timken.com/item/standard-jaw-couplings-l-type/l-type-coupling-hubs-w-o-keyway-imperial/68514410686-2)). Plate hole: 36 mm. CAD coupling: 30 x 40 mm. | Open the hole to 48 mm, if the motor's bolt circle allows it. If not, stand the motor off the plate or choose a coupling 34 mm or smaller rated for at least 14 Nm. Measure the motor first. |
| A6 | **The shaft is 15 mm too long for the real coupling.** | Shaft ends at s 749. The aft hub of an L075 ends at s 734; the spider sits there. | Cut the shaft to 768 mm, not 783. Mark to the real coupling before cutting. |
| A7 | **No shear pin, slot or hole in the CAD or the BOM.** Without it a jammed propeller breaks the shaft. | Structure study: 134 Nm from the rotor against 86 Nm yield. A 3 mm brass pin breaks at 14 to 18 Nm. | 3 mm brass pin across the shaft in a closed slot in the front face of the hub (drawing M-05, M-06). The pin also takes the thrust from the hub, which has nothing else to push on. Buy pins for at least 10 changes. |
| A8 | **The tail cone has no thread and no lock.** With a right-hand propeller and a right-hand thread, drag on the cone unscrews it, most of all after the pin breaks. | CAD cone is a plain 10.1 mm bore, 16 mm deep. | Thread M10 x 1.5 and a 2 mm stainless split pin through cone and shaft. Check it before every run. |
| A9 | **The oil seal cannot be fitted to the tube.** | Seal is 20 mm outside. Tube is 16 outside, 12 inside. At the end of the tube (s 550) only 10.5 mm of radius is free above the keel. | Make the tube 150 mm long (s 440 to 590) and glue on a turned seal housing, 26 outside, 20 H8 bore. There the free radius is 17 mm. |
| A10 | **The rudder stock is thicker than the blade, and the joint is not designed.** | Stock 12 mm, blade 8 mm, stock runs 30 mm into the blade. 17-4PH cannot be welded to 6061. Blade plate in the BOM is 1/4 in = 6.35 mm, thinner than the 8 mm blade. | Mill the blade from 3/4 in 6061 bar with a boss at the top 30 mm, 12 mm bore, stock bonded and held with two M4 cross bolts. The structure study treated blade and stock as one piece: check the joint. |
| A11 | **The rudder bracket weighs 0.87 kg as drawn, not 0.25 kg.** | CAD volume 321 cm³ of solid aluminium. | Mill it as a base plate, two lugs and a web (drawing M-09). Fit two flanged polymer bushes; the CAD has none. |
| A12 | **Rudder pushrod: no hole, and the obvious place breaks the flooding rule.** | Tiller is at z 144, static waterline at the transom is z 110. An open hole there is 34 mm above the water. PEP rule 12 asks for 76 mm. | Lengthen the stock from 130 to 205 mm so the tiller sits at z 219, level with the servo. Put the hole at z 190 or higher and fit a rubber bellows. |
| A13 | **Lower rudder bracket bolts cannot be reached with a wrench.** | Study pattern 30 x 50: lower bolts at z 55, inside face x 14. The strut web starts at x 35 and is 85 high. 21 mm is left, 18 with the backing plate. | Tap the 70 x 90 mm backing plate M6, make it 6 mm thick, and bond it in before the strut web. Bolts then go in from outside. Spread them to 30 x 86 so a socket clears the lugs (M-09). |
| A14 | **Battery pack 1 touches the edge of the motor plate.** | Both are at y -80, x 743 to 763, z 73 to 95. Clearance 0.0 mm. A metal edge against a lithium pack is a fire risk. | Move both packs so the inner face is at y -90 or beyond, or trim the plate to y ±74. Add a plywood side to the tray. |
| A15 | **No hold-downs for the hatch cover, and nowhere to seat its seal.** | No latches or hinges in CAD or BOM. The coaming edge is 4 mm wide, the seal strip 9.5 mm. The opening is 1060 x 330 mm. | Glue a 12 x 12 mm strip round the outside of the coaming top. Seal lands on 16 mm. Eight small stainless draw latches, about 300 mm apart. |
| A16 | **Batteries, payload, controller and power box have no supports.** | Nothing holds them up in the CAD: gaps to the hull are 22 to 26 mm at the packs and the controller. The payload trays touch at one edge only. | Two plywood cross-bearers under each item, cut to the V. Glue in before the deck. Four 40 x 40 mm feet per payload tray, one 20 mm strap per pack, as in the structure study. |
| A17 | **The propeller in the CAD is left-handed.** The code says right-handed. Port and starboard were swapped when it was written, the same mistake as in iteration 4. | In `propeller()` with `hand=1`, the front edge of the top blade is at +y, which is port. So it has to turn anticlockwise seen from aft to push forward. Its torque then heels the boat to starboard, and the design puts the balancing weight on that same side. | Set `hand=-1` in `build.py` or fix the sign in `shared/cad/propeller.py`. `pep/drawings/full_size/M-06-propeller.step` is already right-handed. Do not mill `pep/cad/out/print/propeller.stl`. Set the motor to turn clockwise seen from aft. |

## B. Decide before that step

| # | Problem | Evidence | Proposed fix |
|---|---|---|---|
| B1 | Strut metal and mass disagree. | Strength check uses 6061. BOM buys 316 flat bar. CAD volume 65 cm³ is 0.18 kg in 6061 and 0.52 kg in 316; `design.yaml` says 0.25. | Mill or weld in 6061. The team cannot weld it in the makerspace: agree the route with the machine shop. |
| B2 | Propeller to strut clearance is 2.5 mm. | Blade edge at s 17.5, barrel at s 20. | Shorten the barrel's aft end by 3 mm or accept 2.5 mm and check it with a feeler gauge with the shaft pushed forward. End play must stay under 0.2 mm. |
| B3 | The propeller blank has no stock to clean up. | Propeller is 38.0 mm long over the blades. Blank is 1.5 in = 38.1 mm. | Buy 2 in thick. |
| B4 | The engine beds are too low to bolt anything to. | 14 mm of wood: z 30 to 44. An M6 bolt with an 18 mm washer does not fit. | Raise the top to z 60 (F-05). |
| B5 | Bow eye does not touch the bow, and the bolt on the BOM is too weak. | Eye centre x 2190, z 215. The keel line is at z 238 there. The CAD hull stops at x 1985; the last 215 mm are missing. A 5/16 in U-bolt has a factor of 1.27 at a 3 g snatch, needs 3. | 3/8 in U-bolt through the keel line at about x 2100 with an 18 x 60 x 120 mm block inside. Add the bow to the CAD. |
| B6 | Fasteners in the bow can never be reached after decking. | Mast (x 1720), antenna and status light (x 1650) and the bow eye are forward of the closed bulkhead at x 1620. | 4 to 5 in screw-in inspection plate in the foredeck near x 1840, or captive nuts bonded in first. Seal the cables where they cross the bulkhead. |
| B7 | Frames stop 4.6 mm short of the deck. | `frame()` insets the whole outline, top edge included: top at z 295.4, deck at z 300. Same for the bulkhead, which must be watertight. | Drawings F-01 to F-03 raise the top edge to z 300. |
| B8 | The 4 mm transom is missing from the 3-D model. | `hull_solid(PLY)` is open at x 0. The panel is only in the DXF. Area 0.124 m², about 0.35 kg. | Add it. |
| B9 | The bottom frames are cut straight but the bottom is slightly round forward. | Developed surface against a straight line: 2.2 mm at the bulkhead, 2.6 mm at x 1400. | Fit the bulkhead by scribing. Fill with thickened epoxy. |
| B10 | Stitch holes in the DXF do not match across a seam. | Each panel is drilled every 150 mm along its own outline from its own start point. The station marks in `cut_files` are an empty loop. | Use the holes and station marks on H-02. Do not drill from the DXF. |
| B11 | Plywood as ordered is too narrow for the deck and frames. | BOM note: sheets ripped to 16 in (406 mm) for shipping. Deck is 550 wide, frames 538. Hull panels are 224 and 233 and fit. | Collect full sheets, or join deck and frames on the centreline with a 60 mm butt strap. |
| B12 | The servo is too weak at full rudder. | Full deflection needs 3.5 Nm at 10 m/s and 5.0 Nm at 12 m/s. The servo stalls at 3.4 Nm. | Limit rudder angle with speed in the autopilot. Test with a spring scale at the tiller. |
| B13 | Water pick-up, pipe run and outlet for the cooling are not drawn. The 80 mm fan has no place. | Only "5 mm copper tube, plate, fan" in the BOM. Thermal study needs 0.3 m of tube in the plate and a 5 mm bore pick-up. | Scoop aft of frame A, outlet through the transom at z 190 or higher so a loose hose cannot flood the boat from outside by siphon. Clip the fan to frame B, blowing aft on the motor. |
| B14 | No bilge pump position or outlet, and it is not in the mass table. | Netlist puts the pump at the battery. | Pump at the keel, x about 560. Outlet through the side at z 230, forward of frame A. |
| B15 | Motor bolt circle, thread, shaft length and register are unknown. | The structure study assumed 50 mm. The seller publishes only 80 x 107 mm and a 12 mm shaft. No drawing was found. | Do not cut the plate until the motor is measured. |
| B16 | The plate has no fixing to the beds. | It crosses the bed tops by about 5 mm. No bolts or brackets in CAD. | One 50 x 50 x 6 mm angle on each side, slotted for alignment, M6 to the bed, M6 to the plate. |
| B17 | A foredeck doubler (5 mm) is in the design log but not in `design.yaml`, CAD or BOM. | Tow at 3 g: factor 2.99 against 3. | Glue 4 mm offcut under the deck, x 1620 to 2100, from the spare ply. |
| B18 | No strip to glue the deck to. | Side and deck are both 4 mm. The inside of the joint cannot be reached forward of x 1450 once the deck is on. | 12 x 18 mm softwood strip inside the sheer, both sides. About 0.45 kg for the pair in pine; check the weight budget. |
| B19 | Side foam cannot go in as one piece. | One block 1580 mm long passes through two frames in the CAD. | Three lengths a side: x 20 to 166, 174 to 926, 934 to 1600. Two layers of 2 in board. |
| B20 | Trim tab angle cannot be set as drawn. | A 22 mm flange lies flat on the transom, so the tab is fixed. No tab sheet in the BOM. | Wedge shims 0 to 4 degrees behind the flange, printed. Tab in 2 mm 5052 or 316 sheet. |

## C. Smaller points and missing parts

- **Not on the parts list:** shaft collars, brass pins, split pins, bushes for the strut and the rudder, seal housing, strut angles, straps, latches, bellows, push rod and ball ends, tiller arm, tab sheet, inspection plate, sheer strip, foam glue, backing plates, thread locker, grease, anti-seize, cooling hose and clamps, bilge hose and skin fitting, plastic sheet, 120 and 220 grit paper, squeegee, digital scale, dial gauge.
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

## Tolerances that matter

| Feature | Limit | Why |
|---|---|---|
| Shaft run-out over 768 mm | 0.2 mm, 0.1 is the aim | bare span of 419 mm between bushes |
| Shaft to motor offset at the coupling | 0.2 mm, tilt 0.5 degree | jaw coupling allows about 0.4 mm short-time offset in a slam |
| Gap at the coupling spider | 1 mm | the shaft grows 0.3 mm when warm |
| Strut bore to shaft line | 0.3 mm after the glue sets | bushes run on the edge otherwise |
| Propeller hand | right | see A17 |
| Propeller bore | 10 H7 | balance and pin load |
| Hull twist, transom to frame B | 2 mm across the chines | a twisted bottom steers and heels the boat |
| Bottom flatness, aft 900 mm, along the boat | 1 mm under a 600 mm straightedge | a hook or bump changes the trim |

## Build order check

As drawn, assembly stops at five places: the strut (A4), the thrust block (A2), the seal (A9), the coupling (A5) and the rudder bracket bolts (A13).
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
