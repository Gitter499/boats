# Simulated task success, 23 December 2026

**Simulated, not measured.** Course sizes, light behaviour and scoring details are guesses (`assume:` in `software/config/roboboat.yaml`), because no 2027 handbook is published.
The sensor models are estimates. Real water will be harder.

The final runs use the shipped configuration and the final boat data. All tables, failure causes and settings: [`software/sim/results/montecarlo.md`](../../../software/sim/results/montecarlo.md).
An earlier table on this page came from an older design that could still deliver balls. It is in the git history.

Success is judged by the simulator's referee. None of the runs was used to tune the program.

| Task, tier Core, 100 runs each | Wind 3 m/s | 6 m/s | 9 m/s |
|---|---|---|---|
| Safe passage | 99 % | 99 % | 97 % |
| Sprint | 99 % | 100 % | 98 % |
| Marina | 100 % | 98 % | 93 % |
| Delivery, water | 100 % | 99 % | 99 % |
| Dynamic response | 100 % | 100 % | 98 % |

98 of 100 means 93 to 99 % with 95 % confidence. Something was touched in 2, 3 and 11 of 500 runs at 3, 6 and 9 m/s.

**All five tasks in one run**, Core, 6 m/s wind: 58 of 60 (89 to 99 %), about 6 minutes.

**Higher tiers** at 3 / 6 / 9 m/s (60 / 100 / 60 runs):

| Task | Advanced | Disruptive |
|---|---|---|
| Safe passage | 97 / 100 / 95 % | 97 / 97 / 98 % |
| Sprint | 100 / 100 / 95 % | 100 / 97 / 100 % |
| Marina | 100 / 98 / 93 % | 96 / 93 / 88 % of the courses that end with water; none of those that end with a ball |
| Delivery, water | 97 / 99 / 98 % | 95 / 96 / 97 % |
| Dynamic response | not built, needs a second boat | not built |
