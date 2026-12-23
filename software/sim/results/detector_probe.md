# What stays from frame to frame, and what is out of sight

Written by `python -m sim.probe_detector`: the detector of helm/perception on rendered scenes. An upper bound, like helm/perception/results/detector.md. sim.detector in config/roboboat.yaml follows it.

Samples: 11 scenes, 40 close views, 72 turned views. The full set is 48, 84 and 180; a smaller one is a first look, not a statistic. These rows were taken with
the draft of this tool: same detector and same questions, but the detector has not been run on them a second time.

## Five frames of one scene, 0.4 s apart

| object | looks | missed | missed again after a miss | range error rms between objects | within one object |
|---|---|---|---|---|---|
| buoy | 162 | 0.04 | 0.60 of 5 | 4.1 % | 5.1 % |
| beacon | 128 | 0.05 | 0.80 of 5 | 6.8 % | 7.4 % |
| vessel | 55 | 0.00 | – | 9.4 % | 9.1 % |
| dock | 12 | 0.00 | – | 2.2 % | 2.5 % |

## Vessel seen from the side, close

| camera to middle of vessel m | views | seen | mean range error m | rms m |
|---|---|---|---|---|
| 1 | 6 | 0.00 | – | – |
| 1.15 | 6 | 0.17 | +0.24 | 0.24 |
| 1.3 | 6 | 1.00 | +0.14 | 0.15 |
| 1.6 | 6 | 1.00 | -0.06 | 0.08 |
| 2 | 6 | 1.00 | -0.05 | 0.11 |
| 2.5 | 5 | 1.00 | +0.05 | 0.14 |
| 3.2 | 5 | 1.00 | +0.07 | 0.22 |

## Vessel turned away from broadside: seen / sail read

| degrees | 3 m | 6 m | 10 m |
|---|---|---|---|
| 0 | 1.00 / 0.67 | 1.00 / 1.00 | 1.00 / 1.00 |
| 10 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| 20 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| 30 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| 40 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| 50 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| 60 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| 70 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| 80 | 0.00 / 0.00 | 1.00 / 1.00 | 1.00 / 0.00 |
| 90 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
