# Strategy: where the points are

## PEP: finish first, then go fast

| Points | For | Our plan |
|---|---|---|
| 40 | White paper (20) and video (20) | Analysis, test data and risk register already structured to the rubric |
| 40 | 10 per completed half mile | Reliability |
| 20 / 16 / 12 / 8 / 4 | Placing 1st to 5th | Speed |

[PEP26 Autonomy results](https://www.navalengineers.org/PEP26): 1st William & Mary, 7:15, 88.7 points. 2nd VCU, **38:26**, 73.0.
Only those two have a published finishing time; third place scored 51.5.

- **Finishing at walking pace would have placed second.** The field loses on reliability, not power.
- **First place needs under 7:15**, an average of 7.4 m/s (16.5 mph) including turns.
- The slides describe two launch opportunities if time allows. **Run 1 is the conservative parameter set, to bank 40 points.
  Run 2 is the fast set.**

**Why Autonomy and not another division.** The autopilot, kill link and tuning carry over from RoboBoat. The payload is 30 lb instead of
the Open division's 60 lb. Budget Warrior had only three ranked entries in 2026 and its winner did not finish the distance (1.75 miles, 69.7
points), which makes it the easiest podium. The boat is therefore built to stay under Budget Warrior's $1,500 cap so you can switch
if ASNE allows it.

## RoboBoat: build what unlocks the most tasks

| Capability | Safe Passage | Sprint | Marina | Delivery | Dynamic Response | Priority |
|---|:-:|:-:|:-:|:-:|:-:|---|
| Waypoints, circling, buoy side-passing | ● | ● | ● | ● | ● | 1 |
| Red/green/black/blue detection | ● | ● | ● | ● | | 1 |
| RoboCommand reports and tasking | ● | ● | ● | ● | ● | 1 |
| Holding position and sliding sideways | | | ● | ● | ● | 2 |
| Aimed water jet | | | ● Advanced | ● all tiers | | 3 |
| Sail shape recognition | | | | ● | | 3 |
| Racquetball launcher | | | ● Disruptive | | | 4 |
| Hydrophones | | ● Advanced+ | | | | 5 |
| Second vessel | | | | | ● Advanced+ | not planned |

The **water jet serves two tasks at five of their six tiers; hydrophones serve one task.** All three mission badges are built from Safe Passage,
Navigate the Marina and Dynamic Response at set levels, so those three tasks come before Sprint and Delivery.

Nothing rewards raw thrust this year, and hull drag at 2 m/s is about 10 N. **Wind sets thruster size**, which is why the boat has four
modest thrusters in an X layout (it can hold station beam-on to a gust and move sideways into a slip) instead of two strong ones.

## Shared between boats

One autopilot family, one kill-link design, one radio, one parameter workflow. The camera computer goes to PEP after February to chase
the "extra points for greater levels of autonomy". Each boat still has its own autopilot and kill receiver, so losing one boat never stops the other.
