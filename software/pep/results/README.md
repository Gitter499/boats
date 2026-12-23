# PEP autopilot results

Made by `python -m pep.race_sim all` (official ArduRover 4.7.3 SITL binary, physics from `ardupilot/json_bridge.py` and `strip_boat.py`). Do not edit.

Design: `pep/design.yaml` sha256 14dfcd9631cd, 2.2 m x 0.42 m chine, 41.8 kg, propeller 130 mm x 1.3, rudder 77 cm2.

## Two miles in 8.0 m/s wind and 0.4 m/s cross current

![race](race.png)

| | time | cross-track rms / max | past the mark | closest to a mark | slowest in turns | energy | roll max / rms | throttle cuts | longest pulse gap |
|---|---|---|---|---|---|---|---|---|---|
| Conservative set | **8:53.9** | 1.22 / 3.41 m | 18.6 m | 14.5 m | 5.67 m/s | 203.2 Wh | 41.2 / 11.2 deg | 1 | 80 ms |
| Fast set | **8:30.6** | 1.24 / 2.9 m | 20.7 m | 14.8 m | 5.65 m/s | 212.6 Wh | 35.5 / 10.9 deg | 1 | 95 ms |
| Fast set, 0.10 m chop on the beam | **6:55.0** | 0.74 / 2.91 m | 19.3 m | 15.6 m | 5.39 m/s | 228.7 Wh | 33.3 / 9.8 deg | 0 | 70 ms |
| Fast set, 0.14 m chop: over the limit | **7:29.9** | 0.84 / 2.54 m | 18.7 m | 15.0 m | 5.57 m/s | 225.0 Wh | 36.1 / 10.4 deg | 1 | 85 ms |

Errors are true positions from the physics, so they include the simulated GNSS error (0.6 m 1-sigma per axis). Throttle cuts: how often the roll guard shut the throttle; after one the boat goes on at 6 m/s. Pulse gap: longest time between two moves of the permission pulse; the kill board opens, for good, at 400 ms.

## The same wind and waves, 4 other records

| | finished | time median (worst) | largest roll, median (worst) | runs with a throttle cut | contactor opened | longest pulse gap |
|---|---|---|---|---|---|---|
| Conservative set | 4/4 | 7:39.6 (8:51.0) | 36 (40) deg | 2 | 0 | 145 ms |
| Fast set | 4/4 | 6:53.6 (6:56.9) | 35 (40) deg | 1 | 0 | 75 ms |

## Wind limit

**A wind passes if, at every angle, the rudder is at its limit for at most 25 % of the time and the boat stays within 2.5 m of the lane.** Highest wind that passes: slow set 8 m/s, fast set 6 m/s.

Offline model, not the autopilot itself: [every wind and angle](wind.md), made by `python -m pep.crosswind`.

## Qualifying run, 100 m around a buoy

Finished in 0:24.5, closest to the buoy 15.7 m, 17.1 m past it.

## Across 0.10 m beam chop at 10 m/s

Runs of 40 s, waves from port and starboard in turn, launched from rest, faults at 15 s. Hull: 6-DOF strip model of `engineering/validation/seakeeping` with 136 N.m of roll moment per rad of drift on top (CFD, 3 deg of yaw), roll stiffness 32 N.m/rad at 10 m/s (25 where marked lowest). The roll guard shuts the throttle past 25 deg beyond the bank of the turn, then holds 6 m/s; it is off where marked, and for plain steering without it.

| | capsized | runs with a throttle cut | contactor opened | largest roll at launch, median (worst) | largest roll after 6 s, median (worst) | messages |
|---|---|---|---|---|---|---|
| roll damper | 0/3 | 0 | 0 | 21 (45) deg | 22 (26) deg |  |
| plain steering, lowest stiffness | 2/3 | 0 | 2 | 28 (73) deg | 92 (92) deg | KILL: EKF variance v# p# m# |
| plain steering and roll guard, lowest stiffness | 0/3 | 2 | 2 | 34 (61) deg | 35 (47) deg | KILL: rolled #deg; LIMP: rolled too far, # m/s; PKS: roll #deg, throttle shut |
| roll damper, lowest stiffness | 0/3 | 0 | 0 | 19 (23) deg | 17 (19) deg |  |
| roll damper, servo lag 0.10 s | 0/3 | 0 | 0 | 23 (27) deg | 24 (28) deg |  |
| roll damper, servo lag 0.20 s | 0/3 | 0 | 0 | 22 (27) deg | 25 (33) deg |  |
| servo dies and holds, lowest stiffness | 0/3 | 1 | 3 | 16 (18) deg | 27 (33) deg | KILL: off course by #m; LIMP: rolled too far, # m/s; PKS: roll #deg, throttle shut |
| servo swings free, no guard, lowest stiffness | 0/3 | 0 | 0 | 18 (24) deg | 21 (25) deg |  |
| servo swings free, lowest stiffness | 0/3 | 0 | 1 | 18 (18) deg | 18 (22) deg | KILL: off course by #m |
| damper script crashes, lowest stiffness | 0/3 | 0 | 1 | 18 (23) deg | 36 (58) deg | KILL: rolled #deg; LIMP: no roll damping, # m/s |
| wrong sign | 0/3 | 0 | 3 | 54 (62) deg | - | KILL: rolled #deg |

## Monte Carlo, 16 random conditions

Wind 0-8 m/s and current 0-0.4 m/s from any direction, GNSS error 0.3-1.2 m, chop, and hull coefficients (thrust, drag, side force, rudder, inertia, mass, roll stiffness, roll moment from drift) all random.

| | finished | time median (worst) | cross-track rms median (worst) | worst single error | closest to a mark | energy median (worst) | false kills | runs with a throttle cut | longest pulse gap |
|---|---|---|---|---|---|---|---|---|---|
| Conservative set | 6/6 | 7:32.9 (7:37.5) | 0.76 (1.5) m | 3.44 m | 15.7 m | 201 (231) Wh | 0 | 0 | 85 ms |
| Fast set | 10/10 | 6:55.1 (6:57.4) | 0.83 (1.25) m | 3.28 m | 14.2 m | 234 (256) Wh | 0 | 0 | 100 ms |


## Faults, injected at race speed with the fast set

"Opened" is the time from the fault to the main contactor opening. Distance is to walking pace (1 m/s over the current).

| fault | speed | contactor opened | stopped after | distance | outside the lane | what the autopilot said | |
|---|---|---|---|---|---|---|---|
| GPS lost, mid straight | 9.6 m/s | 1.22 s | 5.5 s | 29.2 m | 3.5 m | KILL: GPS no 3D fix | ok |
| GPS lost, in a turn | 5.8 m/s | 1.03 s | 3.5 s | 13.2 m | 0.6 m | KILL: GPS no 3D fix | ok |
| GPS denied by RC switch (judge demo) | 9.7 m/s | 1.05 s | 5.4 s | 27.8 m | 2.7 m | KILL: GPS no 3D fix | ok |
| GPS position jumps 50 m | 9.7 m/s | 0.74 s | 5.1 s | 24.6 m | 2.5 m | KILL: GPS position drifts 49m | ok |
| GPS position jumps 12 m | 9.4 m/s | 0.45 s | 4.8 s | 21.6 m | 5.7 m | KILL: GPS position drifts 12m | ok |
| GPS drifts 0.5 m/s sideways | 9.5 m/s | 19.73 s | 24.2 s | 205.5 m | 13.1 m | KILL: GPS position drifts 6m | ok |
| GPS jamming | 9.5 m/s | 0.95 s | 5.5 s | 26.4 m | 3.3 m | KILL: GPS no 3D fix | ok |
| GPS drops to 5 satellites | 9.6 m/s | 2.01 s | 6.3 s | 36.2 m | 2.4 m | KILL: GPS poor 5sat 0.3m | ok |
| compass turns 60 deg, mid straight | 9.6 m/s | 1.02 s | 5.4 s | 27.6 m | 2.1 m | KILL: EKF variance v0.1 p0.0 m1.4 | ok |
| compass 60 deg off from power-up | 0.3 m/s | 0.2 s | 0.0 s | 0.0 m | 4.9 m | KILL: bow 55deg off the course | ok |
| supervisor script stopped | 9.8 m/s | 0.49 s | 5.1 s | 23.0 m | 2.4 m | Scripting: stopped | ok |
| rudder jams hard over | 9.6 m/s | 0.48 s | 4.9 s | 18.2 m | 21.2 m | KILL: rolled 50deg | ok |
| rudder servo dies and holds | 9.5 m/s | 6.73 s | 9.3 s | 62.1 m | 0.6 m | KILL: off course by 11m | ok |
| rudder servo dies and swings free | 9.7 m/s | 7.36 s | 10.6 s | 67.5 m | 15.1 m | KILL: off course by 11m | ok |
| both gyros stop | 9.6 m/s | 0.56 s | 5.3 s | 24.4 m | 5.8 m | - | ok |
| servo supply dead | 9.5 m/s | 0.17 s | 5.0 s | 20.8 m | 4.9 m | KILL: power cut by kill link or red button | ok |
| propeller lost or fouled | 9.5 m/s | 8.67 s | 8.8 s | 25.7 m | 4.7 m | KILL: no way on: weed, grounding or prop | ok |
| battery nearly flat | 9.6 m/s | 68.83 s | 71.8 s | 398.9 m | 0.7 m | KILL: battery critical | ok |
| autopilot freezes, repeats its last pulses | 9.6 m/s | 0.58 s | 5.2 s | 24.9 m | 5.2 m | - | ok |
| STOP on the kill link, or red button | 9.4 m/s | 0.11 s | 4.6 s | 20.0 m | 2.3 m | KILL: power cut by kill link or red button | ok |
| kill link silent | 9.5 m/s | 0.92 s | 5.4 s | 27.5 m | 3.6 m | KILL: power cut by kill link or red button | ok |
| roll damper script crashes | 9.5 m/s | - | sails on at 6.0 m/s | - | 1.3 m | PRD: ipts/pep_rolldamp.lua:51: stopped on purpose | ok |
| roll damper runs too slowly | 9.7 m/s | - | sails on at 6.0 m/s | - | 1.8 m | PRD: too slow (100 ms), roll damping off | ok |
| cooling water blocked | 9.8 m/s | - | sails on at 3.2 m/s | - | 1.7 m | LAP 1/4  1:40.5 | ok |
| RC transmitter off | 9.3 m/s | - | 7.2 s | 39.5 m | 5.4 m | Radio Failsafe | ok |
| pilot flips to MANUAL, rudder hard over | 9.7 m/s | 6.12 s | 11.9 s | 77.4 m | 59.0 m | KILL: geofence | ok |
| pilot flips to MANUAL, sticks centred | 9.5 m/s | - | 5.7 s | 25.6 m | 8.5 m | - | ok |
| pilot disarms | 9.4 m/s | 0.44 s | 4.8 s | 21.5 m | 2.6 m | Throttle disarmed | ok |
| disarm, arm again, no reset on the boat | 9.7 m/s | 0.43 s | 5.2 s | 23.1 m | 6.0 m | KILL: no main power: arm the kill link first | ok |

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
