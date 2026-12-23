# Software

RoboBoat autonomy, its simulators, and the ArduRover setup of both boats. How the parts fit together: [ARCHITECTURE.md](ARCHITECTURE.md).

| Folder | What is in it |
|---|---|
| `helm/` | The program on the RoboBoat's computer. `run.py` starts it, `runlog.py` records it |
| `config/` | Every number you may change. `course.yaml` is for the venue, `roboboat.yaml` for behaviour, `perception.yaml` for the camera, `comms.yaml` for RoboCommand |
| `deploy/` | Service file and package list for the boat's computer |
| `ocs/` | Shore laptop: relay between boat and RoboCommand |
| `ardupilot/` | Parameters and scripts for both autopilots, firmware simulator |
| `sim/` | Course simulator and referee |
| `tools/` | Camera calibration, colour tuning, debrief after a run |
| `pep/` | PEP race boat: course, checklist, log analysis |
| `tests/` | `python -m pytest tests` |

Run every command from this folder.

## Set up the Raspberry Pi 5 (once, about an hour)

1. Raspberry Pi OS Lite, 64 bit. User `pi`, Wi-Fi of the team router, SSH on.
2. Serial port to the autopilot: `sudo raspi-config`, Interface Options, Serial Port. Login shell **No**, hardware **Yes**. Check that `/boot/firmware/config.txt` has `dtparam=uart0=on`. Reboot. `/dev/ttyAMA0` must exist.
3. Program:
   ```
   sudo apt install -y git python3-venv python3-gpiozero python3-lgpio alsa-utils
   git clone <this repository> ~/boats && cd ~/boats
   python3 -m venv --system-site-packages .venv
   .venv/bin/pip install -r software/deploy/requirements.txt
   ```
4. Wires on the 40-pin header:

   | Pin | Goes to |
   |---|---|
   | 2 and 4 | 5.2 V from the converter |
   | 6 and 14 | ground of the converter |
   | 8 (TX) / 10 (RX) | autopilot RX1 / TX1 |
   | 11 (GPIO 17) | KILL_OK of the kill board. **Measure it first: more than 3.3 V destroys the Pi** |
   | 9 | signal ground of KILL_OK |

   Fed through the header, the Pi 5 cannot ask the supply what it can do, assumes 3 A and limits its USB ports, so the camera may drop out. Tell it: `sudo -E rpi-eeprom-config --edit`, add the line `PSU_MAX_CURRENT=5000`, save, reboot.
5. Camera: `ls /dev/v4l/by-id/`. Put the path that ends in `index0` in `config/perception.yaml` under `driver: source:`. A plain `0` can become `1` after the plug wobbles.
6. `config/comms.yaml`: address of the shore laptop and your own `key`. The laptop needs the same file.
7. Autopilot: see the head of `ardupilot/roboboat.param`. It corrects the distance between antenna and middle of the boat; the program does not do it again.
8. Start at power-on:
   ```
   sudo cp software/deploy/helm.service /etc/systemd/system/
   sudo systemctl enable --now helm
   ```

## Set up the transmitter (EdgeTX with ELRS, once)

| Channel | What | Setting |
|---|---|---|
| 1 | yaw | stick that springs back to the middle |
| 3 | forward / back | stick that springs back to the middle, **not** a ratchet throttle |
| 4 | sideways | stick that springs back to the middle |
| 5 | arm | two-position switch, high = armed |
| 6 | autopilot mode | three-position switch: MANUAL / HOLD / HOLD. MANUAL also for autonomous runs |
| 7 | who steers | two-position switch, low = you, high = the computer |
| 12 | radio heartbeat | logical switch L1: function `Timer`, V1 = 0.2 s on, V2 = 0.2 s off. Mix L1 onto the channel with weight 100 |

**Compass check before arming:** the autopilot accepts only the compass on the GNSS mast (`COMPASS_PRIO1_ID` 855305, a QMC5883L). A "PreArm: Compass" message at power-up means it was not found: check the plug on the mast, then switch the autopilot off and on. Never clear the parameter to get rid of the message: the autopilot would then steer by its own compass, which sits next to the power wiring. New GNSS module with another compass chip: read `COMPASS_DEV_ID`, copy it to `COMPASS_PRIO1_ID`, reboot, calibrate.

All channels 1000 to 2000 us, 100 Hz packet rate or faster. **Without the heartbeat on channel 12 the boat refuses to arm** ("no radio heartbeat on ch12"): it is the only way the autopilot notices a dead transmitter while the computer steers.

## Bench check of the water nozzle (once, and after every change to it)

Boat on its stand, `helm` stopped, thrusters unplugged, kill board on (it feeds the servo), autopilot disarmed:

```
../.venv/bin/python - <<'END'
import math, time
from helm.mission.config import load
from helm.drivers.mavlink import MavlinkVehicle
from helm.types import Command, PayloadCommand
o = load()['onboard']
v = MavlinkVehicle(o['autopilot'], (0, 0), baud=o['baud'], pan=o['nozzle_servo'])
end = time.monotonic() + 20
while time.monotonic() < end: v.command(Command()); v.payload(PayloadCommand(nozzle_pan=math.radians(30))); time.sleep(0.1)
v.close()
END
```

Command +30 degrees: a protractor must show **30 degrees to starboard**. If it turns to port, set `sign: -1`; if the angle is wrong, correct `us_per_deg`; if 0 does not point ahead, correct `centre_us` (all in `config/roboboat.yaml` under `onboard: nozzle_servo:`).

## At the venue

1. Survey the course and write it into `config/course.yaml`. 2 m accuracy is enough. The sprint colour and the home point are there too.
2. `config/comms.yaml`, same file on boat and laptop: `backend` (this season's schema), `team_id` and `vehicle_id` exactly as RoboNation issued them. With a wrong one RoboCommand ignores the boat.
3. Order and tier of the tasks: `config/roboboat.yaml` under `mission`. See *Raise a tier*.
4. Check, with the boat in the water and the motors disarmed:
   ```
   sudo systemctl stop helm
   ../.venv/bin/python -m helm.run --check        # 15 s, must end in READY
   sudo systemctl start helm
   ```

## Raise a tier

The files ship with every task at `core`. Raise one task at a time, for example `tier: {safe_passage: advanced, sprint: core, marina: core}`:

1. Run it in simulation at the new tier: `python -m sim.montecarlo --only safe_passage/advanced --n 100`.
2. Declare the same tier to the judges. The boat acts on what the tier says about the course: at `core` it trusts that lights never change, above that it stops and looks again.
3. Sprint above core needs the hydrophones: `acoustics: device:` in `config/perception.yaml`. Without them the boat cannot know which gate is END and waits in the field until the task's time is up; `--check` complains.

Success rates of all tiers: [sim/results/montecarlo.md](sim/results/montecarlo.md).

## Run

1. Shore laptop: `python -m ocs.relay`. Its page at <http://127.0.0.1:8080> shows the link and the boat's position.
2. Transmitter: ch7 **low**. Arm. Mode switch on MANUAL. Drive to the start by hand.
3. ch7 **high**: lamp green, the boat is on its own. **This starts the mission.** A run start sent by RoboCommand is shown on the page but starts nothing.
4. ch7 **low** at any time: the sticks are live. ch7 high again: the mission goes on where it was.
5. New run from the beginning: ch7 low, `sudo systemctl restart helm`, ch7 high.

What the program does when something fails. Rows marked * were measured with the real autopilot firmware in simulation, the others are covered by tests of the program alone. Nothing has been on the water yet:

| Failure | Boat | Then |
|---|---|---|
| No camera picture for 1.5 s * | holds station | goes on when the picture is back |
| Position lost, or its quality bad | neutral after at most 1 s, the wind takes it | goes on when it is back. If not: ch7 low and drive |
| Autopilot cable off * | neutral in under 1 s | goes on when it is back, if ch7 is still high |
| Program hangs or dies * | neutral in under 1 s, lamp amber | restarts by itself, waits until ch7 goes low and high again |
| Main power cut by the kill board * | dead | waits until ch7 goes low and high again |
| Transmitter lost * | HOLD in under 2 s | move the mode switch |
| Battery below 14.0 V for 10 s | mission ends, drives to the home point and holds there. Shore page shows LOW | change both packs, restart |
| Battery below 13.2 V | stops where it is, autopilot in HOLD | fetch it. Every cell is close to damage |
| `run_time_s` used up | as with a low battery | ch7 low, `sudo systemctl restart helm` |
| Shore link lost | mission goes on without new orders; reports wait and are sent later | check router and laptop |
| More than 25 m outside the fence | holds station | fix `config/course.yaml` |

`journalctl -fu helm` shows the running task, safety state and problems. Problems are only reported, except in the cases above.

### RoboCommand: what works today

With `backend: roboboat2026`, the only RoboBoat schema that is out, **the boat only reports**: position once a second, buoys, gates, docking. That schema has no message to the boat, so no delivery order, rally point or keep-out zone can arrive, and Supply Drop and Dynamic Response do not start. The behaviours are finished and tested in the simulator, rally points and keep-out zones also with RobotX 2026 messages; they wait for the 2027 schema: [helm/comms/ADD_A_SCHEMA.md](helm/comms/ADD_A_SCHEMA.md).

## After a run

Each start writes `logs/run_<date>_<time>.jsonl.gz` with everything the program saw and decided. Copy it to a laptop:

```
python tools/debrief.py logs/run_20270304_101500.jsonl.gz --plot run.png
```

It prints the timeline and repeats every decision. "0 of 899 ticks differ" means that the log is complete and you are studying exactly what happened. To see what another setting would have decided in the same situations, add for example `--set mission.speed.field=0.6`.

Pictures are not recorded by default. `record_dir` in `config/perception.yaml` turns that on; `tools/replay.py` runs the vision on them again.

## Tune

- **Never tune on the water first.** Change the number, then compare in simulation with the same seeds:
  ```
  python -m sim.run --task sprint --tier advanced --seed 3 --plot out.png
  python -m sim.montecarlo --only sprint --n 100 --set "" "mission.speed.sprint=1.6"
  ```
- One test fails and is left that way: `test_low_battery_in_the_slip_brings_the_boat_home[2]`. While the boat holds still in the slip, its bow drifts into the dock at 6 cm/s. It aims for the middle of the allowed gap, 0.29 m of 0 to 0.53 m, and touches something in 8 of 300 docking runs.
- Mass, windage, drag and thrust are in `../roboboat/design.yaml`. Correct them after the pool tests: controller and simulator both read them.
- Everything under `assume:` in `roboboat.yaml` is our guess at an unpublished rule. Check each against the 2027 handbook.
- Whole program on the real autopilot firmware, simulated camera: `python -m ardupilot.sitl --fetch`, then `python -m pytest tests/test_sim_onboard.py -s`.
