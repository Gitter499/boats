# RoboBoat CFD notes, 23 Dec 2026

## Summary

Catamaran, 23.74 kg, **held at its static attitude**, one grid, drag of the whole boat:

| Speed | CFD as computed | CFD pressure + ITTC-57 friction (estimate) | Thin-ship as first quoted | Thin-ship corrected for draft and wetted area | Weight carried |
|---|---|---|---|---|---|
| 1.5 m/s | 4.8 N | 5.2 N | 4.5 N | 5.9 N | 93 % |
| 2.0 m/s | 9.9 N | 10.8 N | 9.3 N | 12.2 N | 81 % |
| 2.5 m/s (unfinished) | 13.7 N | 15.0 N | 12.4 N | 16.5 N | 86 % |

- The estimate is 9 to 11 % below the corrected thin-ship values, which add a form factor of 1.25 and roughness. Agreement with the first numbers is a coincidence: they were for 18.9 kg.
- **These are probably low for a free boat**, most at 2.0 and 2.5 m/s, because it would sit deeper. No running-attitude or grid run was made, so there is no uncertainty figure.
- **Immersed wide stern:** no penalty at 2 m/s. Lifting it clear costs 12 % more drag.
- **Interference:** the pair has 1.10 times the drag of two single hulls at 2 m/s, 1.20 times on the pressure part.
- **Tank check:** the same method is 13 % low on a Wigley hull, mostly friction (`WIGLEY.md`).
- Not run: all `_eq` cases, `roboboat-grid`, lifted stern and single hull at 1.5 and 2.5 m/s. Total 21.6 core-hours.

- Runs use a frozen copy of the design at 23.74 kg, centre of gravity 0.824 m from the transom and 0.216 m up (commit e9eab73). The branch moved to 25.76 kg
  later that morning with the same hull surface, so `--collect` can re-solve the balance.
- **Run length, changed 09:40 UTC before the first case reached it:** the 2 m/s runs stop at 6 flow-through times, not the 7 that `STATUS.md` asks for. Reason: the
  catamaran takes 8.4 min per flow-through, so at 7 the run at 1.5 m/s would not fit before 13:00 UTC. `startup.py` puts the start-up error at 2 m/s, averaged over the
  last flow-through, at -0.7 % of the wave drag after 6 and -0.2 % after 7. That is small next to the 13 % by which the Wigley drag falls short. Agreed with the lead.
- **Second change, 11:50 UTC, before the runs reached it:** `cat_v1.5_a0` stops at 6.45 flow-throughs instead of 8, so that `cat_v2.5_a0` can run for about 5 before 13:00. `startup.py`, error in wave
  drag: at 1.5 m/s -0.2 % when averaged over the last whole start-up wave period (3.2 to 6.4), but -5.5 % over the last flow-through alone, so **use the period average, not the
  `forces` in `case.json`**; at 2.5 m/s +0.0 % after 4.5 and +0.5 % after 5 (last flow-through). Both are below the 7 of `STATUS.md`. This one is my decision; the lead was told afterwards.
- Order agreed with the lead, because not all 24 cases fit: static attitude only, `cat_v2_a0`, `demi_v2_a0`, `catlift_v2_a0`, then `cat_v1.5_a0` as far as time allows.
  No runs at the computed running attitude, no grid runs. `cat_v2.5_a0` was added at 11:50 when time allowed.
- Transom layers: the false wall found on planing meshes does not occur on the catamaran mesh. With 0 and with 2 requested transom layers the largest offset of a
  wetted wall face from the hull is 1.6 mm (one 24 mm2 face), and the mesher drops the requested layers anyway. The setting stays at 0.
- `checkMesh` on that mesh: 9 skewed faces (max 10.6), non-orthogonality up to 82 deg.
- Friction is expected to be too low, see `WIGLEY.md`.

## The thin-ship numbers are for a lighter boat than stated

`roboboat/cad/build.py` (line 244) sets the draft for the thin-ship drag from an assumed block coefficient of 0.8. The hull offsets at that draft (54.9 mm) displace only
18.9 kg, not 23.74 kg. At 65.6 mm they displace 23.74 kg (the 3-D hull surface gives 23.85 kg at that draft, level trim). Same formula, both drafts, for the pair of hulls:

| Speed | Quoted total (18.9 kg) | Total at 23.74 kg | of which wave | of which friction | bare ITTC-57 friction |
|---|---|---|---|---|---|
| 1.5 m/s | 4.5 N | 5.0 N | 1.4 N | 3.6 N | 2.5 N |
| 2.0 m/s | 9.3 N | 10.7 N | 4.6 N | 6.0 N | 4.3 N |
| 2.5 m/s | 12.4 N | 14.2 N | 5.1 N | 9.1 N | 6.4 N |

The thin-ship friction is ITTC-57 times a form factor of 1.25 plus 0.0006 for roughness. The CFD hull is smooth, so compare wave with pressure drag first, not the totals.
Nothing outside this folder was changed. The numbers in `summary.json`, also those for the newer mass, come from the same line and are probably low as well.

Its wetted area is also too small: 0.584 m2 for both hulls, against 0.724 m2 on the 3-D surface at the same draft. The offset integral misses most of the flat bottom
(0.253 m2 faces straight down). With the full area its friction at 2 m/s would be about 7.5 N instead of 6.0 N, and the total about 12.1 N.

**Corrected by the lead, 10:20 UTC** (draft solved from the mass, flat bottom counted; wetted area 0.734 m2): 5.9, 12.2 and 16.5 N at 1.5, 2.0 and 2.5 m/s for 23.74 kg. Compare the runs with
these, not with 4.5, 9.3 and 12.4 N. Reported by the lead, not recomputed here; the 2 m/s value agrees with the 12.1 N above.

### Simulator drag curve (as it was at 10:20 UTC; replaced since, see the end of this section)

`roboboat/design.yaml` has 1.0 v + 1.9 v^2: 5.8 N at 1.5 m/s and 9.6 N at 2.0 m/s (sprint task). At 2.0 m/s that is:

- 21 % below the corrected thin-ship value (12.2 N, with form factor and roughness);
- 11 % below the CFD estimate (10.8 N, smooth hull at its static attitude, no form factor on friction);
- 3 % below the raw CFD value (9.9 N), whose friction is known to be too low.

The CFD figures probably understate the free boat, which sits deeper. So the curve is low at sprint speed; how much depends on roughness and running attitude, which the CFD has not covered.

**Design value now** (branch at b70dcd6): the simulator curve `hydro.surge` in `roboboat/design.yaml` is 1.6 v + 2.2 v^2, 12.0 N at 2 m/s. It is fitted to a corrected thin-ship estimate of 12.8 N for
25.6 kg; `summary.json` gives 12.6 N for 24.98 kg. The CFD boats weigh 23.74 kg and carry only about 81 % of that at the held attitude, so the 10.8 N here is a lower figure for a lighter, less
loaded boat and **not a check on the last 10 %** of the design value.

## Results at 2.0 m/s, 23.74 kg, hull held at its static attitude

Friction is known to come out too low (`WIGLEY.md`). "Estimate" is not a CFD result: it is the CFD pressure drag plus ITTC-57 friction, without form factor or roughness,
on the static wetted area. Averages over the last flow-through time.

| Case | Drag as computed | Pressure (wave) part | Friction | ITTC-57 friction | **Estimate** | Lift | Wetted area, CFD / static |
|---|---|---|---|---|---|---|---|
| `cat_v2_a0` | 9.90 N | 5.53 N | 4.37 N | 5.29 N | **10.8 N** | 189 N (weight 233 N) | 0.677 / 0.725 m2 |
| `catlift_v2_a0` | 11.04 N | 6.99 N | 4.06 N | 5.18 N | **12.2 N** | 185 N (weight 233 N) | 0.656 / 0.710 m2 |
| `demi_v2_a0` (one hull) | 4.51 N | 2.30 N | 2.21 N | 2.65 N | **4.95 N** | 100 N (weight 116 N) | 0.350 / 0.363 m2 |

The pressure part contains wave drag and viscous form drag. Thin-ship wave drag alone is 4.0 N as quoted, 4.6 N at the right draft.

### `cat_v2_a0`

- **The boat would not stay at this attitude.** Lift is 19 % below the weight and there is a 19 N m bow-up moment. The balance solver puts a free boat at +0.8 deg trim
  instead of -0.5 deg, with its centre of gravity 9 mm lower. That is an extrapolation from one run. Drag there is not computed; a deeper hull should have more.
- Settled: pressure drag 5.52 and 5.53 N over the last two flow-throughs. Lift still rises by about 1 % per flow-through.
- `flow.png`: bow waves meet between the hulls, a deep trough at mid-hull there, a crest behind the sterns. No reflection from the boundaries.
- Dry area: no air patches in the wetted hull (0.04 %). About 6 % of the area below 15 % of the draft is dry; `flow.png` shows it along the sides near the stern.
- Pressure on the bow bottom shows steps along the length. This is a grid pattern on a curved, coarse surface; its effect on drag is not known without a finer grid.

### `demi_v2_a0`: grid moved by a quarter cell

The first mesh failed before the solver started ("symmetry plane is not planar"): one folded face at the tip of the stem, on the centreplane, 5 cm above the water. Only the single hull
touches that plane. Moving the grid 6.4 mm along x (`--set shift=.25`), with the same cell sizes, gives a flat plane and one skewed face (4.4). The comparison with the
catamaran therefore includes this small difference between grids.

### `catlift_v2_a0`: stern lifted clear of the water

- **Lifting the stern costs drag at 2 m/s: 11.0 N against 9.9 N, +12 %** (estimate 12.2 against 10.8 N, +12 %). Pressure drag rises by 1.46 N (+26 %), friction falls by 0.31 N. The gap in
  pressure drag was 1.4 to 1.5 N in every flow-through from the third on, so it does not come from settling.
- The immersed wide stern of the present hull is therefore not a penalty at this speed. The suction on its transom adds 0.53 N of drag, against 0.38 N with the lifted stern: 0.15 N to gain at most.
- What is compared: same mass and same static trim, so the lifted hull sits 7.6 mm deeper at the transom keel and its centre of gravity is 81 mm further forward. With the centre
  of gravity left in place it would trim differently. Neither hull is at its running attitude; both would sink about 9 mm and trim 1.3 to 1.4 deg bow-up (extrapolated).
- One grid only. The difference is larger than the drift (0.03 N), but its grid error is not known. Not checked at 1.5 or 2.5 m/s.
- Settled, except lift (+1 % per flow-through). A dip of about 0.1 N at 4.1 flow-throughs lasted 0.1 flow-throughs and left nothing behind; cause not found. `flow.png`: plausible waves, no reflection, stern dry as
  intended, no air patches in the wetted area (0.1 %). Same steps in the bow pressure as on the catamaran.

### Interference between the hulls (`cat_v2_a0` against twice `demi_v2_a0`)

| 2.0 m/s | Pair | Two single hulls | Factor |
|---|---|---|---|
| Drag as computed | 9.90 N | 9.02 N | **1.10** |
| Pressure part | 5.53 N | 4.61 N | **1.20** |
| Friction | 4.37 N | 4.42 N | 0.99 |

- The second hull costs about 0.9 N at 2 m/s, all of it pressure drag. Thin-ship theory gives a wave factor of 1.22 at the draft for 23.74 kg, close to the CFD.
- The two grids differ by the quarter-cell shift, and the pair loses more lift from its weight (19 % against 14 %), so it would sink more when free.
- `demi_v2_a0` is settled (drag drift 0.01 N). `flow.png`: regular waves, no reflection, no air patches; only a strip along the outer edge near the stern is dry. Same steps in the bow pressure.

## Catamaran at 1.5 and 2.5 m/s, 23.74 kg, static attitude

| Case | Average over | Drag as computed | Pressure (wave) part | Friction | ITTC-57 friction | **Estimate** | Lift |
|---|---|---|---|---|---|---|---|
| `cat_v1.5_a0` | 3.2 to 6.5 flow-throughs, one wave period | 4.76 N | 2.09 N | 2.67 N | 3.15 N | **5.2 N** | 216 N, 93 % of the weight |
| `cat_v2.5_a0` **(unfinished)** | 2.8 to 3.8 flow-throughs | 13.69 N | 7.08 N | 6.61 N | 7.93 N | **15.0 N** | 199 N, 86 % of the weight |

### `cat_v1.5_a0`

- Corrected thin-ship value 5.9 N, which includes 1.25 times the friction and roughness. The estimate here has neither.
- `case.json` gives 4.67 N, the last flow-through only, when the start-up wave lowers the drag. Use the table.
- Pressure drag still swings (1.83, 2.12, 2.16, 2.01 N in flow-throughs 3 to 6), as `startup.py` predicts, with a shrinking amplitude. Friction is steady.
- Lift is 7 % below the weight and the moment about the centre of gravity is almost zero, so a free boat would sit about 4 mm lower at nearly the same trim (extrapolated). This case is
  closer to the free boat than the runs at 2 m/s.
- `flow.png`: shorter waves than at 2 m/s, two crests between the hulls, no reflection, no air patches (0.04 %). Steps in the bow pressure and also under the stern.

### `cat_v2.5_a0`: unfinished

- Stopped by the time limit at 3.8 flow-throughs; 5.5 were planned and `STATUS.md` asks for 7. Drag has levelled off (13.67 and 13.69 N in the last two half-overlapping windows) and `startup.py` puts the
  start-up error at about -1 % of the wave drag, but lift is still falling by about 0.5 % per flow-through and the far wake is not established. Run it again to 7 before relying on it.
- Lift is 14 % below the weight with a 24 N m bow-up moment. A free boat would run at about +1.2 deg trim (extrapolated far, so uncertain).
- `flow.png`: long trough behind the hulls, no reflection seen, no air patches (0.03 %), stern corners dry. Same steps in the bow pressure.

