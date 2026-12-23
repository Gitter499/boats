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
  401 N and 2.1 N m must be clipped too before this counts as proof. This has since been done:
  clipped, it gives 414 N and -6.8 N m (`GRID_CHECK.md`). So clipping does **not** close the gap: about 30 N remain, because the flow further forward reacts to the edge too.
- **Heeled:** the difference between coarse and fine shrinks from 16.7 to 5 to 7 N in lift and from 1.09 to 0.78 (b) or 0.88 N m (c) in roll moment. So the edge explains most of the
  lift difference but only 20 to 30 % of the roll moment difference. The rest has another cause, probably how the hull sides are wetted.
  The session that ran the working case got -5.32 N m clipped, and with it an uncertainty of 17 or 20 % depending on the clipping method (`ROLL.md`). That is an
  estimate on top of a flow known to be wrong at the edge, so it does not turn the missed limit into a pass.

## What this means

- Use the CFD roll moment at 10 m/s as "restoring, roughly 4 to 6.5 N m at 5 deg", not as a verified number. Do not use the side force.
- The other heeled runs on the working grid may have the same error at the edge. Their surface data should be checked before use.
- Next step: finer cells at the lower transom edge, which remove most of the suction (`GRID_CHECK.md`, `pep_v10_a0_edge1`), then repeat the three grids. The present `edge` option
  marks one side of the boat only, so it needs a second side for heeled runs. More cells alone did not
  help in the heeled runs.
- A later run of the same heeled hull with a refined transom edge and chine (`roll_v10_h5_c0`, cells 1.1 times the working size, see `STRAKES.md`) gives -6.58 N m. The mesh recipe alone moves the result by 16 %,
  which stays inside the 29 % band.
- The design has since grown from 38.1 to 41.8 kg, so this is no longer the running attitude of the current boat.

## Yaw run: 10 m/s, no heel, bow 3 deg to starboard (`roll_v10_h0_y3`)

Working grid only, so there is no grid uncertainty for this case. 439,796 cells, no false wall. Moments about the CG of the current design (0.721 m, 0.125 m).

| | As computed | Suction clipped at zero | Straight fall |
|---|---|---|---|
| Roll moment, + starboard down [N m] | **+12.4** (sd 0.12) | +12.2 | +12.3 |
| Lift [N] | 353.3 | 375.9 | 378.0 |
| Moment, bow up + [N m] | 20.3 | 4.4 | 3.0 |
| Side force, + to starboard [N] | +58.2 (sd 1.0) | not computed | not computed |
| Yaw moment, + bow to starboard [N m] | -7.9 (sd 0.6) | not computed | not computed |
| Drag [N] | 105.9 (sd 0.4) | not computed | not computed |

- **Three degrees of yaw make about twice the roll moment that 5 deg of heel give back** (-5.65 N m on the same grid). The boat is pushed down on the side the bow turns to, so
  inwards in a turn. The yaw moment turns the bow back towards the course. Rudder and strut are not included.
- **Stopped by hand** after 3.8 flow-through times to free the machine; the stop rule was not met. Over the last one the roll moment changed by 0.11 N m, lift by 1.8 N and the yaw moment by 0.5 N m.
- **Doubts:** there is a thin line of dry cells along the keel (1.8 % of the wetted bottom), water on the side towards which the hull slides, and a staircase pattern along the keel and
  chines. The false suction at the transom is present too.

## Same case with 6 deg of yaw (`roll_v10_h0_y6`)

| | 3 deg | 6 deg | Ratio |
|---|---|---|---|
| Roll moment, + starboard down [N m] | +12.4 | **+22.5** (sd 0.2; suction clipped +22.5) | **1.8** |
| Side force, + to starboard [N] | +58.2 | +117.3 (sd 1.5) | 2.0 |
| Yaw moment, + bow to starboard [N m] | -7.9 | -5.1 (sd 0.6) | 0.6 |
| Lift [N] | 353.3 | 357.5 (clipped 383.6) | 1.0 |
| Drag [N] | 105.9 | 112.5 | 1.1 |
| Friction on both side walls [N] | 8.2 | 3.0 | 0.4 |
| Highest wet point above the still water [mm] | 198 | 91 | |

**The roll moment grows slightly less than in proportion: 22.5 N m at 6 deg, not 25.** Same mesh recipe, attitude, CG and weight as the 3 deg run; 440,151 cells, no false wall. Stopped by
hand at 2.6 flow-through times with steady loads: over the last 1.5 the half-flow-through means of the roll moment stayed between 22.4 and 22.6 N m. The water does not leave
the port chine cleanly (port is the side the hull slides towards): over the last 0.2 m the lowest 20 mm of that side wall are fully wet, from 0.2 to 0.4 m 85 % of them, and water reaches up to 83 mm
above the chine; ahead of 0.4 m the wall is nearly dry. To starboard it is mostly clean, with about 30 % of the lowest 20 mm wet over the last 0.4 m and nothing more than 9 mm above the chine. **The two runs do
not show the same flow on the side walls:** at 3 deg the walls carry more than twice the friction and the water climbs twice as high. So the ratio of 1.8 mixes the effect of the angle
with that difference, and the 3 deg value is the more doubtful of the two. Dry cells along the keel are down to 0.2 % of the bottom (1.8 % at 3 deg). The false suction at the
transom is still there (lift +26 N when clipped) but does not touch the roll moment. Working grid only, no grid uncertainty.

## Heel and yaw together: 10 m/s, 10 deg heel to starboard, bow 3 deg to starboard (`roll_v10_h10_y3`)

**The inward push of the yaw does not fade to a third: about 70 % of it is left at 10 deg of heel (+8.9 N m against +12.4 N m upright).** Same attitude, CG (0.721 m, 0.125 m), mesh recipe and solver settings as
`roll_v10_h10`; 441,604 cells against 442,111, no false wall. Stop rule met at 3.0 flow-through times; the roll moment stayed between -1.40 and -1.47 N m in every half flow-through from 0.6 on.
Body axes, about the CG.

| | Heel 10, yaw 3 | Heel 10, no yaw | **Change by yaw** | Change by yaw, upright |
|---|---|---|---|---|
| **Roll moment, + starboard down [N m]** | **-1.45** (sd 0.10) | -10.36 | **+8.9** | +12.3 |
| Side force, + to starboard [N] | +3.0 (sd 0.5) | -45.0 | +48.0 | +57.7 |
| Yaw moment, + bow to starboard [N m] | -13.7 (sd 0.2) | -15.5 | +1.8 | -7.7 |
| Lift [N] | 418.9 (sd 2.3) | 363.2 | +55.7 | +9.8 |
| Moment, bow up + [N m] | 13.8 | 37.4 | -23.7 | -9.0 |
| Drag [N] | 102.6 | 94.4 | +8.2 | +8.3 |
| Side-wall friction (`side` patch) [N] | 1.2 | 0.7 | +0.5 | +4.4 |

(Upright changes are `roll_v10_h0_y3` minus `roll_v10_h0`. The latter is about a CG 3 mm aft and 1 mm higher, which hardly matters for roll.) The boat still has a small restoring moment, but the yaw has
cancelled 86 % of it. A straight line between the two yawed runs puts the balance at about 9 deg of heel for a steady 3 deg of yaw; the points between were not run. What to trust: the flow is
cleaner than in the upright yaw run (water leaves both sides, dry patches 0.4 %), but this is one grid, and the roll moment at 5 deg of heel had a 29 % grid uncertainty on it. Clipping the false suction at the
transom gives -1.1 (clipped at zero) or -1.0 N m (straight fall); `roll_v10_h10` was not clipped here, so there is no clipped difference. The hull is held: with yaw the lift is 56 N higher, so a free
boat would rise and change these loads. One heel angle, one yaw angle, one speed; rudder and strut are not included. Both runs carry the stored weight of 41.77 kg, not 38.1 kg; it only enters the stop rule.
