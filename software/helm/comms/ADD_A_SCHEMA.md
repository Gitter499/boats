# Adding a season's RoboCommand schema

RoboNation had not published the RoboBoat 2027 schema on 2026-12-23. When it appears, one new Python file is enough. The queue,
rate limit, reconnect, relay, acknowledgements and lat/lon conversion do not change. A test adds a made-up 2027 schema this way
(`test_new_season_schema_is_one_file`).

**Until then the boat only reports.** `roboboat2026` is one-way: its schema has no message to the boat, `decode` returns nothing. No
delivery order, rally point, keep-out zone or all-clear can arrive, so Supply Drop and Dynamic Response do not start at an event that runs
the 2026 schema. `robotx2026` is two-way and proves that the path from server to behaviour works, but RoboBoat does not use it.

**A run start is ignored on purpose**, in every backend. It is decoded and shown on the shore page. The mission starts when the pilot
hands over with ch7: a message from the network must not set a boat in motion. If the 2027 rules demand a start by RoboCommand, change
`MissionExecutive.tasking`, not the backend.

1. Generate or copy the bindings: add the new `*_pb2.py` paths to `vendor/robocommand/update.sh` and run it on a fresh checkout.
2. Copy the closest backend to `backends/roboboat2027.py`. For one-way TCP start from `roboboat2026.py`; for MQTT or any tasking
   start from `robotx2026.py`.
3. Edit the enum tables at the top, then the five methods described in `backends/__init__.py`. Field names on our side are listed
   in `wire.py`. Return `[]` for reports the season has no message for. In `decode`, set `'ack': True` on commands that need one.
4. Set `backend: roboboat2027` in `config/comms.yaml` and add a `roboboat2027:` section with host and port.
5. Copy the matching test in `tests/test_comms_interop.py` and run it against RoboNation's new test server.

If two-way messages come over the 2026 TCP framing, `TcpFramed` already receives and deframes them; only `decode` is needed. If
tasking contains an idea that is not in `wire.TASKING_FIELDS`, add the word there. Never add one that steers, arms or changes mode.

Task names in `robotx2026`: the sprint has none that fits (RobotX has safe passage, survey and repair, logistics and incident), so its
heartbeats say TASK_UNKNOWN. The 2027 file needs a real entry for `sprint`.

`shapes` for `deliver_water` and `deliver_ball` (which this boat skips, sim/results/ball.md) are `cruciform`, `circle`, `square`, `triangle`. No published schema carries them yet.
