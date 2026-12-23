"""Colour thresholds from recorded frames. Run from software/.

  python tools/tune_hsv.py suggest frames_dir --boxes boxes.csv      -> `hue:` block for config/perception.yaml
  python tools/tune_hsv.py suggest frames_dir --pick                 draw the boxes with the mouse (needs a display)
  python tools/tune_hsv.py show frames_dir --out sheet.png           every pixel painted with the class the detector sees

boxes.csv: file,color,x,y,w,h. Put each box inside one coloured object, well away from its edge, and give one row
`water` per frame. Take frames from every hour and sky you have; thresholds from a single afternoon do not hold.
"""
from __future__ import annotations
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from helm.perception.detector import DEFAULTS, HUES, build_lut, merged  # noqa: E402

INK = {'red': (0, 0, 255), 'orange': (0, 140, 255), 'yellow': (0, 255, 255), 'green': (0, 255, 0), 'blue': (255, 60, 0)}


def images(folder) -> list[Path]:
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png'))


def classify(img, lut) -> np.ndarray:
    soft = cv2.blur(img, (3, 3))
    return lut[cv2.cvtColor(soft, cv2.COLOR_BGR2BGR565).view(np.uint16)[..., 0]]


def pixels(folder, boxes) -> dict[str, np.ndarray]:
    out = defaultdict(list)
    for b in boxes:
        img = cv2.imread(str(Path(folder) / b['file']))
        x, y, w, h = (int(float(b[k])) for k in 'xywh')
        if img is None or w < 1 or h < 1:
            raise SystemExit(f"cannot use box {b}")
        hsv = cv2.cvtColor(cv2.blur(img, (3, 3)), cv2.COLOR_BGR2HSV)[y:y + h, x:x + w].reshape(-1, 3)
        out[b['color']].append(hsv)
    return {k: np.concatenate(v) for k, v in out.items()}


def suggest(px: dict[str, np.ndarray], base: dict) -> tuple[dict, dict]:
    """Hue window = 2nd..98th percentile plus 3; saturation and value = 5th percentile minus a margin, but above the water.

    -> thresholds, and per colour the share of its own pixels accepted and of water pixels accepted.
    """
    new = {k: dict(v) for k, v in base.items()}
    water = px.get('water')
    for c, p in px.items():
        if c not in new:
            continue
        h = p[:, 0].astype(int)
        h = (h + 90) % 180 if c == 'red' else h                     # red straddles 0
        lo, hi = np.percentile(h, 2) - 3, np.percentile(h, 98) + 3
        s, v = np.percentile(p[:, 1], 5) - 15, np.percentile(p[:, 2], 5) - 15
        if water is not None:
            hw = (water[:, 0].astype(int) + 90) % 180 if c == 'red' else water[:, 0]
            near = water[(hw >= lo) & (hw <= hi)]
            if len(near) > 50:
                s = max(s, min(np.percentile(near[:, 1], 99.5) + 5, np.percentile(p[:, 1], 20)))
        lo, hi = int(lo), int(np.ceil(hi))
        rng = [[max(lo, 0), min(hi, 179)]] if c != 'red' else \
            [[0, max(hi - 90, 0)], [min(lo + 90, 179), 179]] if lo < 90 <= hi else [[lo - 90, hi - 90]] if lo >= 90 else [[lo + 90, hi + 90]]
        new[c] = {'h': rng, 's': int(np.clip(s, 40, 230)), 'v': int(np.clip(v, 20, 200))}
    order = sorted((r for r in ((c, *w) for c in new for w in new[c]['h'])), key=lambda r: r[1])
    for (a, _, ha), (b, lb, _) in zip(order, order[1:]):            # neighbours share the overlap
        if a != b and lb <= ha:
            cut = (lb + ha) // 2
            next(w for w in new[a]['h'] if w[1] == ha)[1] = cut
            next(w for w in new[b]['h'] if w[0] == lb)[0] = cut + 1
    def share(p, r):
        ok = np.zeros(len(p), bool)
        for lo, hi in r['h']:
            ok |= (p[:, 0] >= lo) & (p[:, 0] <= hi)
        return float((ok & (p[:, 1] >= r['s']) & (p[:, 2] >= r['v'])).mean())
    stats = {c: (share(px[c], new[c]), share(water, new[c]) if water is not None else float('nan')) for c in px if c in new}
    return new, stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('do', choices=('suggest', 'show')); ap.add_argument('frames')
    ap.add_argument('--boxes'); ap.add_argument('--pick', action='store_true'); ap.add_argument('--out', default='sheet.png')
    ap.add_argument('--config', default='config/perception.yaml'); ap.add_argument('--max', type=int, default=12)
    a = ap.parse_args()
    cfg = merged((yaml.safe_load(open(a.config)) or {}).get('detector'), DEFAULTS)
    if a.do == 'show':
        lut, files = build_lut(cfg['hue']), images(a.frames)
        rows = []
        for p in files[::max(len(files) // a.max, 1)][:a.max]:
            img = cv2.imread(str(p))
            cls, view = classify(img, lut), (img * .25).astype(np.uint8)
            for i, c in enumerate(HUES):
                view[cls == i + 1] = INK[c.value]
            rows.append(cv2.resize(np.hstack([img, view]), None, fx=.4, fy=.4, interpolation=cv2.INTER_AREA))
        cv2.imwrite(a.out, np.vstack(rows))
        print(f'{a.out}: {len(rows)} frames, camera image left, detector classes right')
        return
    if a.pick:
        boxes = []
        for p in images(a.frames):
            img = cv2.imread(str(p))
            while (name := input(f'{p.name}: colour to box (red orange yellow green blue water, empty = next frame): ').strip()):
                x, y, w, h = cv2.selectROI('box', img)
                boxes.append(dict(file=p.name, color=name, x=x, y=y, w=w, h=h))
        with open(a.boxes or 'boxes.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, ('file', 'color', 'x', 'y', 'w', 'h')); w.writeheader(); w.writerows(boxes)
    elif not a.boxes:
        ap.error('suggest needs --boxes or --pick')
    else:
        boxes = list(csv.DictReader(open(a.boxes, newline='')))
    new, stats = suggest(pixels(a.frames, boxes), cfg['hue'])
    for c, (own, water) in stats.items():
        note = '  <- too much water: shorten the exposure or use another camera angle' if water > .002 else '  <- misses its own pixels' if own < .8 else ''
        print(f'# {c:7s} accepts {100 * own:5.1f} % of its boxes, {100 * water:6.2f} % of water{note}')
    print(yaml.safe_dump({'hue': new}, sort_keys=False, default_flow_style=None))


if __name__ == '__main__':
    main()
