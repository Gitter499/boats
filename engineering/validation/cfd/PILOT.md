# Pilot: first verification case (`fridsma_slr6`), 23 Dec 2026
1. **Setup:** `setup.sh` worked unmodified on a clean Ubuntu 24.04 machine (4 cores, 2.1 GHz) in 45 s.
2. **Cost:** 11.6 min wall (0.9 mesh, 10.7 solver), 0.77 core-hours, 195k cells, 712 steps. It stopped as converged after 3.4 flow-throughs, so STATUS.md overestimates planing cases by several times.
3. **Drag:** 14.68 N against 15.10 N measured (-2.8 %); 6.74 N pressure, 7.95 N friction.
4. **Lift:** 79.8 N against 71.2 N, the model weight (+12.1 %). The hull is held at the measured trim and rise, so lift should equal weight.
5. **Moment about the CG:** -3.49 N m (bow down) against 0. That puts the centre of pressure 44 mm (3.8 % of length) aft of the CG. There is no percentage because the target is zero.
6. **Read 3 with 4:** pressure drag grows with lift. Scaling it to the true weight (L tan trim) gives about 14.0 N (-7 %), so the drag match is partly luck.
7. **Quality:** last-window drift 0.2 % drag, 0.3 % lift; continuity error 1e-9; wet y+ 56 / 69 / 139 (5 / 50 / 95 %). checkMesh reports 6 skewed faces (max 5.3).
8. **Air strip:** about 4 % of the fully wetted bottom, a line near y = 0.02 m, has pure air in the wall cells. It is numerical and removes roughly 0.3 N of friction (estimate). `alpha_mean_wet` cannot see it, because it averages wet faces only: look at flow.png.
9. **Not yet known:** time-step (co5) and grid effects. Do not quote these errors as final before `fridsma_slr6_co5` and `pep-grid` are in.
10. **Other machines:** run the same commands, nothing special. `history.png` draws its curves at wrong times (known bug); use `case.json` for settling. Check flow.png for dry strips in every planing case.

**Superseded, 23 Dec:** the numbers above come from a faulty mesh, kept as `cases/fridsma_slr6/case_stray_walls.json` (same for `fridsma_slr4`). The bottom had
boundary-layer cells and the transom none, so in places the layer stack ended at the transom edge as a wall 2 to 2.6 mm deep (over about 40 % of the half-width
in `fridsma_slr4`). It worked like an interceptor tab: near-stagnation pressure in front, stern lift, bow-down moment. The transom now has 2 layers as
well, so the stacks taper out at the edge; the walls are gone in both Fridsma meshes. The hull shape and the physics settings are unchanged. **Do not combine
planing cases made before and after this change.**

`fridsma_slr6` before and after the mesh fix (same attitude, loose time-step limits):

| | Before | After | Tank | After against tank |
|---|---|---|---|---|
| Drag [N] | 14.68 | 14.06 | 15.10 | -6.9 % |
| Lift [N] | 79.84 | 74.08 | 71.23 | +4.0 % |
| Moment about the CG [N m] | -3.49 | -1.62 | 0 | |
| Centre of pressure from the transom [m] | 0.351 | 0.372 | 0.394 | -5.6 % |

Lift and centre of pressure improve and the drag match gets worse: the old -2.8 % came partly from the drag of the false wall. The air strip near the
keel is still there (4.5 % of the bottom) and costs about 0.2 to 0.4 N of friction; the strict time-step limits remove it (`TIMESTEP_CHECK.md`).

## Free-attitude check against the tank (corrected mesh)

Three fixed runs give the balance point; a fourth run there re-anchors it (lift within 0.7 % of the weight, moment 0.2 N m).

| Fridsma hull | Speed ratio 6: CFD / tank | | Speed ratio 4: CFD / tank | |
|---|---|---|---|---|
| Trim [deg] | 4.06 / 4.38 | -7.3 % | 5.53 / 5.80 | -4.6 % |
| Rise of the CG [mm] | 32.2 / 34.3 | -6.0 % | 20.2 / 24.6 | **-18 %** |
| Drag [N] | 14.13 / 15.10 | -6.4 % | 11.65 / 11.11 | +4.8 % |

- **Trim and drag pass the 10 % criterion at both speeds. Rise fails it at speed ratio 4** (4.4 mm too deep).
- Bias: the CFD hull always runs about 0.3 deg too flat and 2 to 4 mm too deep. The drag error has no fixed sign.
- The tank values are read off a chart: about 0.1 deg and 2.3 mm of uncertainty.
