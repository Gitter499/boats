"""Frame sources for the camera detector, and a recorder that turns every run into dataset material.

Every source has read() -> Frame or None (nothing new) and close(). Frame.t is the time of exposure on the boat clock
(time.monotonic), because the tracker projects detections with the pose the boat had at that instant.

  open_camera(cfg['driver'])            V4L2 camera, video file, recorded directory or 'oak'
  python -m helm.drivers.camera --list  what the connected camera offers and which settings it really accepted
"""
from __future__ import annotations
import csv
import math
import queue
import shutil
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np

DEFAULTS = {'source': 0, 'width': 1920, 'height': 1200, 'fps': 15, 'camera_fps': 30, 'fourcc': 'MJPG', 'exposure_us': 2000,
            'gain': None, 'white_balance_k': 5500, 'latency_s': 0.045, 'record_dir': None, 'record_every': 5, 'record_max_gb': 20}


@dataclass
class Frame:
    t: float                            # s, exposure time on the boat clock
    image: np.ndarray                   # BGR
    seq: int = 0
    attitude: Optional[tuple] = None    # (roll, pitch) if the source recorded it


class V4L2Source:
    """Grabs in a thread so read() always returns the newest frame. Only frames that are due get decoded: dequeuing a
    1920x1200 MJPEG buffer is free, decoding it takes most of the CPU time.

    Exposure, gain and white balance are fixed. Auto exposure burns lit beacons to white and auto white balance moves the
    hue thresholds. `actual` holds what the camera reports back, `problems` what it did not accept: show it at start-up.
    """

    def __init__(self, cfg: dict, clock: Callable[[], float] = time.monotonic, capture=None):
        self.c = c = {**DEFAULTS, **cfg}
        self.clock = clock
        self.cap = cap = capture or cv2.VideoCapture(c['source'], cv2.CAP_V4L2)
        if not cap.isOpened():
            raise RuntimeError(f"camera {c['source']!r} did not open. Check `ls /dev/video*` and that no other program holds it")
        P = cv2
        wanted = [('fourcc', P.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*c['fourcc'])), ('width', P.CAP_PROP_FRAME_WIDTH, c['width']),
                  ('height', P.CAP_PROP_FRAME_HEIGHT, c['height']), ('fps', P.CAP_PROP_FPS, c['camera_fps']),
                  ('buffers', P.CAP_PROP_BUFFERSIZE, 2)]
        if c['exposure_us'] is None:
            wanted += [('auto exposure', P.CAP_PROP_AUTO_EXPOSURE, 3)]          # V4L2: 1 manual, 3 aperture priority
        else:
            wanted += [('auto exposure', P.CAP_PROP_AUTO_EXPOSURE, 1), ('exposure', P.CAP_PROP_EXPOSURE, round(c['exposure_us'] / 100))]
        if c['gain'] is not None:
            wanted += [('gain', P.CAP_PROP_GAIN, c['gain'])]
        if c['white_balance_k'] is not None:
            wanted += [('auto white balance', P.CAP_PROP_AUTO_WB, 0), ('white balance', P.CAP_PROP_WB_TEMPERATURE, c['white_balance_k'])]
        self.problems = []
        for name, prop, value in wanted:
            cap.set(prop, value)
        self.actual = {name: cap.get(prop) for name, prop, _ in wanted}
        for name, _, value in wanted:
            if name not in ('buffers', 'fps') and abs(self.actual[name] - value) > .02 * abs(value):
                self.problems.append(f'{name}: asked {value}, camera reports {self.actual[name]:g}')
        self._new: Optional[Frame] = None
        self._lock, self._stop = threading.Lock(), threading.Event()
        self.grabbed = self.decoded = self.failed = 0
        self._thread = threading.Thread(target=self._loop, name='camera', daemon=True)
        self._thread.start()

    def _stamp(self) -> float:
        """V4L2 stamps the buffer with CLOCK_MONOTONIC. Use it if it is plausible, else arrival time minus the usual delay."""
        now = self.clock()
        t = self.cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
        return t if 0 <= now - t < .3 else now - self.c['latency_s']

    def _loop(self) -> None:
        period, due = 1 / self.c['fps'], -math.inf
        while not self._stop.is_set():
            if not self.cap.grab():
                self.failed += 1
                time.sleep(.02)
                continue
            t = self._stamp()
            self.grabbed += 1
            if t < due - .25 / self.c['camera_fps']:
                continue
            ok, img = self.cap.retrieve()
            if not ok or img is None:
                self.failed += 1
                continue
            due = max(due + period, t)                       # keeps the average rate without bunching after a stall
            self.decoded += 1
            with self._lock:
                self._new = Frame(t, img, self.decoded)

    def read(self) -> Optional[Frame]:
        with self._lock:
            f, self._new = self._new, None
        return f

    def close(self) -> None:
        self._stop.set()
        self._thread.join(1.0)
        self.cap.release()


class FileSource:
    """Replays a recorded directory (index.csv from Recorder, or plain images) or a video. realtime=False: every frame."""

    def __init__(self, path, fps: float = 15, realtime: bool = False, clock: Callable[[], float] = time.monotonic, loop=False):
        self.path, self.fps, self.realtime, self.clock, self.loop = Path(path), fps, realtime, clock, loop
        self.i, self.t0, self.cap, self.items = 0, None, None, []
        if self.path.is_dir():
            index = self.path / 'index.csv'
            if index.exists():
                with open(index, newline='') as fh:
                    for r in csv.DictReader(fh):
                        att = (float(r['roll']), float(r['pitch'])) if r.get('roll') and r.get('pitch') else None
                        self.items.append((float(r['t']), self.path / Path(r['file']).name, att))
            else:
                files = sorted(p for p in self.path.iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.bmp'))
                self.items = [(i / fps, p, None) for i, p in enumerate(files)]
            if not self.items:
                raise FileNotFoundError(f'no images in {path}')
        else:
            self.cap = cv2.VideoCapture(str(path))
            if not self.cap.isOpened():
                raise FileNotFoundError(f'cannot open {path}')
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or fps
        self.done = False

    def read(self) -> Optional[Frame]:
        if self.realtime:                                    # frame times are shifted so that the replay starts now
            self.t0 = self.clock() if self.t0 is None else self.t0
        while not self.done:
            if self.cap is not None:
                t, att = self.i / self.fps, None
                if self.realtime and self.t0 + t > self.clock():
                    return None
                ok, img = self.cap.read()
                self.done = not ok
            else:
                if self.i >= len(self.items):
                    self.done = not self.loop
                    self.i, self.t0 = 0, None
                    return None
                t, path, att = self.items[self.i]
                t -= self.items[0][0] if self.realtime else 0
                if self.realtime and self.t0 + t > self.clock():
                    return None
                img = cv2.imread(str(path))
            self.i += 1
            if img is not None:
                return Frame(self.t0 + t if self.realtime else t, img, self.i, att)
        return None

    def close(self) -> None:
        if self.cap is not None:
            self.cap.release()


class OakSource:
    """Luxonis OAK colour camera through DepthAI v2. Not the camera in the BOM and not tested on hardware."""

    def __init__(self, cfg: dict, clock: Callable[[], float] = time.monotonic):
        import depthai as dai                                # optional dependency
        c = {**DEFAULTS, **cfg}
        p = dai.Pipeline()
        cam, out = p.create(dai.node.ColorCamera), p.create(dai.node.XLinkOut)
        cam.setPreviewSize(c['width'], c['height']); cam.setFps(c['fps']); cam.setInterleaved(False)
        cam.setColorOrder(dai.ColorCameraProperties.ColorOrder.BGR)
        if c['exposure_us'] is not None:
            cam.initialControl.setManualExposure(int(c['exposure_us']), int(c['gain'] or 400))
        if c['white_balance_k'] is not None:
            cam.initialControl.setManualWhiteBalance(int(c['white_balance_k']))
        out.setStreamName('rgb'); cam.preview.link(out.input)
        self.dev = dai.Device(p)
        self.q = self.dev.getOutputQueue('rgb', 2, False)
        self.clock, self.now, self.seq, self.problems = clock, dai.Clock.now, 0, []

    def read(self) -> Optional[Frame]:
        m = self.q.tryGet()
        if m is None:
            return None
        self.seq += 1
        return Frame(self.clock() - (self.now() - m.getTimestamp()).total_seconds(), m.getCvFrame(), self.seq)

    def close(self) -> None:
        self.dev.close()


class Recorder:
    """Wraps a source and saves every n-th frame as JPEG with an index.csv (time, attitude, pose). Writing happens in a
    thread with a short queue; when the disk is slow, frames are dropped and counted, the boat is never held up."""
    FIELDS = ('file', 't', 'seq', 'roll', 'pitch', 'x', 'y', 'psi')

    def __init__(self, source, directory, every: int = 5, max_gb: float = 20, quality: int = 92,
                 info: Optional[Callable[[float], dict]] = None):
        self.source, self.every, self.quality, self.info = source, max(int(every), 1), quality, info
        self.dir = Path(directory) / time.strftime('%Y%m%d_%H%M%S')
        self.dir.mkdir(parents=True, exist_ok=False)
        free = shutil.disk_usage(self.dir).free
        self.left = min(max_gb * 1e9, free - 2e9)            # always leave 2 GB for logs
        self.dropped = self.saved = self._n = 0
        self._q: queue.Queue = queue.Queue(maxsize=8)
        self._thread = threading.Thread(target=self._write, name='recorder', daemon=True)
        self._thread.start()

    def read(self) -> Optional[Frame]:
        f = self.source.read()
        if f is not None:
            if self._n % self.every == 0 and self.left > 0:
                try:
                    self._q.put_nowait((f, self.info(f.t) if self.info else {}))
                except queue.Full:
                    self.dropped += 1
            self._n += 1
        return f

    def _write(self) -> None:
        with open(self.dir / 'index.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, self.FIELDS, restval='', extrasaction='ignore')
            w.writeheader()
            while (item := self._q.get()) is not None:
                f, info = item
                name = f'{f.seq:07d}.jpg'
                ok, jpg = cv2.imencode('.jpg', f.image, [cv2.IMWRITE_JPEG_QUALITY, self.quality])
                try:
                    if ok:
                        (self.dir / name).write_bytes(jpg)
                        att = dict(zip(('roll', 'pitch'), f.attitude)) if f.attitude else {}
                        w.writerow({'file': name, 't': f'{f.t:.4f}', 'seq': f.seq, **att, **info})
                        fh.flush()
                        self.left -= len(jpg)
                        self.saved += 1
                except OSError:                              # disk full or card pulled: stop recording, keep driving
                    self.left = 0

    def close(self) -> None:
        self._q.put(None)
        self._thread.join(5.0)
        self.source.close()


def open_camera(cfg: dict, clock: Callable[[], float] = time.monotonic, info: Optional[Callable[[float], dict]] = None):
    c = {**DEFAULTS, **(cfg or {})}
    s = c['source']
    if s == 'oak':
        src = OakSource(c, clock)
    elif isinstance(s, str) and not s.startswith('/dev/'):
        src = FileSource(s, c['fps'], realtime=True, clock=clock)
    else:
        src = V4L2Source(c, clock)
    return Recorder(src, c['record_dir'], c['record_every'], c['record_max_gb'], info=info) if c['record_dir'] else src


if __name__ == '__main__':
    import argparse
    import yaml
    ap = argparse.ArgumentParser(description='Check a camera: accepted settings, real frame rate, delay, brightness.')
    ap.add_argument('--config', default='config/perception.yaml'); ap.add_argument('--source'); ap.add_argument('--save')
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config)).get('driver') or {}
    if a.source is not None:
        cfg['source'] = int(a.source) if a.source.isdigit() else a.source
    cam = open_camera({**cfg, 'record_dir': None})
    print('accepted:', getattr(cam, 'actual', '-'))
    for p in getattr(cam, 'problems', ()):
        print('  NOT ACCEPTED ', p)
    t0, n, age, f, last = time.monotonic(), 0, [], None, None
    while time.monotonic() - t0 < 4 and not getattr(cam, 'done', False):
        f = cam.read()
        if f is None:
            time.sleep(.002)
            continue
        n, last = n + 1, f
        age.append(time.monotonic() - f.t)
    if last is None:
        raise SystemExit('no frames')
    clip = float((last.image.max(2) > 250).mean())
    print(f'{n / (time.monotonic() - t0):.1f} frames/s decoded, {last.image.shape[1]}x{last.image.shape[0]}, '
          f'median age when read {1e3 * np.median(age):.0f} ms, mean level {last.image.mean():.0f}, clipped {100 * clip:.1f} %')
    if a.save:
        cv2.imwrite(a.save, last.image)
    cam.close()
