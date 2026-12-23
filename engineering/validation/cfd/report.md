# CFD validation: calm-water resistance and attitude

Built by `run.py --collect` from 1 runs; 56 of the 57 planned runs are missing, 0 finished runs are not usable.

## Verification against published tank data

| Case | Computed | Published | Error | Within 10 % |
|---|---|---|---|---|
| Fridsma planing hull, V/sqrt(L) = 6, resistance / weight, held at the measured trim and rise | 0.2061 | 0.212 | -2.8 % | yes |
| Fridsma planing hull, V/sqrt(L) = 6, lift / weight, held at the measured trim and rise | 1.121 | 1 | +12.1 % | no |
| Fridsma planing hull, V/sqrt(L) = 6, centre of pressure from the transom [m], must sit at the CG | 0.3506 | 0.3943 | -11.1 % | no |

## Every run

| Run | Stop | Courant limit | Cells | Trim | Drag N | Lift N | Drift of drag | Dry patches in the wetted bottom | y+ median |
|---|---|---|---|---|---|---|---|---|---|
| fridsma_slr6 | converged | 15 | 194,785 | 4.38 | 14.68 | 79.8 | +0.16 % | see flow.png | 69 |

Not run yet: fridsma_slr4, fridsma_slr6_a1, fridsma_slr6_a2, fridsma_slr6_eq, fridsma_slr4_a1, fridsma_slr4_a2, fridsma_slr4_eq, wigley_fn0316, pep_v4_a0, pep_v4_a1, pep_v4_a2, pep_v4_eq, pep_v3_a0, pep_v3_a1, pep_v3_a2, pep_v3_eq, pep_v10_a0, pep_v10_a1, pep_v10_a2, pep_v10_eq, pep_v5_a0, pep_v5_a1, pep_v5_a2, pep_v5_eq, pep_v6_a0, pep_v6_a1, pep_v6_a2, pep_v6_eq, cat_v2_a0, cat_v2_eq, cat_v1.5_a0, cat_v1.5_eq, cat_v2.5_a0, cat_v2.5_eq, catlift_v2_a0, catlift_v2_eq, catlift_v1.5_a0, catlift_v1.5_eq, catlift_v2.5_a0, catlift_v2.5_eq, demi_v2_a0, demi_v2_eq, demi_v1.5_a0, demi_v1.5_eq, demi_v2.5_a0, demi_v2.5_eq, fridsma_slr6_c, pep_v10_a0_c, fridsma_slr6_f, pep_v10_a0_f, wigley_fn0316_c, cat_v2_a0_c, wigley_fn0316_f, cat_v2_a0_f, fridsma_slr6_co5, wigley_fn0316_co5.
