# Allegheny: build manual

For people who have never built a boat. Read the whole step before you start it.

- **Drawings:** `roboboat/drawings/out/RB-01` to `RB-14` (PDF). Laser files: `drawings/out/dxf`. Printed parts: [drawings/printed](../drawings/printed/README.md).
- **Wiring:** `roboboat/electrical/out/` and `shared/electrical/README.md`.
- **Tests:** `docs/05-test-plan.md`. This manual quotes its test numbers (T-xx). **Dates and money gates:** `docs/04-schedule.md`. Buy nothing before its Gate 1.
- **Open problems:** [design-issues.md](design-issues.md). Read section A first. Several parts are drawn from assumed sizes.
- Positions: x from the transom (the flat back end), y to port (left, looking forward), z up from the lowest point of the hull. Millimetres.
- Every weight and time here is calculated or estimated. No part of this boat has been built. "To be measured" means exactly that.

![Finished boat](img/step_16_afloat.png)

## Contents

[Words](#words) · [Plan](#plan-and-critical-path) · [Safety](#safety) · [Tools and consumables](#tools-and-consumables) · [Weights](#weights-to-check)

Hulls: [1 Templates](#1-templates-and-gauges) · [2 Planks](#2-cut-planks-and-the-side-profile) · [3 Glue](#3-glue-the-planks) · [4 Plan cut](#4-cut-the-plan-shape-and-round-the-edges) · [5 Hardpoints](#5-hardpoints) · [6 Glass](#6-glass-the-hulls) · [7 Pads](#7-pads-and-toe-angle) · [8 Fairing](#8-fairing-and-paint)
Boat: [9 Cradle](#9-cradle) · [10 Frame](#10-frame) · [11 Deck plate](#11-deck-plate-and-cross-bar) · [12 Thrusters](#12-thrusters-and-speed-controllers)
Electrics: [13 Kill board](#13-kill-board-on-the-bench) · [14 Battery box](#14-battery-box) · [15 Computer case](#15-computer-case) · [16 Cases on deck](#16-cases-button-lights-antenna) · [17 Mast and compass](#17-camera-mast-and-compass)
Finish: [18 Payload](#18-payload) · [19 Tow harness](#19-tow-harness) · [20 Weigh and trim](#20-weigh-balance-and-box-check) · [21 Commissioning](#21-commissioning-order) · [22 First float](#22-first-float) · [Record sheet](#record-sheet)

## Words

| Word | Meaning |
|---|---|
| Transom | Flat back end of a hull |
| Demihull, hull | One of the two floats |
| Hardpoint | Plywood block inside the foam that a bolt can hold on to |
| Wet out | Soak glass cloth with epoxy until it turns clear |
| Fairing | Filling and sanding until the surface is smooth |
| Blush | Waxy film on cured epoxy. Nothing sticks to it. Wash it off with warm water |
| Toe angle | The 30 degrees by which each thruster is turned from straight ahead |
| Contactor | Large relay that connects the batteries to the thrusters |
| **HOLD** | Stop. Measure. Two people sign the record sheet. Do not go on until it passes |

## Plan and critical path

Assumed: five people, about 8 hours a day in the makerspace. **H1, H2** build hulls. **P** runs laser and printers. **E1, E2** do electrics. Room at 20 C or warmer, day and night.

| Day | Hulls (H1, H2) | Making (P) | Electrics (E1, E2) |
|---|---|---|---|
| 1 | 2 cut planks, side profile. 3 glue overnight | 1 templates, gauges, hardpoint layers | 13 kill board: solder |
| 2 | 4 plan cut, round edges | 5 laminate hardpoints. Print pads | 13 kill board: test, coat |
| 3 | 5 pockets, glue hardpoints | 9 cradle. Print pylons, clips | 14 battery box: floor, studs, fuses |
| 4 | 6 glass bottoms and sides | 10 cut the bars | 14 battery box: wire |
| 5 | 6 trim, turn, glass decks | 11 deck plate: cut, seal | 15 computer case: wire |
| 6 | 7 pads. 8 first fairing coat | 11 deck plate: second coat | 15 computer case: software, radio |
| 7 | 8 sand, prime | 17 mast: dry fit, glue | 14, 15 ports: pour silicone |
| 8 | 8 paint, first coat | 18 payload parts | 13 to 15 joined on the bench, first power |
| 9 | 8 paint, second coat | 18 payload parts | Bench kill tests T-01 to T-05, no thrusters |
| 10 | Paint hardens. 10 frame, dry fit on the cradle | 12 thrusters to pylons | T-09, T-10 |
| 11 | 10, 11 final assembly | 12 pylons to hulls | 16 cases on deck |
| 12 | 17 mast. 19 tow harness, T-30 | 12 leads and clips | 12, 16 connect, T-01 again |
| 13 | 20 weigh, balance, box | 18 payload on deck | T-02, T-03, T-05 with thrusters, T-11 |
| 14 | 22 first float | spare | 22 first float |

**Critical path: 14 working days**, all of it hull work until day 10: glue, plan cut, hardpoints, glass, glass, pads, fairing, paint, paint, harden, assemble, connect, test, float.

- **Hands-on time: about 250 person-hours** for steps 1 to 20 (people times hours, summed), plus commissioning and the first float. The path is set by curing, not by hands. More people do not shorten it.
- **Short path: 11 working days.** Do step 7, one coat of epoxy, light sanding, and float. Leave out primer and paint (days 7 to 9). Wash and paint later. Bare epoxy goes chalky in sunlight after some weeks. It does not leak.
- **With three people:** about 19 days, because electrics no longer run beside the hulls.
- **Thrusters set the date if they come late.** They take 5 to 20 days from China. Everything except steps 12, 13 (last part) and 22 can be finished without them.
- One failed glass layer costs 2 days. Keep the 2 spare days in `docs/04-schedule.md`.

Can run side by side: all of 1, 9, 13, 14, 15, 17 and 18 with the hulls. Cannot: anything dusty in the same room as wet epoxy or paint, soldering next to acetone.

## Safety

One person per shift is the safety lead. The makerspace rules come first where they are stricter.

**Epoxy**
- Skin contact can cause an allergy that lasts for life. Nitrile gloves, long sleeves, safety glasses. Change gloves when they are sticky. Never clean skin with acetone: use soap or hand cleaner.
- Ventilate. Wear the half mask with organic vapour cartridges when laminating.
- **Mixed epoxy heats itself.** A deep cup can smoke and melt foam. Mix at most 250 g at a time. Pour it into a flat tray at once. A cup that gets hot goes outside, on concrete.
- Do not laminate at home.

**Hot wire**
- It burns skin and gives off harmful fumes, styrene among them. Work beside an open door with a fan blowing out. Mask with organic vapour cartridges.
- Two people: one at each end. A third at the switch. If the wire smokes, it is too hot.
- Do not cut the hardened glue lines with it.

**Sanding**
- Glass and epoxy dust: P100 filter, glasses, long sleeves, vacuum on the sander. Do not sand epoxy that is less than a day old. Never blow dust with compressed air.

**Lithium batteries**
- Charge in a lipo bag, on concrete, with a person present all the time. Balance mode, 4S, 10 A or less, 16.8 V at most.
- Stop using a pack that is swollen, dented, or has cells more than 0.02 V apart after charging.
- Store at about 15.2 V. Never below 13.2 V.
- The packs can drive more than 1,000 A into a short. No rings, no watches, insulated tools. Cover one terminal while working on the other.
- Fire: let it burn outside, cool what is around it with plenty of water, call the emergency number. The ABC extinguisher is for everything else.

**Thrusters and electrics**
- Both packs unplugged before a hand goes near a propeller. Bench tests with propellers off or in a guarded tank.
- Mains tools and wet boats do not share a bench.

**Acetone and solvent paint dissolve this foam.** Clean tools with acetone away from bare foam. Seal every scratch before paint.

## Tools and consumables

Check first what the makerspace has. (*) = not in the parts list yet, see [design-issues.md](design-issues.md).

| Tools | |
|---|---|
| Hulls | hot-wire bow (*) with 250 mm clear span, 0.4 mm nichrome wire, adjustable supply; fine-tooth saw or track saw; long sanding boards (*) 600 mm and 300 mm; surform; router or oscillating saw; two saw horses; 2 m straight edge; scissors kept for glass; plastic squeegees (*) |
| Frame | mitre saw with aluminium blade, or hacksaw and file; hex keys 2.5 to 5; torque wrench 2 to 10 N m; drill, bits 2.5 to 8 mm and 16 mm step drill |
| Electrics | soldering iron 60 W or more; crimpers for lugs up to 8 AWG (*), ferrules and small contacts; multimeter; bench supply 0 to 20 V with current limit; heat gun |
| Measuring | scale to 0.1 kg (*), kitchen scale to 1 g, spring scale to 600 N (*), digital level, 5 m tape, calipers |
| Printers | bed 220 x 220 x 250 mm, enclosed for ASA |

**Quantities for this boat**

| Material | Quantity | How worked out |
|---|---|---|
| 2 in XPS foam | 1 sheet, 1 spare | six planks per sheet |
| 6 oz glass, 60 in wide | 5.6 m (6.1 yd) | three lengths of 1.85 m. `bom/select.yaml` allows this boat 6.3 yd: one spare wrap, no more |
| Peel ply, 60 in wide | 1.85 m, cut in strips | over hardpoints and overlaps only |
| Epoxy, mixed | about 3 kg | 1.1 kg for cloth, 0.35 kg sealing foam, 0.45 kg filling coats, 0.5 kg glue and hardpoints, 25 % waste |
| Silica, flock, glass bubbles | 0.1, 0.1, 0.15 kg | |
| Polyurethane glue | 2 cartridges of 10 oz | four glue faces, 1.4 m2 |
| 3 mm birch, 762 x 762 | 4 sheets (*) | RB-04 |
| Gloves, brushes, rollers, trays | 40 pairs, 10, 4, 4 | |
| Sandpaper 80, 120, 220 | 12, 8, 6 sheets for the boards (*) | |
| Filament | see the printed-part table | plus supports and failures |

**Mixing epoxy (US Composites 635 with the 3:1 hardener).** Three parts resin to one part hardener **by volume**. One stroke of each pump, if the pump set is the 3:1 set: test it into a measuring cup first. Stir two minutes, scrape the sides, stir again. Guessing the ratio means it never hardens.

| Room | Working time in a tray | Hard enough to add a layer without sanding | Hard enough to sand | Full strength |
|---|---|---|---|---|
| 27 C / 80 F | 20 to 25 min (supplier) | 3 to 4 h (supplier) | 8 to 10 h (supplier) | about 7 days |
| 21 C / 70 F | about 35 min | 5 to 7 h | 14 to 18 h | about 7 to 10 days |
| 13 C / 55 F | long | | 24 h or more (supplier). **Lowest temperature allowed** | weeks |

The 21 C row and the full-strength column are estimates. Make a test coupon with each day's mix and write its time and temperature. Below 18 C put the hull in a plastic tent with a heater outside it, 35 C at most.

## Weights to check

Weigh every group on the day it is finished. Write it on the [record sheet](#record-sheet).

| Group | Calculated, kg | Stop and find out why above |
|---|---:|---:|
| Foam core, each hull, bare | 1.0 to 1.1 | 1.3 |
| Hull with hardpoints, glass, fairing and paint, each | 3.2 | 3.6 |
| Pads, two per hull | 0.17 | 0.20 |
| Frame: beams, rails, cross bar, brackets | 2.9 | 3.3 |
| Deck plate, sealed | 1.0 | 1.2 |
| Four thrusters with pylons | 2.6 | 5.0. Vendor weights run from 0.29 to 1.15 kg each |
| Four controllers with clips | 0.5 | 0.7 |
| Battery box, complete | 4.4 | 4.9 |
| Computer case, complete | 3.2 | 3.6 |
| Camera mast | 0.6 | 0.8 |
| Posts, light, antenna, button | 0.7 | 0.9 |
| Tow U-bolts | 0.4 | 0.6 |
| Pump, nozzle, pick-up, hydrophone pod | 1.2 | 1.5 |
| Ball ramp with three balls | 0.6 | 0.8 |
| Wiring, harness, small parts | 1.3 | 2.0 |
| **Boat ready to race** | **26.1** | **29** |

`design.yaml` says 25.8 kg; the difference is the added printed parts. The rule allows 140 lb (63.5 kg). Under 70 lb (31.7 kg) scored extra in 2026. Every extra kilogram sinks the boat about 2 mm.

---

# Hulls

## 1. Templates and gauges

**People and time:** 1 person, 5 h. **Drawings:** RB-03, RB-04. **Parallel:** yes, with anything.

1. Cut a 100 mm test square in 3 mm birch. Measure it. Set the beam-width correction. Pass: 100.0 +/- 0.2 mm.
2. Cut the four files `birch_sheet_1` to `4`. Write the engraved name on each part before lifting it out.
3. Lay AFT, MID, FWD of a template against the straight edge on a flat table. Screw the splice plates on the outside with M3 screws.
4. Sand the cutting edge with 220 grit. Rub it with candle wax.

No laser? Print RB-03P and RB-03L at 100 % on a plotter roll, check the 500 mm line, glue the paper to plywood and cut with a jigsaw.

> **HOLD 1.** Total length 1780 +/- 1 mm. Curve matches the table on RB-03 at x = 0, 400, 900, 1400 and 1700 within 0.5 mm. Two copies laid together agree within 0.5 mm.

## 2. Cut planks and the side profile

**People and time:** 3 people, 4 h. **Drawings:** RB-02, RB-03. Read [hot wire safety](#safety).

![Side profile](img/step_01_profile.png)

1. Saw six planks, 200 x 1780. Mark the straight factory or sawn edge of each one "DECK".
2. Sand the shiny skin off both faces with 80 grit until they are dull. Vacuum.
3. Stand three planks together, **without glue**, deck edges on a flat table or against a straight edge. Tape them.
4. Nail a profile template on each side, deck edges flush, transom ends flush. Check with a square that they are opposite each other.
5. Set the wire: raise the voltage until it cuts scrap at about 5 to 10 mm per second without smoke.
6. Cut from the transom to the bow. Both people call out the 100 mm marks and keep level. Do not stop.
7. Mark the planks 1, 2, 3 and port or starboard. **Keep the waste:** you need it in step 4.

Why no glue first: a hot wire does not cut hardened polyurethane.

> **HOLD 2.** Depth at x = 900: 200 +/- 2 mm. The three keel edges agree within 1 mm. No scoop deeper than 2 mm.

## 3. Glue the planks

**People and time:** 2 people, 1.5 h. **Cure:** 24 h under weight at 20 to 25 C.

**The day before:** glue two foam scraps with dull, misted faces. After 24 h try to pull them apart. Pass: the foam breaks, not the glue. If the glue is still soft inside, use epoxy with silica instead (0.25 kg per hull, overnight).

1. Cover the table with plastic. Mist both faces lightly with water.
2. Run beads 5 mm wide every 60 mm. **Keep glue 25 mm away from the edges of the last 200 mm of the bow** and 10 mm away from every other edge.
3. Bring the planks together, deck edges down on the flat table. Slide them flush. Tape round every 200 mm.
4. Put boards along both sides and straps or clamps every 300 mm. Firm, not crushing.
5. Check that the block is straight with a string along the deck.
6. Keep it under 32 C. The glue maker warns that foam can blister above that.

> **HOLD 3.** Width 152 +/- 2 mm. Straight within 2 mm over 1780. No twist: a level across the transom and across x = 1400 differ by less than 0.5 degrees.

## 4. Cut the plan shape and round the edges

**People and time:** 3 people, 6 h for both hulls. **Drawings:** RB-03.

![Plan cut](img/step_02_plan.png)

1. Tape the first waste piece back under the hull, so that the block is square again.
2. Draw the centre line on deck and bottom. Put one plan template on each, on the line, transom flush. Nail them.
3. Cut both sides with the wire upright, transom to bow. **Stop at x = 1600.** Beyond that the cut meets the glue: saw it and sand it to the template.
4. Take off templates and waste. Draw a line 45 mm in from the bottom edge, on the side and on the bottom.
5. Round the bottom edges: first cut a 45 degree flat with the surform, then two smaller ones, then sand round with the long board.
6. Hold the gauges at x = 260, 440, 890, 1400, 1480 and 1620. Sand until light shows under 2 mm.
7. Fill holes with glass bubbles and epoxy. No car filler with polyester: it dissolves the foam.

> **HOLD 4.** Six gauges fit with 2 mm or less gap. Port and starboard halves equal within 2 mm. Each core weighs 1.0 to 1.1 kg.

## 5. Hardpoints

**People and time:** 1 person 3 h the day before, then 2 people 4 h. **Cure:** overnight, 14 to 18 h at 21 C. **Drawing:** RB-05.

![Hardpoints](img/step_03_hardpoints.png)

1. **Day before.** Glue four birch layers per block with epoxy. Clamp between plastic. 6 g of epoxy per layer.
2. Press an M6 tee nut into each 8 mm hole of the deck blocks **from below**. A drop of epoxy round the rim, none in the thread.
3. Wax sixteen M6 x 25 bolts. Screw them in from the top until they show 5 mm below.
4. Mark x = 440 and x = 1400 on the deck. Cut pockets 140 mm long, right across, 12.5 mm deep. Drill the foam under each tee nut 20 mm wide and 25 mm deep, so that bolts have room.
5. Turn over. Mark x = 260 and x = 1480. Cut pockets 160 x 62 mm, 12 mm deep at the centre line, **along the slope of the keel**.
6. Paint pocket and block with plain epoxy. Then butter with epoxy and flock, like peanut butter. Press in. Deck blocks flush. Bottom blocks may stand proud up to 6 mm.
7. Weigh down on plastic. Next day sand the bottom blocks to the gauges at x = 260 and 1480.

> **HOLD 5.** Bolt group centres at x = 440 and 1400 +/- 1 mm and on the centre line +/- 1 mm. Distance between groups 960 +/- 1 mm. All sixteen bolts turn. On a **test block** with one deck hardpoint: pull it to 1,100 N (T-18). It must not move. Do this before glassing the real hulls.

## 6. Glass the hulls

**People and time:** 3 people, two sessions of 5 h on two days. **Cure:** overnight each. 20 C or warmer.

![Glass](img/step_04_glass.png)

**Prepare.** Cut three lengths of 1.85 m from the 60 in roll. From each: two wraps 600 mm wide and one strip 300 mm wide. That gives six wraps (four needed) and three strips (four needed). Cut the fourth strip from one spare wrap. Keep the other. Roll each on a tube and label it. Lay out trays, rollers, gloves for everyone, a clock. Decide who mixes. The mixer touches nothing else.

**Session 1: bottom and sides, hull upside down.**

1. Stand the hull on blocks narrower than the deck. Vacuum. Put tape along the side 25 mm above the deck edge line, so that the cloth ends in a straight line.
2. Seal the foam: epoxy with glass bubbles, thin as cream, scraped on with a squeegee. About 80 g per hull.
3. Go on while it is still sticky (within 5 to 7 h at 21 C). Lay the first wrap over the hull, centred on the keel. Smooth it with dry gloves.
4. Pour 150 g of epoxy along the keel. Work it down the sides with a squeegee. The cloth turns clear. White means dry, shiny means too much.
5. Cut darts at bow and transom. Overlap them 25 mm.
6. Lay the second wrap at once and wet it out the same way. Add a 100 mm strip of offcut round the bow edge.
7. Squeeze out the extra. About as much epoxy as cloth by weight: roughly 420 g per hull for both layers.
8. Peel ply over the bottom hardpoints and along the lower 60 mm.
9. After 3 to 5 h, when it is like leather, trim the edge with a sharp knife.

**Session 2: deck and transom.**

1. Next day pull the peel ply. Wash with warm water and a white pad. Dry. Sand 50 mm along the edge with 80 grit.
2. Turn the hull over. Push the glass aside at the sixteen bolts, do not cut it.
3. Two deck strips, wrapped 50 mm down each side, over both hardpoints. Transom: two pieces, wrapped 50 mm round the corners.
4. Peel ply over hardpoints and overlaps.
5. Next day take the bolts out, clean each hole edge and run a drop of thin epoxy round it. Put waxed bolts back until it is hard.

> **HOLD 6.** Tap all over with a coin: a dull spot larger than 30 mm is loose. Cut it out and patch with 50 mm overlap. No dry white cloth. Hull with hardpoints weighs 2.4 to 2.8 kg before fairing and paint. More than 3.0 kg: too much epoxy. Coupon of the day cannot be dented with a fingernail.

## 7. Pads and toe angle

**People and time:** 2 people, 3 h. **Cure:** overnight. **Drawings:** RB-08, RB-09. **Before paint.**

![Pads](img/step_05_pads.png)

1. Check the label on each pad: aft or fwd, port or stbd. All four are different.
2. Hull upside down. Stretch a string from the middle of the transom to the bow tip. Mark the centre line, x = 260 and x = 1480.
3. Dry fit. The pad sits on the hull with less than 1 mm of gap. Sand the hull, not the pad.
4. Sand under the pad with 80 grit, wipe with alcohol. Screw the toe jig to the pad with four M3 screws.
5. Spread epoxy with flock. Set the pad on its mark. Turn it until both sighting holes are over the centre line.
6. Drill 3 mm through the two screw holes into the plywood, 20 mm deep. Drive the two stainless wood screws.
7. Clean off what is squeezed out. Make a smooth edge with a gloved finger.
8. Glue the lead clips, pump pick-up and hydrophone pod after paint, on sanded spots.

> **HOLD 7.** Both sighting holes within 2 mm of the line: 0.5 degrees. Pad face level across within 1 degree and parallel to the deck within 1 degree. Then hold a pylon on each pad and look from above: forward thrusters push ahead and **inward**, aft ones ahead and **outward**. Wrong here means the boat turns when it should slide.

## 8. Fairing and paint

**People and time:** 2 people, 14 h over four days. This is the first thing to shorten if time is short.

1. Wash off blush. Brush on one thin coat of plain epoxy, 100 g per hull. After 5 to 7 h, scrape on epoxy with glass bubbles, like peanut butter, only where needed.
2. Next day sand with 80, then 120 grit on the long board, across at 45 degrees both ways. **Stop when you see cloth.** One hour more here gains almost nothing in speed.
3. Wash, dry, sand 220. Every shiny spot must be gone.
4. Mask pads, bolt holes and the 140 mm hardpoint tops: the beams sit on bare epoxy.
5. Prime and paint two thin coats. Recoat and hardening times: read them from the can and write them on the wall. Test on a coupon first: solvent paint on an unsealed pinhole melts the foam under it.
6. Leave it one full day before anything is clamped on it, longer if the can says so.

> **HOLD 8.** Finished hull weighs 3.2 kg, 3.6 kg at most, without pads. The two hulls differ by less than 0.3 kg. No pinholes: wipe with a damp dark cloth and look against a lamp.

---

# Boat

## 9. Cradle

**People and time:** 1 person, 3 h. **Drawing:** RB-13. Build it before step 10.

The thrusters hang 114 mm below the hulls. **Once they are on, the boat may only stand on this cradle.** Two frames, 170 mm high, at x = 620 and x = 1100. Foam and carpet on top. Strap it to the cart. Check that cart and cradle together are under 36 in wide and that they sink.

> **HOLD 9.** Two people can stand on it. It does not rock.

## 10. Frame

**People and time:** 2 people, 6 h. **Drawing:** RB-06.

![Beams](img/step_06_beams.png)

1. Cut two crossbeams of 20 x 40 at 740 mm, two rails of 20 x 20 at 1445 mm, one cross bar at 360 mm. File the ends.
2. Slide all T-nuts in **now**: for each rail 9 for the plate, 4 for the mast feet, 4 for the case blocks; 4 more in the port rail for the ball ramp. Tape over them.
3. Put both hulls in the cradle, transoms level with each other against a board.
4. Lay 1 mm rubber or two layers of tape on the hardpoints. Beams on edge, 40 mm upright.
5. Fit four brackets per joint: M6 x 25 down into the tee nuts, M5 into the lower slot of the beam. Finger tight.
6. Set hull centres to 600 mm at both beams. Measure the diagonals. Tighten: M5 4.5 N m, M6 6 N m, medium thread lock.
7. Clamp the rails on top at y = +/-170, from x = 215 to x = 1660. Two brackets per crossing.
8. Fit the four tow U-bolts round the beams at y = +/-212, forward pair facing forward, aft pair facing aft. They do not fit after the speed controllers are on.

> **HOLD 10.** Diagonals equal within 2 mm. Hull centres 600 +/- 2 mm at x = 440 and 1400. Transoms level with each other within 2 mm. Both decks level to each other within 0.5 degrees. T-18: load one corner with twice the boat's weight; it moves less than 35 mm and no joint slips.

## 11. Deck plate and cross bar

**People and time:** 1 person, 4 h, plus two coats. **Cure:** overnight each. **Drawing:** RB-07.

![Frame](img/step_07_frame.png)

1. Cut 1415 x 360 from 4 mm okoume. Drill from `dxf/deck_plate.dxf` or the table.
2. **Before drilling for pump and nozzle:** lay the real parts on it.
3. Round every edge. Two thin coats of epoxy on both faces and in every hole. Sand 220 between them. Paint the top white.
4. Bolt it to the rails with M5 and wide washers. Add the cross bar at x = 605 with four brackets.

> **HOLD 11.** Weight 1.0 kg, 1.2 at most. Kneel on the middle with one knee: no crack, no loose bolt.

## 12. Thrusters and speed controllers

**People and time:** 2 people, 6 h. **Drawings:** RB-08. **Packs unplugged.**

![Leads](img/step_12_leads.png)

1. **When the thrusters arrive:** weigh all of them. Measure hole spacing, thread depth and the shape of the foot. Put the numbers into `printed/pylon.py`, print **one**, and try it. Then print the rest.
2. Set two thrusters of each rotation so that each pair turns opposite ways: forward port with aft starboard the same.
3. On the bench: four M4 x 20 stainless screws from the top of the pylon into the thruster, blue thread lock. They must not touch the motor: turn the propeller by hand.
4. Pylon to pad: four **nylon** M3 x 12. Finger tight plus a quarter turn. Never steel. They are the fuse in a collision.
5. Tie 2 mm cord from the hole in the pylon to the crossbeam, 100 mm slack.
6. Take the lead up the **inner** side of the hull through two clips, 30 mm clear of the duct, then to the controller. Leave a loop that hangs lower than the controller, so water drips off.
7. Order the 1.5 m cable. Then the lead reaches the controller without a joint in the splash zone. Solder 4 mm bullets, adhesive heat shrink over each.
8. Controllers on top of the beams, outside the rails, 1 mm heat pad under each. Screw the clips on.

> **HOLD 12.** T-18: pull one pylon with 120 N along the thrust line, both ways, one minute. No movement. Propellers turn freely and guards are on both sides. Lead cannot reach a propeller when pulled.

---

# Electrics

Work from the generated drawings. If this text and a drawing disagree, the drawing is right. Colours: **red** battery plus, **yellow** live only while the contactor is closed, black negative, pink 5 V, white signal, blue stop loop.

## 13. Kill board on the bench

**People and time:** 2 people, 14 h over two days. **Start on day 1.** Files: `shared/electrical/out/kill_board_schematic.pdf`, `kill_board_layout.pdf`, `kill_board_jumpers.csv`, `firmware/README.md`.

![Kill board layout](../../shared/electrical/out/kill_board_layout.png)

1. Fit the lowest parts first: jumpers, resistors, diodes. Then sockets, capacitors, relay, terminals. Check the stripe of every diode and the minus of every electrolytic. On RoboBoat R5 is 22 ohm 3 W.
2. Draw the tracks with bare wire on the solder side. Note that this side is mirrored in the drawing. A second person ticks off every net with the beeper.
3. **Radio board not fitted.** Bench supply 12 V, limit 0.1 A. Set the small converter to 5.0 V. Then fit the radio board.
4. Pair and flash both boards (`firmware/README.md`). Label them "ALLEGHENY".
5. Connect a real contactor and the red button to the board, **no packs**. Supply 14 V, limit 1 A.
6. Run E1 to E7 from `firmware/README.md`. Film them.
7. Wash off flux, dry, three coats of silicone coating on both sides, terminals and sockets masked. Dry as the bottle says.
8. Repeat E2, E4 and E5 after coating. Then T-10, salt mist.

> **HOLD 13.** Plugging in the supply 20 times: the contactor **never** clicks. STOP opens it in under 0.3 s, 20 of 20. Handheld without battery: opens in 0.7 to 1.0 s, 20 of 20. TEST A and TEST B each open it alone. Nothing closes again without the reset button. **One failure means no go.**

## 14. Battery box

**People and time:** 2 people, 16 h. **Drawings:** RB-10, `roboboat/electrical/out/schematic.pdf`, `harness.csv`. **No packs in the room until HOLD 14.**

![Battery box](img/step_08_battery_box.png)

1. Measure the parts drawn with dashed lines on RB-10. Move things on paper first.
2. Paint or wrap the case white. Black ones pass 60 C inside.
3. Cut the two ports in the short sides, 75 mm above the plate. Never in the bottom. Lid hinge to the stern, latches to the bow.
4. Plywood floor 6 mm, sealed. Screw contactor, shunt, DIN rail with seven fuse holders, bus bar and kill board to it. A 3 mm wall between packs and electronics.
5. **Bus bar:** the wire list puts nine lugs on one shunt stud. Do not. One short 8 AWG link from shunt "L" to a bus bar, then every negative to the bar behind the kill board. Same for the contactor output: an M6 stud beside the contactor (RB-10). At most three lugs per stud.
6. Wire in this order: battery and contactor wires (P), thruster branches (T), pump and servos (A), computer feed (H1, H2), kill board and precharge (K, C), stop loop (S), lamp (L), signals (G), battery monitor (N11 to N18). Tick each line in `harness.csv`.
7. Crimp, then pull every lug with 50 N or more. Label both ends with the wire number.
8. Cable ports: feed each wire through its own hole, 300 mm out. Connectors stay outside. Scuff the wires lightly. Fill the cup 10 mm deep with **neutral-cure** silicone. Vinegar-smelling silicone eats copper. Let it cure 3 days or as the tube says. Do not flex it.
9. Twist plus and minus of each thruster pair, one turn every 30 to 40 mm. It keeps the compass honest.
10. Set all 5 V supplies to 5.2 V before anything is connected to them.
11. Fuses last: 20 A for four thrusters, 15 A computers, 10 A pump and servos, 5 A kill board, 40 A on each pack.

> **HOLD 14.** T-01. Every wire of `harness.csv` ticked by a second person. Plus to minus: over 100 ohm, and rising, as the capacitors charge. Red button pressed: no path past the contactor. First power from a bench supply at 14 V with a 1 A limit. 0 V on every thruster plug with the button pressed. Weight 4.4 kg with packs.

## 15. Computer case

**People and time:** 1 person, 12 h, then software. **Drawing:** RB-11.

![Computer case](img/step_09_computer_case.png)

1. White case, one port in the bow side. Lid hinge to starboard. Plywood floor 6 mm.
2. Autopilot flat on 3 mm foam tape, **arrow to the bow**. Not beside the fan or the converters.
3. Take the audio interface out of its housing. Leave it out until hydrophones are built.
4. Computer with cooler, router, two converters, diode with capacitor, 40 mm fan to stir the air.
5. Both converters at 5.2 V, measured under load, before the computer is connected.
6. Camera cable through the slot in the port. Close it with the split plug and silicone.
7. Load the autopilot parameters twice, with a reboot between (`software/ardupilot/roboboat.param`).

> **HOLD 15.** 5.2 V +/- 0.1 V at the computer while it works hard. Nothing on the board over 60 C after 30 min with the lid closed on the bench. Weight 3.2 kg.

## 16. Cases, button, lights, antenna

**People and time:** 2 people, 5 h.

![Cases](img/step_10_cases.png)

1. Battery box centre at x = 412, computer case centre at x = 860. Corner blocks on the rail slots. One 25 mm cam strap round each case, through the slots at the centre line.
2. Post sockets on the cross bar: GNSS in the middle, light at y = 110. Tie the posts together at z = 540.
3. Button box on the port end of the bar. Red button on top, reset button facing outboard. The gland is low and faces aft.
4. Antenna of the kill link on the end of the tie, upright. Top at z = 712. **Nothing on the boat may be higher than z = 799** or it fails the 3 ft box.
5. Seal the foot of the light tower with silicone.
6. Run cables along the rails, tied every 150 mm. Thruster power on starboard, signals on port. They cross only at right angles.

> **HOLD 16.** Both lids open fully with everything fitted. Packs come out without moving anything else. Spray both closed cases with a garden hose from 2 m for 5 min, **electronics out, paper towel in**: dry. Pull each cable at its port with 50 N: no movement.

## 17. Camera mast and compass

**People and time:** 1 person, 5 h. **Cure:** overnight. **Drawing:** RB-12.

![Mast](img/step_11_mast.png)

1. Cut the tubes: two of 392 mm, two of 434 mm. Posts: 450 and 285 mm. Remove burrs.
2. Bolt the feet down. Dry fit legs and head. Side feet at x = 1187, forward feet at x = 1400.
3. Take it apart, sand the tube ends, glue with epoxy and flock, put it back **on the boat** to cure in place. Pin each joint with M4.
4. Measure the camera board before printing its housing. Seat the window in silicone.
5. Wedge under the housing, thin side forward: lens 5 degrees down.
6. Compass and GNSS on the middle post, arrow forward, at least 300 mm from battery and thruster cables. Nylon or brass screws in its housing. The radio receiver goes in the same housing with its antennas apart.

> **HOLD 17.** Lens at z = 690 +/- 10 mm, 5 +/- 1 degrees down, straight ahead within 1 degree. Push the head with 10 N sideways and fore and aft: less than 1 mm. The picture shows no part of the boat. Compass turns less than 2 degrees when a lid is opened or a pack is plugged in.

---

# Finish

## 18. Payload

**People and time:** 1 person, 12 h. **Parallel:** yes. The boat can float without any of it.

![Payload](img/step_13_payload.png)

**Water jet.** Glue the pick-up to the inside of the starboard hull at x = 1000. Its slots sit 13 to 42 mm above the keel line: always under water. Hose to the pump at x = 1160, y = -106, then to the nozzle with a 300 mm loop, so that it can turn. Hose clamps on every barb. Drill the jet to 4.0 mm. Set 35 degrees, then adjust. Range: to be measured, T-39.

**Ball ramp (optional).** Drawing RB-14. An open trough. Three racquetballs wait in single file and roll out one at a time. Gravity only: no spring, nothing under tension.

![Ball ramp gate](img/step_14_ball_ramp.png)

1. Print the four trough pieces, the gate, two heads and two feet. Sand the inside until a ball rolls without a sound. **No step at a joint:** a slow ball stops there. A joint may drop toward the bow by 0.3 mm, never rise.
2. Bolt the pieces together, two M4 at each joint, on a straight edge.
3. Cut two posts of 16 mm tube, 258 mm and 79 mm. Dry fit on the port rail, then glue and pin.
4. Bolt the servo to the port cheek. Gate on the horn, M4 pivot on the starboard side.
5. Set HOLD: the front finger is down, 10 mm above the ball's middle. RELEASE is 58 degrees further: the rear finger is down and holds ball 2. Set both in software. Servo output S6, wire name SV2.
6. To launch one ball: RELEASE for 0.5 s, then back to HOLD. The next ball rolls forward by itself.
7. The gate cannot let two balls pass: one finger is always lower than a ball can pass (calculated through the whole swing).

**Reach, an estimate to be tested (T-39).** Boat floating at its calculated waterline.

| | No losses | 20 % of the speed lost |
|---|---:|---:|
| Drop from the gate to the lip | 300 mm | 300 mm |
| Speed at the lip | 1.88 m/s | 1.50 m/s |
| Middle of the ball at the lip, above the water | 0.23 m | 0.23 m |
| Lands ahead of the lip | 0.38 m | 0.31 m |
| **Lands ahead of the bow** | **0.38 m** | **0.30 m** |

How: a racquetball is hollow. Rolling without slipping it turns 3/5 of the drop into speed, v = sqrt(1.2 x g x drop). Then it falls 0.20 m in 0.20 s. Soft balls, rough print and joints cost speed. How much is not known.
Test on land first: lip 0.30 m above a sand tray, 20 balls, measure each one. Give the mean and the shortest to the software lead.

**Hydrophones (last, only for the pinger task).** Both tubes in one pod, 15 mm apart across the boat, glued under the starboard hull at x = 900. Shielded cable. The port one goes to the left audio input.

> **HOLD 18.** Pump runs 5 min without a drip at any barb, and stops with the red button. Ball ramp: three balls stay put while the boat is tilted 15 degrees each way and shaken. One ball per command, 30 of 30. Nothing of the ramp shows in the camera picture.

## 19. Tow harness

**People and time:** 1 person, 1 h.

![Tow harness](img/step_15_tow.png)

1. Two equal legs of 3/8 in floating rope from the forward U-bolts to one ring, 750 mm ahead of the beam. The ring reaches past the bows.
2. Splice, or tie bowlines and tape the ends. Lead them over the crossbeam, not under the hulls.
3. When not used, tie the ring back on deck with a light line. Nothing may hang near a thruster.

> **HOLD 19.** T-30: pull the ring with 520 N (twice the boat's weight) ahead, 30 degrees up and 30 degrees to each side, then on one leg alone. Nothing moves or stays bent.

## 20. Weigh, balance and box check

**People and time:** 3 people, 2 h.

1. Weigh boat and cradle, then the cradle alone. Compare with [the table](#weights-to-check).
2. Lay a pipe across under both hulls. Find the balance point. It should be **807 +/- 15 mm** from the transom with the ball ramp, about 795 mm without it.
3. Hang or prop one side: the balance across must be within 5 mm of the centre line.
4. Slide the boat into a frame of 6 x 3 x 3 ft (1829 x 914 x 914 mm) made of lath. Calculated size 1780 x 752 x 881 mm. The antenna counts, the tow ring is folded back.

**Trim.** Calculated: 0.3 degrees bow down with the ball ramp, about 10 mm over the length, and level without it. That is acceptable. To change it:

| Move | Change |
|---|---|
| Battery box 40 mm aft | 0.1 degree bow up |
| Leave the ball ramp off | about 0.2 degrees bow up |
| 1 kg of anything 500 mm aft | about 0.3 degrees bow up |

> **HOLD 20.** T-20. Under 29 kg. Fits the frame. Balance in range. Write the real numbers into the record sheet and give them to the software lead, who puts them in `design.yaml` through its owner.

## 21. Commissioning order

Do not skip or swap. Each line needs the one above. Propellers off or guarded, boat on the cradle.

| | What | Pass | Test |
|---|---|---|---|
| 1 | Every wire checked, 1 A bench supply | HOLD 14 | T-01 |
| 2 | Handheld on. Plug in **one** pack, then both. Packs within 0.05 V of each other first | contactor does not click | T-05 |
| 3 | Arm. Red button, STOP, handheld battery out | times as in HOLD 13 | T-02, T-03 |
| 4 | Precharge | over 90 % of pack voltage before closing | T-09 |
| 5 | Radio control: transmitter off | zero thrust | T-38, on the bench first |
| 6 | Each thruster alone at 10 %. Order: S1 forward starboard, S2 aft starboard, S3 aft port, S4 forward port. Forward signal pushes water aft | right one turns, right way. Wrong way: swap two motor wires | T-11 |
| 7 | Stick forward, sideways, turn | the right pairs push | `software/ardupilot/roboboat.param` |
| 8 | Kill tests again, thrusters turning | as 3 | T-02 |
| 9 | Accelerometer level, compass, compass-motor calibration | compass under 5 degrees at full thrust | T-34 |
| 10 | Camera calibration, lights: red off, amber manual, green autonomous | | `software/tools/calibrate_camera.py` |
| 11 | Cases closed, two hours running under a lamp | air under 60 C, processor under 80 C | T-17 |

## 22. First float

**People:** 5, one of them only for safety. **Place:** a pool or a calm shore, warm water if possible. Cold water kills: nobody wades in without a float vest and a second person holding a line.

1. Checklists 1 and 2 in `docs/07-operations.md`. Shore line on the aft U-bolt. Packs **out**, equal weight in.
2. Roll in on the cart. About 250 mm of water over the ground floats it off.
3. Wait 15 min. Look at the waterline. Take out, wipe, look for water in the cases.
4. Measure: keel to waterline **71 +/- 15 mm** amidships. Bow down 1 degree or less. Level across within 1 degree.
5. Push down one corner with 5 kg. It comes back.
6. Packs in. Kill tests on the water: red button, STOP, handheld off.
7. Pilot by hand, slow: ahead, stop, sideways, turn. Then bollard pull, T-31.
8. Do not test GNSS modes indoors. The compass is not to be trusted near steel in the walls.
9. Back out: unplug packs, open lids, dry, look for loose bolts, rinse with fresh water after salt.

> **HOLD 22.** No water in either case. Draft and trim in range. All three kill tests pass on the water. Every nylon screw still tight. Then the boat may go to open water.

If it floats low by more than 15 mm, weigh it again before looking for a leak: 1 kg is 2 mm. Solid foam cannot fill up, but a hole in the skin lets water between glass and foam. Dry it, sand it, patch it.

## Record sheet

Copy this into the team's log. Two names for every hold.

| Hold | Measured | Pass | Date, room C | Names |
|---|---|---|---|---|
| 1 Templates: length, five heights | to be measured | | | |
| 2 Profile: depth at x 900 | to be measured | | | |
| 3 Block: width, straightness, twist | to be measured | | | |
| 4 Cores: weight port, starboard | to be measured | | | |
| 5 Hardpoints: 440, 1400, pull | to be measured | | | |
| 6 Glassed hulls: weight port, starboard | to be measured | | | |
| 7 Toe: four pads, mm off the line | to be measured | | | |
| 8 Painted hulls: weight | to be measured | | | |
| 9 Cradle | | | | |
| 10 Frame: diagonals, corner load | to be measured | | | |
| 11 Plate: weight | to be measured | | | |
| 12 Thrusters: weight, 120 N pull | to be measured | | | |
| 13 Kill board: times | to be measured | | | |
| 14 Battery box: weight, checks | to be measured | | | |
| 15 Computer case: weight, 5.2 V | to be measured | | | |
| 16 Cases: hose test | | | | |
| 17 Mast: angle, movement | to be measured | | | |
| 18 Payload | to be measured | | | |
| 19 Tow: 520 N | | | | |
| 20 Boat: weight, balance, size | to be measured | | | |
| 22 Float: draft, trim, dry | to be measured | | | |

Pictures: `python roboboat/drawings/steps.py`. Drawings: `python roboboat/drawings/make.py`. Printed parts: `python roboboat/drawings/printed/make_parts.py`.
