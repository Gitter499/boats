# CFD validation: calm-water resistance and attitude

Built by `run.py --collect` from 71 runs; 19 of the 85 planned runs are missing, 2 finished runs are not usable.

## Verification against published tank data

| Case | Computed | Published | Error | Within the limit |
|---|---|---|---|---|
| Wigley hull Fn 0.316, total resistance coefficient, fixed attitude | 0.004506 | 0.00522 | -13.7 % | no |
| Fridsma planing hull, V/sqrt(L) = 6, resistance / weight, held at the measured trim and rise | 0.1974 | 0.212 | -6.9 % | yes |
| Fridsma planing hull, V/sqrt(L) = 6, lift / weight, held at the measured trim and rise | 1.04 | 1 | +4.0 % | yes |
| Fridsma planing hull, V/sqrt(L) = 6, centre of pressure from the transom [m], must sit at the CG | 0.3724 | 0.3943 | -5.6 % | yes |
| Fridsma planing hull, V/sqrt(L) = 4, resistance / weight, held at the measured trim and rise | 0.1569 | 0.156 | +0.6 % | yes |
| Fridsma planing hull, V/sqrt(L) = 4, lift / weight, held at the measured trim and rise | 0.945 | 1 | -5.5 % | yes |
| Fridsma planing hull, V/sqrt(L) = 4, centre of pressure from the transom [m], must sit at the CG | 0.3726 | 0.3943 | -5.5 % | yes |
| Fridsma planing hull, V/sqrt(L) = 6, free attitude, trim [deg] | 4.06 | 4.38 | -7.3 % | yes |
| Fridsma planing hull, V/sqrt(L) = 6, free attitude, rise of the CG / length | 0.02819 | 0.03 | -6.0 % | yes |
| Fridsma planing hull, V/sqrt(L) = 6, free attitude, resistance / weight | 0.1984 | 0.212 | -6.4 % | yes |
| Fridsma planing hull, V/sqrt(L) = 4, free attitude, trim [deg] | 5.534 | 5.8 | -4.6 % | yes |
| Fridsma planing hull, V/sqrt(L) = 4, free attitude, rise of the CG / length | 0.01765 | 0.0215 | -17.9 % | no |
| Fridsma planing hull, V/sqrt(L) = 4, free attitude, resistance / weight | 0.1635 | 0.156 | +4.8 % | yes |
| Full-width against half-width Fridsma case, drag [N] | 14.21 | 14.06 | +1.1 % | yes |
| Full-width against half-width Fridsma case, lift [N] | 74.36 | 74.08 | +0.4 % | yes |
| Full-width Fridsma case without heel, roll moment / (weight x beam) | -0.0002342 | 0 | -0.0002 | yes |
| Heeled prism 15 deg, lift coefficient at the measured draft | 0.1277 | 0.125 | +2.2 % | yes |
| Heeled prism 15 deg, side force coefficient (allowed difference 0.0035) | -0.01124 | -0.0129 | +0.0017 | yes |
| Heeled prism 15 deg, yaw moment at the transom coefficient (allowed difference 0.0138) | -0.0459 | -0.0586 | +0.0127 | yes |
| Heeled prism 15 deg, roll moment about the keel coefficient (allowed difference 0.0059) | -0.009871 | -0.0139 | +0.0040 | yes |

## Effect of the relaxed solver limits: fridsma_slr6

The working limits (Courant 15, looser pressure solve) differ from the tutorial the setup is based on (Courant 5). Same case, both ways:

| Quantity | Courant 15 | Courant 5 | Change |
|---|---|---|---|
| drag | 14.06 | 14.28 | -1.5 % |
| lift | 74.08 | 74.08 | +0.0 % |
| centre of pressure | 0.3724 | 0.3721 | +0.1 % |

Accepted at 3 %: yes.

## Effect of the relaxed solver limits: wigley_fn0316

The working limits (Courant 15, looser pressure solve) differ from the tutorial the setup is based on (Courant 5). Same case, both ways:

| Quantity | Courant 15 | Courant 5 | Change |
|---|---|---|---|
| drag | 20.99 | 20.87 | +0.6 % |
| lift | 1642 | 1648 | -0.4 % |
| centre of pressure | 1.997 | 1.996 | +0.0 % |

Accepted at 3 %: yes.

## Race boat

Bare hull at the attitude where lift, weight, thrust and moments balance.

| Speed m/s | Trim deg | CFD hull drag N | Savitsky hull drag N | Savitsky trim deg | CFD + appendages + air N | Design table N | Confirmed by a run there |
|---|---|---|---|---|---|---|---|
| 3.0 | 4.27 | 47.8 | 47.5 | 5.04 | 49.1 | 74 | yes |
| 4.0 | 4.65 | 56.5 | 59.5 | 6.01 | 58.8 | 94 | yes |
| 5.0 | 4.96 | 60.1 | 65.2 | 6.02 | 63.8 | 94 | yes |
| 6.0 | 4.84 | 64.4 | 67.7 | 5.42 | 69.7 | 94 | yes |
| 10.0 | 2.98 | 94.4 | 90.6 | 3.15 | 109.1 | 142 | yes |

![Race boat drag](figs/pep_drag.png)

## RoboBoat

| Speed m/s | Catamaran N | Thin-ship estimate N | Interference factor | Stern lifted clear N | Change | Trim deg |
|---|---|---|---|---|---|---|
| 1.5 | 4.67 | 5.92 | - | - | - | -0.09 |
| 2.0 | 9.90 | 12.27 | 1.097 | 11.04 | +11.6 % | 1.13 |
| 2.5 | 13.69 | 16.58 | - | - | - | 1.49 |

![RoboBoat drag](figs/robo_drag.png)

## Race boat heeled at speed

Full-width runs held at the upright running trim and height of the centre of gravity. Moments about the centre of gravity in body axes. Stiffness is minus roll moment over heel, bare hull. The static part is the buoyant pressure (- rho g z) on the wetted skin, the dynamic part the rest of the pressure; friction is in the total only.

| Speed m/s | Heel deg | Yaw deg | Grid | Roll moment N m | Side force N | Yaw moment N m | Lift N | Stiffness N m/rad | static | dynamic | Strip model | Lewandowski | With rudder and strut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0 | 3 | 439,796 | 12.37 | 58.2 | -7.87 | 353 | - | - | - | - | 85.4 | - |
| 10 | 0 | 6 | 440,151 | 22.51 | 117.3 | -5.05 | 358 | - | - | - | - | 85.4 | - |
| 10 | 5 | 0 | 247,836 | -6.34 | -34.6 | -2.64 | 355 | 73.1 | 90.6 | -12.2 | 46.9 | 85.4 | 55.8 |
| 10 | 5 | 0 | 439,477 | -6.51 | -20.6 | 0.23 | 346 | 74.6 | -155.2 | 225.5 | 46.9 | 85.4 | 57.3 |
| 10 | 5 | 0 | 439,578 | -5.65 | -9.9 | -3.76 | 351 | 65.1 | -142.6 | 204.2 | 46.9 | 85.4 | 47.8 |
| 10 | 5 | 0 | 754,147 | -5.25 | -12.6 | -9.14 | 338 | 60.5 | 27.7 | 35.4 | 46.9 | 85.4 | 43.2 |
| 10 | 10 | 3 | 441,604 | -1.45 | 3.0 | -13.73 | 419 | 8.5 | 49.2 | -40.9 | 56.1 | 85.4 | -8.8 |
| 10 | 10 | 0 | 442,111 | -10.36 | -45.0 | -15.55 | 363 | 59.6 | 44.7 | 15.5 | 56.1 | 85.4 | 42.3 |
| 8 | 5 | 0 | 440,243 | -5.08 | -8.1 | -1.33 | 388 | 58.6 | -186.4 | 242.4 | 40.0 | 74.6 | 43.2 |
| 6 | 5 | 0 | 471,317 | -5.49 | -18.9 | 4.92 | 417 | 63.3 | -235.9 | 295.3 | 46.3 | 64.1 | 51.6 |

Grid uncertainty of the roll moment at 10 m/s and 5 deg: 29 % (three grids: -6.34, -5.65, -5.25 N m).

## Grid convergence of drag

| Case | Cells (coarse, medium, fine) | Drag N | Observed order | Uncertainty of the medium grid |
|---|---|---|---|---|
| fridsma_slr6 | 90,538, 195,481, 476,929 | 13.86, 14.06, 14.26 | 0.6 | 11.5 % |
| pep_v10_a0 | 95,600, 220,451, 499,840 | 98.60, 96.18, 97.48 | 2.2 | 3.8 % |

## Every run

| Run | Stop | Courant limit | Cells | Trim | Drag N | Lift N | Drift of drag | Dry patches in the wetted bottom | Wall below transom edge | y+ median |
|---|---|---|---|---|---|---|---|---|---|---|
| cat_v1.5_a0 | endTime | 15 | 320,921 | -0.48 | 4.67 | 216.5 | -1.82 % | 0.0 % | - | 35 |
| cat_v2.5_a0 | wall-limit | 15 | 320,921 | -0.48 | 13.69 | 199.1 | +0.47 % | 0.0 % | - | 56 |
| cat_v2_a0 | endTime | 15 | 320,921 | -0.48 | 9.90 | 188.9 | +0.32 % | 0.0 % | - | 46 |
| catlift_v2_a0 | endTime | 15 | 322,225 | -0.48 | 11.04 | 184.9 | +0.28 % | 0.1 % | - | 46 |
| demi_v2_a0 | endTime | 15 | 229,986 | -0.48 | 4.51 | 99.7 | +0.16 % | 0.0 % | - | 45 |
| fridsma_slr4 | converged | 15 | 213,026 | 5.80 | 11.18 | 67.3 | +0.52 % | 3.0 % | none | 48 |
| fridsma_slr4_a1 | converged | 15 | 218,489 | 5.20 | 10.23 | 61.9 | +0.26 % | 0.6 % | none | 47 |
| fridsma_slr4_a2 | converged | 15 | 207,151 | 5.80 | 10.26 | 60.7 | +0.40 % | 1.2 % | none | 48 |
| fridsma_slr4_eq | converged | 15 | 230,582 | 5.50 | 11.70 | 71.7 | +0.25 % | 0.9 % | none | 47 |
| fridsma_slr6 | converged | 15 | 195,481 | 4.38 | 14.06 | 74.1 | +0.15 % | 4.5 % | none | 69 |
| fridsma_slr6_a1 | converged | 15 | 201,057 | 3.78 | 13.04 | 62.7 | +0.15 % | 0.5 % | none | 69 |
| fridsma_slr6_a2 | converged | 15 | 186,592 | 4.38 | 12.74 | 66.1 | +0.16 % | 0.6 % | none | 69 |
| fridsma_slr6_c | converged | 15 | 90,538 | 4.38 | 13.86 | 74.5 | +0.09 % | 0.3 % | none | 96 |
| fridsma_slr6_co5 | converged | 5 | 195,481 | 4.38 | 14.28 | 74.1 | +0.15 % | 0.3 % | not checked | 69 |
| fridsma_slr6_edge1 | converged | 15 | 211,413 | 4.38 | 14.29 | 75.9 | +0.08 % | 1.4 % | none | 69 |
| fridsma_slr6_eq | converged | 15 | 203,367 | 4.03 | 14.16 | 71.1 | +0.16 % | 2.7 % | none | 69 |
| fridsma_slr6_f | converged | 15 | 476,929 | 4.38 | 14.26 | 74.8 | +0.05 % | 6.1 % | none | 50 |
| fridsma_slr6_full | converged | 15 | 389,182 | 4.38 | 14.21 | 74.4 | +0.15 % | 0.4 % | none | 69 |
| naca_h15 | converged | 15 | 694,027 | 6.00 | 3.51 | 16.1 | -0.14 % | 5.0 % | none | 43 |
| naca_h15_c | converged | 15 | 391,227 | 6.00 | 3.39 | 15.8 | +0.10 % | 0.9 % | none | 53 |
| pep_v10_a0 | endTime | 15 | 220,451 | 2.96 | 96.18 | 354.0 | -0.84 % | 0.9 % | none | 192 |
| pep_v10_a0_c | converged | 15 | 95,600 | 2.96 | 98.60 | 352.4 | +0.15 % | 0.4 % | none | 267 |
| pep_v10_a0_edge1 | converged | 15 | 237,895 | 2.96 | 95.61 | 387.1 | +0.07 % | 0.2 % | none | 191 |
| pep_v10_a0_f | converged | 15 | 499,840 | 2.96 | 97.48 | 401.0 | +0.23 % | 4.2 % | none | 139 |
| pep_v10_a1 | converged | 15 | 211,587 | 3.96 | 109.11 | 550.0 | +0.12 % | 0.7 % | none | 193 |
| pep_v10_a2 | converged | 15 | 228,118 | 2.96 | 108.03 | 430.4 | -0.01 % | 0.5 % | none | 192 |
| pep_v10_c1 | converged | 15 | 274,515 | 3.00 | 94.36 | 436.4 | -0.02 % | 0.2 % | none | 191 |
| pep_v10_eq | converged | 15 | 494,338 | 2.99 | 94.80 | 391.7 | +0.16 % | 4.6 % | none | 139 |
| pep_v10_eq_edge1 | converged | 15 | 225,580 | 3.13 | 92.89 | 404.8 | +0.06 % | 0.3 % | none | 192 |
| pep_v10_strake_v0 | wall-limit | 15 | 302,867 | 3.00 | 91.67 | 393.6 | -0.09 % | 0.1 % | none | 194 |
| pep_v10_strake_v1 | converged | 15 | 273,774 | 3.00 | 91.16 | 394.7 | -0.06 % | 0.2 % | none | 193 |
| pep_v10_tabs0 | converged | 15 | 227,391 | 3.13 | 94.92 | 431.5 | +0.05 % | 0.3 % | none | 192 |
| pep_v10_tabs2 | converged | 15 | 227,687 | 3.13 | 97.79 | 478.5 | +0.04 % | 0.6 % | none | 192 |
| pep_v10_tabs4 | converged | 15 | 227,604 | 3.13 | 101.06 | 524.3 | -0.04 % | 0.5 % | none | 191 |
| pep_v3_a0 | converged | 15 | 278,448 | 4.71 | 52.31 | 430.9 | -0.12 % | 0.4 % | none | 63 |
| pep_v3_a1 | converged | 15 | 285,909 | 5.71 | 60.41 | 452.4 | +0.39 % | 0.3 % | none | 63 |
| pep_v3_a2 | converged | 15 | 276,148 | 4.71 | 57.79 | 467.3 | -0.05 % | 1.2 % | none | 63 |
| pep_v3_eq | converged | 15 | 265,282 | 4.02 | 40.28 | 355.7 | +0.11 % | 0.2 % | none | 63 |
| pep_v4_a0 | converged | 15 | 269,821 | 5.63 | 67.40 | 464.8 | +0.42 % | 0.2 % | none | 81 |
| pep_v4_a1 | converged | 15 | 263,830 | 6.63 | 77.40 | 494.7 | +0.32 % | 0.6 % | none | 83 |
| pep_v4_a2 | converged | 15 | 276,379 | 5.63 | 74.94 | 510.1 | +0.24 % | 0.3 % | none | 82 |
| pep_v4_eq | converged | 15 | 261,044 | 4.20 | 48.03 | 357.7 | +0.44 % | 0.4 % | none | 82 |
| pep_v5_a0 | converged | 15 | 245,050 | 5.64 | 68.97 | 440.8 | +0.56 % | 0.5 % | not checked | 102 |
| pep_v5_a1 | converged | 15 | 239,475 | 6.64 | 80.82 | 494.9 | +0.35 % | 0.9 % | not checked | 102 |
| pep_v5_a2 | endTime | 15 | 256,911 | 5.64 | 76.66 | 487.2 | -0.48 % | 0.5 % | not checked | 101 |
| pep_v5_eq | converged | 15 | 242,279 | 4.92 | 56.22 | 370.8 | +0.38 % | 0.4 % | not checked | 101 |
| pep_v5_eq_edge1 | converged | 15 | 258,985 | 4.92 | 55.80 | 369.6 | +0.44 % | 0.1 % | none | 101 |
| pep_v6_a0 | converged | 15 | 235,597 | 5.07 | 68.91 | 421.7 | +0.38 % | 0.4 % | not checked | 120 |
| pep_v6_a1 | converged | 15 | 232,373 | 6.07 | 82.34 | 497.3 | +0.32 % | 1.2 % | not checked | 121 |
| pep_v6_a2 | converged | 15 | 241,016 | 5.07 | 75.66 | 467.2 | +0.17 % | 0.6 % | not checked | 120 |
| pep_v6_eq | converged | 15 | 227,657 | 4.72 | 60.57 | 368.3 | +0.34 % | 0.8 % | not checked | 120 |
| pep_v6_eq_edge1 | converged | 15 | 245,165 | 4.72 | 60.35 | 370.0 | +0.40 % | 0.3 % | none | 120 |
| roll_v10_h0 | converged | 15 | 439,665 | 2.96 | 97.60 | 343.5 | -0.11 % | 0.2 % | none | 193 |
| roll_v10_h0_y3 | stopped by hand, loads steady | 15 | 439,796 | 2.96 | 105.92 | 353.3 | -0.03 % | 1.8 % | none | 193 |
| roll_v10_h0_y3_strake_v0 | wall-limit | 15 | 465,858 | 2.96 | 99.42 | 353.3 | -2.24 % | 0.5 % | none | 193 |
| roll_v10_h0_y3_strake_v1 | stopped by hand at 1.5 flow-throughs (time limit), not converged | 15 | 458,666 | 2.96 | 98.79 | 364.3 | -39.13 % | 0.1 % | none | 194 |
| roll_v10_h0_y6 | stopped by hand, loads steady | 15 | 440,151 | 2.96 | 112.48 | 357.5 | +0.38 % | 0.2 % | none | 194 |
| roll_v10_h10 | converged | 15 | 442,111 | 2.96 | 94.36 | 363.2 | +0.06 % | 1.0 % | none | 193 |
| roll_v10_h10_y3 | converged | 15 | 441,604 | 2.96 | 102.58 | 418.9 | -0.10 % | 0.4 % | none | 193 |
| roll_v10_h5 | converged | 15 | 439,578 | 2.96 | 108.01 | 351.5 | -0.02 % | 0.6 % | none | 193 |
| roll_v10_h5_c | converged | 15 | 247,836 | 2.96 | 95.55 | 354.7 | -0.12 % | 0.4 % | none | 239 |
| roll_v10_h5_c0 | killed at the time limit of the calling job after 3.09 flow-through times; stop rule not met, last flow-through time steady; no surface data | 15 | 423,791 | 2.96 | 101.75 | 366.2 | +1.38 % | see flow.png | none | - |
| roll_v10_h5_c2 | converged | 15 | 423,289 | 2.96 | 93.33 | 422.3 | +0.16 % | 0.3 % | none | 208 |
| roll_v10_h5_co5 | stopped by hand, not converged | 5 | 439,477 | 2.96 | 111.15 | 345.9 | -0.86 % | 0.2 % | none | 192 |
| roll_v10_h5_f | converged | 15 | 754,147 | 2.96 | 102.21 | 338.0 | +0.49 % | 0.3 % | none | 155 |
| roll_v10_h5_strake_v0 | converged | 15 | 465,663 | 2.96 | 108.53 | 352.6 | +0.04 % | 0.6 % | none | 193 |
| roll_v10_h5_strake_v1 | stopped by hand at 1.5 flow-throughs (time limit), not converged | 15 | 459,900 | 2.96 | 93.84 | 367.0 | -44.85 % | 2.8 % | none | 193 |
| roll_v6_h5 | converged | 15 | 471,317 | 5.07 | 74.28 | 417.0 | +0.37 % | 1.6 % | none | 120 |
| roll_v8_h5 | converged | 15 | 440,243 | 3.84 | 85.29 | 388.5 | -0.27 % | 0.6 % | none | 157 |
| wigley_fn0316 | endTime | 15 | 251,476 | 0.00 | 20.99 | 1642.3 | -2.45 % | 0.0 % | - | 85 |
| wigley_fn0316_co5 | endTime | 5 | 251,476 | 0.00 | 20.87 | 1648.1 | -1.82 % | 0.0 % | - | 85 |

Not run yet: cat_v2_eq, cat_v1.5_eq, cat_v2.5_eq, catlift_v2_eq, catlift_v1.5_a0, catlift_v1.5_eq, catlift_v2.5_a0, catlift_v2.5_eq, demi_v2_eq, demi_v1.5_a0, demi_v1.5_eq, demi_v2.5_a0, demi_v2.5_eq, wigley_fn0316_c, cat_v2_a0_c, wigley_fn0316_f, cat_v2_a0_f, naca_h15_co5, pep_v10_strake_v2.
