# Schedule

Written 23 December 2026. Dates in **bold** come from the organisers or suppliers. All other dates are our plan.
Names, funds and room bookings are placeholders such as [TEAM: name]. The day numbers assume about [TEAM: number] people; check them.

## The short version

1. **Neither entry is confirmed.** RoboBoat registration closed on **1 December**. PEP sign-ups closed on **28 September**. Write to both
   organisers today. Buy nothing until a written yes arrives, unless the team decides otherwise in writing (see "The one decision for today").
2. **The proof-of-readiness video may be due on 13 January. We cannot meet that date with a boat.** The epoxy ships on 4 January at the
   earliest and the thrusters can take 20 days. Ask RoboNation for the due date in the same message as the entry question.
3. RoboBoat has **no slack** if the thrusters take the full 20 days. PEP has about two weeks, which RoboBoat travel will eat.
4. If entry is refused, build one boat at a normal pace for the 2028 season. The options are listed below.

## Sources for the fixed dates

| Date | What | Source |
|---|---|---|
| **13 Jan** | RoboBoat "Submission Deadline". The page does not say which items | [RoboBoat 2027 page](https://roboboat.org/programs/2027/) |
| **14 Jan, 7 pm ET** | TeamTime #2, competition and scoring, registered teams only | same |
| **18 Jan** | Event hotel booking deadline, or earlier if the block sells out | same |
| **18-23 Feb** | RoboBoat. Thu 18 orientation (mandatory), Fri 19 to Sun 21 practice and qualifying, then semi-finals, Tue 23 third-chance runs, finals and awards | same, and the [2027 primer](https://robonation.org/app/uploads/sites/3/2026/11/RoboBoat-2027_Primer-and-Task-Ideas.pdf) |
| **23 Mar** | PEP East white paper and video. The rules print "2026"; the race column says 2027 | [PEP27 Autonomy rules](https://www.navalengineers.org/Portals/16/PEP/2027/Rules/PEP27_Rules_Autonomy.pdf), page 3 |
| **30 Mar** | PEP East: video of the craft running 200 m or 2 minutes ("two weeks in advance"), needed for a time slot | same, page 6 |
| **13-16 Apr** | PEP East. The rules say 13-16 April; the [PEP page](https://www.navalengineers.org/Education/Promoting-Electric-Propulsion-PEP) says 13-15 April. Keep the 16th free | both |

Supplier dates are in `bom/sources/*.yaml` (`lead_time`). Supplier closures were given to us on 23 December. The makerspace opening date is an assumption.

## The one decision for today

`bom/sources/hull.yaml` records that US Composites ships orders placed **before 3 pm ET today, 23 December**. It is then closed from
**24 December to 1 January** and ships again on **4 January**, plus 3-4 days by UPS.

| | Glass and epoxy arrive | At risk if entry is refused |
|---|---|---|
| Order today | before the makerspace opens | about $413 of parts before shipping (sum of the US Composites lines in `bom/out/bom.csv`) |
| Wait for written confirmation (**this plan**) | about 7-8 January | nothing |

Waiting costs about four working days on RoboBoat and nothing on PEP. The default here is to wait, because the gate on spending exists for a
reason. If the team would build a boat for 2028 anyway, the resin is not wasted, but ask the supplier about shelf life first.
Do not laminate at home to use early resin.

Boulter Plywood closes at **noon on 24 December**. The okoume is for PEP only and is not needed before 18 January, so nothing is lost by
waiting. [CHECK: Boulter reopening date.]

## Critical path

### RoboBoat

```
written yes ─► order thrusters ─► thrusters arrive ─► fit and wire ─► kill tests ─► first float ─► gate run video ─► task tests ─► pack
 5 Jan (plan)     5 Jan            10-25 Jan           2 days          26-27 Jan     28 Jan        by 5 Feb          6-12 Feb     13-15 Feb
```

| Path | Earliest finish | Needed by | Slack |
|---|---|---|---|
| Thrusters, 5 days | 10 Jan | 25 Jan | 15 days |
| **Thrusters, 20 days** | **25 Jan** | **25 Jan** | **0 days: critical** |
| Hulls: resin 8 Jan, laminate, fair, paint, frame | 19 Jan | 25 Jan | 6 days |
| Electronics: US parts order 5 Jan, kill board, two cases | 19 Jan | 25 Jan | 6 days |
| Software: already runs in simulation | now | 28 Jan | 5 weeks, but it has never seen real water |
| Written yes | 5 Jan (guess; offices may be closed until then) | **12 Jan at the latest** | 7 days, and they are taken from testing |

Each day the yes comes later than 5 January is a day less on the water. After 12 January, a 20-day delivery lands in February and the plan fails.
A thruster held in stock in the USA removes this path. It needs its own check of thrust, current and mount before anyone orders it.
[CHECK: stock and price of a US alternative.]

### PEP

```
written yes ─► motor and controller ─► bench tests ─► install ─► float, flood, flip ─► speed build-up ─► autonomy ─► data freeze ─► paper ─► race
 12 Jan (plan)   27 Jan to 1 Feb        8-26 Feb       1-5 Mar    6-7 Mar               8-14 Mar          15-18 Mar   18 Mar       23 Mar   13 Apr
propeller: blank ─► tool paths ─► shop slot [TEAM: shop and date] ─► balance ─► needed by 26 Feb
```

| Path | Earliest finish | Needed by | Slack |
|---|---|---|---|
| Motor and controller: 2-3 working days, then 10-15 days by air (`bom/sources/propulsion.yaml`) | 27 Jan to 1 Feb | 8 Feb | 7-12 days |
| Hull: plywood, stitch, tape, glass, foam, deck, paint | 26 Feb | 1 Mar | 3 days |
| **Propeller, milled 6061** | unknown | 26 Feb | **unknown: no machine-shop slot is booked** |
| 200 m video | 14 Mar | 30 Mar | 16 days |
| White paper with measured data | 22 Mar | 23 Mar | 1 day |

## Three gates

A gate is a meeting with a yes or no, written down with the numbers. "Nearly" is a no.

### Gate 1: entry and money. Target Tue 5 January. Last date: RoboBoat 12 January, PEP 22 January

| Must be true | Number |
|---|---|
| Written confirmation from RoboNation (Allegheny) and from ASNE (Monongahela), each judged alone | 1 e-mail each |
| RoboNation states the proof-of-readiness due date | on or after 5 February |
| RoboNation and ASNE have answered the question on AI-assisted design and writing (risk P2 in `docs/06-risk-register.md`) | 1 written answer each |
| Students who will travel to Sarasota | at least 3 (rule), of whom one is team lead |
| Full-time students in the team | at least 75 % (rule) |
| Money in hand for parts | the total in `bom/out/summary.md`, which now includes the $1,500 RoboBoat fee |
| Money in hand for travel | [TEAM: travel budget]. **Travel is not in the bill of materials, and almost nothing of the $10,000 is left after parts and fee** (`bom/out/summary.md`) |
| Open items of `pep/docs/design-issues.md` and `roboboat/docs/design-issues.md` answered for the parts being ordered, so that nothing wrong is ordered | 0 open items for the boat being ordered |
| Makerspace access, with permission for epoxy, sanding and lithium charging | written yes |

- **RoboBoat no, PEP yes:** move everyone to PEP. Buy no RoboBoat parts. The autopilot and kill-link work carries over.
- **RoboBoat yes, PEP no:** build Allegheny only. This is the healthier programme for a small team.
- **Both yes, but fewer than [TEAM: number] active people:** choose one boat. Our advice is PEP, because its date is eight weeks later.
- **Both no:** see "If entry is refused".

### Gate 2: Allegheny may travel and deploy. Mon 8 February

| Must be true | Number | Test |
|---|---|---|
| Stop by handheld | 20 of 20 under 0.3 s | T-02 |
| Handheld battery pulled | 20 of 20 between 0.7 and 1.0 s (rule: under 2 s) | T-03 |
| Mass | under 31.7 kg / 70 lb (CAD 25.6 kg; rule 140 lb) | T-20 |
| Fits the box | 6 x 3 x 3 ft | T-20 |
| Autonomous run through both gate sets, no strike | 8 of the last 10 runs, and one clean uncut video | T-50 |
| Endurance | 30 min with at least 20 % of usable energy left | T-35 |
| Hours afloat | at least 10 | log |
| Open "stop" items in `docs/06-risk-register.md` | 0 | |

**No:** do not deploy the boat. Go with the documents and the boat on its stand if RoboNation allows it, or stay home and give the days to PEP.
The 2026 handbook let first-year teams attend without a boat ([rule 5.1](https://robonation.gitbook.io/roboboat-resources/section-5-rules-and-requirements/5.1-rules)). Ask whether 2027 does.

### Gate 3: Monongahela may race. Fri 19 March, repeated Fri 9 April

| Must be true | Number | Test |
|---|---|---|
| Highest voltage anywhere, fully charged and in a throttle chop | 55.5 V or less | T-07, T-08 |
| Swamped with payload | floats, trim 10 degrees or less | T-23 |
| Downflooding point to waterline, loaded | 76 mm / 3 in or more (calculated 197 mm in the worst loading) | T-21 |
| Navigation-loss kill | under 1.5 s, 10 of 10 (simulated 1.15 to 1.31 s) | T-06 |
| Shaft vibration run-up | no resonance inside 20 % of blade rate at the race speed chosen | T-15, T-43 |
| Roll: damping sign right on the bench, throttle cut at 25 degrees and contactor at 45 | 3 of 3 each. Without them: no speed over 8 m/s in beam chop over 0.05 m | T-47, T-48 |
| Full two miles, conservative set | 3 finishes in a row, winding 85 C or less | T-51 |
| Launch drill | under 5 minutes, 3 of 3 | T-53 |

**No on 19 March:** submit the paper with what was measured and say what failed. Lower the race speed (9 m/s, then 6 m/s) until the table passes.
**No on 9 April:** attend without racing. The rules say teams must attend even if the craft cannot compete, or the school loses next year's funding.

## Day by day to 23 February

Dates assume Gate 1 passes on 5 January. **H** = can be done at home. **M** = needs the makerspace. **W** = needs water.

| Day | Allegheny | Monongahela | Programme |
|---|---|---|---|
| Wed 23 Dec | | | **Write to competitions@robonation.org and education@navalengineers.org.** Decide on the resin order before 3 pm ET. Write to the makerspace |
| Thu 24 | H: install the software, run its tests | H: same | Boulter closes at noon |
| Fri 25 | | | rest |
| Sat 26 | H: read `software/ARCHITECTURE.md`, run a mission in the simulator | H: read the propulsion report | H: name the leads for each boat |
| Sun 27 | H: kill-board circuit walk-through from `shared/electrical/out/kill_board_schematic.pdf` | | |
| Mon 28 | H: draft the design report in your own words | H: draft the paper background | Ask pools and lakes about access [TEAM: contact] |
| Tue 29 | H: website structure and bios | H: propeller tool paths from the CAD | Ask the machine shop for a slot |
| Wed 30 | H: design report, strategy section | H: strip and check the CAD drawings | H: safety training plan (epoxy, lithium, power tools) |
| Thu 31 | H: design report, testing section | | |
| Fri 1 Jan | | | rest |
| Sat 2 | H: hull templates, cut list | H: stitch-and-glue panel nesting | |
| Sun 3 | H: website content | | H: first full read of the report by someone who did not write it |
| **Mon 4** | M: makerspace opens (assumed). Introductions, storage, rules | | US Composites ships again. Chase both organisers by phone |
| **Tue 5** | **Gate 1.** Order everything marked order 1 in `bom/select.yaml` | order after the ASNE yes | Pay the fee if asked |
| Wed 6 | M: glue foam planks, hot-wire a test block | H: autopilot bench set-up in SITL | Collect local parts |
| Thu 7 | M: hot-wire four half-cores; hard points | | |
| Fri 8 | M: resin arrives (3-4 days by UPS). Laminate test coupon | | Design report: outside review |
| Sat 9 | M: glass side 1 of both hulls | | Website goes live for review |
| Sun 10 | M: trim, turn over | | Earliest thruster arrival |
| Mon 11 | M: glass side 2. Kill board soldered | | Final report edit |
| Tue 12 | M: fill and fair. Kill board tested on a 1 A supply | order long-lead parts if ASNE says yes | **Last date for a RoboBoat yes** |
| **Wed 13** | | | **RoboBoat submission deadline.** Submit by noon, not at midnight |
| Thu 14 | M: sand, prime | | **TeamTime #2, 7 pm ET.** Note every rule change |
| Fri 15 | M: paint | M: receive and check plywood | Compare the 2027 rules with `docs/01-requirements.md` |
| Sat 16 | M: frame, deck, mast | | |
| Sun 17 | M: battery case wiring | | |
| **Mon 18** | M: computer case wiring | M: cut plywood panels | **Hotel block closes.** Book only with terms you can cancel before Gate 2 [CHECK] |
| Tue 19 | M: hull and frame complete. Continuity check against `harness.csv` | M: stitch hull | |
| Wed 20 | M: T-01 to T-04 with resistive or dry load | M: fillets, tape seams | |
| Thu 21 | M: T-05, T-09, T-10 | M: glass outside | |
| Fri 22 | M: camera calibration, RC and autopilot set-up | M: glass inside | **Last date for a PEP yes** |
| Sat 23 | M: T-20 mass and box. T-30 hull pull test | | |
| Sun 24 | spare | | |
| Mon 25 | **Latest thruster arrival.** Fit and wire | M: frames, foam | |
| Tue 26 | M: thruster bench test, T-11 | M: engine bed, strut floor | |
| Wed 27 | M: all kill tests again with thrusters. Compass set-up | | |
| **Thu 28** | W: **first float** (pool): T-20, T-22, T-31 bollard | M: deck | |
| Fri 29 | W: T-32 coast-down, RC handling. **Checkpoint:** afloat with E-stop proven, or drop to documents only | | Weekly risk review |
| Sat 30 | W (lake): T-04 range, T-34 compass, first GNSS hold | M: deck glass | |
| Sun 31 | W: gate run, first attempts | | |
| Mon 1 Feb | fix day | M: fair | |
| Tue 2 | W: gate runs | M: paint | |
| Wed 3 | W: gate runs, film T-50 | M: bilge, trays | |
| Thu 4 | W: film kill, RC, harness, shrouds | | |
| Fri 5 | Send the proof of readiness (date to be confirmed by RoboNation) | | |
| Sat 6 | W: Safe Passage with practice buoys, T-52 | M: drivetrain dry fit | |
| Sun 7 | W: T-35 endurance, T-36 heat | | |
| **Mon 8** | **Gate 2** | M: motor on stand, T-07 | |
| Tue 9 | W: station hold and side-slip, T-33 | M: T-08 | |
| Wed 10 | W: docking on a mock slip | M: T-14 | |
| Thu 11 | W: RoboCommand messages and rally point | M: T-15 on the stand, short runs only | |
| Fri 12 | W: full mission rehearsal with the on-site checklists | | |
| Sat 13 | Fix, coat, label. Freeze software | | |
| Sun 14 | Pack with the lists in `docs/07-operations.md` | | |
| Mon 15 | Spare day | PEP home crew: T-12 thermal run | |
| Tue 16 | Drive (two days allowed) | home crew: propeller tests T-16 | |
| Wed 17 | Drive, arrive | | |
| **Thu 18** | **Orientation (mandatory).** Safety inspection | home crew: shaft and strut alignment | |
| **Fri 19** | **Practice and qualifying.** Safe Passage first | | |
| **Sat 20** | **Practice and qualifying.** Marina, Dynamic Response | | |
| **Sun 21** | **Practice, last qualifying** | | |
| **Mon 22** | **Semi-finals** | | |
| **Tue 23** | **Third-chance runs, finals, awards** | | |

Cold is a real constraint. Lakes near Pittsburgh may be frozen or closed in January and February. Book an indoor pool for every "W" day and treat
lake days as extra. GNSS does not work indoors, so gate runs need open water. If there is none by 31 January, go south early or ask RoboNation
what else it will accept. [TEAM: pool and lake bookings.]

## Week by week to 16 April

| Week of | Work | Output |
|---|---|---|
| 22 Feb | Drive home. Two days off. Move the camera computer and lessons to PEP. Propeller **due 26 Feb** | Lessons list |
| 1 Mar | Install drivetrain, wiring, T-01 to T-06 on the boat. T-21 to T-24 float, flood, flip | Boat afloat 6-7 March |
| 8 Mar | T-31 bollard, T-40 coast-down, T-41 speed build-up to 6, then 8 m/s, T-42 turns, T-43 vibration | **200 m video by 14 March** |
| 15 Mar | T-44 porpoising run-up, first autonomous laps, three two-mile finishes at the conservative set | **Data freeze Thu 18 March. Gate 3 Fri 19 March** |
| 22 Mar | Paper, video and checklist in on **Mon 22 March**, one day early | **Due Tue 23 March** |
| 29 Mar | Send the 200 m video (due **30 March**). Fast set, one step in speed per day | Fast-set decision |
| 5 Apr | Launch drills, fault demonstrations for the judges, spares, full rehearsal | **Gate 3 again Fri 9 April** |
| 12 Apr | Mon 12 travel. **Tue 13** qualify and survey the marks. **Wed 14 and Thu 15** race. **Fri 16** rain day | |

## At home before the makerspace opens

No resin, no sanding, no lithium charging unattended.

- Bench-test the boat's start program (`software/helm/run.py`, set-up in `software/README.md`) on the real computer.
- Install and run the software tests, the simulator and the PEP software-in-the-loop race.
- Pair, flash and test kill-link boards **after** Gate 1 lets you buy them. The firmware logic tests run on a PC today.
- Write the design report, website and one-page Engineering in Action in your own words. These need no parts.
- Make a practice course plan with distances, and a camera data plan (`software/helm/perception/DATASET.md`).
- **Close the open items in both design-issue lists** that touch a part before that part is ordered.
- Generate propeller tool paths and get them checked by the shop.
- Learn: lithium safety, resin safety, VESC Tool, ArduPilot Rover set-up.
- Ask for pool, lake, machine shop and vehicle access.

## If entry is refused

| Option | What we know | What to ask |
|---|---|---|
| Late RoboBoat entry | Registration closed 1 December. The page gives no late route | "May we still enter, attend as an observing team, or join a waiting list?" The primer lists an observing team at $750, but the same registration window applied |
| **RoboBoat 2028 (our advice)** | RoboNation has announced a two-year cycle that ends with a 2028 RobotX event | Registration ran from 1 October in 2026. Build Allegheny at half speed and enter the first week |
| Late PEP27 entry | The PEP page says "you can email us if you would like to talk about joining PEP now or in the future". It also says many teams have competed without PEP funding | "May a self-funded new team enter PEP27 East, Autonomy?" |
| PEP28 | New teams write to education@navalengineers.org with a contact and a short plan | Do it now, whatever happens in 2027 |
| PEP Ohio, Springfield, 17 April 2027 | In the PEP27 rules, with papers due 27 March. The PEP page says it is "not certain about any of the regional competitions" | "Is Ohio running, and which divisions?" The Budget division caps the craft at $1,500; ours is over (`bom/out/summary.md`). Ask about remote control in another division |
| PEP Gulf Coast, 6 April, or PEP West, 2 April | Gulf Coast is tentative. West is confirmed on the PEP page, in Bremerton, WA | Travel cost first |
| Own trial day | Always possible | Run both rule sets on a local lake and publish the results |

**Another University of Pittsburgh team is already entered.** Pittsburgh Electric Propulsion is listed on the RoboBoat 2027 page and a Pitt team raced
in PEP26 Autonomy ([results](https://www.navalengineers.org/PEP26)). We are not that team. Say so in the first line of each message. ASNE's slides say it can
commit funding to one team per university and wants to discuss a second. We found no RoboNation rule against two teams from one university. Ask.

## Drafts of the two messages

For [TEAM: lead] to rewrite and send. Nothing has been sent.

> **To competitions@robonation.org.** We are a new student team that uses the University of Pittsburgh makerspace. We are separate from Pittsburgh Electric
> Propulsion. We did not register for RoboBoat 2027 before 1 December. (1) May we still enter, or attend as an observing team? (2) Which items are due on
> 13 January, and when is the proof of readiness due? (3) Is there a 2027 handbook, report template or scoring rubric? (4) We used AI tools in design,
> software and document drafting. What do your rules allow, and how should we state it?

> **To education@navalengineers.org.** We are a new student team that uses the University of Pittsburgh makerspace. We are separate from the Pitt team that raced in
> PEP26. We missed the 28 September sign-up. (1) May we enter PEP27 East, Autonomy, without PEP funding? (2) Our steady maximum is 50.4 V. For about 26 microseconds, while
> the contactor breaks full current, we calculate 60 V at one terminal. Does that matter under the 55.5 V rule? Does a steel ring on a rope strop count as the 2 in tow loop? (3) Can a boat race twice on the same day, and under what conditions? (4) We used AI tools in design,
> software and document drafting. What do your rules allow, and how should we state it?
