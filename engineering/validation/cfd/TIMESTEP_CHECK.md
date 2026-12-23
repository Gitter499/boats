# Time-step check: `fridsma_slr6` (loose) against `fridsma_slr6_co5` (tutorial limits), 23 Dec 2026

> **Superseded mesh.** Both runs below used the planing mesh with stray walls at the transom edge (see PILOT.md, 23 Dec), kept as
> `case_stray_walls.json`. The loose/strict comparison is like for like, but the absolute forces are not to be used. The strict case is being
> repeated on the corrected mesh; this file will be updated.

**Verdict: the loose settings are acceptable for total drag, lift and moment.** All three agree within the 3 % limit (-1.5 %, +0.1 %, +0.1 %).
The drag difference is a friction error with a known cause (below), so check `flow.png` for dry strips in every planing case.

Both runs converged. Same hull, attitude, speed (5.977 m/s) and mesh (194,785 cells). Forces are for both sides, averaged over the last
flow-through time.

| | Loose | Strict | Loose vs strict | Tank | Loose vs tank | Strict vs tank |
|---|---|---|---|---|---|---|
| maxCo / maxAlphaCo | 15 / 15 | 5 / 5 | | | | |
| p_rgh relTol, normal / final | 0.05 / 0.001 | 0 / 0 | | | | |
| Drag [N] | 14.68 | 14.91 | **-1.5 %** | 15.10 | -2.8 % | -1.3 % |
| of which pressure [N] | 6.74 | 6.73 | +0.2 % | - | | |
| of which friction [N] | 7.95 | 8.18 | -2.9 % | - | | |
| Lift [N] | 79.84 | 79.75 | **+0.1 %** | 71.23 (weight) | +12.1 % | +12.0 % |
| Moment about the CG, bow up + [N m] | -3.488 | -3.486 | **+0.1 %** | 0 | target is zero | target is zero |
| Wetted length at the keel [m] | 0.691 | 0.687 | +0.5 % | not in this repository | | |
| Wetted length near the chine, spray included [m] | 0.544 | 0.551 | -1.1 % | not in this repository | | |
| Wetted area [m2] | 0.1436 | 0.1510 | -4.9 % | not in this repository | | |

Wetted lengths are measured from the transom to the foremost face with more than half water.

## Cost

| | Loose | Strict | Strict / loose |
|---|---|---|---|
| Flow-through times | 3.40 | 3.18 | |
| Steps | 712 | 1127 | 1.6 |
| Wall time, solver + mesh [min] | 10.7 + 0.9 | 20.0 + 1.3 | 1.8 |
| Core-hours (4 cores) | 0.77 | 1.42 | 1.8 |

The runs were on two machines, so the time ratio is approximate. The step count is not affected by that.

## Same physical time

The runs stopped at slightly different times. Averages over the half flow-through time ending at t (loose / strict; loose from the 120
history points in `case.json`) show the same differences, so the stopping time does not cause them:

| t / (length / speed) | Drag [N] | Lift [N] | Moment [N m] |
|---|---|---|---|
| 2.0 | 14.65 / 14.88 | 79.56 / 79.50 | -3.504 / -3.510 |
| 2.5 | 14.66 / 14.90 | 79.76 / 79.71 | -3.500 / -3.494 |
| 3.0 | 14.69 / 14.91 | 79.85 / 79.77 | -3.489 / -3.484 |

## What differs

- The loose run has a strip of pure air in the wall cells of the bottom near y = 0.02 m. The strict run has none. Compare `flow.png` of
  both cases. This matches the friction gap (0.23 N) and the smaller wetted area. The strict run changes both the Courant limits and
  the pressure tolerances, so this does not show which of the two removes the strip.
- The strip could be larger in other cases, such as the 10 m/s hull. This check covers one hull at one speed. If a planing case shows
  a strip, repeat it with `--set maxCo=5 maxAlphaCo=5 pRel=0 pFinal=0`, which costs about twice as much.

## What it does not explain

- Lift is 12 % above the model weight with both settings, so the time step is not the cause. The grid, the tank attitude read from a
  figure, and the numerical method remain possible causes. The drag agreement with the tank must be read with this in mind.
- checkMesh reports 6 highly skewed faces (max 5.3) in this mesh. Both runs share them.
