# Detector on rendered scenes

1920x1200, 85 deg, 120 frames, 783 objects between 2 and 16 m, seed 33. Seeds 0, 7 and 21 were used for tuning; any other seed is unseen. Written by `python -m helm.perception.evaluate --write`.

**These figures are an upper bound.** The renderer and the detector were written by the same author from the same rule book. Real water, real paint, real people on the shore and lens dirt will cost recall and precision. Nothing here has seen a real photo.

Recall 0.94, precision 0.95, 0.32 false detections per frame. Bearing error 0.21 deg rms. Range error divided by the reported sigma: 0.98 rms (1 is ideal).

| object | n | recall | colour right | range error rms | sail read / right |
|---|---|---|---|---|---|
| buoy | 335 | 0.94 | 0.98 | 6 % | – |
| beacon | 335 | 0.93 | 1.00 | 10 % | – |
| vessel | 84 | 1.00 | 1.00 | 15 % | 0.93 / 1.00 |
| dock | 29 | 0.90 | – | 10 % | – |

Slip number read on 0.77 of the docks found, right 1.00. Slip lamp reported for 0.96, state right 1.00. Window state (red, blue or dark) reported for 0.86 of 14, right 1.00.
Lamps and windows of a dock, and floating junk reported as an obstacle, are not counted as false detections.

| range | buoy | beacon | vessel | dock |
|---|---|---|---|---|
| 2-4 m | 1.00 | 1.00 | 1.00 | 1.00 |
| 4-7 m | 1.00 | 0.99 | 1.00 | 0.71 |
| 7-10 m | 0.99 | 0.96 | 1.00 | 1.00 |
| 10-13 m | 0.96 | 0.93 | 1.00 | 0.90 |
| 13-16 m | 0.82 | 0.83 | 1.00 | – |

| light | recall | colour right | range error rms | false per frame |
|---|---|---|---|---|
| noon | 0.96 | 1.00 | 8 % | 0.27 |
| overcast | 0.93 | 0.99 | 8 % | 0.47 |
| into sun | 1.00 | 0.98 | 8 % | 0.53 |
| low sun behind | 0.93 | 1.00 | 9 % | 0.27 |
| dusk | 0.99 | 0.97 | 8 % | 0.33 |
| overexposed | 0.90 | 1.00 | 8 % | 0.20 |
| underexposed | 0.92 | 0.99 | 6 % | 0.27 |
| choppy blur | 0.91 | 1.00 | 14 % | 0.20 |

## At work

| view | frames | right | misleading | range error rms |
|---|---|---|---|---|
| in the slip, 1.4-2 m: window red, blue or dark | 48 | 48 | 0 | 0.06 m |
| vessel at 1.7-3.6 m: hull colour, symbol, range | 48 | 48 | 0 | 0.17 m |

## Same detector, spoilt input (40 frames)

| change | recall | recall to 10 m | precision | colour right | range bias | range error rms |
|---|---|---|---|---|---|---|
| as rendered | 0.96 | 0.99 | 0.97 | 1.00 | 2 % | 8 % |
| white balance 12 % off | 0.94 | 0.98 | 0.96 | 0.95 | 1 % | 8 % |
| soft lens, 1.5 px blur | 0.90 | 0.98 | 0.98 | 0.98 | 5 % | 10 % |
| JPEG quality 50 | 0.94 | 0.99 | 0.98 | 0.99 | 3 % | 9 % |
| sensor noise 8/255 | 0.95 | 0.99 | 0.98 | 1.00 | 2 % | 8 % |
| no attitude data | 0.87 | 0.95 | 0.89 | 1.00 | 3 % | 9 % |
| boat floats 5 cm deeper | 0.95 | 0.99 | 0.96 | 1.00 | 4 % | 8 % |

## Time per frame

One thread of `Intel(R) Xeon(R) Processor @ 2.10GHz`, best of 7 runs: 1920x1200: median 45 ms, 95 % 74 ms, 1280x800: median 25 ms, 95 % 52 ms. The Raspberry Pi 5 has not been measured; run `python -m helm.perception.evaluate --bench` on it.

## Needed from the water before these numbers mean anything

- 1000 or more frames with the race camera at its real mount height, from `tools/` recording, in sun, overcast, low sun and rain.
- Every object at 2, 4, 8, 12 and 16 m with a taped or RTK range: balls, beacon floats lit and dark, vessel, dock banner.
- Real sizes: lamp length and height, symbol height, sail height, banner height, window size. The config marks them MEASURE ON SITE.
- The lamps through the race exposure, flashing, to check hue and clipping; the docked view of the window, burning and dark.
- An hour of shore, people, tents and other boats with none of our objects, for the false alarm rate.
- Roll and pitch logged with the frames.
