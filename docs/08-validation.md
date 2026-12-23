# Validation summary

Made by `python engineering/validation/matrix.py`. Do not edit.

**Everything here is calculated or simulated. No boat has been built and nothing has been measured.** 271 of 349 checks on the current design pass. Every check that fails is listed below. Each track has a `report.md` with methods, sources and limits. All checks: [`matrix.csv`](../engineering/validation/matrix.csv).

| Track | Checks passed | Method tested against known answers | Report |
|---|---:|---:|---|
| Flow simulation (CFD) | no boat results yet | 1 of 3 | [cfd](../engineering/validation/cfd/) |
| Propeller, shaft, motor | 37 of 45 | 41 of 51 | [propulsion](../engineering/validation/propulsion/) |
| Structure | 145 of 204 | 19 of 19 | [structure](../engineering/validation/structure/) |
| Motions and turning | not finished |  | [seakeeping](../engineering/validation/seakeeping/) |
| Flooding and stability | 13 of 15 | 6 of 6 | [flooding](../engineering/validation/flooding/) |
| Electrical | 65 of 74 | 15 of 15 | [electrical](../engineering/validation/electrical/) |
| Build tolerances | 11 of 11 | 1 of 1 | [tolerance](../engineering/validation/tolerance/) |

## Checks that fail

| Boat | Claim | Result | Needed | What we do about it |
|---|---|---|---|---|
| PEP | Same over 0.8 to 1.15 of the design rpm | 0.121 of the rate | >= 0.20 | **open** |
| PEP | No sheet cavitation inboard of 0.8R in inclined flow, final blade | 1.37 -Cpmin/sigma | <= 1.0 | **open** |
| PEP | Winding, same, highest published resistance for this motor | 102 C | <= 100 | **open** |
| RoboBoat | Holds position and any heading in 8 m/s wind with gusts | 0.714 fraction of max | <= 0.7 | **open** |
| RoboBoat | Holds any heading in 8 m/s with any one thruster failed | 1.45 fraction of max | <= 1.0 | **open** |
| PEP | Same with +20 % drag, 10 % capacity loss, 1.5 x resistance | -0.096 - | >= 0 | **open** |
| RoboBoat | 30-minute run on the worst mission, share of usable energy left (rb_4s20) | 0.167 - | >= 0.20 | **open** |
| PEP | Share that finish two miles inside absolute thermal, voltage and 90 % depth limits | 0.942 - | >= 0.95 | **open** |
| PEP | bottom skin survives 12 m/s in 0.15 m chop | 23.3 kPa | FoS >= 2.0 | **open** |
| PEP | plywood core does not shear | 0.859 of strength | FoS >= 2.0 | **open** |
| PEP | hull survives tow 3 g ahead | 3 g | FoS >= 3.0 | **open** |
| PEP | hull survives 5 g head-on collision | 5 g | FoS >= 2.0 | **open** |
| PEP | a 316 rod from the hardware shop would do | 33.4 MPa | FoS >= 2.0 | **open** |
| PEP | shaft survives a jammed propeller at cruise rpm | 134 N m | FoS >= 2.0 | **open** |
| PEP | no bending mode near blade rate at 10 m/s | 10.8 % gap | >= 20 % from blade rate | **open** |
| PEP | no bending mode near blade rate at 10 m/s | 11.2 % gap | >= 20 % from blade rate | **open** |
| PEP | no bending mode near blade rate at 10 m/s | 19.2 % gap | >= 20 % from blade rate | **open** |
| PEP | no bending mode near blade rate, turns | 4.94 % gap | >= 20 % from blade rate | **open** |
| PEP | no bending mode near blade rate, 12 m/s | 9.53 % gap | >= 20 % from blade rate | **open** |
| PEP | blade-rate shaking at resonance does not crack the shaft | 117 MPa | FoS >= 2.0 | **open** |
| PEP | 3/8 in 17-4PH rod takes the cross-flow load | 9.53 mm | FoS >= 2.0 | **open** |
| PEP | 3/8 in 17-4PH rod takes blade-rate resonance in turns | 9.53 mm | FoS >= 2.0 | **open** |
| PEP | blade rate does not sit on the torsional mode at turning speed | 9.66 % gap | >= 20 % | **open** |
| PEP | the 4 mm bottom alone would do | 748 N | FoS >= 2.0 | **open** |
| PEP | glue line alone holds the pads down in the bump | 0.241 MPa | FoS >= 3.0 | **open** |
| PEP | 12 mm 17-4PH stock does not bend | 436 MPa | FoS >= 2.0 | **open** |
| PEP | shorter lever | 354 MPa | FoS >= 2.0 | **open** |
| PEP | blade does not bend where the stock ends | 136 MPa | FoS >= 2.0 | **open** |
| PEP | 316 would do | 436 MPa | FoS >= 2.0 | **open** |
| PEP | the rod on the parts list would do | 611 MPa | FoS >= 2.0 | **open** |
| PEP | steering servo can hold the rudder at 12 m/s | 5.03 N m | <= 60 % of the 3.4 N m (35 kg cm) servo on the BOM | **open** |
| PEP | plywood does not crush under the washers | 4.77 MPa | FoS >= 3.0 | **open** |
| PEP | motor on the flexible bottom has no mode near shaft rate at cruise | 0 % gap | >= 20 % from shaft rate | **open** |
| PEP | the same with the bottom dry: on a stand, or airborne in chop | 7.78 % gap | >= 20 % from shaft rate | **open** |
| PEP | 5/16 in 304 U-bolt from the BOM | 161 MPa | FoS >= 3.0 | **open** |
| PEP | blade root holds full thrust | 24.4 MPa | FoS >= 2.0 | **open** |
| PEP | blade root lives through 5 million turns at cruise | 24.5 MPa | FoS >= 2.0 | **open** |
| PEP | blade root holds full thrust | 24.3 MPa | FoS >= 2.0 | **open** |
| PEP | blade root lives through 5 million turns at cruise | 24.5 MPa | FoS >= 2.0 | **open** |
| PEP | blade root holds full thrust | 24.4 MPa | FoS >= 2.0 | **open** |
| PEP | blade root lives through 5 million turns at cruise | 24.5 MPa | FoS >= 2.0 | **open** |
| PEP | blade root holds full thrust | 24.4 MPa | FoS >= 2.0 | **open** |
| PEP | blade root lives through 5 million turns at cruise | 24.5 MPa | FoS >= 2.0 | **open** |
| PEP | blade root holds full thrust | 24.3 MPa | FoS >= 2.0 | **open** |
| PEP | blade root lives through 5 million turns at cruise | 24.5 MPa | FoS >= 2.0 | **open** |
| RoboBoat | pylon lives through 1e6 thrust reversals | 4.55 MPa | FoS >= 2.0 | **open** |
| RoboBoat | pylon lives through 1e6 thrust reversals | 4.55 MPa | FoS >= 2.0 | **open** |
| RoboBoat | pylon survives a 10 kg log at 2 m/s | 5.18e+03 N | FoS >= 2.0 | **open** |
| RoboBoat | hull bottom survives when the pylon is what breaks | 323 N | FoS >= 1.5 | **open** |
| RoboBoat | pylon base sits on the flat between the bilge radii | 87.5 mm | <= 59 mm flat width | **open** |
| RoboBoat | pylon base sits on the flat between the bilge radii | 87.5 mm | <= 18 mm flat width | **open** |
| RoboBoat | extrusions stay elastic | 107 MPa | FoS >= 2.0 | **open** |
| RoboBoat | foam and skin around the hardpoint hold | 1.6 use | FoS >= 3.0 | **open** |
| RoboBoat | extrusions stay elastic | 115 MPa | FoS >= 3.0 | **open** |
| RoboBoat | foam and skin around the hardpoint hold | 1.91 use | FoS >= 3.0 | **open** |
| RoboBoat | extrusions stay elastic | 85 MPa | FoS >= 2.0 | **open** |
| RoboBoat | extrusions stay elastic | 113 MPa | FoS >= 3.0 | **open** |
| RoboBoat | bracketed joints do not slip | 10.7 N m | FoS >= 3.0 | **open** |
| RoboBoat | foam and skin around the hardpoint hold | 0.805 use | FoS >= 3.0 | **open** |
| RoboBoat | foam and skin around the hardpoint hold | 1.62 use | FoS >= 3.0 | **open** |
| RoboBoat | foam and skin around the hardpoint hold | 1.87 use | FoS >= 3.0 | **open** |
| RoboBoat | foam and skin around the hardpoint hold | 0.356 use | FoS >= 3.0 | **open** |
| RoboBoat | extrusions stay elastic | 58.1 MPa | FoS >= 3.0 | **open** |
| RoboBoat | bracketed joints do not slip | 8.09 N m | FoS >= 3.0 | **open** |
| RoboBoat | foam and skin around the hardpoint hold | 0.81 use | FoS >= 3.0 | **open** |
| RoboBoat | extrusions stay elastic | 61.1 MPa | FoS >= 3.0 | **open** |
| RoboBoat | one bow corner stays near the plane of the other three on two diagonal waves at 2 g | 62.5 mm | <= 2 % of length | **open** |
| PEP | Rights itself from upside down | -0.0326 m | > 0 | Accepted. No planing hull this shape rights itself. Batteries and payload are strapped for 3 g upward, and the boat floats with the deck up when swamped. Recovery line in the kit. |
| RoboBoat | Sudden beam gust that would capsize the boat | 23.3 m/s | >= 25 | Accepted. The gust is 52 mph. Rule: boat leaves the water above 19 m/s (42 mph) of gust. |
| PEP | Bus stays under the controller limit if braking is left on and the contactor opens (156 J) | 76.8 V | <= 75 V | Braking and regeneration are set to 0 in the controller file, and the start checklist reads the setting back. This check shows why it matters. |
| PEP | Surge clamp survives that energy | 153 J | <= 70.0971 J | Same cause: only happens with braking left on. |
| PEP | Bare board under a water film: leakage at which it can switch on or fail to stop | 300000.0 ohm | <= 1e4 ohm (assumed tap-water film) | Conformal coating is mandatory, on the parts list, and a hold point in both manuals. |
| RoboBoat | Bare board under a water film: leakage at which it can switch on or fail to stop | 300000.0 ohm | <= 1e4 ohm (assumed tap-water film) | Conformal coating is mandatory, on the parts list, and a hold point in both manuals. |
| RoboBoat | Computer case, black case: inside air in full sun at 30 C, highest load | 67.4 C | <= 60 C | Cases are painted white. The white-case check passes. |
| RoboBoat | Battery box, black case: inside air in full sun at 30 C, highest load | 67.3 C | <= 60 C | Cases are painted white. The white-case check passes. |
| RoboBoat | Raspberry Pi processor, white case, 100 % load for an hour (10.6 W) | 91.9 C | <= 80 C | Accepted. The vision program draws about 6 W and stays near 70 C (passes). At full load the computer slows itself down near 80 to 85 C, it does not fail. If bench test EB6 shows more than 8 W, cap the clock. |
| RoboBoat | Boat router inside the case | 48.3 C | <= 40 C | Accepted for a 30 minute run; a separate small box would be hotter (52 C calculated). The router carries only reports to shore, so the boat keeps control without it. Test EB6 on a hot bench decides. |
| PEP | WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 500 m | 3.47 dB | >= 10 dB | Video and tuning only. Control uses ELRS and the kill uses LoRa, with 14 and 22 dB in hand at 500 m. Losing WiFi does not stop the race. |

## Known answers a method did not reproduce

| Track | Case | Computed | Expected | Error |
|---|---|---:|---:|---:|
| Flow simulation (CFD) | Fridsma planing hull, V/sqrt(L) = 6, lift / weight, held at the measured trim and rise (Fridsma 1969, read from arXiv 1410.1918 fig. 8) | 1.12 | 1 | 12.1 % |
| Flow simulation (CFD) | Fridsma planing hull, V/sqrt(L) = 6, centre of pressure from the transom [m], must sit at the CG (Fridsma 1969: model free to trim, towed through the CG) | 0.351 | 0.394 | -11.1 % |
| Propeller, shaft, motor | XFOIL route, NACA 0012, Re 3e6, tripped: lift slope per degree (Abbott & von Doenhoff 1959 (lift); Ladson 1988, tripped, https://turbmodels.larc.nasa.gov/naca0012_val.html (drag)) | 0.114 | 0.107 | 6.27 % |
| Propeller, shaft, motor | DTMB 4119 KQ at J=0.9 (Jessup 1989 data as tabulated in METU thesis table 2.3, https://open.metu.edu.tr/bitstream/handle/11511/101180/index.pdf) | 0.027 | 0.0239 | 13 % |
| Propeller, shaft, motor | B3-55 P/D 1.25 efficiency at J/P=0.6 (B-series polynomials, Oosterveld & van Oossanen 1975) | 0.634 | 0.595 | 6.56 % |
| Propeller, shaft, motor | B3-50 P/D 1.0 KT at J/P=0.8 (B-series polynomials, Oosterveld & van Oossanen 1975) | 0.137 | 0.123 | 11.4 % |
| Propeller, shaft, motor | B3-50 P/D 1.0 KQ at J/P=0.8 (B-series polynomials, Oosterveld & van Oossanen 1975) | 0.0245 | 0.0221 | 11 % |
| Propeller, shaft, motor | 63100-140 motor plus controller loss at 1.51 Nm, 6078 rpm, R nom 34 mohm (https://cdn.shopify.com/s/files/1/0011/4039/1996/files/63100-140KV-48V.pdf) | 95.8 | 118 | -18.9 % |
| Propeller, shaft, motor | 7070-110 motor plus controller loss at 1.18 Nm, 4755 rpm, R nom 54 mohm (https://cdn.shopify.com/s/files/1/0011/4039/1996/files/7070-110KV-48V_1.pdf) | 69.7 | 54.7 | 27.5 % |
| Propeller, shaft, motor | 7070-110 motor plus controller loss at 1.18 Nm, 4755 rpm, R hi 109 mohm (https://cdn.shopify.com/s/files/1/0011/4039/1996/files/7070-110KV-48V_1.pdf) | 79.6 | 54.7 | 45.5 % |
| Propeller, shaft, motor | 2-blade optimum (D 132, P/D 1.10, EAR 0.45), open-water efficiency by lattice (B-series polynomials) | 0.728 | 0.77 | -5.43 % |
| Propeller, shaft, motor | 7070 continuous power in 25 C room air at 80 K winding rise (vendor rating 2,200 W, basis not stated, https://cdn.shopify.com/s/files/1/0011/4039/1996/files/7070-110KV-48V_1.pdf) | 1.48e+03 | 2.2e+03 | -32.8 % |

## Whole-boat simulations

PEP, two miles with the real ArduRover autopilot in the loop, 8 m/s wind, 0.4 m/s current:

| Settings | Finished | Time | Furthest off the line | Closest to a mark | Energy |
|---|---|---:|---:|---:|---:|
| safe | yes | 6:54.4 | 1.89 m | 7.1 m | 210 Wh |
| fast | yes | 6:18.1 | 2.24 m | 11.0 m | 238 Wh |

Faults injected at race speed: 21 of 21 handled as intended. Table: [software/pep/results](../software/pep/results/README.md).

RoboBoat, 40 simulated attempts per task and difficulty: [task success](../roboboat/competition/evidence/sim-task-success.md).

## What only a real test can settle

| Test | Checks it closes |
|---|---:|
| load one corner with 2x boat weight, look for slip marks at the brackets | 43 |
| pull one hardpoint on a test block to 3x | 21 |
| run-up with accelerometer | 13 |
| B2 dynamometer or tethered run with winding thermistor log | 9 |
| lift and tow tests with 2x load | 8 |
| static thrust pull and 10 min full-power tank run | 8 |
| 4 h tank run at cruise power, dye check | 8 |
| E4 | 8 |
| run-up with accelerometer on the thrust block | 6 |
| pressure-bag test of one bay | 5 |
| phase-current ripple log during run-up | 4 |
| side pull at blade mid-span to 2x | 4 |
| pull test on one pylon to 120 N | 4 |
| pull test after a season | 4 |
| pull one pylon to failure on a test block | 4 |
| EB6: closed case in the sun for 2 h with loggers | 4 |
| EW1: link statistics at twice the range | 4 |
| W3 speed run | 3 |
| short-beam shear coupon | 3 |
| pressure-bag test | 3 |
| side pull on the rudder to 2x | 3 |
| tap test on the motor with the boat afloat, then run-up with accelerometer | 3 |
| pull test 2x boat weight | 3 |
| pull-down test at the dock | 3 |
| swamp test in the pool | 3 |
