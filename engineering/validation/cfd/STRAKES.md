# Strakes and chine flats on the race boat at 10 m/s, 23 Dec 2026

## Horizontal chine flats

**Upright result: promising, small gain.** At the same trim and draft the flats add 40 to 57 N of lift (10 to 15 %) for about 0.6 N of drag. Rebalanced for the weight of the boat,
that means about 0.2 to 0.3 deg less trim and 2 to 2.4 N (2 to 3 %) less hull drag. The drag gain is smaller than the known error of the method (up to 7 % against tank data), so
only the lift gain is a firm trend.

Geometry (`chine_flats.py`, the design is not changed): flats 15 mm wide, level across the boat, along the whole chine. The total chine beam stays 0.42 m, so the V part ends at 195 mm from the
centreline instead of 210, and the chine is 5.5 mm lower. Towards the bow the flat narrows with the hull.

| 10 m/s, trim 3.00 deg, draft 75.0 mm, CG 0.721 / 0.125 m | Flats (`pep_v10_c1`) | Plain hull, from `pep_v10_a0_edge1` | Plain hull, from `pep_v10_eq_edge1` |
|---|---|---|---|
| Lift [N] | **436.4** | 379.4 | 396.3 |
| Drag [N] | **94.4** | 93.7 | 93.8 |
| Difference in moment, flats minus plain (- is bow down) [N m] | | -13.1 | -6.7 |
| At balance for 41.77 kg: trim [deg] | **2.80** | 3.13 | 3.01 |
| At balance: draft at the transom [mm] | **71.6** | 74.9 | 74.1 |
| At balance: hull drag [N] | **90.4** | 92.8 | 92.4 |

The plain hull was not run at exactly this attitude. Its values come from two runs with the same refined transom edge, moved here with the slopes of `pep_v10_a0`, `_a1` and `_a2`.
Going from one of these runs to the other, the slopes miss the lift by 17 N, which is the difference between the two columns.

- **Run quality:** converged after 3.0 flow-through times, 274,515 cells, no false wall, 0.2 % dry patches. The flat has about five faces across its width and is level in the mesh. `checkMesh` fails on 34 highly skewed faces (largest 7.1).
- **False suction at the transom:** reduced, not gone. The last 100 mm of the bottom carry -12.6 N (`pep_v10_a0_edge1`: -19.5 N), so a few newtons of the gain come from this. With the suction clipped at zero the flats
  give 454.6 N and -22.6 N m, against 411.0 N for `pep_v10_a0_edge1` at its own attitude.
- **Mesh difference:** cells along the chine are one level finer than in the plain runs. That effect was not separated.
- **Not looked at:** waves, slamming loads on the flats, turning, building effort.
