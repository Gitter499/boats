"""Classical detector on rendered images: attributes, geometry, clutter, a scored random set, and video through the tracker.

`cam` has the focal length of the real camera (1920 px, 85 deg) but shows a narrow window, which keeps rendering fast.
Rendered images are easier than the lake; see helm/perception/results/detector.md for the full figures.
"""
import math

import numpy as np
import pytest

from helm.perception.camera import CameraModel
from helm.perception.detector import CameraDetector, ClassicalBackend
from helm.perception.evaluate import dataset, run, summary
from helm.perception.synth import PRESETS, Obj, Renderer, to_level
from helm.perception.tracker import Tracker, wrap
from helm.types import Color, Kind, Light, NavState, Shape

F = 960 / math.tan(math.radians(42.5))
LIGHTS = ('noon', 'overcast', 'into_sun', 'low_sun_behind', 'dusk')


@pytest.fixture(scope='module')
def cam():
    return CameraModel(F, F, 449.5, 235.0, 900, 430)


@pytest.fixture(scope='module')
def ren(cam):
    return Renderer(cam)


def look(cam, ren, objs, light='noon', seed=0, roll=.02, pitch=-.01, cfg=None):
    ren.rng = np.random.default_rng(seed)
    img, truth = ren.render(objs, PRESETS[light], roll, pitch)
    assert len(truth) == len(objs), 'test scene is not fully in view'
    return ClassicalBackend(cam, cfg).detect(img, 0.0, roll, pitch, .012)


def near(dets, o, kind=None, tol=.17):
    r, b = math.hypot(o.x, o.y), math.atan2(o.y, o.x)
    got = [d for d in dets if d.kind == (kind or o.kind) and abs(wrap(d.bearing - b)) < .03 and abs(d.range - r) < tol * r]
    return got[0] if len(got) == 1 else None


@pytest.mark.parametrize('light', LIGHTS)
def test_balls_have_the_right_colour_and_range(cam, ren, light):
    objs = [Obj(Kind.BUOY, 5.5 + .8 * i, -1.7 + .85 * i, c, size=.203 if i % 2 else .368)
            for i, c in enumerate((Color.RED, Color.GREEN, Color.BLUE, Color.YELLOW, Color.BLACK))]
    dets = look(cam, ren, objs, light)
    hits = [near(dets, o) for o in objs]
    assert sum(d is not None and d.color == o.color for d, o in zip(hits, objs)) >= 4
    assert not [d for d in dets if d.kind == Kind.BUOY and not any(near([d], o) for o in objs)]


@pytest.mark.parametrize('light', LIGHTS)
def test_a_dark_beacon_is_off_and_a_lit_one_has_its_colour(cam, ren, light):
    good = n = 0
    for seed in range(3):
        objs = [Obj(Kind.BEACON, 6 + i, -1.7 + 1.1 * i, c, lit=c != Color.BLACK)
                for i, c in enumerate((Color.RED, Color.BLACK, Color.GREEN, Color.BLUE))]
        dets = look(cam, ren, objs, light, seed)
        for o in objs:
            d, n = near(dets, o, tol=.25), n + 1
            if d:
                assert d.color == o.color and (d.light == Light.OFF) == (o.color == Color.BLACK)
                good += 1
    assert good >= .8 * n


@pytest.mark.parametrize('shape', [Shape.CRUCIFORM, Shape.CIRCLE, Shape.SQUARE, Shape.TRIANGLE])
def test_sail_symbol_is_read_and_never_misread(cam, ren, shape):
    read = 0
    for i, (r, light) in enumerate(((5, 'noon'), (7, 'overcast'), (8, 'into_sun'), (10, 'low_sun_behind'), (12, 'noon'))):
        color = (Color.YELLOW, Color.BLACK)[i % 2]
        o = Obj(Kind.VESSEL, r, .5, color, shape, yaw=math.pi / 2 + .5 * (-1) ** i)
        d = near(look(cam, ren, [o], light, i), o, tol=.35)
        assert d is not None and d.color == color
        assert d.shape in (shape, Shape.NONE)
        read += d.shape == shape
    assert read >= 4


@pytest.mark.parametrize('n', [1, 2, 3])
def test_slip_banner_number_indicator_and_window(cam, ren, n):
    found = read = 0
    for i, r in enumerate((4, 5, 6, 7, 8)):
        o = Obj(Kind.DOCK, r, .4, (Color.GREEN, Color.RED)[i % 2], lit=True, number=n, yaw=math.pi + .2, name=('plain', 'windows')[i % 2])
        dets = look(cam, ren, [o], LIGHTS[i], 10 * n + i)
        d = near(dets, o)
        found += d is not None
        read += d is not None and d.slip == n
        assert all(q.slip in (None, n) for q in dets)
        lamp = [q for q in dets if q.kind == Kind.BEACON and q.light != Light.OFF]
        assert all(q.color == o.color for q in lamp)
    assert found >= 4 and read >= 2


@pytest.mark.parametrize('state', [Color.RED, Color.BLUE, None])
def test_docked_boat_sees_whether_the_window_burns(state):
    """1.2 m from the lens to the banner. Dark must be reported as dark, or the boat never stops spraying."""
    full = CameraModel.from_config({'width': 960, 'height': 600})
    ren, right = Renderer(full), 0
    for i, light in enumerate(('noon', 'overcast', 'into_sun', 'low_sun_behind', 'noon', 'overcast')):
        o = Obj(Kind.DOCK, 1.45 + .07 * i, .1 - .05 * i, Color.GREEN, lit=True, number=1 + i % 3, yaw=math.pi, window=state, name='windows')
        dets = look(full, ren, [o], light, i)
        w = [d for d in dets if d.kind == Kind.LIGHT]
        assert all(d.color == (state or Color.BLACK) for d in w)
        assert len(w) <= 1
        right += len(w)
    assert right >= 4


@pytest.mark.parametrize('light', ('noon', 'overcast', 'low_sun_behind', 'dusk'))
def test_large_black_things_close_by_do_not_vanish(light):
    """A black hull across a third of the image once set the reference for "dark water" and hid itself."""
    full = CameraModel.from_config({'width': 960, 'height': 600})
    ren = Renderer(full)
    ship = [Obj(Kind.VESSEL, r, .1, Color.BLACK, Shape.CIRCLE, yaw=math.pi / 2 + .3) for r in (2.0, 2.6, 3.4)]
    for i, o in enumerate(ship):
        d = near(look(full, ren, [o], light, i), o, tol=.25)
        assert d is not None and d.color == Color.BLACK and d.shape in (Shape.CIRCLE, Shape.NONE)
    balls = [Obj(Kind.BUOY, 1.7, -.5, Color.BLACK, size=.368), Obj(Kind.BUOY, 2.4, .7, Color.BLACK, size=.368)]
    dets = look(full, ren, balls, light)
    assert all(near(dets, o) for o in balls)


def test_dark_beacon_close_by_is_seen_when_the_boat_rolls():
    full = CameraModel.from_config({'width': 960, 'height': 600})
    ren = Renderer(full)
    for seed, (r, roll) in enumerate(((2.2, -.10), (2.8, .0), (3.4, .10), (2.5, .06))):
        o = Obj(Kind.BEACON, r, .1, Color.BLACK)
        d = near(look(full, ren, [o], 'overcast', seed, roll=roll, pitch=.0), o, tol=.25)
        assert d is not None and d.light == Light.OFF


@pytest.mark.parametrize('light', LIGHTS)
def test_black_ball_with_its_reflection_is_not_a_vessel(cam, ren, light):
    for i, r in enumerate((3.2, 4.5, 6.5, 9)):
        o = Obj(Kind.BUOY, r, -.4, Color.BLACK, size=.368)
        dets = look(cam, ren, [o], light, 40 + i)
        assert near(dets, o) and not [d for d in dets if d.kind in (Kind.VESSEL, Kind.DOCK)]


def test_shore_clutter_is_not_on_the_course(cam, ren):
    """Tents, shirts and signs in course colours stand on the shore; nothing floats."""
    n = 0
    for i in range(16):
        n += len(look(cam, ren, [], list(PRESETS)[i % 8], 100 + i))
    assert n <= 3


def test_an_object_above_the_water_is_refused(cam, ren):
    o = Obj(Kind.BUOY, 5, 0, Color.RED)
    ren.rng = np.random.default_rng(0)
    img, _ = ren.render([o], PRESETS['noon'], 0, 0)
    b = ClassicalBackend(cam)
    assert near(b.detect(img, 0, 0, 0, .012), o)
    up = np.vstack([img[100:], np.repeat(img[-1:], 100, 0)])            # same picture, 100 rows higher
    assert not b.detect(up, 0, 0, 0, .012)


def test_scored_random_scenes():
    """Small version of the evaluation, at two thirds of the camera resolution."""
    cam = CameraModel.from_config({'width': 1280, 'height': 800})
    rows, false, ex = run(ClassicalBackend(cam), dataset(cam, 2, seed=11, workers=1))
    s = summary(rows, false, ex['ms'], 16)
    near10 = [r for r in rows if r['range'] < 10]
    assert np.mean([r['hit'] for r in near10]) > .85
    assert s['recall'] > .75 and s['precision'] > .85
    assert np.mean([r['color'] == r['got_color'] for r in rows if r['hit'] and r['kind'] in ('buoy', 'beacon')]) > .95
    assert .6 < s['range_z_rms'] < 1.6


class Film:
    """Frame source: a world with lamps that change over time, seen from a moving boat."""

    def __init__(self, cam, ren, world, path, fps, seconds):
        self.cam, self.ren, self.world, self.path, self.fps, self.n, self.i = cam, ren, world, path, fps, int(seconds * fps), 0

    def attitude(self, t):
        return .03 * math.sin(1.9 * t), .015 * math.sin(2.7 * t)

    def read(self):
        if self.i >= self.n:
            return None
        self.i += 1
        t = self.i / self.fps
        nav = self.path(t)
        img, _ = self.ren.render(to_level(self.world(t), nav.x, nav.y, nav.psi), PRESETS['overcast'], *self.attitude(t), t=t, backdrop_seed=3)
        return type('Frame', (), dict(t=t, image=img))()


def watch(film, fov):
    """-> list of (t, landmarks) after every frame, with 0.1 s between exposure and use."""
    det, tr, out = CameraDetector(film, film.cam, {}, attitude=film.attitude), Tracker({'fov_deg': fov}), []
    while True:
        dets = det.poll()
        if film.i >= film.n:
            return out
        tr.update(film.path(film.i / film.fps + .1), dets)
        out.append((film.i / film.fps, tr.landmarks()))


def test_video_of_a_flashing_a_steady_and_a_dark_beacon(cam, ren):
    """Boat creeps forward while it rolls. Flashing, steady and off must come out right and stay right."""
    def world(t):
        return [Obj(Kind.BEACON, 9, -1.6, Color.RED, lit=t % 1.0 < .5, name='a'), Obj(Kind.BEACON, 8, .1, Color.GREEN, lit=True, name='b'),
                Obj(Kind.BEACON, 9.5, 1.9, Color.BLACK, name='c')]
    film = Film(cam, ren, world, lambda t: NavState(t, .35 * t, 0, 0, .35), 8, 6)
    want = {(9, -1.6): (Color.RED, Light.FLASHING), (8, .1): (Color.GREEN, Light.STEADY), (9.5, 1.9): (Color.BLACK, Light.OFF)}
    last = [m for t, m in watch(film, 45) if t > 4.5]
    for (x, y), (color, light) in want.items():
        got = [[m for m in ms if m.kind == Kind.BEACON and math.hypot(m.x - x, m.y - y) < 1.0] for ms in last]
        assert all(len(g) == 1 for g in got)
        assert np.mean([(g[0].color, g[0].light) == (color, light) for g in got]) > .9, (color, light)
    assert all(len(m) == 3 for m in last)


def test_video_of_the_marina_window_gives_the_two_colour_code(cam, ren):
    """RED 0.5 s, pause 0.4 s, BLUE 0.5 s, pause 1.4 s, seen from 3.5 m."""
    def world(t):
        k = t % 2.8
        return [Obj(Kind.DOCK, 3.5, .2, Color.GREEN, lit=True, number=2, yaw=math.pi, name='windows',
                    window=Color.RED if k < .5 else Color.BLUE if .9 < k < 1.4 else None)]
    film = Film(cam, ren, world, lambda t: NavState(t, 0, 0, 0), 10, 9.5)
    lights = [m for m in watch(film, 45)[-1][1] if m.kind == Kind.LIGHT]
    assert [m.sequence for m in lights] == [(Color.RED, Color.BLUE)]
