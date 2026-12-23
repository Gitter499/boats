"""Runs camera and detector in their own process, so that a slow frame never delays the control loop.

    det = DetectorProcess(perception_cfg)            # implements helm.types.Detector
    every step:  det.attitude(t, roll, pitch); detections = det.poll(); tracker.update(nav, detections, det.camera_ok(t))

A detector process that dies, or lives on without frames because the camera dropped out, is replaced. Until the new one
delivers, camera_ok() is False and the tracker keeps its map. No call here waits for the process, except close().
"""
from __future__ import annotations
import bisect
import math
import multiprocessing as mp
import select
import time
from collections import deque
from typing import Callable, Optional, Sequence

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
    """stall_after_s: replace the process when that long passed since its start or its last frame. A start that never delivered
    doubles the time for the next one, up to four times, so that a computer slower than expected still gets its first frame.
    Default 8 s for a camera; never for a recording, which ends."""

    def __init__(self, cfg: dict, restart_after_s: float = 3.0, stall_after_s: Optional[float] = None,
                 clock: Callable[[], float] = time.monotonic):
        self.cfg, self.restart_after, self.clock = cfg, restart_after_s, clock
        src = (cfg.get('driver') or {}).get('source', 0)
        live = not isinstance(src, str) or src == 'oak' or src.startswith('/dev/')
        self.stall_after = stall_after_s or (8.0 if live else math.inf)
        self._patience = self.stall_after
        self.last_frame_t = -math.inf
        self.busy_s = 0.0                                       # time the last frame took to process
        self.restarts = -1
        self._proc = None
        self._start()

    def _start(self) -> None:
        self._spawn()
        self._t_start = self._t_alive = self.clock()
        self._delivered = False
        self.restarts += 1

    def _spawn(self) -> None:
        ctx = mp.get_context('spawn')
        self._stop = ctx.Event()
        self._pipe, child = ctx.Pipe()
        self._proc = ctx.Process(target=_work, args=(self.cfg, child, self._stop), name='detector', daemon=True)
        self._proc.start()
        child.close()

    def attitude(self, t: float, roll: float, pitch: float) -> None:
        try:
            if select.select([], [self._pipe], [], 0)[1]:       # a stuck process does not empty its pipe; send() would wait for it
                self._pipe.send((t, roll, pitch))
        except (OSError, ValueError):
            pass

    def poll(self) -> Sequence[Detection]:
        out: list[Detection] = []
        try:
            while self._pipe.poll():
                self.last_frame_t, self.busy_s, found = self._pipe.recv()
                out += found
                self._t_alive, self._delivered, self._patience = self.clock(), True, self.stall_after
        except (EOFError, OSError):
            pass
        now = self.clock()
        dead = not self._proc.is_alive() and now - self._t_start > self.restart_after
        stalled = now - self._t_alive > self._patience
        if dead or stalled:
            if stalled and not self._delivered:
                self._patience = min(2 * self._patience, 4 * self.stall_after)
            self._proc.kill()                                   # not terminate(): it may hang in a camera driver call
            self._pipe.close()
            self._start()
        return out

    def camera_ok(self, now: float, timeout: float = 0.6) -> bool:
        return now - self.last_frame_t < timeout

    def close(self) -> None:
        self._stop.set()
        self._proc.join(3.0)
        if self._proc.is_alive():
            self._proc.kill()
        self._pipe.close()
