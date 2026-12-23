# Strakes and chine flats on the race boat at 10 m/s, 23 Dec 2026

## Horizontal chine flats

**Upright result: promising, small gain.** At the same trim and draft the flats add 40 to 57 N of lift (10 to 15 %) for about 0.6 N of drag. Rebalanced for the weight of the boat,
that means about 0.2 to 0.3 deg less trim and 2 to 2.4 N (2 to 3 %) less hull drag. The drag gain is smaller than the known error of the method (up to 7 % against tank data), so
only the lift gain is a firm trend.

Geometry (`chine_flats.py`, the design is not changed): flats 15 mm wide, level across the boat, along the whole chine. The total chine beam stays 0.42 m, so the V part ends at 195 mm from the
centreline instead of 210, and the chine is 5.5 mm lower. Towards the bow the flat narrows with the hull.

| 10 m/s, trim 3.00 deg, draft 75.0 mm, CG 0.721 / 0.125 m | Flats (`pep_v10_c1`) | Plain hull, from `pep_v10_a0_edge1` | Plain hull, from `pep_v10_eq_edge1` |
|---|---|---|---|
| Lift [N] | **436.4** | 379.4 | 396.3 |
| Drag [N] | **94.4** | 93.7 | 93.8 |
| Difference in moment, flats minus plain (- is bow down) [N m] | | -13.1 | -6.7 |
| At balance for 41.77 kg: trim [deg] | **2.80** | 3.13 | 3.01 |
| At balance: draft at the transom [mm] | **71.6** | 74.9 | 74.1 |
| At balance: hull drag [N] | **90.4** | 92.8 | 92.4 |

The plain hull was not run at exactly this attitude. Its values come from two runs with the same refined transom edge, moved here with the slopes of `pep_v10_a0`, `_a1` and `_a2`.
Going from one of these runs to the other, the slopes miss the lift by 17 N, which is the difference between the two columns.

- **Run quality:** converged after 3.0 flow-through times, 274,515 cells, no false wall, 0.2 % dry patches. The flat has about five faces across its width and is level in the mesh. `checkMesh` fails on 34 highly skewed faces (largest 7.1).
- **False suction at the transom:** reduced, not gone. The last 100 mm of the bottom carry -12.6 N (`pep_v10_a0_edge1`: -19.5 N), so a few newtons of the gain come from this. With the suction clipped at zero the flats
  give 454.6 N and -22.6 N m, against 411.0 N for `pep_v10_a0_edge1` at its own attitude.
- **Mesh difference:** cells along the chine are one level finer than in the plain runs. That effect was not separated.
- **Not looked at:** waves, slamming loads on the flats, turning, building effort.

### Heeled 5 deg: does the flat make the boat stiffer in roll?

**Not shown. At this attitude the flats change the roll moment by +4 % (-6.81 against -6.58 N m), far less than the grid uncertainty of about 20 to 30 %.** They do add 56 N of lift, and the
water leaves both chines cleanly instead of clinging to the hull side. Do not count on the flats to replace the roll damper.

Both runs: full width, 10 m/s, trim 2.96 deg, draft 76.1 mm, heeled about 0.718 / 0.126 m, same mesh recipe (refined transom edge and chine band on both sides, cells 1.1 times the working size).

| | Flats (`roll_v10_h5_c2`) | Plain hull (`roll_v10_h5_c0`) |
|---|---|---|
| Cells | 423,289 | 423,791 |
| **Roll moment [N m]** | **-6.81** (sd 0.17) | **-6.58** (sd 0.04) |
| Roll moment, bottom only [N m] | -6.78 | -6.64 |
| Roll moment / heel angle [N m/rad] | -78 | -75 |
| Lift [N] | 422.3 | 366.2 |
| Drag [N] | 93.3 | 101.7 |
| of which friction [N] | 65.7 | 74.8 |
| Friction on the side walls [N] | 0.3 | 7.0 |
| Side force on the side walls, + to starboard [N] | 0.4 | -9.6 |
| Moment, bow up + [N m] | 14.9 | 22.2 |
| Roll moment early in the run (0.6 to 1.05 flow-through times) [N m] | -6.80 | -5.65 |
| Roll moment with the suction clipped at zero [N m] | -6.60 | not available |

- **The plain hull changes its flow during the run.** Up to about one flow-through time its roll moment is -5.65 N m. Then lift falls, friction rises and the moment settles at -6.58 N m. The side force on the
  hull side changes at the same time, and the friction there (7.0 N) shows that water clings to it, as in the earlier heeled runs. On the bottom alone the difference between the hulls is 2 %. If a real plain hull threw the water clear, the flats could be worth nearer 20 %. This pair cannot tell.
- **Do not use the drag difference.** 6.7 of the 8.4 N are friction of the water clinging to the side of the plain hull, which differs from grid to grid. For drag see the upright pair.
- **Compared at the same attitude, not the same weight.** The flats lift 15 % more, so a boat with flats rides higher and flatter. Its stiffness there was not computed.
- **`roll_v10_h5_c0` did not end normally.** It was killed at a time limit of the calling job, not by the solver, after 3.09 flow-through times. The stop rule was not met. The last flow-through time is steady (both halves -6.58 N m),
  but there are no surface data: no `flow.png`, no clipped values, and the wetting described above is inferred from the forces.
- **The mesh alone matters more than the flats:** the plain hull gives -5.65 N m on the old recipe (`roll_v10_h5`) and -6.58 N m on this one, 16 % apart.
- `roll_v10_h5_c2`: converged after 3.0 flow-through times, no false wall, 0.3 % dry patches, a clear staircase pattern in the pressure near the lowered chine. The note "5.5 mm below the transom edge" in its log is
  the flat itself, which sits that much lower than the plain chine.

**For the design:** flats look worth having for lift, lower trim and dry sides. Before relying on them for roll, run both hulls at their own balance and on a second grid.

## One and two pairs of spray strakes: drag, upright

**Result: small. One pair saves about 0.6 N (0.7 %) of the 92 N hull drag at 10 m/s, two pairs about 2 N (2 %).** Both are below the known error of the method (up to 7 % against tank data), and finer cells
along the strake lines alone move the drag of the plain hull by about as much as two pairs do. So the direction is likely, the size is not proven. For drag alone, one pair is hardly worth building.

Geometry (`strakes.py`, the design is not changed): triangles 12 mm wide and about 4.4 mm deep, flat below and vertical outside, centred at y = 105 mm and ending square at x = 1.02 m (one pair), plus a second pair at 155 mm
ending at 0.80 m. They start at x = 1.40 m, not at the stem; the bottom there is dry upright. Fixed trim 3.00 deg, draft 75.0 mm, CG 0.721 / 0.125 m, half width, refined transom edge. All three
runs have the same finer cells along both strake lines.

| Both sides, mean from 1.65 to 2.65 flow-through times | None `_v0` | One pair `_v1` | Two pairs `_v2`, **unfinished** |
|---|---|---|---|
| Drag [N] | 91.65 | 91.14 | 89.49 |
| of which pressure [N] | 25.11 | 25.56 | 25.44 |
| of which friction [N] | 66.53 | 65.58 | 64.05 |
| of which on the strakes: pressure / friction [N] | | 0.45 / 0.36 | 0.61 / 0.94 |
| Lift [N] | 393.0 | 394.0 | 390.5 |
| Moment about the CG, bow up + [N m] | -3.7 | -3.5 | -1.2 |
| Wetted area, bottom and strakes [m2] | 0.499 | 0.488 | 0.473 |
| **Change of drag at the same attitude [N]** | | **-0.5** | **-2.2** |
| **Change of drag at equal lift, by draft / by trim [N]** | | **-0.7 / -0.6** | **-1.8 / -2.0** |
| Change of drag at equal lift and moment [N] | | -0.6 | -2.3 |
| Lift with the transom suction clipped [N] | 413 | 413 | not available |

The corrections to equal lift use the slopes of `pep_v10_a0`, `_a1` and `_a2`. Those are from the grid without the refined edge, and `_a0` did not settle; the corrections themselves are at most 0.4 N.

| Finished runs, last surface output | None `_v0` | One pair `_v1` |
|---|---|---|
| Behind the stagnation line: wetted area [m2] / friction [N] | 0.438 / 57.3 | 0.438 / 57.3 |
| Ahead of it (spray area): wetted area [m2] / friction [N] | 0.067 / 8.5 | 0.056 / 7.5 |

- **What the strakes do:** in `_v1` the strake turns the spray off and keeps a piece of the bottom outboard of it dry, but the outer part of the spray area still gets wet. The strake's own pressure drag takes back about
  half of the friction saved. The spray area starts 20 mm ahead of the pressure peak of `_v0`, a straight line from x = 1.41 m at the keel to 0.50 m at the chine; the same line is used for both runs.
- **How much spray friction the bare run contains:** about 8.5 N, against an estimate of 10 to 16 N from the lead session. So 15 to 47 % of it may be missing. The spray sheet is thinner than the
  cells, so its thickness, break-up and how it leaves the strake are not to be trusted. If the savings grew in proportion, they would be 1.2 to 1.9 times larger; that is an assumption.
- **The mesh matters as much as the strakes.** `_v0` has 91.7 N; the same plain hull without the finer bands has 93.7 to 93.8 N at this attitude (table of the chine flats above, moved with slopes). The bands are
  the same in all three runs here, so the comparison is fair, but on another grid it may come out differently. No second grid was run.
- **Wall layers differ:** they reach 90 % of the target thickness on the bottom of `_v0`, 79 % in `_v1` and 78 % in `_v2`, and only 34 and 26 % on the strakes. Part of the friction difference may come from this.
- **Run quality:** `_v1` converged at 3.02 flow-through times. `_v0` hit a time limit at 2.99 but is steady. In all three, drag stays within 0.1 N and lift within 2 N over the window. 302,867, 273,774 and 257,821 cells;
  `checkMesh` fails on 16, 35 and 35 highly skewed faces (largest 7.6).
- **`_v2` was stopped from outside** at 2.65 flow-through times by a time limit on the command, not by the solver, before it wrote any surface data. There is no picture, no spray split and no clipped lift, and nobody has seen
  whether the second pair works as intended. Its forces are in `cases/pep_v10_strake_v2/partial.json`.
- **Not looked at here:** waves, spray over the deck, porpoising, turning, building effort. For roll see the next section.

## One pair of spray strakes: roll stiffness at 5 deg heel

**Result: at 5 deg heel and 10 m/s the strakes increase the righting moment, by 1.0 to 1.8 N m on 5.2 to 5.6 N m (about 20 to 35 %).** Confirmed: the strake run was repeated to 3.5 flow-through
times, converged, and gives the same gain as the first run, which was stopped at 1.5. The attitude was held fixed and this is the coarser grid, so the size is still an indication.

Matched pair `roll_v10_h5_strake_v1` (strakes) and `_v0` (none): full width, trim 2.96 deg, draft 76.1 mm, CG 0.718 / 0.126 m, as in `roll_v10_h5`. Both have the same finer cells along the
strake line. The `roll_v10_h5` mesh itself has only two cells across a 12 mm strake, too few to shape it. In the finer mesh the strakes have their design depth (4.37 mm).
Mean from 2.5 to 3.0 flow-through times for both; +- is the standard deviation in that window. A negative roll moment rights the boat.

| | No strakes `_v0` | Strakes `_v1` | Change |
|---|---|---|---|
| Roll moment, total [N m] | -5.62 +- 0.11 | -6.93 +- 0.13 | **-1.31** (23 %) |
| Roll moment, bottom and strakes only [N m] | -5.18 | -6.94 | **-1.76** (34 %) |
| Roll moment, total, transom suction clipped [N m] | -5.33 | -6.28 | **-0.95** (18 %) |
| Lift [N] | 352.8 +- 1.4 | 372.9 +- 1.9 | +20 |
| Trim moment, bow up + [N m] | 26.4 +- 0.8 | 21.8 +- 1.0 | -4.6 |
| Drag [N] | 108.5 | 91.2 | -17.3, **do not use, see below** |
| Friction on the side walls [N] | 14.3, water clings | 1.1, water lets go | -13.1 |

- **No late change:** another plain heeled run changed its roll moment late, when water began to cling to the side wall. That does not happen here. With strakes the water clings briefly at 0.5 to
  0.75 flow-through times (7 N of side friction), lets go by 1.0 and stays off to the end. From 1.0 to 3.5 the roll moment stays between -6.83 and -6.98 N m (means over a quarter flow-through).
- **The side wall differs, so the total roll moments cannot be compared directly.** Without strakes the water clings to the lowered side wall near the stern; with them it lets go. Use the
  bottom-only row. On the fine grid the plain hull has only 3.0 N of side friction, so most of the drag "gain" is an error of this grid and not a benefit of the strakes.
- **Smallest difference to trust: about 0.3 N m** (two standard deviations). The finer cells alone change the roll moment by 0.04 N m (`_v0` against `roll_v10_h5`: -5.60, -5.65).
  This covers scatter only, not errors that both runs share. The absolute roll moment has a grid uncertainty of 29 %.
- **Which strake is wet:** both, in part. The lowered (starboard) one is wet from its aft end at x = 1.02 m to about 1.2 m, the raised one to about 1.1 m. The cut front end at 1.40 m is dry.
- **Dry streak:** behind the lowered strake the bottom stays dry to the transom. The plain hull has no such streak, so the strake causes it, but this method also makes false air strips
  elsewhere, so its extent is uncertain. It takes part in the change of roll moment and removes about 4 N of friction.
- **Fixed attitude:** with 20 N more lift the free boat would ride higher and lose part of the gain. Per newton of lift the righting moment rises by 17 % (total).
- **Run quality:** `_v1` converged at 3.5 flow-through times, `_v0` at 3.1; no false wall below the transom in either. Strake wall layers cover only 25 % of their target thickness, so strake
  friction is rough.
- **Next step, if the design depends on this:** the same pair on the fine grid, run to 3 flow-through times.

## One pair of spray strakes: roll moment when the boat slides sideways

**Strakes slightly reduce the push into the turn at 3 deg of yaw: from 12.7 to 11.4 N m, about 10 %.** They showed no tendency to trip the boat in this one condition.

Matched pair `roll_v10_h0_y3_strake_v1` (strakes) and `_v0` (none): 10 m/s, no heel, bow 3 deg to starboard, attitude, CG (0.721 / 0.125 m) and weight of `roll_v10_h0_y3`, same finer cells along
the strake line. Mean from 1.0 to 1.5 flow-through times for both; +- is the standard deviation in that window. Body axes; a positive roll moment lowers starboard, the inside of the turn.

| | No strakes `_v0` | Strakes `_v1` | Change |
|---|---|---|---|
| Roll moment, total [N m] | +12.70 +- 0.07 | +11.41 +- 0.15 | **-1.29** |
| Roll moment, bottom and strakes only [N m] | +12.14 | +11.08 | **-1.06** |
| Roll moment, total, transom suction clipped [N m] | +12.51 | +11.28 | **-1.23** |
| Side force, + to starboard [N] | +68.7 +- 0.9 | +55.0 +- 2.9 | -14 |
| of which bottom and strakes [N] | +60.0 | +57.4 | -2.6 |
| Yaw moment, + turns the bow to starboard [N m] | -8.1 +- 0.4 | -2.8 +- 0.6 | +5.2, see below |
| of which bottom and strakes [N m] | -3.6 | -2.8 | +0.8 |
| Friction on the side walls [N] | 2.6 | 2.3 | -0.3 |
| Lift [N] | 352.4 +- 2.6 | 367.1 +- 1.9 | +15 |
| Drag [N] | 99.6 | 97.6 | -2.0 |

- **Comparable this time:** side-wall friction is nearly the same, so the total roll moments can be compared, and the bottom-only values agree with them.
- **Smallest difference to trust: about 0.5 N m.** `_v0` moved by 0.2 N m after the window, and the finer cells alone change the roll moment by about 0.3 N m (`_v0` against `roll_v10_h0_y3`:
  12.70, 12.37). The change of 1.1 to 1.3 N m is above that, but it is small. The 29 % grid uncertainty of the absolute value applies here too.
- **Side force and yaw moment are less certain:** most of their change comes from pressure on the side walls, which still wandered. If the yaw moment is real, the boat straightens up less on its own
  with strakes. That needs a check before strakes are recommended.
- **Flow:** no dry streak behind the strakes. Both are wet from x = 1.02 m to about 1.15 to 1.20 m.
- **Not settled:** `_v1` was stopped at 1.5 flow-through times, `_v0` at 2.1. Both were cut by time.
- **Not covered:** more yaw, heel and yaw together, a sudden slide, waves. Tripping in a hard turn could start there, so this result does not rule it out.
