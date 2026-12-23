"""Calibration, colour tuning, dataset, replay and the ONNX decoder."""
import csv
import math

import cv2
import numpy as np
import pytest
import yaml

from helm.drivers.camera import Recorder, Frame
from helm.perception.camera import CameraModel
from helm.perception.detector import CLASS_NAMES, DEFAULTS, OnnxBackend, parse_class
from helm.perception.synth import PRESETS, Light_, Obj, Renderer
from helm.types import Color, Kind, Light, Shape
from tools import calibrate_camera as cal, dataset as ds, replay as rp, train_yolo as ty, tune_hsv as tune

SMALL = {'width': 960, 'height': 600, 'hfov_deg': 85, 'mount_z': .62}


def test_lens_calibration_recovers_a_wide_angle_lens():
    """Views of the printed board are made by warping its image through a known distorted camera."""
    K, D, size = np.array([[520.0, 0, 484], [0, 523, 296], [0, 0, 1]]), np.array([-.28, .09, .0008, -.0005, -.012]), (960, 600)
    board = cal.charuco(9, 6, .04)
    px = 50
    flat = board.generateImage((9 * px, 6 * px), marginSize=0)
    uv = np.stack(np.meshgrid(np.arange(size[0]), np.arange(size[1])), -1).reshape(-1, 1, 2).astype(np.float64)
    rays = np.column_stack([cv2.undistortPoints(uv, K, D).reshape(-1, 2), np.ones(len(uv))])
    rng, views = np.random.default_rng(3), []
    for i in range(24):
        R, _ = cv2.Rodrigues(rng.uniform(-.55, .55, 3) * (1, 1, .5))
        z = rng.uniform(.28, .55)
        c = np.array([((i % 4) - 1.5) * .30 * z, ((i // 4 % 3) - 1) * .32 * z, z])          # board centre, spread over the image
        o = c - R @ np.array([.18, .12, 0])
        s = (R[:, 2] @ o) / (rays @ R[:, 2])
        p = (rays * s[:, None] - o) @ R[:, :2] / .04 * px
        m = p.reshape(size[1], size[0], 2).astype(np.float32)
        img = cv2.remap(flat, m[..., 0] - .5, m[..., 1] - .5, cv2.INTER_AREA, borderValue=128)
        img = np.clip(cv2.GaussianBlur(img, (0, 0), .7) + rng.normal(0, 3, img.shape), 0, 255).astype(np.uint8)
        if (v := cal.corners_of(img, board)):
            views.append(v)
    assert len(views) >= 18
    r = cal.solve_lens(views, size)
    assert r['rms_px'] < .5 and r['coverage'] > .7
    assert r['fx'] == pytest.approx(520, rel=.01) and r['fy'] == pytest.approx(523, rel=.01)
    assert abs(r['cx'] - 484) < 4 and abs(r['cy'] - 296) < 4
    # what matters is the direction of a pixel, over the part of the image the boat uses
    a, b = CameraModel(520, 523, 484, 296, *size, tuple(D)), CameraModel(r['fx'], r['fy'], r['cx'], r['cy'], *size, tuple(r['dist']))
    pts = [(u, v) for u in range(40, 960, 110) for v in range(150, 560, 80)]
    err = np.degrees(np.arccos(np.clip((a.rays(pts) * b.rays(pts)).sum(1), -1, 1)))
    assert err.max() < .5


def test_mount_height_and_pitch_from_tape_measured_floats():
    true = CameraModel.from_config({**SMALL, 'mount_z': .655, 'pitch_deg': -3.6})
    rng, marks = np.random.default_rng(1), []
    for r in (2.0, 3.0, 4.5, 6.5, 9.0, 12.0):
        for brg in (-.3, .2):
            roll, pitch = rng.normal(0, .02, 2)
            u, v = true.project([(r * math.cos(brg), r * math.sin(brg), 0)], roll, pitch)[0][0]
            marks.append(dict(range_m=r + rng.normal(0, .02), u=u + rng.normal(0, .5), v=v + rng.normal(0, .5),
                              roll=roll + rng.normal(0, .002), pitch=pitch + rng.normal(0, .002)))
    got, err = cal.solve_mount({**SMALL, 'mount_z': .62, 'pitch_deg': -5}, marks)
    assert got['mount_z'] == pytest.approx(.655, abs=.012) and got['pitch_deg'] == pytest.approx(-3.6, abs=.25)
    assert np.nanmax(np.abs(err[:8])) < .25


def frames(tmp_path, n=6, light='noon'):
    cam = CameraModel.from_config(SMALL)
    ren, rows = Renderer(cam, 5), []
    for i in range(n):
        objs = [Obj(Kind.BUOY, 4, -1.6 + .2 * i, Color.RED), Obj(Kind.BUOY, 5, 0, Color.GREEN), Obj(Kind.BUOY, 4.5, 1.7, Color.BLUE)]
        img, truth = ren.render(objs, PRESETS[light])
        cv2.imwrite(str(tmp_path / f'{i}.png'), img)
        for t in truth:
            x0, y0, x1, y1 = t['bbox']; w, h = x1 - x0, y1 - y0
            rows.append(dict(file=f'{i}.png', color=t['obj'].color.value, x=x0 + .2 * w, y=y0 + .25 * h, w=.6 * w, h=.4 * h))
        rows.append(dict(file=f'{i}.png', color='water', x=100, y=450, w=700, h=120))
    return rows


def test_colour_thresholds_accept_the_buoys_and_not_the_water(tmp_path):
    px = tune.pixels(tmp_path, frames(tmp_path))
    new, stats = tune.suggest(px, DEFAULTS['hue'])
    for c in ('red', 'green', 'blue'):
        own, water = stats[c]
        assert own > .75 and water < .005, (c, stats[c], new[c])
    windows = sorted(tuple(w) for v in new.values() for w in v['h'])
    assert all(a[1] < b[0] for a, b in zip(windows, windows[1:]))       # every hue belongs to one colour at most


def test_synthetic_dataset_passes_its_own_check_and_splits_by_recording(tmp_path):
    cfg = {'camera': {'width': 480, 'height': 300}}
    ds.synth(3, tmp_path, cfg)
    img = cv2.imread(str(next((tmp_path / 'images').glob('*.jpg'))))
    for rec in ('monday', 'tuesday', 'sunday'):
        for i in range(4):
            ds.write(tmp_path, f'{rec}__{i}', img, [('buoy_red', (10, 10, 40, 35))])
    seen, bad = ds.check(tmp_path)
    assert bad == [] and seen['buoy_red'] >= 12
    train, val = ds.split(tmp_path, .3)
    of = lambda part: {p.split('/')[-1].split('__')[0] for p in part}
    assert len(train) + len(val) == 15 and not of(train) & of(val) and 'synth0' in of(train)
    assert yaml.safe_load((tmp_path / 'data.yaml').read_text())['names'][0] == CLASS_NAMES[0]
    (tmp_path / 'labels' / 'monday__0.txt').write_text('0 0.99 0.5 0.4 0.1\nred 1 2 3 4\n')
    assert len(ds.check(tmp_path)[1]) == 2


def test_class_names_round_trip():
    for n in CLASS_NAMES:
        kind, color, shape, light, slip = parse_class(n)
        assert ds.class_of(kind, color, shape, light != Light.OFF, slip) == n
    assert ds.class_of(Kind.VESSEL, Color.YELLOW, Shape.NONE) is None


def fake_yolo(cam, boxes, size=640):
    """OnnxBackend whose network returns the given (class, box, score) plus a duplicate and background."""
    b = OnnxBackend.__new__(OnnxBackend)
    b.cam, b.cfg, b.size, b.conf, b.nms, b.names = cam, DEFAULTS, size, .35, .5, list(CLASS_NAMES)
    s, out = size / cam.width, np.zeros((4 + len(CLASS_NAMES), 40), np.float32)
    out[:4] = 5.0
    for i, (name, (x0, y0, x1, y1), score) in enumerate(boxes):
        for j, (dx, k) in enumerate(((0, 1.0), (1.5, .8))):
            out[:4, 2 * i + j] = np.array([(x0 + x1) / 2 + dx, (y0 + y1) / 2, x1 - x0, y1 - y0]) * s
            out[4 + CLASS_NAMES.index(name), 2 * i + j] = score * k
    b.net = type('Net', (), {'setInput': lambda self, x: setattr(self, 'shape', x.shape), 'forward': lambda self: out[None]})()
    return b


def test_network_output_becomes_the_same_kind_of_detection():
    cam = CameraModel.from_config(SMALL)
    objs = [Obj(Kind.BUOY, 6, 1, Color.RED), Obj(Kind.BEACON, 5, -1, Color.GREEN, lit=True), Obj(Kind.VESSEL, 9, 2, Color.YELLOW, Shape.SQUARE),
            Obj(Kind.DOCK, 7, -2.5, Color.RED, number=2, yaw=math.pi)]
    img, truth = Renderer(cam, 1).render(objs, Light_())
    named = [(ds.class_of(t['obj'].kind, t['obj'].color, t['obj'].shape, True, t['obj'].number), t['bbox'], .9) for t in truth]
    high = ('buoy_red', (300, 40, 330, 65), .9)                         # same size, but up on the shore
    dets = fake_yolo(cam, named + [high]).detect(img, 7.0)
    assert len(dets) == 4
    for t in truth:
        d = next(d for d in dets if d.kind == t['obj'].kind)
        assert d.t == 7.0 and abs(d.bearing - t['bearing']) < .03 and d.range == pytest.approx(t['range'], rel=.2)
    assert {(d.color, d.shape, d.slip) for d in dets} >= {(Color.YELLOW, Shape.SQUARE, None), (Color.UNKNOWN, Shape.NONE, 2)}


def test_replay_maps_a_recording(tmp_path):
    """Boat drives past two buoys while recording; replay with the stored pose puts them where they are."""
    cam = CameraModel.from_config(SMALL)
    ren, world = Renderer(cam, 2), [(9.0, -1.2, Color.RED), (9.5, 1.6, Color.GREEN)]
    class Drive:
        i = 0
        def read(self):
            if self.i == 16: return None
            self.i += 1
            objs = [Obj(Kind.BUOY, x - .15 * self.i, y, c) for x, y, c in world]
            return Frame(self.i / 10, ren.render(objs, Light_(), .02, -.01, t=self.i / 10, backdrop_seed=4)[0], self.i, (.02, -.01))
        def close(self): pass
    rec = Recorder(Drive(), tmp_path, every=1, info=lambda t: {'x': 1.5 * t, 'y': 0.0, 'psi': 0.0})
    import time
    while rec.read() is not None:
        time.sleep(.03)
    rec.close()
    r = rp.replay(rec.dir, {'camera': SMALL, 'detector': {}})
    assert r['frames'] == 16 and len(r['landmarks']) == 2
    for x, y, c in world:
        m = next(m for m in r['landmarks'] if m.color == c)
        assert math.hypot(m.x - x, m.y - y) < .8
    ds.autolabel(rec.dir, tmp_path / 'set', {'camera': SMALL, 'detector': {}})
    seen, bad = ds.check(tmp_path / 'set')
    assert not bad and seen['buoy_red'] >= 14 and seen['buoy_green'] >= 14


def test_scoring_against_labels(tmp_path):
    cam = CameraModel.from_config(SMALL)
    img, truth = Renderer(cam, 1).render([Obj(Kind.BUOY, 6, 1, Color.RED), Obj(Kind.BUOY, 5, -1, Color.GREEN)], Light_())
    ds.write(tmp_path, 'a__1', img, [(f"buoy_{t['obj'].color.value}", t['bbox']) for t in truth])
    r = ty.score(fake_yolo(cam, [('buoy_red', truth[0]['bbox'], .9), ('buoy_red', truth[1]['bbox'], .9)]), tmp_path,
                 [tmp_path / 'images' / 'a__1.jpg'])
    assert r['per_kind']['buoy'] == (2, 2, 1) and r['false_per_image'] == 0
