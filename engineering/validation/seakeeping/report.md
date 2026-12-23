# Seakeeping

Design `pep:3527dbaf4ecf+roboboat:d00ea53dc870`. PEP loading: 41.8 kg, LCG 0.721 m, 7 mm to starboard. The roll study (stiffness, damper, passive fixes, turning corrections, operating limits) was run at 41.1 kg, 0.720 m and 0 mm, before the loading and the rudder limit were final; with the inertia of that day the stored runs repeat to 0.1° on the present hull, and with the present inertia to 1°.

36 of 51 checks pass. Failing: S3 (trim margin to the lower of two published porpoising limits, 8-12 m/s: 0.346 deg against >= 0.5); S6b (highest vertical acceleration at the CG in 0.10 m chop on the bow quarter, 10 m/s: 8.95 g against <= 5 (electronics and tray load case)); S7 (heel on a straight course from propeller torque: 5.01 deg against <= 5); S16 (peak roll at 10 m/s across 0.10 m chop with a plain autopilot (3 of 8 half-minute runs capsize): 180 deg against <= 45); S16b (same at the design-basis stiffness: 180 deg against <= 45); S18b (peak roll at 10 m/s across 0.10 m chop with the roll damper and 5 kg off centre: 45.3 deg against <= 45); Y5 (highest vertical acceleration at the CG at 10 m/s in 0.10 m chop on the bow quarter: 12 g against <= 9 (load case of the mounts)); B1 ((bracket) Full rudder at 5-11 m/s, 2 kg offset, damper on: 45.4 deg against <= 45); B1b (bracket, full rudder at 5-11 m/s with 5 kg offset, damper on: 180 deg against <= 45); B6 ((bracket) Full rudder without the damper up to 6 m/s, 2 kg offset: 45.1 deg against <= 45); B7 (bracket, full rudder with 2 kg offset and the CFD moment raised by its grid uncertainty: 180 deg against <= 45); T2b (nose-dives in 0.10 m chop from ahead and astern at up to 10 m/s, tabs at 2 deg, without payload, tab strength of formula or CFD: 11 runs against = 0); T4 (deck edge above water in 0.15 m chop from astern at 10 m/s, loaded, tabs at 2 deg, CFD strength (0 of 12 runs dive): -0.0426 m against >= 0); S22 (motion blur at 5 ms exposure, 2 x rms, 8 m/s wind, 0 to 1.5 m/s: 4.11 px against <= 2); S25 (water-jet miss at 4 m from boat motion, rms, 6 m/s wind, no aim correction: 0.107 m against <= 0.10).

## PEP boat

**Speed limits for the crew.** Highest speed [m/s], 5 to 10 tested in steps of 1, up to which every run (4 to 6 runs of 30 s per speed, on the bow quarter 6 more with 2 kg off centre at the speeds that decide) stays under 45° of roll and 9 g, the load case of the mounts. Lowest roll stiffness, roll moment from drift at the best estimate, new rudder limit, 41.8 kg. In brackets: peak roll and peak vertical acceleration at that speed; "then ..." names what fails 1 m/s faster. In following seas the bow must stay above water with the tab strength of the flow simulation.

| Significant wave height | Roll damper | Head | Bow quarter | Beam | Following |
|---|---|---|---|---|---|
| 5 cm | on | **10** (7°, 0.7 g) | **10** (17°, 4.2 g) | **10** (9°, 0.6 g) | **10** (7°, 0.4 g) |
| 5 cm | **off** | **10** (7°, 0.7 g) | **10** (18°, 3.3 g) | **10** (21°, 0.7 g) | **10** (7°, 0.4 g) |
| 10 cm | on | **10** (5°, 2.0 g) | **7** (17°, 8.2 g), then g | **10** (13°, 0.6 g) | **10** (8°, 1.4 g) |
| 10 cm | **off** | **10** (6°, 1.9 g) | **7** (18°, 6.7 g), then g | **9** (40°, 0.8 g), then roll | **10** (10°, 1.4 g) |
| 15 cm | on | **10** (9°, 4.8 g) | **5** (14°, 5.3 g), then g | **10** (17°, 0.7 g) | **9** (10°, 6.4 g), then bow under water |
| 15 cm | **off** | **10** (10°, 5.4 g) | **5** (15°, 5.1 g), then g | **8** (37°, 0.7 g), then roll | **9** (15°, 7.0 g), then bow under water |

The drift moment of the bracket changes no allowed speed. Wave height is the mean of the highest third; single waves reach nearly twice that. Without a working damper the standing rule is 6 m/s; the rows "off" show where that leaves a margin and where it does not, and are never set higher than the rows "on". On the bow quarter single slams decide, and they scatter from run to run. Stern quarter: see the operating limits further down. Not tested: shallow water and boat wakes.

**Roll moment from drift: flow simulation against this model.** Same pose for all (bare hull, 10 m/s, trim 2.96°, no heel, 3° of yaw, loads about the CG in body axes; the reference points differ by less than 1 mm, worth 0.02 N·m):

| | Roll moment [N·m] | Side force [N] | Yaw moment [N·m] | Lift [N] | Roll moment / (lift x beam x drift) |
|---|---|---|---|---|---|
| Strip model | 7.4 | 52.0 | 2.1 | 397.7 | 0.85 |
| Strip model + 0.42, used before | 11.2 | | | | 1.27 |
| CFD (`../cfd/cases/roll_v10_h0_y3`, one grid) | 12.4 | 58.2 | -7.9 | 353.3 | 1.59 |
| NACA TN 4187 prisms, no heel, 6° of trim, 4 runs | | | | | 1.58 ± 0.16 |

The difference is real, not a matter of the reference point. Tank and CFD agree for the upright hull; the 0.42 used before was too small there, because it pooled upright and heeled runs. At 10 to 15° of heel the tank shows only 0.18 ± 0.13 beyond the strips. The strips now get 0.79 x weight x beam x drift (136 N·m per rad) on top. **Best estimate:** this falls linearly to the tank value at 14° of heel. **Bracket:** it stays the same at every heel angle, which is worse than the tank shows. Both at the lowest roll stiffness.

**Rudder limit.** The earlier autopilot limit (30° x 6.5 / speed) does not hold in the bracket: with 2 kg off centre and the damper on, full rudder from 6 m/s gives 32° at the best estimate and capsize in the bracket; without the damper 43° and capsize. **New limit, also in MANUAL: 20° up to 7 m/s, then 140 / speed** (17.5° at 8, 14° at 10 m/s). Rudder that steers out of a roll may go to 30° x 6.5 / speed, blended in by 15° of roll, while the damper works. Peak roll after full rudder from straight running, held for 12 s, weight on the inside of the turn:

| Case | Off centre | 5 m/s | 6 | 7 | 8 | 10 | 11 |
|---|---|---|---|---|---|---|---|
| best estimate | 2 kg | 25° | 26° | 26° | 25° | 22° | 21° |
| best estimate | 5 kg | 28° | 30° | 30° | 30° | 28° | 27° |
| bracket | 2 kg | 35° | 40° | 45° | 43° | 38° | 37° |
| bracket | 5 kg | 40° | 48° | 53° | 79° | capsize | capsize |
| bracket, design-basis stiffness | 2 kg | 33° | 34° | 37° | 35° | 29° | 28° |
| bracket, moment another 29 % up (CFD grid uncertainty) | 2 kg | 56° | 55° | 73° | capsize | capsize | capsize |
| best estimate, **no damper** | 2 kg | 31° | 34° | 35° | 33° | 31° |  |
| bracket, **no damper** | 2 kg | 37° | 45° | 51° | 46° | 46° |  |

![Full rudder](figs/pep_yaw.png)

A limit of the plain form k / speed would have to be k = 104, set by 5 m/s: up to 7 m/s the boat bears a fixed angle, not a falling one.

**Chop with the new limit**, 10 m/s, 0.10 m, 0 and 2 kg off centre, highest (mean) peak roll and highest acceleration at the CG:

| Rudder limit for the damper | Drift moment | Beam | Bow quarter |
|---|---|---|---|
| new | best estimate | 18° (12°), 2.0 g | 19° (14°), 12.0 g |
| new | bracket | 15° (11°), 2.4 g | 21° (16°), 15.4 g |
| new, but 14° out of the roll as well | best estimate | 18° (12°), 2.0 g | 19° (14°), 10.9 g |
| new, but 14° out of the roll as well | bracket | 15° (11°), 2.4 g | 21° (16°), 15.4 g |

**Race turn** at 6 m/s with the turn rate held by the autopilot; the course uses 20 m. Peak roll in calm water / in 0.10 m chop from four sides:

| Drift moment | Off centre, inside | 17 m radius | 20 m radius |
|---|---|---|---|
| best estimate | 0 kg | 23° / not run | 23° / not run |
| best estimate | 2 kg | 25° / 32° | 24° / 33° |
| best estimate | 5 kg | 28° / 37° | 27° / not run |
| bracket | 0 kg | 30° / not run | 24° / not run |
| bracket | 2 kg | 31° / 42° | 27° / 39° |
| bracket | 5 kg | 32° / 45° | 29° / not run |

**Damper lost** at 10 m/s in 0.10 m beam chop, 12 runs each: with the set point at 6 m/s after 1.5 s the highest peak is 28° at the best estimate and 28° in the bracket; without a reaction capsize and 45°. Pilot's rule without the damper: 6 m/s or less. Full rudder then peaks at 34° (bracket 45°) with 2 kg off centre.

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

The aft end is set by porpoising: 0.710 m is the furthest aft position tested that still meets -0.20 per second. The bow stays clear over the whole range, so 0.728 m is a limit of what was planned, not of stability; further forward only costs drag. The window is 0.710 to 0.728 m; 0.700 m, given earlier for 41.5 kg, does not meet the criterion at this weight. With the tab strength of the formula more tab angle moves the aft end back; growth rate [1/s] by LCG, and drag at 10 m/s with the CG as drawn:

| Tabs | 0.695 m | 0.700 m | 0.705 m | 0.710 m | 0.721 m | Drag [N] |
|---|---|---|---|---|---|---|
| 2° | -0.07 | -0.12 | -0.19 | -0.28 | -0.40 | 127 |
| 3° | -0.38 | -0.43 | -0.50 | -0.55 | -0.64 | 128 |
| 4° | -0.58 | -0.67 | -0.76 | -0.81 | -0.98 | 130 |

**Trim tabs: 1°, 2° or 3°?** At one attitude and on one grid the flow simulation gives the bent tabs about twice the lift of the Savitsky-Brown formula. Bending from 0 to 2° adds 47 N and -28 N·m; against the hull without tabs, the hull this model has, the whole tab adds 74 N and -44 N·m, because the flat plate already lifts.

| Tabs | Strength | Loads at 10 m/s | Fastest growth 8-12 m/s, LCG 0.710 / 0.721 / 0.728 m (at 3°: 0.700 / 0.710 / 0.721) [1/s] | Trim at 8 / 10 / 12 m/s | Drag at 10 m/s [N] | Astern chop 0.10 m, 10 m/s: lowest pitch, freeboard | Without payload: trim at 10 m/s | same, astern chop at 8 m/s | at 10 m/s |
|---|---|---|---|---|---|---|---|---|---|
| 1° | formula | 12 N, -6 N·m | +0.02 / -0.18 / -0.25 | 3.9° / 2.8° / 2.1° | 125 | -0.6°, 13 cm | 1.5° | -1.9°, 15 cm | -0.9°, 17 cm |
| 1° | CFD, bend only | 24 N, -14 N·m | -0.38 / -0.46 / -0.56 | 3.8° / 2.7° / 1.9° | 127 | -0.7°, 13 cm | 1.4° | -3.7°, 14 cm | -1.5°, 16 cm |
| 1° | CFD, whole tab | 50 N, -30 N·m | -1.08 / -1.26 / -1.34 | 3.5° / 2.4° / 1.6° | 132 | -1.0°, 14 cm | 1.0° | -8.1°, 7 cm | **1 of 6 dive** |
| 2° | formula | 25 N, -12 N·m | -0.28 / -0.40 / -0.45 | 3.8° / 2.7° / 2.0° | 127 | -0.7°, 13 cm | 1.4° | -3.2°, 14 cm | -1.8°, 17 cm |
| 2° | CFD, bend only | 47 N, -28 N·m | -0.96 / -1.19 / -1.28 | 3.6° / 2.4° / 1.6° | 131 | -0.9°, 13 cm | 1.1° | -7.7°, 8 cm | **1 of 6 dive** |
| 2° | CFD, whole tab | 74 N, -44 N·m | -1.73 / -1.84 / -1.96 | 3.3° / 2.1° / 1.3° | 136 | -2.7°, 14 cm | 0.6° | **4 of 6 dive** | **6 of 6 dive** |
| 3° | formula | 37 N, -17 N·m | -0.43 / -0.55 / -0.71 | 3.7° / 2.5° / 1.8° | 128 | -0.8°, 13 cm | not run | | |
| 3° | CFD, bend only | 70 N, -42 N·m | -1.55 / -1.68 / -1.78 | 3.3° / 2.1° / 1.3° | 135 | -2.4°, 14 cm | not run | | |
| 3° | CFD, whole tab | 97 N, -58 N·m | -2.27 / -2.42 / -2.56 | 3.0° / 1.8° / 1.0° | 142 | -4.1°, 15 cm | not run | | |

**2° stays, for the loaded boat.** At 2° every strength damps porpoising (slowest -0.28 per second against -0.20) and no run in chop from ahead or astern ends in a nose-dive. At 1° the formula strength leaves +0.02 per second at the aft end of the window, so 1° is only safe if the CFD strength is right; it would then save 5 N at 10 m/s. If the CFD is right, 2° costs 10 N more drag than planned. **Without the payload 2° is wrong:** with the whole CFD strength the boat runs at 0.6° of trim at 10 m/s, and in 0.10 m chop from behind 6 of 6 runs dive at 10 m/s, 4 at 8 and 0 at 6 m/s. At 0° (plate only) it is 0 at 10 m/s. The nose-dives are strip-model results in heave and pitch only: a warning, not a measured limit. **3° only after a trim log.** No run dives in 0.10 m chop from behind at 8 and 10 m/s, but in 0.15 m chop 1 of 12 dive at 10 m/s and 0 at 8 m/s (loaded, whole CFD strength). At 2° it is 0 of 12, with the deck edge 4 cm under water at 10 m/s and 5 cm above water at 8 m/s, so the crew table is lower there. If the boat bounces, slow down first; if the CG is too far aft, move weight forward: 3 mm of payload move the CG by 1 mm. A speed run with a trim log at 1° and 2° shows which strength is right: at 10 m/s the loaded boat should trim 2.7° (formula) or 2.1° (CFD) at 2°.

![Porpoising](figs/pep_porpoising.png)

**Chop.** At 10 m/s in 0.10 m waves the CG sees 0.46 g rms and up to 3.3 g; the bow sees 8 g (highest tenth) and single peaks up to 14 g. The deck edge keeps 15 cm of freeboard, and 11 cm in 0.15 m waves.

![Chop](figs/pep_chop.png)

**Turning.** Propeller torque heels the boat 5.0° at 10 m/s, and up to 14° with 5 kg on the wrong side. Without the extra roll moment from drift and without the damper, the largest rudder angle that keeps peak roll in that condition under 45° is as follows; the limit above is lower at every speed up to 8 m/s and is the one to use:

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

**Race turn.** Chosen before the autopilot was tuned (it now flies 20 m at 6 m/s, which is gentler, and the new rudder limit no longer allows this one): start the turn at 6 m/s with 22.5° rudder. Radius 14 m, 48.2 s per end, peak roll 26° (31° with 5 kg inside), 0.40 g sideways. Turn speeds from 5 to 6 m/s are within 0.25 s of it. Seven ends and the two outer half legs take 377 s, without the standing start.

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

**Dock check:** the boat at rest must lean 0 to 3.5° to starboard, never to port. The manual asks for at least 1°, as reading margin.

**Roll guard.** Trips when roll, less the bank that belongs to the turn, stays beyond 30° for 0.15 s. Lowest stiffness, same chop, 8 runs each:

| Case | Response | Runs that trip it | Result |
|---|---|---|---|
| damper on | zero thrust | 0 | 0 capsize, highest peak 17° |
| damper on | speed set to 6 m/s | 0 | 0 capsize, highest peak 17° |
| damper on, 5 kg off centre | zero thrust | 0 | 0 capsize, highest peak 36° |
| damper on, 5 kg off centre | speed set to 6 m/s | 0 | 0 capsize, highest peak 36° |
| no damper | zero thrust | 3 | 1 capsize, highest peak 180° |
| no damper | speed set to 6 m/s | 3 | 0 capsize, highest peak 71° |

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

**Stopping.** Cutting the throttle at 10 m/s halves the speed in 17 m. The bow drops to -2° at worst (reverse thrust in a following sea).

## RoboBoat

Natural periods: heave 0.65 s, roll 0.85 s, pitch 0.64 s, with damping ratios 0.13, 0.17 and 0.15. The longest effective fetch at Nathan Benderson Park is 732 m, so 8 m/s of wind raises 0.11 m waves with a 1.1 s period.

![Motions](figs/robo_motion.png)

At 8 m/s of wind and up to 1.5 m/s boat speed the camera pitches 2.3° rms at 22°/s and rolls 4.2° rms. The bridge stays clear of the water. At 80 % thrust the boat holds station in 10 m/s of wind on the beam and 24.5 m/s on the bow; mean wave drift is only 3.9 N at 10 m/s, against about 44 N of wind and current.

![Station keeping](figs/robo_station.png)

Wider hull spacing lowers roll but uses up the beam rule: 0.50 / 0.60 / 0.70 m give 5.1° / 4.2° / 3.6° rms at 8 m/s. Keep 0.60 m.

Simulator coefficients (from the panel method at zero frequency and cross-flow strips): added mass surge 0.7 kg, sway 22.1 kg, yaw 3.39 kg m²; izz 5.73 kg m²; sway drag 13.3 v + 133 v²; yaw drag 1.86 r + 18.6 r².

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
| S13 Peak roll in the race turn chosen before the autopilot was tuned (6 m/s, 22.5 deg rudder) | pep | 25.5 deg | <= 30 (range of the tank data) | +4.48 | pass |
| S14 Same with 5 kg inside in 0.10 m chop from any side (roll damper on), without payload, or to starboard | pep | 39 deg | <= 45 | +5.95 | pass |
| S12 Throttle cut or 80 N reverse at 10 m/s in chop: deck edge stays dry | pep | 0.0807 m | >= 0 | +0.0807 | pass |
| S16 Peak roll at 10 m/s across 0.10 m chop with a plain autopilot (3 of 8 half-minute runs capsize) | pep | 180 deg | <= 45 | -135 | **FAIL** |
| S16b Same at the design-basis stiffness (1 of 8 capsize) | pep | 180 deg | <= 45 | -135 | **FAIL** |
| S17 Same with roll-rate feedback to the rudder (gain 0.20, lag 0.10 s, 360 deg/s) | pep | 21.9 deg | <= 45 | +23.1 | pass |
| S18 Same over lag to 0.25 s, 240 deg/s, ventilated blade, drift moment, no payload, 2 kg heavier, 8 more seeds | pep | 36.8 deg | <= 45 | +8.17 | pass |
| S18b Same with 5 kg off centre | pep | 45.3 deg | <= 45 | -0.298 | **FAIL** |
| S19 Damper lost at 10 m/s in 0.10 m beam chop, speed set to 6 m/s after 1.5 s | pep | 29.4 deg | <= 45 | +15.6 | pass |
| S10 Peak roll after full rudder at 5-8 m/s, worst side, 5 kg offset, rudder limit 20 deg, above 7 m/s 140 / speed | pep | 30.9 deg | <= 45 | +14.1 | pass |
| S11 Same at 9-11 m/s | pep | 28.7 deg | <= 45 | +16.3 | pass |
| S14b Peak roll in a race turn of 17 m at 6 m/s (the course now uses 20 m), 5 kg inside, damper off | pep | 31.6 deg | <= 45 | +13.4 | pass |
| S14c Same with the damper on | pep | 28.3 deg | <= 45 | +16.7 | pass |
| S14d Same with the damper on in 0.10 m chop from four sides | pep | 36.6 deg | <= 45 | +8.43 | pass |
| Y1 Peak roll after full rudder without the damper up to 6 m/s, 2 kg offset | pep | 33.7 deg | <= 45 | +11.3 | pass |
| Y2 Peak roll in 0.10 m beam chop at 8 and 10 m/s, 0 and 2 kg off centre, damper inside the new rudder limits | pep | 18.4 deg | <= 45 | +26.6 | pass |
| Y3 Same with the chop on the bow quarter | pep | 19.3 deg | <= 45 | +25.7 | pass |
| Y4 Damper lost at 10 m/s in 0.10 m beam chop, speed set to 6 m/s after 1.5 s | pep | 28.4 deg | <= 45 | +16.6 | pass |
| Y5 Highest vertical acceleration at the CG at 10 m/s in 0.10 m chop on the bow quarter | pep | 12 g | <= 9 (load case of the mounts) | -3.05 | **FAIL** |
| B1 (bracket) Full rudder at 5-11 m/s, 2 kg offset, damper on | pep | 45.4 deg | <= 45 | -0.365 | **FAIL** |
| B1b (bracket) Same with 5 kg offset | pep | 180 deg | <= 45 | -135 | **FAIL** |
| B2 (bracket) 0.10 m beam chop at 8 and 10 m/s, 0 and 2 kg off centre | pep | 14.6 deg | <= 45 | +30.4 | pass |
| B3 (bracket) Same with the chop on the bow quarter | pep | 20.7 deg | <= 45 | +24.3 | pass |
| B4 (bracket) Race turn, 17 and 20 m at 6 m/s, 0 and 2 kg inside, calm and 0.10 m chop | pep | 42.3 deg | <= 45 | +2.74 | pass |
| B5 (bracket) Damper lost at 10 m/s in 0.10 m beam chop, speed set to 6 m/s after 1.5 s | pep | 28.3 deg | <= 45 | +16.7 | pass |
| B6 (bracket) Full rudder without the damper up to 6 m/s, 2 kg offset | pep | 45.1 deg | <= 45 | -0.132 | **FAIL** |
| B7 (bracket) As B1 with the CFD moment raised by its grid uncertainty | pep | 180 deg | <= 45 | -135 | **FAIL** |
| T1 Growth of porpoising with the tabs at 2 deg, 8-12 m/s, LCG 0.710 to 0.728 m, tab strength of formula or CFD | pep | -0.281 1/s | <= -0.2 | +0.0815 | pass |
| T2 Nose-dives in 0.10 m chop from ahead and astern at up to 10 m/s, tabs at 2 deg, loaded, tab strength of formula or CFD | pep | 0 runs | = 0 | +0 | pass |
| T2b Nose-dives in 0.10 m chop from ahead and astern at up to 10 m/s, tabs at 2 deg, without payload, tab strength of formula or CFD | pep | 11 runs | = 0 | -11 | **FAIL** |
| T4 Deck edge above water in 0.15 m chop from astern at 10 m/s, loaded, tabs at 2 deg, CFD strength (0 of 12 runs dive) | pep | -0.0426 m | >= 0 | -0.0426 | **FAIL** |
| T3 Same with the tabs at 3 deg, loaded, LCG 0.700 to 0.721 m, chop from astern at 8 and 10 m/s | pep | 0 runs | = 0 | +0 | pass |
| S20 Horizon stays in frame: 3 x rms pitch at 8 m/s wind, 0 to 1.5 m/s | roboboat | 6.78 deg | <= 24.8 | +18 | pass |
| S21 Camera attitude error after IMU correction with 30 ms offset, 8 m/s wind, 0 to 1.5 m/s | roboboat | 0.673 deg | <= 0.69 (tracker setting) | +0.0142 | pass |
| S22 Motion blur at 5 ms exposure, 2 x rms, 8 m/s wind, 0 to 1.5 m/s | roboboat | 4.11 px | <= 2 | -2.11 | **FAIL** |
| S23 Bridge clearance over the 1-in-1000 relative wave at 10 m/s wind (forward crossbeam, y 0.00) | roboboat | 1.37  | >= 1.2 | +0.171 | pass |
| S24 Water over a bow or stern deck at 8 m/s wind | roboboat | 39.1 1/h | <= 60 | +20.9 | pass |
| S25 Water-jet miss at 4 m from boat motion, rms, 6 m/s wind, no aim correction | roboboat | 0.107 m | <= 0.10 | -0.007 | **FAIL** |
| S26 Holds station with the weather on any side, 80 % thrust, 0.15 m/s current | roboboat | 10.5 m/s wind | >= 10 | +0.5 | pass |

Checks that start with B or say (bracket) use the worst-case drift moment. What is done about the failures added with the flow simulations; the others are in `../dispositions.yaml`:

- **Y5** The crew table allows less speed there. The structure track has checked the parts at 15.2 g.
- **B1** Accepted: 0.4 deg over, at 7.5 m/s only, no capsize, and the best estimate is 26 deg. If trials show more roll than the best estimate, 19 deg up to 7 m/s and 140 / speed above brings it to 44 deg. The contactor opens at 45 deg.
- **B1b** Accepted: 5 kg on the wrong side is more than the dock lean check lets through, and the bracket is worse than the tank shows beyond 10 deg of heel. At 45 deg the contactor opens.
- **B6** Accepted: 0.1 deg over at 6 m/s, no capsize, best estimate 34 deg. Without the damper 6 m/s is the highest speed, not a target.
- **B7** Accepted as an edge: the CFD would have to be 29 % too low and its moment would have to stay constant with heel, while the tank shows it falling to a quarter. Turn trials rise from 4 m/s in steps with an IMU log, and the contactor opens at 45 deg.
- **T2b** Without the payload the boat stays at 6 m/s or less (manual, step 25). The race is run with the payload.
- **T4** The crew table lowers the speed in 0.15 m following seas to the highest one that kept the bow above water.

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

Limits: The planing model has no tank data beyond 30 deg heel, so capsize thresholds are estimates. Roll stiffness at speed: the tank tests behind the correction ran at trim 6-18 deg and Cv 7-17.5, ours is 2.6 deg and Cv 4.9. The strip model gives about half of the roll moment from drift that tank and CFD show for the upright hull; it is added as a term and bracketed. The CFD value is one run on one grid at one yaw angle. The autopilot ends rudder beyond the plain limit after 0.6 s; the model does not. Rudder ventilation is a switch at 15 deg flow angle, bracketed by never ventilating; propeller racing out of the water is not modelled. The 30 deg limit for the race turn was set after the first results, from the range of the tank data. Long-crested seas; shallow water, wakes of other boats and wind gusts are not included. Wave heights come from fetch and wind formulas, not measurements at either site.

## Recommendations

- PEP: build the roll damper: rudder = heading loop - 0.20 s x roll rate, faded in from 1 to 4 m/s (4 to 7 m/s in the robustness runs), total lag up to 0.25 s. It holds for lag, servo speed, ventilation, drift moment, empty and heavy boat (highest peak 37 deg), so no passive change to the hull is needed; 3 kg or more off centre to port, and 12 m/s, use up the whole margin.
- PEP: if the damper is lost, set 6 m/s within 1.5 s, by script in autonomous modes and by the pilot in MANUAL. With the earlier rudder limit and without a reaction 3 of 12 runs reach 80 deg or more at the lowest stiffness and 2 at the design basis; the first passes 45 deg after 3.8 s.
- PEP: check the sign of the damper on the stand: starboard side going down must move the rudder to port. The wrong sign drives the roll.
- PEP: dock check: at rest the boat must lean 0 to 3.5 deg to STARBOARD, never to port (CG 0 to 11 mm to starboard). In that range peak roll stays under 28 deg at 10 m/s across 0.10 m chop with the damper on; 2 kg equivalent to port already gives 34 deg.
- PEP: roll guard: 30 deg for 0.15 s on roll minus the bank of the turn, response 6 m/s, not zero thrust. Subtract the bank: a 20 m race turn alone already leans close to 28 deg.
- PEP: leave the hull shape alone. No passive change tested (beam to 0.48 m, deadrise to 15 deg, CG 25 mm lower, skegs) brings every run under 45 deg.
- PEP: crew table: 0.10 m waves on the bow quarter 7 m/s, 0.15 m 5 m/s; 0.15 m from behind 9 m/s. Everything else to 10 m/s with the damper on.
- PEP: rudder limit in every mode, MANUAL included: 20 deg up to 7 m/s, then 140 / speed (17.5 deg at 8, 14 deg at 10 m/s). Rudder that steers out of a roll may reach 30 deg x 6.5 / speed while the damper works.
- PEP: race turns at 6 m/s with 20 m radius, as in the course now; that rolls the boat 4 deg less than 17 m in calm water in the bracket case.
- PEP: mounts, trays and battery straps: the highest vertical acceleration at the CG in sixteen 30 s runs with 0.10 m chop on the bow quarter is 12.0 g at 10 m/s with the roll moment from drift (9.0 g in six runs without it). It is not a limit, longer exposure gives more, so keep to the crew table and the structure study's safety factor. Head seas give only 3 g.
- PEP: keep static GM at or above 0.175 m loaded; the drawn boat has 0.179 m. Calculated capsizes begin at 0.10 m with 5 kg on the inside.
- PEP: tabs stay at 2 deg with the payload on board. Without it set them to 0 deg, or stay at 6 m/s or less with waves from behind.
- PEP: keep the trim tabs at 2 deg at 41.8 kg. At 0 deg the growth rate is +0.15 per second (porpoising), at 2 deg -0.41, for 2.6 N of drag at 10 m/s.
- PEP: keep LCG between 0.710 and 0.728 m at 41.8 kg with the tabs at 2 deg; growth -0.28 per second at the aft end, -0.45 at the forward end. Never further aft: move weight forward (3 mm of payload move the CG by 1 mm) rather than bend the tabs to 3 deg, which can end in a nose-dive in 0.15 m following seas if the tabs are as strong as the flow simulation says.
- RoboBoat: move 10 mm of LCG aft to float level (it trims -0.15 deg by the bow, which puts the bow deck in the waves first).
- RoboBoat: expose at 2.4 ms or shorter (2 px of blur at 8 m/s wind; the camera driver is set to 2 ms) and time-stamp images against the IMU to better than 30 ms.
- RoboBoat: fire the water jet on a pitch-corrected aim or average over several wave periods; uncorrected it misses by the target size above 6 m/s wind.
- RoboBoat simulator hydro block: {'added_mass': {'surge': 0.7, 'sway': 22.1, 'yaw': 3.39}, 'izz': 5.73, 'sway': {'lin': 13.3, 'quad': 133.0}, 'yaw': {'lin': 1.86, 'quad': 18.6}}

Sources: shoreline (c) OpenStreetMap contributors (ODbL); fetch growth from Hasselmann et al. (1973); course position from the RoboNation 2023 venue map.
