# CFD status

Updated 23 Dec 2026, about 08:30. No usable result exists yet for either boat.

## Old planing results are not usable

Planing meshes made before commit 20ed6f9 have a false wall up to 2.6 mm deep below the transom edge (see `PILOT.md`). It adds lift at the stern and pushes the bow
down. This spoils the lift (+12 %) and the centre of pressure of the first Fridsma runs, and their drag agreement (-2.8 %) means nothing. `--collect` now
rejects every planing run without layers on the transom. `fridsma_slr6` is done on the new mesh: lift +4.0 % (was +12.1 %), drag -6.9 %, centre of pressure 0.372 m against
0.394 m (-5.7 %). Each new run measures the area of any
such wall and is rejected above 1e-5 x length squared. Full-width runs check it before the solver starts and skip a faulty mesh with the message `MESH FAULT`.

## Two settings differ from the tutorial this setup is based on

The schemes, outer loops and largest time step follow the OpenFOAM 12 `planingHullW3` tutorial. These limits do not:

| Setting | Tutorial | Used here |
|---|---|---|
| Courant limits `maxCo`, `maxAlphaCo` | 5 | **15** |
| Pressure solver `relTol` (last outer loop) | 0 (0) | **0.05 (0.001)** |

They were changed on the shared machine during the first coarse run, and were at first not reported to the lead. **Accepted by the lead** after `fridsma_slr6_co5` repeated
`fridsma_slr6` with the tutorial values: drag -1.5 %, lift +0.1 %, centre of pressure within the 3 % limit. Both runs had the false wall, so the check should be
repeated once on the new mesh. The tutorial values cost 1.84 times as much (1.42 against 0.77 core-hours).
The tutorial's own case has not been run against its published drag and trim.

## Heeled runs: roll stiffness of the race boat at speed

Full width, hull held at the upright running trim and height of its centre of gravity (CG), heeled about the CG, straight course. Reported: roll moment, side force
and yaw moment about the CG in body axes, lift, and the roll stiffness split into the buoyant pressure (static) and the rest (dynamic). Rudder, strut and propeller are
not modelled.

| Block | Runs | Core-hours (estimate) |
|---|---|---|
| `roll-pep` | 10 m/s at 5, 0 and 10 deg heel; 8 and 6 m/s at 5 deg | 8 |
| `roll-verify` | Fridsma prism, full width, no heel; NACA TN 4187 prism, 20 deg deadrise, heeled 15 deg | 3 |
| `roll-grid` | 10 m/s, 5 deg heel, cells 1.25 and 0.8 times the working size | 5 |
| `roll-yaw` | 10 m/s, no heel, 3 deg yaw | 1.6 |

**Tested on the shared machine** with 2 processes: `roll_v10_h5` on a very coarse grid (cells 1.9 times the working size, 94,211 cells) meshes, runs 75 steps (a quarter of a flow-through time) stably and is
post-processed, with a restoring roll moment and a side force away from the lowered side, as in the NACA tests. The static and dynamic pressure parts add up exactly to OpenFOAM's own forces. No settled value was computed. On this coarse grid the pressure shows a staircase pattern along the keel
and the lowered chine, because the heeled bottom is not aligned with the cells; look for it in `flow.png` and judge the roll moment by the grid runs. That mesh got no layers on the transom
although two were asked for, yet it has no false wall (0 mm2). The working-size mesh has not been finished here; before layers it had 364,000 cells. **Check the first
`false wall` line and the cell count (about 430,000 expected) before leaving the machine alone.**

**One machine**, most important runs first, about 4.5 hours on 4 cores:

    python engineering/validation/cfd/run.py --np 4 --case roll_v10_h5 roll_v10_h0 naca_h15 fridsma_slr6_full roll_v10_h10 roll_v8_h5 roll_v6_h5 roll_v10_h5_c roll_v10_h5_f roll_v10_h0_y3

**Three machines**, under 2 hours each:

    python engineering/validation/cfd/run.py --np 4 --case roll_v10_h5 roll_v10_h0 roll_v8_h5 roll_v6_h5
    python engineering/validation/cfd/run.py --np 4 --case naca_h15 fridsma_slr6_full roll_v10_h10
    python engineering/validation/cfd/run.py --np 4 --case roll_v10_h5_f roll_v10_h5_c roll_v10_h0_y3

`fridsma_slr6_full` is compared with `fridsma_slr6`, which must also be on the new mesh.

**Numbers to compare with**, bare hull at exactly the attitudes of these runs, from `roll_formulas.py` (N m/rad). The attitudes come from Savitsky's formula; the strip model of
`../seakeeping` settles at a lower trim (2.66 deg at 10 m/s), so its own figures differ (43 at 10 m/s).

| Speed | Trim | Strip model, 5 deg | Lewandowski | of which static |
|---|---|---|---|---|
| 10 m/s | 2.96 deg | 47 | 85 | 23 |
| 8 m/s | 3.84 deg | 40 | 75 | 26 |
| 6 m/s | 5.07 deg | 46 | 64 | 30 |

At 10 m/s and 5 deg this is a moment of 4.1 N m (strip model) against 7.5 N m (Lewandowski). The unheeled run shows how much of that the mesh alone produces, and is
subtracted.

**Limits set before any result.** Fridsma full against half width: drag and lift within 2 %, roll moment below 0.2 % of weight times beam. NACA prism: lift within 10 %; side force, yaw
moment and roll moment within the stated precision of the mean of four readings plus 10 %. Grid uncertainty of the roll moment at most 20 %.

**What the NACA data can and cannot prove.** Side force and yaw moment are good tests. The roll moment is a weak one: 0.0139 measured, and a computed value from 0.008 to 0.020 would
pass, which is wide enough for both formulas (strip model 0.010, Lewandowski 0.012). So the case for the CFD roll moment rests mainly on the other loads, the symmetry checks and the grids.
In that table the printed body-axis roll moment of three runs contradicts the wind-axis columns of the same row (which reproduce every other printed value): +15 deg at load
coefficient 12.25 (0, should be -0.0174), and +15 and -15 deg at 17.60 (-0.0086 and 0.0199, should be -0.0159 and 0.0254). The CFD comparison uses the recomputed values. In
`../seakeeping/verify.py` they would raise the measured roll moment from 1.16 to 1.25 (+-0.20) times the strip model, and from 0.69 to 0.74 (+-0.12) times Lewandowski.

## Run it on a clean Ubuntu 24.04 machine

    bash engineering/validation/cfd/setup.sh && . ~/cfdvenv/bin/activate
    python engineering/validation/cfd/run.py --block pep-verify pep-hump --np 4     # one or more blocks
    python engineering/validation/cfd/run.py --collect                              # after copying all cases/*/ together

Commit only `cases/<name>/`. A finished case is skipped, so the same command restarts a stopped machine. Start all RoboBoat blocks from the
same commit: the static attitude follows the current mass. Mass and centre of gravity may change later, because `--collect` re-solves the balance with the
current ones. Runs with other solver limits or another hull surface are never combined; `--collect` lists them.

## Full matrix

Measured on the pilot (4 cores at 2.1 GHz): 18.5 microseconds of core time per cell and step, 0.77 core-hours for one planing case. The first estimate
was about 8 times too high. Displacement cases have not been timed: their numbers assume 280k cells and 8 flow-through times.

| Block | Runs | Core-hours, relaxed limits | Answers |
|---|---|---|---|
| `pep-verify` | 9 | 10 | is the method right for planing |
| `pep-hump` (4, 3 m/s) | 8 | 6 | hump drag |
| `pep-cruise` (10 m/s) | 4 | 3 | cruise drag and trim |
| `pep-mid` (5, 6 m/s) | 8 | 6 | shape of the drag curve |
| `pep-grid` | 4 | 6 | numerical uncertainty, planing |
| `roboboat-verify` (with its own time-step check) | 2 | 11 | is the method right for displacement hulls |
| `roboboat-cat` | 6 | 14 | drag at 1.5, 2.0, 2.5 m/s |
| `roboboat-lift` | 6 | 14 | cost of the immersed transom |
| `roboboat-demi` | 6 | 11 | interference factor |
| `roboboat-grid` | 4 | 15 | numerical uncertainty, displacement |
| **Total** | **57** | **about 100** | about 6 hours on four 4-core machines |

## If the tutorial limits are ever needed

The 3 % check passed, so this is a reserve. Add `--set tight=True` to the same commands: each run settles with the relaxed limits, then switches to the tutorial limits
and settles again (at least 1.6 flow-through times), and only that last part is averaged. Older relaxed results are run again automatically and kept as
`case_loose.json`. Expected cost, from about 700 steps per flow-through time on the coarse grid: 2.4 to 3.6 times for planing and 1.7 to 2.2 times for
displacement cases. These figures are too high: running `fridsma_slr6` at Courant 5 from the start cost only 1.84 times as much, so the switch saves little there.

The switch was tested with a stand-in for the solver, **not yet with OpenFOAM**. Its first use should be `fridsma_slr6`, which must reproduce `fridsma_slr6_co5`.

Reduced matrix, 21 runs, roughly 50 to 75 core-hours, 3 to 5 hours on four machines:

    run.py --set tight=True --np 4 --case fridsma_slr6 fridsma_slr6_a1 fridsma_slr6_a2 fridsma_slr4 fridsma_slr4_a1 fridsma_slr4_a2
    run.py --set tight=True --np 4 --case pep_v4_a0 pep_v4_a1 pep_v4_a2 pep_v3_a0 pep_v3_a1 pep_v3_a2
    run.py --set tight=True --np 4 --case pep_v10_a0 pep_v10_a1 pep_v10_a2 wigley_fn0316 cat_v2_a0
    run.py --set tight=True --np 4 --case catlift_v2_a0 cat_v1.5_a0 catlift_v1.5_a0 cat_v2.5_a0

It still answers the two main questions: hump drag, and the cost of the immersed RoboBoat transom (at 1.5 and 2.0 m/s). It gives up:

- drag at 5 and 6 m/s, so where the drag curve flattens after the hump stays an estimate;
- the interference factor between the RoboBoat hulls;
- confirmation runs at the computed running attitude (linear interpolation only);
- the lifted stern at 2.5 m/s;
- grid uncertainty at the tight limits. The relaxed-limit grids (`pep-grid`) would have to stand in for it.

Ways to save that are not recommended: local time stepping (its steps collapse in air cells next to water, seen on 1912, untested on 12); a coarser far field (changes the
grid, so the pilot no longer verifies it); `mapFields` from a coarse grid (the two-stage run does the same job without interpolation error).

## How long a run must last

`startup.py` uses linear wave theory for a hull started at full speed. Wave drag averaged over the last flow-through time is off by less than 1 % after 3 to 7
flow-through times for the race boat at 3 to 6 m/s (the method itself is good to about 2 %), but by -17 % after 3 and -1 % after 7 for the Wigley hull, and by
up to 8 % after 3 to 5 for the RoboBoat at 1.5 m/s. At 10 m/s it gives +4 %, of a small wave drag. Displacement cases therefore now run at least 7 flow-through times. **Commits 5b4d226 to
9ab850a lack this; do not use RoboBoat or Wigley results from them for a comparison with tank data unless `case.json` shows at least 7.**

## Tested without a solver

Synthetic forces with a known answer for all cases: equilibrium, change of mass, grid order, time-step check. Missing, crashed, drifting and mixed runs. Job end with a
stand-in solver: normal stop, crash, wall-clock limit, restart, two stages.
