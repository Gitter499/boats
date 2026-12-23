"""Live audio through ALSA's `arecord`, so the boat needs no audio library.

    arecord -l                                               find the card, e.g. "hw:CARD=U192k,DEV=0"
    ears = PingerListener({**cfg, 'device': 'hw:CARD=U192k,DEV=0'})
    every step:  for ping in ears.poll(): ...                # ears.bearing(now), ears.snr_db(now) feed helm.types.Context
"""
from __future__ import annotations
import shlex
import subprocess
import threading
import time
from collections import deque
from typing import Callable, Optional

import numpy as np

from helm.acoustics.horn import Blast, HornDetector
from helm.acoustics.pinger import Ping, PingerReceiver


class AudioReader:
    """Calls sink(block, t_end) with float32 samples (n, channels) from its own thread. Restarts the recorder when it dies
    (cable pulled, overrun). `command` replaces arecord, e.g. "cat recording.raw"."""

    def __init__(self, sink: Callable[[np.ndarray, float], None], device: str = 'default', fs: int = 192000, channels: int = 2,
                 block_s: float = 0.05, latency_s: float = 0.03, clock: Callable[[], float] = time.monotonic,
                 command: Optional[str] = None, restart_s: float = 2.0):
        self.sink, self.fs, self.ch, self.latency, self.clock = sink, fs, channels, latency_s, clock
        self.n = int(block_s * fs)
        self.cmd = shlex.split(command) if command else \
            ['arecord', '-q', '-D', device, '-f', 'S32_LE', '-r', str(fs), '-c', str(channels), '-t', 'raw', '--buffer-time=500000']
        self.restart_s, self.restarts, self.last_t, self.error = restart_s, -1, -1e9, ''
        self._stop, self._proc = threading.Event(), None
        self._thread = threading.Thread(target=self._loop, name='audio', daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        size = self.n * self.ch * 4
        while not self._stop.is_set():
            self.restarts += 1
            try:
                self._proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            except OSError as e:
                self.error = str(e)
                self._stop.wait(self.restart_s)
                continue
            while not self._stop.is_set() and len(raw := self._proc.stdout.read(size)) == size:
                self.last_t = self.clock() - self.latency
                self.sink(np.frombuffer(raw, '<i4').reshape(-1, self.ch).astype(np.float32) / 2 ** 31, self.last_t)
            self._proc.kill()
            self.error = self._proc.stderr.read().decode(errors='replace').strip()[-200:]
            self._proc.wait()
            self._stop.wait(self.restart_s)

    def ok(self, now: float) -> bool:
        return now - self.last_t < 1.0

    def close(self) -> None:
        self._stop.set()
        if self._proc:
            self._proc.kill()
        self._thread.join(2.0)


class PingerListener:
    def __init__(self, cfg: Optional[dict] = None, clock: Callable[[], float] = time.monotonic):
        c = dict(cfg or {})
        self.rx = PingerReceiver({k: v for k, v in c.items() if k not in ('device', 'command', 'latency_s')})
        self._new: deque[Ping] = deque(maxlen=50)
        self.last: Optional[Ping] = None
        self.reader = AudioReader(self._sink, c.get('device') or 'default', self.rx.c['fs'], len(self.rx.c['elements']),
                                  latency_s=c.get('latency_s', 0.03), clock=clock, command=c.get('command'))

    def _sink(self, x: np.ndarray, t_end: float) -> None:
        for p in self.rx.feed(x, t_end):
            self.last = p
            self._new.append(p)

    def poll(self) -> list[Ping]:
        return [self._new.popleft() for _ in range(len(self._new))]

    def bearing(self, now: float, max_age: float = 3.0) -> Optional[float]:
        p = self.last
        return p.bearing if p and now - p.t < max_age else None

    def snr_db(self, now: float, max_age: float = 3.0) -> float:
        p = self.last
        return p.snr_db if p and now - p.t < max_age else 0.0

    def close(self) -> None:
        self.reader.close()


class HornListener:
    """Deck microphone. poll() -> the Blasts heard since the last call."""

    def __init__(self, device: str = 'default', fs: int = 48000, clock: Callable[[], float] = time.monotonic, command: Optional[str] = None):
        self.det, self._new = HornDetector(fs), deque(maxlen=20)
        self.reader = AudioReader(self._sink, device, fs, 1, clock=clock, command=command)

    def _sink(self, x: np.ndarray, t_end: float) -> None:
        if (blast := self.det.feed(x[:, 0], t_end)):
            self._new.append(blast)

    def poll(self) -> list[Blast]:
        return [self._new.popleft() for _ in range(len(self._new))]

    def close(self) -> None:
        self.reader.close()
