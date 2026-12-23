# PEP autopilot results

Made by `python -m pep.race_sim all` (official ArduRover 4.7.3 SITL binary, physics from `ardupilot/json_bridge.py`). Do not edit.

Design: `pep/design.yaml` sha256 4d14837d6549, 2.2 m x 0.42 m chine, 38.0 kg, propeller 130 mm x 1.3, rudder 77 cm2.

**Design and settings disagree:**

- design.yaml race.turn_radius is 7.0, the fast set uses 15
- design.yaml race.v_turn is 5.0, the fast set uses 6.2

## Two miles in 8.0 m/s wind and 0.4 m/s cross current

![race](race.png)

| | time | cross-track rms / max | past the mark | closest to a mark | slowest in turns | energy |
|---|---|---|---|---|---|---|
| Conservative set, AUTO | **6:55.3** | 0.91 / 2.17 m | 9.0 m | 7.5 m | 4.52 m/s | 160.5 Wh |
| Fast set, pep_race.lua | **5:49.9** | 1.23 / 2.5 m | 10.6 m | 7.5 m | 5.65 m/s | 189.6 Wh |

Errors are true positions from the physics, so they include the simulated GNSS error (0.6 m 1-sigma per axis).

## Qualifying run, 100 m around a buoy

Finished in 0:25.5, closest to the buoy 5.4 m, 5.9 m past it.

## Faults, injected at race speed with the fast set

"Opened" is the time from the fault to the main contactor opening. Distance is to walking pace (1 m/s over the current).

| fault | speed | contactor opened | stopped after | distance | outside the lane | what the autopilot said | |
|---|---|---|---|---|---|---|---|
| GPS lost, mid straight | 10.6 m/s | 1.31 s | 7.1 s | 39.3 m | 0 m | KILL: GPS no 3D fix | ok |
| GPS lost, in a turn | 6.1 m/s | 1.15 s | 3.5 s | 12.9 m | 0 m | KILL: GPS no 3D fix | ok |
| GPS denied by RC switch (judge demo) | 10.7 m/s | 1.21 s | 7.2 s | 39.2 m | 0 m | KILL: GPS no 3D fix | ok |
| GPS position jumps 50 m | 10.6 m/s | 0.76 s | 6.8 s | 33.6 m | 0 m | KILL: GPS position drifts 49m | ok |
| GPS position jumps 12 m | 10.3 m/s | 0.93 s | 6.6 s | 33.4 m | 0 m | KILL: position jump 12m | ok |
| GPS drifts 0.5 m/s sideways | 10.3 m/s | 18.44 s | 24.5 s | 220.1 m | 0 m | KILL: GPS position drifts 6m | ok |
| GPS jamming | 10.6 m/s | 1.18 s | 7.1 s | 37.2 m | 0.0 m | KILL: GPS no 3D fix | ok |
| GPS drops to 5 satellites | 10.6 m/s | 2.35 s | 8.3 s | 49.4 m | 0 m | KILL: GPS poor 5sat 0.3m | ok |
| compass turns 60 deg, mid straight | 10.7 m/s | 1.09 s | 7.0 s | 36.9 m | 0 m | KILL: EKF variance v0.1 p0.1 m1.2 | ok |
| compass 60 deg off from power-up | 0.0 m/s | 3.94 s | 8.4 s | 36.4 m | 7.3 m | KILL: EKF variance v0.3 p0.1 m1.1 | ok |
| supervisor script stopped | 10.5 m/s | 0.52 s | 6.3 s | 30.9 m | 0 m | Scripting: stopped | ok |
| rudder jams hard over | 10.6 m/s | 2.96 s | 6.5 s | 35.6 m | 20.4 m | KILL: off course by 15m | ok |
| propeller lost or fouled | 10.5 m/s | 10.91 s | 11.6 s | 38.9 m | 0.3 m | KILL: no way on: weed, grounding or prop | ok |
| battery nearly flat | 10.6 m/s | 4.42 s | 10.3 s | 72.6 m | 0 m | KILL: battery critical | ok |
| kill link or red button | 10.5 m/s | 0.17 s | 6.0 s | 27.2 m | 0 m | KILL: power cut by kill link or red button | ok |
| cooling water blocked | 10.8 m/s | - | - | - | 1.3 m | LAP 1/4  1:25.9 | ok |
| RC transmitter off | 10.6 m/s | - | 8.3 s | 49.6 m | 0 m | Radio Failsafe | ok |
| pilot flips to MANUAL, sticks centred | 10.4 m/s | - | 6.6 s | 32.4 m | 0 m | - | ok |
| pilot disarms | 10.3 m/s | 0.62 s | 6.1 s | 28.3 m | 0 m | Throttle disarmed | ok |

## What this hull can do in the simulator (calm)

Top speed 11.9 m/s.

| speed | throttle | battery |
|---|---|---|
| 5 m/s | 42 % | 751 W, 15.4 A |
| 6 m/s | 46 % | 856 W, 17.6 A |
| 7 m/s | 53 % | 1103 W, 22.8 A |
| 8 m/s | 59 % | 1392 W, 29.0 A |
| 8.5 m/s | 63 % | 1576 W, 33.0 A |
| 9 m/s | 66 % | 1773 W, 37.4 A |
| 10 m/s | 75 % | 2258 W, 48.3 A |
| 10.5 m/s | 79 % | 2531 W, 54.6 A |
| 11 m/s | 83 % | 2837 W, 61.8 A |

| turning at | radius at 50 % rudder | 75 % | 100 % |
|---|---|---|---|
| 5 m/s | 21.0 m | 12.7 m | 8.6 m |
| 6 m/s | 24.4 m | 14.5 m | 9.5 m |
| 7 m/s | 26.3 m | 15.4 m | 10.0 m |
| 8 m/s | 28.5 m | 16.3 m | 10.1 m |
