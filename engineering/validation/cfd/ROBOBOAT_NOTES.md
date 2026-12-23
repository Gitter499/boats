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

## The thin-ship numbers are for a lighter boat than stated

`roboboat/cad/build.py` (line 244) sets the draft for the thin-ship drag from an assumed block coefficient of 0.8. The hull offsets at that draft (54.9 mm) displace only
18.9 kg, not 23.74 kg. At 65.6 mm they displace 23.74 kg (the 3-D hull surface gives 23.85 kg at that draft, level trim). Same formula, both drafts, for the pair of hulls:

| Speed | Quoted total (18.9 kg) | Total at 23.74 kg | of which wave | of which friction | bare ITTC-57 friction |
|---|---|---|---|---|---|
| 1.5 m/s | 4.5 N | 5.0 N | 1.4 N | 3.6 N | 2.5 N |
| 2.0 m/s | 9.3 N | 10.7 N | 4.6 N | 6.0 N | 4.3 N |
| 2.5 m/s | 12.4 N | 14.2 N | 5.1 N | 9.1 N | 6.4 N |

The thin-ship friction is ITTC-57 times a form factor of 1.25 plus 0.0006 for roughness. The CFD hull is smooth, so compare wave with pressure drag first, not the totals.
Nothing outside this folder was changed. The numbers in `summary.json`, also those for the newer mass, come from the same line and are probably low as well.
