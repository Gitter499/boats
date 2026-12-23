# Tolerance study

1200 PEP and 600 RoboBoat builds with random errors in weight, balance, alignment, roughness and thrust. Spreads are judgement.

| Result | Boat | Claim | Share of builds | Needed |
|---|---|---|---:|---:|
| pass | pep | Rides below the published porpoising limit at 10 m/s, straight from the shop, not balanced | 100 % | 0.90 |
| pass | pep | Same after weighing and moving the payload until the centre of gravity is within 5 mm | 100 % | 0.90 |
| pass | pep | Rides 0.25 deg below the limit once the crew sets the tabs (0 to 4 deg), including 0.3 deg uncertainty in the limit itself | 98 % | 0.90 |
| pass | pep | Drag at 10 m/s stays under the 156 N the motor was sized with (136 N + 15 %) | 99 % | 0.90 |
| pass | pep | Static trim at rest between 0 and 3 deg bow up | 100 % | 0.90 |
| pass | pep | Static metacentric height above 0.16 m (minimum from the turning study) | 100 % | 0.90 |
| pass | roboboat | Trim within 1.5 deg of level | 100 % | 0.90 |
| pass | roboboat | Heel within 1 deg of level | 100 % | 0.90 |
| pass | roboboat | Holds station beam-on in 8 m/s of wind with 1.3 times the thrust needed | 100 % | 0.90 |
| pass | roboboat | Holds station beam-on in 10 m/s of wind with 1.3 times the thrust needed | 97 % | 0.90 |
| pass | roboboat | Still holds beam-on in 6 m/s with one thruster dead | 100 % | 0.90 |

![](figs/tolerance.png)

| Quantity | 5 % | median | 95 % |
|---|---:|---:|---:|
| pep_margin_built | 0.27 | 0.33 | 0.40 |
| pep_margin_tuned | 0.26 | 0.37 | 0.86 |
| pep_tab_deg | 0.00 | -0.00 | 4.00 |
| pep_drag | 134.37 | 140.33 | 150.51 |
| pep_trim | 0.78 | 1.08 | 1.37 |
| pep_gm | 0.17 | 0.19 | 0.21 |
| pep_heel | -4.02 | -2.07 | 0.07 |
| rb_trim | -0.67 | -0.38 | -0.07 |
| rb_heel | -0.33 | 0.03 | 0.41 |
| rb_draft | 0.07 | 0.07 | 0.08 |
| rb_forward_n | 84.29 | 89.59 | 95.15 |
| rb_hold8 | 2.09 | 2.58 | 3.35 |
| rb_hold10 | 1.34 | 1.65 | 2.14 |
| rb_hold6_three | 1.84 | 2.32 | 2.99 |
