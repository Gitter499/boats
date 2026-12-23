"""Trains and exports the optional neural detector. No weights ship with this repository: without your own labelled images
the classical detector is the one to use. Run on a machine with a GPU, not on the boat.

  pip install ultralytics onnx                (AGPL-3.0: publish your code if you distribute it, or use another YOLO trainer)
  python tools/train_yolo.py train ds/data.yaml --imgsz 960          -> models/roboboat.onnx
  python tools/train_yolo.py check models/roboboat.onnx ds           recall, precision and time through helm's own decoder

Then set `backend: onnx` in config/perception.yaml. Only switch if `check` beats the classical figures on the SAME
validation images: `check classical ds` prints those.
"""
from __future__ import annotations
import argparse
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from helm.perception.camera import CameraModel  # noqa: E402
from helm.perception.detector import CLASS_NAMES, OnnxBackend, make_backend  # noqa: E402
from helm.types import Light  # noqa: E402


def train(data: str, base: str, epochs: int, imgsz: int, out: Path) -> Path:
    from ultralytics import YOLO
    names = yaml.safe_load(open(data))['names']
    if tuple(names[i] for i in range(len(names))) != CLASS_NAMES:
        raise SystemExit('class names in data.yaml differ from helm.perception.detector.CLASS_NAMES')
    # Hue shifts would turn a red buoy into an "orange" one with the label red; flips would teach mirrored digits.
    r = YOLO(base).train(data=data, epochs=epochs, imgsz=imgsz, hsv_h=0.0, hsv_s=.4, hsv_v=.5, fliplr=0.0, flipud=0.0,
                         degrees=5, scale=.5, mosaic=1.0, close_mosaic=15)
    onnx = YOLO(Path(r.save_dir) / 'weights' / 'best.pt').export(format='onnx', imgsz=imgsz, opset=12, simplify=True, nms=False, dynamic=False)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(onnx, out)
    return out


def iou(a, b) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    return w * h / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - w * h)


def score(backend, ds: Path, files: list[Path], min_iou: float = .4) -> dict:
    """Per class group [labels, found, right attributes]; a detection counts once."""
    tally, extra, ms = defaultdict(lambda: [0, 0, 0]), 0, []
    from tools.dataset import class_of
    for p in files:
        img = cv2.imread(str(p))
        h, w = img.shape[:2]
        t0 = time.perf_counter()
        dets = backend.detect(img, 0.0, 0.0, 0.0, .03)
        ms.append(1e3 * (time.perf_counter() - t0))
        for line in (ds / 'labels' / f'{p.stem}.txt').read_text().splitlines():
            c, x, y, bw, bh = line.split()
            name, box = CLASS_NAMES[int(c)], ((float(x) - float(bw) / 2) * w, (float(y) - float(bh) / 2) * h,
                                              (float(x) + float(bw) / 2) * w, (float(y) + float(bh) / 2) * h)
            kind = name.split('_')[0]
            tally[kind][0] += 1
            same = [d for d in dets if d.kind.value == kind and iou(d.bbox, box) > min_iou]
            if same:
                d = max(same, key=lambda d: iou(d.bbox, box))
                dets.remove(d)
                tally[kind][1] += 1
                tally[kind][2] += class_of(d.kind, d.color, d.shape, d.light != Light.OFF, d.slip) == name
        extra += len(dets)
    return dict(per_kind={k: tuple(v) for k, v in tally.items()}, false_per_image=extra / max(len(files), 1), ms_median=float(np.median(ms)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='do', required=True)
    t = sub.add_parser('train'); t.add_argument('data'); t.add_argument('--base', default='yolo11n.pt')
    t.add_argument('--epochs', type=int, default=150); t.add_argument('--imgsz', type=int, default=960)
    t.add_argument('--out', type=Path, default=Path('models/roboboat.onnx'))
    c = sub.add_parser('check'); c.add_argument('weights', help='.onnx file, or "classical"'); c.add_argument('dataset', type=Path)
    c.add_argument('--config', default='config/perception.yaml'); c.add_argument('--imgsz', type=int, default=960)
    a = ap.parse_args()
    if a.do == 'train':
        print(train(a.data, a.base, a.epochs, a.imgsz, a.out))
        return
    cfg = yaml.safe_load(open(a.config))
    cam, dcfg = CameraModel.from_config(cfg['camera']), dict(cfg['detector'])
    backend = make_backend(cam, {**dcfg, 'backend': 'classical'}) if a.weights == 'classical' else \
        OnnxBackend(cam, {**dcfg, 'onnx': {**dcfg.get('onnx', {}), 'path': a.weights, 'size': a.imgsz}})
    listing = a.dataset / 'val.txt'
    files = [a.dataset / l for l in listing.read_text().split()] if listing.exists() else sorted((a.dataset / 'images').glob('*.jpg'))
    r = score(backend, a.dataset, files)
    for k, (n, hit, right) in r['per_kind'].items():
        print(f'{k:8s} {n:5d} labels  found {hit / n:.2f}  attributes right {right / max(hit, 1):.2f}')
    print(f"{r['false_per_image']:.2f} unmatched detections per image, {r['ms_median']:.0f} ms per image")


if __name__ == '__main__':
    main()
