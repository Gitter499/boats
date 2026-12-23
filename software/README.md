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
4. Wires on the 40-pin header: pin 8 (TX) to autopilot RX, pin 10 (RX) to autopilot TX, pin 11 (GPIO 17) to KILL_OK on the kill board, pin 9 ground. **Measure KILL_OK first: more than 3.3 V destroys the Pi.**
5. Camera: `ls /dev/v4l/by-id/`. Put the path that ends in `index0` in `config/perception.yaml` under `driver: source:`. A plain `0` can become `1` after the plug wobbles.
6. `config/comms.yaml`: address of the shore laptop and your own `key`. The laptop needs the same file.
7. Autopilot: see the head of `ardupilot/roboboat.param`.
8. Start at power-on:
   ```
   sudo cp software/deploy/helm.service /etc/systemd/system/
   sudo systemctl enable --now helm
   ```

## At the venue

1. Survey the course and write it into `config/course.yaml`. 2 m accuracy is enough.
2. Set order and tier of the tasks in `config/roboboat.yaml` under `mission`.
3. Check, with the boat in the water and the motors disarmed:
   ```
   sudo systemctl stop helm
   ../.venv/bin/python -m helm.run --check        # 15 s, must end in READY
   sudo systemctl start helm
   ```

## Run

1. Shore laptop: `python -m ocs.relay`. Its page at <http://127.0.0.1:8080> shows the link and the boat's position.
2. Transmitter: ch7 **low**. Arm. Mode switch on MANUAL. Drive to the start by hand.
3. ch7 **high**: lamp green, the boat is on its own. The mission starts at the first hand-over.
4. ch7 **low** at any time: the sticks are live. ch7 high again: the mission goes on where it was.
5. New run from the beginning: ch7 low, `sudo systemctl restart helm`, ch7 high.

What the program does when something fails. All measured with the real autopilot firmware in simulation, not yet on the water:

| Failure | Boat | Then |
|---|---|---|
| No camera picture for 1.5 s | holds station | goes on when the picture is back |
| Autopilot cable off | neutral in under 1 s | goes on when it is back, if ch7 is still high |
| Program hangs or dies | neutral in under 1 s, lamp amber | restarts by itself, waits until ch7 goes low and high again |
| Main power cut by the kill board | dead | waits until ch7 goes low and high again |
| Transmitter lost | HOLD in under 2 s | move the mode switch |
| More than 25 m outside the fence | holds station | fix `config/course.yaml` |

`journalctl -fu helm` shows the running task, safety state and problems. Problems are only reported, except in the cases above.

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
- Mass, windage, drag and thrust are in `../roboboat/design.yaml`. Correct them after the pool tests: controller and simulator both read them.
- Everything under `assume:` in `roboboat.yaml` is our guess at an unpublished rule. Check each against the 2027 handbook.
- Whole program on the real autopilot firmware, simulated camera: `python -m ardupilot.sitl --fetch`, then `python -m pytest tests/test_sim_onboard.py -s`.
