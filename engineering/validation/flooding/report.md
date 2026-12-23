# Flooding and large-angle stability

Design `pep:c4fbeefff493+roboboat:b01e37127488`. Rerun: `python engineering/validation/flooding/run.py`.

Checks that fail: F6 (rights itself from upside down, -0.0288 m against > 0); F12 (sudden beam gust that would capsize the boat, 21.6 m/s against >= 25).

## PEP boat

Swamped with the payload aboard it displaces 1.53 times its weight and floats at 1.8° trim, with the deck 3 to 10 cm above the water. The earlier foam layout, mostly in the bow, had enough volume but hung at 75° with the stern 1.7 m down.

![Swamped attitude](figs/pep_swamped.png)

Upright, the righting arm stays positive to 122° with payload and 114° without. The deck edge goes under at 40° and the hatch edge at 72°. Moving 5 kg by 0.14 m to the side that is already heavier heels the boat 6.7°. A beam wind of 15 m/s heels it 11°. Past the vanishing angle it stays upside down.

![PEP righting arm](figs/pep_gz.png)

Loose water costs stability quickly: 5 L cuts GM by 13 %, 20 L by 58 %.

![Loose water](figs/pep_loose_water.png)

## RoboBoat

GM is 1.49 m, the righting arm peaks at 15° (0.25 m) and ends at 68°. A sudden beam gust of 22 m/s uses up all the righting energy; a steady wind of 10 m/s heels it 1.2°. The hulls are solid foam and displace 3.4 times the weight. With half of one hull gone the boat heels 7° and the boxes stay 25 cm clear; with three quarters gone it lies at 38°.

![RoboBoat stability](figs/robo_stability.png)

## Results

| Check | Boat | Result | Criterion | Margin | |
|---|---|---|---|---|---|
| F1 Rights itself through the heel angles met in turns, payload on | pep | 122 deg | >= 90 | +31.7 | pass |
| F2 Same without payload | pep | 114 deg | >= 90 | +24.3 | pass |
| F3 Waterline to downflood point (hatch edge), worst loading | pep | 0.197 m | >= 0.0762 (rule) | +0.121 | pass |
| F4 Heel at which the hatch edge goes under, worst loading | pep | 68.9 deg | >= 60 | +8.92 | pass |
| F5 Static heel with the CG 20 mm off centre (5 kg moved 0.14 m) | pep | 6.69 deg | <= 10 | +3.31 | pass |
| F6 Rights itself from upside down | pep | -0.0288 m | > 0 | -0.0288 | **FAIL** |
| F7 Sudden beam gust that would capsize the boat at rest | pep | 21.5 m/s | >= 20 | +1.49 | pass |
| F8 Still upright with 5 L of loose water in the bilge (GM) | pep | 0.16 m | >= 0.05 | +0.11 | pass |
| F9 Buoyancy over weight with every compartment flooded, payload on | pep | 1.53  | >= 1.25 | +0.281 | pass |
| F10 Trim when swamped with payload | pep | 1.82 deg | <= 10 | +8.18 | pass |
| F10b Stable upright when swamped (GM) | pep | 0.265 m | >= 0.05 | +0.215 | pass |
| F11 Range of positive righting arm | roboboat | 67.6 deg | >= 60 | +7.61 | pass |
| F12 Sudden beam gust that would capsize the boat | roboboat | 21.6 m/s | >= 25 | -3.41 | **FAIL** |
| F13 Foam-core hull buoyancy over weight, both hulls cracked and soaked | roboboat | 3.39  | >= 1.25 | +2.14 | pass |
| F14 Electronics stay above water with half of one hull gone | roboboat | 0.252 m | >= 0.02 | +0.232 | pass |

## Method and accuracy

Volumes and centroids are exact for the faceted meshes. 6 benchmark cases, worst error 0.07 %. The righting arm at 30° changes by 0.01 % between 61 and 121 stations. The boat trims freely at every heel angle. Swamped cases use the CAD solids: ply, foam, metal and battery packs displace water, electronics boxes only 20 % of their volume.

Limits: Skin thickness, coatings and trapped air are as in the CAD; electronics boxes are assumed 80 % flooded. Static analysis: no wave action on the swamped boats. Wind loads use one drag coefficient (1.2) on the CAD side view. Foam is assumed not to absorb water; weigh a sample after 24 h under water.

## Recommendations

- PEP: keep the side foam (36 L). Do not trade it for bow foam: that layout hangs at 75 deg, stern down.
- PEP: pump the bilge before every run. 5 L of loose water takes GM from 0.183 to 0.160 m and 10 L to 0.122 m; turning needs 0.16 m.
- PEP: the boat stays upside down once inverted. Plan a retrieval line and strap battery and payload for 3 g upward.
- PEP: tow a swamped boat at walking pace. Estimated pull 59 N at 1 m/s and 236 N at 2 m/s.
- RoboBoat: do not leave it unattended in gusts over 17 m/s (80 % of the calculated capsize gust).
