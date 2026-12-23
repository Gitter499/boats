"""What the simulated camera (sim/sensors.py) needs to know about the real detector and its own test does not say, on rendered scenes:

repeat  five frames of one scene, 0.4 s apart: does a miss or a range error stay, or is it new in every frame?
close   a vessel 1.0 to 3.2 m away: from how near does it no longer fit the picture?
angle   a vessel turned from broadside to end-on: when do its sail, and the vessel itself, disappear?

    python -m sim.probe_detector            # about 1.5 h on one core; writes sim/results/detector_probe.md and .json
"""
from __future__ import annotations
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from helm.perception.camera import CameraModel
from helm.perception.detector import make_backend
from helm.perception.evaluate import match
from helm.perception.synth import PRESETS, Obj, Renderer, random_light, random_scene, to_level
from helm.types import Color, Kind, Shape

LIGHTS = list(PRESETS)
SAILS = (Shape.CRUCIFORM, Shape.CIRCLE, Shape.SQUARE, Shape.TRIANGLE)
HULLS = (Color.YELLOW, Color.ORANGE, Color.BLACK)


class Probe:
    def __init__(self):
        self.cam = CameraModel.from_config({'width': 1920, 'height': 1200})
        self.detector = make_backend(self.cam)

    def frame(self, seed: tuple, objs, i: int, t: float = 0.0, **kw):
        rng = np.random.default_rng((*seed, int(10 * t)))
        ren = Renderer(self.cam)
        ren.rng = rng
        att = rng.normal(0, 0.03), rng.normal(0, 0.015)
        light = random_light(np.random.default_rng(seed), LIGHTS[i % len(LIGHTS)])
        img, truth = ren.render(objs, light, *att, t=t, **kw)
        return self.detector.detect(img, 0.0, att[0] + rng.normal(0, 0.01), att[1] + rng.normal(0, 0.01), 0.012), truth

    def repeat(self, n: int = 48):
        for i in range(n):
            objs = random_scene(np.random.default_rng((555, i)))
            for k in range(5):
                now = to_level(objs, 0.25 * k, 0.0, 0.02 * k)
                dets, truth = self.frame((555, i), now, i, 0.4 * k, backdrop_seed=i)
                pairs, missed, _ = match(dets, [q for q in truth if q['obj'].kind != Kind.UNKNOWN])
                for q, d in [*pairs, *((q, None) for q in missed)]:
                    yield {'s': i, 'k': k, 'o': q['obj'].name, 'kind': q['obj'].kind.value, 'R': q['range'], 'hit': d is not None, 'e': d and d.range / q['range'] - 1}

    def _vessel(self, seed: tuple, i: int, r: float, yaw: float) -> dict:
        rng = np.random.default_rng(seed)
        y = float(rng.uniform(-0.12, 0.12))
        o = Obj(Kind.VESSEL, r, y, HULLS[i % 3], SAILS[i // 3 % 4], yaw=math.atan2(y, r) + math.pi / 2 + yaw * float(rng.choice([-1, 1])), size=float(rng.uniform(0.65, 0.85)))
        d = next((d for d in self.frame(seed, [o], i)[0] if d.kind == Kind.VESSEL), None)
        return {'seen': d is not None, 'e': d and d.range - math.hypot(r, y), 'sail': d is not None and d.shape == o.shape}

    def close(self, n: int = 12):
        for i in range(n):
            for r in (1.0, 1.15, 1.3, 1.6, 2.0, 2.5, 3.2):
                yield {'r': r, **self._vessel((777, i, int(100 * r)), i, r, math.radians(5 * (i % 3)))}

    def angle(self, n: int = 6):
        for i in range(n):
            for off in range(0, 91, 10):
                for r in (3.0, 6.0, 10.0):
                    yield {'r': r, 'off': off, **self._vessel((999, i, off, int(r)), i, r, math.radians(off))}


def report(rows: dict) -> str:
    rms = lambda v: math.sqrt(np.mean(np.square(v))) if len(v) else math.nan
    out = ['# What stays from frame to frame, and what is out of sight', '', 'Written by `python -m sim.probe_detector`: the detector of helm/perception on rendered '
           'scenes. An upper bound, like helm/perception/results/detector.md. sim.detector in config/roboboat.yaml follows it.', '',
           f"Samples: {len({r['s'] for r in rows.get('repeat', [])})} scenes, {len(rows.get('close', []))} close views, {len(rows.get('angle', []))} turned views. "
           'The full set is 48, 84 and 180; a smaller one is a first look, not a statistic.', '']
    if rows.get('repeat'):
        out += ['## Five frames of one scene, 0.4 s apart', '', '| object | looks | missed | missed again after a miss | range error rms between objects | within one object |', '|---|---|---|---|---|---|']
        for kind in ('buoy', 'beacon', 'vessel', 'dock'):
            by = defaultdict(dict)
            for r in rows['repeat']:
                if r['kind'] == kind:
                    by[r['s'], r['o']][r['k']] = r
            looks = [r for h in by.values() for r in h.values()]
            again = [not h[k + 1]['hit'] for h in by.values() for k in range(4) if k in h and k + 1 in h and not h[k]['hit']]
            e = [v for h in by.values() if len(v := [r['e'] for r in h.values() if r['hit']]) >= 4]
            if looks:
                out.append(f"| {kind} | {len(looks)} | {np.mean([not r['hit'] for r in looks]):.2f} | {f'{np.mean(again):.2f} of {len(again)}' if again else '–'} | "
                           f"{100 * rms([np.mean(v) for v in e]):.1f} % | {100 * rms([np.std(v, ddof=1) for v in e]):.1f} % |")
    if rows.get('close'):
        out += ['', '## Vessel seen from the side, close', '', '| camera to middle of vessel m | views | seen | mean range error m | rms m |', '|---|---|---|---|---|']
        for r in sorted({q['r'] for q in rows['close']}):
            v = [q for q in rows['close'] if q['r'] == r]
            e = [q['e'] for q in v if q['seen']]
            out.append(f"| {r:g} | {len(v)} | {np.mean([q['seen'] for q in v]):.2f} | " + (f'{np.mean(e):+.2f} | {rms(e):.2f} |' if e else '– | – |'))
    if rows.get('angle'):
        dist = sorted({q['r'] for q in rows['angle']})
        out += ['', '## Vessel turned away from broadside: seen / sail read', '', '| degrees | ' + ' | '.join(f'{r:g} m' for r in dist) + ' |', '|---|' + '---|' * len(dist)]
        for off in sorted({q['off'] for q in rows['angle']}):
            cell = lambda v: f"{np.mean([q['seen'] for q in v]):.2f} / {np.mean([q['sail'] for q in v]):.2f}" if v else '–'
            out.append(f'| {off} | ' + ' | '.join(cell([q for q in rows['angle'] if (q['off'], q['r']) == (off, r)]) for r in dist) + ' |')
    return '\n'.join(out) + '\n'


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--only', nargs='+', default=['repeat', 'close', 'angle'], choices=['repeat', 'close', 'angle'])
    p.add_argument('--out', type=Path, default=Path(__file__).parent / 'results' / 'detector_probe')
    a = p.parse_args(argv)
    cv2.setNumThreads(1)
    probe, js = Probe(), a.out.with_suffix('.json')
    rows = json.loads(js.read_text()) if js.exists() else {}         # parts that are not run again keep their numbers
    for part in a.only:
        rows[part] = list(getattr(probe, part)())
        js.parent.mkdir(parents=True, exist_ok=True)
        js.write_text(json.dumps(rows))
        a.out.with_suffix('.md').write_text(report(rows))
    print(report(rows))


if __name__ == '__main__':
    main()
