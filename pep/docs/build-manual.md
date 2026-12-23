# Monongahela: build manual

A 2.20 m plywood race boat, built by stitch and glue. This manual assumes you have never built a boat. Do the steps in order.

**Read first:** [design issues](design-issues.md). It says what is still open. The hull (steps 1 to 14) can start now.
**Drawings:** [index](../drawings/index.md). Numbers like H-01 are drawing numbers. If the manual and a drawing disagree, stop and ask.
**Units:** mm unless noted. x is forward from the transom, y is to port, z is up from the keel. 1 in = 25.4 mm.

![Finished boat](img/20-finished.png)

## How to use this manual

- Each step gives people, hours, tools, materials, the work, the mistakes people make, and a **hold point**.
- A **hold point** is a check with a number. Two people sign it. A fail means fix it now, because the next step hides it.
- Limits marked * are set in this manual from normal workshop practice. The others come from the drawings, `design.yaml` or the test plan.
- "To be measured" means nobody has the number yet. Write yours down.
- Hours are estimates for a first-time team. They do not include cure time.
- Tests with a T number are in the [test plan](../../docs/05-test-plan.md). Record them there.

## Words used in this manual

| Word | Meaning |
|---|---|
| transom | the flat back wall of the boat |
| keel, chine, sheer | the three long edges: bottom middle, corner between bottom and side, top edge under the deck |
| port, starboard | left and right when you look forward |
| frame, bulkhead | a plywood wall across the boat; a bulkhead is watertight |
| web, bed, bearer | 12 mm plywood pieces standing on the bottom that carry the strut, the motor and the trays |
| dry, dry fit | put together without glue, to check it |
| fillet | a rounded bead of thick epoxy in an inside corner |
| tape | glass tape 75 mm wide, wetted with epoxy. Never sticky tape, unless it says packing or masking tape |
| glass, cloth | woven glass fibre. Dry it is white, wet with epoxy it turns clear |
| peel ply | thin nylon or polyester cloth laid on wet epoxy and torn off when hard. It leaves a clean rough surface |
| tack | hold with a few small spots of glue |
| limber hole | a hole at the lowest point that lets water run to the pump |
| tang | the upright flat end of a strut leg, inside the boat |
| coaming, ledge, skirt | the low wall round the hatch; the strip on it that carries the seal; the rim of the hatch cover |
| offcut | a scrap piece of the same material |
| feeler | a thin steel strip of known thickness. "Feeler 0.2 does not go in" means the gap is smaller than 0.2 |
| nyloc | a nut with a plastic ring that does not shake loose. Use each one once |
| waxed | rubbed with paste wax, three thin coats, so epoxy does not stick |
| run-out | how far a turning shaft swings to the side, read on a dial gauge |

**Forces.** 10 N is about 1 kg on a hanging scale. So 80 N is 8 kg, 520 N is 53 kg, 980 N is 100 kg, 1250 N is 127 kg.

## When to stop and ask

Stop, put the tool down and fetch the person who leads the build when:

- a check fails twice, or you do not understand what it asks,
- a part needs force to go in. Nothing in this boat is pushed in by force,
- the drawing and the part in your hand do not agree,
- the epoxy in the cup gets warm or thick before you are done. Do not add more: scrape up, mix a new cup,
- the test cup is still sticky the next day. Do not cover it with a new layer,
- you are about to cut the hull or the deck and nobody has read the numbers back to you.

## The plan at a glance

| Step | Work | People | Hours | Then wait |
|---|---|---|---|---|
| 1 | Set up the shop, practise with epoxy | 4 | 4 | 1 day |
| 2 | Loft and cut the panels | 3 | 8 | - |
| 3 | Glue up the 12 mm parts, cut the frames, bracket holes | 2 | 8 | 3 x 1 day |
| 4 | Stitch the hull | 4 | 4 | - |
| 5 | Square it and tack it | 4 | 3 | 1 day |
| 6 | Fillet and tape the inside | 3 | 5 | wet on wet with 7 |
| 7 | Glass the inside of the bottom | 3 | 3 | 1 day |
| 8 | Glue in the frames | 2 | 4 | 1 day |
| 9 | Line up and glue the webs, beds, bearers | 3 | 10 | 1 day |
| 10 | Bow block, tow tube, sheer strips, cables | 2 | 5 | 1 day |
| 11 | Seal the inside, fit the foam | 3 | 6 | 1 day |
| 12 | Deck on | 4 | 4 | 1 day |
| 13 | Tape and glass the outside | 4 | 10 | 2 x 1 day |
| 14 | Coaming, hatch cover, leak test | 2 | 8 | 1 day |
| 15 | Fair and paint | 3 | 14 | 7 days for hard paint* |
| 15a | Later upgrade: spray strakes. **Skip on the first build** | 2 | 5 | 2 x 1 day |
| 16 | Strut, hull tube, seal | 3 | 6 | 1 day |
| 17 | Shaft and thrust block | 2 | 4 | - |
| 18 | Motor, plate, cooling | 3 | 8 | 1 day |
| 19 | Rudder and trim tabs | 2 | 6 | 1 day |
| 20 | Propeller: balance, pin, cone | 2 | 4 | - |
| 20a | Trays, controller plate, straps | 2 | 4 | 1 day |
| 21 | Kill board, isolator board and handheld on the bench | 2 | 20 | 1 day coating |
| 22 | Case and wiring in the boat | 3 | 14 | - |
| 23 | Weigh and balance | 3 | 3 | - |
| 24 | Float, flood and flip | 5 | 5 | - |
| 25 | Commissioning | 4 | see step | - |

About 450 person-hours. Machined parts (M sheets) run in parallel at the machine shop: strut, propeller, shaft ends, thrust block, rudder, bracket, motor plate. **Book the shop first.**

---

# Safety

Read this aloud together before step 1.

### Epoxy

- Epoxy makes some people allergic, for life. It happens through skin contact, so do not let it touch skin. Nitrile gloves always, two pairs for glassing, change them when sticky. Long sleeves, eye protection.
- Resin on skin: wipe it off, then soap and water. **Never acetone on skin**: it carries resin through.
- Resin in eyes: rinse 15 minutes, then medical help.
- Work with moving air. If you smell it strongly, wear the organic vapour mask.
- **A full cup gets hot.** Mix 300 g or less at a time. Pour it out into a tray at once. A cup that smokes goes outside on concrete. Do not put it in a bin.
- Wet rags and cups go outside to harden, spread out, before they go in the bin.
- Uncured dust is worse than liquid. Never sand epoxy that is less than a day old or feels soft.

### Sanding and glass

- P100 mask, eye protection, long sleeves, vacuum on the sander. Okoume dust and glass dust both harm lungs.
- Wash arms with cold water first. Hot water opens the skin to glass fibres.
- No sanding while someone else laminates or paints.

### Acetone and paint

- Flammable. No flames, no sparks, no heaters. Lid on the can. Use it for tools only. It melts the foam.

### Lithium battery

- The pair gives 50.4 V and more than 2,000 A into a short. A dropped spanner can weld itself on and burn.
- Take off rings and watches. Insulated tools. Tape over every bare lug until it is bolted.
- **The packs go in last and come out first.** Never work on wiring with a pack plugged in.
- Charge each 6S pack alone, in its bag, on concrete, with a person watching. Rules are on sheet 7 of [operations](../../docs/07-operations.md).
- A swollen, dented or hot pack: carry it outside in its bag if safe, keep 10 m away, call for help. Water cools a burning pack; the extinguisher only stops things around it.

### Spinning propeller and motor

- **The propeller is off the shaft whenever the boat is on land.** Rule 15. It goes on at the water, last, and comes off first.
- Hands go near it only with the disconnect OFF, said aloud, and the packs unplugged.
- Bench runs: boat strapped to the stand, nobody in the plane of the coupling or behind the shaft, one person on the stop button who does nothing else.
- No loose sleeves, long hair tied back, no gloves near turning parts.
- **The stop holder never waits for the autopilot.** It cannot feel the rudder. If the rudder servo dies at race speed, the autopilot usually cuts the power after 6 to 13 s, and the boat stops 57 to 112 m further on (simulated). **If the rudder happens to be straight, the boat runs on to the fence, up to 280 m.** The boat does not turn as it should: press STOP at once.
- A bare motor pulled by hand makes voltage. Turn the shaft slowly when the controller is open.

---

# Epoxy: what you need to know

System on the parts list: US Composites 635 resin with 3:1 medium hardener.

| Shop temperature | Time in the cup | Hard enough to move on | Sand |
|---|---|---|---|
| 27 °C (80 °F) | 20 to 25 min | 8 to 10 h | 24 h* |
| 20 °C (68 °F) | about 35 min* | overnight, about 16 h* | 36 h* |
| 13 °C (55 °F) | about 1 h* | about 24 h | 3 days* |
| below 13 °C | **do not use** | | |

The 27 °C and 13 °C figures are the supplier's. The rest are estimates. **Pour a test cup of every batch and write the time on it.** If your cup is not hard, neither is the boat. Full strength takes about 7 days at 20 °C*.

- **Ratio 3 parts resin to 1 part hardener by volume.** The pumps do this: one full stroke of each. First pump both ten times into marked cups, check that you get 3 to 1, and write on the pump how much one stroke gives. More hardener does not make it faster. It ruins it.
- Mix 2 full minutes. Scrape sides and bottom. Then tip into a second cup and mix 30 s more.
- **Blush.** This epoxy grows a waxy film. Before you sand, glue or paint on cured epoxy: wash with warm water and a grey pad, dry, then sand. Skip this and the next layer peels off.
- A new layer within about 12 h*, while a fingernail still marks the last one, bonds without sanding. After that: wash, sand with 80 grit until dull, wipe.
- Keep the shop between 18 and 25 °C from an hour before to a day after.

**Thickened mixes** (add powder after mixing the two liquids):

| Name | Add | Feels like | Use |
|---|---|---|---|
| Glue | cotton flock, a little silica | ketchup | laminating, frames, deck |
| Fillet | cotton flock and silica, about equal parts | peanut butter, does not slump | fillets, slots |
| Fairing | glass bubbles, a little silica | whipped cream | filling hollows, **never** for strength |

![Layers and fillets](img/d2-layers-and-fillets.png)

## Six jobs you will do again and again

**Seal or coat bare wood.** Brush on plain epoxy, thin, until the wood stops drinking it. Wait until it is sticky but no longer wet, about 4 to 6 h*, and brush on the next coat. No sanding if the next coat goes on the same day.

**Glue two parts.** Dry fit. Brush plain epoxy on both faces. Mix glue mix, spread it 1 mm thick on one face. Press together until a little oozes out all round. Clamp only so hard that it stays there. Wipe the ooze off, or shape it into a fillet.

**Make a fillet.** Brush plain epoxy on both sides of the corner. Pipe a bead of fillet mix. Pull the fillet tool along once, tilted about 45°. You are done when the bead is smooth and reaches both sides without a step. Scrape off the two thin ridges beside it. If it sags, the mix is too thin: more silica.

**Lay glass or tape.** Cut it dry, with scissors, before you mix. Put it in place, or wet it on plastic first. Pour or brush on epoxy and move it with the squeegee from the middle to the edges. Wait 2 minutes, look again: white spots are dry, give them a little more. Press bubbles out to the edge with the squeegee. Pull off what is too much. You are done when it is clear all over and you can still see and feel the weave. Where two pieces meet, lap them 25 mm.

**Coin test.** Next day, tap the glass with a coin every 20 mm. A clear click is good. A dull sound is a bubble. Smaller than 20 mm: leave it. Larger: cut the bubble out with a knife, sand 25 mm round it, lay a patch.

**Drill a hole that will never rot.** Drill 3 mm larger than the screw needs. Tape the back shut. Fill it with thickened epoxy, no bubbles. Next day drill the right size through the epoxy. The screw now sits in epoxy, not in wood.

# Materials and tools

### Consumables

Estimates for one hull, from the panel areas. "Have" is the PEP share of the parts list.

| Item | Need | Have | |
|---|---|---|---|
| Okoume 4 mm, 4 x 8 ft | 2 sheets, no spare | 2 | H-03 uses both. One spare sheet is wise |
| Epoxy, mixed | about 4 L with 25 % waste | 4.5 L | enough, not generous |
| 6 oz glass, 60 in wide | 2.7 yd | 6.3 yd | one 2.4 m length: 550 strip outside, two 230 strips inside |
| 4 oz glass, 50 in wide | 4 yd | 4 yd | sides and deck from 2.4 m, hatch cover from 1.2 m |
| Glass tape 75 mm (3 in) | 31 m | 23 m, half of a 50 yd roll | short. A second roll is on `pep_missing.yaml` |
| Copper wire 18 ga | 11 m, 75 stitches | 7.6 m (25 ft) | **buy a second roll** |
| Cotton flock, silica, glass bubbles | 0.3, 0.1, 0.1 kg | yes | shared tubs |
| Peel ply | 3 yd | shared | on the bottom, both sides |
| Foam, 2 in XPS | 36.5 L finished, about half a sheet | shared | |
| Gloves | 80 pairs | 100 pairs (2 boxes of 100 gloves), shared | buy one more box |
| 2 in brushes, 4 in rollers | 15 and 6 | 12 and 10, shared | buy brushes |
| Mixing cups 300 ml, sticks | 60 | none | on `pep_missing.yaml`. The 1 qt buckets are too big for one mix |
| 80, 120, 220 grit discs | 20, 20, 10 | 30 of 80 grit, shared | 120 and 220 are on `pep_missing.yaml` |
| Topcoat | 1 qt | 1 qt | primer is on `pep_missing.yaml` |
| Plastic sheet, packing tape, masking tape | 10 m², 2 rolls, 2 rolls | none | plastic sheet is on `pep_missing.yaml` |

Small parts that were missing from the parts list, with shops and prices: [`bom/sources/pep_missing.yaml`](../../bom/sources/pep_missing.yaml).

### Tools

Jigsaw with a fine wood blade, block plane, random-orbit sander with vacuum, drill and 2 mm bits, side cutters, pliers, 12 spring clamps, 6 bar clamps, squeegees, scissors, straightedge 2.4 m, steel rule, square, inclinometer (phone), tight string, 1 mm to 0.05 mm feelers, dial gauge with magnetic base, V-blocks, calipers, digital scale 0 to 5 kg by 1 g, digital scale 0 to 50 kg, torque wrench 2 to 25 Nm, taps M5 and M6, multimeter, 2 to 3 A bench supply.

Also: soldering iron, heat gun, half-round and round files, long sanding board, hole saw 114 mm, drills 1.8, 3.1, 4.4, 5.3, 6.5, 8, 9.5 and 16 mm, countersink, small mirror on a stick, torch, paste wax, freezer bags for the fillet mix, lever hoist or ratchet puller for 300 kg, hanging scale 0 to 50 kg and 0 to 300 kg, crimping tool for 8 AWG and small lugs, wire stripper.

**Fillet tool:** a 30 mm disc cut from ply, for a 15 mm radius. Make four.
**Stand:** two cradles cut to the hull's V, padded with carpet, 700 high, at x 300 and x 1400. Under the transom leave 350 clear so the rudder can drop out.

---

# Part 1. The hull

## Step 1. Set up and practise

**4 people, 4 h.** Bench 2.5 m x 1.2 m, flat within 2 mm under a string*. Plastic on it and on the floor.

Everyone does this once, in pairs. Wear gloves, glasses and long sleeves from the first drop.

1. Drill 2 mm holes 8 mm from one edge of two offcuts 200 x 200, 50 apart. Tie them into a V with copper wire, about 140° open, like the bottom of the boat.
2. Mix about 100 g. Pour a little into a clean cup, write the time on it: that is your test cup.
3. Fillet the inside of the V and lay one strip of tape over it while it is soft (see "Six jobs").
4. Lay a piece of 6 oz cloth on one flat side.
5. Next day: is the test cup hard? Your fingernail must leave no mark. Then put on eye protection and break the V over your knee, wearing long trousers.

**Hold point 1.** The wood must tear, not the glue line. If the glue peels off clean: wrong ratio, poor mixing, or blush. Do it again. Do not touch the boat until this passes.

## Step 2. Loft and cut the panels

**3 people, 8 h.** Drawings H-01, H-02, H-03. Straightedge, batten, 40 small nails, jigsaw, plane.

Lofting means drawing a long curve from a table of numbers. The panels are 2.24 m long, so they do not fit a laser. They do fit an 8 ft sheet without a joint. If your ply came ripped short, H-01 shows how to join it.

![Lofting](img/d1-lofting.png)

1. Draw a base line along the sheet with the straightedge. Check it with a tight string.
2. Mark x every 100. Square a line up at each mark. At each line measure up from the base line the two numbers in the H-01 table (first the keel or lower edge, then the upper edge). Mark the two bow corners from the small table. One person reads, one measures, one reads back.
3. Put a nail at each mark. Bend the batten round them. Sight along it from one end. One nail making a bump is a wrong mark: measure it again.
4. Draw the curve. Repeat for the side panel. Or print `H-01-bottom.pdf` and `H-01-side.pdf` full size on a roll plotter and check the 2000 mm line.
5. Before cutting, mark the frame lines and the stitch holes from H-02, with a soft pencil. The marked face will be the INSIDE.
6. Cut 1 mm outside the line, good face down, sheet fully supported. Four cuts: two bottoms, two sides.
7. Clamp the pair of bottoms with the good faces together. Plane both to the line at once. Stop when the pencil line is just gone. Same for the sides.
8. Still clamped, drill the 2 mm stitch holes through both.
9. Plane the keel edges to about 70° so the V closes on the outside: take wood off the inside face only, and leave the outside edge where it is.
10. Write on each: PORT or STBD, BOW, INSIDE.

![Panels](img/01-panels.png)

**Common mistakes.** Two left panels instead of a pair. Measuring from the last mark instead of from the end, so errors add up. Forgetting to mark frame lines on the inside.

**Hold point 2.**

| Check | Pass |
|---|---|
| Length of the bottom panels | 2239 ±2 |
| Length of the side panels | 2245 ±2 |
| Width at x 500, bottom and side | 223.5 ±1 and 232.8 ±1 |
| Pair laid together, edge to edge | 0.5 or less apart anywhere |
| Four panels, bare | 3.4 kg ±0.3 (calculated from area at 457 to 540 kg/m³, the range of the sheets on sale) |

## Step 3. Glue up the 12 mm parts and cut the frames

**2 people, 8 h, spread over four days.** Drawings F-01 to F-05, T-01, H-03. Laser for parts that fit its bed, jigsaw for the rest.

1. Laser: cut one 50 mm test square first. Some ply glue only chars. Exhaust on, never leave it alone. Sand the brown edge off before gluing.
2. Cut frame A, frame B, bulkhead, transom. The frames have a notch in each top corner for the sheer strips.
3. Cut three layers each of the transom pad, strut web, thrust web, motor web, engine beds, bearers and servo shelf. For each part: brush plain epoxy on every face that will touch, then spread glue mix 1 mm thick on one of the two. Stack on plastic. Two small nails stop them sliding. Clamps every 100, or 20 kg of weight on it: a thin line of glue must ooze out all round, not pour out. Next day pull the nails and trim to the line.
4. Glue the pad to the inside of the transom, middle on middle, top edges level.
5. Cut the 28 x 4 strap slots in the bearers (T-01) and the 15 x 10 limber holes in the **thrust web and the motor web** (F-05). Seal them now, three coats. Round the four upright corners at both ends of the strut web, thrust web and motor web to radius 5: a square end cracks the bottom beside it.
6. **Rudder bracket holes, on the bench** (M-09, F-04). You need the finished bracket and its tapped backing plate:
   1. Mark on the outside of the transom: the centreline, and lines at z 37 and z 123. Clamp the bracket there, with its holes on these lines and the same distance from the centreline. Drill four 6.5 holes through bracket, transom and pad.
   2. Bracket off. Open the four holes to 9.5. Fill them with thickened epoxy. Wait a day.
   3. Bracket on again as the template. Drill 6.5 through the epoxy. No bare wood is left in the holes.
   4. Bond the tapped plate to the inside with thickened epoxy. Pull it up with the bracket outside and four **waxed M6 x 30** screws.
   5. Next day, screws out.

**Common mistakes.** Clamping so hard the joint runs dry. Layers slipping. Gluing the pad to the outside of the transom.

**Hold point 3.** Laminated parts 12.0 to 13.0 thick, flat within 1 over 300. Tap along the edge: a dull spot is a dry spot, make it again. Transom pad on the face marked INSIDE. All four M6 x 30 screws run through the bracket into the plate by hand, and stick out no more than 0.5 inside.

## Step 4. Stitch the hull

**4 people, 4 h.** 75 copper stitches: cut pieces 150 long.

![Stitched](img/02-stitched.png)

1. Lay the two bottoms good face to good face. Stitch the keel edge from the transom to the bow. Push both ends of a wire through a pair of holes from the inside, so they come out on the **outside**. Twist them together with pliers, three turns, loose: you can still move the panels 3 mm.
2. Open it like a book. Set it in the cradles.
3. Wire in the transom. It stands inside the ends of the panels.
4. Add the sides, from the transom forward, one person each side. Holes match one to one.
5. Pull the bow together last. The bottom panels bend and twist most in the last 300. If they fight, lay a wet hot towel on the outside for 10 minutes.
6. Set frames A and B and the bulkhead in, dry, on their pencil lines. They are the mould that gives the shape.

![Frames in dry](img/03-frames.png)

**Common mistakes.** Tightening each stitch as you go: the panels creep and the bow does not meet. Do them all loose, then tighten from the middle outwards with pliers: pull, then twist half a turn at a time. Twisting wire until it snaps: stop when the edges touch.

**Hold point 4.** Edges touch or gap 2 at most, all along. Inside corners meet, none overlap. Frames on their lines within 2.

## Step 5. Square it and tack it

**4 people, 3 h.** This is the most important hour of the build. A twisted hull stays twisted.

1. Level the transom across with the phone. Level a straight batten across the chines at x 930 and at x 1620.
2. Look from aft along the three battens. They must be parallel. Twist the hull in its cradles, wedge, look again.
3. Tight string from the middle of the transom to the bow. The pencilled middle marks of all frames must lie under it. If one does not, move that frame, not the string.
4. Measure both diagonals, transom corner to bow.
5. Put a 600 straightedge along the bottom outside, aft half, every 100 across. Shine a torch behind it and look for light.
6. Everything within hold point 5? Only then: put 30 mm dabs of fillet mix **between** the stitches, inside, keel and chines. Not on the frames.
7. Check everything again at once. You have about 20 minutes to push it right. If it is wrong the next day: cut the dabs with a chisel and do this step again.

**Common mistakes.** Checking once, tacking, and finding it moved. Dabs over the wires: you cannot pull them out later.

**Hold point 5.**

| Check | Pass |
|---|---|
| Twist, transom against frame B | 2 across the chines |
| Twist, transom against bulkhead | 3 across the chines* |
| Diagonals, transom corners to bow | 4 or less apart* |
| Frame middles under the string | 2 |
| Bottom, aft 900, 600 straightedge along the boat | 1 or less of light. No hook at the transom |
| Transom to keel line | 90 ±0.5° |

## Step 6. Fillet and tape the inside

**3 people, 5 h: one mixes, one fills, one tapes.** About 1.2 L of epoxy.

1. Next day: lift the frames out. Pull the wires, warming each with a soldering iron if it sticks. Cut any that will not move flush, both sides.
2. Paint plain epoxy 60 wide along keel, chines, transom corners.
3. Fill a freezer bag with fillet mix, cut 10 mm off one corner, pipe a bead about as thick as your finger. Drag the 30 mm disc along it, tilted. One steady pull. Scrape away what squeezes out at the sides. Do one metre, then let the taping person follow.
4. While it is still soft, wet a strip of 75 tape on plastic, lay it over the fillet, roll out the bubbles.

![Fillets](img/04-fillets.png)

Stop after keel, both chines and the transom corners. Run fillet and tape straight through where the frames will stand.

**Common mistakes.** Fillets too big. Each extra mm of radius is weight you carry in every race. Letting the fillet harden first, then having to sand it to tape it.

## Step 7. Glass the inside of the bottom

**3 people, 3 h, straight after step 6.** 6 oz cloth, two strips 230 wide, 2.4 m long. About 0.9 L.

1. Lay each strip dry from the keel to the chine tape. Cut round the transom pad.
2. Pour a little epoxy on the cloth, spread with the squeegee from the middle out. Clear cloth is wet cloth. White is dry.
3. Wait 2 minutes, wet the white spots again. Then scrape with the squeegee until the weave shows. A shiny surface is too much resin.
4. Peel ply on the areas where webs, beds and bearers will stand: x 0 to 180, 390 to 590, 660 to 930, 970 to 1250. Press it down until it is wet through. Tear it off just before you glue there, not earlier.

![Inside glass](img/05-inside-glass.png)

**Common mistakes.** Mixing too much and racing the cup. Pools in the keel. Bubbles over the chine tape edge.

**Hold point 6.** Next day, tap all over with a coin. Dull spots larger than 20 mm: cut out, patch. No white cloth. Test cup hard. Weigh the shell: bare panels plus 1.8 kg or less* so far.

## Step 8. Glue in the frames

**2 people, 4 h.** Wash off the blush. Sand 50 wide where the frames stand.

1. Try each frame again. Trim until it drops in with a gap of 0.5 to 2 all round. The bottom is slightly round at the bulkhead: hold the frame in place and copy the hull onto it: lay a pencil on a 5 mm block, slide the block along the bottom, and the pencil draws the shape on the frame. Cut to that line.
2. Tops of all frames level with the sheer. A batten laid across must touch the frame and both sides.
3. Coat the edges, glue mix in the gap, 10 mm radius fillet both sides, one layer of tape both sides below the chine.
4. The bulkhead makes the bow watertight: fillet and tape all round, both sides. No gaps.
5. When the glue is hard, cut the 15 x 10 limber holes at the keel in frames A and B only. Seal them with epoxy.

**Common mistakes.** Forcing a tight frame: it pushes a bump into the bottom that you will see and feel at speed.

**Hold point 7.** Straightedge along the bottom outside, across each frame: bump under 0.5*. Shine a torch behind the bulkhead in the dark: no light.

## Step 9. Line up and glue the webs, beds and bearers

**3 people, 10 h.** Drawings F-05, M-01, M-02, T-01. You need the finished strut, hull tube, thrust block and a **straight 3/8 in bar 1 m long** (roll it on a flat table: 0.2 or less of light).

Take two days for this step. On the first do items 1 to 7 dry, without any glue, and check hold point 8 as far as you can. Only when all of it fits, mix epoxy.

The bar stands in for the shaft. Everything that holds the shaft is glued while the bar runs through all of it.

![Alignment](img/12-alignment.png)

1. Check that the tapped rudder backing plate is on the transom pad (step 3) and that all four screws still turn. The strut web covers it for ever.
2. Set the strut web dry at x 24 to 36. Cut the two knees from 12 mm **birch** ply (F-05), with their limber holes. Try them between strut web and frame A.
3. Tear off the peel ply. Mark the two leg slots on the bottom, through the slots in the web: x 24 to 59, middle at y ±60. Drill and file 35 x 7 each. **The sides of the slots are upright**, not square to the panel: hold the file upright.
4. Cut the keel slot for the tube, x 407 to 524. Start with a row of 6 mm holes on the centreline, join them, then file until the tube lies in the slot along the bar with about 1 all round.
5. Wrap the bar in one layer of packing tape and wax it. **Wax the strut tangs, three coats.** Push the strut straight up from below. Its upright tangs slide through both slots without force. Slide the bar through the strut, the tube and the thrust block. Hang the thrust web on the block with its four bolts.
6. Set the bar: propeller centre at x 0, 80 below the keel. 10.0° nose up, with the phone lying on the bar while the keel is level. On the centreline at both ends, checked with the string. Hold it there with wooden wedges and hot glue outside the hull.
7. Slide the thrust web down until it stands on the glass. Its face must be square to the bar.
8. Now glue. Take out only what you are gluing, coat it, put it back, check the bar. First the strut web, then the two knees, then the thrust web, then the rest.
   Glue and fillet the strut web and the thrust web. Radius 15. **Tape both faces of the thrust web to the bottom with 75 mm glass.** Without the tape the glue under the thrust web is too weak (factor 1.4 to 2.2, needs 3). This is a hold point. **Strut web, aft side:** no tape fits there. Plug its 8 mm drain hole with a waxed rod. Tape the two strut slots shut from the outside, close round the tangs. Lay a thick bead of fillet mix along the foot of the transom pad, lower the web into it, then top up from above until the gap is full **20 deep over the whole 300 width**, about 75 g. Tape the forward face only, 50 wide or more. Next day pull the rod and brush epoxy round the inside of the hole, twice: water from behind the web now drains forward to the limber holes.
   **Strut knees:** bolt each knee to the inboard face of its tang, two M5 x 30 with washers on the wood. Glue the knees to the web, the bottom and frame A, with the strut as the jig. Glass tape **75 wide** on both faces of each knee, half on the wood, half on the bottom. The four payload bearers get the same 75 tape on both faces; cut it away round the strap slots.
   Then the engine beds, their aft ends cut to the lean of the thrust web and glued to it, then the motor web at x 905 to 917, the bearers of T-01 and the servo shelf.
   **Servo shelf:** glass tape 75 wide to the transom pad, on both faces of the shelf and both faces of its web, half on the wood, half on the transom. Fillets alone would break when the servo pushes on a stuck rudder (factor 1.0; with tape 3.9).
   Keep the fillets out of the limber holes and below the strap slots.
   **All three webs:** carry the fillet and the glass tape 25 past both ends of the web, up the side of the hull if the chine is nearer.
   **Payload bearers, all four:** three layers of 6 oz glass over the top edge, above the strap slot, each 60 long across the boat and centred on the slot. Fold them 5 down both faces and stop there: the slot stays open. When the payload jumps in a wave it pulls the strap up against this strip of wood; without the glass it has almost no reserve (1.1, with it 2.4). Do this before the inserts, and drill the inserts through the glass.
9. Set the sixteen M4 inserts of T-01 in the tops of the bearers: 6.5 hole, thickened epoxy, insert pushed in on a waxed screw.
10. **Turn the bar every 10 minutes while it sets.** It must stay free. Stop when the test cup is hard.
11. Next day: take out the four strut bolts and the four block bolts. Bar out, strut out, tube out. If the strut sticks, tap it down with a soft hammer and a block of wood. They go in for good in step 16.

![Webs and bearers](img/06-webs-and-bearers.png)

**Common mistakes.** Gluing the strut in now: you cannot glass the bottom with it there. Aligning to the shaft you bought before checking that it is straight. Forgetting the wax on the tangs.

**Hold point 8.**

| Check | Pass |
|---|---|
| Bar angle | 10.0 ±0.3° |
| Bar off the centreline | 1 at the strut, 1 at the thrust web |
| Bar turns after cure | with two fingers |
| **Glass tape on both faces of the thrust web, full width** | seen by two people, no white cloth, coin test clean |
| Thrust block against the web | feeler 0.2 does not go in |
| Engine beds level with each other | 0.5 |
| Backing plate, bonded in step 3 | the bracket fits and four M6 x 30 run in by hand, before the strut web is glued |
| Limber holes in thrust web, motor web and knees; drain in the strut web | a cup of water poured behind the strut web runs forward through frame A |
| Strap slots | a strap slides through each |
| **Glass tape, 75 wide, on both faces of both strut knees, of the four payload bearers and of the servo shelf with its web** | seen by two people, no white cloth. Strap slots open |
| **Epoxy filler behind the strut web** | 20 deep over the full width, no gap seen in a mirror |
| Strut bolts | all four go in and out with the knees glued; both nuts reached through frame A |
| Strut comes out and goes back in | by hand |

## Step 10. Bow block, tow tube, sheer strips, cables

**2 people, 5 h.** Drawings M-11, H-04. **After the deck is on, the bow can only be reached with one arm through the 4 in inspection plate.**

![Bow](img/07-bow.png)

1. Glue up the block from 12 mm **birch** plywood, sheets upright and fore and aft. Not okoume, not solid wood: they are too weak here. Fit it in the V, x 2022 to 2110, 50 high. Glue, 15 fillet all round, glass cloth over it onto both bottom panels. Next day drill 16 mm straight across, through skin, block and skin, at x 2075, z 206. Glue in the 5/8 in tube. Tape round both ends outside. File flush and round the inside edges: they carry the rope.
   Then the strop: 1.35 m of 8 mm Dyneema, spliced into a loop through the tube and the ring. The splice is a "long bury": each end is pushed 290 back inside the rope, then stitched. The rope maker shows it. Practise on a spare metre first. A knot is not allowed: it halves the strength. No bolt: a U-bolt here bends and fails (factor 0.87 to the side).
2. Glue a 12 x 14 softwood strip inside each sheer, top edge level with the ply, x 17 to 2080. Bevel it to the deck. It lies in the notches of the frames. Clamp every 100. The strip will not bend at the bow: saw three cuts half through its inside face, or soak it in hot water.
3. Fit the cable gland in the bulkhead. Pull through the cables for mast, antenna and status light. Leave 400 spare each side. Label both ends.
4. Glue 40 x 25 x 6 blocks inside the transom behind the outer trim tab screws.
5. Glue the foredeck doubler under the deck piece. Cut the inspection hole.

**Hold point 9.** Wire gauge and count at the bulkhead against `pep/electrical/out/harness.csv`. Then the tow test (T-30), below. It is done **once**: now, while you can still repair, or at the latest before the first tow.

### Tow test: 1250 N, straight ahead

1250 N is 127 kg on the scale, the full 3 g snatch load. **4 people, 2 h.**

**When.** The strut web, knees, epoxy filler and backing plate of steps 3 and 9 and the bow block are fully hard: a week at 20 °C*. The deck may be on or off.

**What you need.** Steel rod 12 mm, 200 long. Strap, lever hoist, shackles: each marked 250 kg working load or more. Hanging scale to 300 kg. Two fixed points in one line, ahead and behind, that can take 300 kg. A heavy blanket. Dial gauge or steel rule. Sharp pencil.

1. Hull level on its cradles. Screw the rudder bracket on dry, with its four M6 x 30, 6 Nm.
2. Push the rod through the stock holes of both lugs. Loop the strap round the rod **between** the lugs. Run it aft to the fixed point behind the boat. The boat is held here and nowhere else.
3. Shackle, scale, hoist from the tow ring to the fixed point ahead.
4. Rope, ring, bracket and strap must lie in **one straight line**. The ring is higher than the bracket, so the rope climbs 6 cm for every metre ahead of the ring, and the strap drops 6 cm for every metre behind the bracket. Look along it from the side. If it is not straight, the hull tips on its cradles.
5. Blanket over the rope. **Nobody stands in line with the rope or the strap, ahead or behind.** One person pumps the hoist from the side, one reads the scale, two watch the hull.
6. Pull to 200 N (20 kg). Draw a pencil line on the hull beside the end of the cross tube, and one at the middle of the transom beside a fixed ruler. This is zero.
7. Go up slowly, stopping at 50, 75 and 100 kg to look and listen, then 127 kg. Hold it for one minute.
8. Go back to 200 N. Measure again. Then let off.

Measure at the **end of the tube**, not at the ring: the rope splice settles several mm, and that is normal.

| Watch | Expected | Stop at once |
|---|---|---|
| Tube end against its line, under load | 0.1 to 0.2 | 1 |
| Tube end, back at 200 N | 0 | more than 0.3: the glue has moved, it fails |
| Middle of the transom, bulge aft | 0.7 | 2 |
| Sound | the rope creaks | any crack in the hull |
| Glass at the bow block, fillets round the transom | no change | white lines, a hairline |

**Do not** hold the hull with a plank inside the transom or a yoke round the bow: both are too weak. **Do not** pull to the side: that case is calculated, not tested (factor 6.2 at 30°). Lowest factor in this test: 2.1, the core of the transom.

After a stop: let off, keep everybody away until the rope is slack, mark the place, fetch the person who leads the build. Do not try again the same day. Take the bracket off afterwards: it goes on for good in step 19.

## Step 11. Seal the inside and fit the foam

**3 people, 6 h.** First sand every shiny place dull and wash. Then two coats of plain epoxy on every bare face: sides, frames, webs, under the deck. Do the ply edges three times. This is what keeps the boat from rotting and getting heavy.

The side foam keeps the flooded boat upright and level. **It is a safety part.**

![Foam](img/08-foam.png)

1. Six lengths, three a side: x 20 to 166, 174 to 926, 934 to 1600. Inner face at y 176, bottom at z 100, top at z 300. GA-01 shows the places. Notch the top corner for the sheer strip. Leave a hole in the **starboard** middle piece for the bilge hose (x 300, z 264).
2. Make a card template for each. The hull side slopes, so copy the slope onto the card. Cut two layers of 2 in board with a hand saw. Sand the shiny skin off.
3. Try them dry. Do not go inboard of y 176.
4. Glue with thickened **epoxy**. Never acetone or solvent glue: they melt it. Spread it thin: a thick pool gets hot enough to melt foam.
5. Weigh a scrap, sink it for 24 h, weigh again. Write it down.

**Hold point 10.** Foam volume 36.5 L, 35 at least. Every litre less takes 1 kg from the flooded reserve of 17 kg. Work it out from weight: about 0.82 kg for the 22.5 kg/m³ board on the parts list, 1.09 kg in `design.yaml`. Tops level with the sheer, 0 to 1 low. Photograph the inside with a ruler in the picture. You will want it.

## Step 12. Deck on

**4 people, 4 h.** Drawing H-04.

![Deck](img/09-deck.png)

1. Lay the deck dry. Pencil round frames, strips and foam from below. Hatch opening 1068 x 338.
2. Check **twist again** (hold point 5). The deck locks the shape for ever.
3. Stop and look inside. Is everything from steps 9, 10 and 11 done and signed?
4. The sixteen studs for the hatch catches: hold a real latch on H-04 and mark two holes for each catch, middle at x 340, 620, 900 and 1180, 200 from the centreline, both sides. Drill 3.1. Push M3 x 16 countersunk screws up from below, heads bedded in epoxy. The foam hides them later: scrape 3 mm off it there.
5. You have about 30 minutes from the first mix, so have two people mixing. Glue mix on strips, frame tops, bulkhead, transom and foam. A 6 mm bead, unbroken on the bulkhead.
6. Lower the deck from the transom forward. Weights in the middle, clamps or tape round the edge every 100.
7. Reach in through the hatch: smooth the squeeze-out into a fillet, as far as your arm goes.

**Hold point 11.** Twist within the limits of hold point 5. Edge glue squeezed out all round. Blow gently into a hose at the bow cable gland with the inspection hole taped: the bow must hold a little air. Soapy water shows leaks.

## Step 13. Tape and glass the outside

**4 people, 10 h over 2 days.** Four people turn the hull over: two lift, two receive. It weighs about 12 kg. About 1.6 L of epoxy in all.

1. Trim the deck flush. Round every outside edge to radius 5: glass does not go round a sharp corner. **Except** the aft 900 of the chines and the bottom edge of the transom: keep those crisp, radius 1 or less. Water must break away cleanly there.
2. Fill stitch holes and hollows. Sand to 80 grit. Vacuum. Wipe.
3. Tape the keel, chines and transom corners.
4. Bottom: 6 oz, one piece 550 wide and 2.4 m long, running 50 up each side past the chine. Wet it out from the keel to the edges. Scrape.
5. When it is sticky but no longer wet (about 6 to 10 h at 20 °C), brush on a thin coat to fill the weave. When that one is sticky, a second. You are done when you cannot feel the weave with a gloved finger.
6. Next day: right side up. Sides and deck: 4 oz. Lap 25 over the sheer.
7. Cut the edges with a sharp knife when the epoxy is like hard cheese: a knife goes through, a finger leaves no mark. That is about 5 to 8 h* after laying. Later you need a grinder.

![Outside glass](img/10-outside-glass.png)

**Common mistakes.** Sanding through the weave at the corners. Runs on the sides from too much resin. Glass lifting at the bow: hold it with peel ply.

**Hold point 12.** Coin test: no dull spot over 20 mm on the bottom. Straightedge on the aft 900: 1 or less, again. Weigh the hull with deck.

## Step 14. Coaming, hatch cover, leak test

**2 people, 8 h.** Drawing H-04.

![Hatch](img/11-hatch.png)

1. Coat the edge of the opening. Glue in the four 28 high coaming pieces, then the 12 x 12 ledge outside, tops level all round. Tape the inside corners.
2. Build the cover on this boat, so that it fits: lay strips of 3 mm card on the ledge in place of the seal. Put packing tape over ledge and coaming. Lay the cover on top so that its edge stands 22 outside the inner face of the coaming all round. Hold the skirt strips against its underside, 2 clear of the ledge, and tack them with hot glue. Lift it off when the glue is cold, turn it over, fillet the skirt all round inside. Glue the three stiffeners across at the lines of H-04.
3. Glass the cover on top. Two coats below.
4. Stick the seal to the ledge in one piece. Cut the single joint at 45°, at the aft edge.
5. Fit eight latches: body on the skirt of the cover, catch on the two studs in the deck. Adjust each so it presses the seal from 4.8 to about 3.

**Hold point 13.** A strip of paper shut under the seal: hard to pull out at every 100. Hose on the closed hatch for 5 minutes: inside dry. Then the reverse: tape the slots and all open holes from outside, **pour 20 L of water into the hull** on the cradles, tilt it each way, wait 10 minutes. No drip outside. Sponge it out and let it dry for a day.

## Step 15. Fair and paint

**3 people, 14 h over several days.** 18 to 25 °C, dry air.

1. Wash off the blush. Sand with 80, then 120, until the whole surface is dull. **Stop at once when you see glass fibres:** you are through the epoxy. Coat that place again. Fill hollows with fairing mix. Sand with a long board, not with your fingers.
2. The bottom matters most: smooth and flat, no gloss needed. The weave must be full.
   No strakes on the first build: go on, and skip step 15a.
3. Primer, 220 grit, two thin coats of topcoat with a foam roller. Wait as the can says.
4. Write the boat's name. **Mark the downflooding point**, the rule asks for it: a 50 mm line in a bright colour with the letters DF at the aft edge of the hatch opening. The push rod, cooling and bilge holes are lower but count as closed; GA-01 says why.
5. Leave bare: slots, bracket and tab faces.

## Step 15a. Later upgrade: spray strakes

**Skip this step on the first build.** The first trials run with the plain bottom. Strakes are the recommended first upgrade after the trials in step 25; decide with your own logs.

What to expect, from the flow study ([strakes](../../engineering/validation/cfd/STRAKES.md)): no useful saving in drag, but about 20 to 35 % more force that rights the boat at 5° of lean. Promising, not proven: sudden slides, leaning and sliding together, and waves were not studied, and the runs were short.

**Order:** log the turn trials (T-42) and the speed runs with the plain bottom. Fit the strakes. Weigh and balance again (step 23). Then drive **the same trials again, from 4 m/s up**, and compare the logs.

**2 people, 4 h, then a day, then 1 h.** Drawing H-05. About 60 g for both.

**On the painted boat.** First take out packs, payload and power case, take off the propeller, unbolt the mast, drain the cooling hose. Four people turn the boat over onto padded blocks under the deck edges: never on the mast foot, the hatch or the red button. Strut and rudder point up now: do not lift by them. Let the bottom dry. Tape off a strip 40 wide along each line. Sand paint **and** primer off inside it, down to bare epoxy, and stop before you see glass. Scuff the epoxy with P80 until it is dull all over: the strake holds only on bare, dull epoxy, never on paint. Cast the strake as below, then prime and paint the strip and feather its edge smooth. No step may be felt, above all not behind the aft end. (On a bare hull: do it in step 15, before the primer.)

A strake is a low strip under the bottom, one each side. It throws the water off sideways. It only works with a **sharp outer edge** and a square aft end. We cast it on the hull from epoxy with milled glass: the edge comes out sharp from the mould strip, and a chip is mended in the same way.

![Strakes from below](img/strakes_below.png)

You need: four mould strips laser-cut from 3 mm acrylic (`pep/drawings/dxf/H-05-strake-mould.dxf`, two a side); packing tape, wax, hot glue, masking tape, milled glass fibre, silica, a straight stick 100 long, a small spirit level, P80 and P120 paper on a hard block.

1. Level the hull upside down, across at x 1000 and x 1400.
2. Mark x 1020, 1200, 1400, 1600, 1700 and 1800 on both sides. At each mark measure distance C of H-05 from the chine along the bottom. Bend a batten through the marks and draw the line. This is the outer edge. Check with distance B from the keel.
3. Sand a band 15 wide on the keel side of the line with 80 grit until it is dull all over. Vacuum, wipe. Masking tape 1 outside the line and 14 inside it.
4. The mould strips are cut to the depth of the strake, so their top edge is the level you fill to. Cover the face towards the keel with packing tape and wax it. Stand the aft strip on the line, **upright**, on the chine side, curved edge on the hull, aft end at x 1020. Hold it with hot glue on its far side every 60. Then the forward strip, from x 1400. Check with calipers: 4.4 above the hull at x 1020, 5.3 at x 1400, 6.7 at x 1600. The last 30 before x 1800 has no strip: shape it by hand to nothing.
5. Close the aft end at x 1020 with a small square piece of taped strip.
6. Brush plain epoxy on the sanded band. Mix epoxy with milled glass, about equal volumes*, and silica until it is like peanut butter. About 45 g of mix a side.
7. Press it into the corner against the mould strip, no bubbles. Pull the straight stick along: one end on the mould strip, the other on the hull, the stick **level across the boat**. You are done when the top is flat and level and the strip of mix is 12 wide.
8. Do the other side at once, with the same batch of measurements.
9. Next day: pull off the mould strips. Wash. Fill holes, let them cure. Sand the flat face with the hard block. **Never run paper round the sharp edge.** Stroke towards the edge, not over it.
10. Two thin coats of plain epoxy, then primer and paint with the hull. Paint makes the edge round: last of all, draw the hard block along the flat face and along the upright face until the edge is sharp again, and seal it with one thin coat rubbed on with a finger in a glove.
11. Cut a notch 20 wide and 10 deep for each strake in the forward cradle and in every trailer pad between x 1020 and 1800. The boat must never stand on a strake.

**Never carry a strake further aft than x 1020.** The bottom behind it stays smooth and flat to the transom: no drips, no tape edge, no paint step.

**Check 15a.**

| Check | Pass |
|---|---|
| Left against right at every mark: place, width, depth | 1 or less apart |
| Aft ends | both at x 1020 ±2, square |
| Flat face, small level across it | level |
| Outer edge | sharp, radius under 0.5, no chip longer than 5 |
| Thumb pushed hard sideways every 100 | nothing moves or cracks |
| Weight of mix left on the boat, both sides | 80 g or less |

With strakes and the last glass additions the boat is planned at 41.85 kg, limit 42.0: weigh it (step 23) and check the balance again. After a beach landing feel the edges. A chip: sand it dull, mould strip on, fill, sharpen.

**Hold point 14: the finished hull on the scale.**

| Part | From the model, kg | Yours |
|---|---|---|
| Shell with transom, seams and paint | 6.08 | |
| Deck, doubler, sheer strips | 2.37 | |
| Coaming and ledge | 0.37 | |
| Hatch cover with stiffeners, seal and latches | 1.51 | |
| Frames and bulkhead | 0.57 | |
| Transom pad, webs, beds, bearers, servo shelf, strut knees and filler | 1.24 | |
| Fillets and tape inside | 0.46 | |
| Side foam | 1.10 | |
| Tow block, tube, strop and ring; inspection plate | 0.49 | |
| **Total** | **14.2** | |

**Up to 14.4 kg: go on. 14.4 to 15.8 kg: the boat will pass its 42.0 kg limit unless you save weight elsewhere. Over 15.8 kg: stop.** Find it, then work out the new balance with step 23 before you fix any position. The whole boat is planned at 41.8 kg with a limit of 42.0: only 0.2 kg to spare.

---

# Part 2. The machinery

Before you start: every metal part measured against its M sheet and signed. Do not trust a part because it came from a shop.

## Step 16. Strut, hull tube, seal

**3 people, 6 h.** Drawings M-01, M-02, M-03.

1. Find the slots from inside with a torch. Drill a small hole in each, then open them with a knife and a file to the old edge. Coat the raw edges with epoxy, twice. **Bare ply here is under water for the life of the boat.**
2. **Wax the tangs, three coats.** Strut up through the slots, bar through strut, tube, housing and block, as in step 9.
3. Bolt the tangs to the knees: four M5 x 30 A4, washers on the wood, nyloc nuts. From the hatch: arm through frame A.
4. Check the angle and the centreline again. Tape the slots from outside so nothing runs out. Then fill the slots round the tangs **solid** with thickened epoxy, and round the tube, inside and out. The strut needs this filling for its strength. One layer of tape round the tube inside.
   **Wide keel fillet, x 410 to 570**, between the payload bearers: fill the bottom of the V with fillet mix until it is **30 wide**, on both sides of the tube where the tube lies there. Smooth it flat with a wide stick, so water still runs over it. It carries the payload when the bow drops off a wave.
5. Turn the bar while it sets.
6. Press in the bushes when the epoxy is hard: press them with a long bolt, a nut and two washers, never with a hammer. **One** in the strut, at the aft end with its flange aft, and one in each end of the hull tube. A second bush in the strut makes the shaft shake at race speed. Push the seal into the housing, lip facing **aft**, grease behind it.

**Common mistakes.** Seal in backwards: it leaks at once. Epoxy in the strut bore: plug it with wax.

**Hold point 15.**

| Check | Pass |
|---|---|
| Bar through all bushes | drops through under its own weight, nose down |
| Bar angle | 10.0 ±0.3° |
| Keel fillet between the payload bearers | 30 wide from x 410 to 570, water runs over it |
| Side pull on the barrel, 80 N | moves under 0.3*, no noise |
| Pull the barrel aft, 520 N (twice full thrust), one minute | nothing cracks, comes back |
| Water poured in until it stands 30 deep at x 40, then the same at x 450 | dry outside after 10 minutes |

## Step 17. Shaft and thrust block

**2 people, 4 h.** Drawings M-01, M-03, M-05. **The rudder must be off.** The shaft goes in from aft and there is no other way.

![Thrust line](img/13-thrust.png)

1. Check that the shaft is straight: lay it on two V-blocks near its ends, put the tip of the dial gauge on top, turn the shaft slowly once. The needle may move 0.1 from lowest to highest. Do this at five places along it.
2. Grease the seal lip. Tape over the thread so it does not cut the seal. Push the shaft in from aft.
3. Inside, slide on in this order: **aft collar, short spacer (4), cover, block with bearings, long spacer (21.7), forward collar, coupling hub.** The spacers touch only the inner rings and bring both collars out to where a hex key reaches them. The forward collar sits 2 in front of the web.
4. Bolt the block to the web: four M5, nyloc nuts, crosswise, 5 Nm*.
5. Push the shaft forward until the aft collar is tight on its spacer. Lock it: the set screw must stand on the ground flat, you feel it seat. Set the forward collar with a 0.15 feeler between it and the long spacer. Lock. Thread locker on both.

The push of the propeller goes: pin, shaft, aft collar, short spacer, bearings, block, web, hull. If the aft collar slips, the shaft pushes into the motor.

**Hold point 16.**

| Check | Pass |
|---|---|
| Shaft run-out, before fitting | 0.1 total |
| End play | 0.1 to 0.2 |
| Turning by hand | no tight spot |
| Pull forward, 520 N (twice full thrust), one minute | block and collar move under 0.3, and come back |

## Step 18. Motor, plate, cooling

**3 people, 8 h.** Drawings M-04, M-07. **Measure the motor before the plate is drilled.** Bolt circle, thread, screw depth and shaft length are not published.

![Motor](img/14-motor.png)

1. Blow through the bent copper tube under water: no bubbles at 1 bar. Bond it into the groove with thermally conductive epoxy.
2. Bolt the motor to the plate on the bench. Screws go 6 to 8 deep. **Turn the motor by hand after each screw.** A screw that is too long cuts the winding.
3. Coupling hub on the motor shaft, set screw on the flat.
4. Lower the motor in. Bolt the angles to the beds, loose: two M6 a side, at z 49 and 70, through the high part of the bed. Spider out.
5. Line it up: fix the dial gauge to the shaft hub with its tip on the motor hub, turn the shaft one full turn and read the needle every quarter. The picture below shows it. Move the motor, never the shaft. Shim between angle and bed for sideways, slots for along, holes for height.
6. Tighten the bed bolts a little at a time, in a cross. Check again. Spider in, 1 mm gap.

![Coupling check](img/d3-coupling-check.png)

Then the water:

![Cooling](img/17-cooling.png)

7. Scoop at x 130, y -92. Outlet in the transom, port, at y 130, z 262. Tube 1/4 in copper, hose 6 mm. Hose: scoop, motor plate, controller plate, outlet. Two clamps at the scoop end.
8. The hose rises above the waterline before it reaches the motor. On the way to the outlet it makes a **high loop** just under the deck, near the centreline (x 200, y 16, z 292). Make a 3 mm vent hole in the top of the loop. Without loop and hole the lake can siphon into the boat. No joints above the batteries or the controller.
   Then drill the scoop hole and the outlet hole, seal their edges, and bed both tubes in sealant.
9. Fit the 80 mm fan on the aft face of frame B at z 145, blowing aft on the motor.
10. Bilge pump on the keel at x 300. Its hose goes up to its own high loop (x 200, y -34, z 280, 3 mm vent hole on top), then down to the skin fitting in the **starboard** side at x 300, z 264.

**Common mistakes.** Aligning before the bolts are tight. Trusting the coupling to forgive it: it eats spiders and shakes the hull.

**Hold point 17.**

| Check | Pass |
|---|---|
| Dial gauge on the motor hub, one full turn | 0.4 total reading |
| Gap between the hubs, four places | equal within 0.25 |
| Motor and shaft turned together by hand | smooth, no knock |
| Motor plate and angles to the battery packs | 20 or more |
| Garden hose at the scoop | water out aft within 5 s, no drop inside |
| Plate, angles, tube | 0.22 kg |

## Step 19. Rudder and trim tabs

**2 people, 6 h.** Drawings M-08, M-09, M-10, F-04.

![Rudder](img/16-rudder.png)

1. Glue the stock into the blade, one M4 cross screw 19 below the top of the blade. **Not a second one above it:** the hole would take most of the stock where it bends hardest. Blade in line with the flat for the tiller.
2. The bracket holes were drilled and sealed in step 3. Clean out paint with a 6.5 drill turned by hand.
3. Bracket on: sealant on every shank, four **M6 x 30** with 1 mm nylon washers into the backing plate, crosswise, 6 Nm. Anti-seize on the threads. **Not longer:** a 35 hits the strut web and never gets tight.
4. Push the stock up through both bushes with the 24 mm spacer between blade and lower lug. Tiller on its flat.
5. Push rod hole 14 mm at y 37.5 (port), z 262, sealed (see "Six jobs"). Bellows clamped at both ends. **This hole must stay above z 191**, or it breaks the 76 mm of rule 12 if the bellows tears.
6. Servo on its shelf at x 70, y 12, shaft up. Reach it through frame A. Horn 25, tiller 37.5: the servo turns 1.5 times as far as the rudder and has 1.5 times the torque there. The linkage gives 30° for 500 µs. The autopilot uses only 20° of it (1167 to 1833 µs) up to 7 m/s, and less above: 17.5° at 8 m/s, 14° at 10 m/s. **More can capsize the boat. Never widen `SERVO1_MIN` or `SERVO1_MAX`.**
7. Trim tabs with the **2° shims, thick edge UP**. They are right for the boat **with payload**; without it, never faster than 6 m/s. **No other shim, also not 3°,** until a trim log from the water and a new calculation allow it: with 3° the bow can dig in when waves come from behind. Front edge of the tab level with the hull or 0.5 above, never below. Check with a straightedge: the aft edge must be 0.7 lower than the front edge. If it is higher, the shim is upside down.

![Stern from below](img/22-stern.png)

**Hold point 18.**

| Check | Pass |
|---|---|
| Side play at the bottom of the blade | 1 or less |
| Rudder travel, servo tester at 1000 and 2000 µs, autopilot unplugged | 30 ±2° each way, nothing touches. Trim the linkage, not the numbers |
| Rudder travel by the autopilot: on, disarmed, MANUAL, full stick each way. **Do this line at the first power-up in step 22, item 5,** and sign it then | 1833 and 1167 µs, 20 ±1.5° each way |
| Right stick | trailing edge goes to starboard |
| Side pull at mid blade, 980 N, both ways (T-16) | springs back within 0.5 |
| Rudder, bracket, servo, shelf, linkage | 1.01 kg |

## Step 20. Propeller, pin and cone

**2 people, 4 h, on the bench.** Drawing M-06.

![Propeller](img/15-propeller.png)

1. Check the hand. Look from aft: it turns **clockwise** to go forward. The front edge of the top blade is on the starboard side. Use `M-06-propeller.step`. Files made before 23 December are the mirror image: delete them.
2. Balance on a level rod: it stops anywhere. The heavy blade stops at the bottom. Sand its aft face near the tip, five strokes, try again.
3. Break three brass pins: shaft in a vice with soft jaws, propeller on, torque wrench on the hub with a strap or the tail cone's bar. Turn slowly until it snaps. Write down each number.
4. Dye check the blade roots: spray the red dye, wait 10 minutes, wipe it clean, spray the white developer. A red line is a crack: throw the propeller away.
5. Practise: loose sleeve (8.6 long) on the shaft, pin in the shaft, hub over it, cone, 1/16 in split pin (its hole is 1.8). Then **take the propeller off again.** It goes on at the water.

**Hold point 19.**

| Check | Pass |
|---|---|
| Out of balance | 5 g mm or less |
| Pins break (T-16) | 13.8 to 15 Nm, three of three. Over 15: turn the pins to 2.9 mm |
| Gap from blades to strut barrel, shaft pushed forward | 4 or more |
| Tip to hull | 14 or more |
| Propeller | 90 g ±5 |

## Step 20a. Trays, controller plate, straps

**2 people, 4 h.** Drawings T-01, T-02. Do this after the shaft seal has passed its leak test: the payload trays cover it.

1. **Payload trays.** Lay them on their bearers, four M4 x 12 countersunk screws each into the inserts. No glue, no thread locker: they come off to reach the seal at x 580.
2. **Battery tray.** The same, four screws, starboard. Put the foam spacer between the two packs when they go in.
3. **Controller plate.** Bond the straight copper tube into the groove of the plate with thermally conductive epoxy. Next day blow it through, push the hoses on, one clamp on each end. Run water through it for 5 minutes and look for drops **before** the controller goes on. Screw the plate to its bearers, port. The controller goes on in step 22, after its settings: thin film of thermal paste, its own screws. Then ohms from the metal plate to each of its two battery leads: over 1 Mohm*. Less: stop and ask.
4. **Straps.** Five loops of 25 mm cam-buckle strap, rated break 900 N or more, hooks cut off, lengths on T-01. Thread each one down through the slot of the front bearer, under, up through the slot of the aft bearer, and over the item. Buckle on top. Pull by hand until the item does not move when you shake it. Melt the cut ends. At the packs: buckle away from the leads, tape over the metal.
5. **Payload blocks.** Two bars 1-1/2 x 4 x 9 in. Weigh, stamp the weight, paint, screw on the webbing handle. The strap goes over the handle.
6. Practise: both blocks out in under 30 s.

**Check 20a.**

| Check | Pass |
|---|---|
| Each block on a checked scale | 6.85 to 7.05 kg, stamped |
| Pull up on each strap, 25 kg on a spring scale | nothing moves, buckle holds |
| Trays off and on again | with one screwdriver, 10 minutes |

---

# Part 3. The electrics

Everything comes from `pep/electrical`: [schematic](../electrical/out/schematic.pdf), `harness.csv` (every wire), `pinouts.csv`, [packaging](../electrical/out/packaging.pdf). Read [the electrical guide](../../shared/electrical/README.md) first.

## Step 21. Kill board and isolator board on the bench, first

**2 people, 20 h.** One of them must have soldered and used a multimeter before. These boards can stop the boat. They get built and tested before anything else electrical, on a table.

**Contactor** means the big switch that connects the 50 V packs to the motor controller. **Open** means off: no power to the motor. **Closed** means on.

![Bench](img/d4-kill-board-bench.png)

1. Build the kill board from its [layout](../../shared/electrical/out/kill_board_layout.pdf) and [schematic](../../shared/electrical/out/kill_board_schematic.pdf). 100 x 160 perfboard, 67 parts. **PEP version: R3 is 47 kohm and R5 is a wire link.** Write PEP on the board. One person solders, the other reads and ticks.
   Then the small [isolator board](../electrical/out/isolator_schematic.pdf), 70 x 50. Keep the 6 mm strip without copper under the row of optocouplers: it separates the 50 V side from the 12 V side.
2. Meter check with no power. Ohms: 12 V input to ground, and across the coil output, not below 50 ohm*. A beep means a short: find it before you go on. Isolator board: over 1 Mohm between its two sides.
3. **The small converter on the kill board first:** radio board out of its sockets, 12 V on, limit 0.1 A, turn the converter to **5.0 V**, 12 V off. Only then fit the radio board. Any other voltage can destroy it. **Antenna on every radio board before it gets power.**
   Build and test the handheld now: [electrical guide](../../shared/electrical/README.md#the-stop-handheld), section "The stop handheld". 2 people, 4 h.
   Flash and pair the radio boards (`firmware/README.md`). Label them. Never plug USB in while the kill board has 12 V.
4. **Part A, 12 V only** (the picture). Bench supply 12 V, **limit 1 A**: set both with nothing connected, then switch it off, connect, switch it on. Kill board, contactor coil, red button, reset button, lamps. No packs, no controller. A meter on beep across the contactor's two big contacts.
   Pass: red lamp on, no click, no beep. Handheld on with STOP pulled out: it shows `PRESS RESET`. Hold reset for 1 s: the red lamp blinks and it shows `WAIT PILOT`. **The contactor stays open. That is right:** on this boat it closes only when the autopilot gives permission **and** there is more than about 34 V on the 50 V side. Do not bridge anything to make it close.
5. **Part B, the whole stop chain on the table.** Lay out the parts of the case on the table with every wire of `harness.csv` **except** P1 to P3, P5, P7 to P10, G12 to G14, H14 and H15: the kill board, the isolator board, the main disconnect, the autopilot with its supervisor script loaded and running (`software/`), the 8.4 V servo supply, and the battery monitor. No motor and no motor controller.
   - 12 V side: bench supply 1, **13.2 V**, limit 2 A*. Below 12.8 V the autopilot refuses to arm. Read back that `BATT2_ARM_VOLT` is 12.8. If the setting is missing, load `pep.param` a second time after a reboot.
   - 50 V side: bench supply 2, **49 V, limit 1 A**: plus on the input of the main disconnect, minus on shunt terminal B. Order on: 12 V, then 50 V. Order off: STOP, 50 V, then 12 V. Never over 50.4. The autopilot refuses to arm below 48 V. No supply that goes so high? Two equal isolated ones in series, set by somebody who has done it.
   - **The two supplies must not be joined:** no wire between their minus sides, and neither minus joined to the earth socket. Check with the meter: over 1 Mohm.
   - **One earthed thing at a time.** Laptop, debugger, oscilloscope and some bench supplies tie their minus to earth. Never one on the 12 V side and another on the 50 V side. Oscilloscope clip only on the 50 V minus.
   - The autopilot also needs a satellite fix before it arms: put the GNSS module outside or at an open window, and wait.
   - Meter on dc volts across the outgoing side of the contactor. 0 V means open, 48 V or more means closed. Cover every bare 50 V lug with tape before you switch on. One hand in your pocket while you measure.
6. Arm it, in this order. You will do it hundreds of times:
   1. Handheld on, STOP pulled out: `PRESS RESET`.
   2. Red button pulled out.
   3. Say "clear". Everybody answers. Hold reset until the red lamp starts to blink (about 1 s; the buzzer sounds as long as you hold). Let go and **step back from the boat**.
   4. `WAIT PILOT`. Radio control on, throttle centred, mode MANUAL. Arm. After every stop the autopilot disarms itself: switch down, reset, switch up. It also disarms if the contactor has not closed 5 s after arming.
   5. After about 1.5 s the contactor closes with a clack. Lamp amber.
   If it does not close, read the handheld; its bottom line names the last stop. Do not plug in USB for this.

   | Handheld shows | Look at |
   |---|---|
   | `PRECHARGE` | under 34 V behind the precharge resistor: supply 2, fuse F2 |
   | `WAIT PILOT` stays | autopilot not armed, 50 V side off, or servo supply off |
   | `AUTOPILOT` | the permission was lost |
   | `WELDED` | voltage still there 10 s after a stop. Stop testing, find out why |

   **Away from the race course the autopilot always refuses to arm** ("Vehicle breaching Polygon fence"). Leave `FENCE_ENABLE` at 1. Once a day, before the first arming, with a satellite fix, run in `software/`: `python -m pep.checklist <port> --here`. It writes a practice course and fence around the boat, and then it arms. On the bench that course lies across houses and streets: MANUAL and HOLD only, never GUIDED (the race mode) or AUTO. Never switch the fence off.
   **Before the boat races, the real course must go back in:** `python -m pep.checklist <port> --upload`. Until then the normal checklist says NO GO.
7. Do every line of hold point 20.
8. Only then: silicone coating, both sides, three coats, connectors masked. Dry a day. **Do the tests again.**

**Common mistakes.** Coating before testing. Contactor wired backwards: it is polarised, battery on A1. Trying to make the contactor close with 12 V alone. Joining the two minus sides to "make it work": that defeats the isolation the judges will check.

**Hold point 20.** All pass, twice: bare and coated.

**See it switch ON before you believe that it switches off.** Every line except the salt spray starts with the contactor closed: clack, amber lamp, 48 V or more on the outgoing side. A dead board passes every stop test.

| Check | Test | Pass |
|---|---|---|
| Power on, everything released, 20 times | T-05 | contactor never clicks, not even for an instant. After the 20 times arm once: it must close. Otherwise the 20 count for nothing |
| STOP on the handheld, 20 times. On the table: film the handheld and a **test LED on the outgoing side of the contactor** (LED with 10 kohm 1/2 W in series) in one picture at 240 frames a second and count: 72 frames are 0.3 s. Not the panel lamp: it shows the command, and goes red with a welded contactor too. In the boat the LED stays lit from the controller, so there listen for the clack | T-02 | under 0.3 s each |
| Red button, 20 times | T-02 | under 0.3 s each. Pull it out: nothing restarts |
| Handheld battery out, 20 times, with its slide switch: the tiny plug does not survive 20 pulls | T-03 | 0.7 to 1.0 s each |
| Button TEST A on the board alone. Arm again. TEST B alone. **Press with a plastic or wooden stick, one hand only:** bare terminals with 50 V are on the same board | T-05 | each one drops the contactor. If not, that transistor is dead: change it |
| Throttle output: meter on dc volts, J6 terminal 1 against 5. Armed, throttle at zero | - | 0.3 to 0.5 V. Red button in: 0 V. Arm again, STOP: 0 V |
| Disarm by radio control, then arm again **without touching reset**, 5 times | T-06 | drops at once, **stays open** after the second arming. After 5 s the autopilot disarms itself with "no main power" |
| Autopilot halted, 5 times: in the debugger, and once by pulling its fuse F4 | T-06 | contactor drops within 1.0 s. **It stays open when the autopilot comes back**, until a person holds reset |
| Arm in MANUAL, switch to HOLD, wait 10 s: the contactor **stays closed**. Then unplug the GNSS. 10 times. Never use GUIDED or AUTO here: they can run the motor | T-06 | drops within 1.5 s, stays open when the GNSS is back. If it drops **before** you unplug, read the message: `geofence` means the practice course is not loaded or the boat was moved. Run `--here` again |
| Armed: 50 V supply off. Then armed again: servo fuse F5 out | - | you **hear** it drop, lamp red. Supply or fuse back: 0 V on the outgoing side, stays open |
| Coated board only: spray with salt water, 35 g of salt in 1 L*, 12 V on, the 50 V supply unplugged, everything released, 10 minutes | T-10 | No click. Volts across TEST A, then across TEST B: under 0.5 V each. Hold reset: lamp blinks. STOP: lamp steady red. Rinse, dry, 50 V supply back on: it closes once and STOP opens it |

**Any line fails: stop here.** No packs are connected to this boat until all lines pass.

## Step 22. Case and wiring in the boat

**The 12 V side has its own battery** (0.70 kg, inside the case at the front wall, strapped) and shares no wire with the 50 V packs, as the organisers require. It has its own switch on deck, next to the main disconnect. Never join the two minus sides, not even for a test.

**3 people, 14 h.** Packs in another room until the line in this step that asks for them.

Do the deck parts (item 8) first, while the case is out: you reach them from below through the hatch.

![Wiring](img/18-wiring.png)

1. Fit out the Apache case on the bench from the packaging drawing: power zone aft, aluminium wall, autopilot zone forward. Glands in the sides, not in the lid. Stick a pad of closed-cell foam, 5 thick*, on the floor of the case where the 12 V battery stands: the thin floor alone has not been checked for hard waves. The battery goes in last, on the foam, strapped, both plugs taped. It stays unplugged until First power-up, line 9.
2. Cut and crimp each wire from `harness.csv`. Label both ends with its ID. Pull each crimp hard: on 8 AWG it must hold 200 N (20 kg)*. No bare strand may show outside the lug.
   **There are two minus sides and both are black.** Yellow tape on both ends of P6, P7, C5, C7, C12, G13, N25, N26: 50 V side. A yellow one never goes to the 12 V minus bar. Five lugs meet on the outgoing stud of the contactor: the 8 AWG lug first, flat on the copper, small ones on top.
3. Main wire 8 AWG. **Twist the plus and minus to the deck switch together** all the way. 30 mm apart they turn the compass several degrees.
4. **Pack plugs.** The packs come with XT60 plugs, the harness has XT90 and XT90-S. Change them outside, pack in its bag, one person helping. **One lead at a time.** The harness list says which plug goes where: the upper pack gets XT90, the lower pack XT90-S. The pack gets the half whose contacts sit in **holes**: no live metal to touch. Cap on it at once. Do it at storage charge.
   1. Cut the red lead only. Tape over the bare end of the pack side at once.
   2. Slide on heat shrink, solder it to the plus of the new plug, shrink. Check that no metal shows.
   3. Only now cut the black lead. Same again on the minus.
   4. Meter on the plug: **21 to 25.2 V**, and the plus where the mark is. Below 19.8 V: do not use or charge that pack, ask. A minus sign on the meter means it is wrong.

   Never cut both leads at once: the cutters short the pack. Never leave both ends bare. If nobody in the team has done this before, let a shop do it.
5. Fuse F1 sits in the link between the packs, 0.10 m from the lower pack. **Two shorts no fuse can see:** P1 to P6 at the lower pack, P2 to P3 at the upper pack (both red). Double sleeve P1. Give P2, P3 and P6 a sleeve of their own.
6. The throttle signal reaches the motor controller **only through the isolator board**. No resistor and no other wire between the controller's signal ground and the 12 V side. (The 10 ohm resistor in the electrical guide is for the other boat.)
7. Case on its bearers, two straps. Controller on its cooled plate at x 768, port.
8. Red button, disconnect and 12 V switch on the deck at x 1450. Reset button, three lamps and buzzer in one row at x 1530 (H-04). Holes sealed as in "Six jobs", rubber seal or sealant under each part.
9. Mast (M-12), antenna, status light: use the cables from step 10. Antenna above the deck, away from metal.
10. Bilge pump. Try it **before** you splice it, its two wires straight on a bench supply, 12 V, 5 A, a few seconds: it must blow air out of the starboard side, not suck. Then splice: solder and glue-lined heat shrink.
11. The rudder servo has its own 8.4 V, 10 A supply. **Set it to 8.4 V with a meter before you connect the servo.**

**Controller settings.** Do this on the bench before the controller goes in: 49 V from the bench supply, 1 A limit, motor not connected, laptop on the controller's USB. **Never have the laptop plugged into the controller and the autopilot at the same time:** the USB cables join the two sides. Set each value, write it to the controller, read it back, photograph. Afterwards switch the supply off and wait until the controller's plug reads under 5 V: there is no bleed resistor on the bench. Read them back before every event. **Read all values back after every motor detection too:** the wizards can write their own limits, battery regeneration included. Then mount the controller as in step 20a.

| Setting | Value |
|---|---|
| Speed limit | 4,380 rpm (30,700 electrical) |
| Battery regeneration | 0 A |
| Motor brake current, timeout brake | 0 A |
| Battery limit | 80 A |
| Motor limit | 85 A |
| PPM timeout | 250 ms |
| Throttle ramp | 1.5 s |
| Motor temperature | reduce from 85 °C, cut at 100 °C |

Braking left on pushes the wires to 77 V when the contactor opens. That destroys the controller and breaks the 55.5 V rule.

![Inside](img/19-loaded.png)

**First power-up.** Propeller off. Packs still in the other room. One person does, one reads aloud, one stands at the switches. After each line stop and look, smell and listen for a minute.

1. Every wire checked against `harness.csv` by two people: one reads the ID, the other finds both ends.
2. **The two sides do not touch.** Nothing plugged in, disconnect ON, 12 V switch ON. Ohms, highest range, between the boat-side contacts of the main battery plugs and of the 12 V battery plug: black to black, red to red, red to black both ways. All over 1 Mohm.
3. Both switches OFF, red button pushed in, servo plug pulled out, motor leads off.
4. **12 V side.** Bench supply 1, 13.2 V, limit 1 A, on the 12 V battery plug. Check the polarity at the plug with the meter twice. 12 V switch ON. Red lamp on, no click. Current about 0.3 to 0.6 A. The supply jumps to its limit: switch off at once, there is a short.
5. Servo supply: 8.2 to 8.5 V. 12 V switch OFF, bench limit up to 5 A*, plug the servo in, fingers away from the rudder arm, switch ON.
   Radio control on, mode MANUAL, disarmed. Full stick both ways: the rudder stops at **20°, not 30°**. Now sign the second travel line of hold point 18. If it goes further, or the message "rudder limit too wide" appears: load `pep.param` again. **On a new autopilot load `pep.param` twice, with a reboot between:** some settings exist only after the scripts are on the card and it has started once with them.
6. **50 V side.** Bench supply 2, 49 V, limit 1 A, plus on the lead that goes to the upper pack's plus, minus on the lead that goes to the lower pack's minus. Check the polarity with the meter twice. Disconnect ON. Red button still in: 0 V at the controller.
7. Red button out. Arm as in step 21, boat outside or the mast under open sky. The controller gets its voltage. Push the red button: the voltage falls, under 12 V after 10 s.
8. Switch everything off, unplug **both** bench supplies and put them away. Wait 30 s. Meter at the controller: under 5 V. Only then connect the motor leads.
9. **Now the packs.** Disconnect OFF, 12 V switch OFF, red button in. Rings and watches off. Upper pack first, lower pack last. **The other way round, one contact of the open upper plug carries 25 V.** The lower plug also has the anti-spark contact. Then 12 V battery, 12 V switch ON, red button out, disconnect ON. **The contactor must not click.** If it does: red button in, disconnect OFF, lower pack out, back to step 21.
10. To end: STOP, disconnect OFF, lower pack out, upper pack out, 12 V switch OFF. Caps on all plugs. Wait 30 s, under 5 V at the controller, before a hand goes to the controller, the motor leads or the shaft.

**Stop at once** (red button, disconnect OFF, 12 V switch OFF) for: a click nobody asked for, a supply at its limit, smell, smoke, anything warm, a lamp that does not match the text. Do not try again before you know why.

**Whenever the motor turns on land, water must run on the bushes:** one hose on the strut bush, one into the aft end of the hull tube. The bushes are polymer. Dry, they melt in minutes. Mains supplies and laptop on a dry table away from the hose, on a GFCI outlet. Hatch closed.

**Hold point 21.**

| Check | Test | Pass |
|---|---|---|
| Every wire against `harness.csv` | T-01 | all right, signed |
| Voltage at the controller, red button in, a minute after switching on | T-01 | 0 V. Then armed: pack voltage at the same two points, otherwise the meter lead is off |
| 12 V rail and servo supply | T-01 | 12 V rail: at rest 12.8 V or more, below that the autopilot refuses to arm; 11.4 V* or more with the contactor closed. Servo 8.2 to 8.5 V* |
| Main side to 12 V side, all four pairs, both batteries unplugged, both switches ON | T-49 | over 1 Mohm each |
| Bus just before the contactor closes | T-09 | over 90 % of the pack |
| Full pack, every point | T-07 | 55.5 V or less |
| **Stop here. Repeat hold point 20 in the boat, without the salt spray. The motor does not turn before every line passes** | T-02 to T-06 | all lines, signed |
| Throttle cut and STOP, propeller off, water on the bushes | T-08 | never over 55.5 V |
| Motor resistance, measured by the controller's own motor detection, three times | T-19 | 18 mohm a phase or less (35 between two leads). Up to 23: cruise at 9 m/s. Over 23: send it back |
| Motor direction, slow, water on the bushes | - | the shaft turns clockwise seen from aft. Wrong way: packs out, under 5 V at the controller, then swap any two motor leads |
| Disconnect turned off from the dock side | - | under 5 s, no tools (rule 7) |

---

# Part 4. Ready for water

## Step 23. Weigh and balance

**3 people, 3 h.** Two scales, a 28 mm pipe, tape, everything on board, payload in, packs in, **disconnect off, propeller weight taped on.**

![Balance](img/21-balance.png)

1. Weigh each group before it goes in. Fill in the table.

| Group | Allowed, kg | Yours |
|---|---|---|
| Finished hull (hold point 14) | 14.2 | |
| Drive: motor, plate, coupling, shaft, tube, block, strut, propeller, cone, tabs, hoses | 3.65 | |
| Steering: rudder, bracket, servo, linkage | 0.95 | |
| Electrical: packs, controller, case with 12 V battery, mast, pump, fan, tray, three straps | 6.74 | |
| Safety: button, disconnect, 12 V switch, antenna, lamps, buzzer | 0.68 | |
| Wires, screws, sealant | 1.40 | |
| Payload 13.90, trays and two straps 0.26 | 14.16 | |
| **All up** | **41.8** | |

2. Lay the pipe across a flat floor, the boat on it, keel on the pipe. Roll the boat until it tips neither way. Mark the hull over the pipe. Measure from the transom to the mark, along the keel.
3. Sideways: stand the keel on two rods, at x 300 and x 1200*, so that the boat can tip. Hold it level with the phone across the deck, with a scale under the **starboard** chine. Offset to starboard in mm = scale reading in kg x 210 / total weight in kg. The planned 6.6 mm gives 1.3 kg on the scale; 11 mm gives 2.2 kg. Under 0.6 kg (3 mm), or if the boat wants to tip to port, it fails.
4. Sideways: move the packs or the power case. Fore and aft: move the payload. **3 mm of payload move the balance 1 mm.** Never add lead before you have tried that. Never use the trim tabs for it.
   **Payload forward:** shift = 3 x (715 - measured balance), both blocks the same. Measured 700 gives 45 mm. **45 is the most:** beyond it the screws no longer fit in the tray. Print two new trays for that shift: the four screw holes move aft in the tray by the shift, and the window in the floor moves 30 aft (T-01). The inserts in the bearers stay. Lengthen nothing: the straps pass through the same slots and move with the blocks. Ask the person who did the strength study before you run with a shift over 20*: the front bearer then carries more. Then weigh and balance again.

All limits below hold **with the payload in**. Without it the boat may not go faster than 6 m/s: see the box in step 25.

**Hold point 22** (T-20).

| Check | Pass |
|---|---|
| All up | 41.8 kg planned, **limit 42.0 kg**. Over 42.0: find the weight or tell the owner of `design.yaml`, the speed and balance figures change |
| Centre of gravity | **710 to 728 from the transom**, planned 721, aim for 715 to 726. Further aft the boat may porpoise. If it is behind 710: move the payload forward, see below. Under 700: do not run |
| Sideways | 3 to 11 to **starboard**, planned 6.6, aim for 6. Never less, never to port: the propeller torque already pushes that side down. The offset reduces the lean under power, does not remove it |
| Lean at the dock, at rest | 1 to 3.5° to starboard, planned about 2°. Under 1°: shift weight, do not run |

## Step 24. Float, flood and flip

**5 people, 5 h, in a pool.** Life jackets, a line on the bow and on the stern, nobody under the boat. Packs, controller and case **out**. In their place, strapped down, sandbags of the same weight: packs 1.9 kg, controller 0.4 kg, case 3.4 kg. Motor out too, or never let it get wet: 1.8 kg in its place.

1. **Float** (T-21). Measure from the water to the marked downflooding point, four places.
2. **Leak.** 30 minutes afloat. Dry the bilge with a sponge and weigh it.
3. **Heel** (T-25). Phone flat across the deck. Put a 5 kg bag on the centreline, read the angle. Move it 140 to one side, read again. Then the other side.
4. **Flood** (T-23). Hatch open. Fill it with buckets until no more goes in. Push it down by hand and let go. Wait 10 minutes.
5. **Flip** (T-24). On the lawn first: hatch shut, turn it over, shake it, hold for a minute, look inside. Then in the water for 5 minutes. **This boat does not right itself.** Practise turning it back with the line.

**Hold point 23.**

| Check | Pass |
|---|---|
| Water to the downflooding point | 76.2 or more. Calculated 216 |
| Water to the push rod, cooling and bilge holes | 76.2 or more. Calculated 139 to 144. They count as closed, this is the reserve if one fails |
| Leak in 30 minutes | 0.1 L* |
| Heel with 5 kg moved | under 10° |
| Flooded | floats upright, trim 10° or less, deck above water |
| Upside down, battery and payload dummies | nothing moves more than 5 |
| Water in after 5 minutes upside down | under 5 L |
| Payload out, dockside | under 30 s. **With the payload out: never faster than 6 m/s** (step 25) |

**Tap test of the motor mount, afloat.** The motor sits on a soft bottom, and the water under it changes how it shakes. So the test only counts in the water, at full weight.

1. Motor bolted in, packs out. Phone or accelerometer stuck to the motor, recording at 200 Hz or faster. Most phones stop at 100 Hz, which is not enough: check.
2. Tap the motor from above with a rubber mallet, then from the side. Five taps each.
3. Read the ringing frequency: the highest peak in the frequency plot of the recording (an FFT; most vibration apps draw it). One person who has done this before should look at it.

| Result | Meaning |
|---|---|
| Below 53 Hz or above 80 Hz, both ways | pass: 20 % clear of the 66 Hz shaft rate at 10 m/s. Calculated 28 to 45 Hz |
| 53 to 80 Hz | fail: do not cruise at that speed. The motor web of F-05 is already in |

On a dry stand the same motor rings near 62 Hz. **Do not run long near 3,700 to 4,000 rpm on the stand.**

## Step 25. Commissioning

One thing at a time, in this order. A failed line ends the day. Before every power-up one person holds the handheld and does nothing else. Use sheets 4 to 6 of [operations](../../docs/07-operations.md) every time.

> ### NO PAYLOAD: NEVER FASTER THAN 6 m/s
>
> **Every run above 6 m/s carries both payload blocks, or the same weight in the same place, strapped the same way** (two of 6.95 kg, x 475).
> Without them the trim tabs hold the bow too low: at 10 m/s it digs in when waves come from behind (6 of 6 simulated runs in 0.10 m chop).
> First runs without payload are fine up to 6 m/s. Then load it, check the straps, and only then go faster. The stop holder asks "payload in?" before every run.

**Before every run,** also after a pack change or a stop at the dock:

1. "Payload in?" Two blocks, strapped, straps pulled. If not: 6 m/s at most.
2. **Side balance.** Boat afloat, still water, nobody touching it, hatch shut. Lay the phone flat across the deck and read the lean. Turn the phone round, read again, take the middle.

   | Lean at rest | Meaning | Do |
   |---|---|---|
   | about 2° to starboard | as planned | go |
   | 1 to 3.5° to starboard | still good | go |
   | under 1° to starboard, upright, or any lean to port | 1 kg or more on the wrong side: every kilogram changes the lean by 1.2° | **do not run.** Find what moved, or water in the hull; shift the packs or the case |
   | over 3.5° to starboard | too much the other way | do not run, find it |

   Why it matters: in a 20 m race turn in 10 cm waves the simulated boat already leans 40° with 2 kg on the wrong side. At 45° the power cuts out.
3. Look at the waves and read the speed table below.

| No | What | Where | Propeller | Pass | Test |
|---|---|---|---|---|---|
| 1 | Hold points 1 to 23 and check 20a signed | shop | off | all | - |
| 2 | Stop tests in the boat | stand | off | hold point 20 | T-02 to T-06 |
| 3 | Motor slow, 300 to 1,000 rpm, 5 minutes, **water on the bushes**. Accelerometer on the motor plate from now on, second one on the thrust block | stand | off | no rub, bearings under 50 °C*. Shaking under 2 g at shaft rate | - |
| 4 | Shaft shake, slow sweep to 3,200 rpm. **In the water, never dry** | dock, afloat | off, then on | no peak within 20 % of race rpm | T-15 |
| 5 | Radio range | shore | off | trips beyond 805 m, twice the course length. 1 km is better | T-04 |
| 6 | Stop tests again, afloat, tied up | dock | **on** | under 0.3 s | T-02 |
| 7 | Pull on a scale, steps to full | dock | on | 108 N or more, under 80 A | T-31 |
| 8 | Six minutes at race current (48 A from the packs), tied up, cooling water running | dock | on | winding 100, controller 65, cells 55, lead 90 °C or less | T-12 |
| 9 | Look inside: water, loose bolts, spider | shore | off | dry. Paint marks lined up | - |
| 9a | At the course: `python -m pep.checklist <port> --upload`, boat afloat | lake | on | ends in **GO**. It compares every fence corner and checks that the fence is on. On a practice lake: `--here` instead, see below | - |
| 10 | By hand at 4 m/s, then 6. With or without payload | lake | on | steers straight, stops on STOP | T-41 |
| 10a | **Both payload blocks in, strapped, straps pulled.** From here on they stay in | shore | on | two people look, say it aloud | - |
| 11 | Circles, **to port first** | lake | on | radius 20 m or less at 6 m/s, at half, then three quarters of full stick, never full: the race turns are 20 m. Lean 25° or less. Write down the smallest circle | T-42 |
| 12 | **With payload only:** 8, 9, 9.5 m/s, one step per run. 10 only after T-19 and one full-distance run | lake | on | no growing bounce, under 85 °C | T-41, T-43, T-44 |
| 12a | Trim log: read the running trim from the autopilot log, smooth water, payload in, 2° tabs, 9.5 m/s | lake | on | write it down. At 10 m/s about 2.7° means the tabs are as strong as the formula says, about 2.1° as strong as the flow simulation says. Send it to the motion study before anybody changes a tab | - |
| 13 | Autopilot at the slow set, mode GUIDED. Both race sets run in GUIDED, not AUTO | lake | on | three finishes in a row | T-51 |

- **On a practice lake.** `--here` writes the full race course from where the boat stands, in the direction of its bow. Its fence is 532 m long and 90 m wide (lanes 40 m apart) and starts 65 m behind the boat. **The fence knows nothing about shores, docks or other boats.** Point the bow along the longest open water. After a rudder failure the boat can run straight on until it crosses the fence, and needs some more distance to stop, so the water must be larger than the fence:

| Run in GUIDED | Clear open water, at least |
|---|---|
| first slow runs, 3 to 4 m/s, chase boat beside it | 550 x 100 m |
| race speed | 730 x 290 m: 100 m beyond the fence on every side |

  Look at the course on the ground-station map before you arm: all of it on open water. Smaller lake: arm with `--here` at the dock, but drive in MANUAL only, never GUIDED or AUTO.
- A chase boat with the stop handheld is on the water for every run over 4 m/s.
- **The boat bounces and it grows:** throttle off gently. From then on run below the speed where it started. **No more trim tab.** Write down speed, wave height and direction, balance point and trim. The ladder stops there until somebody has worked out why.
- **Shaking of the motor plate reaches 2 g at shaft rate** (rpm divided by 60 is the frequency to look at): stop. Take the motor out and have its outer can balanced again.
- **The message "no roll damping" appears:** the autopilot slows to 6 m/s by itself in GUIDED, but **not when a person drives in MANUAL**. Pilot: slow to 6 m/s at once (5 with 15 cm waves from the bow quarter), no sharp turns, come in.
- **Full stick turns less as the speed rises.** That is the rudder limit, not a fault. In a full-stick turn at 5 to 7 m/s the boat leans 23 to 30° (simulated). **No full stick above 6 m/s.** If the boat leans too far above 7 m/s, the throttle shuts by itself for 1 to 4 s. In MANUAL it comes back, so slow to 6 m/s yourself. The third time in one run, and at 45° of lean, the main power opens.
- **When the stop holder presses STOP for a lean:** when it **grows, or does not come back within about 2 seconds.** Not at a fixed angle: simulated races in limit weather lean 33 to 41° and come back by themselves. A stopped boat lies across the waves without steering and rolls more. At 45° the main power opens by itself.
  **First trials at low speed in calm water (lines 10 and 11) are stricter:** any lean over 25° means STOP, and find out why before the next run.
- **Speed limit by waves.** Wave height is measured from trough to crest. Look before every run, and again during it. Between two rows use the lower speed.

### Never faster than, in m/s. With payload, roll damping on

| Waves | from ahead | from the side | from the bow quarter | from behind |
|---|---|---|---|---|
| up to 5 cm | 10 | 10 | 10 | 10 |
| up to 10 cm | 10 | **8** until the roll damping is proven on the water, then 10 | 7 | 10 |
| up to 15 cm | 8 | 8 | **5** | 8 |
| higher | come in, 6 at most | come in, 6 at most | come in, **5** at most | come in, 6 at most |

**Without roll damping, or without payload: 6 at most in any waves, and 5 in 15 cm from the bow quarter.** In GUIDED without damping the autopilot slows only to 6: in 15 cm from the bow quarter the pilot takes over and slows to 5, or the stop holder ends the run. "Bow quarter" means the waves come diagonally from the front, about halfway between ahead and the side. On a course with turns the boat meets the waves from every side: the lowest number of the row counts, unless the pilot slows down for that leg.

The numbers are the lower of the wave study and the strength study. They are simulated, not tried.

**Wind limit for racing** (mean wind, simulated): fast set up to **6 m/s**, slow set up to **8 m/s**. Above 8 the boat does not race. The worst wind comes from about 50° off the bow, not from the side ([table](../../software/pep/results/wind.md)). The wave table counts as well: the lower limit wins.

- **Race at 9.5 m/s** until the motor resistance and one full-distance run are measured. **Never above 10 m/s.** At 12 m/s the bottom has no margin and the shaft shakes.
- The propeller stops but the motor spins: the pin broke, as it should. Find out what it hit. Check the shaft run-out before the next pin.
- After every water day: rinse with fresh water, check the cone and pin, turn the shaft by hand, open the hatch and let it dry.

---

# Hold point sheet

Print it. Two signatures a line. Nobody signs their own work.

| No | Hold point | Step | Date | Built by | Checked by |
|---|---|---|---|---|---|
| 1 | Practice joint broken | 1 | | | |
| 2 | Panels | 2 | | | |
| 3 | Laminated parts | 3 | | | |
| 4 | Stitching | 4 | | | |
| 5 | Twist and flatness | 5 | | | |
| 6 | Inside glass | 7 | | | |
| 7 | Frames | 8 | | | |
| 8 | Shaft line webs | 9 | | | |
| 9 | Tow point, cables | 10 | | | |
| 10 | Foam | 11 | | | |
| 11 | Deck | 12 | | | |
| 12 | Outside glass | 13 | | | |
| 13 | Hatch and hull leak test | 14 | | | |
| 14 | Hull weight | 15 | | | |
| 15 | Strut and tube | 16 | | | |
| 16 | Shaft and thrust | 17 | | | |
| 17 | Motor alignment, water | 18 | | | |
| 18 | Rudder | 19 | | | |
| 19 | Propeller and pins | 20 | | | |
| 15a | Strakes, later upgrade | 15a | | | |
| 20a | Trays, straps, payload | 20a | | | |
| 20 | Kill board | 21 | | | |
| 21 | Wiring and first power | 22 | | | |
| 22 | Weight and balance | 23 | | | |
| 23 | Float, flood, flip | 24 | | | |

Pictures are made by `python -W ignore pep/docs/render.py`, drawings by `python -W ignore pep/drawings/make.py`.
