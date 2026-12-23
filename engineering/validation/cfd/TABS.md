# Trim tabs of the race boat at 10 m/s, CFD against the Savitsky and Brown formula, 23 Dec 2026

**Result: bending the tabs 2 deg down gives 1.9 times the lift and 2.4 times the bow-down moment of the formula used in the motion model.** The tabs are not
weaker than assumed; they are stronger. One attitude, one grid, no tank data for tabs.

The effect is linear in the angle: at 4 deg the ratios are 1.9 and 2.4 again.

## Runs

Half width, edge recipe of `GRID_CHECK.md`, held at the attitude of `pep_v10_eq_edge1`: trim 3.13 deg, draft 74.9 mm. 41.77 kg, CG 0.721 m from the transom
and 0.125 m up. Forces are for both sides.

| | Drag [N] | Lift [N] | Moment about the CG, bow up + [N m] | Cells |
|---|---|---|---|---|
| No tabs, `pep_v10_eq_edge1` | 92.9 | 404.8 | -13.8 | 225,580 |
| Tabs at 0 deg, `pep_v10_tabs0` | 94.9 | 431.5 | -29.4 | 227,391 |
| Tabs at 2 deg, `pep_v10_tabs2` | 97.8 | 478.5 | -57.6 | 227,687 |
| Tabs at 4 deg, `pep_v10_tabs4` | 101.1 | 524.3 | -84.7 | 227,604 |

All converged, no stray walls.

## Against the formula

Savitsky and Brown (1976) as coded in `../seakeeping/planing.py`: lift 0.046 x chord x span x angle x dynamic pressure, acting 0.6 beam ahead of the transom.

| Change | Lift [N] | Moment [N m] | Drag [N] |
|---|---|---|---|
| Formula, 2 deg | +24.6 | -11.5 | +1.6 |
| **CFD, 2 deg minus 0 deg (the bend only)** | **+47.0, ratio 1.9** | **-28.2, ratio 2.4** | **+2.9, ratio 1.8** |
| Formula, 4 deg | +49.2 | -23.1 | +3.7 |
| **CFD, 4 deg minus 0 deg** | **+92.8, ratio 1.9** | **-55.3, ratio 2.4** | **+6.1, ratio 1.7** |
| CFD, 2 deg minus no tabs | +73.7, ratio 3.0 | -43.8, ratio 3.8 | +4.9, ratio 3.1 |
| CFD, 0 deg minus no tabs | +26.7 | -15.6 | +2.0 |

- **What the tab does at the edge:** in the computation it also removes false suction, so the real gain of a 2 deg tab over no tab lies between the "2 deg minus 0 deg"
  and the "2 deg minus no tabs" rows.
- **Use the bend-only rows** for comparison with the formula, and as the lower bound. Without tabs, the last 50 mm of the bottom carry -14 N of false suction (`GRID_CHECK.md`). With tabs, even at 0 deg, that is almost gone,
  because the trailing edge has moved. So most of the step from no tabs to 0 deg is probably a mesh error going away, not an effect of the tab.
- The extra lift from the bend acts 0.12 m ahead of the transom in the CFD, against 0.25 m in the formula. This is why the moment ratio is higher than the lift ratio.
- Only 9 N of the 47 N act on the tab itself. The rest is higher pressure on the bottom, mostly within 200 mm ahead of it.

## Effect on the running trim

`equilibrium.solve`, slopes of the working-grid runs `a0`, `a1`, `a2` (no tabs), level from the run named:

| | Trim [deg] | Draft at the transom [mm] | Hull drag [N] |
|---|---|---|---|
| No tabs | 3.01 | 74.1 | 92.4 |
| Tabs at 0 deg | 2.77 | 73.2 | 94.4 |
| Tabs at 2 deg | 2.35 | 71.7 | 97.5 |
| Tabs at 4 deg | 1.93 | 70.2 | 100.8 |

Each 2 deg of bend lowers the trim by about 0.4 deg and costs about 3 N of drag in balance. Against no tabs, 2 deg costs up to 5 N (part of that is the mesh error); the
design carries 1.6 N. The 4 deg row is an extrapolation by more than 1 deg of trim from its run, so treat it as a trend. The absolute trims carry the bias described in `GRID_CHECK.md`: the method ran 0.5 deg too flat on the
Fridsma hull. No run was made at these balance points.

## What this means for the motion model

- The bow-down moment of the tabs may be about 2.4 times the modelled one. The damping result should be rerun with the tab lift at 1.9 times the formula, acting 0.12 m
  ahead of the transom instead of 0.25 m, before it is relied on. The CFD runs are steady: they say nothing about damping directly.
- A lower running trim also needs a check of bow clearance and of steering at speed.

## Limits

- The plate is 6 mm thick instead of 2 mm, with the extra on its upper side, which is dry. No flange, screws or printed wedge.
- 7 cells along the chord. The meshed lower face follows the 2 deg line within about 0.1 mm (checked on the 2 deg mesh). Wall layers cover 3 % of the tab or less, so friction on it is
  rough; its area is 1 % of the wetted bottom.
- The formula was made for flaps of larger chord compared with the beam; this one has a chord of 5 % of the beam. Its range of validity was not checked in the source.
- No grid study for the tabs.
