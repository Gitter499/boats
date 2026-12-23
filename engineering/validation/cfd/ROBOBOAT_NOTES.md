# RoboBoat CFD notes, 23 Dec 2026

- Runs use a frozen copy of the design at 23.74 kg, centre of gravity 0.824 m from the transom and 0.216 m up (commit e9eab73). The branch moved to 25.76 kg
  later that morning with the same hull surface, so `--collect` can re-solve the balance.
- Order agreed with the lead because not all 24 cases fit: static attitude first, `cat_v2_a0`, `catlift_v2_a0`, `demi_v2_a0`, `cat_v1.5_a0`, `cat_v2.5_a0`.
- Transom layers: the false wall found on planing meshes does not occur on the catamaran mesh. With 0 and with 2 requested transom layers the largest offset of a
  wetted wall face from the hull is 1.6 mm (one 24 mm2 face), and the mesher drops the requested layers anyway. The setting stays at 0.
- `checkMesh` on that mesh: 9 skewed faces (max 10.6), non-orthogonality up to 82 deg.
- Friction is expected to be too low, see `WIGLEY.md`.
