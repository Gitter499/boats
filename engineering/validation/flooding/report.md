# Flooding and large-angle stability

Design `pep:3c38affe4b08+roboboat:585cb85e77b1`. Rerun: `python engineering/validation/flooding/run.py`.

Checks that fail: F6 (rights itself from upside down, -0.0326 m against > 0); F12 (sudden beam gust that would capsize the boat, 23.3 m/s against >= 25).

## PEP boat

Swamped with the payload aboard it displaces 1.68 times its weight and floats at 2.2° trim, with the deck 4 to 13 cm above the water. The earlier foam layout, mostly in the bow, had enough volume but hung at 78° with the stern 1.7 m down.

![Swamped attitude](figs/pep_swamped.png)

Upright, the righting arm stays positive to 121° with payload and 117° without. The deck edge goes under at 42° and the hatch edge at 75°. Moving 5 kg by 0.14 m to the side that is already heavier heels the boat 6.9°. A beam wind of 15 m/s heels it 11°. Past the vanishing angle it stays upside down.

![PEP righting arm](figs/pep_gz.png)

Loose water costs stability quickly: 5 L cuts GM by 14 %, 20 L by 61 %.

![Loose water](figs/pep_loose_water.png)

## RoboBoat

GM is 1.62 m, the righting arm peaks at 15° (0.26 m) and ends at 69°. A sudden beam gust of 23 m/s uses up all the righting energy; a steady wind of 10 m/s heels it 1.0°. The hulls are solid foam and displace 3.7 times the weight. With half of one hull gone the boat heels 6° and the boxes stay 24 cm clear; with three quarters gone it lies at 34°.

![RoboBoat stability](figs/robo_stability.png)

## Results

| Check | Boat | Result | Criterion | Margin | |
|---|---|---|---|---|---|
| F1 Rights itself through the heel angles met in turns, payload on | pep | 121 deg | >= 90 | +31.3 | pass |
| F2 Same without payload | pep | 117 deg | >= 90 | +26.7 | pass |
| F3 Waterline to downflood point (hatch edge), worst loading | pep | 0.201 m | >= 0.0762 (rule) | +0.125 | pass |
| F4 Heel at which the hatch edge goes under, worst loading | pep | 71.1 deg | >= 60 | +11.1 | pass |
| F5 Static heel with the CG 20 mm off centre (5 kg moved 0.14 m) | pep | 6.95 deg | <= 10 | +3.05 | pass |
| F6 Rights itself from upside down | pep | -0.0326 m | > 0 | -0.0326 | **FAIL** |
| F7 Sudden beam gust that would capsize the boat at rest | pep | 21.3 m/s | >= 20 | +1.3 | pass |
| F8 Still upright with 5 L of loose water in the bilge (GM) | pep | 0.166 m | >= 0.05 | +0.116 | pass |
| F9 Buoyancy over weight with every compartment flooded, payload on | pep | 1.68  | >= 1.25 | +0.427 | pass |
| F10 Trim when swamped with payload | pep | 2.24 deg | <= 10 | +7.76 | pass |
| F10b Stable upright when swamped (GM) | pep | 0.265 m | >= 0.05 | +0.215 | pass |
| F11 Range of positive righting arm | roboboat | 69.2 deg | >= 60 | +9.25 | pass |
| F12 Sudden beam gust that would capsize the boat | roboboat | 23.3 m/s | >= 25 | -1.66 | **FAIL** |
| F13 Foam-core hull buoyancy over weight, both hulls cracked and soaked | roboboat | 3.65  | >= 1.25 | +2.4 | pass |
| F14 Electronics stay above water with half of one hull gone | roboboat | 0.243 m | >= 0.02 | +0.223 | pass |

## Method and accuracy

Volumes and centroids are exact for the faceted meshes. 6 benchmark cases, worst error 0.01 %. The righting arm at 30° changes by 0.01 % between 61 and 121 stations. The boat trims freely at every heel angle. Swamped cases use the CAD solids: ply, foam, metal and battery packs displace water, electronics boxes only 20 % of their volume.

Limits: Skin thickness, coatings and trapped air are as in the CAD; electronics boxes are assumed 80 % flooded. Static analysis: no wave action on the swamped boats. Wind loads use one drag coefficient (1.2) on the CAD side view. Foam is assumed not to absorb water; weigh a sample after 24 h under water.

## Recommendations

- PEP: keep the side foam (41 L). Do not trade it for bow foam: that layout hangs at 78 deg, stern down.
- PEP: pump the bilge before every run. 5 L of loose water takes GM from 0.193 to 0.166 m and 10 L to 0.124 m; turning needs 0.16 m.
- PEP: the boat stays upside down once inverted. Plan a retrieval line and strap battery and payload for 3 g upward.
- PEP: tow a swamped boat at walking pace. Estimated pull 54 N at 1 m/s and 217 N at 2 m/s.
- RoboBoat: do not leave it unattended in gusts over 19 m/s (80 % of the calculated capsize gust).
