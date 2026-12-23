# At the event: display, interview, assessment and forms

**Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.

> **DRAFT for the team to verify and rewrite.** Formats marked 2026 come from last year's handbook. Check them after TeamTime #2 on 14 January.

## Technical Design Display (poster, print or digital)

2027 primer: what you designed, why, "how you evaluated the autonomous system, and what evidence demonstrates its performance". No size was found. [CHECK]

| Block | Content | Source |
|---|---|---|
| Top | Boat photo, name, one line: "Built to stop, hold and report" | [TEAM: photo] |
| Left | Three rules that shaped the boat, then the capability table | `tdr.md`, section I |
| Centre | Labelled drawing. Four call-outs: thrusters, stop board, camera, foam hulls | CAD |
| Right | Three graphs: stop times, pull against wind, task success. **Measured beside simulated** | figures in `engineering/validation/`, test sheets |
| Bottom | "What failed and what we changed", sponsors | design log |

Under 250 words. Readable from 2 m.

## Technical Interview (15 minutes)

2026 split: 10 minutes of talk, 5 of questions. Bring a computer with an HDMI adapter. 2026 weights: strategy 30 %, design reasons 30 %, communication 20 %, answers 20 %.

| Minutes | Slide | Speaker |
|---|---|---|
| 0-1 | Who we are, the boat, what it did this week | [TEAM] |
| 1-3 | What the rules reward, what we chose not to do | [TEAM] |
| 3-5 | Wind sets the thrusters: the 19 N sum | [TEAM] |
| 5-7 | Two ways to stop, and the fault we found | [TEAM] |
| 7-9 | From single tasks to a full run: simulated against measured | [TEAM] |
| 9-10 | What broke, what is next | [TEAM] |

**Questions to expect. Every member should answer without notes.**

1. Your contactor welds shut. What happens? Show us.
2. Why four thrusters and not two?
3. How do you know your detector works? What fools it?
4. Your simulator says 100 %. Why should we believe it?
5. What happens when the GNSS jumps two metres in the marina?
6. Which of your numbers did you measure yourself?
7. What did AI tools do, and what did you do?
8. What would you remove from the boat?
9. What was your worst test?
10. Which risk still worries you?

## System Assessment (15 minutes)

Judges look at the boat. 2026 weights: technical design 45 %, innovation 30 %, craftsmanship 25 %.

- [ ] Boat clean, on a stand, cases open, no loose wire, labels on each fuse and plug
- [ ] Wiring drawing in the lid. It matches the boat
- [ ] Two people who built it. One for hardware, one for software
- [ ] Stop demonstration ready, with a spare kill board to hold
- [ ] A broken part and its replacement on the table

## Forms (2026 list, section 6.2; check 2027)

| Form | What it needs | State |
|---|---|---|
| Team members | Each traveller fills in their own, with a waiver. Adults also sign the youth protection form | [TEAM] |
| Team demographics | Numbers only | [TEAM] |
| Shirts | Sizes. Five were free in 2026 | [TEAM] |
| Vehicle components | Vendor, model, specification link, custom or bought, cost, year | start from `bom/out/bom.csv` |
| Battery safety | Specification, safety data sheet and disposal steps from the maker | [TEAM: ask the maker] |
| Shipping plan | Only if you ship. We plan to drive | |
| Data sharing | General team e-mail, 2 to 6 letter team code | [TEAM] |
| Radio plan | 904.6 MHz (kill), 2.4 GHz (RC), 5 GHz (WiFi) | `firmware/README.md` |

**Component list, 2026 headings, from the parts list.** Costs are list prices on 23 December 2026, not receipts.

| Component | Vendor and model | Custom or bought | List price |
|---|---|---|---:|
| Hull | team, foam and glass | custom | [TEAM: from receipts] |
| Propulsion | ApisQueen U5, four | bought | $41.00 each |
| Motor controls | ApisQueen 45 A, four | bought | $17.64 each |
| Power system | Zeee 4S 10 Ah, two in parallel | bought | $215.99 the pair |
| Stop system | team board and firmware on LoRa modules | custom | $20.95 parts, $41.99 modules |
| Computer | Raspberry Pi 5, 4 GB | bought | $110.00 |
| Autopilot, IMU | MicoAir H743 V2 | bought | $72.99 |
| GNSS, compass | HGLRC M100-5883 | bought | $21.99 |
| Camera | ELP AR0234 | bought | $89.99 |
| Teleoperation | RadioMaster Pocket and RP3 | bought | $79.99 and $22.11 |
| Hydrophones | two piezo tubes, only if fitted | custom | see parts list |
| DVL, lidar | none | | |
| Vision, mapping, autonomy | team software | custom | |
| Open-source software | ArduPilot Rover, OpenCV, NumPy, SciPy, RoboCommand schemas | | |
