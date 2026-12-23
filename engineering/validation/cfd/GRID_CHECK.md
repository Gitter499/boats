# Grid check: `fridsma_slr6` on three grids (loose settings), 23 Dec 2026

**Unfinished and superseded:** the numbers below come from the planing mesh with stray walls at the transom edge (PILOT.md, 23 Dec). The coarse
case is kept as `case_stray_walls.json`. Coarse and fine are being run on the corrected mesh.

| | Coarse `_c` | Working | Fine `_f` | Tank |
|---|---|---|---|---|
| Cells | 90,183 | 194,785 | running | |
| Drag [N] | 18.26 | 14.68 | | 15.10 |
| of which pressure / friction [N] | 10.73 / 7.53 | 6.74 / 7.95 | | |
| Lift [N] | 113.4 | 79.8 | | 71.2 (weight) |
| Moment about the CG [N m] | -13.57 | -3.49 | | 0 |

## The coarse grid is not usable for this case

It converged, but it has a false high-pressure patch on the bottom at the transom edge, where the pressure should fall to that of the air.
Pressure on the bottom, integrated by distance from the transom (both sides; the strict run stands in for the working grid because its
surface data are on this machine, and its lift is within 0.1 %):

| Distance from the transom | Coarse: lift, mean pressure | Working grid, strict: lift, mean pressure |
|---|---|---|
| under 10 mm | 4.2 N, about 2,200 Pa | 0.2 N, about 90 Pa |
| 10 to 50 mm | 16.3 N, about 1,800 Pa | 2.7 N, about 300 Pa |
| 50 to 100 mm | 10.3 N, 910 Pa | 4.5 N, 385 Pa |
| rest of the bottom | 82.9 N | 73.0 N |

- About 23 N of the 34 N extra lift comes from the last 100 mm. The error is local to the transom edge, so it is not the smooth
  grid error that the Celik GCI formula assumes. **Do not quote a GCI from a set that includes this coarse grid.** `--collect` computes one
  automatically as soon as the fine case exists.
- The transom face is dry on both grids, but its lower part carries several hundred Pa on the coarse grid.
- Cause: the stray wall under the transom edge described in PILOT.md.
