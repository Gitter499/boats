# RoboBoat CFD notes, 23 Dec 2026

- Runs use a frozen copy of the design at 23.74 kg, centre of gravity 0.824 m from the transom and 0.216 m up (commit e9eab73). The branch moved to 25.76 kg
  later that morning with the same hull surface, so `--collect` can re-solve the balance.
- **Run length, changed 09:40 UTC before the first case reached it:** the 2 m/s runs stop at 6 flow-through times, not the 7 that `STATUS.md` asks for. Reason: the
  catamaran takes 8.4 min per flow-through, so at 7 the run at 1.5 m/s would not fit before 13:00 UTC. `startup.py` puts the start-up error at 2 m/s, averaged over the
  last flow-through, at -0.7 % of the wave drag after 6 and -0.2 % after 7. That is small next to the 13 % by which the Wigley drag falls short. Agreed with the lead.
- Order agreed with the lead, because not all 24 cases fit: static attitude only, `cat_v2_a0`, `demi_v2_a0`, `catlift_v2_a0`, then `cat_v1.5_a0` as far as time allows.
  No run at 2.5 m/s, none at the computed running attitude, no grid runs.
- Transom layers: the false wall found on planing meshes does not occur on the catamaran mesh. With 0 and with 2 requested transom layers the largest offset of a
  wetted wall face from the hull is 1.6 mm (one 24 mm2 face), and the mesher drops the requested layers anyway. The setting stays at 0.
- `checkMesh` on that mesh: 9 skewed faces (max 10.6), non-orthogonality up to 82 deg.
- Friction is expected to be too low, see `WIGLEY.md`.
