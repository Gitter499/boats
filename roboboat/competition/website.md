# Team website: outline and copy

**Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.

> **DRAFT for the team to verify and rewrite.** Nothing is published. Text in quotation blocks is starting copy.

**Rules.** 2027 asks for a site that is "the central digital repository for the team's documentation" and "a comprehensive record of the team's engineering design and development process" (primer).
The only detailed rubric we found is [2026](https://robonation.gitbook.io/roboboat-resources/section-2-design-documentation/2.2-team-website): team information 20 %, vehicle documentation 40 %, website quality 40 %.

**Must have (2026 list):** team name and contact, photos or videos of the boat, sponsors with logos, English, clear order of importance, **site search**, accessible (W3C WAI), works in Chrome, Firefox, Safari and Edge,
works on a phone.

## Page map

| Page | What is on it | Owner |
|---|---|---|
| Home | One photo, one sentence, next date, three links | [TEAM] |
| Team | People, roles, advisor, how to join, contact | [TEAM] |
| Allegheny | What it is, how it works, one page per system | [TEAM] |
| Build log | Dated posts with photos, failures included | everyone, one post a week |
| Testing | Table of tests, passed and failed, with data files | [TEAM] |
| Documents | Design report, drawings, wiring, parts list, risk register, checklists | [TEAM] |
| Sponsors | Logos, what each gave, how to help | [TEAM] |
| Search | On every page | |

Tools: any site builder with built-in search. [TEAM: choose; check cost and who holds the password after graduation.]

## Copy

### Home

> **We build a boat that drives itself.**
> [TEAM: name] is a new student team in Pittsburgh. Our first boat, Allegheny, is entered for RoboBoat 2027 [only when RoboNation confirms it].
>
> [Meet the boat] [Read the build log] [Help us]

### Team

> We are [TEAM: number] students from [TEAM: programmes]. We work in the University of Pittsburgh makerspace. We started in [TEAM: month] with no boat, no mould and [TEAM: experience].
>
> We are not Pittsburgh Electric Propulsion, the university's established electric boat team. If you want them, [TEAM: ask them which link they prefer].

For each person: photo, name, year, role, one thing they built, one thing they learned. Ask each person before you publish their name or face.

### Allegheny

> Allegheny is a small catamaran, 1.8 m long. The design weight is 26 kg. It must find its way through coloured buoys, dock in the right slip and deliver water to other boats, with nobody steering.
>
> **It can move sideways.** Four small thrusters are turned 30 degrees. By mixing them the boat can hold still in wind or slide into a slip.
>
> **It cannot sink.** The hulls are solid foam under glass. Our sums say they carry 3.5 times the boat's weight. We will push it under in a pool to check. [Result: MEASURE T-23]
>
> **It has two ways to stop.** A red button and a radio handheld each cut the power by two separate routes. If the radio goes quiet for three quarters of a second, the boat stops by itself.
>
> **It sees with one camera.** The program looks for colour and shape. So far it has only seen pictures drawn by a computer. [Result on real water: MEASURE T-37]

One page per system, all in the same order: the problem, what we tried, what we chose and why, drawing, photo, test result, what we would change.

| System page | Take the facts from |
|---|---|
| Hull and frame | `docs/03-design-log.md`, `engineering/validation/structure/`, `engineering/validation/flooding/report.md` |
| Thrusters | `engineering/validation/propulsion/report.md` |
| Stopping | `shared/electrical/README.md`, `firmware/README.md` |
| Power | `roboboat/electrical/out/schematic.pdf` |
| Seeing | `software/helm/perception/results/detector.md` |
| Deciding | `software/ARCHITECTURE.md` |
| Messages | `software/helm/comms/` |

### First build-log posts

1. "The contactor that switched itself on." How a circuit model found a 0.1 s kick at plug-in, and the three parts that fixed it.
2. "We had left and right swapped." The CAD label error, and why a symmetric boat hid it.
3. "97 per cent in a computer." Why a high score in our own simulator is not proof, and what the first lake day did to it. [TEAM: real numbers]
4. "What does wind weigh?" The 19 N sum, with a fan and a spring scale.
5. First foam cut. First float. First strike. [TEAM: photos and true dates.]

### Testing

> Every claim we make has a test. This table shows all of them, including the ones we failed.

Copy the RoboBoat rows from `docs/05-test-plan.md` and add a result column. Link each filled record sheet. Label simulated numbers "simulated".

### Sponsors

> [TEAM: sponsor name and logo] gave [TEAM: what]. We used it for [TEAM: what].
> Want to help? We need [TEAM: list]. Write to [TEAM: address].

## Before it goes live

- [ ] Entry confirmed in writing before the word "entered" appears
- [ ] Permission for each name, photo and logo. The university's name and marks only as its rules allow
- [ ] No private address or phone number, no keys or passwords in linked files (`secrets.h`, `comms.yaml` key)
- [ ] Alternative text on each picture. Text contrast checked. Works by keyboard alone
- [ ] Search works. No dead links. Loads on a phone
- [ ] Two people outside the team can find the boat's weight and the contact address in under 30 seconds
- [ ] Each number checked against its source file on the day
- [ ] Statement on AI tools, if RoboNation or the team wants one
