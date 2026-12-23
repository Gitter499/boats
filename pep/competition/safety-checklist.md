# Safety checklist: answers and evidence

> **DRAFT for the team to verify and rewrite.** ASNE sends the official form in March ("The rules above will be provided to teams in March as a checklist"). Copy the answers to that form then.
> Rule text is shortened. Read the [full rules](https://www.navalengineers.org/Portals/16/PEP/2027/Rules/PEP27_Rules_Autonomy.pdf).

**State today:** nothing is built. "Designed" means it exists on paper. "Open" means the answer is not good enough yet. **Tick only after a test or an inspection.**

| Rule | Asks | Our answer | Evidence to attach | State |
|---|---|---|---|---|
| 1 | Electric propulsion | One brushless motor, one battery | Photo, `pep/electrical/out/schematic.pdf` | designed |
| 2 | Seaworthy, one cohesive hull, no weak joints | One glued and glassed plywood hull, painted | Photos of the seams, T-30 pull test | designed |
| 3 | Coast Guard safety regulations. Uncrewed hulls need no registration | Uncrewed, no fuel. [TEAM: check what applies on the race water] | note from the team | open |
| 4 | No engine, generator, sail or manual drive | None | inspection | designed |
| 5 | No charging on site | One race takes 210 to 238 of 355 Wh (simulated). Packs charged before arrival. **No second pack is on the parts list** | Pack log, T-51 | open |
| 6 | Student may ride on a Navy craft with the kill switch | Stop holder named, life jacket, handheld tested to [MEASURE: range T-04] | Name, T-04 | open |
| 7 | One main disconnect for all drive current, reached in under 5 s without tools. Say where it is and how to use it | Red rotary switch on the foredeck, starboard or port as built [TEAM: confirm side]. **Turn to OFF.** All battery current passes it | Photo with arrow, stopwatch, voltage at the controller after OFF | designed |
| 8 | Battery stays put upside down | One 20 mm strap on each pack in a glued tray. Calculated factor over 3 at 3 g | T-24 video | designed |
| 9 | One fuse for all battery current, rated for the wiring | Class T, 80 A, between the two packs. 8 AWG wire | Photo, wiring sheet, T-12 | designed |
| 10 | 55.5 V or less, under 500 Ah | 50.4 V full, 8 Ah. **Controller braking and recharging must read 0**, otherwise the model shows 77 V when power is cut | T-07 with two meters, T-08 scope picture, settings screenshot | designed |
| FAQ | Second voltage system separate, with a way for judges to check | **12 V comes from the main pack through a converter and shares its negative** | [TEAM: answer from ASNE] | **open** |
| 11 | Students of one school or invited organisation | [TEAM: school, list] | roster | open |
| 12 | Lowest flooding point marked, 3 in above water when loaded | Hatch edge. Calculated 201 mm / 7.9 in. **A pushrod hole low in the transom would break this** (issue A12) | T-21 photo with ruler, mark on the hull | designed |
| 13 | Tow point on the centreline, 2 in loop, takes 0.5 in line | U-bolt at the bow. **Use 3/8 in: the 5/16 in one on the parts list fails our 3 g check** | T-30 photo with line through | **open** |
| 14 | Team lead and captain are team members and attend the safety meeting | [TEAM: names] | | open |
| 15 | Propeller off on land. Two cones when powered | Fitted last, at the ramp. Cones in the kit. Call to neighbours | `docs/07-operations.md`, sheets 4 and 5 | designed |
| 16 | Floats when completely full of water | 41 litres of foam along both sides. Calculated 1.68 times its weight, nearly level | T-23 video, foam receipt | designed |
| 17 | 30 lb payload, removable, can be weighed, secured, no piece under 15 lb | Two 15 lb blocks in strapped trays. [MEASURE: each block weighed] | Scale photo, T-53 | designed |
| 18 | **Show how the kill switch engages when navigation is missing or corrupted** | A script withdraws permission and the main contactor opens. Simulated 1.2 to 1.3 s for lost GNSS. RC switch 7 denies GNSS for the judges | T-06 log and video, demonstration below | designed |
| 19 | Returning teams: three innovations | New team, does not apply | | n/a |
| Kits | No pre-assembled drive | Motor, controller, coupling, shaft, propeller from separate sources, joined by us | Source table and receipts, `white-paper.md` 3.1 | designed |
| Launch | In the water, controls on, ballast checked, off the dock in 5 min | Sequence on sheet 5 | T-53, three timed runs | open |

## Rule 18 demonstration for the judges (2 minutes)

Boat on the stand, **propeller off**, two cones out.

1. "This is AUTO. The green lamp means the boat steers itself." Arm. Contactor closes with a click.
2. "Now it loses GNSS." Move RC switch 7. Contactor opens in [MEASURE: T-06] s. Lamp red. The ground station shows the reason.
3. "It does not start again by itself." Move switch 7 back. Nothing happens.
4. Repeat, this time pull the GNSS plug.
5. "Now the data is wrong, not missing." Play the position jump or turn the compass by hand [TEAM: test which one is reliable on land].
6. Handheld STOP. Then the handheld with its battery out.
7. Red button. Then the disconnect.

Say the limit too: "A very slow drift takes about 18 seconds to catch in simulation. That is why a person holds the stop handheld."

## How to switch Monongahela off (for the judges' sheet and a label on the deck)

> **1. Press the red button.** Foredeck, centre. Motor off.
> **2. Turn the disconnect to OFF.** Foredeck, beside the button. Battery off.
> Or press STOP on the handheld from up to [MEASURE: T-04] m.

The button and disconnect sit at x 1450 mm from the stern, the disconnect 130 mm off centre (`pep/design.yaml`).

## Things to bring (rules, page 7)

- [ ] Closed shoes for each person who may enter the water
- [ ] Clothes for wading that are fit to meet visiting school groups
- [ ] ASNE gives life jackets, first aid, cones, fire blankets, a container for unsafe batteries. We bring our own cones and first aid as well
- [ ] No drone without permission
- [ ] Signed rules acknowledgement and photo release [TEAM]
