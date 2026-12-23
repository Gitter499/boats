# Propulsion: propeller, drive, heat, battery, thrusters

Design hash `b8243ae2c395`. Rebuild with `python engineering/validation/propulsion/run.py`. 37 of 45 checks and 41 of 51 verification cases pass.

**Answer.** Flipsky 80100 130KV outrunner on a 75100 controller and one 12S 8 Ah pack drives a 130 mm x 1.3 three-blade propeller directly. At 10 m/s it needs 1,923 W at the shaft (4.6 Nm, 3,978 rpm) and 2,254 W from the battery, for 136 N of drag. Two miles take 6.5 min and 229 Wh.

Drag is the larger of the table in `pep/design.yaml` (136 N at 10 m/s) and Savitsky for the hull in that file (136 N). The table is out of date.

| Motor | Price | Mass | Continuous shaft W, no cooling | with plate and fan | Fastest two-mile cruise, plate and fan |
|---|---:|---:|---:|---:|---:|
| 63100-140 | $137 | 1.4 kg | 1,380 / 969 | 1,805 / 1,266 | 9.7 / 7.1 m/s |
| 7070-110 | $101 | 1.1 kg | 1,300 / 910 | 1,696 / 1,188 | 9.3 / 6.5 m/s |
| 80100-130 | $229 | 1.8 kg | 1,656 / 1,338 | 2,223 / 1,794 | 11.0 / 9.9 m/s |
| 65121-130 | $200 | 1.6 kg | none | 1,251 / 1,076 | 7.6 / 6.1 m/s |
| 65161-120 | $301 | 3.0 kg | none | 1,889 / 1,450 | 11.0 / 9.7 m/s |

Pairs are for the listed and the highest published winding resistance, with the winding held to 100 C in 30 C air and full sun. The 63100-140 data sheet lists 33.5 mohm, but its own bench point fits 67. A belt does not help: at 1.25:1 it costs more in belt loss than it saves in motor heat, and the higher-resistance motors run out of voltage.

![Temperatures](figs/thermal.png)
![Drive](figs/drivetrain.png)

## Checks that fail or have less than 15 % margin

All of them are in `results.json`.

| Check | Value | Criterion | Margin | Result |
|---|---:|---|---:|---|
| Same over 0.8 to 1.15 of the design rpm (PEP) | 0.121 of the rate | >= 0.20 | -40 % | **FAIL** |
| No sheet cavitation inboard of 0.8R in inclined flow, final blade (PEP) | 1.371 -Cpmin/sigma | <= 1.0 | -37 % | **FAIL** |
| Winding, same, highest published resistance for this motor (PEP) | 101.8 C | <= 100 | -3 % | **FAIL** |
| Holds position and any heading in 8 m/s wind with gusts (RoboBoat) | 0.7142 fraction of max | <= 0.7 | -2 % | **FAIL** |
| Holds any heading in 8 m/s with any one thruster failed (RoboBoat) | 1.453 fraction of max | <= 1.0 | -31 % | **FAIL** |
| Same with +20 % drag, 10 % capacity loss, 1.5 x resistance (PEP) | -0.09598  | >= 0 | -10 % | **FAIL** |
| 30-minute run on the worst mission, share of usable energy left (rb_4s20) (RoboBoat) | 0.1669  | >= 0.20 | -17 % | **FAIL** |
| Share that finish two miles inside absolute thermal, voltage and 90 % depth limits (PEP) | 0.942  | >= 0.95 | -1 % | **FAIL** |
| Turns inside 15 m at 6.0 m/s with 75 % rudder (race in design.yaml) (PEP) | 14.88 m | <= 15 | 1 % | pass |
| 12 mm rudder stock of 620 MPa yield holds full lift at 12 m/s (PEP) | 1.554  | >= 1.5 | 4 % | pass |
| No thrust-limiting cavitation at the design speed (PEP) | 1.549  | >= 1.5 | 3 % | pass |
| Propeller stays immersed at speed and in an 8 deg roll (PEP) | 0.9785  | >= 0.95 | 3 % | pass |
| Bus voltage in regeneration on a full pack (PEP) | 50.4 V | <= 55.5 V | 10 % | pass |
| Winding with no cooling at all, two-mile race (PEP) | 94.24 C | <= 100 | 8 % | pass |
| Lowest bus voltage in the race, cold and aged pack (PEP) | 42.27 V | >= 38.4 | 10 % | pass |
| Bus at the software power limit, aged pack at 30 % charge (RoboBoat) | 14.71 V | >= 12.8 | 15 % | pass |
| Share of builds that reach 10 m/s at 60 % charge (PEP) | 0.998  | >= 0.90 | 11 % | pass |

## Propeller

The propeller drawn before this study (133 mm x 1.25) needs 2,272 W, within 0.8 % of the selected one. The ABS propeller in the parts list needs 2,690 W and clears the hull by 7 % of its diameter. In the lattice code three blades are best; the polynomials favour two, so two blades are not recommended without a test. Shape search: 90 evaluations, efficiency 0.738 to 0.746, worst suction over cavitation number 1.83 to 1.09.

![Propeller](figs/propeller.png)

Thickness: 18 % more than design.yaml (t_scale 1.0) lowers the worst suction ratio from 1.37 to 1.15 and the cruise stress by 28 %, for 0.5 points of efficiency. Plastic blades fail: glass-filled PA12 reaches 36 MPa against 6 allowed.

| How it is made | Thinnest blade that passes, of the CAD first cut | Used | Mass | Battery power |
|---|---:|---:|---:|---:|
| 6061-T6, 3-axis CNC in two set-ups | x0.77 | x0.85 | 79 g | 2,263 W |
| 6061 metal print | x0.81 | x0.85 | 80 g | 2,292 W |
| 316L metal print | x0.60 | x0.85 | 232 g | 2,291 W |
| A356-T6 investment or lost-PLA cast | x0.98 | x0.98 | 88 g | 2,327 W |
| A356 as cast in a student foundry | x1.25 | x1.25 | 99 g | 2,363 W |
| 7-1/4 in outboard propeller, 5.5 in pitch, cut to 133 mm, faired 50 mm hub | - | - | - | 2,744 W |

A 50 mm outboard hub costs 12 N faired and 47 N bare; the 24 mm hub with a cone costs 1.8 N.

## Running gear

Appendage drag at 10 m/s fell from 37.7 N before iteration 5 to 25.0 N for the gear now in design.yaml; the hub and the strut base plate were the largest items. The best strut and shaft in the search save 1.1 N more, so no change is proposed. The 55 x 160 mm rudder turns in 14.9 m at 6.0 m/s with 75 % rudder and 9.8 m with full rudder.

![Running gear](figs/running_gear.png)

## Battery, RoboBoat and spread

![Battery](figs/battery.png)
![Thrusters](figs/roboboat_thrusters.png)
![Monte Carlo](figs/montecarlo.png)

Of 500 random builds 100 % reach 10 m/s and 94 % finish inside every absolute limit; 84 % also keep the 20 K winding margin. At 9.5 and 9 m/s 98 and 98 % finish.

## Verification: failures, and the cases at the boat's own loading

| Case | Computed | Reference | Error | Allowed | |
|---|---:|---:|---:|---:|---|
| XFOIL route, NACA 0012, Re 3e6, tripped: lift slope per degree | 0.1137 | 0.107 | 6.27 % | 6 % | **FAIL** |
| DTMB 4119 KQ at J=0.9 | 0.02701 | 0.0239 | 13.01 % | 10 % | **FAIL** |
| B3-55 P/D 1.25 efficiency at J/P=0.6 | 0.6343 | 0.5952 | 6.56 % | 5 % | **FAIL** |
| B3-50 P/D 1.0 KT at J/P=0.8 | 0.1371 | 0.123 | 11.44 % | 10 % | **FAIL** |
| B3-50 P/D 1.0 KQ at J/P=0.8 | 0.0245 | 0.02207 | 11.03 % | 10 % | **FAIL** |
| drawn propeller at 10 m/s, rpm for the needed thrust | 0.9852 | 1.0 | -1.48 % | 4 % | ok |
| drawn propeller at 10 m/s, open-water efficiency | 0.745 | 0.7474 | -0.32 % | 5 % | ok |
| chosen propeller at 10 m/s, rpm for the needed thrust | 0.9852 | 1.0 | -1.48 % | 4 % | ok |
| chosen propeller at 10 m/s, open-water efficiency | 0.745 | 0.7474 | -0.32 % | 5 % | ok |
| chosen propeller at 5 m/s, rpm for the needed thrust | 0.9949 | 1.0 | -0.51 % | 4 % | ok |
| chosen propeller at 5 m/s, open-water efficiency | 0.7111 | 0.6945 | 2.4 % | 5 % | ok |
| 63100-140 motor plus controller loss at 1.51 Nm, 6078 rpm, R nom 34 mohm | 95.75 | 118.0 | -18.86 % | 15 % | **FAIL** |
| 7070-110 motor plus controller loss at 1.18 Nm, 4755 rpm, R nom 54 mohm | 69.72 | 54.68 | 27.5 % | 15 % | **FAIL** |
| 7070-110 motor plus controller loss at 1.18 Nm, 4755 rpm, R hi 109 mohm | 79.56 | 54.68 | 45.49 % | 15 % | **FAIL** |
| 2-blade optimum (D 132, P/D 1.10, EAR 0.45), open-water efficiency by lattice | 0.728 | 0.7698 | -5.43 % | 5 % | **FAIL** |
| 7070 continuous power in 25 C room air at 80 K winding rise | 1478.0 | 2200.0 | -32.8 % | 25 % | **FAIL** |

![Verification](figs/verification.png)

## Recommendations

- Motor Flipsky 80100 130KV sensored outrunner ($229), controller Flipsky 75100 Pro V2.0 ($98), Zeee 6S 8000 mAh 120C XT60, 2-PACK ($170), direct drive.
- Propeller 130 mm x P/D 1.3 x EAR 0.55, 3 blades, camber 0.021, pitch factor 1.09 at the root and 0.974 at the tip, 24 mm hub with tail cone, t_scale 1.0 instead of 0.85. Primary: 316L metal print, about 232 g. Backup: the same blade milled from 6061. No plastic.
- Rudder stock of at least 620 MPa yield (17-4PH); 304 fails. software/pep/mission.py still asks for 12 m at 6.0 m/s, where 75 % rudder gives 14.9 m: use the 15 m at 6.0 m/s of design.yaml.
- Race at 9.5 m/s until the motor resistance is measured: 98 % of simulated builds finish, against 94 % at 10 m/s. With an old or cold pack use 9 m/s.
- Water-cooled plate under motor mount and controller (5 mm copper tube, scoop, transom outlet) and an 80 mm fan. Motor temperature derate from 85 C, cut at 100 C.
- Controller limits: 85 A DC-equivalent motor (98 A phase), 80 A battery, no regeneration, 1.5 s throttle ramp, 3 s stall cut-off.
- Accept the motor only if controller detection reads at most 19 mohm per phase (39 line to line); above that cruise at 9 m/s (limit 25).
- RoboBoat: 20 A fuse per thruster, 60 A main, software cap 75 % of the four-thruster total.

## Limits

- Winding resistance of the 80100 comes from one forum detection and one listing; its no-load current, controller loss and all thermal conductances are estimates.
- Hump drag below 5 m/s is the estimate in pep/design.yaml, not a planing-method result.
- The lattice code under-predicts torque when the blade is close to stall (J/P below 0.5), so launch figures use the B-series polynomials.
- The inclined-flow section check is quasi-steady, which overstates the swing by about two.
- Hub, strut and rudder drag use handbook coefficients. The turning radius uses the race simulator with a handbook lift slope.
- Metal print cost is a published price per gram, not a quote.
- No forward-speed test data exist for the U5 or T200; the speed loss is a momentum-theory bracket.

## Sources

- https://cdn.shopify.com/s/files/1/0011/4039/1996/files/63100-140KV-48V.pdf
- https://cdn.shopify.com/s/files/1/0011/4039/1996/files/7070-110KV-48V_1.pdf
- https://open.metu.edu.tr/bitstream/handle/11511/101180/index.pdf
- https://turbmodels.larc.nasa.gov/naca0012_val.html (drag
- T200 measurements: https://cad.bluerobotics.com/T200-Public-Performance-Data-10-20V-September-2019.xlsx
- U5 vendor table: https://www.underwaterthruster.com/products/u5-12v-24v-7kg-underwater-thruster
- Resistance sources per motor: `data/motors.yaml`. Prices: `bom/sources/propulsion.yaml`.
