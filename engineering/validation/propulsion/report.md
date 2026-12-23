# Propulsion: propeller, drive, heat, battery, thrusters

Design hash `50b470459189`. Rebuild with `python engineering/validation/propulsion/run.py`. 38 of 51 checks on the chosen design and 41 of 51 verification cases pass.

**Answer.** Flipsky 80100 130KV outrunner on a 75100 controller and one 12S 8 Ah pack drives a 130 mm x 1.3 three-blade propeller directly. At 10 m/s it needs 2,029 W at the shaft (4.8 Nm, 4,013 rpm) and 2,383 W from the battery, for 142 N of drag. Two miles take 6.5 min and 241 Wh.

Drag is the larger of the table in `pep/design.yaml` (142 N at 10 m/s) and Savitsky for the hull in that file (140 N). They agree.

| Motor | Price | Mass | Continuous shaft W, no cooling | with plate and fan | Fastest two-mile cruise, plate and fan |
|---|---:|---:|---:|---:|---:|
| 63100-140 | $137 | 1.4 kg | 1,389 / 975 | 1,818 / 1,276 | 9.3 / 0.0 m/s |
| 7070-110 | $101 | 1.1 kg | 1,308 / 915 | 1,708 / 1,196 | 8.8 / 0.0 m/s |
| 80100-130 | $229 | 1.8 kg | 1,665 / 1,345 | 2,239 / 1,807 | 11.0 / 9.3 m/s |
| 65121-130 | $200 | 1.6 kg | none | 1,259 / 1,083 | 5.8 / 0.0 m/s |
| 65161-120 | $301 | 3.0 kg | none | 1,900 / 1,458 | 11.0 / 9.1 m/s |

Pairs are for the listed and the highest published winding resistance, with the winding held to 100 C in 30 C air and full sun. The 63100-140 data sheet lists 33.5 mohm, but its own bench point fits 67. A belt does not help: at 1.25:1 it costs more in belt loss than it saves in motor heat, and the higher-resistance motors run out of voltage.

![Temperatures](figs/thermal.png)
![Drive](figs/drivetrain.png)

## Checks that fail or have less than 15 % margin

Only checks on the chosen design are shown. All of them are in `results.json`.

| Check | Value | Criterion | Margin | Result |
|---|---:|---|---:|---|
| Shaft bending modes clear of shaft and blade rate everywhere from 80 to 115 % of the design rpm (PEP) | 0.1118 of the rate | >= 0.20 | -44 % | **FAIL.** The controller speed limit of 4,380 rpm keeps the shaft out of the top of this band; up to that limit the gap is about 20 %. The spin test confirms it. |
| Shaft bending modes clear of blade rate at the 6 m/s turn speed (PEP) | 0.09277 of the rate | >= 0.20 | -54 % | **FAIL.** Accepted: propeller blade rate meets the first bending mode at turning speed, but the calculated shaking stress is far below the fatigue limit. With all steady loads added, the structure study finds a fatigue factor of about 2. The spin test with an accelerometer decides. |
| Torsional mode clear of blade rate in turns, 5 to 6 m/s (PEP) | 0.1874 of the rate | >= 0.20 | -6 % | **FAIL.** Accepted: 24 % clear at 6 m/s, about 19 % if a turn slows the boat to 5 m/s. Even exactly on the resonance the torque peaks stay below the coupling rating and far below the pin. The current ripple in the spin test decides. |
| Brass shear pin breaks before the coupling passes its peak torque (PEP) | 15.82 Nm | <= 15 Nm | -5 % | **FAIL.** The strongest brass breaks 5 % above the coupling's peak torque, which would tear the spider but leave the jaws engaged. Break three pins on the bench; if they hold more than 15 Nm, turn the pins down to 2.9 mm. |
| Strut and hull bushes run inside the maker's dry speed limit (they run wet) (PEP) | 2.001 m/s | <= 0.8 m/s | -60 % | **FAIL.** The limit is for dry running and the bushes run wet. Never spin the shaft dry for more than a few seconds. A 30 minute spin test in water measures wear; if it is too high, change to a water-lubricated rubber bearing. |
| No thrust-limiting cavitation at the design speed (PEP) | 1.476  | >= 1.5 | -2 % | **FAIL.** 2 % under a target that itself keeps 50 % in hand, at the 10 m/s design speed. At the 9.5 m/s race speed the thrust is lower and the target is met. Listen for it and look at the blades after 1 h of running. |
| No sheet cavitation on the inner 80 % of the blade with the shaft at 10 deg (PEP) | 1.114 suction / cavitation number | <= 1.0 | -11 % | **FAIL.** Thrust is not limited, so the risk is pitting and noise. The ratio already includes t_scale 1.0; the blades are inspected after 1 h of running. |
| Motor winding stays cool enough in the two-mile race at the design speed, highest published winding resistance (PEP) | 110.6 C | <= 100 | -15 % | **FAIL.** Measure the motor's winding resistance on arrival. Accept it for 10 m/s only at 39 mohm line to line or less; above that race at 9 m/s, or let the 85 C temperature derate slow the boat. |
| Holds position and any heading in 8 m/s wind with gusts (RoboBoat) | 0.7142 fraction of max | <= 0.7 | -2 % | **FAIL.** Accepted: 2 % over the target, and 29 % of the thrust is still in reserve in 8 m/s wind with gusts. The station-keeping test measures it. |
| Holds any heading in 8 m/s with any one thruster failed (RoboBoat) | 1.453 fraction of max | <= 1.0 | -31 % | **FAIL.** Accepted: with three thrusters the boat can hold its bow to the wind with 26 % of the thrust, but not every heading. After a thruster failure it must turn its bow to the wind; confirm that in the software and in the test with one thruster unplugged. |
| Two miles at 10 m/s with 20 % more drag, 10 % capacity loss and 1.5 x battery resistance, share of usable energy left (PEP) | -0.1583 of usable energy | >= 0 | -16 % | **FAIL.** This stacks 20 % more drag, 10 % less capacity and 1.5 x battery resistance. Even at 9 m/s this case ends 2 % past the 80 % discharge limit. Race at 9.5 m/s only after a full-distance run shows at least 15 % left; otherwise go slower by the table in the battery section. |
| 30-minute run on the worst mission, share of usable energy left (rb_4s20) (RoboBoat) | 0.1669 of usable energy | >= 0.20 | -17 % | **FAIL.** Accepted: the boat still finishes a 30 minute run with charge left. Swap packs between runs; the endurance log decides whether the software power cap has to come down. |
| Share of random builds that finish two miles at 10 m/s inside the temperature, voltage and 90 % discharge limits (PEP) | 0.908 of builds | >= 0.95 | -4 % | **FAIL.** Fails at 10 m/s, and not by sampling error: 91 % of random builds finish (88 to 93 %). The share is 96 % at 9.5 m/s and 98 % at 9 m/s, so the race speed is 9.5 m/s until the motor resistance and the energy of a full-distance run have been measured. |
| Turns inside 17 m at 6.0 m/s with 75 % rudder (race in design.yaml) (PEP) | 16.26 m | <= 17 | 4 % | pass |
| Coupling rated torque covers the torque limit (PEP) | 7.5 Nm | >= 6.9 Nm | 9 % | pass |
| Brass shear pin holds twice the motor torque limit (PEP) | 13.8 Nm | >= 13.8 Nm | 0 % | pass |
| Shaft survives the torque limit with a 1.5 shock factor (PEP) | 2.217  | >= 2.0 | 11 % | pass |
| 12 mm rudder stock of 620 MPa yield holds full lift at 12 m/s (PEP) | 1.554  | >= 1.5 | 4 % | pass |
| Propeller stays immersed at speed and in an 8 deg roll (PEP) | 0.9785  | >= 0.95 | 3 % | pass |
| Bus voltage in regeneration on a full pack (PEP) | 50.4 V | <= 55.5 V | 10 % | pass |
| Two miles at 10 m/s inside 80 % depth, share of usable energy left (PEP) | 0.168 of usable energy | >= 0.15 | 12 % | pass |
| Lowest battery voltage in the race stays above the cut-off, cold and aged pack (PEP) | 42.26 V | >= 38.4 | 10 % | pass |
| Battery voltage at the software power limit stays high enough, aged pack at 30 % charge (RoboBoat) | 14.71 V | >= 12.8 | 15 % | pass |
| Share of random builds that reach 10 m/s at 60 % charge (PEP) | 0.992 of builds | >= 0.90 | 10 % | pass |

## Propeller

The propeller drawn before this study (133 mm x 1.25) needs 2,400 W, within 0.7 % of the selected one. The ABS propeller in the first parts list needs 2,811 W and clears the hull by 7 % of its diameter. In the lattice code three blades are best; the polynomials favour two, so two blades are not recommended without a test. Shape search: 90 evaluations, efficiency 0.738 to 0.746, worst suction over cavitation number 1.83 to 1.09.

![Propeller](figs/propeller.png)

Thickness: 18 % more than design.yaml (t_scale 1.0) lowers the worst suction ratio from 1.11 to 1.08 and the cruise stress by 28 %, for 0.6 points of efficiency. Plastic blades fail: glass-filled PA12 reaches 27 MPa against 6 allowed.

| How it is made | Thinnest blade that passes, of the CAD first cut | Used | Mass | Battery power |
|---|---:|---:|---:|---:|
| 6061-T6, 3-axis CNC in two set-ups | x0.79 | x0.85 | 79 g | 2,391 W |
| 6061 metal print | x0.84 | x0.85 | 80 g | 2,421 W |
| 316L metal print | x0.62 | x0.85 | 232 g | 2,420 W |
| A356-T6 investment or lost-PLA cast | x1.00 | x1.00 | 89 g | 2,458 W |
| A356 as cast in a student foundry | x1.27 | x1.27 | 100 g | 2,496 W |
| 7-1/4 in outboard propeller, 5.5 in pitch, cut to 133 mm, faired 50 mm hub | - | - | - | 2,897 W |

A 50 mm outboard hub costs 12 N faired and 46 N bare; the 24 mm hub with a cone costs 1.8 N.

## Running gear

Appendage drag at 10 m/s fell from 37.7 N before iteration 5 to 25.4 N for the gear now in design.yaml; the hub and the strut base plate were the largest items. The best strut and shaft in the search save 1.7 N more, so no change is proposed. The 55 x 160 mm rudder turns in 16.3 m at 6.0 m/s with 75 % rudder and 10.7 m with full rudder.

![Running gear](figs/running_gear.png)


## Shaft line

This is the adopted design: 3/8 in 17-4PH shaft, one bush at the aft end of the strut barrel, 92A jaw coupling, two sealed R6 bearings, 5/8 in hull tube, 3 mm brass pin.

### Allowed speed

- **10 m/s is cleared** with up to 0.1 mm run-out at the propeller. The nearest bending mode is 28 % away from shaft or blade rate, the propeller moves 0.01 mm and the shaft sees 8 MPa (15 MPa with a notch factor of 2, against 100 allowed).
- **The limit is 4,380 rpm, about 11.0 m/s.** Set it in the controller.
- **12 m/s is not cleared.** At 4,736 rpm blade rate comes within 8 % of the second bending mode, against a goal of 20 %. The structure study, which adds the steady loads, finds a fatigue factor of 1.28 there against 2. The shaft would still be below its first critical speed, which is 1.5 times the shaft speed at 12 m/s.
- **Turns** sit near the first bending mode: 9 % away at 6 m/s. Held exactly there, the shaft sees 10 MPa and the propeller moves 0.10 mm. Accepted, subject to the spin test. With the steady loads the structure study finds a fatigue factor of 1.99 against 2.

These figures assume a blade-rate side force of 10 % of thrust and 3 % damping. Neither is measured.

### Dimensions for the drawings

Distances are along the shaft from the blade disc centre, forward positive. Sheet numbers are in `pep/drawings`.

| Item | Dimension |
|---|---|
| Shaft (M-05) | 9.525 mm (3/8 in) 17-4PH, 777 mm long, from -34 to 743 mm if each coupling hub takes 11 mm; measure the coupling first |
| Shaft lands at bushes, bearings and seal | 9.50 to 9.52 mm, 0.4 to 0.8 um Ra |
| Shaft straightness | bow at most 0.65 mm over 36 in; run-out at the propeller at most 0.1 mm |
| Shaft aft end | 3/8-24 UNF right-hand, 16 mm long; 2.2 mm cross hole 5 mm from the end |
| Tail cone (M-06) | 6061, 24 mm outside, 28 mm long, 3/8-24 thread 16 mm deep, 2.2 mm cross hole; hand tight, then a new 2 mm stainless split pin |
| Propeller hub (M-06) | 24 mm outside, 32 mm long, from -19.8 to 12.2 mm; bore 9.525 H7 |
| Pin slot in the forward hub face | closed at both ends, 3.1 mm wide, 20 mm long, 4.0 mm deep, centred, midway between two blade roots |
| Shaft cross hole for the pin | 3.1 mm, axis at 9.7 mm, edges stoned |
| Shear pin | C360 brass, 3.00 x 19 mm |
| Loose sleeve between hub and strut bush | acetal, 9.6 mm bore, 14 mm outside, 5.0 mm long; about 3 mm end play |
| Strut barrel (M-02) | 25.4 mm outside, 41 mm long, from 22 to 62 mm; bore 12.70 H7 |
| Strut bush | **one** igus RFI-0608-12 (9.525 x 12.70 x 19.05 mm), at the aft end, flange aft, two 1.5 mm grooves along the bore; centre at 31.0 mm. Rest of the barrel stays empty |
| Hull tube (M-03) | 304, 15.875 x 1.65 mm, 150 mm long, from 440 to 590 mm; ends reamed 12.70 mm, 25 mm deep |
| Hull tube bushes | **two** RFI-0608-12, one flush in each end, centres at 450 and 580 mm; cut the flange off the forward one |
| Seal housing (M-03) | 26 mm outside, 22 mm long, 10 mm over the tube; seal TC 9.5 x 20 x 7 mm in a 20.00 H8 bore 7.5 mm deep, lip aft |
| Thrust block (M-03) | 6061, 44 x 36 x 22 mm, aft face at 664 mm; both bearings side by side in one 22.225 H7 bore, 14.3 mm deep from aft; 20 mm step bore; 2 mm cover; four M5 through cover, block and web |
| Collars | 3/8 in set-screw, one against each inner ring, on 0.5 mm flats; 0.1 to 0.2 mm end play |
| Coupling | 30 mm outside, 35 mm long, 12.00 and 9.525 mm bores, 92A spider, 1 mm axial gap |
| Rudder blade (M-08) | from 3/4 in bar, 60 x 170 mm; 12 mm stock |

**Three things in the drawings issued on 23 December do not match this design:**

1. M-01 and M-02 show two bushes in the strut barrel. That puts a bending mode at 191 Hz, and blade rate at 10 m/s is 201 Hz. Leave the forward one out.
2. M-01 and M-03 show one bush in the hull tube. That still clears 10 m/s by 23 %, but up to the rpm limit the gap falls to 12 %. Fit the second one.
3. The 5 mm sleeve is missing. When the pin breaks, thrust pushes the propeller forward, and the blade roots are only 2.6 mm from the barrel.

### Coupling: which stiffness is right

The structure study is right that the first coupling, taken as 600 N m/rad, is too stiff: it puts the torsional mode on blade rate in the turns. It then tested one softer value, 90, which works, and wrote "90 or softer". That limit is too strict at the top and has no lower end. Softer than 20 N m/rad puts the mode on shaft rate at 10 m/s. Values up to 390 still clear cruise and a 6 m/s turn. **Use 20 to 390 N m/rad.**

The two models agree. With the structure study's own inputs this chain gives 115 and 86 Hz where that study has 114 and 85. Its later run of this exact set clears cruise by 47 % and turns by 26 %. What still differs is the turning speed: the bought coupling clears blade rate by 26 % at 6 m/s but only 19 % at 5 m/s. A full 20 % there needs at most 175 N m/rad. This is accepted: even on the resonance the torque peaks at about 5.9 Nm, below the coupling's 7.5 Nm rating and the pin's 13.8 Nm.

| Coupling | N m/rad at 10 m/s and in turns | Mode | Gap at 10 m/s | Gap at 6 m/s |
|---|---:|---:|---:|---:|
| D30-L35 jaw coupling with 92A spider | 280, 201 | 104 Hz | 48 % | 26 % |
| size 3 EPDM sleeve (Lovejoy S-Flex, TB Woods 3J) | 34, 34 | 64 Hz | 4 % | 53 % |
| size 4 EPDM sleeve | 67, 67 | 79 Hz | 19 % | 41 % |
| structure track limit, 90 N m/rad | 90, 90 | 86 Hz | 28 % | 37 % |
| L075 jaw, NBR spider, estimate | 600, 600 | 111 Hz | 44 % | 17 % |

The D30-L35 stiffness is taken from the KTR ROTEX 14 table for a 92A spider of the same 30 mm size, not from its seller. VXB does not state the spider hardness, so check it with a durometer. An 80A spider is rated only 4 Nm, and a 98A spider is too stiff.

### Parts and prices

| Part | Quantity | Unit price | Price seen | Link |
|---|---|---:|---|---|
| 17-4PH stainless round rod, 3/8 x 36 in | 1 | $19.29 | search listing | [Zoro](https://zoro.com/zoro-select-ss-round-bar-17-4-36-in-overall-l-7263360/i/G205715416) |
| 6061-T6511 round bar, 5-1/4 in, 1-9/16 in slice, charged as 2 in, so order 2 in (propeller blank) | 1 | $43.73 | live | [Speedy Metals](https://www.speedymetals.com/p-2479-5-14-rd-6061-t6511-aluminum-extruded.aspx) |
| Jaw coupling D30-L35, 12 mm to 3/8 in, with spider (ask for 92A) | 1 | $39.99 | live | [VXB](https://vxb.com/products/12mm-to-38-inch-coupler-jaw-type-flexible-coupling) |
| SR6-2RS stainless sealed bearing, 3/8 x 7/8 x 9/32 in | 2 | $4.75 | live | [Nextpoint Bearing](https://nextpointbearing.com/products/sr62rs_stainless_steel_sealed_radial_ball_bearing_3_8in_x_7_8in_x_9_32in) |
| Set-screw shaft collar, 3/8 in, Climax C-037 | 2 | $2.69 | search listing | [Zoro](https://zoro.com/climax-metal-products-c-037-set-screw-collar-c-037/i/G2668480) |
| 6061-T6511 flat bar, 1 x 3 x 3 in (thrust block and seal carrier) | 1 | $9.81 | live | [Speedy Metals](https://www.speedymetals.com/p-2343-1-x-3-6061-t6511-aluminum-extruded.aspx) |
| Oil seal TC 9.5 x 20 x 7 mm, double lip, NBR | 1 | $14.99 | live | [VXB](https://vxb.com/products/oil-seal-tc-95x20x7mm) |
| igus RFI-0608-12 flanged polymer bush, 3/8 in bore x 3/4 in, 5-PACK | 1 | $9.55 | search listing (7.65 on another Zoro page) | [Zoro](https://zoro.com/igus-flanged-bearing-38-idx34-in-l-pk5-rfi-0608-12/i/G0719074) |
| 304 tube 5/8 in OD x 0.065 in wall, 6 in (hull shaft tube, cut to 150 mm, ends reamed to 1/2 in) | 1 | $4.44 | live | [Speedy Metals](https://www.speedymetals.com/pc-4473-8276-58-od-x-0065-wall-tube-304-stainless-steel-annealed.aspx) |
| 304 tube 1 in OD x 1/4 in wall, 2 in (strut barrel, bore takes the 1/2 in bush) | 1 | $5.56 | live | [Speedy Metals](https://www.speedymetals.com/p-4496-1-od-x-250-wall-tube-304-stainless-steel-annealed.aspx) |
| 316 flat bar 1/4 x 1-1/2 x 13 in (two strut legs and two pads, replaces the b2_strut_stock estimate) | 1 | $19.54 | live | [Speedy Metals](https://www.speedymetals.com/p-2546-14-x-1-12-316-stainless-steel-annealed-pickled.aspx) |
| 3 mm brass rod x 300 mm, 3-PACK, K&S 9865 (shear pins) | 1 | $6.04 | search listing (shown without a decimal point) | [hobby shop](https://www.modeltrainstuff.com/K-S-Engineering-9865-Round-Brass-Rods-3mm) |
| 6061-T6511 flat bar, 3/4 x 3 x 7 in (rudder blade with stock boss, drawing M-08 needs 60 x 170 mm; 12 in would be 29.44) | 1 | $17.17 | live | [Speedy Metals](https://www.speedymetals.com/pc-2306-8351-34-x-3-6061-t6511-aluminum-extruded.aspx) |
| 17-4PH round bar, 1/2 x 12 in, condition A, needs ageing (rudder stock) | 1 | $18.34 | live | [Speedy Metals](https://www.speedymetals.com/p-115-12-rd-17-4-precipitation-hardening-type-630-stainless-steel.aspx) |
| 6061-T6511 flat bar, 2 x 4 x 5 in (rudder bracket, drawing M-09, 110 mm long) | 1 | $43.57 | live | [Speedy Metals](https://www.speedymetals.com/pc-2366-8351-2-x-4-6061-t6511-aluminum-extruded.aspx) |
| 6061-T6511 flat bar, 1/4 x 4-1/2 x 9 in (motor plate, controller plate, rudder backing plate) | plates, unless b2_cooling is meant to cover them | $11.00 | live | [Speedy Metals](https://www.speedymetals.com/pc-2252-8351-14-x-4-12-6061-t6511-aluminum-extruded.aspx) |
| 17-4PH round bar, 3/8 x 36 in, condition A, needs ageing (second source for b2_shaft_174ph_38) | second source for the shaft | $27.65 | live | [Speedy Metals](https://www.speedymetals.com/p-113-38-rd-17-4-precipitation-hardening-type-630-stainless-steel.aspx) |
| 17-4PH ground shaft, 3/8 x 36 in, +0/-0.0002 in, 40-47 HRC, Ondrives GP3750-360 (fallback if the bar is not straight) | only if the bar fails inspection | $78.45 | search listing | [Zoro](https://zoro.com/ondrivesus-keyless-rotary-shaft-36-in-l-17-4ph-ss-gp3750-360/i/G908398015) |

| Line it replaces in `bom/select.yaml` | New lines | State |
|---|---|---|
| b2_prop_blank_6061 | sl_prop_blank_round | done |
| b2_coupling_l075 | sl_coupling_d30 | done |
| b2_bearing_7200 | sl_bearing_sr6, sl_collar_38, sl_bearing_block | done |
| b2_seal_10x20x7 | sl_seal_95x20x7 | done |
| b2_sterntube | sl_hull_tube, sl_bush_rfi0608 | done |
| b2_strut_stock | sl_strut_flat, sl_strut_barrel | done |
| rudder_plate | sl_rudder_bar | done |
| b2_rudder_stock_174 | sl_rudder_stock | done |

| Budget Warrior craft value (limit $1,500, shipping not counted) | |
|---|---:|
| Current `bom/select.yaml` | $2,271 |
| Adopted set: plus the rudder stock at its real length and price, and the bracket bar that no line covers | $2,271 |
| Chrome R6 bearings (-$3.94) and SKF 3621 seal (-$8.60); seal carrier bore becomes 14.29 mm | $2,259 |
| Also the Altran AREVS150-B contactor (-$19.54), out of stock until about 28 December | $2,239 |

**Parts in stock today do not meet the cap.** The cheapest acceptable selection is the last row, and it is still over by $739. Any further saving has to come from outside the shaft line, or from a rudder bracket bolted up from 3/8 x 3 in bar (13 in, $15.89) instead of milled from the 2 x 4 in bar; that would need a new drawing and strength check.

### Notes

**Shaft bar.** The $19.29 bar is not ground. The vendor page could not be opened, and the search result gives no condition, tolerance or run-out. Usual cold-finished limits are +/-0.0015 in on diameter and 1/16 in bow in 5 ft, so a 36 in bar can be bowed more than this design allows: check it on a flat plate and straighten or exchange it. A bar at the top of its tolerance does not enter the bearings, hence the polished lands. Bar in condition A must be aged first (H1025: 552 C for 4 h, air cool); Speedy Metals says not to use it unaged. Check for 35 HRC or more. No ground 10 mm rod under $40 was found.

**Strut.** Leave it at 42 mm. At 36 mm the barrel would start 14 mm from the blade disc, but the blade roots reach 17 mm forward and would hit it. A second bush in the barrel clamps the span and puts a mode on blade rate.

**Bushes.** The surface speed is 2.0 m/s and the maker's dry limit is 0.8 m/s, so they depend on water for cooling.

| Shaft and bush | Overhang | First two modes | Gap at 10 m/s | Gap from 80 to 115 % of design rpm | Same up to the rpm limit | Gap at 6 m/s |
|---|---:|---:|---:|---:|---:|---:|
| 10 mm shaft, bush at mid-barrel (drawn) | 42 mm | 116, 254 Hz | 20 % | 5 % | 10 % | 10 % |
| 3/8 in shaft, bush at mid-barrel | 42 mm | 117, 254 Hz | 21 % | 5 % | 10 % | 9 % |
| 3/8 in shaft, one bush at the aft end of the barrel | 31 mm | 118, 272 Hz | 28 % | 11 % | 17 % | 9 % |
| same, but only the aft bush in the hull tube | 31 mm | 112, 261 Hz | 23 % | 7 % | 12 % | 15 % |
| 3/8 in shaft, a bush at each end of the barrel | 31 mm | 191, 306 Hz | 4 % | 0 % | 0 % | 40 % |
| 10 mm shaft, 316L print | 42 mm | 101, 224 Hz | 10 % | 0 % | 0 % | 22 % |

**Thrust path.** Shaft, aft collar, inner ring, balls, outer ring, step in the block, plywood thrust web, hull. One bearing carries 260 N for 3,550 h; that load is 19 % of its static rating. The coupling carries no thrust.

**Shear pin.** It breaks at 13.8 to 15.8 Nm, twice the 6.9 Nm running limit. The top of that range is above the coupling's 15 Nm peak rating, so break three pins on the bench first; if they hold more than 15 Nm, turn them down to 2.9 mm. The hub thrust also bears on it. After it breaks, the hub spins on the shaft between the sleeve and the tail cone.

## Battery, RoboBoat and spread

![Battery](figs/battery.png)
![Thrusters](figs/roboboat_thrusters.png)
![Monte Carlo](figs/montecarlo.png)

Of 500 random builds 99 % reach 10 m/s and 91 % finish inside every absolute limit; 76 % also keep the 20 K winding margin. At 9.5 and 9 m/s 96 and 98 % finish.

## Verification: failures, and the cases at the boat's own loading

| Case | Computed | Reference | Error | Allowed | Effect on the design |
|---|---:|---:|---:|---:|---|
| XFOIL route, NACA 0012, Re 3e6, tripped: lift slope per degree | 0.1137 | 0.107 | 6.27 % | 6 % | **Miss.** Used only for the pressure on the blade sections. It moves the section suction by a few percent; that check already fails, so no decision changes. Thrust and power do not use it. |
| DTMB 4119 KQ at J=0.9 | 0.02701 | 0.0239 | 13.01 % | 10 % | **Miss.** The lattice code overstates torque here, so the real motor may draw less power than stated. At the boat's own loading it is within 1.5 % of the B-series on rpm and 0.3 % on efficiency. |
| B3-55 P/D 1.25 efficiency at J/P=0.6 | 0.6343 | 0.5952 | 6.56 % | 5 % | **Miss.** This is hump loading, not cruise. Launch and hump figures use the B-series polynomials instead. |
| B3-50 P/D 1.0 KT at J/P=0.8 | 0.1371 | 0.123 | 11.44 % | 10 % | **Miss.** Thrust and torque are both 11 % high, so efficiency holds. The real propeller may need a few percent more rpm; the controller has 21 % of voltage in hand. |
| B3-50 P/D 1.0 KQ at J/P=0.8 | 0.0245 | 0.02207 | 11.03 % | 10 % | **Miss.** Thrust and torque are both 11 % high, so efficiency holds. The real propeller may need a few percent more rpm; the controller has 21 % of voltage in hand. |
| drawn propeller at 10 m/s, rpm for the needed thrust | 0.9852 | 1.0 | -1.48 % | 4 % | ok |
| drawn propeller at 10 m/s, open-water efficiency | 0.7451 | 0.7473 | -0.29 % | 5 % | ok |
| chosen propeller at 10 m/s, rpm for the needed thrust | 0.9852 | 1.0 | -1.48 % | 4 % | ok |
| chosen propeller at 10 m/s, open-water efficiency | 0.7451 | 0.7473 | -0.29 % | 5 % | ok |
| chosen propeller at 5 m/s, rpm for the needed thrust | 0.9966 | 1.0 | -0.34 % | 4 % | ok |
| chosen propeller at 5 m/s, open-water efficiency | 0.7029 | 0.684 | 2.77 % | 5 % | ok |
| 63100-140 motor plus controller loss at 1.51 Nm, 6078 rpm, R nom 34 mohm | 95.75 | 118.0 | -18.86 % | 15 % | **Miss.** This motor was not chosen. The miss shows that losses taken from a data sheet can be 20 to 45 % off, which is why the chosen motor's resistance is measured before the race speed is set. |
| 7070-110 motor plus controller loss at 1.18 Nm, 4755 rpm, R nom 54 mohm | 69.72 | 54.68 | 27.5 % | 15 % | **Miss.** This motor was not chosen. The miss shows that losses taken from a data sheet can be 20 to 45 % off, which is why the chosen motor's resistance is measured before the race speed is set. |
| 7070-110 motor plus controller loss at 1.18 Nm, 4755 rpm, R hi 109 mohm | 79.56 | 54.68 | 45.49 % | 15 % | **Miss.** This motor was not chosen. The miss shows that losses taken from a data sheet can be 20 to 45 % off, which is why the chosen motor's resistance is measured before the race speed is set. |
| 2-blade optimum (D 132, P/D 1.10, EAR 0.45), open-water efficiency by lattice | 0.7288 | 0.7692 | -5.25 % | 5 % | **Miss.** Two blades were not chosen, partly because the two methods disagree on them. No effect on the three-blade design. |
| 7070 continuous power in 25 C room air at 80 K winding rise | 1478.0 | 2200.0 | -32.8 % | 25 % | **Miss.** The thermal model allows less power than this maker claims, so it errs on the hot side. No design number is relaxed because of it. |

![Verification](figs/verification.png)

## Recommendations

- Motor Flipsky 80100 130KV sensored outrunner ($229), controller Flipsky 75100 Pro V2.0 ($98), Zeee 6S 8000 mAh 120C XT60, 2-PACK ($170), direct drive.
- Propeller 130 mm x P/D 1.3 x EAR 0.55, 3 blades, camber 0.021, pitch factor 1.09 at the root and 0.974 at the tip, 24 mm hub with tail cone, t_scale 1.0 instead of 0.85. Milled from 6061 on a 3-axis mill in two set-ups, about 79 g. No 316L print: its mass moves the shaft mode to within 10 % of the shaft or blade rate. No plastic.
- Rudder stock of at least 620 MPa yield (17-4PH); 304 fails. software/pep/mission.py still asks for 15 m at 6.0 m/s, where 75 % rudder gives 16.3 m: use the 17 m at 6.0 m/s of design.yaml.
- Shaft line as listed in the section below; controller speed limit 4,380 rpm (30,700 electrical rpm).
- Race at 9.5 m/s until the motor resistance is measured: 96 % of simulated builds finish, against 91 % at 10 m/s. With an old or cold pack use 9 m/s.
- Water-cooled plate under motor mount and controller (5 mm copper tube, scoop, transom outlet) and an 80 mm fan. Motor temperature derate from 85 C, cut at 100 C.
- Controller limits: 85 A DC-equivalent motor (98 A phase), 80 A battery, no regeneration, 1.5 s throttle ramp, 3 s stall cut-off.
- Accept the motor only if controller detection reads at most 18 mohm per phase (35 line to line); above that cruise at 9 m/s (limit 23).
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
- https://turbmodels.larc.nasa.gov/naca0012_val.html
- T200 measurements: https://cad.bluerobotics.com/T200-Public-Performance-Data-10-20V-September-2019.xlsx
- U5 vendor table: https://www.underwaterthruster.com/products/u5-12v-24v-7kg-underwater-thruster
- Coupling stiffness: https://www.ktr.com/fileadmin/ktr/media/Tools_Downloads/kataloge/01_flexible_jaw_bin_bush_ROTEX.pdf (ROTEX 14) and https://www.lovejoy-inc.com/wp-content/uploads/2026/02/11184-S-Flex-Brochure-4-pg-Rev-C-2-2026.pdf
- Bar tolerances: https://www.onlinemetals.com/en/stainless-steel-tolerances
- Resistance sources per motor: `data/motors.yaml`. Prices: `bom/sources/propulsion.yaml` and `bom/sources/shaftline.yaml`.
