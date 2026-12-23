"""Runs detector and tracker over recorded frames. Run from software/.

  python tools/replay.py recordings/20270214_101500 --out replay/     annotated frames + detections.csv + landmarks.csv
  python tools/replay.py clip.mp4 --video replay.mp4

Uses the attitude and pose stored in index.csv when there is one; without a pose the boat is taken to stand still.
"""
from __future__ import annotations
import argparse
import csv
import sys
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from helm.drivers.camera import FileSource  # noqa: E402
from helm.perception.camera import CameraModel  # noqa: E402
from helm.perception.detector import CameraDetector, annotate  # noqa: E402
from helm.perception.tracker import Tracker  # noqa: E402
from helm.types import NavState  # noqa: E402


def poses(path: Path) -> dict[float, tuple]:
    index = path / 'index.csv'
    if not index.is_file():
        return {}
    return {round(float(r['t']), 3): tuple(float(r[k]) for k in ('x', 'y', 'psi'))
            for r in csv.DictReader(open(index, newline='')) if r.get('x') and r.get('y') and r.get('psi')}


def replay(path, cfg: dict, each=None) -> dict:
    """each(frame, detections, landmarks) is called per frame. -> counters and timing"""
    path = Path(path)
    src = FileSource(path)
    first = src.read()
    src.close()
    if first is None:
        raise SystemExit(f'no readable frame in {path}')
    cam, (h, w) = CameraModel.from_config(cfg.get('camera') or {}), first.image.shape[:2]
    if (w, h) != (cam.width, cam.height):
        if abs(w / h - cam.width / cam.height) > .01:
            raise SystemExit(f'frames are {w}x{h}, camera config is {cam.width}x{cam.height}: different field of view')
        cam = cam.scaled(w / cam.width)
    src, pose, hold = FileSource(path), poses(path), {}
    class Tap:                                                      # keeps the frame for annotation
        def read(self): hold['f'] = src.read(); return hold['f']
    det, tr = CameraDetector(Tap(), cam, cfg), Tracker(cfg.get('tracker'))
    seen, ms, n, nav = Counter(), [], 0, None
    while not src.done:
        t0 = time.perf_counter()
        dets = list(det.poll())
        f = hold['f']
        if f is None:
            break
        ms.append(1e3 * (time.perf_counter() - t0))
        nav = NavState(f.t, *pose.get(round(f.t, 3), (nav.x, nav.y, nav.psi) if nav else (0.0, 0.0, 0.0)))
        tr.update(nav, dets)
        seen.update(f'{d.kind.value} {d.color.value}' for d in dets)
        n += 1
        if each:
            each(f, dets, tr.landmarks())
    src.close()
    return dict(frames=n, ms_median=float(np.median(ms)) if ms else 0.0, detections=dict(seen.most_common()), landmarks=tr.landmarks())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('source'); ap.add_argument('--config', default='config/perception.yaml')
    ap.add_argument('--out', type=Path); ap.add_argument('--video')
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    rows, writer = [], None
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)

    def each(f, dets, marks):
        nonlocal writer
        rows.extend(dict(t=f'{f.t:.3f}', seq=f.seq, kind=d.kind.value, color=d.color.value, light=d.light.value, shape=d.shape.value,
                         slip=d.slip or '', bearing=f'{d.bearing:.4f}', range=f'{d.range:.2f}', conf=d.conf) for d in dets)
        if a.out or a.video:
            img = annotate(f.image, dets)
            if a.out:
                cv2.imwrite(str(a.out / f'{f.seq:06d}.jpg'), img)
            if a.video:
                writer = writer or cv2.VideoWriter(a.video, cv2.VideoWriter_fourcc(*'mp4v'), 10, img.shape[1::-1])
                writer.write(img)
    r = replay(a.source, cfg, each)
    if writer:
        writer.release()
    print(f"{r['frames']} frames, {r['ms_median']:.0f} ms per frame including image load")
    for k, v in r['detections'].items():
        print(f'  {k:20s} {v}')
    for m in r['landmarks']:
        print(f"  #{m.id} {m.kind.value} {m.color.value} {m.light.value} {m.shape.value} x {m.x:.1f} y {m.y:.1f} conf {m.conf:.2f}")
    if a.out and rows:
        with open(a.out / 'detections.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)


if __name__ == '__main__':
    main()
