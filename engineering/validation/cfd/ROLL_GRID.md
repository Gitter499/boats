# Grid check of the roll moment: race boat, 10 m/s, 5 deg heel, 23 Dec 2026

**Result: the limit is missed.** The estimated grid uncertainty of the roll moment is 29 % on the working grid and 22 % on the fine grid. The limit in
`STATUS.md` is 20 %. The boat has a restoring moment on all three grids, but its size depends on the mesh.

Same attitude (trim 2.96 deg, draft 76.1 mm) and solver settings in all runs. Moments about the centre of gravity (CG) of the 38.1 kg design, body axes.
Brackets: standard deviation over the last flow-through time.

| | Coarse `_c` | Working | Fine `_f` | Uncertainty, working | Uncertainty, fine |
|---|---|---|---|---|---|
| Cells | 247,836 | 439,578 | 754,147 | | |
| Cell size, relative | 1.21 | 1 | 0.84 | | |
| **Roll moment [N m]** | **-6.34** (0.07) | **-5.65** (0.10) | **-5.25** (0.21) | **29 %** | **22 %** |
| Roll moment / heel angle [N m/rad] | -73 | -65 | -60 | | |
| Lift [N] | 354.7 (0.8) | 351.5 (1.2) | 338.0 (5.3) | 16 % | 11 % |
| Side force, + to starboard [N] | -34.6 (0.8) | -9.9 (0.5) | -12.6 (1.9) | not converging | not converging |
| Moment, bow up + [N m] | 27.0 (0.3) | 27.0 (0.7) | 37.2 (1.4) | not converging | not converging |
| Drag [N] | 95.6 (0.2) | 108.0 (0.1) | 102.2 (1.0) | not converging | not converging |
| False wall at the transom [mm2] | 0 | 0 | 0 | | |

Uncertainty: grid convergence index of Celik et al. (2008) from `collect.py`, cell size = cells^(-1/3), order limited to 2 (observed 2.6 for the roll moment,
8.5 for lift).

The fine grid with its band is -5.2 +- 1.2 N m. The two formulas give -4.1 (strip model) and -7.5 N m (Lewandowski). The strip model lies
right on the edge of the band and Lewandowski is outside. **This is no proof against Lewandowski**, because the error below is not part of the band.
Without heel the working grid gives +0.04 N m (sd 0.11), so the mesh makes almost no roll moment of its own there.

## Why the band cannot be trusted either

The formula assumes the same flow on every grid, with an error that shrinks smoothly. That is not the case here.

1. **Water sticks to different parts of the hull sides.** Coarse: mostly the raised side. Working: a large area of the lowered side.
   Fine: smaller patches on the lowered side. This is a likely reason for the jumps in side force and friction. See the three `flow.png`.
2. **False suction at the transom edge.** Pressure on the bottom should fall to that of the air at the edge. Instead it averages about -5,300 Pa (coarse) and
   -6,900 Pa (fine) between 2 and 4 mm from the transom, with single cells on the fine grid down to -62,000 Pa. The last 100 mm of the bottom carry -22 N and -36 N.
   This accounts for most of the lift lost from coarse to fine and for the higher bow-up moment. The same strip carries -0.6 N m (coarse) and
   -0.2 N m (fine) of roll moment. What a clean edge would give there is not known. Surface data of the working run are not on this machine.

Other checks of the pictures:

- **Forces:** all three runs met the stop rule. The fine run still fluctuates; averages over half a flow-through time range from -5.2 to -5.5 N m.
- **Staircase pattern along the keel:** strong on the coarse grid, a narrow line on the finer ones. On the coarse and fine grids the mean pressure per 20 mm strip
  passes through it fairly smoothly, and those strips lie close to the CG line. It does not look like the main error, but it was not isolated.
- **Strip of air along the bottom:** none seen; dry patches are 0.3 to 0.6 % of the wetted bottom.
- **`checkMesh`:** fails on 19 (coarse) and 33 (fine) highly skewed faces, up to 6.1 and 8.7.

## Tests of the suction at the transom edge

Upright race boat, attitude of `pep_v10_a0`, half width, coarse grid. Raw results are not in `cases/`. One change per run:

| | Layer coverage of the transom | Lift [N] | Moment, bow up + [N m] | Mean pressure 2 to 4 mm from the transom [Pa] |
|---|---|---|---|---|
| `pep_v10_a0_c`, for comparison | 10 % | 352.4 | 23.5 | not measured here |
| No layers on the transom | none | 360.2 | 19.3 | -6,270 |
| Three layers requested | 76 % | 350.4 | 24.8 | -6,830 |
| Finer transom faces | 88 % | 363.1 | 17.3 | -5,690 |
| Courant 5, tight pressure solver | 10 % | 355.8 | 22.7 | -7,130 |
| `pep_v10_a0_f` (fine grid), for comparison | 66 % | 401.0 | 2.1 | not measured here |

Moments of the four tests are shifted to the CG of the 38.1 kg design; its 1 mm change in height is ignored.

**None of these cures it.** Transom layers, transom face size and time step are not the main cause on the coarse grid.
The likely mechanism, not proven: water turns up around the sharp edge instead of leaving it cleanly. The lowest 2 mm of the transom are partly wet in every run
looked at. In the upright grid series, figures from the session that ran it, the water fraction there is 0.66, 0.37 and 0.09 (coarse to fine), while the
pressure on the last 5 mm of the bottom goes from -5.9 to -5.4 to -2.9 kPa. The fine heeled run does not follow this trend: it is wet (0.59) and has the strongest suction.

## How much of the gap is the suction? A bracket from finished runs

`edge_clip.py` changes only the pressure on the last 100 mm of the bottom, from the last surface snapshot: (b) suction clipped at zero, (c) a straight
fall from the value at 100 mm to zero at the edge. It is an estimate, not a flow solution: the flow further forward does not react.

| Run | Lift (a) as computed / (b) / (c) [N] | Moment, bow up + (a) / (b) / (c) [N m] | Roll moment (a) / (b) / (c) [N m] |
|---|---|---|---|
| Upright, coarse, strict limits | 355.8 / 385.1 / 387.9 | 21.7 / 1.0 / -1.0 | |
| Upright, coarse, three layers | 350.4 / 381.0 / 383.5 | 23.8 / 2.1 / 0.5 | |
| Upright, coarse, no transom layers | 360.2 / 385.7 / 388.1 | 18.3 / 0.2 / -1.4 | |
| Upright, coarse, finer transom faces | 363.1 / 386.3 / 388.7 | 16.2 / -0.3 / -1.9 | |
| Heeled 5 deg, coarse `_c` | 354.7 / 379.3 / 383.0 | 27.0 / 9.5 / 7.0 | -6.34 / -5.88 / -5.98 |
| Heeled 5 deg, fine `_f` | 338.0 / 374.3 / 376.2 | 37.2 / 11.9 / 10.7 | -5.25 / -5.10 / -5.10 |

Upright moments are about the CG of the current design (about 1 N m lower than about the old one).

- **Upright:** the four coarse runs agree far better after clipping (lift within 5 N instead of 13 N). Their moment comes close to that of `pep_v10_a0_f` (2.1 N m).
  Their lift closes about two thirds of the gap to its 401 N; 13 to 20 N remain. The fine run has some suction of its own, so its
  401 N and 2.1 N m must be clipped too before this counts as proof. **Still missing:** `pep_v10_a0`, `_a0_c` and `_a0_f`, whose surface data are on other machines.
- **Heeled:** the difference between coarse and fine shrinks from 16.7 to 5 to 7 N in lift and from 1.09 to 0.78 (b) or 0.88 N m (c) in roll moment. So the edge explains most of the
  lift difference but only 20 to 30 % of the roll moment difference. The rest has another cause, probably how the hull sides are wetted.
  No new uncertainty can be given without the working run.

## What this means

- Use the CFD roll moment at 10 m/s as "restoring, roughly 4 to 6.5 N m at 5 deg", not as a verified number. Do not use the side force.
- The other heeled runs on the working grid may have the same error at the edge. Their surface data should be checked before use.
- Next step: cure the edge first (local refinement of the bottom at the edge is being tested in another session), then repeat the three grids. More cells alone did not
  help in the heeled runs.
- The design has since grown from 38.1 to 41.8 kg, so this is no longer the running attitude of the current boat.
