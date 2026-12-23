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
