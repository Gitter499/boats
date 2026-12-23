# Allegheny: buildability review

What stops or slows the build, with evidence and a proposed fix. Written before the build manual, on 23 December 2026, against design log iteration 5.

- Numbers marked *checks* come from `python roboboat/drawings/checks.py`. *Structure* means `engineering/validation/structure/parts/`.
- Nothing here is a test result.
- "Manual" says what the build manual and drawings already assume. `design.yaml`, `build.py` and the BOM have not been changed; their owner decides.
- For what is closed, open or waiting for a measurement, see [Status](#status).
- Values the drawings use that `design.yaml` does not have yet are listed in `roboboat/drawings/params.py`, each with its issue number.
- Coordinates: x from the transom, y to port, z up from the keel low point, in mm.

## Status

23 December 2026, after `design.yaml` took over most of the first review.

| State | Items |
|---|---|
| **Closed** in `design.yaml`, `build.py`, netlist and drawings | A2, A3, A4, A5, A6, B2, B5, B6, B7, B7a, B10, B12, C1 |
| **Closed** in the manual and drawings, nothing else to change | A8 (four sheets to buy), A9, B1, B9, B11, B15, B16, C3, C7, C8, C9 |
| **Open: decision or order** | A1 what is due on 13 January. A7 deck plate wood. A10 hot-wire cutter. B14 antenna. C2 thruster cable length. C10 rotation of the spare. Prices for most of the missing parts: `bom/sources/roboboat_missing.yaml`, not yet in `bom/select.yaml` |
| **Open: small change in a document** | C6 old size in `docs/01-requirements.md` |
| **Open: drawn, not proven** | B4 pylon. B8 trim |
| **Needs a measurement on delivered parts** | B3 thruster foot, holes, weight, rotation. B4 pylon pull test, 120 N. B13 camera board. C8 controller size. Buttons, light tower foot, servo horn, pump feet, bus bar, contactor, fuse blocks, shunt. C4 glue on foam. C5 real size with antennas |
| **Dropped** | The ball task (B10). The ramp is optional, not part of the boat |

## A. Fix before cutting or ordering

| # | Problem | Evidence | Proposed fix | Manual |
|---|---|---|---|---|
| A1 | **Proof of readiness may be due on 13 January, before the boat can exist.** The makerspace probably opens on 4 January, resin arrives about 8 January, thrusters between 10 and 25 January | `docs/04-schedule.md` and `docs/01-requirements.md` (R14: autonomous run through both gate sets on video) | Ask RoboNation which items are due on 13 January. Follow the gates in `docs/04-schedule.md`: no orders before a written yes. If time runs short, float unpainted and paint later | The manual gives the short path |
| A2 | **The thruster pylons do not touch the hull.** The base plate is drawn at z = 0, the hull bottom is above it | *checks*: hull bottom is 12.4 mm above the plate aft (x 260) and 16.5 mm forward (x 1480), with 3.1 and 5.8 degrees of slope. The flat is 59 mm wide aft, 18 mm forward; the toed base needs 87 mm (*structure*) | Printed pad between hull and pylon, shaped to the hull, toe angle built in. Left and right pads differ | `printed/pylon_pad.py`, four different pads |
| A3 | **Pylon bolts go straight into foam.** A knock tears the hull open before the pylon breaks | *structure*: hull factor 0.71 against 1.5 | 12 mm plywood hardpoint 160 x 62 mm in the hull bottom at each thruster, and M3 nylon screws that break first. Hull factor in a log strike now 1.34 against 1.5, with the strongest screws expected: **open until one pylon is pulled off a test block** (manual step 7). Add a cord so a broken-off thruster is not lost | Adopted |
| A4 | **Deck hardpoints are too small.** 90 x 110 mm blocks tip in the foam when one corner is lifted | *structure*: factor 0.60 to 0.71 against 3.0. Full hull width x 140 mm gives 3.7 or better | 140 mm long, full hull width (about 151 mm aft, 122 mm forward), glass wrapped over the edges | Adopted |
| A5 | **Crossbeams differ between CAD and BOM.** CAD has 20 x 20, the BOM buys 20 x 40 on edge | *structure*: 20 x 20 fails the corner lift (1.43 against 3.0), 20 x 40 passes (3.91) | Use 20 x 40 on edge. Rails, plate and cases move up 20 mm; masts get 20 mm shorter so the total height does not change | Adopted |
| A6 | **The bow eyes cannot be fitted.** They sit where the bow is a knife edge | *checks*: hull is 15.7 mm wide at x 1768. The U-bolt in the BOM is 51 mm inside | Clamp the U-bolts round the crossbeams between rail and hull, at y = +/-212. No hole in the hull. Same four U-bolts | Adopted. Line runs from both forward U-bolts to one ring |
| A7 | **There is no material for the deck plate.** 1280 x 360 x 4 mm | BOM has only 762 mm birch squares. 0.95 kg matches 4 mm okoume (1.83 kg/m2 plus coating) | Order one extra sheet of the 4 mm okoume already bought for PEP, or cut it from the PEP sheets if the nesting allows | 4 mm okoume, sealed with epoxy |
| A8 | **The templates do not fit the plywood.** Halves are 890 mm long, the sheet is 762 mm | `cad/out/dxf/template_*_half*.dxf`; a 45 degree layout needs 771 mm | Cut in three pieces of about 593 mm with laser-cut splice plates. Two sheets are not enough: buy four (nested in RB-04) | Three-piece files in `drawings/out` |
| A9 | **A hot wire does not cut cured polyurethane glue.** The wire stalls at every glue line and leaves a step | The plan is to glue first, then cut the profile across two glue lines over the full length | Cut the side profile with the three planks dry-stacked, then glue, then cut the plan. The plan cut only meets glue in the last 150 mm of the bow, which is sawn and sanded by hand | Adopted |
| A10 | **The hot-wire cutter is not in the BOM** | No wire, bow or supply in `bom/select.yaml` | 28 gauge (0.32 mm) nichrome, a bow with 250 mm clear span and an adjustable supply. Check if the makerspace has one | Listed under tools to find |

## B. Fix before that step is reached

| # | Problem | Evidence | Proposed fix | Manual |
|---|---|---|---|---|
| B1 | **47 wires leave the battery box and 31 leave the computer case, and nothing seals them.** A round gland cannot seal a bundle of loose wires, and one gland per wire does not fit | *checks*, from `harness.csv`. BOM: one assorted gland kit | Printed cable port: each wire through its own hole, 10 mm deep cup filled with neutral-cure silicone, connectors outside. Use jacketed multi-core for the signal wires | `printed/cable_port.py` |
| B2 | **Nine lugs on one shunt stud, six on one contactor stud.** They will not fit, and a loose one is a fire risk | *checks* | Bus bar NB (Blue Sea 2301) and stud DS, each on its own 8 AWG link, P14 and P15 | **Done** in netlist, harness, schematic and packaging |
| B3 | **The pylon has no way to hold the thruster.** In CAD the two simply overlap | `structure.allowed_overlap`. Vendor data give only "20/30 spacing" and M4 | Solid 17.5 mm printed block with four M4 screws from the top face down into the thruster | `printed/pylon.py`. Hole positions are assumed: **measure a thruster before printing four** |
| B4 | **Pylon in ASA fails the fatigue check; its screws come within 0.9 mm of the edge of the plywood** | *structure*: old shape 1.14 against 2.0. Shape drawn now: 4.9 in soaked PA6-CF, 3.8 in ASA | Base plate square to the hull, only the strut toed, 8 mm base, collar, PA6-CF, screws 13 mm from the edge | **Drawn**, RB-08. Checked as drawn. Pull test to 120 N |
| B5 | **The camera mast is weak fore and aft.** Two legs stand in one plane | *checks*: first mode 27 Hz with rigid feet, 11 Hz with soft printed feet. Thruster shaft rate reaches 65 Hz. Blur is within limits only if the feet are rigid (*structure*: 0.58 px) | Two more legs, forward to the crossbeam at x 1400: 182 Hz, 131 Hz with soft feet. Legs running aft would hit the computer case and block its lid | Adopted. Tube is missing from the BOM |
| B6 | **GNSS post (495 mm) and light post stand on a 4 mm plate.** They will wave about, and the compass with them | `layout` in design.yaml | Extrusion bar across the rails at x 605. Both posts in printed sockets on it, tied together at the top. The red button bolts to its port end | `printed/post_mounts.py` |
| B7 | **The battery box hangs off the back.** Nothing under its aft clamps | *checks*: box starts at x 267, rails at 320, plate at 350 | Start rails and plate at x 215. The 2.46 m bar is long enough | Adopted |
| B7a | **The battery box still cannot be clamped at the back.** The first fix started the rails at x 260, the box at 267 | The corner blocks need the plate back to x 239, and 20 mm more to slide the box for trim | Rails and plate from x 215. Pump at x 1160, to clear the forward corner block of the computer case | Adopted |
| B8 | **The boat floats slightly bow down, and the battery box cannot correct it** | *checks*: -0.1 degrees, for `design.yaml` (25.0 kg) and with all printed parts (25.7 kg). It was -0.3 with the ball ramp. Moving the battery box 40 mm aft gives 0.1 degree | Accept up to 0.5 degrees. Slot the plate so both cases slide. The ball ramp is off | Slots in the plate, trim table in the manual |
| B9 | **Parts sit under the keel.** Thrusters hang 115 mm below the hulls, so the boat can never be put down on its hulls | `summary.json`: z from -115 | Two cradle bunks, at least 150 mm high, under the hulls at x 620 and 1100. Also use them on the cart. Timber and foam are not in the BOM. Check the cart is under 36 in wide | Cradle drawing. Built before the thrusters go on |
| B10 | **The ball task mechanism in the first design had no source of energy.** One servo was wired, CAD showed a flywheel without motor or controller | `netlist.yaml`: SV2 only | **Dropped.** A gravity **ball ramp** was drawn instead: open trough, three balls in single file, one servo gate, gravity only. Estimated reach 0.30 to 0.38 m ahead of the bow, ball centre 0.23 m above the water at the lip. In the simulator 18 of 100 balls were delivered without contact and half of all runs touched the other vessel | Optional appendix, RB-14, `printed/ball_ramp.py`. Do not build it first |
| B11 | **The pump has no water inlet** | Not in CAD or BOM. The pump is about 220 mm above the waterline | Pick-up shoe glued to the inside of the starboard hull at x 1000 with a 2 mm slotted strainer. No hole in the hull | `printed/pickup.py` |
| B12 | **Hydrophones: the harness puts them 600 mm apart, the software needs 15 mm** | `netlist.yaml` HY1, HY2 at the forward controllers; `helm/acoustics/pinger.py` elements at +/-7.5 mm | One pod with both, under the starboard hull at x 900 | `printed/hydrophone_pod.py` |
| B13 | **The camera is a bare board.** No housing, no window. The USB plug does not fit through a gland | BOM notes: "Not waterproof" | Printed housing with a 3 mm polycarbonate window and a hood. Cable through a split plug | `printed/camera_housing.py`. Board size is assumed 38 x 38 mm: measure |
| B14 | **Kill-link antenna has no exit.** The receiver sits inside the battery box, the antenna must be outside | `firmware/README.md`: "outside carbon and metal, above deck" | u.FL to SMA bulkhead lead and a 915 MHz whip on the light post, top at or below z 799 (3 ft limit) | Listed as missing |
| B15 | **The red button needs a deeper box** | Button is 73 mm long, 45 mm behind the panel, plus wires. CAD box is 50 mm deep | 70 mm deep box on the port end of the cross bar | `printed/estop_box.py` |
| B16 | **Hardpoint bolts have no nuts.** They pass into a blind foam pocket | `dxf/hardpoints_12mm_ply.dxf`: four 6.6 mm holes only | M6 tee nuts pressed and glued into the underside before the block goes in | Adopted. Tee nuts are not in the BOM |

## C. Smaller points

| # | Problem | Proposed fix |
|---|---|---|
| C1 | `netlist.yaml` positions are old (controllers at x 330 and 1330, y +/-170 to 205; button at z 300) and "port" has negative y, against the CAD axes | Copy positions from `design.yaml`. Port is +y. The left/right mix-up does not change lengths |
| C2 | Motor leads are listed as separate 14 AWG wires with bullets at both ends. The U5 listing says 1.5 m of cable, another says 0.8 m | Order 1.5 m. Run the thruster's own lead to the controller: twelve wet joints fewer |
| C3 | Foam nest: six 200 mm planks and five 3 mm cuts use 1215 of 1219 mm. No allowance for a rough edge | Keep one factory edge per plank as the deck edge. Take spoiled planks from the second sheet |
| C4 | The polyurethane glue is not confirmed for foam, and cures by moisture that two foam faces keep out. Henkel's sheet for PL Premium asks for 24 h clamping and warns that foam can blister above 32 C | Glue a test piece first. Mist both faces. If it is still soft after 24 h, use epoxy and silica |
| C5 | Height margin is 33 mm to 3 ft with the GNSS housing, length margin 42 mm to 6 ft | Measure in a taped 6 x 3 x 3 ft box before travel. Antennas count |
| C6 | R1 in the requirements still says 1.52 x 0.80 x 0.88 m | CAD says 1.79 x 0.75 x 0.87 m |
| C7 | The light tower is not sealed, the GNSS and radio receiver are bare boards | Printed housings, seams closed with silicone |
| C8 | The speed controllers are rated for jets of water, not immersion, and have no mount | Clip on the crossbeam, 240 mm above the keel. `printed/esc_clip.py` |
| C10a | Propeller guard: the nylon duct is the shroud the 2026 rule asks for. There is no other guard | Optional intake grille, only after measuring a thruster. `printed/intake_grille.py` |
| C9 | Drilled case walls lose their rating | Drill only the side walls, at least 40 mm above the case floor. Never the bottom |
| C10 | The spare thruster is one rotation only | Check which side breaks first, or buy one of each |

## Parts and tools missing from the BOM

Prices found so far: `bom/sources/roboboat_missing.yaml`.

| For | Missing |
|---|---|
| Hulls | hot-wire cutter; extra 3 mm birch (two sheets); 4 mm okoume for the deck plate; M6 tee nuts x 16; masking tape, plastic sheet, squeegees, mixing sticks; sanding boards with 80, 120 and 220 grit paper; primer; a scale to 0.1 kg |
| Frame | M5 T-nuts and brackets, counted: 34 brackets, 87 T-nuts, 97 M5 screws; 16 mm (5/8 in) round aluminium tube, 3 m; M3 x 12 nylon screws x 40; 2 mm cord for the thrusters; timber and foam for the cradle |
| Wiring | 14 AWG wire 12.2 m (2.6 m if C2 is adopted), 24 AWG 35 m, 18, 20, 22 and 26 AWG; EC5 pairs x 2; XT30 pairs; 4 mm bullets; M6 and M8 lugs and a crimper for 8 AWG; ferrules; 35 mm DIN rail 150 mm; comb bar; negative bus bar; sealed 3-pin plugs; neutral-cure silicone |
| Sensors and payload | 915 MHz antenna with bulkhead lead; polycarbonate window; strainer mesh; hose clamps; hose barbs |

## Printed parts: what has been checked and what has not

41 parts exist as parametric scripts in `roboboat/drawings/printed/`, with STEP, STL and a table. Checked by script: closed solid, fits a 220 x 220 x 250 mm bed, thinnest wall, overhang, and no overlap with any other part on the boat (`assembly.py`).
Not checked: strength (except the pylon family in *structure*), real sizes of bought parts, printing itself. **These sizes are assumed and must be measured first:** thruster foot, camera board, speed controller, buttons, light tower foot, servo horn, pump feet, insert kit.

## Can each part go in after the one before?

| Step | Verdict |
|---|---|
| Hardpoints into foam, then glass | Yes. Bolt holes must be plugged with waxed screws before glassing |
| Pads, then pylons | Yes. Glue pads before paint: glue does not hold on paint |
| Crossbeams onto hulls | Yes, if hulls stand in the cradle and are square before the bolts are tightened. A hex key reaches the bracket bolts from the side |
| Rails, plate | Yes. T-nuts for the plate must be in the slots before the rail ends are closed off by brackets |
| Controllers on the beams | Only after the hardpoint bolts are tight: the outer bolts sit under the controllers |
| Cross bar and posts between the cases | Yes. 94 mm gap, enough for latches. Fit the battery box hinge aft and its latches forward |
| Lids | Battery box opens aft, computer case opens to starboard. Both clear once the two extra mast legs run forward, not aft |
| Battery change on the cart | Yes. Lid of the battery box only |

The overview model (`roboboat/cad/out`) draws the cross bar 430 mm long. The manual, the drawings and the detailed assembly use 360 mm, and that is the length to cut. The difference is 50 g.
