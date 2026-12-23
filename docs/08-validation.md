# Validation summary

Made by `python engineering/validation/matrix.py`. Do not edit.

**Everything here is calculated or simulated. No boat has been built and nothing has been measured.** 225 of 266 checks on the current design pass. Every check that fails is listed below. Each track has a `report.md` with methods, sources and limits. All checks: [`matrix.csv`](../engineering/validation/matrix.csv).

| Track | Checks passed | Method tested against known answers | Report |
|---|---:|---:|---|
| Flow simulation (CFD) | no boat results yet | 1 of 3 | [cfd](../engineering/validation/cfd/) |
| Propeller, shaft, motor | 38 of 51 | 41 of 51 | [propulsion](../engineering/validation/propulsion/) |
| Structure | 78 of 98 | 19 of 19 | [structure](../engineering/validation/structure/) |
| Motions and turning | not finished |  | [seakeeping](../engineering/validation/seakeeping/) |
| Flooding and stability | 13 of 15 | 6 of 6 | [flooding](../engineering/validation/flooding/) |
| Electrical | 85 of 91 | 16 of 16 | [electrical](../engineering/validation/electrical/) |
| Build tolerances | 11 of 11 | 1 of 1 | [tolerance](../engineering/validation/tolerance/) |

## Checks that fail

| Boat | Claim | Result | Needed | What we do about it |
|---|---|---|---|---|
| PEP | Shaft bending modes clear of shaft and blade rate everywhere from 80 to 115 % of the design rpm | 0.112 of the rate | >= 0.20 | The controller speed limit of 4,380 rpm keeps the shaft out of the top of this band; up to that limit the gap is about 20 %. The spin test confirms it. |
| PEP | Shaft bending modes clear of blade rate at the 6 m/s turn speed | 0.0928 of the rate | >= 0.20 | Accepted: propeller blade rate meets the first bending mode at turning speed, but the calculated shaking stress is far below the fatigue limit. With all steady loads added, the structure study finds a fatigue factor of about 2. The spin test with an accelerometer decides. |
| PEP | Torsional mode clear of blade rate in turns, 5 to 6 m/s | 0.187 of the rate | >= 0.20 | Accepted: 24 % clear at 6 m/s, about 19 % if a turn slows the boat to 5 m/s. Even exactly on the resonance the torque peaks stay below the coupling rating and far below the pin. The current ripple in the spin test decides. |
| PEP | Brass shear pin breaks before the coupling passes its peak torque | 15.8 Nm | <= 15 Nm | The strongest brass breaks 5 % above the coupling's peak torque, which would tear the spider but leave the jaws engaged. Break three pins on the bench; if they hold more than 15 Nm, turn the pins down to 2.9 mm. |
| PEP | Strut and hull bushes run inside the maker's dry speed limit (they run wet) | 2 m/s | <= 0.8 m/s | The limit is for dry running and the bushes run wet. Never spin the shaft dry for more than a few seconds. A 30 minute spin test in water measures wear; if it is too high, change to a water-lubricated rubber bearing. |
| PEP | No thrust-limiting cavitation at the design speed | 1.48 - | >= 1.5 | 2 % under a target that itself keeps 50 % in hand, at the 10 m/s design speed. At the 9.5 m/s race speed the thrust is lower and the target is met. Listen for it and look at the blades after 1 h of running. |
| PEP | No sheet cavitation on the inner 80 % of the blade with the shaft at 10 deg | 1.11 suction / cavitation number | <= 1.0 | Thrust is not limited, so the risk is pitting and noise. The ratio already includes t_scale 1.0; the blades are inspected after 1 h of running. |
| PEP | Motor winding stays cool enough in the two-mile race at the design speed, highest published winding resistance | 111 C | <= 100 | Measure the motor's winding resistance on arrival. Accept it for 10 m/s only at 39 mohm line to line or less; above that race at 9 m/s, or let the 85 C temperature derate slow the boat. |
| RoboBoat | Holds position and any heading in 8 m/s wind with gusts | 0.714 fraction of max | <= 0.7 | Accepted: 2 % over the target, and 29 % of the thrust is still in reserve in 8 m/s wind with gusts. The station-keeping test measures it. |
| RoboBoat | Holds any heading in 8 m/s with any one thruster failed | 1.45 fraction of max | <= 1.0 | Accepted: with three thrusters the boat can hold its bow to the wind with 26 % of the thrust, but not every heading. After a thruster failure it must turn its bow to the wind; confirm that in the software and in the test with one thruster unplugged. |
| PEP | Two miles at 10 m/s with 20 % more drag, 10 % capacity loss and 1.5 x battery resistance, share of usable energy left | -0.158 of usable energy | >= 0 | This stacks 20 % more drag, 10 % less capacity and 1.5 x battery resistance. Even at 9 m/s this case ends 2 % past the 80 % discharge limit. Race at 9.5 m/s only after a full-distance run shows at least 15 % left; otherwise go slower by the table in the battery section. |
| RoboBoat | 30-minute run on the worst mission, share of usable energy left (rb_4s20) | 0.167 of usable energy | >= 0.20 | Accepted: the boat still finishes a 30 minute run with charge left. Swap packs between runs; the endurance log decides whether the software power cap has to come down. |
| PEP | Share of random builds that finish two miles at 10 m/s inside the temperature, voltage and 90 % discharge limits | 0.908 of builds | >= 0.95 | Fails at 10 m/s, and not by sampling error: 91 % of random builds finish (88 to 93 %). The share is 96 % at 9.5 m/s and 98 % at 9 m/s, so the race speed is 9.5 m/s until the motor resistance and the energy of a full-distance run have been measured. |
| PEP | PEP bottom plywood and glass hold a slam at 12 m/s in 0.15 m chop | 23.3 kPa | FoS >= 2.0 | Proposed speed limit by chop height: 12 m/s to 0.08 m, 10 m/s to 0.12 m, 8 m/s to 0.15 m, 6 m/s to 0.20 m. 5 mm bottom ply would not lift it: the core shear stays at 1.6. |
| PEP | PEP bottom plywood core does not shear in a slam at 12 m/s in 0.15 m chop | 0.859 of strength | FoS >= 2.0 | Same proposed speed limit by chop height (10 m/s only up to 0.12 m). Short-beam shear strips decide if it can be raised. |
| PEP | PEP rudder servo can hold a fully stalled rudder at 12 m/s | 5.03 N m | <= 60 % of the 4.4 N m (45 kg cm) servo on the BOM | The software shrinks full rudder above 6.5 m/s (16 degrees at 12 m/s, stall is near 20). The servo then needs 0.9 N m if the force acts at a quarter chord, but 4.0 N m if it acts at 35 %; a spring scale at the tiller decides. |
| PEP | PEP transom does not crush under 18 mm washers of the rudder bracket, hard over at 12 m/s | 4.77 MPa | FoS >= 3.0 | Proposed, not yet drawn: 70 x 90 x 3 mm backing plate inside the transom (+0.05 kg, factor 6). |
| PEP | PEP bow tow eye, 5/16 in U-bolt, stays elastic in a 3 g tow snatch at 30 degrees | 161 MPa | FoS >= 3.0 | Proposed, not yet drawn: 3/8 in U-bolt with the loop at most 14 mm proud, through the stem block (factor 3.5). |
| PEP | PEP thrust block web held by epoxy fillets alone: glue line to the bottom carries 260 N forward | 260 N | FoS >= 3.0 | Proposed, not yet drawn: 50 mm wide 6 oz glass tape on both faces of the web (+0.03 kg). |
| PEP | PEP 3/8 in propeller shaft: no bending mode near blade rate in 6 m/s turns | 7.87 % gap | >= 20 % from blade rate | Accepted: turns last about 8 s and the shaft has a factor of 2 even right on that mode. Accelerometer on the thrust block in the first run-up decides; stop if a peak shows. |
| PEP | PEP 3/8 in propeller shaft: no bending mode near blade rate at 12 m/s | 17.4 % gap | >= 20 % from blade rate | Top speed is held to 10 m/s until the run-up is done. Accelerometer on the thrust block in the first run-up decides; stop if a peak shows. |
| PEP | PEP 3/8 in propeller shaft survives running right on the bending resonance, turns | 81.8 MPa | FoS >= 2.0 | Accepted: under 2 by less than 2 %, against endless life. Accelerometer on the thrust block in the first run-up decides; stop if a peak shows. |
| PEP | PEP 3/8 in propeller shaft survives running right on the bending resonance, 12 m/s | 138 MPa | FoS >= 2.0 | Top speed is held to 10 m/s until the run-up is done. Accelerometer on the thrust block in the first run-up decides; stop if a peak shows. |
| PEP | PEP D30-L35 jaw coupling: the gap in 6 m/s turns survives any one wrong input | 17.6 % gap | >= 20 % | Accepted: only a 40 % error in the water carried by the propeller closes the gap. The ripple of the motor current in the run-up shows the real mode. |
| PEP | PEP 3 mm brass shear pin in the 3/8 in shaft holds twice the largest running torque | 6.89 N m | FoS >= 2.0 | Break three pins from the bought rod; use it if they part between 13.8 and 15 N m. |
| PEP | PEP 3 mm brass shear pin breaks before the D30 coupling reaches its 15 N m limit | 17.5 N m | <= 15 N m | Break three pins from the bought rod; use it if they part between 13.8 and 15 N m. After any jam, replace the coupling spider. |
| PEP | PEP 3/8 in shaft with its 3 mm cross hole stays elastic when the shear pin breaks | 17.5 N m | FoS >= 2.0 | Same pin test: at 15 N m the factor is 2.3. |
| PEP | PEP glue joint with the stock only 30 mm into the rudder blade, hard over at 10 m/s | 17.3 MPa | FoS >= 3.0 | Proposed, not yet drawn: run the stock 90 mm into the blade, 295 mm long in all; one 12 in bar is enough. |
| PEP | PEP glue joint with the stock only 30 mm into the rudder blade, hard over at 12 m/s | 24.9 MPa | FoS >= 3.0 | Proposed, not yet drawn: run the stock 90 mm into the blade, 295 mm long in all; one 12 in bar is enough. |
| RoboBoat | RoboBoat thruster pylon printed in ASA lives through a million thrust reversals | 4.55 MPa | FoS >= 2.0 | Proposed, not yet drawn: print in PA6-CF with an 8 mm base and a collar at the strut (factor 2.9); ASA pylons only for the first tests, dye check after each water day. |
| RoboBoat | RoboBoat thruster pylon survives hitting a 10 kg log at 2 m/s | 5.18e+03 N | FoS >= 2.0 | Accepted: the pylon is meant to break before the hull does; a cord keeps the thruster and spares are carried. |
| RoboBoat | RoboBoat pylon screws sit at least two diameters inside the plywood in the hull bottom | 0.911 mm | >= 6 mm edge distance | Proposed, not yet drawn: base plate square to the hull, only the strut toed (13 mm of edge distance). |
| RoboBoat | RoboBoat bolted joints between beams and rails do not slip in a 3 g tow pull on one leg only | 6.69 N m | FoS >= 3.0 | Misses by less than 1 % after the boat grew to 25.8 kg. Proposed, not yet drawn: weak link of at most 650 N in each tow leg, or a third bracket at the forward joints. A corner-load test measures the slip. |
| PEP | Rights itself from upside down | -0.0288 m | > 0 | Accepted. No planing hull this shape rights itself. Batteries and payload are strapped for 3 g upward, and the boat floats with the deck up when swamped. Recovery line in the kit. |
| RoboBoat | Sudden beam gust that would capsize the boat | 21.6 m/s | >= 25 | Accepted. The gust is 52 mph. Rule: boat leaves the water above 19 m/s (42 mph) of gust. |
| PEP | Bus stays under the controller limit if braking is left on and the contactor opens (156 J) | 76.8 V | <= 75 V | Only with braking left on: battery regeneration and brake current are set to 0 in the controller file and read back before every launch. |
| PEP | Surge clamp survives that energy | 153 J | <= 70.0971 J | Same cause: with braking at 0 the clamp never works. |
| PEP | Voltage at the contactor in the 26 microseconds of breaking peak current | 60.1 V | <= 55.5 V | Accepted: it lasts tens of microseconds while the contactor breaks full current, every contactor does it, and a multimeter cannot show it; every steady voltage is 50.4 V or less. |
| RoboBoat | Raspberry Pi processor, white case, 100 % load for an hour (10.6 W) | 91.9 C | <= 80 C | Accepted: the vision program draws about 6 W and passes; at full load the computer slows itself down and does not fail. Test EB6 decides. |
| RoboBoat | Boat router inside the case | 48.3 C | <= 40 C | Accepted for a 30 minute run: the router only carries reports to shore, the boat keeps control without it. Test EB6 decides. |
| PEP | WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 500 m | 3.47 dB | >= 10 dB | Accepted: video and tuning only. Control uses ELRS and the stop uses LoRa, both with margin at this range. |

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
| Propeller, shaft, motor | 2-blade optimum (D 132, P/D 1.10, EAR 0.45), open-water efficiency by lattice (B-series polynomials) | 0.729 | 0.769 | -5.25 % |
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
| load one corner with 2x boat weight, look for slip marks at the brackets | 14 |
| B2 dynamometer or tethered run with winding thermistor log | 9 |
| run-up with accelerometer on the thrust block | 8 |
| E4 | 8 |
| pull one hardpoint on a test block to 3x | 7 |
| B3 spin test with accelerometer on the strut | 4 |
| lift and tow tests with 2x load | 4 |
| EW1: link statistics at twice the range | 4 |
| W3 speed run | 3 |
| pull the shaft forward with 520 N | 3 |
| phase-current ripple log during run-up | 3 |
| break three pins on the bench | 3 |
| pull-down test at the dock | 3 |
| swamp test in the pool | 3 |
| E1 | 3 |
| E10: unplug GNSS; halt the autopilot in the debugger | 3 |
| Float test | 3 |
| B3 spin test, phase-current ripple | 2 |
| B5 locked-propeller torque test | 2 |
| B5 locked-propeller torque test: break three pins | 2 |
| W6 with one thruster unplugged | 2 |
| W5 full-distance run | 2 |
| drop test and pressure-bag test of one bay | 2 |
| short-beam shear coupon | 2 |
| pressure-bag test of one bay | 2 |
