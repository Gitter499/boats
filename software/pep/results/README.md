# PEP autopilot results

Made by `python -m pep.race_sim all` (official ArduRover 4.7.3 SITL binary, physics from `ardupilot/json_bridge.py` and `strip_boat.py`). Do not edit.

Design: `pep/design.yaml` sha256 14dfcd9631cd, 2.2 m x 0.42 m chine, 41.8 kg, propeller 130 mm x 1.3, rudder 77 cm2.

## Two miles in 8.0 m/s wind and 0.4 m/s cross current

![race](race.png)

| | time | cross-track rms / max | past the mark | closest to a mark | slowest in turns | energy | roll max / rms | throttle cuts | longest pulse gap |
|---|---|---|---|---|---|---|---|---|---|
| Conservative set | **9:27.1** | 1.23 / 3.27 m | 19.2 m | 14.7 m | 5.65 m/s | 198.1 Wh | 37.4 / 11.5 deg | 1 | 80 ms |
| Fast set | **6:52.8** | 0.82 / 2.06 m | 19.2 m | 14.9 m | 5.62 m/s | 233.9 Wh | 34.3 / 9.5 deg | 0 | 80 ms |
| Fast set, 0.10 m chop on the beam | **6:54.9** | 0.73 / 2.8 m | 19.4 m | 15.3 m | 5.47 m/s | 228.8 Wh | 32.3 / 9.6 deg | 0 | 80 ms |
| Fast set, 0.14 m chop: over the limit | **6:52.2** | 0.66 / 1.74 m | 17.8 m | 14.9 m | 5.39 m/s | 233.9 Wh | 37.2 / 9.8 deg | 0 | 70 ms |

Errors are true positions from the physics, so they include the simulated GNSS error (0.6 m 1-sigma per axis). Throttle cuts: how often the roll guard shut the throttle; after one the boat goes on at 6 m/s. Pulse gap: longest time between two moves of the permission pulse; the kill board opens, for good, at 400 ms.

## The same wind and waves, 4 other records

| | finished | time median (worst) | largest roll, median (worst) | runs with a throttle cut | contactor opened | longest pulse gap |
|---|---|---|---|---|---|---|
| Conservative set | 4/4 | 7:30.5 (7:31.3) | 39 (41) deg | 0 | 0 | 75 ms |
| Fast set | 4/4 | 6:53.4 (6:56.8) | 38 (40) deg | 0 | 0 | 75 ms |

## Wind limit

**A wind passes if, at every angle, the rudder is at its limit for at most 25 % of the time and the boat stays within 2.5 m of the lane.** Highest wind that passes: slow set 8 m/s, fast set 6 m/s.

Offline model, not the autopilot itself: [every wind and angle](wind.md), made by `python -m pep.crosswind`.

## Qualifying run, 100 m around a buoy

Finished in 0:24.5, closest to the buoy 15.6 m, 17.1 m past it.

## Across 0.10 m beam chop at 10 m/s

Runs of 40 s, waves from port and starboard in turn, launched from rest, faults at 15 s. Hull: 6-DOF strip model of `engineering/validation/seakeeping` with 136 N.m of roll moment per rad of drift on top (CFD, 3 deg of yaw), roll stiffness 32 N.m/rad at 10 m/s (25 where marked lowest). The roll guard shuts the throttle past 30 deg beyond the bank of the turn, then holds 6 m/s; it is off where marked, and for plain steering without it.

| | capsized | runs with a throttle cut | contactor opened | largest roll at launch, median (worst) | largest roll after 6 s, median (worst) | messages |
|---|---|---|---|---|---|---|
| roll damper | 0/3 | 0 | 0 | 22 (26) deg | 15 (16) deg |  |
| plain steering, lowest stiffness | 0/3 | 0 | 0 | 41 (78) deg | 44 (48) deg |  |
| plain steering and roll guard, lowest stiffness | 0/3 | 1 | 3 | 23 (46) deg | 59 (66) deg | KILL: rolled #deg; PKS: roll #deg, throttle shut |
| roll damper, lowest stiffness | 0/3 | 0 | 0 | 18 (25) deg | 17 (21) deg |  |
| roll damper, servo lag 0.10 s | 0/3 | 0 | 1 | 23 (45) deg | 20 (29) deg | KILL: rolled #deg |
| roll damper, servo lag 0.20 s | 0/3 | 0 | 0 | 24 (24) deg | 16 (18) deg |  |
| servo dies and holds, lowest stiffness | 0/3 | 0 | 3 | 24 (35) deg | 25 (30) deg | KILL: off course by #m |
| servo swings free, no guard, lowest stiffness | 0/3 | 0 | 0 | 19 (25) deg | 18 (24) deg |  |
| servo swings free, lowest stiffness | 0/3 | 0 | 0 | 22 (24) deg | 18 (18) deg |  |
| damper script crashes, lowest stiffness | 0/3 | 0 | 0 | 23 (26) deg | 40 (45) deg | LIMP: no roll damping, # m/s |
| wrong sign | 0/3 | 0 | 3 | 61 (63) deg | - | KILL: rolled #deg |

## Roll guard at 25 or 30 deg

Same records on both sides except for the four rudder faults, which ran on others at 25; hence the extra servo runs in the last lines. The other faults at 25 ran before the slowing down off the lane was added. 92 runs on each side.

| | 25 deg | 30 deg |
|---|---|---|
| races in limit weather with a throttle cut (3 races, 8 other records) | 5 of 11 | 1 of 11 |
| finished, contactor opened | 11 of 11, 0 | 11 of 11, 0 |
| time of the slow set, median (worst) | 7:48.0 (8:53.9) | 7:30.6 (9:27.1) |
| time of the fast set, median (worst) | 6:54.4 (8:30.6) | 6:53.4 (6:56.8) |
| largest roll in these races | 41 deg | 41 deg |
| race in 0.14 m chop, over the limit | 7:29.9, one cut | 6:52.2, no cut |
| random weather, the same 6 cases | 6 finished, 0 cuts, roll up to 34 deg | 6 finished, 0 cuts, roll up to 36 deg |
| faults that end as required | 29 of 29 | 29 of 29 |
| beam chop at 10 m/s, all 11 cases: capsized, contactor opened | 2, 12 of 33 | 0, 10 of 33 |
| of these, no damper but the guard: capsized, opened, largest roll | 0, 2 of 3, 61 deg | 0, 3 of 3, 66 deg |
| servo dies and holds, 6 records: distance to stop, median (worst) | 74 (277) m | 82 (183) m |
| servo dies and swings free, 6 records: distance to stop, median (worst) | 73 (80) m | 71 (81) m |

30 deg was adopted: it met all four conditions set before the runs (no new capsize, every fault still ends as required, roll in races under 45 deg, fewer than 2 cuts in 11 races). Without the damper the guard acts later: the contactor then opened in 3 of 3 runs instead of 2, too few to tell. A dead servo that happens to hold the rudder near straight lets the boat sail on to the fence, up to 277 m, at 25 deg as well as at 30; the roll guard took no part in any of these runs.

## Monte Carlo, 16 random conditions

Wind 0-8 m/s and current 0-0.4 m/s from any direction, GNSS error 0.3-1.2 m, chop, and hull coefficients (thrust, drag, side force, rudder, inertia, mass, roll stiffness, roll moment from drift) all random.

| | finished | time median (worst) | cross-track rms median (worst) | worst single error | closest to a mark | energy median (worst) | false kills | runs with a throttle cut | longest pulse gap |
|---|---|---|---|---|---|---|---|---|---|
| Conservative set | 6/6 | 7:33.4 (7:38.4) | 0.71 (1.51) m | 3.46 m | 15.6 m | 201 (232) Wh | 0 | 0 | 95 ms |
| Fast set | 10/10 | 6:55.2 (6:57.1) | 0.82 (1.24) m | 3.05 m | 14.0 m | 234 (257) Wh | 0 | 0 | 75 ms |


## Faults, injected at race speed with the fast set

"Opened" is the time from the fault to the main contactor opening. Distance is to walking pace (1 m/s over the current).

| fault | speed | contactor opened | stopped after | distance | outside the lane | what the autopilot said | |
|---|---|---|---|---|---|---|---|
| GPS lost, mid straight | 9.7 m/s | 1.19 s | 5.6 s | 28.4 m | 3.5 m | KILL: GPS no 3D fix | ok |
| GPS lost, in a turn | 5.8 m/s | 1.14 s | 3.5 s | 13.7 m | 0.5 m | KILL: GPS no 3D fix | ok |
| GPS denied by RC switch (judge demo) | 9.7 m/s | 1.07 s | 5.5 s | 27.7 m | 3.8 m | KILL: GPS no 3D fix | ok |
| GPS position jumps 50 m | 9.6 m/s | 0.73 s | 5.2 s | 24.9 m | 4.1 m | KILL: GPS position drifts 49m | ok |
| GPS position jumps 12 m | 9.4 m/s | 0.65 s | 5.1 s | 23.4 m | 4.8 m | KILL: GPS position drifts 12m | ok |
| GPS drifts 0.5 m/s sideways | 9.5 m/s | 20.12 s | 24.2 s | 206.7 m | 11.5 m | KILL: GPS position drifts 6m | ok |
| GPS jamming | 9.5 m/s | 0.94 s | 5.4 s | 26.6 m | 3.3 m | KILL: GPS no 3D fix | ok |
| GPS drops to 5 satellites | 9.6 m/s | 1.83 s | 6.1 s | 34.9 m | 2.0 m | KILL: GPS poor 5sat 0.3m | ok |
| compass turns 60 deg, mid straight | 9.6 m/s | 1.05 s | 5.5 s | 27.8 m | 2.1 m | KILL: EKF variance v0.1 p0.0 m1.4 | ok |
| compass 60 deg off from power-up | 0.3 m/s | 0.11 s | 0.0 s | 0.0 m | 4.9 m | KILL: bow 55deg off the course | ok |
| supervisor script stopped | 9.6 m/s | 0.42 s | 5.1 s | 23.5 m | 3.6 m | Scripting: stopped | ok |
| rudder jams hard over | 9.5 m/s | 0.4 s | 5.1 s | 18.5 m | 19.2 m | KILL: rolled 46deg | ok |
| rudder servo dies and holds | 9.5 m/s | 37.95 s | 41.2 s | 276.6 m | 7.7 m | KILL: geofence | ok |
| rudder servo dies and swings free | 9.5 m/s | 9.01 s | 12.2 s | 81.5 m | 14.5 m | KILL: off course by 10m | ok |
| both gyros stop | 9.5 m/s | 0.52 s | 5.3 s | 25.0 m | 6.2 m | - | ok |
| servo supply dead | 9.5 m/s | 0.14 s | 4.9 s | 21.0 m | 5.2 m | KILL: power cut by kill link or red button | ok |
| propeller lost or fouled | 9.7 m/s | 8.72 s | 8.8 s | 26.3 m | 4.8 m | KILL: no way on: weed, grounding or prop | ok |
| battery nearly flat | 9.6 m/s | 69.74 s | 72.3 s | 402.2 m | 0.7 m | KILL: battery critical | ok |
| autopilot freezes, repeats its last pulses | 9.7 m/s | 0.48 s | 5.0 s | 23.3 m | 3.2 m | - | ok |
| STOP on the kill link, or red button | 9.4 m/s | 0.2 s | 4.6 s | 20.0 m | 2.3 m | KILL: power cut by kill link or red button | ok |
| kill link silent | 9.5 m/s | 0.92 s | 5.4 s | 27.7 m | 3.5 m | KILL: power cut by kill link or red button | ok |
| roll damper script crashes | 9.5 m/s | - | sails on at 6.1 m/s | - | 1.3 m | PRD: ipts/pep_rolldamp.lua:51: stopped on purpose | ok |
| roll damper runs too slowly | 9.6 m/s | - | sails on at 6.1 m/s | - | 1.8 m | PRD: too slow (100 ms), roll damping off | ok |
| cooling water blocked | 9.8 m/s | - | sails on at 3.2 m/s | - | 1.6 m | LAP 1/4  1:40.6 | ok |
| RC transmitter off | 9.3 m/s | - | 7.1 s | 39.3 m | 5.4 m | Radio Failsafe | ok |
| pilot flips to MANUAL, rudder hard over | 9.5 m/s | 5.87 s | 11.8 s | 74.6 m | 58.7 m | KILL: geofence | ok |
| pilot flips to MANUAL, sticks centred | 9.5 m/s | - | 5.7 s | 25.4 m | 8.4 m | - | ok |
| pilot disarms | 9.4 m/s | 0.43 s | 4.8 s | 21.6 m | 3.3 m | Throttle disarmed | ok |
| disarm, arm again, no reset on the boat | 9.7 m/s | 0.35 s | 5.2 s | 22.3 m | 5.9 m | KILL: no main power: arm the kill link first | ok |

## What this hull can do in the simulator (calm)

Top speed 11.0 m/s.

| speed | throttle | battery |
|---|---|---|
| 5 m/s | 44 % | 886 W, 18.0 A |
| 6 m/s | 48 % | 1005 W, 20.5 A |
| 7 m/s | 53 % | 1174 W, 24.0 A |
| 8 m/s | 60 % | 1492 W, 30.8 A |
| 8.5 m/s | 63 % | 1683 W, 34.9 A |
| 9 m/s | 67 % | 1885 W, 39.3 A |
| 10 m/s | 75 % | 2411 W, 51.0 A |
| 10.5 m/s | 79 % | 2711 W, 57.9 A |
| 11 m/s | 100 % | 3022 W, 65.1 A |

Steady turns, radius and lean. The rudder limit is 20 deg up to 7 m/s, above that 140 / speed.

| turning at | 10 deg of rudder | 14 deg of rudder | 17 deg of rudder | 20 deg of rudder |
|---|---|---|---|---|
| 5 m/s | 22.9 m, 17 deg | 18.7 m, 23 deg | 15.5 m, 26 deg | 13.6 m, 26 deg |
| 6 m/s | 27.3 m, 19 deg | 20.5 m, 23 deg | 18.1 m, 24 deg | 16.6 m, 28 deg |
| 7 m/s | 32.0 m, 19 deg | 24.7 m, 22 deg | 22.7 m, 26 deg | 20.6 m, 30 deg |
