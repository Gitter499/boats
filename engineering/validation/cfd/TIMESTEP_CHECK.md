# Time-step check: `fridsma_slr6` (loose) against `fridsma_slr6_co5` (tutorial limits), 23 Dec 2026

**Verdict: the loose settings are acceptable for drag, lift and moment.** All three agree within the 3 % limit (-1.5 %, 0.0 %, -1.4 %).
The drag difference is a friction error with a known cause (below), so check `dry_patch_share` and `flow.png` in every planing case.

Both runs converged. Same hull, attitude, speed (5.977 m/s) and corrected mesh (195,481 cells, no stray wall at the transom). Forces are for
both sides, averaged over the last flow-through time.

| | Loose | Strict | Loose vs strict | Tank | Loose vs tank | Strict vs tank |
|---|---|---|---|---|---|---|
| maxCo / maxAlphaCo | 15 / 15 | 5 / 5 | | | | |
| p_rgh relTol, normal / final | 0.05 / 0.001 | 0 / 0 | | | | |
| Drag [N] | 14.06 | 14.28 | **-1.5 %** | 15.10 | -6.9 % | -5.4 % |
| of which pressure [N] | 6.08 | 6.08 | 0.0 % | - | | |
| of which friction [N] | 7.98 | 8.20 | -2.7 % | - | | |
| Lift [N] | 74.08 | 74.08 | **0.0 %** | 71.23 (weight) | +4.0 % | +4.0 % |
| Moment about the CG, bow up + [N m] | -1.622 | -1.645 | **-1.4 %** | 0 | target is zero | target is zero |
| Wetted length at the keel [m] | 0.693 | 0.691 | +0.4 % | not in this repository | | |
| Wetted length near the chine, spray included [m] | 0.541 | 0.548 | -1.2 % | not in this repository | | |
| Wetted area [m2] | 0.1436 | 0.1510 | -4.9 % | not in this repository | | |
| Share of the bottom with pure air in the wall cells | 4.5 % | 0.3 % | | | | |

Wetted lengths are measured from the transom to the foremost face with more than half water.

## Cost

| | Loose | Strict | Strict / loose |
|---|---|---|---|
| Flow-through times | 3.38 | 3.13 | |
| Steps | 708 | 1132 | 1.6 |
| Wall time, solver + mesh [min] | 11.4 + 1.0 | 24.7 + 1.6 | 2.1 |
| Core-hours (4 cores) | 0.82 | 1.75 | 2.1 |

The two runs were on different machines, so the time ratio is rough: the same strict case took 1.42 core-hours on the earlier mesh of
nearly the same size, a ratio of 1.8. The step count does not depend on the machine.

## Same physical time

The runs stopped at slightly different times. Averages over the half flow-through time ending at t (loose / strict; loose from the 120
history points in `case.json`) show the same differences, so the stopping time does not cause them:

| t / (length / speed) | Drag [N] | Lift [N] | Moment [N m] |
|---|---|---|---|
| 2.0 | 14.03 / 14.26 | 73.82 / 73.86 | -1.652 / -1.661 |
| 2.5 | 14.05 / 14.28 | 74.01 / 74.02 | -1.633 / -1.652 |
| 3.0 | 14.06 / 14.29 | 74.06 / 74.10 | -1.619 / -1.648 |

## What differs

- The loose run has a strip of pure air in the wall cells of the bottom near y = 0.02 m; the strict run has almost none. This matches the
  friction gap (0.22 N) and the smaller wetted area. The strict run changes both the Courant limits and the pressure tolerances, so this
  does not show which of the two removes the strip.
- The strip could be larger in other cases, such as the 10 m/s hull. This check covers one hull at one speed. If a planing case shows
  a large strip, repeat it with `--set maxCo=5 maxAlphaCo=5 pRel=0 pFinal=0`, which costs about twice as much.
- Both settings give drag below the tank value, and the strict one is nearer. The time step explains 1.5 of the 6.9 % difference.

## First attempt, on the faulty mesh

The same pair was first run on the mesh with a stray wall at the transom edge (`case_stray_walls.json` in both folders, see PILOT.md).
Loose against strict: drag 14.68 / 14.91 N (-1.5 %), lift 79.84 / 79.75 N (+0.1 %), moment -3.488 / -3.486 N m (+0.1 %). The verdict was the same.
