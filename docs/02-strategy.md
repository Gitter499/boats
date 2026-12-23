# Strategy: where the points are

**Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.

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
- **Plan for one run.** ASNE's slides offer a second run only if time is left, to teams that had "extenuating conditions" in the first. So the first
  run uses the conservative parameter set, to bank 40 points. The fast set is used only if every test has passed (Gate 3) or a second run is granted.
- Simulated times: conservative set 7:33, fast set 6:55. **Only the fast set beats 7:15**; the conservative set is for the 40 points.
- One pack set holds one run, and nobody may charge on site. The parts list has a second set.
- Race at 9.5 m/s first. 10 m/s waits for a measured motor resistance and a full-distance energy run.

**Why Autonomy and not another division.** The autopilot, kill link and tuning carry over from RoboBoat. The payload is 30 lb instead of
the Open division's 60 lb. **Budget Warrior is not a fallback:** with a separate 12 V side and all small parts counted, the boat is over that division's
$1,500 cap (`bom/out/summary.md`). If the autonomy is late, ask ASNE whether the boat may race by remote control in another division. Its FAQ says teams have switched as late as the week before.

## RoboBoat: build what unlocks the most tasks

| Capability | Safe Passage | Sprint | Marina | Delivery | Dynamic Response | Priority |
|---|:-:|:-:|:-:|:-:|:-:|---|
| Waypoints, circling, buoy side-passing | ● | ● | ● | ● | ● | 1 |
| Red/green/black/blue detection | ● | ● | ● | ● | | 1 |
| RoboCommand reports and tasking | ● | ● | ● | ● | ● | 1 |
| Holding position and sliding sideways | | | ● | ● | ● | 2 |
| Aimed water jet | | | ● Advanced | ● all tiers | | 3 |
| Sail shape recognition | | | | ● | | 3 |
| Hydrophones | | ● Advanced+ | | | | 4 |
| Ball delivery | | | ● Disruptive, when the light is blue | | | dropped |
| Second vessel | | | | | ● Advanced+ | not planned |

The **water jet serves two tasks at five of their six tiers; hydrophones serve one task.** All three mission badges are built from Safe Passage,
Navigate the Marina and Dynamic Response at set levels, so those three tasks come before Sprint and Delivery.

**Messages are half ready.** The boat reports in the 2026 format. Delivery orders and rally points can only arrive once RoboNation publishes the 2027 format, so Delivery and Dynamic Response wait for it.

**Why no balls.** In simulation about one ball in five arrived without contact, and half the runs touched the other vessel (`docs/03-design-log.md`, iteration 6).
The Marina task at its top tier asks for water (red) or a ball (blue), so the boat can finish that tier only when the light is red. The other two Marina tiers and all of Delivery need no ball.
The 2027 point values are not published, so we count tiers, not points: 12 of the 13 single-boat tiers stay fully open, hydrophones included.

Nothing rewards raw thrust this year, and hull drag at 2 m/s is about 13 N. **Wind sets thruster size**, which is why the boat has four
modest thrusters in an X layout (it can hold station beam-on to a gust and move sideways into a slip) instead of two strong ones.

## Shared between boats

One autopilot family, one kill-link design, one radio, one parameter workflow. The camera computer goes to PEP after February to chase
the "extra points for greater levels of autonomy". Each boat still has its own autopilot and kill receiver, so losing one boat never stops the other.
