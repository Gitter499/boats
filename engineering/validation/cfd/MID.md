# Race boat at 5 and 6 m/s (`pep-mid`), 23 Dec 2026

**The hull alone needs about 60 N at 5 m/s and 64 N at 6 m/s. With running gear and air that is below the 94 N in `pep/design.yaml`, so the table is on the safe side.
Provisional: the method has a known error at the transom edge and has not met its own grid criterion.**

## Result at the current loading (41.77 kg, CG 0.721 m from the transom, 0.125 m above the keel)

Bare smooth hull, free to trim and rise, thrust along the 10 deg shaft.

| Speed | Hull drag | Trim | Rise of the CG from rest | Draft at the transom keel | Savitsky, bare hull: drag, trim, rise |
|---|---|---|---|---|---|
| 5 m/s | **60 N**, ± 7 | **5.0 deg**, ± 0.4 | **34 mm**, ± 8 | 130 mm | 65 N, 6.0 deg, 26 mm |
| 6 m/s | **64 N**, ± 8 | **4.8 deg**, ± 0.4 | **47 mm**, ± 8 | 116 mm | 68 N, 5.4 deg, 40 mm |

The runs were made for the earlier design of 38.1 kg. The hull shape has not changed, so the balance was solved again with the new mass and CG from the same runs
(linear in trim and height). For 38.1 kg: 53.7 N at 4.67 deg (5 m/s) and 58.8 N at 4.56 deg (6 m/s).

The errors are estimates, not statistics:

- **Tank check** (Fridsma hull, free attitude, same method): drag +5 % at speed ratio 4 and -6 % at 6; trim 0.3 deg too low at both; rise 18 % and 6 % too low. These boat
  speeds correspond to ratios of 3.6 and 4.3. The true trim and rise are therefore more likely above the table than below it.
- **Grid**: formal uncertainty of drag 11.5 % on the Fridsma hull (`GRID_CHECK.md`). This sets the drag error above. No grid study was made at 5 or 6 m/s.
- **Time step**: drag 1.5 % low with the loose settings (`TIMESTEP_CHECK.md`, older mesh).

## Against `hydro.resistance` in `pep/design.yaml`

| [N] | 5 m/s | 6 m/s |
|---|---|---|
| Hull, CFD | 60 | 64 |
| Running gear, 25 N at 10 m/s scaled with speed squared (assumed, not computed) | 6 | 9 |
| Air, from the Savitsky model | 2 | 3 |
| **Total, smooth hull** | **69** | **77** |
| Total with the Savitsky model's allowance for spray and roughness (5 and 7 N) | 74 | 83 |
| **Table** | **94** | **94** |
| Table above the total | 28 to 37 % | 13 to 23 % |

- The table covers the computed drag at both speeds. Adding the full error (7 and 8 N) to the higher totals gives 81 and 91 N, still below 94 N.
- The CFD drag rises slightly from 5 to 6 m/s; the table is flat.
- Trim tabs are not in the CFD geometry. Turning adds drag; these runs are straight ahead, so 6 m/s in a turn is not covered.

## The runs

Moments are about the CG of the 38.1 kg design. "Missing lift" is the lift lost to false suction on the last 100 mm of the bottom, from `edge_clip.py`: straight fall to
zero at the edge / suction clipped at zero.

| Case | Trim [deg] | Draft [mm] | Drag [N] | Lift [N] | Moment, bow up + [N m] | Transom layer coverage | Missing lift [N] | Dry share of bottom | Stopped |
|---|---|---|---|---|---|---|---|---|---|
| `pep_v6_a0` | 5.07 | 122.8 | 68.9 | 421.7 | 2.7 | 11 % | 6.0 / 5.8 | 0.4 % | converged |
| `pep_v6_a1` | 6.07 | 135.1 | 82.3 | 497.3 | -10.4 | 59 % | 3.3 / 4.5 | 1.2 % | converged |
| `pep_v6_a2` | 5.07 | 130.8 | 75.7 | 467.2 | 17.7 | 11 % | 4.2 / 5.1 | 0.6 % | converged |
| `pep_v6_eq` | 4.72 | 112.0 | 60.6 | 368.3 | -7.4 | 17 % | 5.5 / 5.5 | 0.8 % | converged |
| `pep_v6_eq_edge1` | 4.72 | 112.0 | 60.3 | 370.0 | -8.0 | 77 % | 4.1 / 4.5 | 0.3 % | converged |
| `pep_v5_a0` | 5.64 | 142.3 | 69.0 | 440.8 | -3.1 | 12 % | 1.7 / 3.5 | 0.5 % | converged |
| `pep_v5_a1` | 6.64 | 154.5 | 80.8 | 494.9 | -14.7 | 10 % | -1.2 / 2.3 | 0.9 % | converged |
| `pep_v5_a2` | 5.64 | 150.3 | 76.7 | 487.2 | 7.4 | 66 % | 0.5 / 2.9 | 0.5 % | **not converged** |
| `pep_v5_eq` | 4.92 | 126.1 | 56.2 | 370.8 | -7.6 | 28 % | 1.1 / 2.8 | 0.4 % | converged |
| `pep_v5_eq_edge1` | 4.92 | 126.1 | 55.8 | 369.6 | -7.4 | 86 % | 1.1 / 3.1 | 0.1 % | converged |

No case has a strip of air near the keel; the few dry spots are mostly along the front edge of the wetted area. So no case was repeated with the strict settings.
None has a false wall below the transom edge (0 mm2).

`_edge1` runs were not in the plan. They repeat the running attitude with finer cells at the transom edge (`edge=1`), to test the fault that changed lift by about 10 % at 10 m/s.

## What looks wrong

1. **False suction ahead of the transom.** The last 10 mm of the bottom are below air pressure (about -0.3 to -1.9 kPa on average) where the pressure should fall to that of
   the air. It costs at most 6 N of lift, 1.6 %. **At these speeds it matters little:** finer edge cells change drag by less than 1 %, lift by 0.5 % and the moment by
   0.6 N m, and move the balance by 0.03 deg and 0.5 N. Removing the suction by hand lowers trim by up to 0.14 deg and drag by up to 1.0 N. The finer cells did
   not remove the suction, so this shows low sensitivity, not a cure.
2. **Transom layer coverage does not explain it here.** Runs with 59 to 86 % coverage have nearly the same suction as those with 10 to 28 %.
3. **`pep_v5_a2` did not settle.** Lift wandered by about 2 % until the time limit of 7 flow-throughs. It only sets slopes: averaging it over the last 4 or 5
   flow-throughs instead of one changes the balance by 0.02 deg and 0.1 N.
4. **Lift still creeps up** by about 0.5 % per flow-through at the end of the converged runs; they passed the stop criterion but are not perfectly steady.
5. **checkMesh reports 6 to 15 highly skewed faces** in every mesh (worst skewness 13, in `pep_v5_eq` and its `_edge1` run).
6. **The CFD trim is 0.6 to 1.1 deg below Savitsky.** The tank check explains about 0.3 deg of that. The rest is open; at 5 m/s the boat is near the lower limit of
   planing, where Savitsky's formula is less reliable too.

## What would settle it

A run at each speed at the 41.77 kg attitude, on the fine grid with refined edge cells, and a tow test of the finished hull.
