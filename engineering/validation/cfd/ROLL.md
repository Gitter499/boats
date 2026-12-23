# Roll stiffness of the race boat at speed, 23 Dec 2026

**In plain words.** Heeled 5 degrees at speed, the bare hull pushes itself back upright in every run we made, at 10, 8 and 6 m/s. The computed roll stiffness is about 65, 58 and 63 N m per
radian. That is more than the simple strip model gives (47, 40, 46), and at 10 and 8 m/s less than Lewandowski's formula. The sign is trustworthy, the size is not: at 10 m/s the grid uncertainty is 29 %, over our
own limit of 20 %, and finer grids give smaller values. The strip model's 47 is just inside that band, so these runs suggest that it is on the safe side but do not prove it. Rudder and strut
are not included and lower the stiffness. These runs do not by themselves answer whether the boat capsizes in side chop.

**Best supported value at 10 m/s: about 60 N m/rad for the bare hull.** It rests on two later runs from other sessions: the fine grid at 5 deg (60) and the working grid at 10 deg heel (`roll_v10_h10`, 59.6, steady, water
leaving the lowered chine cleanly). In my 5 deg run on the working grid the water stays attached to the lowered side wall near the stern, and it does so far less on the other grids: side-wall friction is 13.8 N there, 5.3 N on
the coarse and 3.0 N on the fine grid, and 0.7 N at 10 deg heel. The three grids therefore do not compute the same flow, and the 29 % means little as an error bar. The film itself is at about air pressure (mean -36 Pa); only
the *dynamic* pressure plotted in `flow.png` looks high there. The 8 m/s run (10.1 N) and the 6 m/s run (6.9 N) show the same film in `flow.png`, so their 58 and 63 carry the same doubt. Two caveats on the 60: it compares a
finer grid at one angle with a coarser grid at another, so the agreement may be partly luck, and the coarse grid gives 73 with little film, so the film does not explain the whole spread.

## Results

Bare hull, full width, held at a fixed trim and height, heeled 5 deg to starboard about the centre of gravity (CG), straight course, calm water. Working grid. Stiffness is minus roll moment over heel angle.

| Speed | Trim | Roll moment [N m] | Stiffness [N m/rad] | Strip model | Lewandowski | Lift [N] |
|---|---|---|---|---|---|---|
| 10 m/s, no heel | 2.96 deg | +0.04 | | | | 343.5 |
| 10 m/s | 2.96 deg | -5.65 | **65** (unheeled run subtracted) | 47 | 85 | 351.5 |
| 8 m/s | 3.84 deg | -5.08 | **58** (no unheeled run) | 40 | 75 | 388.5 |
| 6 m/s | 5.07 deg | -5.49 | **63** (no unheeled run) | 46 | 64 | 417.0 |

The weight was 374 N for the 38.1 kg design and is 410 N for the final 41.77 kg.

### Where the stiffness comes from [N m/rad]

| | 10 m/s | 8 m/s | 6 m/s |
|---|---|---|---|
| Bottom, total | 60 | 52 | 54 |
| of which static (buoyant) pressure | 44 | 48 | 55 |
| of which dynamic pressure | 16 | 2 | -2 |
| Hull sides, mostly the water film described below | 5 | 5 | 8 |
| Deck | -1 | 1 | 1 |

- The static and dynamic parts are from the last time step and the bottom only, the other rows are averages over the last flow-through time, so they do not add up exactly.
- **Do not use `pressure_static` and `pressure_dynamic` in `case.json` for the split.** The film on the side is at about air pressure, but it adds about +16 to +25 N m to one part and the same amount with the
  opposite sign to the other. The total is not affected.
- Lewandowski's static part at 10 m/s is 23. It may be defined differently, so compare totals, not parts.

## Checks

| | 10 m/s, no heel | 10 m/s | 8 m/s | 6 m/s |
|---|---|---|---|---|
| Cells | 439,665 | 439,578 | 440,243 | 471,317 |
| False wall at the transom [mm2], limit 48 | 0 | 0 | 0 | 0 |
| Flow-through times, all stopped as converged | 4.5 | 3.0 | 3.1 | 3.6 |
| Change of roll moment over the last one [N m] | 0.04 | -0.05 | -0.02 | -0.11 |
| Dry patches, share of the wetted bottom | 0.2 % | 0.6 % | 0.6 % | 1.6 % |
| Effect of the staircase strips on the pressure part of the roll moment | none | +7 % | +11 % | +8 % |
| Roll moment with the false suction at the transom clipped [N m] | 0.05 | -5.32 | -4.92 | -5.44 |

- **Staircase pattern:** visible along the keel and both chines. The figures above come from replacing those strips by the pressure beside them. Averaging the pressure over 30 x 10 mm patches changes the moment by less than 1 %.
- **Strip of air:** none continuous. At 6 m/s there are dry patches along the keel, close to the CG line.
- **`checkMesh`** fails on all four meshes, on 8 to 20 highly skewed faces (largest skewness 7.8, at 8 m/s).
- **6 m/s is the least settled:** its roll moment is still growing by 2 % per flow-through time.

## Doubts

1. **Grid.** At 10 m/s the coarse, working and fine grids give -6.34, -5.65 and -5.25 N m (73, 65, 60 N m/rad; other sessions ran the coarse and fine grids, see `ROLL_GRID.md`). The band of the working grid is
   46 to 84 N m/rad, of the fine grid 47 to 73. Continuing the trend gives about 50, but the grids do not show the same flow, so neither that number nor the bands are firm. No grid check exists at 8 and 6 m/s.
2. **Water clings to the lowered side** above the chine in the 5 deg runs listed here, up to about 0.2 m above still water. A planing hull should normally throw it clear at the chine. Coarse and fine grids wet the sides
   differently, so it is at least partly numerical. **Do not use the side force from any grid** (-34.6, -9.9 and -12.6 N).
3. **False suction ahead of the transom.** It costs 26 to 32 N of lift at 10 m/s, 11 to 13 N at 8 m/s and 6 N at 6 m/s (`edge_clip.py`), but only 1 to 6 % of the roll moment. Clipped, the
   10 m/s heeled run lifts 378 N, close to the 374 N it was set up for. Clipping all three grids lowers the grid uncertainty from 29 % to 17 or 20 %, depending on the clipping method (band 49 to 74 N m/rad), but clipping is an estimate, not a flow solution, and the grids still wet the sides differently.
4. **The attitude belongs to a lighter boat.** Trim and height are those meant for 38.1 kg. The final boat weighs 41.77 kg (balance at 0.721 m). They were kept on purpose so that all roll runs compare.
   More lift may well come with more stiffness, but **that was not run**.
5. **The mass changed in the design files while the queue ran,** so the CG differs between speeds: height 126 mm at 10 m/s, 124 at 8 and 125 at 6. The hull surface is identical, and 2 mm changes the
   10 m/s roll moment by 0.02 N m.
6. **Tank evidence is weak.** The heeled NACA prism passes its limits, but its computed roll moment is 29 % too small and the limit is wide (`ROLL_CHECK.md`).
7. **Heel angles.** At 10 m/s the moment about doubles from 5 to 10 deg (-10.36 N m, `roll_v10_h10`), so the stiffness holds up to 10 deg. Larger angles and other speeds were not run. Trim and height were held, not free, and there were no waves and no roll motion.

## Use in the design

The project uses 32 N m/rad net at 10 m/s after a loss of about 17 to 18 for strut and rudder (figures from the lead session, not from these runs). Taking 17.5 off the values here gives about 48 on the working
grid and 43 on the fine grid. The lower ends of the two grid bands give about 28 and 29, slightly **below** 32. So 32 is supported by the computed values, but not by the full uncertainty.

## Runs

`cases/roll_v10_h5`, `roll_v10_h0`, `roll_v8_h5`, `roll_v6_h5`. The 6 m/s run was started twice: the first one was stopped at a time limit on the command, not by the solver, and gave no result.
