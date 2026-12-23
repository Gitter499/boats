# RoboBoat shop drawings

| Run | Makes | Time |
|---|---|---|
| `python -W ignore roboboat/drawings/make.py [sheet ...]` | `out/RB-*.pdf`, `.png`, laser files in `out/dxf/` | about 90 s |
| `python -W ignore roboboat/drawings/printed/make_parts.py` | `printed/out/` STEP and STL, [parts table](printed/README.md), pictures | about 70 s |
| `python -W ignore roboboat/drawings/steps.py [step ...]` | pictures for the [build manual](../docs/build-manual.md) | about 100 s |
| `python -W ignore roboboat/drawings/assembly.py` | size, mass and overlaps of the boat as built | about 10 s |
| `python -W ignore roboboat/drawings/checks.py` | numbers quoted in [design-issues.md](../docs/design-issues.md) | about 25 s |

Build `shared/render` first (`npm install && npm run build`) and run `roboboat/cad/build.py` once.
All dimensions come from `roboboat/design.yaml`. The few that differ are in `params.py`, with the issue they answer.

| Sheet | |
|---|---|
| RB-01 | General arrangement |
| RB-02 | Foam cutting plan |
| RB-03, 03P, 03L | Hot-wire templates; full-size plots of profile and plan. Print at 100 % on a roll and check the 500 mm line |
| RB-04 | Laser plan for four sheets of 3 mm birch |
| RB-05 | Hardpoints |
| RB-06 | Frame |
| RB-07 | Deck plate holes |
| RB-08 | Pylon and pads |
| RB-09 | Pad alignment jig |
| RB-10, RB-11 | Battery box and computer case |
| RB-12 | Camera mast and posts |
| RB-13 | Cradle |
| RB-14 | **Optional**, not part of the boat: ball ramp and its gate |
