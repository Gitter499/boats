# Wind limit for a race

Made by `python -m pep.crosswind`. Do not edit.

One straight leg of 402 m, 0.4 m/s of current setting downwind, waves as the wind raises them over 600 m of water, 3 wave and gust records per line. Offline model with the gains and limits of the parameter files, without the slowing down off the lane that `pep_race.lua` adds.

**A wind passes if, at every angle, the rudder is at its limit for at most 25 % of the time and the boat stays within 2.5 m of the lane.** Highest wind that passes: slow set 8 m/s, fast set 6 m/s.

Rudder, time at the limit and lean are means over the records, distance and roll the worst of them. Angles are off the bow, wind from port unless marked.

## Slow set, 8.5 m/s, rudder limit 16.5 deg

| wind | angle | waves | rudder needed | time at the limit | off the lane | steady lean | largest roll | |
|---|---|---|---|---|---|---|---|---|
| 5 m/s | 30 deg | 0.06 m | 6.4 deg | 0 % | 1.2 m | 11 deg | 17 deg | passes |
| 5 m/s | 50 deg | 0.06 m | 7.8 deg | 2 % | 1.3 m | 12 deg | 17 deg | passes |
| 5 m/s | 70 deg | 0.06 m | 6.8 deg | 2 % | 1.0 m | 11 deg | 17 deg | passes |
| 5 m/s | 90 deg | 0.06 m | 1.4 deg | 0 % | 0.3 m | 4 deg | 14 deg | passes |
| 5 m/s | 110 deg | 0.06 m | 0.9 deg | 0 % | 0.5 m | 0 deg | 14 deg | passes |
| 6 m/s | 30 deg | 0.07 m | 7.0 deg | 2 % | 1.1 m | 11 deg | 18 deg | passes |
| 6 m/s | 50 deg | 0.07 m | 8.7 deg | 7 % | 1.4 m | 12 deg | 19 deg | passes |
| 6 m/s | 70 deg | 0.07 m | 7.8 deg | 4 % | 1.2 m | 12 deg | 19 deg | passes |
| 6 m/s | 90 deg | 0.07 m | 1.6 deg | 0 % | 0.4 m | 4 deg | 14 deg | passes |
| 6 m/s | 110 deg | 0.07 m | 0.9 deg | 0 % | 0.6 m | 0 deg | 14 deg | passes |
| 7 m/s | 30 deg | 0.09 m | 7.6 deg | 4 % | 1.1 m | 12 deg | 18 deg | passes |
| 7 m/s | 50 deg | 0.09 m | 9.5 deg | 12 % | 1.7 m | 13 deg | 22 deg | passes |
| 7 m/s | 70 deg | 0.09 m | 8.7 deg | 10 % | 1.5 m | 13 deg | 19 deg | passes |
| 7 m/s | 90 deg | 0.09 m | 2.0 deg | 0 % | 0.6 m | 4 deg | 15 deg | passes |
| 7 m/s | 110 deg | 0.09 m | 1.0 deg | 0 % | 0.6 m | 0 deg | 13 deg | passes |
| 8 m/s | 30 deg | 0.10 m | 7.9 deg | 6 % | 1.5 m | 12 deg | 20 deg | passes |
| 8 m/s | 50 deg | 0.10 m | 10.3 deg | 19 % | 2.1 m | 14 deg | 22 deg | passes |
| 8 m/s | 70 deg | 0.10 m | 9.4 deg | 15 % | 1.7 m | 13 deg | 24 deg | passes |
| 8 m/s | 90 deg | 0.10 m | 2.5 deg | 0 % | 1.0 m | 5 deg | 23 deg | passes |
| 8 m/s | 110 deg | 0.10 m | 1.0 deg | 0 % | 1.3 m | 0 deg | 20 deg | passes |
| 8 m/s | 50 deg from starboard | 0.10 m | 10.8 deg | 20 % | 2.1 m | 12 deg | 21 deg | passes |
| 8 m/s | 70 deg from starboard | 0.10 m | 9.7 deg | 14 % | 2.2 m | 12 deg | 19 deg | passes |
| 10 m/s | 30 deg | 0.12 m | 8.6 deg | 12 % | 1.5 m | 13 deg | 21 deg | passes |
| 10 m/s | 50 deg | 0.12 m | 11.3 deg | 31 % | 8.3 m | 15 deg | 26 deg | fails |
| 10 m/s | 70 deg | 0.12 m | 10.5 deg | 25 % | 2.9 m | 14 deg | 26 deg | fails |
| 10 m/s | 90 deg | 0.12 m | 3.4 deg | 0 % | 0.6 m | 5 deg | 20 deg | passes |
| 10 m/s | 110 deg | 0.12 m | 1.4 deg | 1 % | 1.6 m | 1 deg | 33 deg | passes |

## Fast set, 9.5 m/s, rudder limit 14.7 deg

| wind | angle | waves | rudder needed | time at the limit | off the lane | steady lean | largest roll | |
|---|---|---|---|---|---|---|---|---|
| 5 m/s | 30 deg | 0.06 m | 7.1 deg | 2 % | 1.3 m | 11 deg | 19 deg | passes |
| 5 m/s | 50 deg | 0.06 m | 8.6 deg | 10 % | 1.6 m | 12 deg | 20 deg | passes |
| 5 m/s | 70 deg | 0.06 m | 7.5 deg | 6 % | 1.3 m | 11 deg | 18 deg | passes |
| 5 m/s | 90 deg | 0.06 m | 1.7 deg | 0 % | 0.5 m | 5 deg | 15 deg | passes |
| 5 m/s | 110 deg | 0.06 m | 1.2 deg | 0 % | 0.6 m | 1 deg | 12 deg | passes |
| 6 m/s | 30 deg | 0.07 m | 7.6 deg | 6 % | 1.5 m | 11 deg | 19 deg | passes |
| 6 m/s | 50 deg | 0.07 m | 9.4 deg | 17 % | 1.8 m | 13 deg | 20 deg | passes |
| 6 m/s | 70 deg | 0.07 m | 8.5 deg | 14 % | 1.5 m | 12 deg | 20 deg | passes |
| 6 m/s | 90 deg | 0.07 m | 2.0 deg | 0 % | 0.5 m | 5 deg | 13 deg | passes |
| 6 m/s | 110 deg | 0.07 m | 1.2 deg | 0 % | 0.7 m | 0 deg | 13 deg | passes |
| 7 m/s | 30 deg | 0.09 m | 8.1 deg | 10 % | 1.6 m | 12 deg | 20 deg | passes |
| 7 m/s | 50 deg | 0.09 m | 10.1 deg | 26 % | 4.3 m | 13 deg | 23 deg | fails |
| 7 m/s | 70 deg | 0.09 m | 9.2 deg | 20 % | 2.1 m | 13 deg | 22 deg | passes |
| 7 m/s | 90 deg | 0.09 m | 2.3 deg | 0 % | 0.7 m | 5 deg | 14 deg | passes |
| 7 m/s | 110 deg | 0.09 m | 1.3 deg | 0 % | 0.8 m | 1 deg | 15 deg | passes |
| 8 m/s | 30 deg | 0.10 m | 8.5 deg | 14 % | 2.0 m | 12 deg | 20 deg | passes |
| 8 m/s | 50 deg | 0.10 m | 10.6 deg | 34 % | 64.6 m | 14 deg | 23 deg | fails |
| 8 m/s | 70 deg | 0.10 m | 9.7 deg | 26 % | 2.7 m | 13 deg | 24 deg | fails |
| 8 m/s | 90 deg | 0.10 m | 2.7 deg | 0 % | 0.6 m | 5 deg | 16 deg | passes |
| 8 m/s | 110 deg | 0.10 m | 1.3 deg | 0 % | 0.8 m | 0 deg | 16 deg | passes |
| 8 m/s | 50 deg from starboard | 0.10 m | 11.3 deg | 36 % | 69.4 m | 12 deg | 21 deg | fails |
| 8 m/s | 70 deg from starboard | 0.10 m | 10.1 deg | 24 % | 2.6 m | 12 deg | 20 deg | fails |
| 10 m/s | 30 deg | 0.12 m | 9.0 deg | 22 % | 2.6 m | 13 deg | 22 deg | fails |
| 10 m/s | 50 deg | 0.12 m | 10.9 deg | 39 % | 125.0 m | 14 deg | 27 deg | fails |
| 10 m/s | 70 deg | 0.12 m | 10.3 deg | 35 % | 16.1 m | 14 deg | 28 deg | fails |
| 10 m/s | 90 deg | 0.12 m | 3.8 deg | 1 % | 1.0 m | 6 deg | 21 deg | passes |
| 10 m/s | 110 deg | 0.12 m | 1.2 deg | 0 % | 1.2 m | 1 deg | 21 deg | passes |
