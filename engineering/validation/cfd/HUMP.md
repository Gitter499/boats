# Race boat at 3 and 4 m/s (`pep-hump`), 23 Dec 2026

**For the builder: the bare hull needs about 50 N at 4 m/s with a 38 kg boat, and about 54 to 57 N at today's 41.8 kg. Running gear adds about 4 N (our estimate: 25 N at
10 m/s, falling with speed squared). The design table allows 94 N, so the boat gets over the hump with more in hand than assumed. Provisional.**

## Result at the current loading (41.77 kg, CG 0.721 m from the transom, 0.125 m above the keel)

Bare smooth hull, free to trim and rise, thrust along the 10 deg shaft.

| Speed | Hull drag | Trim | Rise of the CG from rest | Savitsky, bare hull: drag, trim |
|---|---|---|---|---|
| 3 m/s | **48 N**, ± 6 | **4.3 deg**, ± 0.4 | **4 mm**, ± 8 | 47 N, 5.0 deg |
| 4 m/s | **56 N**, ± 7 | **4.6 deg**, ± 0.4 | **20 mm**, ± 8 | 60 N, 6.0 deg |

At rest the boat trims 1.1 deg. The rise at 3 m/s is smaller than its error, so it may be zero.

**All runs were made for the earlier design of 38.1 kg.** The balance was solved again for the present mass and CG from the same runs (linear in trim and height).
Scaling the 38.1 kg drag by weight alone is a cruder check:

| Hull drag [N] | 38.1 kg, balance of the runs | 41.77 kg, balance solved again | 41.77 kg, scaled by weight |
|---|---|---|---|
| 3 m/s | 41.3 | 47.8 | 45.3 |
| 4 m/s | 49.3 | 56.5 | 54.0 |

No run was made at the 41.77 kg attitude. It lies 1.0 step (3 m/s) and 0.5 step (4 m/s) from the nearest run, where a step is 1 deg or 8 mm.

**The errors are estimates, not statistics.** No grid, time-step or edge check was made at these speeds; everything below is borrowed from other cases.

- **Grid:** formal uncertainty of drag 11.5 % on the Fridsma tank model (`GRID_CHECK.md`). This sets the drag error above.
- **Tank check** (same method, free attitude, `PILOT.md`): drag +5 % at speed ratio 4 and -6 % at 6; trim about 0.3 deg too low; rise 18 % and 6 % too low. The true trim and
  rise are therefore more likely above the table than below it. These boat speeds are ratios of about 2.2 and 2.9, **below the range that was checked**.
- **Time step:** drag 1.5 % low with the loose settings, on the tank model (`TIMESTEP_CHECK.md`).

## Against `hydro.resistance` in `pep/design.yaml`

| [N] | 3 m/s | 4 m/s |
|---|---|---|
| Hull, CFD | 47.8 | 56.5 |
| Running gear, 25 N at 10 m/s scaled with speed squared (assumed, not computed) | 2.3 | 4.0 |
| Air, from the Savitsky model | 0.8 | 1.4 |
| **Total, smooth hull** | **50.8** | **61.9** |
| Total with the Savitsky model's allowance for spray and roughness (2.6 and 3.8 N) | 53.4 | 65.7 |
| **Table** | **74** | **94** |
| Table above the total | 38 to 46 % | 43 to 52 % |

- The table is on the safe side at both speeds. Adding the full error to the higher totals gives 59 and 73 N.
- **There is no drag peak.** With `MID.md` the hull drag is 48, 56, 60 and 64 N at 3, 4, 5 and 6 m/s: it keeps rising, only more slowly. The table is flat from 4 to 6 m/s.
- Waves, turning, trim tabs and propeller suction are not covered. Whether the propeller has the thrust was not checked here.

## The runs

At 38.1 kg (weight 373.6 N). Moments are about the CG of that design. All runs stopped as converged; none has a false wall below the transom edge (0 mm2).

| Case | Trim [deg] | Draft [mm] | Drag [N] | Lift [N] | Moment, bow up + [N m] | Transom layer coverage | Lift on last 100 mm [N] | Missing lift there [N] | Dry share of bottom |
|---|---|---|---|---|---|---|---|---|---|
| `pep_v4_a0` | 5.63 | 159.1 | 67.4 | 464.8 | -9.7 | 17 % | 19.6 | -2.9 / 1.7 | 0.2 % |
| `pep_v4_a1` | 6.63 | 171.3 | 77.4 | 494.7 | -21.5 | 18 % | 21.7 | -3.2 / 1.6 | 0.6 % |
| `pep_v4_a2` | 5.63 | 167.1 | 74.9 | 510.1 | -1.4 | 14 % | 21.0 | -3.2 / 1.8 | 0.3 % |
| `pep_v4_eq` (provisional) | 4.20 | 131.0 | 48.0 | 357.7 | -2.3 | 67 % | 12.6 | -0.0 / 2.2 | 0.4 % |
| `pep_v3_a0` | 4.71 | 160.2 | 52.3 | 430.9 | -4.7 | 18 % | 20.0 | -4.5 / 0.6 | 0.4 % |
| `pep_v3_a1` | 5.71 | 172.5 | 60.4 | 452.4 | -22.5 | 53 % | 22.7 | -5.2 / 0.7 | 0.3 % |
| `pep_v3_a2` | 4.71 | 168.2 | 57.8 | 467.3 | 2.7 | 17 % | 20.8 | -4.5 / 0.8 | 1.2 % |
| `pep_v3_eq` | 4.02 | 140.2 | 40.3 | 355.7 | -5.6 | 20 % | 16.3 | -3.3 / 0.7 | 0.2 % |

"Missing lift" comes from `edge_clip.py`: with a straight fall of pressure to zero at the edge / with the suction clipped at zero. A minus sign means that the straight fall gives less
lift than computed. The `_eq` runs sit near the balance point: lift plus the upward part of the thrust misses the weight by -3.7 N at 4 m/s and -7.9 N at 3 m/s (2 %), the
moment by +1.6 and -2.4 N m.

Balance for each treatment of the last 100 mm (trim, drag, rise):

| | 3 m/s, 38.1 kg | 3 m/s, 41.77 kg | 4 m/s, 38.1 kg | 4 m/s, 41.77 kg |
|---|---|---|---|---|
| As computed | 3.99 deg, 41.3 N, 5.1 mm | 4.27 deg, 47.8 N, 4.4 mm | 4.34 deg, 49.3 N, 18.4 mm | 4.65 deg, 56.5 N, 19.6 mm |
| Suction clipped at zero | 3.96 deg, 41.1 N, 5.1 mm | 4.23 deg, 47.5 N, 4.4 mm | 4.22 deg, 48.5 N, 18.2 mm | 4.54 deg, 55.7 N, 19.4 mm |
| Straight fall to zero | 4.12 deg, 42.1 N, 5.0 mm | 4.42 deg, 48.7 N, 4.3 mm | 4.33 deg, 49.2 N, 18.4 mm | 4.66 deg, 56.5 N, 19.6 mm |

## What looks wrong

1. **Suction ahead of the transom.** The last 5 mm of the bottom are below air pressure and pull with 0.6 to 1.9 N. Correcting for it moves trim by at most 0.15 deg and drag by at
   most 1 N. **That is not an upper limit on the missing lift.** The pressure falls over the last 200 mm, and how much of that fall is real is not known. If none of it were, about 20 N
   would be missing at 4 m/s.
2. **The edge fault was not tested here.** Finer cells at the edge changed lift by about 10 % at 10 m/s (`GRID_CHECK.md`) but by only 0.5 % at 5 and 6 m/s (`MID.md`). A small effect is
   likely at 4 m/s, but not shown.
3. **Transom layer coverage does not explain it.** `pep_v4_eq` (67 %) and `pep_v3_a1` (53 %) show the same pressure fall as the runs with 14 to 20 %.
4. **`pep_v3_a2` had force spikes** early in the run (very large, before the flow had settled) and again just before it stopped (up to 18 kN for a moment, with tiny time steps), and was still recovering at the end. Its recorded averages
   differ from the steady stretch before the last spikes by 0.1 % in drag, 0.3 % in lift and 0.1 N m. It only sets slopes. The cause is not known. No other run did this after the start.
5. **Moments at 3 m/s were still drifting** when the runs stopped, by 0.8 N m over the last flow-through in `pep_v3_eq`. Drag and lift were steady.
6. **No strip of air along the keel** in any run, so none was repeated with the strict settings. `pep_v3_a2` has dry spots near the outer edge of the wetted area, about 0.9 m from the transom.
7. **Faint pressure stripes across the bottom** in every `flow.png`, probably from the mesh.
8. **checkMesh fails on 8 to 14 highly skewed faces** in every mesh (worst skewness 9.6).
9. **The CFD trim is 0.8 to 1.4 deg below Savitsky.** The tank check explains about 0.3 deg. At these speeds the boat is not fully planing, so Savitsky's formula is weak too.

## What would settle it

One run per speed at the 41.77 kg attitude with refined edge cells (`--set edge=1`), and a tow test of the finished hull.
