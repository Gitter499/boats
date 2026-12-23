# CFD status

Written 23 Dec 2026, 07:10, before the production runs. Update this file when the matrix changes.

## State

- Solver: OpenFOAM 12 (openfoam.org), `foamRun -solver incompressibleVoF`, transient, k-omega SST with wall functions, half domain.
  Schemes follow its `planingHullW3` tutorial. The Ubuntu `openfoam` 1912 package is unusable here: it aborts on function objects and
  diverged on every snapped mesh.
- The first coarse planing case (Fridsma hull, 87k cells) is stable but **has not finished**. After 0.16 flow-through times its
  drag is 15.3 N and still falling, lift 78.9 N. The tank values are 15.1 N and 71.2 N. This early agreement is not a verification
  result: a flow-through time or more is needed before the numbers mean anything.
- `setup.sh`, `--collect` and the job end (final figures, `case.json`) have not been run on a finished case yet.

## Run it on a clean Ubuntu 24.04 machine

    bash engineering/validation/cfd/setup.sh && . ~/cfdvenv/bin/activate
    python engineering/validation/cfd/run.py --block pep-verify pep-hump --np 4     # one or more blocks
    python engineering/validation/cfd/run.py --collect                              # after copying all cases/*/ together

Each case writes `cases/<name>/case.json`, `history.png` and `flow.png` (under 1 MB). Commit those folders only. A finished case is
skipped, so a stopped machine can restart the same command. The hull comes from the checked-out `lines.py`, `design.yaml` and
`cad/out/summary.json`: **do not mix cases from different hull shapes**. Mass and centre of gravity may change afterwards, because
`--collect` recomputes the balance from the fixed-attitude forces.

## Production matrix

Core-hours are estimates: 50 microseconds per cell and step (measured 56 on the overloaded shared machine), 200 steps per flow-through
time, 5 flow-throughs for planing and 9 for displacement cases, plus meshing. Expect them to be wrong by up to a factor of 2.

| Half | Block | Runs | Cells each | Core-hours | Answers |
|---|---|---|---|---|---|
| PEP | `pep-verify` | Fridsma at speed ratio 6 and 4, plus one with strict time steps | 210k | 20 | is the method right for planing |
| PEP | `pep-hump` | 4 and 3 m/s, 3 attitudes and one confirmation each | 230k | 28 | hump drag |
| PEP | `pep-cruise` | 10 m/s, same 4 runs | 210k | 14 | cruise drag and trim |
| PEP | `pep-mid` | 5 and 6 m/s, same 4 runs each | 220k | 28 | shape of the drag curve |
| PEP | `pep-grid` | coarse and fine grid, Fridsma and 10 m/s | 75k, 600k | 26 | numerical uncertainty |
| RoboBoat | `roboboat-verify` | Wigley hull at Fn 0.316 | 250k | 7 | is the method right for displacement hulls |
| RoboBoat | `roboboat-cat` | 1.5, 2.0, 2.5 m/s, static and running attitude | 250k | 40 | drag |
| RoboBoat | `roboboat-lift` | same with the stern lifted clear of the water | 250k | 40 | cost of the immersed transom |
| RoboBoat | `roboboat-demi` | same for one hull alone | 200k | 33 | interference factor |
| RoboBoat | `roboboat-grid` | coarse and fine grid, Wigley and 2 m/s | 115k, 550k | 45 | numerical uncertainty |

PEP half: about 116 core-hours. RoboBoat half: about 165 core-hours. On two 4-core machines that is roughly 29 and 41 hours, so the
whole matrix does not fit in one night on two machines. Blocks are independent; for one night use 5 or more 4-core machines:

1. `pep-verify pep-cruise`
2. `pep-hump`
3. `pep-grid` (then `pep-mid` if time is left)
4. `roboboat-verify roboboat-cat`
5. `roboboat-lift`
6. `roboboat-grid` or `roboboat-demi`

If only two machines are available, run `pep-verify pep-hump` and `roboboat-verify roboboat-cat roboboat-lift`.
