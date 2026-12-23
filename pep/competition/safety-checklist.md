# Safety checklist: answers and evidence

**Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.

> **DRAFT for the team to verify and rewrite.** ASNE sends the official form in March ("The rules above will be provided to teams in March as a checklist"). Copy the answers to that form then.
> Rule text is shortened. Read the [full rules](https://www.navalengineers.org/Portals/16/PEP/2027/Rules/PEP27_Rules_Autonomy.pdf).

**State today:** nothing is built. "Designed" means it exists on paper. "Open" means the answer is not good enough yet. **Tick only after a test or an inspection.**

| Rule | Asks | Our answer | Evidence to attach | State |
|---|---|---|---|---|
| 1 | Electric propulsion | One brushless motor, one battery | Photo, `pep/electrical/out/schematic.pdf` | designed |
| 2 | Seaworthy, one cohesive hull, no weak joints | One glued and glassed plywood hull, painted | Photos of the seams, T-30 pull test | designed |
| 3 | Coast Guard safety regulations. Uncrewed hulls need no registration | Uncrewed, no fuel. [TEAM: check what applies on the race water] | note from the team | open |
| 4 | No engine, generator, sail or manual drive | None | inspection | designed |
| 5 | No charging on site | One race takes about 250 of 355 Wh (drive study). Packs charged before arrival. A second pack set is on the parts list | Pack log, T-51 | open |
| 6 | Student may ride on a Navy craft with the kill switch | Stop holder named, life jacket, handheld tested to [MEASURE: range T-04] | Name, T-04 | open |
| 7 | One main disconnect for all drive current, reached in under 5 s without tools. Say where it is and how to use it | Red rotary switch on the foredeck, port side. **Turn to OFF.** All battery current passes it | Photo with arrow, stopwatch, voltage at the controller after OFF | designed |
| 8 | Battery stays put upside down | Straps with a 900 N rated break, through slots in the bearers, over the packs. [TEAM: measured pull from build manual check 20a] | T-24 video | designed |
| 9 | One fuse for all battery current, rated for the wiring | Class T, 80 A, between the two packs. 8 AWG wire | Photo, wiring sheet, T-12 | designed |
| 10 | 55.5 V or less, under 500 Ah | 50.4 V full, 8 Ah. **Controller braking and recharging must read 0**, otherwise the model shows 77 V when power is cut. With them at 0 we calculate 60 V for 26 microseconds at one contactor terminal; no meter can show it. **Tell ASNE** | T-07 with two meters, T-08 scope picture, settings screenshot | designed |
| FAQ | Second voltage system separate, with a way for judges to check | **The 12 V side has its own LiFePO4 battery, fuse and deck switch. No conductor joins it to the 50 V side.** Only relays, optocouplers and a digital isolator cross the gap. Check: both batteries unplugged, both switches on, over 1 megohm between the two negatives, between the two positives, and across | T-49 readings, dry and wet; figure `engineering/validation/electrical/figs/two_supplies.png` | designed |
| 11 | Students of one school or invited organisation | [TEAM: school, list] | roster | open |
| 12 | Lowest flooding point marked, 3 in above water when loaded | Hatch edge. Calculated 191 mm / 7.5 in in the worst loading. Three sealed openings are lower, at 139 to 143 mm: bilge outlet, cooling outlet, push rod bellows. Show them to the judge | T-21 photo with ruler, mark on the hull | designed |
| 13 | Tow point on the centreline, 2 in loop, takes 0.5 in line | A steel ring on a rope strop through a tube in the bow, on the centreline. [TEAM: ask ASNE if a ring on a rope counts as the loop] | T-30, 1,250 N, photo with line through | **open** |
| 14 | Team lead and captain are team members and attend the safety meeting | [TEAM: names] | | open |
| 15 | Propeller off on land. Two cones when powered | Fitted last, at the ramp. Cones in the kit. Call to neighbours | `docs/07-operations.md`, sheets 4 and 5 | designed |
| 16 | Floats when completely full of water | 36.6 litres of foam along both sides. Calculated 1.52 times its weight, nearly level | T-23 video, foam receipt | designed |
| 17 | 30 lb payload, removable, can be weighed, secured, no piece under 15 lb | Two steel blocks of about 15.3 lb, each one piece, strapped. [MEASURE: each block weighed] | Scale photo, T-53 | designed |
| 18 | **Show how the kill switch engages when navigation is missing or corrupted** | A script withdraws permission and the main contactor opens. Simulated 1.2 to 1.3 s for lost GNSS. The same path is being added for roll: power reduced at 25 degrees, contactor open at 45. RC switch 7 denies GNSS for the judges | T-06 log and video, demonstration below | designed |
| 19 | Returning teams: three innovations | New team, does not apply | | n/a |
| Kits | No pre-assembled drive | Motor, controller, coupling, shaft, propeller from separate sources, joined by us | Source table and receipts, `white-paper.md` 3.1 | designed |
| Launch | In the water, controls on, ballast checked, off the dock in 5 min | Sequence on sheet 5 | T-53, three timed runs | open |

## Rule 18 demonstration for the judges (2 minutes)

Boat on the stand, **propeller off**, two cones out.

1. Arm in MANUAL, then HOLD. "The computer now watches its navigation, exactly as in a race. In HOLD the motor stands still, because its bearings need water." Contactor closed: clack, lamp on. **Never AUTO on land.**
2. "Now it loses GNSS." Move RC switch 7. Contactor opens in [MEASURE: T-06] s. Lamp red. The ground station shows the reason.
3. "It does not start again by itself." Move switch 7 back. Nothing happens. A person has to press reset on the boat. **Prove it in T-06 first.**
4. Repeat, this time pull the GNSS plug.
5. "Now the data is wrong, not missing." Play the position jump or turn the compass by hand [TEAM: test which one is reliable on land].
6. Handheld STOP. Then the handheld with its battery out.
7. Red button. Then the disconnect.

Say the limit too: "A very slow drift takes about 18 seconds to catch in simulation. That is why a person holds the stop handheld."

## How to switch Monongahela off (for the judges' sheet and a label on the deck)

> **1. Press the red button.** Foredeck, centre. Motor off.
> **2. Turn the disconnect to OFF.** Foredeck, beside the button. Drive battery off.
> The 12 V switch beside it feeds only radio, autopilot, rudder and pump. **Leave it on** so the boat can still pump and be stopped by radio.
> Or press STOP on the handheld from up to [MEASURE: T-04] m.

The button and disconnect sit at x 1450 mm from the stern, the disconnect 130 mm to port (`pep/design.yaml`).

## Things to bring (rules, page 7)

- [ ] Closed shoes for each person who may enter the water
- [ ] Clothes for wading that are fit to meet visiting school groups
- [ ] ASNE gives life jackets, first aid, cones, fire blankets, a container for unsafe batteries. We bring our own cones and first aid as well
- [ ] No drone without permission
- [ ] Signed rules acknowledgement and photo release [TEAM]
