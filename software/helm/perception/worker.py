"""Runs camera and detector in their own process, so that a slow frame never delays the control loop.

    det = DetectorProcess(perception_cfg)            # implements helm.types.Detector
    every step:  det.attitude(t, roll, pitch); detections = det.poll(); tracker.update(nav, detections, det.camera_ok(t))

A detector process that dies is restarted; until it delivers again camera_ok() is False and the tracker keeps its map.
"""
from __future__ import annotations
import bisect
import math
import multiprocessing as mp
import time
from collections import deque
from typing import Optional, Sequence

from helm.types import Detection


class Attitude:
    """Roll and pitch history, interpolated at the exposure time of a frame."""

    def __init__(self, keep: int = 100, max_age: float = 0.4):
        self.h: deque = deque(maxlen=keep)
        self.max_age = max_age

    def add(self, t: float, roll: float, pitch: float) -> None:
        if not self.h or t > self.h[-1][0]:
            self.h.append((t, roll, pitch))

    def at(self, t: float) -> Optional[tuple[float, float]]:
        if not self.h or t - self.h[-1][0] > self.max_age or self.h[0][0] - t > self.max_age:
            return None
        i = bisect.bisect_left(self.h, (t,))
        if i == 0 or i == len(self.h):
            return self.h[min(i, len(self.h) - 1)][1:]
        a, b = self.h[i - 1], self.h[i]
        k = (t - a[0]) / (b[0] - a[0])
        return a[1] + k * (b[1] - a[1]), a[2] + k * (b[2] - a[2])


def _work(cfg: dict, pipe, stop) -> None:
    import cv2
    from helm.drivers.camera import open_camera
    from helm.perception.camera import CameraModel
    from helm.perception.detector import CameraDetector
    cv2.setNumThreads(int(cfg.get('threads', 2)))
    att = Attitude()
    src = open_camera(cfg.get('driver') or {}, info=lambda t: dict(zip(('roll', 'pitch'), att.at(t) or ('', ''))))
    det = CameraDetector(src, CameraModel.from_config(cfg.get('camera') or {}), cfg, attitude=att.at)
    try:
        while not stop.is_set():
            while pipe.poll():
                att.add(*pipe.recv())
            last = det.last_frame_t
            t0 = time.monotonic()
            found = det.poll()
            if det.last_frame_t == last:
                time.sleep(.002)
                continue
            pipe.send((det.last_frame_t, time.monotonic() - t0, list(found)))
    except (EOFError, BrokenPipeError, KeyboardInterrupt):
        pass
    finally:
        src.close()


class DetectorProcess:
    def __init__(self, cfg: dict, restart_after_s: float = 3.0):
        self.cfg, self.restart_after = cfg, restart_after_s
        self.last_frame_t = -math.inf
        self.busy_s = 0.0                                       # time the last frame took to process
        self.restarts = -1
        self._proc = None
        self._start()

    def _start(self) -> None:
        ctx = mp.get_context('spawn')
        self._stop = ctx.Event()
        self._pipe, child = ctx.Pipe()
        self._proc = ctx.Process(target=_work, args=(self.cfg, child, self._stop), name='detector', daemon=True)
        self._proc.start()
        child.close()
        self._t_start = time.monotonic()
        self.restarts += 1

    def attitude(self, t: float, roll: float, pitch: float) -> None:
        try:
            self._pipe.send((t, roll, pitch))
        except (BrokenPipeError, OSError):
            pass

    def poll(self) -> Sequence[Detection]:
        out: list[Detection] = []
        try:
            while self._pipe.poll():
                self.last_frame_t, self.busy_s, found = self._pipe.recv()
                out += found
        except (EOFError, OSError):
            pass
        if not self._proc.is_alive() and time.monotonic() - self._t_start > self.restart_after:
            self._pipe.close()
            self._start()
        return out

    def camera_ok(self, now: float, timeout: float = 0.6) -> bool:
        return now - self.last_frame_t < timeout

    def close(self) -> None:
        self._stop.set()
        self._proc.join(3.0)
        if self._proc.is_alive():
            self._proc.terminate()
        self._pipe.close()
