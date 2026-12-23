# Image dataset and the optional neural detector

**No trained weights ship with this repository.** The boat runs the classical detector (`backend: classical`), which needs
no training. The ONNX path is ready for the day there are enough labelled images from real water; it has been tested with
hand-made network output only, never with a trained network.

## Format

```
ds/
  images/<recording>__<frame>.jpg      full camera frame, not cropped, not resized
  labels/<recording>__<frame>.txt      one line per object: class cx cy w h, all relative to the image (YOLO)
  train.txt  val.txt  data.yaml        written by `tools/dataset.py split`
```

An empty label file means "nothing in view" and is useful: shore, docks, people, glitter. A missing file is an error.
`<recording>` keeps frames of one session together. Neighbouring frames are near copies, so whole sessions go either to
training or to validation.

## Classes

The order is `CLASS_NAMES` in `detector.py`. A class carries every attribute the mission needs.

| class | box goes around |
|---|---|
| `buoy_red` `_green` `_blue` `_yellow` `_black` | the ball above the water, not its reflection |
| `beacon_red` `_green` `_blue` `_off` | white float and lamp together. Label what is lit in this frame; flashing is decoded over time by the tracker |
| `vessel_yellow_…` `vessel_black_…` + `cruciform` `circle` `square` `triangle` | hull and sail together |
| `dock_1` `dock_2` `dock_3` | the banner with the number |
| `light_red` `light_blue` | one lit window of the marina bay |

Leave out objects smaller than 6 px or more than half hidden. Range comes from the box: width for buoys and beacons, height
for vessels and banners. So the box must be tight, and its lower edge must sit on the waterline.

## Sources

1. **Our own recordings.** Set `driver.record_dir`; every fifth frame is saved with time and attitude.
2. **RoboBoat Data Sharing.** Access is given to registered teams at the close of registration through the generic team
   e-mail address (2026 handbook, 6.6). Older seasons show other objects (tall can buoys, coloured dock panels), so map labels by
   appearance and drop what the 2027 course does not have. Prefix such files with the donor team, for example `TEAM24a__0001`.
   I have not seen the current folder layout: expect to write a small label converter.
3. **Rendered scenes** (`tools/dataset.py synth`). Good for rare classes, no substitute: keep them under a third of the training
   set and out of validation (`split` does that as soon as two real recordings exist).

## Steps

```
cd software
python tools/dataset.py autolabel recordings/20270214_101500 --out ds   # proposals by the classical detector
#   correct every image in a label editor (CVAT, Label Studio, labelImg: all read YOLO files)
python tools/dataset.py check ds
python tools/dataset.py split ds
python tools/train_yolo.py train ds/data.yaml --imgsz 960               # needs a GPU
python tools/train_yolo.py check classical ds                           # the figures to beat, on the same images
python tools/train_yolo.py check models/roboboat.onnx ds
```

Aim for 300 or more labelled objects per class, from at least 5 sessions that differ in sky and time of day. The training script
switches off hue shifts and mirroring, because both would falsify labels (red against orange, digits).
