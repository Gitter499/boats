# Roll check: heeled and full-width runs against tank data, 23 Dec 2026

**Verdict: both cases pass every limit in STATUS.md, but this does not prove the roll moment.** The full-width set-up is sound. The heeled prism has the
right lift, but its side force, yaw moment and roll moment are all too small (13, 22 and 29 %). A coarser grid gives nearly the same roll moment (27 % too small),
so the cell size does not explain the gap. The cause is not known; scatter in the readings is one possibility.

## Heeled prism, `naca_h15`

NACA TN 4187 (1958), table I(f): 20 deg deadrise, 6 deg trim, 15 deg heel, speed coefficient 14, held at the measured draft. Measured values are the mean of
four readings. Body axes, divided by 0.5 rho V^2 b^2 (moments: b^3). Yaw moment about the transom, roll moment about the keel.

| Coefficient | Measured | Computed | Difference | Allowed difference | |
|---|---|---|---|---|---|
| Lift | 0.1250 | 0.1277 | +2 % | 0.0125 | pass |
| Side force | -0.0129 | -0.0112 | -13 % | 0.0035 | pass |
| Yaw moment | -0.0586 | -0.0459 | -22 % | 0.0138 | pass, narrowly (0.0127) |
| Roll moment | -0.0139 | -0.0099 | -29 % | 0.0059 | pass |

- The roll moment limit is wide because the four readings scatter from -0.0062 to -0.0174. The simple formulas pass it too: strip model -0.0099, Lewandowski
  -0.0121. So this test cannot tell the CFD from the formulas.
- Forces are steady: converged after 3.3 flow-through times, roll moment drift 0.1 % over the last one.
- **Staircase pattern, strong.** The lowered side lies only 5 deg from the grid planes across the hull. Its pressure varies in stripes by about 80 % of its own mean. The hull
  surface itself is accurate there (0.3 deg). The roll moment is the small difference of two large parts (dynamic pressure on the bottom: about -0.130 and
  +0.071 N m), so a 5 % error on the lowered side alone would change it by about 11 %.
- **Air streaks** cover 5 % of the bottom, on the raised side. Estimated missing friction: 0.09 N of 1.75 N.
- **Mesh:** 694,027 cells, no false wall. More than the 430,000 of the race boat because this model is longer in beams, at the same cells per beam. Wall layers are
  poor (66 % of the intended thickness on the bottom, against 93 % on the Fridsma prism), and the largest face skewness is 12.

### Same case on a coarser grid, `naca_h15_c` (extra run, no limit set beforehand)

Cells 1.25 times as large: 391,227 instead of 694,027. Converged after 3.3 flow-through times, no false wall.

| Coefficient | Measured | Coarse | Working | Working against coarse |
|---|---|---|---|---|
| Lift | 0.1250 | 0.1257 | 0.1277 | +2 % |
| Side force | -0.0129 | -0.0124 | -0.0112 | -10 % |
| Yaw moment | -0.0586 | -0.0502 | -0.0459 | -9 % |
| Roll moment | -0.0139 | -0.0102 | -0.0099 | -3 % |

- The roll moment hardly depends on the cell size. The staircase pattern is on both grids and equally strong, so an error that both share is not ruled out.
- Side force and yaw moment move away from the measurement on the finer grid. The air streaks also differ (5 % of the bottom on the working grid, 0.9 % on the coarse one).
  Two grids do not give a grid uncertainty.
- Not run: the strict solver settings (`naca_h15_co5`). Whether they change these loads is open.

## Full against half width, `fridsma_slr6_full`

| | Full | Half | Difference | Limit | |
|---|---|---|---|---|---|
| Drag [N] | 14.21 | 14.06 | +1.1 % | 2 % | pass |
| Lift [N] | 74.36 | 74.08 | +0.4 % | 2 % | pass |
| Roll moment / (weight x beam) | -0.0002 | 0 by symmetry | | 0.002 | pass |

- Side force is 0.06 % of the weight. Converged after 3.0 flow-through times; the pressure pattern is weak and symmetric, with no air strip (0.4 % of the bottom, against 4.5 % in
  the half-width run, which explains most of the drag difference).
- **The first attempt failed** and was not counted: a sliver cell at the pointed, dry bow tip made the air there blow up at step 8. The wall layers were taken off the last
  0.35 beams of the bow, in this case only. Hull surface, wetted grid and solver limits are unchanged. So the full and half runs differ in the grid at the dry
  bow tip as well as in the width. Mesh: 389,182 cells, no false wall.

## Race boat, heeled at 10 m/s: the 5 deg result is doubtful

`roll_v10_h10` (10 deg) is a clean run: roll moment -10.36 N m, stiffness 59.6 N m/rad after subtracting the unheeled run (strip model 56.1, Lewandowski 85.4). Steady,
weak staircase pattern, no air strip. Its lift is 363 N, 11 % below the weight, because the hull is held at the attitude from Savitsky's formula. It has not been run on other grids.

At 5 deg the runs do not show the same flow. On the working grid, water stays attached to the lowered side wall near the stern, with high pressure there.

| Run at 5 deg | Side-wall friction [N] | Side force [N] | Roll moment [N m] | Stiffness [N m/rad] |
|---|---|---|---|---|
| Coarse grid | 5.3 (raised side wetted) | -34.6 | -6.34 | 73.1 |
| Working grid | 13.8 | -9.9 | -5.65 | 65.1 |
| Fine grid | 3.0 | -12.6 | -5.25 | 60.5 |
| Working grid, strict solver settings, **not converged** | 16.2 | -20.6 | -6.51 | 75.0 |

Stiffness is after subtracting the unheeled run at the working grid and loose settings, which gives 0.4 N m/rad.

- **The strict settings do not remove the water from the side wall**, so the loose settings are not its cause. The cause is not known.
- The strict run was stopped by hand at 3.4 flow-through times, when the machine time ran out. Its roll moment still moved between -6.3 and -6.7 N m over the last 1.5.
- The four runs span 60 to 75 N m/rad. A grid uncertainty computed from the three grids is not meaningful, even if it is below 20 %, because the grids do not show the same flow.
- `roll_v8_h5` also has high side-wall friction (10.1 N) and needs the same look.
