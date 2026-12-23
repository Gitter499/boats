# Grid check of the planing cases (loose settings, corrected mesh), 23 Dec 2026

**What can be trusted: drag at a fixed attitude. What cannot yet: lift, moment and running trim of the race boat on the working grid.** At 10 m/s the
hull drag in balance comes out at 92 to 95 N by every route tried below, while the trim ranges from 2.8 to 3.4 deg.

**Both three-grid sets are complete. Neither supports a small grid uncertainty.** Fridsma: drag uncertain by 11.5 %. Race boat at 10 m/s: drag
steady within about 2 % at fixed attitude, but lift changes by 15 % and the moment by 26 N m between the working and fine grids, so the
running trim is not settled.

## Fridsma hull, speed ratio 6 (`fridsma_slr6`)

**Result: the drag of the working grid has a formal grid uncertainty of 11.5 %, so it misses the 5 % criterion in `collect.py`.** Drag itself
moves by only 1.4 % per grid step. The uncertainty is large because the steps do not shrink, and the likely reason is the air strip below.

| | Coarse `_c` | Working | Fine `_f` | Tank | Uncertainty of the working grid |
|---|---|---|---|---|---|
| Cells | 90,538 | 195,481 | 476,929 | | |
| Drag [N] | 13.86 | 14.06 | 14.26 | 15.10 | 11.5 % (order 0.57) |
| of which pressure [N] | 6.14 | 6.08 | 6.13 | - | 1.4 %, not monotonic |
| of which friction [N] | 7.72 | 7.98 | 8.14 | - | 5.5 % |
| Lift [N] | 74.51 | 74.08 | 74.76 | 71.23 (weight) | 1.4 %, not monotonic |
| Moment about the CG, bow up + [N m] | -1.41 | -1.62 | -1.96 | 0 | not converging |
| Centre of pressure from the transom [m] | 0.375 | 0.372 | 0.368 | 0.394 | |
| Bottom with pure air in the wall cells | 0.3 % | 4.5 % | 6.1 % | | |
| Friction missing there, estimate [N] | 0.02 | 0.37 | 0.52 | | |
| Transom layer coverage | 53 % | 64 % | 67 % | | |
| Core-hours | 0.69 | 0.82 | 2.57 | | |

Uncertainty is the GCI of Celik et al. (2008) from `collect.py`, with cell size taken as cells^(-1/3) (ratios 1.29 and 1.35). All three
runs converged and have no stray wall at the transom.

- **The air strip grows as the grid gets finer.** It removes friction, which hides part of the drag increase. Adding the estimated missing
  friction gives 13.88, 14.44 and 14.78 N, and an uncertainty of 6.7 % for the working grid. That is an illustration, not a result: on
  the working grid the estimate (0.37 N) is larger than the gain measured with strict time steps (0.22 N).
- **This limits the time-step verdict.** The loose settings passed the 3 % test on the working grid (`TIMESTEP_CHECK.md`). The strip is
  larger on the fine grid, so the time-step error there may be larger too; no strict fine run exists.
- **Lift is settled to about 1 % and stays 4 to 5 % above the model weight** on all three grids, so refinement does not close that gap.
- The moment changes more at the second step than at the first. In terms of the centre of pressure the total shift is 7 mm, 0.6 % of the length.
- Extrapolated drag is 15.35 N, close to the tank. With an observed order of 0.57 this is not evidence of agreement.

A clean answer for this hull would need the three grids with the strict settings: about 1.5, 1.8 (done) and 5 to 6 core-hours.

## Race boat at 10 m/s (`pep_v10_a0`)

Same attitude for all three: trim 2.96 deg, draft 76.1 mm, the equilibrium predicted for 38.1 kg (weight 373.6 N). Moments are about the CG of
that design (0.718 m from the transom, 0.126 m up).

| | Coarse `_c` | Working | Fine `_f` |
|---|---|---|---|
| Cells | 95,600 | 220,451 | 499,840 |
| Stopped | converged, 3.2 flow-throughs | **not settled**, ran the full 7.0 | converged, 3.0 |
| Drag [N] | 98.6 | 97.0 | 97.5 |
| of which pressure / friction [N] | 25.2 / 73.4 | 25.7 / 71.2 | 26.6 / 70.9 |
| Lift [N] | 352 | 348 | **401** |
| Moment about the CG, bow up + [N m] | +23.5 | +28.1 | **+2.1** |
| Centre of pressure from the transom [m] | 0.785 | 0.799 | 0.723 |
| Lift of the last 50 mm of the bottom [N] | -28 | -27 | -12 |
| Bottom with pure air in the wall cells | 0.4 % | 0.9 % | 4.2 % |
| Friction missing there, estimate [N] | 0.2 | 0.6 | 3.0 |
| Transom layer coverage | 11 % | 29 % | 67 % |
| Water fraction, lowest 2 mm of the transom | 0.66 | 0.37 | 0.09 |
| Mean pressure, last 5 mm of the bottom [kPa] | -5.9 | -5.4 | -2.9 |
| Core-hours | 0.54 | 2.30 | 2.93 |

The working-grid forces are averages over its last 5 flow-throughs, because lift wanders by up to about 15 N around them. Its `case.json` holds the
last flow-through only (96.2 N, 354 N). Two machines ran this case and got the same drag and lift; the file on the branch is the other one's
and refers the moment to a newer CG.

- **No GCI is quoted.** Lift barely changes in the first step and by 15 % in the second, so the formula does not apply. It would give 23 % for lift.
- **False suction ahead of the transom.** The water on the last 50 mm of the bottom is below air pressure (about -2.5 to -2.8 kPa on average
  over the last 20 mm on the two coarser grids, -1.4 kPa on the fine one). It should fall to air pressure there. It takes away 28, 27 and 12 N of
  lift at the stern. That accounts for about 15 of the 52 N between the working and fine grids; the rest is spread over the bottom. See also `CRUISE_NOTES.md`.
- **What it is not:** no stray wall (0 mm2 in all three), the edge of the coarse and fine meshes is within 0.15 mm of the true one (checked), and the
  transom is dry in both. Its size follows the transom layer coverage and the cell size together, so this set cannot tell which matters.
- The fine grid still has 12 N of it, and its air strip hides about 3 N of friction. It is the best of the three, not a reference.
- **For the design:** treat trim, rise and equilibrium drag of the race boat on the working grid as provisional. Drag at a fixed attitude is far less sensitive.

## Diagnosis: finer cells at the lower transom edge (`pep_v10_a0_edge1`)

Working grid and attitude as above, plus one refinement level within 3 mm of the last 80 mm of the bottom and the lowest 30 mm of the transom.
Layer settings and time-step limits are unchanged.

| | Working | `edge1` | Fine `_f` |
|---|---|---|---|
| Cells | 220,451 | 237,895 | 499,840 |
| Drag [N] | 96.2 | 95.6 | 97.5 |
| Lift [N] | 354, not settled | **387**, steady | 401 |
| Moment about the CG, bow up + [N m] | +24.6 | **+10.9** | +2.1 |
| Water fraction, lowest 2 mm of the transom | 0.37 | 0.05 | 0.09 |
| Mean pressure, last 5 mm of the bottom [kPa] | -5.4 | -3.7 | -2.9 |
| Transom layer coverage | 29 % | 85 % | 67 % |
| Lift with the suction clipped at zero (`edge_clip.py`) [N] | 383 | 411 | 414 |
| Moment with the suction clipped [N m] | +4.2 | -5.9 | -6.8 |

(The `edge1` moment is about a CG 3 mm further forward, which lowers it by about 1 N m.)

- **Cell size at the edge is a main cause of the false suction.** On the working grid the water turns up round the edge and wets the lowest part of
  the transom. With finer cells it leaves cleanly, lift settles, and about 70 % of the lift gap to the fine grid closes for 8 % more cells.
- **It is not cured.** The last 5 mm still carry -3.7 kPa, and the fine grid -2.9 kPa.
- **Clipping the suction afterwards is not enough.** It leaves the working grid 30 N below the other two, because the flow further forward
  reacts to the edge as well. `edge1` and the fine grid agree within 1 % once both are clipped.
- Transom layer coverage rose together with the refinement. Tests of the layers alone, in `ROLL_GRID.md`, did not change the lift much, so layers are an unlikely cause.
- Drag at a fixed attitude stays within 2 % throughout.

## Recipe and best estimate at 10 m/s

**Recipe:** pass `edge=1` to `cases.pep` (`--set edge=1` on any `pep_` case). It costs 8 % more cells and 1.7 to 2.1 times the steps per flow-through. Do not
use `edge=2` as it is: on its mesh the layer coverage of the bottom fell from 94 to 51 %, so it was stopped at the start and has no result.

`pep_v10_eq_edge1` is one run with that recipe at the balance predicted for 41.77 kg (CG 0.721 m from the transom, 0.125 m up): trim 3.13 deg, draft 74.9 mm,
225,580 cells, converged at 3.1 flow-throughs. It gave drag 92.9 N, lift 404.8 N and moment -13.8 N m. Balance needs about 388 N and -7.3 N m, so the
prediction was 17 N off in lift. `equilibrium.solve` then moves the balance point by 0.12 deg:

| Balance at 41.77 kg, level taken from | Trim [deg] | Draft at the transom [mm] | Hull drag [N] |
|---|---|---|---|
| Working grid only | 3.36 | 76.4 | 94.3 |
| `pep_v10_a0_edge1` | 3.13 | 74.9 | 92.8 |
| Fine grid `pep_v10_a0_f` | 2.99 | 74.5 | 94.9 |
| **`pep_v10_eq_edge1`, best estimate** | **3.01** | **74.1** | **92.4** |
| the same with its remaining suction clipped | 2.83 | 73.7 | 92.8 |

- **Best estimate: trim 3.0 deg, hull drag 92 N** (bare hull, no appendages, air drag or trim tabs). No run was made at exactly this point.
- All rows use the slopes of the working-grid runs `a0`, `a1`, `a2`, which carry the edge fault. The 17 N miss shows they are not exact.
- Some suction is left: -2.7 kPa over the last 5 mm, about 18 N of lift by clipping.
- Against tank data the recipe improves drag but not trim, see the next section.
- The other speeds (3 to 6 m/s) were run without the recipe. Their lift and trim carry the same doubt, of unknown size.

## The recipe against the tank (`fridsma_slr6_edge1`)

Fridsma hull, speed ratio 6, held at the measured trim and rise, same recipe with its sizes scaled by the beam. 211,413 cells, converged, 1.19 core-hours.

| Held at the tank attitude | Working grid | With the recipe | Fine grid | Tank |
|---|---|---|---|---|
| Drag [N] | 14.06 (-6.9 %) | 14.30 (-5.3 %) | 14.26 (-5.5 %) | 15.10 |
| Lift [N] | 74.08 (+4.0 %) | 75.86 (+6.5 %) | 74.76 (+5.0 %) | 71.23 (weight) |
| Moment about the CG, bow up + [N m] | -1.62 | -2.19 | -1.96 | 0 |
| Water fraction, lowest 2 mm of the transom | not measured | 0.01 | 0.07 | |
| Mean pressure, last 5 mm of the bottom [kPa] | not measured | -0.6 | -0.8 | |
| Bottom with pure air in the wall cells | 4.5 % | 1.4 % | 6.1 % | |

Free to trim and rise, by `equilibrium.solve` with the slopes of `fridsma_slr6`, `_a1`, `_a2` and the level of the run named:

| Level taken from | Trim [deg] | Rise of the CG [mm] | Drag [N] |
|---|---|---|---|
| Working grid at the tank attitude | 4.03 (-8.1 %) | 31.9 (-7.0 %) | 14.10 (-6.7 %) |
| Working grid at its balance, `_eq` | 4.06 (-7.3 %) | 32.2 (-6.0 %) | 14.13 (-6.4 %) |
| **With the recipe** | **3.87 (-11.7 %)** | **31.1 (-9.2 %)** | **14.26 (-5.6 %)** |
| Fine grid | 3.95 (-9.9 %) | 31.4 (-8.4 %) | 14.30 (-5.3 %) |
| Tank | 4.38 | 34.3 | 15.10 |

- **The recipe moves drag about 1 point closer to the tank, and trim and rise 2 to 4 points further away.** Trim now misses the 10 % criterion.
- The fine grid moves the same way. So the false suction was hiding part of another error: the edge fault lifts the bow, and the method without it runs too
  flat. The recipe removes a numerical fault; it does not make the method agree better with the tank.
- The remaining error (0.5 deg too flat, 3 mm too deep) is not caused by the edge, the time step or the grid as far as tested. Reading the tank chart is worth
  about 0.1 deg and 2.3 mm, which could cover most of the rise error but not the trim error.
- The edge matters much less here than on the race boat at 10 m/s: 2 % in lift against 9 %.
- **For the race boat:** the 3.0 deg at 10 m/s may be too low by a similar amount, 0.4 to 0.5 deg if the bias carries over, which is an assumption. That would
  put the trim near Savitsky's porpoising limit of 3.50 deg (`CRUISE_NOTES.md`). Do not take the lower trim as extra margin.
- Speed ratio 4 was not repeated with the recipe.

## First coarse run (Fridsma)

On the mesh with a stray wall of 481 mm2 at the transom edge, the coarse grid gave 113.4 N lift and 18.26 N drag. It is kept as
`cases/fridsma_slr6_c/case_stray_walls.json` and must not be used.
