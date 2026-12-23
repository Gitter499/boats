# Does the inward push fade when the boat leans?

`python engineering/validation/seakeeping/pep_fade.py` writes this file.

**Less than assumed, and the rudder limit still holds.** Full rudder with 2 kg off centre peaks at 29° (best estimate, lowest hull stiffness), with 5 kg at 36°. The limit is 45°, where the power opens. The worst case in `report.md`, no fading at all, is unchanged and still covers this.

At 10° of heel, 3° of yaw adds +8.9 N·m of roll in the flow simulation. The strip model gives +4.4, so 4.5 N·m are missing there against 7.1 upright. That is a loss of 52% by 14° of heel; `pep_yaw.py` assumed 77% from tank prisms. Without yaw the two methods agree at this heel: -10.4 N·m (flow simulation) and -9.8 (strips).

## Peak roll after full rudder, damper on [deg]

| Speed [m/s] | 0 kg off centre | 2 kg | 5 kg | 2 kg, design basis stiffness |
|---|---|---|---|---|
| 6 | 26 | 27 | 33 | 26 |
| 7 | 26 | 29 | 36 | 26 |
| 8 | 25 | 27 | 34 | 25 |
| 9 | 23 | 26 | 33 | 24 |
| 10 | 22 | 25 | 32 | 22 |

For comparison at 10 m/s with 2 kg: 22° with the earlier fade, 38° with no fade.

## Other cases, lowest stiffness [deg]

| Case | Peak roll |
|---|---|
| Damper off, full rudder at 4 m/s, 0 / 2 kg | 26 / 30 |
| Damper off, full rudder at 5 m/s, 0 / 2 kg | 30 / 33 |
| Damper off, full rudder at 6 m/s, 0 / 2 kg | 32 / 35 |
| Race turn of 20 m at 6 m/s, calm, 2 kg inside | 24 |
| Race turn of 20 m at 6 m/s, calm, 5 kg inside | 27 |
| Same in 0.10 m chop from four sides, 2 kg | 40 |
| 0.10 m chop, beam, 10 m/s, 2 kg | 17, 0 capsizes |
| 0.10 m chop, bow quarter, 10 m/s, 2 kg | 19, 0 capsizes |

One yaw angle, one speed, one grid; the points between 0° and 10° of heel and above 10° were not run. The fade is taken as a straight line.
