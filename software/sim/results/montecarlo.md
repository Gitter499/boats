# Monte Carlo results

Simulated, judged by the referee in `sim/referee.py`; nothing here has been on the water. Seeds from 10000 up unless noted; none of them was used while the software was tuned. M10 GNSS noise (1.5 m CEP) and the detector errors measured on rendered scenes. In every run each drag and added-mass coefficient is off by up to 15 % and each thruster by up to 5 %, unknown to the controller. The pictures beside this file show one successful run each. A run counts as a success only if the referee saw no fault at all; any contact is a failure. Times are over the runs that finished the task, with or without a fault on the way.

## Shipped configuration: every task at Core

This is `config/roboboat.yaml` as it is in the repository.

| Task | Tier | Wind m/s | GNSS | Hydro | Override | Runs | Success | 95 % interval | Runs with contact | Median time s | 90th pct s | Main failure causes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| safe_passage | core | 3 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 1 | 65 | 76 | contact with exit (1) |
| safe_passage | core | 6 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 1 | 65 | 71 | contact with mark (1) |
| safe_passage | core | 9 | m10 | ×1 | – | 100 | **100 %** | 96–100 % | 0 | 66 | 76 | – |
| sprint | core | 3 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 1 | 26 | 37 | contact with ball (1) |
| sprint | core | 6 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 1 | 26 | 36 | contact with ball (1) |
| sprint | core | 9 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 0 | 28 | 37 | looped the black ball instead (1) |
| marina | core | 3 | m10 | ×1 | – | 100 | **98 %** | 93–99 % | 2 | 33 | 38 | contact with finger (1); contact with pier (1) |
| marina | core | 6 | m10 | ×1 | – | 100 | **98 %** | 93–99 % | 2 | 34 | 40 | contact with finger (1); contact with pier (1) |
| marina | core | 9 | m10 | ×1 | – | 100 | **94 %** | 88–97 % | 4 | 34 | 39 | not docked in the GREEN slip (2); contact with pier (2); contact with finger (2) |
| delivery | core | 3 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 1 | 18 | 61 | contact with other (1) |
| delivery | core | 6 | m10 | ×1 | – | 100 | **100 %** | 96–100 % | 0 | 19 | 53 | – |
| delivery | core | 9 | m10 | ×1 | – | 100 | **100 %** | 96–100 % | 0 | 18 | 60 | – |
| dynamic_response | core | 3 | m10 | ×1 | – | 100 | **98 %** | 93–99 % | 2 | 22 | 26 | contact with vessel (2) |
| dynamic_response | core | 6 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 1 | 22 | 26 | contact with vessel (1) |
| dynamic_response | core | 9 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 1 | 22 | 27 | contact with vessel (1) |

## Higher tiers

Run before the camera position was corrected from 0.38 to 0.34 m; at Core the correction changed nothing that can be told from chance.

Not what the files ship with. See *Raise a tier* in the README. Marina Disruptive ends with water or a ball, depending on the course. The boat has nothing to deliver a ball with ([ball.md](ball.md)); those runs have a row of their own and count as failed.

| Task | Tier | Wind m/s | GNSS | Hydro | Override | Runs | Success | 95 % interval | Runs with contact | Median time s | 90th pct s | Main failure causes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| safe_passage | advanced | 3 | m10 | ×1 | – | 60 | **97 %** | 89–99 % | 0 | 87 | 100 | green passed on the wrong side (2) |
| safe_passage | advanced | 6 | m10 | ×1 | – | 100 | **100 %** | 96–100 % | 0 | 86 | 103 | – |
| safe_passage | advanced | 9 | m10 | ×1 | – | 60 | **95 %** | 86–98 % | 1 | 89 | 99 | red passed on the wrong side (1); green passed on the wrong side (1); contact with mark (1) |
| safe_passage | disruptive | 3 | m10 | ×1 | – | 60 | **97 %** | 89–99 % | 1 | 96 | 120 | red passed on the wrong side (1); contact with mark (1) |
| safe_passage | disruptive | 6 | m10 | ×1 | – | 100 | **97 %** | 92–99 % | 0 | 95 | 125 | red passed on the wrong side (2); green passed on the wrong side (1) |
| safe_passage | disruptive | 9 | m10 | ×1 | – | 60 | **98 %** | 91–100 % | 0 | 96 | 119 | red passed on the wrong side (1) |
| sprint | advanced | 3 | m10 | ×1 | – | 60 | **100 %** | 94–100 % | 0 | 31 | 38 | – |
| sprint | advanced | 6 | m10 | ×1 | – | 100 | **100 %** | 96–100 % | 0 | 31 | 40 | – |
| sprint | advanced | 9 | m10 | ×1 | – | 60 | **95 %** | 86–98 % | 2 | 34 | 43 | contact with ball (2); looped the black ball instead (1); target not looped (1) |
| sprint | disruptive | 3 | m10 | ×1 | – | 60 | **100 %** | 94–100 % | 0 | 30 | 40 | – |
| sprint | disruptive | 6 | m10 | ×1 | – | 100 | **97 %** | 92–99 % | 2 | 32 | 44 | exited away from the END buoy (1); contact with ball (1); contact with post (1) |
| sprint | disruptive | 9 | m10 | ×1 | – | 60 | **100 %** | 94–100 % | 0 | 34 | 44 | – |
| marina | advanced | 3 | m10 | ×1 | – | 60 | **100 %** | 94–100 % | 0 | 41 | 46 | – |
| marina | advanced | 6 | m10 | ×1 | – | 100 | **98 %** | 93–99 % | 2 | 41 | 45 | contact with finger (1); contact with pier (1) |
| marina | advanced | 9 | m10 | ×1 | – | 60 | **93 %** | 84–97 % | 4 | 41 | 49 | contact with pier (2); contact with finger (2) |
| marina | disruptive, ball (skipped) | 3 | m10 | ×1 | – | 35 | **0 %** | 0–10 % | 0 | – | – | ball not delivered (35) |
| marina | disruptive, water | 3 | m10 | ×1 | – | 25 | **96 %** | 80–99 % | 0 | 78 | 97 | water not delivered (1) |
| marina | disruptive, ball (skipped) | 6 | m10 | ×1 | – | 84 | **0 %** | 0–4 % | 3 | – | – | ball not delivered (84); contact with finger (3) |
| marina | disruptive, water | 6 | m10 | ×1 | – | 76 | **93 %** | 86–97 % | 2 | 79 | 94 | water not delivered (3); contact with pier (1); contact with finger (1) |
| marina | disruptive, ball (skipped) | 9 | m10 | ×1 | – | 35 | **0 %** | 0–10 % | 2 | – | – | ball not delivered (35); contact with pier (1); contact with finger (1) |
| marina | disruptive, water | 9 | m10 | ×1 | – | 25 | **88 %** | 70–96 % | 3 | 76 | 100 | contact with finger (2); contact with pier (1) |
| delivery | advanced | 3 | m10 | ×1 | – | 60 | **97 %** | 89–99 % | 0 | 50 | 87 | 2 vessels not watered (2) |
| delivery | advanced | 6 | m10 | ×1 | – | 100 | **99 %** | 95–100 % | 0 | 52 | 93 | 2 vessels not watered (1) |
| delivery | advanced | 9 | m10 | ×1 | – | 60 | **98 %** | 91–100 % | 1 | 51 | 88 | contact with assigned (1) |
| delivery | disruptive | 3 | m10 | ×1 | – | 60 | **95 %** | 86–98 % | 1 | 80 | 125 | 3 vessels not watered (2); contact with other (1) |
| delivery | disruptive | 6 | m10 | ×1 | – | 100 | **96 %** | 90–98 % | 2 | 81 | 132 | 3 vessels not watered (2); contact with other (2) |
| delivery | disruptive | 9 | m10 | ×1 | – | 60 | **97 %** | 89–99 % | 1 | 82 | 125 | 3 vessels not watered (1); contact with other (1) |

## All five tasks in one run

Supply Drop and Dynamic Response break in during the first half of the run. A mission succeeds only if all five tasks succeed. Higher tiers were not run as whole missions with the final version.

**109 of 120 missions succeed, 91 %.** Seeds 10000 to 10059 at 6 m/s, seeds 1000 to 1019 at all three winds; the second group is the default of the program and may have been seen during development. An earlier batch of 60 gave 58: that was luck. The camera moved from 0.38 to 0.34 m in between, but on the same 120 missions the old position gives 108.

**Open: the boat can leave the course.** In 2 of the 120 (seed 1010, two winds) it ran at up to 1.9 m/s towards the edge at the end of Sprint while its position was 1.2 m off, and crossed the line by 0.2 m. The margin to the fence is 1 m, the position error is typically 1.5 m. A margin of 2.5 m (`mission.safety.geofence_margin_m`) cures both, but on 60 other missions it gave 54 successes against 56, so by the rule set beforehand it was not adopted. Simple answer on the day: enter a fence that lies 1.5 m inside the real edge.

| Task | Tier | Wind m/s | GNSS | Hydro | Override | Runs | Success | 95 % interval | Runs with contact | Median time s | 90th pct s | Main failure causes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mission | core | 3 | m10 | ×1 | – | 20 | **90 %** | 70–97 % | 0 | 393 | 436 | sprint: START buoy not visited (1); safe_passage: left the course (1); delivery: left the course (1) |
| mission | core | 6 | m10 | ×1 | – | 80 | **91 %** | 83–96 % | 4 | 360 | 420 | safe_passage: left the course (1); delivery: left the course (1); sprint: left the course (1) |
| mission | core | 9 | m10 | ×1 | – | 20 | **90 %** | 70–97 % | 1 | 383 | 477 | sprint: target not looped (1); safe_passage: contact with exit (1); sprint: START buoy not visited (1) |

## Boat differs from the model

All drag and added-mass coefficients of the simulated boat times 0.7 or 1.3, on top of the random spread; the controller keeps the values of `design.yaml`. Core, 6 m/s.

| Task | Tier | Wind m/s | GNSS | Hydro | Override | Runs | Success | 95 % interval | Runs with contact | Median time s | 90th pct s | Main failure causes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| safe_passage | core | 6 | m10 | ×0.7 | – | 50 | **96 %** | 87–99 % | 2 | 65 | 71 | contact with mark (1); contact with entry (1) |
| safe_passage | core | 6 | m10 | ×1.3 | – | 50 | **98 %** | 90–100 % | 0 | 66 | 72 | EXIT not circled counterclockwise (1) |
| sprint | core | 6 | m10 | ×0.7 | – | 50 | **100 %** | 93–100 % | 0 | 24 | 37 | – |
| sprint | core | 6 | m10 | ×1.3 | – | 50 | **100 %** | 93–100 % | 0 | 27 | 37 | – |
| marina | core | 6 | m10 | ×0.7 | – | 50 | **98 %** | 90–100 % | 1 | 34 | 44 | contact with finger (1) |
| marina | core | 6 | m10 | ×1.3 | – | 50 | **98 %** | 90–100 % | 1 | 34 | 41 | contact with finger (1) |
| delivery | core | 6 | m10 | ×0.7 | – | 50 | **98 %** | 90–100 % | 0 | 19 | 51 | 1 vessels not watered (1) |
| delivery | core | 6 | m10 | ×1.3 | – | 50 | **100 %** | 93–100 % | 0 | 22 | 53 | – |
| dynamic_response | core | 6 | m10 | ×0.7 | – | 50 | **100 %** | 93–100 % | 0 | 22 | 26 | – |
| dynamic_response | core | 6 | m10 | ×1.3 | – | 50 | **100 %** | 93–100 % | 0 | 22 | 27 | – |

## The hull numbers were corrected on the last day

Added mass, turning inertia and drag in `design.yaml` now come from the finished flow and seakeeping studies. Before the tables above were run again, the old and the new sideways and turning values were compared on 60 seeds each (7000 to 7059, not used in the tables), shipped configuration. "Boat only" means that the controller still believes the old values.

| Task | Wind m/s | Success of 60: old / new / new in the boat only | Median time s: old / new / new in the boat only |
|---|---|---|---|
| safe_passage | 6 | 60 / 60 / 60 | 66.1 / 65.9 / 66.1 |
| sprint | 6 | 59 / 60 / 58 | 24.9 / 26.3 / 25.5 |
| marina | 6 | 59 / 60 / 59 | 33.7 / 34.0 / 34.8 |
| marina | 9 | 59 / 60 / 59 | 34.2 / 34.6 / 36.0 |
| delivery | 6 | 59 / 60 / 60 | 17.8 / 18.1 / 18.0 |
| dynamic_response | 6 | 60 / 60 / 60 | 22.9 / 22.1 / 23.3 |

No difference in success or time is larger than chance. 60 seeds only show a loss of about 10 points or more; a smaller one could be hidden. Nothing in the controller was changed for the new values.

Limits of the boat with the new values, computed without navigation noise:

- **Sideways:** 0.5 m/s needs 22 of the 28 N each thruster can give, in calm water. Against 9 m/s wind it reaches only 0.40 m/s.
- **Holding still in beam wind:** within 0.2 m up to 9 m/s. Above that gusts are stronger than the thrusters: 0.2 to 0.6 m at 10 m/s, 1.3 to 4 m at 11 m/s, 3 to 7 m at 12 m/s (six gust series of 90 s, mean wind on the beam).
- **Turning:** 90 degrees in 2.3 s with 1 degree of overshoot. If the controller had wrong values by the size of this correction, 4.3 s and 9 degrees.

