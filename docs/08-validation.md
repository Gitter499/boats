# Validation summary

Made by `python engineering/validation/matrix.py`. Do not edit.

**Everything here is calculated or simulated. No boat has been built and nothing has been measured.** 325 of 384 checks on the current design pass. Every check that fails is listed below. Each track has a `report.md` with methods, sources and limits. All checks: [`matrix.csv`](../engineering/validation/matrix.csv).

| Track | Checks passed | Method tested against known answers | Report |
|---|---:|---:|---|
| Flow simulation (CFD) | 11 of 13 | 18 of 20 | [cfd](../engineering/validation/cfd/) |
| Propeller, shaft, motor | 37 of 51 | 41 of 51 | [propulsion](../engineering/validation/propulsion/) |
| Structure | 132 of 152 | 22 of 22 | [structure](../engineering/validation/structure/) |
| Motions and turning | 36 of 51 | 49 of 53 | [seakeeping](../engineering/validation/seakeeping/) |
| Flooding and stability | 13 of 15 | 6 of 6 | [flooding](../engineering/validation/flooding/) |
| Electrical | 85 of 91 | 16 of 16 | [electrical](../engineering/validation/electrical/) |
| Build tolerances | 11 of 11 | 1 of 1 | [tolerance](../engineering/validation/tolerance/) |

## Checks that fail

| Boat | Claim | Result | Needed | What we do about it |
|---|---|---|---|---|
| verification | Grid uncertainty of drag, fridsma_slr6 | 11.5 % | <= 5 % | Accepted. This is the comparison with tank data, not our hull (3.8 % there). Against the tank the same run is 7 % low in drag. The table used for sizing is 30 % above the flow simulation at 10 m/s, more than both. |
| PEP | Grid uncertainty of the roll moment at 10 m/s, 5 deg heel | 29.3 % | <= 20 % | Accepted, with the uncertainty carried along. The flow simulation gives 60 to 75 N m per rad for the bare hull; 29 % less is 43 to 53, and the wave study's lowest case uses 41. The study of the push into a turn has its own worst case with this band added. |
| PEP | Shaft bending modes clear of shaft and blade rate everywhere from 80 to 115 % of the design rpm | 0.112 of the rate | >= 0.20 | The controller speed limit of 4,380 rpm keeps the shaft out of the top of this band; up to that limit the gap is about 20 %. The spin test confirms it. |
| PEP | Shaft bending modes clear of blade rate at the 6 m/s turn speed | 0.0928 of the rate | >= 0.20 | Accepted: propeller blade rate meets the first bending mode at turning speed, but the calculated shaking stress is far below the fatigue limit. With all steady loads added, the structure study finds a fatigue factor of about 2. The spin test with an accelerometer decides. |
| PEP | Torsional mode clear of blade rate in turns, 5 to 6 m/s | 0.187 of the rate | >= 0.20 | Accepted: 24 % clear at 6 m/s, about 19 % if a turn slows the boat to 5 m/s. Even exactly on the resonance the torque peaks stay below the coupling rating and far below the pin. The current ripple in the spin test decides. |
| PEP | Brass shear pin breaks before the coupling passes its peak torque | 15.8 Nm | <= 15 Nm | The strongest brass breaks 5 % above the coupling's peak torque, which would tear the spider but leave the jaws engaged. Break three pins on the bench; if they hold more than 15 Nm, turn the pins down to 2.9 mm. |
| PEP | Strut and hull bushes run inside the maker's dry speed limit (they run wet) | 2 m/s | <= 0.8 m/s | The limit is for dry running and the bushes run wet. Never spin the shaft dry for more than a few seconds. A 30 minute spin test in water measures wear; if it is too high, change to a water-lubricated rubber bearing. |
| PEP | No thrust-limiting cavitation at the design speed | 1.48 - | >= 1.5 | 2 % under a target that itself keeps 50 % in hand, at the 10 m/s design speed. At the 9.5 m/s race speed the thrust is lower and the target is met. Listen for it and look at the blades after 1 h of running. |
| PEP | No sheet cavitation on the inner 80 % of the blade with the shaft at 10 deg | 1.11 suction / cavitation number | <= 1.0 | Thrust is not limited, so the risk is pitting and noise. The ratio already includes t_scale 1.0; the blades are inspected after 1 h of running. |
| PEP | Motor winding stays cool enough in the two-mile race at the design speed, highest published winding resistance | 110 C | <= 100 | Measure the motor's winding resistance on arrival. Accept it for 10 m/s only at 35 mohm line to line or less; above that race at 9 m/s, or let the 85 C temperature derate slow the boat. |
| RoboBoat | Holds position and any heading in 8 m/s wind with gusts | 0.714 fraction of max | <= 0.7 | Accepted: 2 % over the target, and 29 % of the thrust is still in reserve in 8 m/s wind with gusts. The station-keeping test measures it. |
| RoboBoat | Holds any heading in 8 m/s with any one thruster failed | 1.45 fraction of max | <= 1.0 | Accepted: with three thrusters the boat can hold its bow to the wind with 26 % of the thrust, but not every heading. After a thruster failure it must turn its bow to the wind; confirm that in the software and in the test with one thruster unplugged. |
| PEP | Two miles at 10 m/s inside 80 % depth, share of usable energy left | 0.139 of usable energy | >= 0.15 | Not raced at 10 m/s for now. Race turns grew from 17 to 20 m for safety, which adds distance. At the planned first race speed of 9.5 m/s 19 % is left, or 17 % with the higher trim tab drag of the flow study. A full-distance run decides about 10 m/s. |
| PEP | Two miles at 10 m/s with 20 % more drag, 10 % capacity loss and 1.5 x battery resistance, share of usable energy left | -0.201 of usable energy | >= 0 | This stacks 20 % more drag, 10 % less capacity and 1.5 x battery resistance. Even at 9 m/s this case ends 2 % past the 80 % discharge limit. Race at 9.5 m/s only after a full-distance run shows at least 15 % left; otherwise go slower by the table in the battery section. |
| RoboBoat | 30-minute run on the worst mission, share of usable energy left (rb_4s20) | 0.0933 of usable energy | >= 0.20 | Accepted: the case is 30 minutes at 2 m/s without a pause, which no run asks for. It leaves 9 % of the usable charge in an aged pack. A busy run (1.5 m/s, 40 % holding in 6 m/s wind) leaves 66 %, holding beam-on in 8 m/s wind for 30 minutes leaves 48 %. Change packs between runs. The endurance log decides whether the power limit has to come down. |
| PEP | Share of random builds that finish two miles at 10 m/s inside the temperature, voltage and 90 % discharge limits | 0.876 of builds | >= 0.95 | Fails at 10 m/s, and not by sampling error: 88 % of random builds finish (84 to 90 %). The share is 96 % at 9.5 m/s and 98 % at 9 m/s, so the race speed is 9.5 m/s until the motor resistance and the energy of a full-distance run have been measured. |
| PEP | PEP bottom plywood and glass hold a slam at 12 m/s in 0.15 m chop | 24.4 kPa | FoS >= 2.0 | Accepted with a speed limit by chop height: 10.9 m/s (the rpm limit) to 0.10 m, 10 m/s to 0.12 m, 8 m/s to 0.15 m, 6 m/s to 0.20 m. 5 mm bottom ply would not lift it: the core shear stays the weak point. |
| PEP | PEP bottom plywood core does not shear in a slam at 12 m/s in 0.15 m chop | 0.828 of strength | FoS >= 2.0 | Accepted with a speed limit by chop height: 10.9 m/s (the rpm limit) to 0.10 m, 10 m/s to 0.12 m, 8 m/s to 0.15 m, 6 m/s to 0.20 m. Short-beam shear strips decide if it can be raised. |
| PEP | PEP 3/8 in propeller shaft: no bending mode near blade rate in 6 m/s turns | 15.7 % gap | >= 20 % from blade rate | Accepted: a turn lasts about 8 s, and the shaft is also checked right on that mode, see `shaken on the mode, turns`. Accelerometer on the motor plate and the thrust block in the first run-up decides; stop if a peak shows. |
| PEP | PEP 3/8 in propeller shaft survives running right on the bending resonance, turns | 93 MPa | FoS >= 2.0 | Accepted: 1.79 against 2.0 for endless life, while turns last about 8 s each. Accelerometer on the motor plate and the thrust block in the first run-up decides; stop if a peak shows. |
| PEP | PEP D30-L35 jaw coupling: the gap in 6 m/s turns survives any one wrong input | 20 % gap | >= 20 % | Accepted: only one input, 30 to 40 % wrong, closes the gap, and only in turns of about 8 s. The ripple of the motor current in the run-up shows the real mode. |
| PEP | PEP 3 mm brass shear pin in the 3/8 in shaft holds twice the largest running torque and thrust | 7 N m | FoS >= 2.0 | Break three pins from the bought rod; use it if they part between 13.8 and 15 N m. Calculated with the weakest brass. |
| PEP | PEP 3 mm brass shear pin breaks before the D30 coupling reaches its 15 N m limit | 17.5 N m | <= 15 N m | Same pin test: only rod that parts below 15 N m is used, whatever its data sheet says. After a jam, replace the coupling spider. |
| PEP | PEP 3/8 in shaft with its 3 mm cross hole stays elastic when the shear pin breaks | 17.5 N m | FoS >= 2.0 | Same pin test: at 15 N m the factor is 2.3. |
| PEP | PEP motor hanging from its front plate, webs as drawn: no rocking mode near shaft rate at 10 m/s, afloat or on the stand | 0 % gap | >= 20 % from shaft rate | Cannot be tuned away: water on the bottom moves the mode from 47 to 105 Hz and the motor can only be held by its front plate. Accepted on the forced-vibration result, see `motor shaking`: even right on the mode the lowest fatigue factor is 2.8 (2 needed). Accelerometer on the motor plate and the thrust block in the first run-up decides; stop if a peak shows. |
| PEP | PEP 6061 rudder blade does not bend below its boss, hard over at 10 m/s | 123 MPa | FoS >= 2.0 | Accepted: the autopilot stops the rudder at 20 degrees and shrinks it above 7 m/s, which cuts the load. A longer boss would cost several newtons of drag. Side pull on the blade to 2x before racing. |
| PEP | PEP the 18 mm boss of the 6061 rudder blade does not open round the stock, hard over at 12 m/s | 145 MPa | FoS >= 2.0 | Accepted at full stall only for a moment: the autopilot limits the rudder to 14 degrees at 10 m/s and 12 at 12 m/s. Side pull on the blade to 2x before racing. |
| PEP | PEP 6061 rudder blade does not bend below its boss, hard over at 12 m/s | 177 MPa | FoS >= 2.0 | Accepted: the autopilot stops the rudder at 20 degrees and shrinks it above 7 m/s, which cuts the load. A longer boss would cost several newtons of drag. Side pull on the blade to 2x before racing. |
| PEP | PEP 6061 rudder blade does not bend at 12 m/s with the rudder angle that the autopilot allows | 141 MPa | FoS >= 2.0 | Accepted: the autopilot stops the rudder at 20 degrees and shrinks it above 7 m/s, which cuts the load. A longer boss would cost several newtons of drag. Side pull on the blade to 2x before racing. |
| PEP | PEP rudder servo can hold a fully stalled rudder at 12 m/s | 5.03 N m | <= 60 % of the servo through the 1:1.5 linkage (4.0 N m at 8.4 V) | Accepted: the software shrinks the rudder above 7 m/s (12 degrees at 12 m/s, stall is near 20). A spring scale at the tiller confirms it. |
| PEP | PEP rudder: no sideways bending mode near blade rate of the propeller ahead of it, 10 m/s | 12.3 % gap | >= 20 % from blade rate | Accepted: the stock is checked right on this mode, see `rudder shaken on its mode`. Accelerometer on the tiller in the run-up. |
| PEP | PEP the bottom carries payload, packs, case and motor through a 9 g vertical peak | 0.521 of strength | FoS >= 2.0 | Fixed in the build manual: the keel fillet is 30 mm wide between the payload bearers (x 410 to 570, 14 g). The check shows the hull without it. The load is the upper estimate of a strip model; an accelerometer in the first run in chop shows the real peak. |
| PEP | PEP the plywood above the strap slot holds when the payload bounces up after a 9 g vertical peak | 16.8 MPa | FoS >= 2.0 | Fixed in the build manual: three layers of 6 oz tape, 60 mm long, over the top of the payload bearers above each strap slot (7 g). The check shows the bearer without it. |
| RoboBoat | RoboBoat thruster pylon survives hitting a 10 kg log at 2 m/s without breaking off | 6.21e+03 N | FoS >= 2.0 | Accepted: the nylon screws are meant to part before the hull is damaged; a cord keeps the thruster and spare screws are carried. |
| RoboBoat | RoboBoat hull bottom with its plywood hardpoint survives when a struck pylon comes off | 635 N | FoS >= 1.5 | Open until step 7 of the manual, before any pad is glued: pull one pylon to failure on a test block. The hull holds, but with 1.3 instead of 1.5 against the highest estimate of the screws. If they part above 560 N, use M2.5 nylon screws and inserts. |
| RoboBoat | RoboBoat aluminium crossbeams and rails stay elastic in a 3 g tow pull on one leg only, 30 degrees upward | 50.6 MPa | FoS >= 3.0 | Accepted: close to 3, far from bending, and only when one leg takes 3 g outward and upward at once. T-30 pulls one leg with 520 N, two thirds of this load, before the boat is used. Lift the boat by all four U-bolts, never by the tow rope. |
| PEP | Trim margin to the lower of two published porpoising limits, 8-12 m/s | 0.346 deg | >= 0.5 | Accepted: the published curves leave 0.35 deg without counting the trim tabs. With the tabs at 2 deg the motion model damps bouncing at 0.41 per second, twice our limit. Speed steps of 1 m/s with a bow camera decide; next step is tabs at 3 deg. |
| PEP | Same with the chop on the bow quarter, where the lowered side lands almost flat | 8.95 g | <= 5 (electronics and tray load case) | The first load case was too low, so the structure was checked again with 15.2 g at the parts and passes after two small layup changes. The crew table limits 0.10 m waves on the bow quarter to 7 m/s. IMU log in chop. |
| PEP | Heel on a straight course from propeller torque | 5.01 deg | <= 5 | Accepted: 0.01 deg over a comfort target. The weight sits 6.6 mm to starboard against the torque; more would make the boat lean at rest. |
| PEP | Peak roll at 10 m/s across 0.10 m chop with a plain autopilot (3 of 8 half-minute runs capsize) | 180 deg | <= 45 | This is why the roll damper is mandatory above 6 m/s. With it no run capsizes. Without proof on the water the limit in side waves is 8 m/s. |
| PEP | Same at the design-basis stiffness (1 of 8 capsize) | 180 deg | <= 45 | Same as above: the damper is mandatory; none of the damped runs capsizes. |
| PEP | Same with 5 kg off centre | 45.3 deg | <= 45 | 0.3 deg over the limit with 5 kg on the wrong side, more than the balance check at the dock lets through. At 3 kg one of 12 runs reached 51 deg, which opens the contactor. Straps are checked before every run. |
| PEP | Highest vertical acceleration at the CG at 10 m/s in 0.10 m chop on the bow quarter | 12 g | <= 9 (load case of the mounts) | The crew table allows less speed there. The structure track has checked the parts at 15.2 g. |
| PEP | (bracket) Full rudder at 5-11 m/s, 2 kg offset, damper on | 45.4 deg | <= 45 | Accepted: 0.4 deg over, at 7.5 m/s only, no capsize, and the best estimate is 26 deg. If trials show more roll than the best estimate, 19 deg up to 7 m/s and 140 / speed above brings it to 44 deg. The contactor opens at 45 deg. |
| PEP | (bracket) Same with 5 kg offset | 180 deg | <= 45 | Accepted: 5 kg on the wrong side is more than the dock lean check lets through, and the bracket is worse than the tank shows beyond 10 deg of heel. At 45 deg the contactor opens. |
| PEP | (bracket) Full rudder without the damper up to 6 m/s, 2 kg offset | 45.1 deg | <= 45 | Accepted: 0.1 deg over at 6 m/s, no capsize, best estimate 34 deg. Without the damper 6 m/s is the highest speed, not a target. |
| PEP | (bracket) As B1 with the CFD moment raised by its grid uncertainty | 180 deg | <= 45 | Accepted as an edge: the CFD would have to be 29 % too low and its moment would have to stay constant with heel, while the tank shows it falling to a quarter. Turn trials rise from 4 m/s in steps with an IMU log, and the contactor opens at 45 deg. |
| PEP | Nose-dives in 0.10 m chop from ahead and astern at up to 10 m/s, tabs at 2 deg, without payload, tab strength of formula or CFD | 11 runs | = 0 | Without the payload the boat stays at 6 m/s or less (manual, step 25). The race is run with the payload. |
| PEP | Deck edge above water in 0.15 m chop from astern at 10 m/s, loaded, tabs at 2 deg, CFD strength (0 of 12 runs dive) | -0.0426 m | >= 0 | The crew table lowers the speed in 0.15 m following seas to the highest one that kept the bow above water. |
| RoboBoat | Motion blur at 5 ms exposure, 2 x rms, 8 m/s wind, 0 to 1.5 m/s | 4.11 px | <= 2 | Fixed in the software: the camera driver uses 2 ms, which gives 1.6 pixels. Dock test with the camera. |
| RoboBoat | Water-jet miss at 4 m from boat motion, rms, 6 m/s wind, no aim correction | 0.107 m | <= 0.10 | Accepted: 7 mm over a 100 mm target. The jet runs for seconds and the simulated delivery succeeds in 99 of 100 runs. Jet test in waves. |
| PEP | Rights itself from upside down | -0.0284 m | > 0 | Accepted. No planing hull this shape rights itself. Batteries and payload are strapped for 3 g upward, and the boat floats with the deck up when swamped. Recovery line in the kit. |
| RoboBoat | Sudden beam gust that would capsize the boat | 23.4 m/s | >= 25 | Accepted. The gust is 52 mph. Rule: boat leaves the water above 19 m/s (42 mph) of gust. |
| PEP | Bus stays under the controller limit if braking is left on and the contactor opens (156 J) | 76.8 V | <= 75 V | Only with braking left on: battery regeneration and brake current are set to 0 in the controller file and read back before every launch, and again after every motor detection, which can write its own limits. |
| PEP | Surge clamp survives that energy | 153 J | <= 70.0971 J | Same cause: with braking at 0 the clamp never works. |
| PEP | Voltage at the contactor in the 26 microseconds of breaking peak current | 60.1 V | <= 55.5 V | Accepted: it lasts tens of microseconds while the contactor breaks full current, every contactor does it, and a multimeter cannot show it; every steady voltage is 50.4 V or less. |
| RoboBoat | Raspberry Pi processor, white case, 100 % load for an hour (10.6 W) | 91.9 C | <= 80 C | Accepted: the vision program draws about 6 W and passes; at full load the computer slows itself down and does not fail. Test EB6 decides. |
| RoboBoat | Boat router inside the case | 48.3 C | <= 40 C | Accepted for a 30 minute run: the router only carries reports to shore, the boat keeps control without it. Test EB6 decides. |
| PEP | WiFi 5.8 GHz, 6 Mbit/s: worst margin out to 500 m | 3.47 dB | >= 10 dB | Accepted: video and tuning only. Control uses ELRS and the stop uses LoRa, both with margin at this range. |

## Known answers a method did not reproduce

| Track | Case | Computed | Expected | Error |
|---|---|---:|---:|---:|
| Flow simulation (CFD) | Wigley hull Fn 0.316, total resistance coefficient, fixed attitude (Kajitani et al. 1983 (SRI 4 m model)) | 0.00451 | 0.00522 | -13.7 % |
| Flow simulation (CFD) | Fridsma planing hull, V/sqrt(L) = 4, free attitude, rise of the CG / length (Fridsma 1969, read from arXiv 1410.1918 fig. 8) | 0.0176 | 0.0215 | -17.9 % |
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
| Motions and turning | planing hull in waves, config B, wavelength 3 L, pitch / wave slope (Fridsma tests in Zarnick (1978)) | 2.21 | 1.67 | 32.2 % |
| Motions and turning | planing hull in waves, config B, wavelength 2 L, pitch / wave slope (Fridsma tests in Zarnick (1978)) | 0.704 | 0.55 | 28 % |
| Motions and turning | same, Lewandowski (1998) formula over test (NACA TN 4187 (1958), 13 pairs at trim 6-18 deg, Cv 7-17.5) | 1.36 | 1 | 35.6 % |
| Motions and turning | roll moment with 5-10 deg of drift, strip model over test (NACA TN 4187 (1958), 22 runs) | 0.488 | 1 | -51.2 % |

## Whole-boat simulations

PEP, two miles with the real ArduRover autopilot in the loop, 8 m/s wind, 0.4 m/s current:

| Settings | Finished | Time | Furthest off the line | Closest to a mark | Energy |
|---|---|---:|---:|---:|---:|
| safe | yes | 8:53.9 | 3.41 m | 14.5 m | 203 Wh |
| fast | yes | 8:30.6 | 2.9 m | 14.8 m | 213 Wh |
| chop | yes | 6:55.0 | 2.91 m | 15.6 m | 229 Wh |
| rough | yes | 7:29.9 | 2.54 m | 15.0 m | 225 Wh |

Faults injected at race speed: 29 of 29 handled as intended. Table: [software/pep/results](../software/pep/results/README.md).

RoboBoat, 40 simulated attempts per task and difficulty: [task success](../roboboat/competition/evidence/sim-task-success.md).

## What only a real test can settle

| Test | Checks it closes |
|---|---:|
| load one corner with 2x boat weight, look for slip marks at the brackets | 16 |
| load the strut barrel to 2x with the hull held | 14 |
| accelerometer in the first run in chop | 14 |
| side pull at blade mid-span to 2x | 11 |
| progressive turn trials with IMU log | 10 |
| B2 dynamometer or tethered run with winding thermistor log | 9 |
| run-up with accelerometer on the thrust block | 9 |
| pull one hardpoint on a test block to 3x | 8 |
| E4 | 8 |
| accelerometer on the motor plate in the run-up | 6 |
| - | 5 |
| instrumented tow test | 5 |
| same | 5 |
| B3 spin test with accelerometer on the strut | 4 |
| lift and tow tests with 2x load | 4 |
| break three pins on the bench | 4 |
| pull test on one pylon to 120 N | 4 |
| EW1: link statistics at twice the range | 4 |
| bollard and tow test | 3 |
| W3 speed run | 3 |
| pull the shaft forward with 520 N | 3 |
| phase-current ripple log during run-up | 3 |
| pull the tow ring to 1250 N once, straight ahead, hull held at the rudder bracket | 3 |
| pull one pylon to failure on a test block | 3 |
| beam runs in rising chop | 3 |
