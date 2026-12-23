# Grid check of the planing cases (loose settings, corrected mesh), 23 Dec 2026

**Unfinished:** the 10 m/s race-boat grids are running. The Fridsma part below is complete.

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

A clean answer would need the three grids with the strict settings: about 1.5, 1.8 (done) and 5 to 6 core-hours.

## First coarse run

On the mesh with a stray wall of 481 mm2 at the transom edge, the coarse grid gave 113.4 N lift and 18.26 N drag. It is kept as
`cases/fridsma_slr6_c/case_stray_walls.json` and must not be used.
