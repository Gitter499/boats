"""Tracker: accuracy, false-positive rejection, colour changes, flashing, deletion, latency, sequence decoding."""
import math
import time

import numpy as np
import pytest

from helm.perception.flash import FlashDecoder, SequenceDecoder
from helm.perception.tracker import Tracker, wrap
from helm.types import Color, Detection, Kind, Light, NavState, Shape

FPS = 15.0


class World:
    """Static objects seen from a moving boat with noise, range bias, misses, colour misreads and clutter."""

    def __init__(self, objs, seed=0, pd=0.85, bias=0.05, clutter=0.15, misread=0.05, latency=0.0, max_range=15.0):
        self.objs, self.rng = objs, np.random.default_rng(seed)
        self.pd, self.bias, self.clutter, self.misread = pd, bias, clutter, misread
        self.latency, self.max_range = latency, max_range

    def see(self, t, pose):
        """pose(t) -> NavState. Detections are stamped t - latency and generated from the pose at that time."""
        ts, r = t - self.latency, self.rng
        n, out = pose(ts), []
        for o in self.objs:
            if o.get('until', 1e9) < ts:
                continue
            rng, brg = math.hypot(o['x'] - n.x, o['y'] - n.y), wrap(math.atan2(o['y'] - n.y, o['x'] - n.x) - n.psi)
            if abs(brg) > math.radians(40) or not 1.0 < rng < self.max_range or r.random() > self.pd:
                continue
            color, light = o['color'](ts) if callable(o['color']) else (o['color'], o.get('light', Light.UNKNOWN))
            if r.random() < self.misread and light != Light.OFF:
                color = Color(r.choice(['red', 'green', 'blue', 'yellow', 'orange', 'black']))
            s = 0.05 + 0.08 * rng
            out.append(Detection(ts, o.get('kind', Kind.BUOY), brg + r.normal(0, 0.015),
                                 rng * (1 + self.bias) + r.normal(0, s), color, o.get('shape', Shape.NONE), light, 0.8,
                                 s, 0.015, o.get('slip')))
        for _ in range(r.poisson(self.clutter)):
            out.append(Detection(ts, Kind.BUOY, r.uniform(-.7, .7), r.uniform(2, 15), Color(r.choice(['red', 'black'])),
                                 conf=0.5, range_sigma=1.0))
        return out


def drive(tr, world, pose, t0, t1, fps=FPS, on_step=None):
    for i in range(int((t1 - t0) * fps)):
        t = t0 + i / fps
        tr.update(pose(t), world.see(t, pose))
        if on_step:
            on_step(t)


def straight(speed=1.0, yaw_amp=0.0):
    w = 2 * math.pi / 6
    return lambda t: NavState(t, speed * t, 0.0, yaw_amp * math.sin(w * t), speed, 0.0, yaw_amp * w * math.cos(w * t))


def still(t):
    return NavState(t, 0.0, 0.0, 0.0)


def nearest(lms, o):
    return min(lms, key=lambda m: math.hypot(m.x - o['x'], m.y - o['y']))


FIELD = [dict(x=6 + 3 * i, y=y, color=c, kind=k) for i in range(6)
         for y, c, k in ((-1.5, Color.GREEN, Kind.BEACON), (1.5, Color.RED, Kind.BEACON))]


@pytest.mark.parametrize('seed', range(4))
def test_maps_a_buoy_field_without_ghosts_or_duplicates(seed):
    tr = Tracker()
    drive(tr, World(FIELD, seed), straight(yaw_amp=0.25), 0, 20)
    lms = tr.landmarks()
    assert len(lms) == len(FIELD)
    errs = []
    for o in FIELD:
        m = nearest(lms, o)
        err = math.hypot(m.x - o['x'], m.y - o['y'])
        errs.append(err)
        assert err < 3.5 * m.sigma + 0.1                         # reported sigma is honest despite 5 % range bias
        assert m.color == o['color'] and m.kind == Kind.BEACON
    # lanes are 1.8-3 m wide and the boat 0.8 m: 0.5 m is the largest error that still leaves clearance
    assert np.sqrt(np.mean(np.square(errs))) < 0.22 and max(errs) < 0.5


def test_random_clutter_alone_rarely_confirms():
    n = 0
    for seed in range(5):
        tr = Tracker()
        drive(tr, World([], seed, clutter=0.3), still, 0, 60)
        n += tr._next_id - 1
    assert n <= 1                                                # 5 boat-minutes, about 1350 false detections


def test_confirmation_needs_several_hits():
    tr = Tracker()
    for i in range(3):
        tr.update(still(i / FPS), [Detection(i / FPS, Kind.BUOY, 0.1, 5.0, Color.RED)])
    assert tr.landmarks() == []
    for i in range(3, 8):
        tr.update(still(i / FPS), [Detection(i / FPS, Kind.BUOY, 0.1, 5.0, Color.RED)])
    assert len(tr.landmarks()) == 1


@pytest.mark.parametrize('fps', [5.0, 15.0, 30.0])
@pytest.mark.parametrize('light', [Light.STEADY, Light.FLASHING])
def test_beacon_colour_change_is_seen_within_3s(fps, light):
    lat = []
    for seed in range(5):
        tr, t_change, seen = Tracker(), 10.0, []
        w = World([dict(x=8, y=1, kind=Kind.BEACON,
                        color=lambda t: (Color.RED if t < t_change else Color.GREEN, light))], seed, clutter=0)

        def check(t):
            lm = tr.landmarks()
            if t > 3:
                assert len(lm) == 1
            if 3 < t < t_change:
                assert lm[0].color == Color.RED
            if t > t_change and lm[0].color == Color.GREEN and not seen:
                seen.append(t - t_change)
        drive(tr, w, still, 0, 16, fps, check)
        lat.append(seen[0])
        assert tr.landmarks()[0].light == light
    assert 0.5 < max(lat) < 3.0                                  # not jumpy, not sluggish


@pytest.mark.parametrize('period', [0.5, 1.0, 2.0])
def test_raw_on_off_samples_decode_to_flashing_and_then_to_off(period):
    tr = Tracker()

    def lamp(t):
        if t > 12:
            return Color.BLACK, Light.OFF
        return (Color.GREEN, Light.UNKNOWN) if (t % period) < period / 2 else (Color.UNKNOWN, Light.OFF)
    w = World([dict(x=6, y=0, kind=Kind.BEACON, color=lamp)], 1, pd=0.95, clutter=0, misread=0.02)
    states = []
    drive(tr, w, still, 0, 12, on_step=lambda t: states.append((t, tr.landmarks())))
    late = [m[0] for t, m in states if t > 4]
    assert np.mean([m.light == Light.FLASHING for m in late]) > 0.95
    assert np.mean([m.color == Color.GREEN for m in late]) > 0.95
    drive(tr, w, still, 12, 15)
    m, = tr.landmarks()
    assert m.light == Light.OFF and m.color == Color.BLACK


def test_flashing_beacon_invisible_when_dark_is_not_deleted_and_reads_flashing():
    dec, tr = [], Tracker()
    for i in range(int(8 * FPS)):
        t = i / FPS
        det = [Detection(t, Kind.BEACON, 0.0, 9.0, Color.BLUE)] if t % 1.0 < 0.5 else []
        tr.update(still(t), det)
        dec.append(tr.landmarks())
    assert all(len(d) == 1 for d in dec[int(FPS):])
    assert dec[-1][0].light == Light.FLASHING and dec[-1][0].color == Color.BLUE


def test_removed_object_is_deleted_only_when_it_should_be_visible():
    tr = Tracker()
    w = World([dict(x=7, y=0, color=Color.RED, until=5.0), dict(x=7, y=3, color=Color.RED)], 3, clutter=0)
    drive(tr, w, still, 0, 5)
    assert len(tr.landmarks()) == 2
    away = lambda t: NavState(t, 0.0, 0.0, math.pi)              # looking the other way proves nothing
    drive(tr, w, away, 5, 15)
    assert len(tr.landmarks()) == 2
    drive(tr, w, still, 15, 19)
    m, = tr.landmarks()
    assert m.y > 2


def test_occluded_object_is_kept_and_dead_camera_keeps_the_map():
    tr = Tracker()
    a, b = dict(x=4, y=0, color=Color.RED), dict(x=8, y=0.05, color=Color.GREEN)
    drive(tr, World([a, b], 0, clutter=0), still, 0, 3)
    drive(tr, World([a], 0, clutter=0), still, 3, 10)
    assert len(tr.landmarks()) == 2
    for i in range(100):
        tr.update(still(10 + i / FPS), [], camera_ok=False)
    assert len(tr.landmarks()) == 2


def test_processing_latency_is_compensated_while_turning():
    objs = [dict(x=8, y=0, color=Color.RED), dict(x=8, y=2.0, color=Color.RED), dict(x=8, y=-2.0, color=Color.RED)]
    tr = Tracker()
    drive(tr, World(objs, 5, bias=0, latency=0.12), straight(0.3, yaw_amp=0.5), 0, 12)
    lms = tr.landmarks()
    assert len(lms) == 3
    assert max(math.hypot(nearest(lms, o).x - o['x'],
                          nearest(lms, o).y - o['y']) for o in objs) < 0.3


@pytest.mark.parametrize('latency', [0.05, 0.15, 0.40])
@pytest.mark.parametrize('kind', [Kind.LIGHT, Kind.BEACON])
def test_pipeline_latency_does_not_change_what_a_lamp_looks_like(latency, kind):
    """Regression: capture time was compared with nav time, so any latency above 0.15 s turned lit windows BLACK."""
    def lamp(state):
        def at(t):
            lit = {'steady': True, 'off': False, 'flashing': t % 1.0 < .5}[state]
            return (Color.RED, Light.UNKNOWN) if lit else (Color.BLACK, Light.OFF)
        return at
    want = {'steady': Light.STEADY, 'off': Light.OFF, 'flashing': Light.FLASHING}
    for state in want:
        tr, seen = Tracker(), []
        w = World([dict(x=4, y=.5, kind=kind, color=lamp(state))], 3, pd=.95, clutter=0, misread=0, latency=latency)
        drive(tr, w, still, 0, 8, on_step=lambda t: seen.append((t, tr.landmarks())))
        late = [(t, m[0]) for t, m in seen if t > 4 and len(m) == 1]
        assert len(late) == len([t for t, _ in seen if t > 4])
        assert np.mean([m.light == want[state] for _, m in late]) > .97
        if state == 'steady':
            assert all(m.color == Color.RED for _, m in late)
        elif state == 'off':
            assert all(m.color == Color.BLACK for _, m in late)
        elif kind == Kind.BEACON:                                # a beacon keeps its colour through the dark phase
            assert all(m.color == Color.RED for _, m in late)
        else:                                                    # a window shows its phases, delayed by the latency only
            right = [(m.color == Color.RED) == ((t - latency) % 1.0 < .5) for t, m in late]
            assert np.mean(right) > .7


@pytest.mark.parametrize('latency', [0.05, 0.15, 0.40])
def test_latency_does_not_shorten_confirmation_or_delete_while_turning(latency):
    tr = Tracker()
    for i in range(2):                                           # two hits 67 ms apart are not a confirmed object
        for _ in range(3):
            t = 1 + i / FPS
            tr.update(still(t + latency), [Detection(t, Kind.BUOY, .1, 5.0, Color.RED)])
    assert tr.landmarks() == []
    objs = [dict(x=8 * math.cos(a), y=8 * math.sin(a), color=Color.RED) for a in np.arange(0, 2 * math.pi, .5)]
    tr = Tracker()                                               # spinning at 0.7 rad/s: in view for only 2 s per turn
    drive(tr, World(objs, 1, clutter=0, bias=0, latency=latency), lambda t: NavState(t, 0, 0, .7 * t, 0, 0, .7), 0, 30)
    assert len(tr.landmarks()) == len(objs)
    assert max(math.hypot(nearest(tr.landmarks(), o).x - o['x'], nearest(tr.landmarks(), o).y - o['y']) for o in objs) < .5


def test_two_frames_in_one_poll_do_not_create_twins():
    tr = Tracker()
    for i in range(20):
        a, b = 2 * i / FPS, (2 * i + 1) / FPS
        tr.update(still(b), [Detection(t, Kind.BUOY, .1, 5.0 + .2 * k, Color.RED) for k, t in enumerate((a, b))])
        assert len(tr._tracks) == 1


def test_close_measurement_survives_biased_far_views():
    """Seen at 2 m, then again from 13 m with a 15 % range bias: the map must not be dragged away."""
    o = dict(x=15.0, y=0.5, color=Color.YELLOW)
    tr = Tracker()
    near, far = (lambda t: NavState(t, 13.0, 0.0, 0.0)), (lambda t: NavState(t, 2.0, 0.0, 0.0))
    drive(tr, World([o], 1, bias=0.0, clutter=0), near, 0, 4)
    drive(tr, World([o], 1, bias=0.15, clutter=0), far, 4, 14)
    m, = tr.landmarks()
    assert math.hypot(m.x - o['x'], m.y - o['y']) < 0.4


def test_shape_and_slip_are_voted_and_empty_updates_are_harmless():
    tr = Tracker()
    objs = [dict(x=7, y=-1, color=Color.YELLOW, kind=Kind.VESSEL, shape=Shape.TRIANGLE),
            dict(x=7, y=1.5, color=Color.UNKNOWN, kind=Kind.DOCK, slip=2),
            dict(x=6.9, y=1.5, color=Color.GREEN, kind=Kind.BEACON, slip=2, light=Light.STEADY)]
    w = World(objs, 2, clutter=0)
    for i in range(400):                                         # control loop at 50 Hz, camera at 10 Hz
        t = i / 50
        tr.update(still(t), w.see(t, still) if i % 5 == 0 else [])
    lms = {m.kind: m for m in tr.landmarks()}
    assert len(tr.landmarks()) == 3
    assert lms[Kind.VESSEL].shape == Shape.TRIANGLE and lms[Kind.VESSEL].color == Color.YELLOW
    assert lms[Kind.DOCK].slip == 2 and lms[Kind.BEACON].slip == 2 and lms[Kind.BEACON].light == Light.STEADY


def test_bad_nav_freezes_the_map_and_count_is_bounded():
    tr = Tracker({'max_landmarks': 10})
    grid = [dict(x=4 + 2 * i, y=2 * j - 3, color=Color.BLACK) for i in range(5) for j in range(4)]
    drive(tr, World(grid, 0, pd=1, clutter=0, bias=0), still, 0, 3)
    assert 5 <= len(tr.landmarks()) <= 10
    before = [(m.id, m.x) for m in tr.landmarks()]
    tr.update(NavState(3.1, 50, 50, 2, nav_ok=False), [Detection(3.1, Kind.BUOY, 0, 5)])
    assert [(m.id, m.x) for m in tr.landmarks()] == before


@pytest.mark.parametrize('seq', [(Color.RED, Color.BLUE), (Color.BLUE, Color.RED), (Color.RED, Color.RED),
                                 (Color.BLUE, Color.BLUE)])
@pytest.mark.parametrize('dark_visible', [True, False])
def test_marina_window_two_colour_sequence(seq, dark_visible):
    """0.6 s pulse, 0.3 s gap, 0.6 s pulse, 1.5 s pause. dark_visible=False: no detection at all while dark."""
    tr, rng = Tracker(), np.random.default_rng(0)
    for i in range(int(12 * FPS)):
        t = i / FPS
        ph = (t + 0.9) % 3.0                                     # start watching in the middle of a sequence
        c = seq[0] if ph < 0.6 else seq[1] if 0.9 <= ph < 1.5 else None
        if c and rng.random() < 0.04:
            c = Color.GREEN
        det = [Detection(t, Kind.LIGHT, 0.05, 3.0, c or Color.BLACK, light=Light.UNKNOWN if c else Light.OFF)]
        tr.update(still(t), det if (c or dark_visible) and rng.random() < 0.95 else [])
    m, = tr.landmarks()
    assert m.sequence == seq


def test_sequence_without_a_longer_pause_is_not_guessed():
    d = SequenceDecoder()
    for i in range(300):
        t = i / FPS
        k = int(t / 0.5) % 4
        d.push(t, (Color.RED, None, Color.BLUE, None)[k])
    assert d.result is None


def test_flash_decoder_ignores_single_dropouts():
    f = FlashDecoder()
    for i in range(150):
        f.push(i / FPS, i % 20 != 0)
    assert f.state == Light.STEADY


def test_update_is_fast_enough():
    tr = Tracker()
    w = World([dict(x=3 + 2 * i, y=3 * j - 4.5, color=Color.RED) for i in range(6) for j in range(4)], 0)
    drive(tr, w, still, 0, 3)
    dets = [w.see(3 + i / FPS, still) for i in range(60)]
    t0 = time.perf_counter()
    for i, d in enumerate(dets):
        tr.update(still(3 + i / FPS), d)
    assert (time.perf_counter() - t0) / 60 < 0.010
