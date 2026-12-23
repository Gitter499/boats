# Simulated task success, 23 December 2026

**Simulated, not measured.** Course sizes, light behaviour and scoring details are guesses (`assume:` in `software/config/roboboat.yaml`), because no 2027 handbook is published.
The sensor models are estimates. Real water will be harder.

Command: `cd software && python -m sim.montecarlo --n 40 --wind 3 6 9`, seeds 1000 to 1039, code as of commit `cd4d5d5`.
**These runs used a ball launcher that the boat no longer has.** The top Marina tier and the full runs are too high for the present design. Rerun them once the simulator has the ball task removed.

Success is judged by the simulator's referee. "Contact" is any touch of an object.

| Task | Tier | Wind m/s | GNSS | Hydro | Override | Runs | Success | 95 % interval | Runs with contact | Median time s | 90th pct s | Main failure causes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| safe_passage | core | 3 | m10 | ×1 | – | 40 | **95 %** | 83–99 % | 2 | 63 | 67 | contact with exit (1); contact with entry (1) |
| safe_passage | core | 6 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 64 | 71 | – |
| safe_passage | core | 9 | m10 | ×1 | – | 40 | **92 %** | 80–97 % | 2 | 64 | 72 | green passed on the wrong side (1); contact with exit (1); contact with entry (1) |
| safe_passage | advanced | 3 | m10 | ×1 | – | 40 | **98 %** | 87–100 % | 1 | 82 | 89 | contact with entry (1) |
| safe_passage | advanced | 6 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 83 | 94 | – |
| safe_passage | advanced | 9 | m10 | ×1 | – | 40 | **92 %** | 80–97 % | 2 | 84 | 92 | red passed on the wrong side (1); contact with mark (1); contact with entry (1) |
| safe_passage | disruptive | 3 | m10 | ×1 | – | 40 | **95 %** | 83–99 % | 1 | 90 | 105 | green passed on the wrong side (1); contact with entry (1) |
| safe_passage | disruptive | 6 | m10 | ×1 | – | 40 | **82 %** | 68–91 % | 3 | 89 | 104 | red passed on the wrong side (3); green passed on the wrong side (3); contact with mark (1) |
| safe_passage | disruptive | 9 | m10 | ×1 | – | 40 | **85 %** | 71–93 % | 4 | 91 | 114 | contact with mark (2); green passed on the wrong side (2); red passed on the wrong side (1) |
| sprint | core | 3 | m10 | ×1 | – | 40 | **90 %** | 77–96 % | 0 | 25 | 36 | looped the green ball instead (1); looped the red ball instead (1); looped the blue ball instead (1) |
| sprint | core | 6 | m10 | ×1 | – | 40 | **92 %** | 80–97 % | 0 | 24 | 35 | looped the blue ball instead (1); looped the yellow ball instead (1); looped the red ball instead (1) |
| sprint | core | 9 | m10 | ×1 | – | 40 | **82 %** | 68–91 % | 1 | 27 | 43 | looped the green ball instead (3); looped the red ball instead (2); looped the blue ball instead (1) |
| sprint | advanced | 3 | m10 | ×1 | – | 40 | **78 %** | 62–88 % | 2 | 29 | 51 | looped the green ball instead (3); looped the yellow ball instead (2); looped the red ball instead (2) |
| sprint | advanced | 6 | m10 | ×1 | – | 40 | **72 %** | 57–84 % | 3 | 29 | 44 | looped the yellow ball instead (3); looped the green ball instead (3); looped the red ball instead (2) |
| sprint | advanced | 9 | m10 | ×1 | – | 40 | **65 %** | 50–78 % | 3 | 30 | 48 | looped the red ball instead (4); looped the green ball instead (3); looped the yellow ball instead (2) |
| sprint | disruptive | 3 | m10 | ×1 | – | 40 | **72 %** | 57–84 % | 2 | 31 | 36 | looped the yellow ball instead (3); looped the red ball instead (2); looped the green ball instead (2) |
| sprint | disruptive | 6 | m10 | ×1 | – | 40 | **78 %** | 62–88 % | 1 | 29 | 36 | looped the yellow ball instead (2); looped the red ball instead (2); looped the unknown ball instead (2) |
| sprint | disruptive | 9 | m10 | ×1 | – | 40 | **70 %** | 55–82 % | 4 | 31 | 41 | looped the unknown ball instead (3); contact with ball (3); looped the yellow ball instead (2) |
| marina | core | 3 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 32 | 37 | – |
| marina | core | 6 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 32 | 37 | – |
| marina | core | 9 | m10 | ×1 | – | 40 | **92 %** | 80–97 % | 3 | 32 | 40 | contact with finger (2); contact with pier (1) |
| marina | advanced | 3 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 37 | 43 | – |
| marina | advanced | 6 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 38 | 43 | – |
| marina | advanced | 9 | m10 | ×1 | – | 40 | **90 %** | 77–96 % | 4 | 38 | 46 | contact with finger (2); contact with pier (2) |
| marina | disruptive | 3 | m10 | ×1 | – | 40 | **98 %** | 87–100 % | 0 | 70 | 84 | water not delivered (1) |
| marina | disruptive | 6 | m10 | ×1 | – | 40 | **98 %** | 87–100 % | 1 | 71 | 83 | contact with finger (1) |
| marina | disruptive | 9 | m10 | ×1 | – | 40 | **85 %** | 71–93 % | 6 | 75 | 87 | contact with finger (3); contact with pier (3) |
| delivery | core | 3 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 23 | 52 | – |
| delivery | core | 6 | m10 | ×1 | – | 40 | **98 %** | 87–100 % | 1 | 21 | 65 | contact with other (1) |
| delivery | core | 9 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 26 | 54 | – |
| delivery | advanced | 3 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 45 | 75 | – |
| delivery | advanced | 6 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 46 | 71 | – |
| delivery | advanced | 9 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 52 | 80 | – |
| delivery | disruptive | 3 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 59 | 74 | – |
| delivery | disruptive | 6 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 64 | 80 | – |
| delivery | disruptive | 9 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 63 | 82 | – |
| dynamic_response | core | 3 | m10 | ×1 | – | 40 | **98 %** | 87–100 % | 0 | 21 | 27 | rally point not held (1) |
| dynamic_response | core | 6 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 22 | 26 | – |
| dynamic_response | core | 9 | m10 | ×1 | – | 40 | **100 %** | 91–100 % | 0 | 22 | 28 | – |

## All five tasks in one run

Command: `python -m sim.montecarlo --n 20 --wind 6 --only mission`. A run counts only if **every** task succeeds. Only 20 runs per tier, so the intervals are wide.

| Task | Tier | Wind m/s | GNSS | Hydro | Override | Runs | Success | 95 % interval | Runs with contact | Median time s | 90th pct s | Main failure causes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mission | core | 6 | m10 | ×1 | – | 20 | **60 %** | 39–78 % | 2 | 401 | 462 | 1 vessels not watered (2); safe_passage: green passed on the wrong side (2); safe_passage: red passed on the wrong side (2) |
| mission | advanced | 6 | m10 | ×1 | – | 20 | **20 %** | 8–42 % | 6 | 323 | 475 | safe_passage: red passed on the wrong side (3); sprint: looped the yellow ball instead (2); sprint: contact with post (2) |
| mission | disruptive | 6 | m10 | ×1 | – | 20 | **15 %** | 5–36 % | 4 | 336 | 484 | safe_passage: red passed on the wrong side (9); 3 vessels not watered (3); sprint: target not looped (1) |
