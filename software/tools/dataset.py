"""Builds a YOLO dataset in the format of helm/perception/DATASET.md. Run from software/.

  python tools/dataset.py autolabel recordings/20270214_101500 --out ds   classical detector proposes, YOU correct the boxes
  python tools/dataset.py synth --n 400 --out ds                          rendered scenes with exact labels, to pad rare classes
  python tools/dataset.py split ds --val 0.2                              whole recordings go to train or val, never both
  python tools/dataset.py check ds                                        counts per class, broken files, suspicious boxes
"""
from __future__ import annotations
import argparse
import random
import shutil
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from helm.drivers.camera import FileSource  # noqa: E402
from helm.perception.camera import CameraModel  # noqa: E402
from helm.perception.detector import CLASS_NAMES, CameraDetector  # noqa: E402
from helm.types import Color, Kind, Light, Shape  # noqa: E402


def class_of(kind, color=Color.UNKNOWN, shape=Shape.NONE, lit=True, number=None):
    """Class name, or None when an attribute the class needs is not known."""
    name = {Kind.BUOY: f'buoy_{color.value}', Kind.BEACON: f'beacon_{color.value if lit else "off"}',
            Kind.VESSEL: f'vessel_{color.value}_{shape.value}', Kind.DOCK: f'dock_{number}', Kind.LIGHT: f'light_{color.value}'}.get(kind)
    return name if name in CLASS_NAMES else None


def write(out: Path, stem: str, img, boxes) -> None:
    """boxes: (class name, (x0, y0, x1, y1) in pixels)"""
    h, w = img.shape[:2]
    lines = []
    for name, b in boxes:
        x0, x1 = np.clip((b[0], b[2]), 0, w); y0, y1 = np.clip((b[1], b[3]), 0, h)
        if x1 - x0 >= 3 and y1 - y0 >= 3:
            lines.append(f'{CLASS_NAMES.index(name)} {(x0 + x1) / 2 / w:.6f} {(y0 + y1) / 2 / h:.6f} {(x1 - x0) / w:.6f} {(y1 - y0) / h:.6f}')
    for d in ('images', 'labels'):
        (out / d).mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out / 'images' / f'{stem}.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    (out / 'labels' / f'{stem}.txt').write_text('\n'.join(lines) + ('\n' if lines else ''))


def autolabel(rec: Path, out: Path, cfg: dict, every: int = 1) -> Counter:
    src, seen, n, hold = FileSource(rec), Counter(), 0, {}
    class Tap:
        def read(self): hold['f'] = src.read(); return hold['f']
    det = CameraDetector(Tap(), CameraModel.from_config(cfg.get('camera') or {}), cfg)
    while not src.done:
        dets, f = det.poll(), hold['f']
        if f is None:
            break
        n += 1
        if n % every:
            continue
        boxes = []
        for d in dets:
            name = class_of(d.kind, d.color, d.shape, d.light != Light.OFF, d.slip)
            seen[name or f'(incomplete {d.kind.value})'] += 1
            if name:
                boxes.append((name, d.bbox))
        write(out, f'{rec.name}__{f.seq:06d}', f.image, boxes)
    return seen


def synth(n: int, out: Path, cfg: dict, seed: int = 0) -> Counter:
    from helm.perception.synth import PRESETS, Renderer, random_light, random_scene
    ren, rng, seen = Renderer(CameraModel.from_config(cfg.get('camera') or {})), np.random.default_rng(seed), Counter()
    ren.rng = rng
    for i in range(n):
        img, truth = ren.render(random_scene(rng), random_light(rng, list(PRESETS)[i % len(PRESETS)]), rng.normal(0, .035), rng.normal(0, .022))
        boxes = []
        for t in truth:
            o = t['obj']
            if (name := class_of(o.kind, o.color, o.shape, o.lit, o.number)):
                boxes.append((name, t['bbox'])); seen[name] += 1
        write(out, f'synth{seed}__{i:06d}', img, boxes)
    return seen


def split(ds: Path, val: float, seed: int = 0) -> tuple[list, list]:
    """Neighbouring frames are near copies, so a random split by frame would test on the training data."""
    groups = sorted({p.stem.split('__')[0] for p in (ds / 'images').glob('*.jpg')})
    real = [g for g in groups if not g.startswith('synth')]
    if len(real) < 2:
        print('WARNING: fewer than two real recordings; validation figures will say nothing about the water', file=sys.stderr)
    pool = real if len(real) > 1 else groups
    random.Random(seed).shuffle(pool)
    held = set(pool[:max(1, round(val * len(pool)))]) if len(pool) > 1 else set()
    parts = {'train': [], 'val': []}
    for p in sorted((ds / 'images').glob('*.jpg')):
        parts['val' if p.stem.split('__')[0] in held else 'train'].append(f'./images/{p.name}')
    for k, v in parts.items():
        (ds / f'{k}.txt').write_text('\n'.join(v) + '\n')
    (ds / 'data.yaml').write_text(yaml.safe_dump({'path': str(ds.resolve()), 'train': 'train.txt', 'val': 'val.txt',
                                                  'names': dict(enumerate(CLASS_NAMES))}, sort_keys=False))
    return parts['train'], parts['val']


def check(ds: Path) -> tuple[Counter, list[str]]:
    seen, bad = Counter(), []
    for p in sorted((ds / 'images').glob('*.jpg')):
        lab = ds / 'labels' / f'{p.stem}.txt'
        if not lab.exists():
            bad.append(f'{p.name}: no label file (an empty one means "nothing in view")')
            continue
        for i, line in enumerate(lab.read_text().splitlines(), 1):
            try:
                c, x, y, w, h = line.split()
                c, x, y, w, h = int(c), *map(float, (x, y, w, h))
                seen[CLASS_NAMES[c]] += 1
                if c < 0 or not (0 < w <= 1 and 0 < h <= 1 and -1e-3 <= x - w / 2 and x + w / 2 <= 1.001 and -1e-3 <= y - h / 2 and y + h / 2 <= 1.001):
                    bad.append(f'{lab.name}:{i}: box outside the image')
            except (ValueError, IndexError):
                bad.append(f'{lab.name}:{i}: cannot read "{line}"')
    return seen, bad


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('do', choices=('autolabel', 'synth', 'split', 'check')); ap.add_argument('path', nargs='?', type=Path)
    ap.add_argument('--out', type=Path); ap.add_argument('--n', type=int, default=200); ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--val', type=float, default=.2); ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--config', default='config/perception.yaml')
    a = ap.parse_args()
    if (a.do in ('autolabel', 'synth') and a.out is None) or (a.do != 'synth' and a.path is None):
        ap.error('missing path or --out')
    cfg = yaml.safe_load(open(a.config))
    if a.do == 'autolabel':
        print(*(f'{k:28s}{v}' for k, v in autolabel(a.path, a.out, cfg, a.every).most_common()), sep='\n')
        print('These are proposals. Correct every image in a label editor before training, or the network learns the mistakes.')
    elif a.do == 'synth':
        print(*(f'{k:28s}{v}' for k, v in synth(a.n, a.out, cfg, a.seed).most_common()), sep='\n')
    elif a.do == 'split':
        t, v = split(a.path, a.val, a.seed)
        print(f'{len(t)} training images, {len(v)} validation images, {a.path / "data.yaml"}')
    else:
        seen, bad = check(a.path)
        print(*(f'{k:28s}{seen[k]}' + ('   <- fewer than 100' if seen[k] < 100 else '') for k in CLASS_NAMES), sep='\n')
        print(*(bad or ['no broken labels']), sep='\n')
        raise SystemExit(bool(bad))


if __name__ == '__main__':
    main()
