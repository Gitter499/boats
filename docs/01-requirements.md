# Requirements baseline

Every rule that shapes a design decision, where it comes from, how the boat meets it, and how we prove it.
Read on 2026-12-23 from primary documents. Re-check each source before freezing hardware.

**Rule sources**

| Tag | Document | Status |
|---|---|---|
| RB27-P | [RoboBoat 2027 Primer & Task Ideas](https://robonation.org/app/uploads/sites/3/2026/11/RoboBoat-2027_Primer-and-Task-Ideas.pdf) | Current season. Tasks, tiers, badges, what changed |
| RB27-W | [roboboat.org/programs/2027](https://roboboat.org/programs/2027/) | Dates, fee, registration |
| RB26-H | [RoboBoat 2026 Team Handbook](https://robonation.gitbook.io/roboboat-resources) | **Last season.** Used for vehicle and safety rules because no 2027 handbook was linked on the event page |
| RC | [robonation/robocommand](https://github.com/robonation/robocommand) | RoboBoat 2026 and RobotX 2026 message schemas. No 2027 RoboBoat schema yet |
| PEP27-A | [PEP27 Autonomy rules](https://www.navalengineers.org/Portals/16/PEP/2027/Rules/PEP27_Rules_Autonomy.pdf) | Current season |
| PEP27-O | [PEP27 office hours, Sept 2026](https://www.navalengineers.org/Portals/16/PEP/2027/PEP27_OfficeHoursSep26_091426.pdf) | Current season, clarifications |

## Dates that drive everything

| Date | Event | Source |
|---|---|---|
| **Jan 13, 2027** | RoboBoat submission deadline: design report, website, Engineering in Action, proof of readiness. The page gives one date; confirm which items it covers | RB27-W |
| Jan 14, 2027, 7 pm ET | RoboBoat TeamTime #2, competition and scoring overview | RB27-W |
| Jan 18, 2027 | Event hotel block closes | RB27-W |
| **Feb 18–23, 2027** | RoboBoat, Nathan Benderson Park, Sarasota FL | RB27-W |
| **Mar 23, 2027** | PEP East white paper, video and checklist (rules print "2026", clearly a typo) | PEP27-A |
| Mar 30, 2027 | PEP East: video of the craft running 200 m or 2 minutes, required for a time slot | PEP27-A |
| **Apr 13–16, 2027** | PEP East, Portsmouth City Park VA. The [PEP page](https://www.navalengineers.org/Education/Promoting-Electric-Propulsion-PEP) says 13–15; keep the 16th free | PEP27-A |

### Two entry risks to clear this week

1. **RoboBoat registration closed on Dec 1, 2026.** If you are not registered, email competitions@robonation.org now.
2. **PEP sign-ups were due Sept 28, 2026.** ASNE's slides also say "We can commit funding 1 team per university; if you want 2
   teams, we need to work together." Another Pitt team raced in PEP26, so a second Pitt entry needs ASNE's explicit agreement:
   education@navalengineers.org.

Neither can be engineered around. Both boats are designed on the assumption that both entries are confirmed.

## RoboBoat vehicle requirements

| ID | Requirement | Source | Design response | Verified by |
|---|---|---|---|---|
| R1 | Fits 6 × 3 × 3 ft | RB26-H 5.3.1 | 1.79 × 0.75 × 0.87 m (`roboboat/cad/out/summary.json`) | CAD bounding box; box check at build |
| R2 | Under 140 lb (2026 scoring paid for every pound under 70) | RB26-H 3.1.3 | 25.6 kg / 56.4 lb (`roboboat/cad/out/summary.json`) | CAD mass roll-up; scale |
| R3 | Positively buoyant | RB26-H 5.3.1 | Solid foam hulls float fully flooded | Reserve-buoyancy calculation; swamp test |
| R4 | Battery powered, open-circuit ≤ 60 V DC, sealed | RB26-H 5.3.1 | 4S, 16.8 V maximum | Schematic; meter |
| R5 | Red on-board button ≥ 1.5 in, hard-wired, removes thruster **power** | RB26-H 5.2.3 | Button breaks the contactor coil | Test E1 |
| R6 | Separate wireless kill on its own link, < 2 s, fails safe when the transmitter dies | RB26-H 5.2.3 | Dedicated 915 MHz LoRa heartbeat, 0.75 s timeout, power off within 1.0 s, latching | Tests E2–E5 |
| R7 | Power cannot return until the switch is reset | RB26-H 5.2.3 | Latching logic plus twist-release button | Test E3 |
| R8 | Remote control, failsafe to zero thrust | RB26-H 5.3.1 | ELRS radio into the autopilot, not a laptop | Test C2 |
| R9 | Propellers shrouded | RB26-H 5.3.1 | Ducted thrusters: the propeller turns inside the maker's nylon ring. An optional intake grille is drawn, to be made once a real thruster has been measured | Inspection; look at the delivered part |
| R10 | Multi-point tow harness, not underslung | RB26-H 5.3.1 | Two U-bolts on the crossbeams and a bridle that ends in a ring ahead of the forward beam | Pull test, 2 × boat weight |
| R11 | All autonomy on board; no operator control data in auto | RB26-H 5.3.1 | Relay software has no control path to the boat | Unit test |
| R12 | No internet link in semi-finals/finals, including RTK corrections | RB26-H 5.1 | GNSS stands alone; no NTRIP | Configuration review |
| R13 | Two-way RoboCommand messaging | RB27-P | Reports are sent in the published 2026 RoboBoat format. **Orders to the boat (deliveries, rally points) wait for the 2027 format**, which is not published; the layer that will decode them exists and has been tested with the RobotX 2026 format | Interop test against RoboNation's own test server |
| R14 | Proof of readiness: autonomous run through both gate sets, no strikes; photos/video of kill, RC, tow harness, shrouds | RB27-P | First on-water milestone | Video |
| R15 | Battery data sheets, LiPo-safe bags, cell-level protection | RB26-H 5.2.2 | Documentation pack, balance charging, a cell-voltage alarm plugged into every LiPo pack | Checklist |
| R16 | Cart: manual, solid handle, < 36 in wide, sinks | RB26-H 3.1.1 | Garden cart with a timber cradle; sink test | Inspection |

What changed for 2027 and why it matters: the **thrust test is gone**, so thrust-to-weight earns nothing. Tasks are grouped into
**mission badges**. A **proof of readiness** submission gates who may deploy. Tasking arrives live from RoboCommand.

## PEP requirements (Uncrewed Autonomy division)

| ID | Requirement | Source | Design response | Verified by |
|---|---|---|---|---|
| P1 | Every voltage ≤ 55.5 V, capacity < 500 Ah | PEP27-A 10 | 12S, 50.4 V fully charged. The 12 V side has its own battery and no conductor in common with it. A 16S LiFePO4 "48 V" pack charges to 58.4 V and is illegal | Meter at full charge |
| P2 | Fuse through which all battery current passes | PEP27-A 9 | One main fuse at the battery | Schematic |
| P3 | Main disconnect reachable in < 5 s on the water, no tools | PEP27-A 7 | Rotary switch on deck | Stopwatch |
| P4 | Battery held if inverted | PEP27-A 8 | Strapped tray, 3 g inverted load case | Calculation; flip test |
| P5 | ≥ 3 in from waterline to marked downflooding point, fully loaded | PEP27-A 12 | 218 mm at the hatch edge in the model, 197 mm in the worst loading (`engineering/validation/flooding`) | Tank test |
| P6 | Tow point on centreline, 2 in loop for 0.5 in line | PEP27-A 13 | Welded ring of 60 mm inside on a spliced rope strop through a tube in the bow | Pull test to 1,250 N, straight ahead |
| P7 | Floats when completely flooded | PEP27-A 16 | Foam in bow, sides and under deck | Calculation; swamp test |
| P8 | 30 lb removable payload, one piece or not less than 15 lb each | PEP27-A 17 | Two steel blocks of 15.3 lb each in a drop-in tray at the CG | Scale, dockside in < 30 s |
| P9 | Kill engages when navigation data is missing or corrupted | PEP27-A 18 | Autopilot script opens the contactor; it stays open until someone presses reset on the boat | Fault injection in SITL, then on water |
| P10 | No kit or pre-assembled motor + controller + shaft + prop | PEP27-A | Motor, controller, shaft, coupling and prop chosen and integrated separately | Source table in white paper |
| P11 | Launch in < 5 minutes | PEP27-A | 41.8 kg with payload, 27.9 kg without (`pep/cad/out/summary.json`); two-person lift, one switch sequence | Timed drill |
| P12 | Propeller off on land; cones when powered | PEP27-A 15 | One-nut propeller, two cones in kit | Checklist |
| P13 | Fit and finish; no "Frankenstein" joints | PEP27-A 2 | One-piece glassed hull, painted | Inspection |
| P14 | Finish 2 miles within 45 minutes | PEP27-A | Predicted near 6 minutes | SITL, then full-distance trial |

Rule 19 (three innovations) applies to **returning** teams only, so it does not bind a new team. The white paper still benefits from them.
