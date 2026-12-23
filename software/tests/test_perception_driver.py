"""Camera driver, recorder, replay and detector process. The V4L2 part runs against a scripted fake device."""
import math
import threading
import time

import cv2
import numpy as np
import pytest

from helm.drivers.camera import FileSource, Frame, Recorder, V4L2Source, open_camera
from helm.perception.camera import CameraModel
from helm.perception.detector import CameraDetector
from helm.perception.synth import Obj, Renderer, Light_
from helm.perception.worker import Attitude, DetectorProcess
from helm.types import Color, Kind


class FakeCap:
    """A UVC camera at `fps` that rejects some settings and stamps buffers like V4L2 (or not)."""

    def __init__(self, fps=60, refuse=(), stamp=True, delay=.02):
        self.v, self.fps, self.refuse, self.stamp, self.delay = {}, fps, refuse, stamp, delay
        self.retrieved = 0; self.broken = False

    def isOpened(self): return True
    def set(self, p, v): self.v[p] = self.v.get(p, 0) if p in self.refuse else v
    def get(self, p):
        if p == cv2.CAP_PROP_POS_MSEC:
            return 1000 * self.t if self.stamp else 0.0
        return self.v.get(p, 0)
    def grab(self):
        time.sleep(1 / self.fps); self.t = time.monotonic() - self.delay
        return not self.broken
    def retrieve(self): self.retrieved += 1; return True, np.zeros((8, 8, 3), np.uint8)
    def release(self): pass


def collect(src, seconds):
    out, t0 = [], time.monotonic()
    while time.monotonic() - t0 < seconds:
        if (f := src.read()) is not None:
            out.append((time.monotonic(), f))
        time.sleep(.002)
    return out


def test_only_due_frames_are_decoded_and_timestamps_are_exposure_times():
    cap = FakeCap(fps=60, delay=.03)
    src = V4L2Source({'fps': 15, 'camera_fps': 60}, capture=cap)
    got = collect(src, 1.5); src.close()
    assert 14 <= len(got) <= 26                              # 15 fps asked; the machine running the tests may stall
    assert src.grabbed > 2 * cap.retrieved
    t = [f.t for _, f in got]
    assert all(b > a for a, b in zip(t, t[1:]))
    assert all(.029 < now - f.t < .25 for now, f in got)


def test_missing_device_timestamps_fall_back_to_the_configured_delay():
    src = V4L2Source({'latency_s': .05}, capture=FakeCap(stamp=False))
    got = collect(src, .4); src.close()
    assert got and all(now - f.t >= .05 for now, f in got)


def test_refused_exposure_is_reported():
    src = V4L2Source({'exposure_us': 2000}, capture=FakeCap(refuse=(cv2.CAP_PROP_EXPOSURE,)))
    src.close()
    assert [p for p in src.problems if p.startswith('exposure')]
    ok = V4L2Source({'exposure_us': 2000}, capture=FakeCap()); ok.close()
    assert ok.problems == [] and ok.actual['exposure'] == 20 and ok.actual['auto exposure'] == 1


def test_unplugged_camera_does_not_hang_and_camera_ok_goes_false():
    cap = FakeCap()
    src = V4L2Source({}, capture=cap)
    cam = CameraModel.from_config({'width': 640, 'height': 480})
    class Nothing:
        def detect(self, *a): return []
    det = CameraDetector(src, cam, {}, backend=Nothing())
    t0 = time.monotonic()
    while det.last_frame_t < 0 and time.monotonic() - t0 < 2:
        det.poll()
    assert det.camera_ok(time.monotonic())
    cap.broken = True
    time.sleep(.8); det.poll(); time.sleep(.7)
    assert not det.camera_ok(time.monotonic()) and det.poll() == []
    src.close()


class Clip:
    """A source with n frames of a known pattern."""
    def __init__(self, n): self.n, self.i = n, 0
    def read(self):
        if self.i >= self.n: return None
        self.i += 1
        return Frame(100 + self.i / 15, np.full((60, 80, 3), 10 * self.i % 250, np.uint8), self.i, (.01 * self.i, -.02))
    def close(self): pass


def test_recording_replays_with_times_and_attitude(tmp_path):
    rec = Recorder(Clip(12), tmp_path, every=2, info=lambda t: {'x': 1.5, 'psi': .3})
    n = 0
    while rec.read() is not None:
        n += 1; time.sleep(.01)
    rec.close()
    assert n == 12 and rec.saved == 6 and rec.dropped == 0
    back = FileSource(rec.dir)
    frames = []
    while (f := back.read()) is not None:
        frames.append(f)
    assert [round((f.t - 100) * 15) for f in frames] == [1, 3, 5, 7, 9, 11]
    assert [round(f.image.mean() / 10) for f in frames] == [1, 3, 5, 7, 9, 11]
    assert frames[2].attitude == pytest.approx((.05, -.02)) and back.done


def test_slow_disk_drops_frames_instead_of_waiting(tmp_path, monkeypatch):
    rec = Recorder(Clip(60), tmp_path, every=1)
    real = cv2.imencode
    monkeypatch.setattr(cv2, 'imencode', lambda *a: (time.sleep(.05), real(*a))[1])
    t0 = time.monotonic()
    while rec.read() is not None:
        pass
    assert time.monotonic() - t0 < .5
    rec.close()
    assert rec.dropped > 20 and rec.saved + rec.dropped == 60


def test_attitude_is_interpolated_and_expires():
    a = Attitude()
    assert a.at(1.0) is None
    for t in (1.0, 1.1, 1.2):
        a.add(t, t - 1, 0)
    assert a.at(1.15)[0] == pytest.approx(.15)
    assert a.at(1.3)[0] == pytest.approx(.2) and a.at(1.7) is None


def test_detector_process_finds_a_buoy_and_restarts_after_a_crash(tmp_path):
    camera = {'width': 960, 'height': 600, 'hfov_deg': 85}
    img, _ = Renderer(CameraModel.from_config(camera), 0).render([Obj(Kind.BUOY, 6, .8, Color.RED)], Light_(), .0, .0)
    for i in range(3):
        cv2.imwrite(str(tmp_path / f'{i}.png'), img)
    cfg = {'camera': camera, 'detector': {}, 'threads': 1,
           'driver': {'source': str(tmp_path), 'fps': 15}}
    det = DetectorProcess(cfg, restart_after_s=.1)
    try:
        for attempt in range(2):
            seen, t0 = [], time.monotonic()
            while not seen and time.monotonic() - t0 < 60:
                det.attitude(time.monotonic(), 0.0, 0.0)
                seen = [d for d in det.poll() if d.kind == Kind.BUOY]
                time.sleep(.02)
            assert seen and seen[0].color == Color.RED
            assert seen[0].range == pytest.approx(math.hypot(6, .8), rel=.12) and seen[0].bearing == pytest.approx(math.atan2(.8, 6), abs=.02)
            assert det.restarts == attempt
            det._proc.kill(); det._proc.join()
    finally:
        det.close()
    assert not any(t.name == 'detector' for t in threading.enumerate())
