# Race boat at 10 m/s (`pep-cruise`), 23 Dec 2026

**Provisional.** `a0`, `a1` and `a2` are on the working grid, at the attitude of the grid study (chosen for 38.1 kg). `a0` **did not settle**: it ran the full
7 flow-through times and its lift still wanders between about 337 and 366 N (half-flow-through means 338 to 359 N). Drag stays within 95.7 to 98.2 N.

| Same attitude (trim 2.96 deg, draft 76.1 mm) | Coarse `_c` | Working `a0` | Fine `_f` |
|---|---|---|---|
| Drag [N] | 98.6 | 96.2 | 97.5 |
| Lift [N] | 352 | 354 (not settled) | 401 |
| Moment about the CG [N m] (the CG differs, see below) | 23.5 | 23.3 | 2.1 |

- **Cause found on the working grid:** false suction on the bottom just ahead of the transom, -4 to -7 kPa over the last 4.5 mm, still about -0.4 to -0.9 kPa at 20 mm. The
  pressure there should fall to that of the air (zero). The last 70 mm carry -28 N instead of a small positive lift. That is about half of the gap to the fine grid.
- The fine run is steady, but it is not proven to be grid-independent: lift changes by 13 % in the last step.
- Drag is much less sensitive than lift, trim and rise.
- `_c` and `_f` were run with the CG of the 38.1 kg design, `a0` with that of the current one, so their moments are not directly comparable;
  `equilibrium.py` converts them.

## Running attitude at the current loading: 41.77 kg, CG 0.721 m from the transom and 0.125 m above the keel

Balance of the three working-grid runs, with thrust along the 10 deg shaft. `edge_clip.py` brackets the false suction on the last 100 mm of the bottom:

| | Trim [deg] | Draft at the transom [mm] | Hull drag [N] | Wetted keel [m] |
|---|---|---|---|---|
| As computed | 3.36 | 76.4 | 94.3 | 1.32 |
| Suction clipped at zero | 3.07 | 75.7 | 94.9 | 1.39 |
| Straight fall to zero at the transom | 3.05 | 75.6 | 94.9 | 1.39 |
| Working-grid slopes, level from the fine run `_f`, as computed | 2.99 | 74.5 | 94.9 | not computed |
| Savitsky, bare hull, same loading | 3.15 | not computed | 90.6 | 1.46 |

- **Hull drag at 10 m/s is 94 to 95 N** whatever is done about the suction, 4 to 5 % above Savitsky. The tank check had drag errors up to 7 %.
- **Trim is 3.0 to 3.4 deg.** The corrected values and the fine grid agree on about 3.0 to 3.1 deg; the uncorrected 3.36 deg is the outlier.
- The tank check showed the method running about 0.3 deg too flat, so the true trim may be higher than these values.
- Savitsky with appendages, spray, air and roughness gives 121.7 N at 3.16 deg.
- Savitsky's porpoising limit at this loading is 3.50 deg. **The margin is only 0.1 to 0.5 deg with these trims**, and could vanish with the 0.3 deg bias.
- Settling: `a1` and `a2` converged, `a0` did not (see above). Wetted keel length is interpolated from the three runs.
- **The trim tabs are not in the CFD geometry**, nor in the Savitsky figures above. The design has two tabs set 2 deg down (`trim_tab` in `pep/design.yaml`) to
  lower the trim and widen the margin to the porpoising limit. The seakeeping study is reported to find stable motion with them at this
  loading (growth -0.40 per second with the CG at 0.721 m); that result is not yet in a report on this branch and was not checked here.

## Confirmation run on the fine grid (`pep_v10_eq`, provisional)

494k cells, trim 2.99 deg, draft 74.5 mm, converged after 3.0 flow-throughs. Drag 94.8 N, lift 391.7 N (387.7 needed), moment -7.3 N m (-7.5 needed): the
balance point holds. No stray wall. Balance re-solved with this run as the level and the working grid for the slopes:

| | Trim [deg] | Draft [mm] | Hull drag [N] | Wetted keel [m] |
|---|---|---|---|---|
| As computed | 2.98 | 74.2 | 94.4 | 1.40 |
| Suction clipped at zero | 2.82 | 73.9 | 94.8 | 1.43 |
| Straight fall to zero | 2.81 | 73.8 | 94.8 | 1.44 |

- **Use: trim 2.8 to 3.1 deg, hull drag 94 to 98 N, without trim tabs.** The upper drag value allows for the dry strip below. The uncorrected working-grid
  trim (3.36 deg) is superseded.
- **Dry strip:** air covers 4.6 % of the bottom in this run (0.5 to 0.9 % in `a0` to `a2`), which hides about 3.3 N of friction (estimate).
- The edge suction is smaller on the fine grid (-10 N on the last 100 mm, against -28 N in `a0`) but not gone, so lift is still not grid-independent.
- The margin to Savitsky's porpoising limit (3.50 deg) becomes 0.4 to 0.7 deg, or 0.1 to 0.4 deg if the method trims 0.3 deg too flat, as in the tank check.
