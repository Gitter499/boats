# Seakeeping

Design `pep:d40d0ab6656c+roboboat:6111e1cebc6b`. PEP loading: 41.8 kg, LCG 0.721 m, 7 mm to starboard. The roll study (stiffness, damper, passive fixes, turning corrections, operating limits) was run at 41.1 kg, 0.720 m and 0 mm, before the loading was final; with the inertia of that day the stored runs repeat to 0.1° on the present hull, and with the present inertia to 1°.

22 of 34 checks pass. Failing: S3 (trim margin to the lower of two published porpoising limits, 8-12 m/s: 0.346 deg against >= 0.5); S6b (highest vertical acceleration at the CG in 0.10 m chop on the bow quarter, 10 m/s: 8.95 g against <= 5 (electronics and tray load case)); S7 (heel on a straight course from propeller torque: 5.01 deg against <= 5); S10 (peak roll after full rudder at 5-8 m/s, worst side and 5 kg offset: 49.6 deg against <= 45); S11 (peak roll after full rudder at 10 m/s without a limiter, 5 kg offset: 180 deg against <= 45); S16 (peak roll at 10 m/s across 0.10 m chop with a plain autopilot (3 of 8 half-minute runs capsize): 180 deg against <= 45); S16b (same at the design-basis stiffness: 180 deg against <= 45); S18b (peak roll at 10 m/s across 0.10 m chop with the roll damper and 5 kg off centre: 45.3 deg against <= 45); S14b (peak roll in the race turn with the roll-in moment from drift seen on prisms, 5 kg inside, damper off: 49.8 deg against <= 45); S14d (race turn with that roll-in moment and 5 kg inside in 0.10 m chop from four sides, damper on: 49 deg against <= 45); S22 (motion blur at 5 ms exposure, 2 x rms, 8 m/s wind, 0 to 1.5 m/s: 4.05 px against <= 2); S25 (water-jet miss at 4 m from boat motion, rms, 6 m/s wind, no aim correction: 0.109 m against <= 0.10).

## PEP boat

**Speed limits for the crew.** Highest speed [m/s], 5 to 10 tested in steps of 1, up to which every run (4 to 6 runs of 30 s per speed) stays under 45° of roll and 9 g, the load case of the mounts. Lowest roll stiffness, 41.8 kg. In brackets: peak roll and peak vertical acceleration at that speed; "then roll" or "then g" names what fails 1 m/s faster.

| Significant wave height | Roll damper | Head | Bow quarter | Beam | Following |
|---|---|---|---|---|---|
| 5 cm | on | **10** (7°, 0.7 g) | **10** (10°, 3.0 g) | **10** (9°, 0.7 g) | **10** (7°, 0.4 g) |
| 5 cm | **off** | **10** (7°, 0.7 g) | **10** (13°, 2.8 g) | **10** (23°, 0.6 g) | **10** (7°, 0.4 g) |
| 10 cm | on | **10** (5°, 2.0 g) | **8** (15°, 6.6 g), then g | **10** (18°, 0.7 g) | **10** (8°, 1.4 g) |
| 10 cm | **off** | **10** (6°, 1.9 g) | **8** (17°, 7.2 g), then g | **8** (28°, 0.6 g), then roll | **10** (10°, 1.4 g) |
| 15 cm | on | **10** (9°, 4.8 g) | **6** (13°, 8.8 g), then g | **10** (23°, 2.5 g) | **10** (12°, 5.5 g) |
| 15 cm | **off** | **10** (10°, 5.4 g) | **5** (13°, 4.0 g), then g | **7** (36°, 0.7 g), then roll | **10** (16°, 5.3 g) |

Wave height is the mean of the highest third; single waves reach nearly twice that. Without a working damper the standing rule is 6 m/s; the rows "off" show where that leaves a margin and where it does not (15 cm waves on the bow quarter: 5 m/s), and are never set higher than the rows "on". On the bow quarter single slams decide, and they scatter: in 15 cm waves 6 m/s leaves only 2 % to the 9 g. Stern quarter: see the operating limits further down. Not tested: shallow water and boat wakes.

**Porpoising.** Loaded boat: 41.8 kg, LCG 0.721 m, tabs at 2°. With payload the fastest-growing motion between 8 and 12 m/s has a rate of -0.41 per second (negative means it dies out), and -0.21 with the CG 20 mm further aft, and +0.15 with the tabs at 0°. The trim is 0.35° below the lower of two published limits. Without payload it is far from porpoising but runs flat (1.4° at 10 m/s).

**Window for the centre of gravity** at 41.8 kg with the tabs at 2°, 8 to 12 m/s:

| LCG [m] | Fastest growth [1/s] | Trim at 10 m/s | Drag at 10 m/s [N] | Freeboard left at the deck edge, 0.10 m head chop [cm] | Lowest trim there |
|---|---|---|---|---|---|
| 0.680 | +0.11 at 10.5 m/s | 2.8° | 122 | 15 | 0.4° |
| 0.690 | -0.02 at 10.5 m/s | 2.7° | 123 | 15 | 0.4° |
| 0.700 | -0.12 at 10.5 m/s | 2.7° | 124 | 15 | 0.4° |
| 0.710 | -0.28 at 10 m/s | 2.7° | 125 | 15 | 0.5° |
| 0.721 | -0.40 at 11 m/s | 2.7° | 127 | 15 | 0.6° |
| 0.728 | -0.45 at 11 m/s | 2.7° | 127 | 15 | 0.6° |
| 0.740 | -0.65 at 11 m/s | 2.6° | 129 | 15 | 0.7° |
| 0.750 | -0.73 at 10.5 m/s | 2.6° | 130 | 15 | 0.8° |

The aft end is set by porpoising: 0.710 m is the furthest aft position tested that still meets -0.20 per second. The bow stays clear over the whole range, so 0.728 m is a limit of what was planned, not of stability; further forward only costs drag. The window is 0.710 to 0.728 m; 0.700 m, given earlier for 41.5 kg, does not meet the criterion at this weight. More tab angle moves the aft end back; growth rate [1/s] by LCG, and drag at 10 m/s with the CG as drawn:

| Tabs | 0.695 m | 0.700 m | 0.705 m | 0.710 m | 0.721 m | Drag [N] |
|---|---|---|---|---|---|---|
| 2° | -0.07 | -0.12 | -0.19 | -0.28 | -0.40 | 127 |
| 3° | -0.38 | -0.43 | -0.50 | -0.55 | -0.64 | 128 |
| 4° | -0.58 | -0.67 | -0.76 | -0.81 | -0.98 | 130 |

![Porpoising](figs/pep_porpoising.png)

**Chop.** At 10 m/s in 0.10 m waves the CG sees 0.46 g rms and up to 3.3 g; the bow sees 8 g (highest tenth) and single peaks up to 14 g. The deck edge keeps 15 cm of freeboard, and 11 cm in 0.15 m waves.

![Chop](figs/pep_chop.png)

**Turning.** Propeller torque heels the boat 5.0° at 10 m/s, and up to 14° with 5 kg on the wrong side. With the autopilot limit (22.5° to 8.7 m/s, then falling as 1/speed) peak roll in that condition is 41° at 6.5, 43° at 8 and 41° at 10 m/s. Largest rudder angle that keeps it under 45°:

| Speed [m/s] | Rudder, full servo speed | Radius [m] | Rudder, 60°/s command | Radius [m] |
|---|---|---|---|---|
| 6 | 25° | 14 | 30° | 11 |
| 8 | 25° | 23 | 25° | 23 |
| 10 | 20° | 35 | 20° | 35 |
| 12 | 15° | 56 | 15° | 55 |

![Rudder limit](figs/pep_rudder_limit.png)

![Stability needed](figs/pep_gm.png)

**Rudder.** The wetted blade is 55 x 140 mm with a lift slope of 2.54 per rad (vortex lattice with the water surface at the root; Whicker-Fehlner gives 2.86 without the surface). Steady radius at 6.2 m/s [m]:

| | 15° | 22.5° | 25.5° | 30° |
|---|---|---|---|---|
| race, wet | 21.3 | 15.0 | 13.2 | 10.0 |
| race, ventilated | 21.3 | 15.0 | 21.3 | 19.1 |
| no race, wet | 25.2 | 18.4 | 16.7 | 14.4 |
| no race, ventilated | 25.2 | 21.5 | 27.0 | 24.7 |

**Race turn.** Chosen before the autopilot was tuned (it now flies 17 m at 6 m/s, which is gentler): start the turn at 6 m/s with 22.5° rudder. Radius 14 m, 48.2 s per end, peak roll 26° (31° with 5 kg inside), 0.40 g sideways. Turn speeds from 5 to 6 m/s are within 0.25 s of it. Seven ends and the two outer half legs take 377 s, without the standing start.

![Race turn](figs/pep_race_turn.png)

**Roll across waves.** This is the weak point of the boat. The hull's roll moment at speed is small, and strut and rudder take 17 N·m/rad of it away. Against tank data for a heeled 20° prism the measured moment is 1.25 ± 0.20 times the strip model and 0.74 ± 0.12 times Lewandowski's formula. For our hull that means 51 ± 8 N·m/rad, or 34 ± 8 net. The scatter is large, and one point lies far off; without it the first ratio is 1.19. The design basis stays on the low side of that band.

**CFD value:** 65 N·m/rad for the bare hull at 5° heel on the working grid (73 on the coarse and 60 on the fine one, `../cfd/ROLL.md`), so 48 net. At that stiffness none capsizes, highest peak 27° without the damper and none capsizes, highest peak 16° with it. The value is not firm: the fine-grid band is 47 to 73, the grids do not show the same flow, and the attitude is that of a 38.1 kg boat. The bottom of the band, 30 net, is where the design basis already sits, so the basis and the damper stay.

Three cases are carried:

| Roll stiffness at 10 m/s | N·m/rad | 0.10 m beam chop, plain autopilot | with roll damper |
|---|---|---|---|
| Lowest: strip model | 24 | 3 of 8 capsize | none capsizes, highest peak 22° |
| Design basis: low side of the tank data | 30 | 1 of 8 capsize | none capsizes, highest peak 23° |
| Highest: Lewandowski | 61 | none capsizes, highest peak 20° | none capsizes, highest peak 12° |

![Heeled prism](figs/prism_roll.png)

The capsizes come from coupling, not resonance: a heeled hull yaws and slips, and the slip loads strut and rudder below the CG so that they add to the heel. With sway and yaw locked the same waves never roll the boat past 20°.

![Beam chop](figs/pep_beam_chop.png)

**Roll damper.** Rudder against roll rate, 0.20 rad per rad/s, faded in from 4 to 7 m/s here (the autopilot script does it from 1 to 4 m/s, which damps more), costs no drag. It passes the robustness runs (highest peak 37°): lag to 0.25 s, rudder at 240°/s, ventilating blade, no payload, 2 kg heavier, twelve wave seeds. Outside those it has no margin: weight off centre to port reaches 51° at 3 kg (12 runs) and 45.3° at 5 kg (8 runs, S18b), both over the limit, and 12 m/s reaches 44°. With the sign reversed at a quarter of the gain, 8 of 8 capsize.

![Damper robustness](figs/pep_damper.png)

**Weight off centre**, damper on, 10 m/s across 0.10 m chop (12 runs of 30 s; 8 at 5 kg) and in the race turn:

| Off centre [kg equivalent] | Lean at rest | Stiffness | Highest peak | Typical peak | Race turn peak |
|---|---|---|---|---|---|
| 0 | 0.0° | lowest | 22° | 15° | 24° |
| 0 | 0.0° | design basis | 23° | 15° | 23° |
| 1 | 1.3° | lowest | 31° | 17° | 24° |
| 1 | 1.3° | design basis | 31° | 16° | 24° |
| 2 | 2.6° | lowest | 34° | 20° | 25° |
| 2 | 2.6° | design basis | 26° | 19° | 23° |
| 3 | 3.9° | lowest | 51° | 23° | 26° |
| 3 | 3.9° | design basis | 27° | 20° | 24° |
| 5 | 6.4° | lowest | 45° | 30° | 28° |
| 5 | 6.4° | design basis | 33° | 25° | 25° |

1 kg equivalent moves the CG by 4 mm, here to port, the side the propeller torque already pushes down.

**CG to starboard against the propeller torque** (4.2 N·m at 10 m/s, in all runs). Damper on, 0.10 m beam chop, 8 runs per case:

| CG to starboard [mm] | Lean at rest | Lean at 10 m/s | Race turn, port / starboard | Highest (mean) peak, lowest stiffness | design basis |
|---|---|---|---|---|---|
| 0 | 0.0° stbd | 6.7° port | 23° / 21° | 22° (16°) | 23° (15°) |
| 2 | 0.6° stbd | 6.1° port | 23° / 22° | 28° (16°) | 22° (14°) |
| 6 | 1.9° stbd | 4.5° port | 21° / 23° | 18° (14°) | 17° (14°) |
| 11 | 3.5° stbd | 0.8° stbd | 21° / 24° | 28° (16°) | 22° (15°) |

No offset lowers the peak clearly; the differences between the means are smaller than the scatter between wave seeds. 6 mm is the best of the four and costs nothing if the payload blocks can move, but it does not replace the damper.

**Dock check:** the boat at rest must lean 0 to 3.5° to starboard, never to port.

**Roll guard.** Trips when roll, less the bank that belongs to the turn, stays beyond 25° for 0.15 s. Lowest stiffness, same chop, 8 runs each:

| Case | Response | Runs that trip it | Result |
|---|---|---|---|
| damper on | zero thrust | 0 | 0 capsize, highest peak 17° |
| damper on | speed set to 6 m/s | 0 | 0 capsize, highest peak 17° |
| damper on, 5 kg off centre | zero thrust | 0 | 0 capsize, highest peak 36° |
| damper on, 5 kg off centre | speed set to 6 m/s | 0 | 0 capsize, highest peak 36° |
| no damper | zero thrust | 3 | 1 capsize, highest peak 180° |
| no damper | speed set to 6 m/s | 3 | 0 capsize, highest peak 73° |

Slowing to 6 m/s is the better response: without thrust the rudder loses the propeller race and the boat lies across the waves with little damping. The supervisor script does this after a trip and when the damper is lost (PKS_V_ROLL 6.0). The scripts do not limit the speed in MANUAL, so there the pilot has to slow down.

If the damper stops at 10 m/s in 0.10 m beam chop (12 runs each, lowest and design-basis stiffness):

| Reaction | Stiffness | Runs past 80° | First passes 30° after | First passes 45° after |
|---|---|---|---|---|
| none | lowest | 3 | 3.7 s | 4.2 s |
| none | design basis | 2 | 3.2 s | 3.8 s |
| speed set to 6 m/s after 1.5 s | lowest | 0 | never | never |
| speed set to 6 m/s after 1.5 s | design basis | 0 | never | never |

**Passive fixes** without the damper, 10 m/s across 0.10 m chop:

| Change | Lowest stiffness | Design basis | Drag [N] | Growth 8-12 m/s [1/s] |
|---|---|---|---|---|
| as drawn | 3 of 8 capsize | 1 of 8 capsize | +0.0 | -0.46 |
| payload on the bottom, CG 25 mm lower | none capsizes, highest peak 69° | 1 of 8 capsize | +0.2 | -0.46 |
| two fixed skegs 60 x 60 mm | 3 of 8 capsize | 3 of 8 capsize | +8.6 | -0.45 |
| chine beam 0.44 m | 3 of 8 capsize | none capsizes, highest peak 45° | +2.5 | -0.89 |
| chine beam 0.46 m | 1 of 8 capsize | none capsizes, highest peak 62° | +4.9 | -1.33 |
| chine beam 0.48 m | 2 of 8 capsize | 1 of 8 capsize | +7.1 | -1.71 |
| deadrise 17 deg | 1 of 8 capsize | 1 of 8 capsize | -3.2 | -0.25 |
| deadrise 15 deg | none capsizes, highest peak 75° | 1 of 8 capsize | -5.3 | -0.12 |

**Operating limits.** Largest significant wave height [cm] of those tested (5, 7.5, 10, 15) in which every run stays under 45° of roll and 5 g:

| Control | Stiffness | Speed [m/s] | Ahead | Bow quarter | Beam | Stern quarter | Astern |
|---|---|---|---|---|---|---|---|
| roll damper | lowest | 6 | 15 | 7.5 | 15 | 15 | 15 |
| roll damper | lowest | 8 | 15 | 5 | 15 | 15 | 15 |
| roll damper | lowest | 10 | 10 | 5 | 15 | 10 | 10 |
| roll damper | highest | 6 | 15 | 10 | 15 | 15 | 15 |
| roll damper | highest | 8 | 15 | 7.5 | 15 | 15 | 15 |
| roll damper | highest | 10 | 10 | 5 | 15 | 15 | 10 |
| plain autopilot | lowest | 6 | 15 | 7.5 | 15 | 15 | 15 |
| plain autopilot | lowest | 8 | 15 | 5 | 15 | 15 | 15 |
| plain autopilot | lowest | 10 | 10 | 5 | none | 7.5 | 10 |
| plain autopilot | highest | 6 | 15 | 10 | 15 | 15 | 15 |
| plain autopilot | highest | 8 | 15 | 7.5 | 15 | 10 | 15 |
| plain autopilot | highest | 10 | 10 | 7.5 | 15 | 10 | 10 |

This table keeps the original 5 g criterion; the crew table above uses the 9 g the mounts are now checked for. On the bow quarter the limit is acceleration, not roll: at 10 m/s in 0.10 m chop with the damper on, roll peaks at 14° but the CG sees up to 9.0 g (6.8 g at 8 m/s, 5.5 g at 6 m/s), because the lowered side lands almost flat. That is the highest of six 30 s runs, not a limit: longer exposure gives higher peaks. The peaks are unfiltered and last a few milliseconds.

**Turning with the tested roll-in moment.** Prisms with 5-10° of drift show about twice the inward roll moment of the strip model. Adding the difference (0.30 of weight x beam per rad of drift in the tests, 0.42 used here, which is 71 N·m per rad) gives, at 22.5° rudder and 6 m/s, and for a rudder step to the limit at 8 and 10 m/s:

| Model | Load | Race turn peak | Radius [m] | Step at 8 m/s | Step at 10 m/s |
|---|---|---|---|---|---|
| strip model | as designed | 27° | 14.8 | 35° | 33° |
| strip model | 5 kg inside | 33° | 15.0 | 47° | 48° |
| with drift moment | as designed | 33° | 15.0 | 42° | 44° |
| with drift moment | 5 kg inside | 50° | 14.1 | 78° | 180° |
| drift and design-basis stiffness | as designed | 31° | 15.2 | 39° | 36° |
| drift and design-basis stiffness | 5 kg inside | 38° | 14.0 | 50° | 180° |
| same, damper on | as designed | 28° | 15.4 | 30° | 29° |
| same, damper on | 5 kg inside | 35° | 13.3 | 42° | 180° |

In 0.10 m chop from four sides with 5 kg inside, both corrections on, the race turn peaks at 49° with the damper and 56° without.

**Stopping.** Cutting the throttle at 10 m/s halves the speed in 17 m. The bow drops to -2° at worst (reverse thrust in a following sea).

## RoboBoat

Natural periods: heave 0.65 s, roll 0.86 s, pitch 0.65 s, with damping ratios 0.12, 0.16 and 0.15. The longest effective fetch at Nathan Benderson Park is 732 m, so 8 m/s of wind raises 0.11 m waves with a 1.1 s period.

![Motions](figs/robo_motion.png)

At 8 m/s of wind and up to 1.5 m/s boat speed the camera pitches 2.2° rms at 22°/s and rolls 4.3° rms. The bridge stays clear of the water. At 80 % thrust the boat holds station in 10 m/s of wind on the beam and 24.0 m/s on the bow; mean wave drift is only 4.0 N at 10 m/s, against about 45 N of wind and current.

![Station keeping](figs/robo_station.png)

Wider hull spacing lowers roll but uses up the beam rule: 0.50 / 0.60 / 0.70 m give 5.2° / 4.3° / 3.7° rms at 8 m/s. Keep 0.60 m.

Simulator coefficients (from the panel method at zero frequency and cross-flow strips): added mass surge 0.7 kg, sway 23.3 kg, yaw 3.61 kg m²; izz 5.97 kg m²; sway drag 13.6 v + 136 v²; yaw drag 1.91 r + 19.1 r².

## Results

| Check | Boat | Result | Criterion | Margin | |
|---|---|---|---|---|---|
| S1 No porpoising from 8 to 12 m/s, payload on: fastest growth of heave-pitch motion | pep | -0.405 1/s | <= -0.2 | +0.205 | pass |
| S2 No porpoising from 8 to 12 m/s, payload removed: fastest growth of heave-pitch motion | pep | -3.36 1/s | <= -0.2 | +3.16 | pass |
| S17b Peak roll at 10 m/s across 0.10 m chop with the roll damper | pep | 17.7 deg | <= 45 | +27.3 | pass |
| S3 Trim margin to the lower of two published porpoising limits, 8-12 m/s | pep | 0.346 deg | >= 0.5 | -0.154 | **FAIL** |
| S4 Still stable with the CG 20 mm further aft than drawn | pep | -0.214 1/s | <= 0 | +0.214 | pass |
| S5 Deck edge stays dry at 10 m/s in 0.10 m chop (freeboard left) | pep | 0.151 m | >= 0.05 | +0.101 | pass |
| S6 Highest vertical acceleration at the CG in 0.10 m chop, 10 m/s | pep | 3.25 g | <= 5 (electronics and tray load case) | +1.75 | pass |
| S6b Same with the chop on the bow quarter, where the lowered side lands almost flat | pep | 8.95 g | <= 5 (electronics and tray load case) | -3.95 | **FAIL** |
| S7 Heel on a straight course from propeller torque | pep | 5.01 deg | <= 5 | -0.013 | **FAIL** |
| S8 Heel on a straight course with 5 kg moved to the wrong side | pep | 14.3 deg | <= 15 | +0.685 | pass |
| S8b No chine walking: roll oscillation left after 7 s at 5-10 m/s | pep | 0.002 deg rms | <= 0.5 | +0.498 | pass |
| S9 Roll stiffness left at speed after rudder and shaft are counted | pep | 21.1 N m/rad | >= 15 | +6.11 | pass |
| S10 Peak roll after full rudder at 5-8 m/s, worst side and 5 kg offset | pep | 49.6 deg | <= 45 | -4.59 | **FAIL** |
| S11 Same at 10 m/s with full rudder and no limiter | pep | 180 deg | <= 45 | -135 | **FAIL** |
| S13 Peak roll in the recommended race turn (6 m/s, 22.5 deg rudder) | pep | 25.5 deg | <= 30 (range of the tank data) | +4.48 | pass |
| S14 Same with 5 kg inside in 0.10 m chop from any side (roll damper on), without payload, or to starboard | pep | 39 deg | <= 45 | +5.95 | pass |
| S15 Peak roll at the autopilot rudder limit (22.5 deg to 8.7 m/s, then 1/speed), 5 kg inside | pep | 42.8 deg | <= 45 | +2.15 | pass |
| S12 Throttle cut or 80 N reverse at 10 m/s in chop: deck edge stays dry | pep | 0.0807 m | >= 0 | +0.0807 | pass |
| S16 Peak roll at 10 m/s across 0.10 m chop with a plain autopilot (3 of 8 half-minute runs capsize) | pep | 180 deg | <= 45 | -135 | **FAIL** |
| S16b Same at the design-basis stiffness (1 of 8 capsize) | pep | 180 deg | <= 45 | -135 | **FAIL** |
| S17 Same with roll-rate feedback to the rudder (gain 0.20, lag 0.10 s, 360 deg/s) | pep | 21.9 deg | <= 45 | +23.1 | pass |
| S18 Same over lag to 0.25 s, 240 deg/s, ventilated blade, drift moment, no payload, 2 kg heavier, 8 more seeds | pep | 36.8 deg | <= 45 | +8.17 | pass |
| S18b Same with 5 kg off centre | pep | 45.3 deg | <= 45 | -0.298 | **FAIL** |
| S19 Damper lost at 10 m/s in 0.10 m beam chop, speed set to 6 m/s after 1.5 s | pep | 29.4 deg | <= 45 | +15.6 | pass |
| S14b Peak roll in the race turn with the roll-in moment from drift seen on prisms, 5 kg inside, damper off | pep | 49.8 deg | <= 45 | -4.77 | **FAIL** |
| S14c Same with the damper on, design-basis stiffness | pep | 34.8 deg | <= 45 | +10.2 | pass |
| S14d Same in 0.10 m chop from four sides | pep | 49 deg | <= 45 | -3.99 | **FAIL** |
| S20 Horizon stays in frame: 3 x rms pitch at 8 m/s wind, 0 to 1.5 m/s | roboboat | 6.71 deg | <= 24.8 | +18.1 | pass |
| S21 Camera attitude error after IMU correction with 30 ms offset, 8 m/s wind, 0 to 1.5 m/s | roboboat | 0.662 deg | <= 0.69 (tracker setting) | +0.0253 | pass |
| S22 Motion blur at 5 ms exposure, 2 x rms, 8 m/s wind, 0 to 1.5 m/s | roboboat | 4.05 px | <= 2 | -2.05 | **FAIL** |
| S23 Bridge clearance over the 1-in-1000 relative wave at 10 m/s wind (forward crossbeam, y 0.00) | roboboat | 1.31  | >= 1.2 | +0.109 | pass |
| S24 Water over a bow or stern deck at 8 m/s wind | roboboat | 50.2 1/h | <= 60 | +9.78 | pass |
| S25 Water-jet miss at 4 m from boat motion, rms, 6 m/s wind, no aim correction | roboboat | 0.109 m | <= 0.10 | -0.009 | **FAIL** |
| S26 Holds station with the weather on any side, 80 % thrust, 0.15 m/s current | roboboat | 10 m/s wind | >= 10 | +0 | pass |

## Benchmarks

| Benchmark | Reference | Cases | Within tolerance | Mean error | Worst error |
|---|---|---|---|---|---|
| floating hemisphere | Hulme (1982) | 6 | 6 (±5 %) | +2 % | +3 % |
| porpoising limit | mean of Savitsky (1964) chart and Celano (1998) fit | 12 | 12 (±20 %) | -5 % | -19 % |
| planing hull in waves | Fridsma tests in Zarnick (1978) | 16 | 14 (±25 %) | +6 % | +32 % |
| planing hull heeled 10 to 30 deg, lift | Judge data in Brucker et al. (2012), read from fig. 13 | 10 | 10 (±12 %) | +0 % | +12 % |
| roll moment of a heeled 20 deg prism about the CG | NACA TN 4187 (1958), 13 pairs at trim 6-18 deg, Cv 7-17.5 | 1 | 1 (±25 %) | -20 % | -20 % |
| same, Lewandowski (1998) formula | NACA TN 4187 (1958), 13 pairs at trim 6-18 deg, Cv 7-17.5 | 1 | 0 (±25 %) | +36 % | +36 % |
| roll moment with 5-10 deg of drift | NACA TN 4187 (1958), 22 runs | 1 | 0 (±25 %) | -51 % | -51 % |
| PEP hull at rest | mesh hydrostatics (box barge verified to 0.01 %) | 2 | 2 (±5 %) | +1 % | +1 % |
| lift slope of a flat rectangle | Tuck (1993) lifting-surface solution | 2 | 2 (±1 %) | +0 % | +0 % |
| roll stiffness of a 64 ft boat | Lewandowski (1998) table 2 | 2 | 2 (±3 %) | -1 % | -2 % |

![Porpoising benchmark](figs/porpoising_benchmark.png)

No constant was tuned to these data. Halving the time step, doubling the stations or doubling the wave components changes the rms acceleration in chop by at most 1 %. Finer panels change RoboBoat motions by at most 1.6 %.

Limits: The planing model has no tank data beyond 30 deg heel, so capsize thresholds are estimates. Roll stiffness at speed: the tank tests behind the correction ran at trim 6-18 deg and Cv 7-17.5, ours is 2.6 deg and Cv 4.9. The strip model gives about half of the roll-in moment that prisms show at 5-10 deg of drift; its effect is bracketed, not modelled. Rudder ventilation is a switch at 15 deg flow angle, bracketed by never ventilating; propeller racing out of the water is not modelled. The 30 deg limit for the race turn was set after the first results, from the range of the tank data. Long-crested seas; shallow water, wakes of other boats and wind gusts are not included. Wave heights come from fetch and wind formulas, not measurements at either site.

## Recommendations

- PEP: build the roll damper: rudder = heading loop - 0.20 s x roll rate, faded in from 4 to 7 m/s, total lag up to 0.25 s. It holds for lag, servo speed, ventilation, drift moment, empty and heavy boat (highest peak 37 deg), so no passive change to the hull is needed; 3 kg or more off centre to port, and 12 m/s, use up the whole margin.
- PEP: if the damper is lost, set 6 m/s within 1.5 s, by script in autonomous modes and by the pilot in MANUAL. Without a reaction 3 of 12 runs reach 80 deg or more at the lowest stiffness and 2 at the design basis; the first passes 45 deg after 3.8 s.
- PEP: check the sign of the damper on the stand: starboard side going down must move the rudder to port. The wrong sign drives the roll.
- PEP: dock check: at rest the boat must lean 0 to 3.5 deg to STARBOARD, never to port (CG 0 to 11 mm to starboard). In that range peak roll stays under 28 deg at 10 m/s across 0.10 m chop with the damper on; 2 kg equivalent to port already gives 34 deg.
- PEP: roll guard: 25 deg for 0.15 s on roll minus the bank of the turn, response 6 m/s, not zero thrust. A plain 25 deg threshold would trip in the race turn.
- PEP: leave the hull shape alone. No passive change tested (beam to 0.48 m, deadrise to 15 deg, CG 25 mm lower, skegs) brings every run under 45 deg.
- PEP: race turns at 6 m/s with 22.5 deg rudder, radius 14 m (48.2 s per end, 7 turns). The rudder limit is 22.5 deg up to 8.7 m/s and then falls as 1/speed, also in manual mode. Full rudder at 10 m/s with 5 kg inside capsizes the boat.
- PEP: mounts, trays and battery straps: the highest vertical acceleration at the CG in six 30 s runs with 0.10 m chop on the bow quarter is 8.95 g at 10 m/s. It is not a limit, longer exposure gives more, so keep the structure study's safety factor on top. Head seas give only 3 g.
- PEP: keep static GM at or above 0.175 m loaded; the drawn boat has 0.179 m. Calculated capsizes begin at 0.10 m with 5 kg on the inside.
- PEP: keep the trim tabs at 2 deg at 41.8 kg. At 0 deg the growth rate is +0.15 per second (porpoising), at 2 deg -0.41, for 2.6 N of drag at 10 m/s.
- PEP: keep LCG between 0.710 and 0.728 m at 41.8 kg with the tabs at 2 deg; growth -0.28 per second at the aft end, -0.45 at the forward end. Never further aft. With 3 deg of tab the aft end moves to 0.695 m for +1.7 N of drag at 10 m/s.
- RoboBoat: move 24 mm of LCG aft to float level (it trims -0.37 deg by the bow, which puts the bow deck in the waves first).
- RoboBoat: expose at 2.4 ms or shorter (2 px of blur at 8 m/s wind; the camera driver is set to 2 ms) and time-stamp images against the IMU to better than 30 ms.
- RoboBoat: fire the water jet on a pitch-corrected aim or average over several wave periods; uncorrected it misses by the target size above 6 m/s wind.
- RoboBoat simulator hydro block: {'added_mass': {'surge': 0.7, 'sway': 23.3, 'yaw': 3.61}, 'izz': 5.97, 'sway': {'lin': 13.6, 'quad': 136.0}, 'yaw': {'lin': 1.91, 'quad': 19.1}}

Sources: shoreline (c) OpenStreetMap contributors (ODbL); fetch growth from Hasselmann et al. (1973); course position from the RoboNation 2023 venue map.
