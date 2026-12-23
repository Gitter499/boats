"""Scores the detector against rendered scenes. `python -m helm.perception.evaluate --write` rewrites helm/perception/results/."""
from __future__ import annotations
import argparse
import json
import math
import pickle
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from helm.types import Color, Kind, Shape
from helm.perception.camera import CameraModel
from helm.perception.detector import annotate, make_backend
from helm.perception.synth import PRESETS, Obj, Renderer, random_light, random_scene
from helm.perception.tracker import wrap

BINS = ((2, 4), (4, 7), (7, 10), (10, 13), (13, 16))
SIGMA_ATT = 0.010                                    # rad, attitude error handed to the detector


def match(dets, truth) -> tuple[list[tuple], list, list]:
    """Greedy by angle. A match needs the right kind, 2.5 deg of bearing (more for wide objects) and 35 % of range."""
    pairs, free = [], list(dets)
    for k in truth:
        o = k['obj']
        half = {Kind.VESSEL: .6, Kind.DOCK: .3}.get(o.kind, .15) / k['range']
        ok = [d for d in free if d.kind == o.kind and abs(wrap(d.bearing - k['bearing'])) < .044 + half
              and abs(d.range - k['range']) < .35 * k['range'] + .3]
        if ok:
            d = min(ok, key=lambda d: abs(wrap(d.bearing - k['bearing'])) + .1 * abs(math.log(d.range / k['range'])))
            free.remove(d)
            pairs.append((k, d))
    hit = [id(k) for k, _ in pairs]
    return pairs, [k for k in truth if id(k) not in hit], free


def _render(job) -> tuple:
    cam, seed, preset, n = job
    cv2.setNumThreads(1)
    rng = np.random.default_rng((seed, list(PRESETS).index(preset), n))
    ren = _render.cache.setdefault(id(type(cam)), Renderer(cam))
    ren.rng = rng
    roll, pitch = rng.normal(0, .035), rng.normal(0, .022)
    img, truth = ren.render(random_scene(rng), random_light(rng, preset), roll, pitch)
    att = roll + rng.normal(0, SIGMA_ATT), pitch + rng.normal(0, SIGMA_ATT)      # what the autopilot would report
    return preset, n, cv2.imencode('.png', img, [cv2.IMWRITE_PNG_COMPRESSION, 1])[1], truth, att


_render.cache = {}


def dataset(cam, scenes_per_light: int = 25, seed: int = 0, workers: int = 2) -> list[tuple]:
    jobs = [(cam, seed, p, n) for p in PRESETS for n in range(scenes_per_light)]
    if workers < 2:
        return [_render(j) for j in jobs]
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(_render, jobs, chunksize=4))


def run(backend, data, keep=(), att_known: bool = True) -> tuple[list[dict], list[dict], dict]:
    """-> one row per truth object, one row per false detection, and timing/images."""
    rows, false, extra = [], [], {'ms': [], 'images': []}
    for preset, n, png, truth, att in data:
        img = cv2.imdecode(png, 1)
        t0 = time.thread_time()
        dets = backend.detect(img, 0.0, *(att if att_known else (0.0, 0.0)), .012 if att_known else .030)
        extra['ms'].append(1e3 * (time.thread_time() - t0))
        pairs, missed, free = match(dets, [k for k in truth if k['obj'].kind != Kind.UNKNOWN])
        junk = [k for k in truth if k['obj'].kind == Kind.UNKNOWN]
        for k, d in [*pairs, *((k, None) for k in missed)]:
            o = k['obj']
            r = dict(light=preset, scene=n, kind=o.kind.value, range=k['range'], hit=d is not None, color=o.color.value,
                     shape=o.shape.value, number=o.number, size=o.size)
            if d:
                r.update(range_err=d.range - k['range'], z=(d.range - k['range']) / d.range_sigma,
                         bearing_err=wrap(d.bearing - k['bearing']), got_color=d.color.value, got_shape=d.shape.value,
                         got_slip=d.slip, conf=d.conf)
                if o.kind == Kind.DOCK:                             # lamp and window of the slip, None = not reported
                    part = lambda kind: next((q for q in dets if q.kind == kind and abs(wrap(q.bearing - k['bearing'])) < .35 / k['range']), None)
                    lamp, win = part(Kind.BEACON), part(Kind.LIGHT)
                    r.update(lamp=o.color.value if o.lit else 'black', got_lamp=lamp and lamp.color.value, windows=o.name == 'windows' or o.window is not None,
                             window=o.window.value if o.window else 'black', got_window=win and win.color.value)
            rows.append(r)
        edge = [k['obj'] for k in truth]
        for d in free:
            near_junk = any(abs(wrap(d.bearing - k['bearing'])) < .06 for k in junk)
            partner = d.kind in (Kind.BEACON, Kind.LIGHT) and any(o.kind == Kind.DOCK and
                                                                   abs(wrap(d.bearing - math.atan2(o.y, o.x))) < .12 for o in edge)
            on_object = [o for o in edge if abs(wrap(d.bearing - math.atan2(o.y, o.x))) < .05 + .6 / math.hypot(o.x, o.y)]
            false.append(dict(light=preset, scene=n, kind=d.kind.value, color=d.color.value, range=d.range, conf=d.conf,
                              cls='dock part' if partner else 'junk' if near_junk else 'wrong kind/range' if on_object else 'ghost'))
        if (preset, n) in keep:
            extra['images'].append((f'{preset}_{n}', annotate(img, dets)))
    return rows, false, extra


def rate(rows, key='hit'):
    return float(np.mean([r[key] for r in rows])) if rows else float('nan')


def summary(rows, false, ms, frames) -> dict:
    hits = [r for r in rows if r['hit']]
    bad = [f for f in false if f['cls'] not in ('dock part', 'junk')]
    def group(sel):
        g = [r for r in rows if sel(r)]
        h = [r for r in g if r['hit']]
        c = [r for r in h if r['kind'] != 'dock' and r['color'] != 'orange']
        s = [r for r in h if r['kind'] == 'vessel']
        q = lambda v, p: float(np.percentile(v, p)) if v else None
        return dict(n=len(g), recall=rate(g), color_acc=float(np.mean([r['color'] == r['got_color'] for r in c])) if c else None,
                    range_rel_rms=float(np.sqrt(np.mean([(r['range_err'] / r['range']) ** 2 for r in h]))) if h else None,
                    range_abs_p90=q([abs(r['range_err']) for r in h], 90),
                    shape_read=float(np.mean([r['got_shape'] != 'none' for r in s])) if s else None,
                    shape_acc=float(np.mean([r['got_shape'] == r['shape'] for r in s if r['got_shape'] != 'none']))
                    if any(r['got_shape'] != 'none' for r in s) else None)
    docks = [r for r in hits if r['kind'] == 'dock']
    def part(key, sel):
        g = [r for r in docks if sel(r)]
        got = [r for r in g if r['got_' + key]]
        return dict(n=len(g), read=len(got) / max(len(g), 1), acc=float(np.mean([r['got_' + key] == r[key] for r in got])) if got else None)
    return dict(
        frames=frames, objects=len(rows), lamp=part('lamp', lambda r: True), window=part('window', lambda r: r['windows']), recall=rate(rows), precision=len(hits) / max(len(hits) + len(bad), 1),
        false_per_frame=len(bad) / frames, ghosts_per_frame=sum(f['cls'] == 'ghost' for f in bad) / frames,
        by_kind={k: group(lambda r: r['kind'] == k) for k in ('buoy', 'beacon', 'vessel', 'dock')},
        by_range={f'{a}-{b} m': {k: group(lambda r: r['kind'] == k and a <= r['range'] < b) for k in ('buoy', 'beacon', 'vessel', 'dock')}
                  for a, b in BINS},
        by_light={p: {**group(lambda r: r['light'] == p), 'false_per_frame': sum(f['light'] == p for f in bad) / (frames / len(PRESETS))}
                  for p in PRESETS},
        slip=dict(read=float(np.mean([r['got_slip'] is not None for r in docks])) if docks else None,
                  acc=float(np.mean([r['got_slip'] == r['number'] for r in docks if r['got_slip']])) if docks else None),
        range_z_rms=float(np.sqrt(np.mean([r['z'] ** 2 for r in hits]))), bearing_err_rms_deg=math.degrees(
            np.sqrt(np.mean([r['bearing_err'] ** 2 for r in hits]))),
        ms_median=float(np.median(ms)), ms_p95=float(np.percentile(ms, 95)))


def close_up(cam, task: str, n: int, seed: int) -> list[tuple]:
    """What the boat looks at while it works, which random scenes hardly contain. 'docked': the banner 1.4-2 m away with the window
    red, blue or dark. 'delivery': a vessel 1.7-3.6 m away, side on. -> [(light, object, png, believed attitude)]"""
    rng, ren, out = np.random.default_rng(seed), Renderer(cam), []
    for i in range(n):
        light, side = list(PRESETS)[i % len(PRESETS)], rng.uniform(-.18, .18)
        if task == 'docked':
            r, state = rng.uniform(1.4, 2.0), (None, Color.RED, Color.BLUE)[i % 3]
            o = Obj(Kind.DOCK, r, side, (Color.GREEN, Color.RED)[rng.integers(2)], lit=True, number=int(rng.integers(1, 4)),
                    yaw=math.pi + rng.uniform(-.12, .12), window=state, name='windows')
        else:
            r = rng.uniform(1.7, 3.6)
            o = Obj(Kind.VESSEL, r, side * r, (Color.YELLOW, Color.ORANGE, Color.BLACK)[i % 3],
                    (Shape.CRUCIFORM, Shape.CIRCLE, Shape.SQUARE, Shape.TRIANGLE)[i % 4], yaw=rng.choice([-1, 1]) * math.pi / 2 + rng.uniform(-.7, .7))
        att = rng.normal(0, .03), rng.normal(0, .015)
        ren.rng = np.random.default_rng((seed, i))
        img, _ = ren.render([o], PRESETS[light], *att)
        out.append((light, o, cv2.imencode('.png', img)[1], (att[0] + rng.normal(0, .01), att[1] + rng.normal(0, .01))))
    return out


def score_close_up(backend, task: str, data) -> dict:
    """right: exactly one report with the right state (docked) or hull, symbol and range within 25 % (delivery).
    wrong: a report that would mislead the mission. The rest is 'not seen in this frame'."""
    right = wrong = 0
    err = []
    for _, o, png, att in data:
        dets = backend.detect(cv2.imdecode(png, 1), 0.0, *att, .012)
        r = math.hypot(o.x, o.y)
        if task == 'docked':
            got = [d for d in dets if d.kind == Kind.LIGHT]
            ok = len(got) == 1 and got[0].color == (o.window or Color.BLACK)
            bad = any(d.color != (o.window or Color.BLACK) for d in got)
        else:
            got = [d for d in dets if d.kind == Kind.VESSEL and abs(wrap(d.bearing - math.atan2(o.y, o.x))) < .15]
            ok = len(got) == 1 and (got[0].color, got[0].shape) == (o.color, o.shape) and abs(got[0].range - r) < .25 * r
            bad = any(d.color != o.color or d.shape not in (o.shape, Shape.NONE) for d in got)
        right, wrong = right + ok, wrong + bad
        err += [d.range - r for d in got[:1]]
    return dict(frames=len(data), right=right, wrong=wrong, range_rms_m=float(np.sqrt(np.mean(np.square(err)))))


def _wb(img):
    return np.clip(img * np.array([.88, 1.0, 1.12]), 0, 255).astype(np.uint8)


def _noise(img):
    return np.clip(img + np.random.default_rng(0).normal(0, 8, img.shape), 0, 255).astype(np.uint8)


# what the renderer gets right by construction and the lake will not: (image change, attitude known, mount height error [m])
STRESS = {
    'as rendered': (None, True, 0.0),
    'white balance 12 % off': (_wb, True, 0.0),
    'soft lens, 1.5 px blur': (lambda im: cv2.GaussianBlur(im, (0, 0), 1.5), True, 0.0),
    'JPEG quality 50': (lambda im: cv2.imdecode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 50])[1], 1), True, 0.0),
    'sensor noise 8/255': (_noise, True, 0.0),
    'no attitude data': (None, False, 0.0),
    'boat floats 5 cm deeper': (None, True, .05),
}


def stress(cam, data) -> dict:
    out = {}
    for name, (f, att_known, dz) in STRESS.items():
        c = CameraModel(cam.fx, cam.fy, cam.cx, cam.cy, cam.width, cam.height, cam.dist, (*cam.mount[:2], cam.mount[2] + dz), cam.tilt)
        b = make_backend(c)
        d = data if f is None else [(p, n, cv2.imencode('.png', f(cv2.imdecode(png, 1)), [cv2.IMWRITE_PNG_COMPRESSION, 1])[1], t, a)
                                    for p, n, png, t, a in data]
        rows, false, ex = run(b, d, att_known=att_known)
        s = summary(rows, false, ex['ms'], len(data))
        hit = [r for r in rows if r['hit']]
        near = [r for r in rows if r['range'] < 10]
        out[name] = dict(recall=s['recall'], recall_10m=rate(near), precision=s['precision'],
                         color_acc=float(np.mean([r['color'] == r['got_color'] for r in hit if r['kind'] != 'dock' and r['color'] != 'orange'])),
                         range_bias=float(np.mean([r['range_err'] / r['range'] for r in hit])),
                         range_rel_rms=float(np.sqrt(np.mean([(r['range_err'] / r['range']) ** 2 for r in hit]))))
    return out


def bench(backend, data, repeats: int = 7) -> dict:
    """CPU time of one thread per frame. Best of several runs, so that other programs on the machine do not count."""
    imgs = [(cv2.imdecode(png, 1), att) for _, _, png, _, att in data]
    best = np.full(len(imgs), np.inf)
    for _ in range(repeats):
        for i, (im, att) in enumerate(imgs):
            t0 = time.thread_time()
            backend.detect(im, 0.0, *att, .012)
            best[i] = min(best[i], 1e3 * (time.thread_time() - t0))
    return dict(median=float(np.median(best)), p95=float(np.percentile(best, 95)), frames=len(imgs))


def report(r: dict) -> str:
    f = lambda v, d=2: '–' if v is None or v != v else f'{v:.{d}f}'
    s, L = r['summary'], []
    L += ['# Detector on rendered scenes', '',
          f"{r['camera']}, {s['frames']} frames, {s['objects']} objects between 2 and 16 m, seed {r['seed']}. Seeds 0, 7 and 21 were used for tuning; any other seed is unseen. "
          'Written by `python -m helm.perception.evaluate --write`.', '',
          '**These figures are an upper bound.** The renderer and the detector were written by the same author from the same rule book. '
          'Real water, real paint, real people on the shore and lens dirt will cost recall and precision. Nothing here has seen a real photo.', '',
          f"Recall {f(s['recall'])}, precision {f(s['precision'])}, {f(s['false_per_frame'])} false detections per frame. "
          f"Bearing error {f(s['bearing_err_rms_deg'])} deg rms. Range error divided by the reported sigma: {f(s['range_z_rms'])} rms (1 is ideal).", '',
          '| object | n | recall | colour right | range error rms | sail read / right |', '|---|---|---|---|---|---|']
    L += [f"| {k} | {g['n']} | {f(g['recall'])} | {f(g['color_acc'])} | {f(100 * (g['range_rel_rms'] or float('nan')), 0)} % | "
          + (f"{f(g['shape_read'])} / {f(g['shape_acc'])} |" if k == 'vessel' else '– |') for k, g in s['by_kind'].items()]
    L += ['', f"Slip number read on {f(s['slip']['read'])} of the docks found, right {f(s['slip']['acc'])}. "
          f"Slip lamp reported for {f(s['lamp']['read'])}, state right {f(s['lamp']['acc'])}. Window state (red, blue or dark) reported for "
          f"{f(s['window']['read'])} of {s['window']['n']}, right {f(s['window']['acc'])}.",
          'Lamps and windows of a dock, and floating junk reported as an obstacle, are not counted as false detections.', '',
          '| range | buoy | beacon | vessel | dock |', '|---|---|---|---|---|']
    L += [f'| {k} | ' + ' | '.join(f(g['recall']) for g in row.values()) + ' |' for k, row in s['by_range'].items()]
    L += ['', '| light | recall | colour right | range error rms | false per frame |', '|---|---|---|---|---|']
    L += [f"| {k.replace('_', ' ')} | {f(g['recall'])} | {f(g['color_acc'])} | {f(100 * g['range_rel_rms'], 0)} % | {f(g['false_per_frame'])} |"
          for k, g in s['by_light'].items()]
    c = r['close_up']
    L += ['', '## At work', '', '| view | frames | right | misleading | range error rms |', '|---|---|---|---|---|']
    L += [f"| {name} | {c[k]['frames']} | {c[k]['right']} | {c[k]['wrong']} | {f(c[k]['range_rms_m'])} m |" for k, name in
          (('docked', 'in the slip, 1.4-2 m: window red, blue or dark'), ('delivery', 'vessel at 1.7-3.6 m: hull colour, symbol, range'))]
    L += ['', f"## Same detector, spoilt input ({r['stress_frames']} frames)", '',
          '| change | recall | recall to 10 m | precision | colour right | range bias | range error rms |', '|---|---|---|---|---|---|---|']
    L += [f"| {k} | {f(g['recall'])} | {f(g['recall_10m'])} | {f(g['precision'])} | {f(g['color_acc'])} | {f(100 * g['range_bias'], 0)} % | "
          f"{f(100 * g['range_rel_rms'], 0)} % |" for k, g in r['stress'].items()]
    L += ['', '## Time per frame', '', f"One thread of `{r['cpu']}`, best of 7 runs: " + ', '.join(
        f"{k}: median {f(b['median'], 0)} ms, 95 % {f(b['p95'], 0)} ms" for k, b in r['bench'].items()) + '. '
        'The Raspberry Pi 5 has not been measured; run `python -m helm.perception.evaluate --bench` on it.', '',
        '## Needed from the water before these numbers mean anything', '',
        '- 1000 or more frames with the race camera at its real mount height, from `tools/` recording, in sun, overcast, low sun and rain.',
        '- Every object at 2, 4, 8, 12 and 16 m with a taped or RTK range: balls, beacon floats lit and dark, vessel, dock banner.',
        '- Real sizes: lamp length and height, symbol height, sail height, banner height, window size. The config marks them MEASURE ON SITE.',
        '- The lamps through the race exposure, flashing, to check hue and clipping; the docked view of the window, burning and dark.',
        '- An hour of shore, people, tents and other boats with none of our objects, for the false alarm rate.',
        '- Roll and pitch logged with the frames.', '']
    return '\n'.join(L)


def write_results(cam, data, seed: int, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    backend = make_backend(cam)
    keep = {('noon', 0), ('into_sun', 1), ('dusk', 3)}
    rows, false, ex = run(backend, data, keep)
    some = data[::3]
    half = cam.scaled(2 / 3)
    small = [(p, n, cv2.imencode('.png', cv2.resize(cv2.imdecode(png, 1), (half.width, half.height), interpolation=cv2.INTER_AREA))[1], t, a)
             for p, n, png, t, a in data[::5]]
    cpu = next((l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')), '?')
    near = {t: score_close_up(backend, t, close_up(cam, t, 48, seed)) for t in ('docked', 'delivery')}
    r = dict(close_up=near, camera=f'{cam.width}x{cam.height}, {math.degrees(2 * math.atan(cam.width / 2 / cam.fx)):.0f} deg', seed=seed, cpu=cpu,
             summary=summary(rows, false, ex['ms'], len(data)), stress=stress(cam, some), stress_frames=len(some),
             bench={f'{cam.width}x{cam.height}': bench(backend, data[::5]), f'{half.width}x{half.height}': bench(make_backend(half), small)})
    (out / 'detector.json').write_text(json.dumps(r, indent=1))
    (out / 'detector.md').write_text(report(r))
    for name, im in ex['images']:
        cv2.imwrite(str(out / f'{name}.png'), cv2.resize(im, None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA))
    return r


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('-n', type=int, default=15, help='scenes per lighting condition')
    ap.add_argument('--seed', type=int, default=33, help='0, 7 and 21 were used for tuning')
    ap.add_argument('--camera', default='1920x1200', help='WxH; the field of view stays 85 deg')
    ap.add_argument('--cache', type=Path, help='directory to keep rendered scenes in between runs')
    ap.add_argument('--dump', type=Path, help='write one row per object and per false detection')
    ap.add_argument('--bench', action='store_true', help='time per frame only, on 8 scenes')
    ap.add_argument('--write', action='store_true', help='full report into helm/perception/results/')
    a = ap.parse_args()
    cv2.setNumThreads(1)
    w, h = map(int, a.camera.split('x'))
    cam = CameraModel.from_config({'width': w, 'height': h})
    cache = a.cache and a.cache / f'scenes_{a.camera}_{a.n}_{a.seed}.pkl'
    data = pickle.loads(cache.read_bytes()) if cache and cache.exists() else dataset(cam, a.n, a.seed)
    if cache and not cache.exists():
        cache.write_bytes(pickle.dumps(data))
    if a.bench:
        print(bench(make_backend(cam), data[::max(len(data) // 8, 1)]))
    elif a.write:
        print(report(write_results(cam, data, a.seed, Path(__file__).parent / 'results')))
    else:
        rows, false, ex = run(make_backend(cam), data)
        s = summary(rows, false, ex['ms'], len(data))
        f3 = lambda v: '  -  ' if v is None or v != v else f'{v:5.2f}'
        print('recall %.3f precision %.3f false/frame %.3f ghosts/frame %.3f  range z rms %.2f bearing rms %.2f deg  %.1f ms (p95 %.1f)' % tuple(
            s[k] for k in ('recall', 'precision', 'false_per_frame', 'ghosts_per_frame', 'range_z_rms', 'bearing_err_rms_deg', 'ms_median', 'ms_p95')),
            'slip', s['slip'], 'lamp', s['lamp'], 'window', s['window'])
        for table in (s['by_kind'], s['by_light']):
            for k, g in table.items():
                print(f"{k:15s} n={g['n']:4d} recall {f3(g['recall'])} colour {f3(g['color_acc'])} range rms {f3(g['range_rel_rms'])} "
                      f"shape read {f3(g['shape_read'])} acc {f3(g['shape_acc'])} fp {f3(g.get('false_per_frame'))}")
        for k, row in s['by_range'].items():
            print(f'{k:9s}', '  '.join(f"{q} {f3(g['recall'])}/{f3(g['color_acc'])}/{f3(g['range_rel_rms'])} (n={g['n']})" for q, g in row.items()))
        c = defaultdict(int)
        for f in false:
            c[f['cls'], f['kind'], f['color']] += 1
        print(sorted(c.items(), key=lambda kv: -kv[1])[:16])
        if a.dump:
            a.dump.write_text(json.dumps(dict(rows=rows, false=false)))
