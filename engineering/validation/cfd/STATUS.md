# CFD status

Updated 23 Dec 2026, about 07:45. The first pilot case is in (details in `PILOT.md`); the time-step check is still running.

## Two settings differ from the tutorial this setup is based on

The schemes, outer loops and largest time step follow the OpenFOAM 12 `planingHullW3` tutorial. These limits do not:

| Setting | Tutorial | Used here | Why | Known effect |
|---|---|---|---|---|
| Courant limits `maxCo`, `maxAlphaCo` | 5 | **15** | about 3.5 times fewer steps | **not known yet**; above 5 the momentum scheme is pure upwind, which adds diffusion near the hull |
| Pressure solver `relTol` (last outer loop) | 0 (0) | **0.05 (0.001)** | fewer solver iterations | **not known yet** |

They were changed on the shared machine during the first coarse run, and were at first not reported to the lead. `fridsma_slr6_co5` repeats the
pilot case with the tutorial values. **Rule set by the lead: keep the relaxed limits only if drag, lift and moment agree within 3 %.**
`--collect` applies it. The true moment is near zero, so a percentage of it means little; the centre of pressure from the transom is compared instead.
The tutorial's own case has not been run against its published drag and trim.

## Results so far

One run, Fridsma planing hull, speed ratio 6, held at the measured trim and rise, relaxed limits:

| Quantity | CFD | Tank | Difference |
|---|---|---|---|
| Drag | 14.7 N | 15.1 N | -2.8 % |
| Lift | 79.8 N | 71.2 N (weight) | **+12.1 %, fails the 10 % criterion** |
| Centre of pressure from transom | 0.351 m | 0.394 m (centre of gravity) | -11 %, fails |

The drag agreement is partly luck: this much lift would raise the hull and lower its trim. Reading the tank values off a chart (about 0.1 deg and
2.3 mm) explains up to 6 % or so of lift, not 12 %. Savitsky's formula gives 66.6 N at the same attitude. The fair comparison is trim, rise and
drag of a hull free to settle, so the runs `_a1`, `_a2`, `_eq` were added for both speed ratios. A strip of pure air on about 4 % of the wetted
bottom is numerical; new runs report it as `dry_patch_share`.

No result exists yet for either boat.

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

## If the 3 % check fails

Do not use the relaxed results. Add `--set tight=True` to the same commands: each run settles with the relaxed limits, then switches to the tutorial limits
and settles again (at least 1.6 flow-through times), and only that last part is averaged. Older relaxed results are run again automatically and kept as
`case_loose.json`. Expected cost, from about 700 steps per flow-through time on the coarse grid: 2.4 to 3.6 times for planing and 1.7 to 2.2 times for
displacement cases, against 3.5 to 6 times for running at Courant 5 from the start. The full matrix would then take 170 to 240 core-hours.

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
