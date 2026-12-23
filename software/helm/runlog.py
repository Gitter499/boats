"""The recording of a run: one gzip file per program start, first line = configuration, then one JSON line per tick.

It holds every input of the decision code, so tools/debrief.py can repeat the run on a desk. Written by a thread of its own: a slow or
broken SD card must not delay the control loop. After a power cut the file is good up to the last second.
"""
from __future__ import annotations
import gzip
import json
import os
import queue
import shutil
import threading
import time
import zlib
from dataclasses import MISSING, fields
from enum import Enum
from pathlib import Path
from typing import Iterator, get_type_hints

from helm.mission.loop import Inputs
from helm.types import Detection, NavState, Tasking


def pack(o) -> dict:
    """Dataclass to dict without the fields that still have their default."""
    return {f.name: v for f in fields(o) if (v := getattr(o, f.name)) is not None and (f.default is MISSING or v != f.default)}


def unpack(cls, d: dict):
    kinds = get_type_hints(cls)
    return cls(**{k: kinds[k](v) if isinstance(kinds[k], type) and issubclass(kinds[k], Enum) else v for k, v in d.items()})


def pack_inputs(i: Inputs) -> dict:
    return {**pack(i), 'nav': pack(i.nav), 'detections': [pack(d) for d in i.detections], 'taskings': [pack(k) for k in i.taskings]}


def unpack_inputs(d: dict) -> Inputs:
    from helm.types import Shape
    ks = [unpack(Tasking, k) for k in d['taskings']]
    for k in ks:
        k.shapes = [Shape(s) for s in k.shapes]
    return Inputs(**{**d, 'nav': unpack(NavState, d['nav']), 'detections': [unpack(Detection, x) for x in d['detections']], 'taskings': ks})


class RunLog:
    def __init__(self, directory, header: dict, min_free_gb: float = 1.0):
        self.path = Path(directory) / time.strftime('run_%Y%m%d_%H%M%S.jsonl.gz')
        self.problem, self.lost = '', 0
        self.min_free = min_free_gb * 1e9
        self._q: queue.Queue = queue.Queue(maxsize=600)
        self.write(header)
        self._thread = threading.Thread(target=self._work, name='log', daemon=True)
        self._thread.start()

    def write(self, row: dict) -> None:
        """Never blocks, never raises."""
        try:
            self._q.put_nowait(row)
        except queue.Full:
            self.lost += 1

    def _work(self) -> None:
        f = z = None
        t_sync, open_ = 0.0, True
        while open_:
            row = self._q.get()
            open_ = row is not None
            try:
                if z is None:
                    self.path.parent.mkdir(parents=True, exist_ok=True)
                    f = open(self.path, 'wb')
                    z = gzip.GzipFile(fileobj=f, mode='wb', compresslevel=5)
                if row and not self.problem:
                    z.write(json.dumps(row, separators=(',', ':'), default=float).encode() + b'\n')
                if not open_:
                    z.close()
                if time.monotonic() - t_sync > 1.0 or not open_:
                    t_sync = time.monotonic()
                    if open_:
                        z.flush(zlib.Z_SYNC_FLUSH)
                    f.flush()
                    os.fsync(f.fileno())
                    free = shutil.disk_usage(self.path.parent).free
                    self.problem = f'disk nearly full ({free / 1e9:.1f} GB free), run not recorded' if free < self.min_free else ''
            except (OSError, ValueError, TypeError) as e:
                self.problem = f'run not recorded: {e!r}'

    def close(self) -> None:
        self.write(None)
        self._thread.join(5.0)


def read(path) -> Iterator[dict]:
    """Header first, then the rows. A file cut short by a power failure ends early instead of raising."""
    try:
        with gzip.open(path, 'rt') as f:
            for line in f:
                if line.endswith('\n'):
                    yield json.loads(line)
    except (EOFError, zlib.error):
        return
