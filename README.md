# Two boats, one team

Design package for two autonomous electric boats: what to buy, how to build them, the software that drives them, and the calculations behind both.

| | **Allegheny** | **Monongahela** |
|---|---|---|
| Event | [RoboBoat 2027](https://roboboat.org/programs/2027/), 18-23 February, Sarasota FL | [PEP 2027](https://www.navalengineers.org/Education/Promoting-Electric-Propulsion-PEP) Autonomy division, 13-16 April, Portsmouth VA |
| Job | Find buoys, dock, deliver, answer calls on its own | Two miles with a 30 lb payload, no one steering |
| Type | Foam-core catamaran, four thrusters in an X | Stitch-and-glue planing hull, one propeller |
| Source of truth | [`roboboat/design.yaml`](roboboat/design.yaml) | [`pep/design.yaml`](pep/design.yaml) |
| Size and mass | [`roboboat/cad/out/summary.json`](roboboat/cad/out/summary.json) | [`pep/cad/out/summary.json`](pep/cad/out/summary.json) |

**This is a design study for a demo. No boat will be built, so nothing has been measured.** Every performance number here is calculated or simulated. The manuals and lists are written as if a team were to build the boats.

## If anyone builds one later

1. **Neither entry is confirmed.** RoboBoat registration closed on 1 December and PEP sign-ups on 28 September. Write to both organisers first.
2. **Ask both organisers about AI help.** This design, its code and its documents were drafted largely with an AI tool. RoboNation's 2026 code of conduct says team products are
   "solely the creation of student participants' own efforts, ideas, and designs". See [risk P2](docs/06-risk-register.md).
3. Read the open items in both `design-issues.md` files and the failing checks in [the validation summary](docs/08-validation.md).

## Where to start

| You want to | Read |
|---|---|
| Read everything in one file | [docs/report/two-boats-report.pdf](docs/report/two-boats-report.pdf); pages 5 to 17 are the short version |
| Know what the rules demand and how each is met | [docs/01-requirements.md](docs/01-requirements.md) |
| Know where the points are | [docs/02-strategy.md](docs/02-strategy.md) |
| Buy parts | [bom/out/summary.md](bom/out/summary.md), then [bom.xlsx](bom/out/bom.xlsx) |
| Plan the weeks | [docs/04-schedule.md](docs/04-schedule.md) |
| Build Allegheny | [roboboat/docs/](roboboat/docs/) |
| Build Monongahela | [pep/docs/](pep/docs/) |
| Wire either boat | [shared/electrical/](shared/electrical/), `*/electrical/` |
| Set up the kill link | [firmware/README.md](firmware/README.md) |
| Test | [docs/05-test-plan.md](docs/05-test-plan.md), records in [docs/test-records/](docs/test-records/) |
| Run a day on the water | [docs/07-operations.md](docs/07-operations.md) (prints as a PDF) |
| Write the submissions | [roboboat/competition/](roboboat/competition/), [pep/competition/](pep/competition/) |
| Check our numbers | [docs/08-validation.md](docs/08-validation.md), then the `report.md` in each folder of [engineering/validation/](engineering/validation/) |
| Know why it looks like this, and what we got wrong | [docs/03-design-log.md](docs/03-design-log.md) |

## Change something and rebuild

```
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python pep/cad/build.py            # 3-D model, STEP, cut files, mass and balance, clash check
python roboboat/cad/build.py
python bom/build_bom.py            # parts list against the $10,000 limit
pytest engineering/tests software/tests
python engineering/validation/matrix.py     # collects every study into docs/08-validation.md
```

Edit `design.yaml`, never the generated files. Each study in `engineering/validation/` reads the same two design files and has its own run command.

| Folder | Holds |
|---|---|
| `roboboat/`, `pep/` | one boat each: design file, CAD, wiring, drawings, manual, submissions |
| `shared/` | kill board, handheld, CAD helpers, renderer |
| `software/` | RoboBoat mission, control and vision; ArduRover parameters and scripts for both; simulators |
| `firmware/` | wireless kill link |
| `engineering/` | hydrodynamics library and all validation studies |
| `bom/` | live prices with links, and the selection |
