# Grid check: `fridsma_slr6` on three grids (loose settings, corrected mesh), 23 Dec 2026

**Unfinished:** the fine grid is still running. The 10 m/s race-boat grids come after it.

| | Coarse `_c` | Working | Fine `_f` | Tank |
|---|---|---|---|---|
| Cells | 90,538 | 195,481 | running | |
| Drag [N] | 13.86 | 14.06 | | 15.10 |
| of which pressure / friction [N] | 6.14 / 7.72 | 6.08 / 7.98 | | |
| Lift [N] | 74.51 | 74.08 | | 71.23 (weight) |
| Moment about the CG, bow up + [N m] | -1.411 | -1.622 | | 0 |
| Bottom with pure air in the wall cells | 0.3 % | 4.5 % | | |

From the coarse to the working grid, drag changes by +1.5 % and lift by -0.6 %.

The first coarse run, on the mesh with a stray wall of 481 mm2 at the transom edge, gave 113.4 N lift and 18.26 N drag. It is kept as
`case_stray_walls.json` and must not be used.
