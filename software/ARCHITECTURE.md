# Software architecture

One Python process on the boat computer, one autopilot, one independent kill link. No ROS: the graph has five
nodes and one machine, and every hour spent on middleware comes out of a 57-day schedule. `helm/types.py` is the contract.

```
 camera ─► perception ─► tracker (landmark map) ─┐
 hydrophones ─► acoustics (pinger bearing) ──────┤
 autopilot (EKF nav) ─► NavState ────────────────┼─► mission executive ─► behaviour (task) ─► Command
 RoboCommand ◄─► OCS relay ◄─► comms ────────────┘         │                                   │
                                                   safety supervisor ◄─ geofence, stale nav ───┤
                                                                                               ▼
                                          MavlinkVehicle: RC override (steer/throttle/lateral) ─► ArduRover mixer ─► ESCs
 KILL: separate 915 MHz link + red button ─► contactor. Software is not in this path.
```

| Package | Owns |
|---|---|
| `helm/control` | allocation, station-keeping (DP), line-of-sight path following, speed control |
| `helm/perception` | camera model, colour/shape/light detection, landmark tracker |
| `helm/acoustics` | pinger bearing from two or more hydrophones |
| `helm/mission` | behaviours for the five 2027 tasks, executive, safety supervisor |
| `helm/comms` | RoboCommand backends (2026 TCP frame, MQTT command/report), OCS relay |
| `helm/drivers` | MAVLink vehicle, camera, payload |
| `sim` | 3-DOF vehicle physics, course worlds, sensor models, referee/scorer, ArduPilot JSON bridge |
| `pep` | PEP race: course generator, ArduRover parameters, Lua race supervisor, SITL race test |

Rules: behaviours only read `Context` and return commands; no wall-clock time in logic; everything steppable in simulated
time; every tunable lives in `config/*.yaml`; every behaviour has a simulator test with wind, current and detection noise.
