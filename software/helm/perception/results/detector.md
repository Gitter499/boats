# Detector on rendered scenes

1920x1200, 85 deg, 120 frames, 771 objects between 2 and 16 m, seed 21. Seeds 0 and 7 were used for tuning; any other seed is unseen. Written by `python -m helm.perception.evaluate --write`.

**These figures are an upper bound.** The renderer and the detector were written by the same author from the same rule book. Real water, real paint, real people on the shore and lens dirt will cost recall and precision. Nothing here has seen a real photo.

Recall 0.91, precision 0.96, 0.24 false detections per frame. Bearing error 0.26 deg rms. Range error divided by the reported sigma: 1.21 rms (1 is ideal).

| object | n | recall | colour right | range error rms | sail read / right |
|---|---|---|---|---|---|
| buoy | 333 | 0.95 | 0.99 | 8 % | – |
| beacon | 305 | 0.87 | 1.00 | 9 % | – |
| vessel | 99 | 0.92 | 0.98 | 14 % | 0.97 / 1.00 |
| dock | 34 | 0.85 | – | 6 % | – |

Slip number read on 0.76 of the docks found, right 1.00. Slip lamp reported for 0.90, state right 0.96. Window state (red, blue or dark) reported for 0.82 of 17, right 1.00.
Lamps and windows of a dock, and floating junk reported as an obstacle, are not counted as false detections.

| range | buoy | beacon | vessel | dock |
|---|---|---|---|---|
| 2-4 m | 1.00 | 0.95 | 0.29 | 1.00 |
| 4-7 m | 0.99 | 0.96 | 0.92 | 1.00 |
| 7-10 m | 0.99 | 0.92 | 0.91 | 0.71 |
| 10-13 m | 0.95 | 0.88 | 1.00 | 0.89 |
| 13-16 m | 0.89 | 0.72 | 1.00 | – |

| light | recall | colour right | range error rms | false per frame |
|---|---|---|---|---|
| noon | 0.92 | 1.00 | 7 % | 0.20 |
| overcast | 0.94 | 0.99 | 11 % | 0.13 |
| into sun | 0.97 | 1.00 | 10 % | 0.20 |
| low sun behind | 0.86 | 1.00 | 9 % | 0.27 |
| dusk | 0.95 | 0.98 | 9 % | 0.47 |
| overexposed | 0.93 | 1.00 | 8 % | 0.20 |
| underexposed | 0.91 | 0.99 | 9 % | 0.20 |
| choppy blur | 0.83 | 1.00 | 11 % | 0.27 |

## Same detector, spoilt input (40 frames)

| change | recall | recall to 10 m | precision | colour right | range bias | range error rms |
|---|---|---|---|---|---|---|
| as rendered | 0.91 | 0.93 | 0.96 | 0.99 | 2 % | 10 % |
| white balance 12 % off | 0.88 | 0.95 | 0.94 | 0.97 | 1 % | 10 % |
| soft lens, 1.5 px blur | 0.86 | 0.95 | 0.94 | 1.00 | 2 % | 12 % |
| JPEG quality 50 | 0.88 | 0.93 | 0.95 | 0.99 | 2 % | 11 % |
| sensor noise 8/255 | 0.91 | 0.92 | 0.96 | 0.99 | 1 % | 11 % |
| no attitude data | 0.82 | 0.91 | 0.89 | 1.00 | 2 % | 11 % |
| boat floats 5 cm deeper | 0.91 | 0.93 | 0.96 | 0.99 | 4 % | 10 % |

## Time per frame

One thread of `Intel(R) Xeon(R) Processor @ 2.10GHz`, best of 7 runs: 1920x1200: median 35 ms, 95 % 52 ms, 1280x800: median 22 ms, 95 % 32 ms. The Raspberry Pi 5 has not been measured; run `python -m helm.perception.evaluate --bench` on it.

## Needed from the water before these numbers mean anything

- 1000 or more frames with the race camera at its real mount height, from `tools/` recording, in sun, overcast, low sun and rain.
- Every object at 2, 4, 8, 12 and 16 m with a taped or RTK range: balls, beacon floats lit and dark, vessel, dock banner.
- Real sizes: lamp length and height, symbol height, sail height, banner height, window size. The config marks them MEASURE ON SITE.
- The lamps through the race exposure, flashing, to check hue and clipping; the docked view of the window, burning and dark.
- An hour of shore, people, tents and other boats with none of our objects, for the false alarm rate.
- Roll and pitch logged with the frames.
