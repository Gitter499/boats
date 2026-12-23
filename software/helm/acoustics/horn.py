"""Airborne tone-blast detector for the 2026 Harbor Alert signal (600/800/1000/1200 Hz, 1 x 1.0 s or 2 x 0.5 s blasts).

Not in the 2027 primer; kept because it costs nothing if the task returns. Input is any microphone at 8-48 kHz.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

import numpy as np

TONES = (600.0, 800.0, 1000.0, 1200.0)


@dataclass
class Blast:
    t: float                         # end of the last blast
    freq: float
    count: int                       # 1 or 2


class HornDetector:
    """feed(samples, t_end) -> Blast or None. Decides 0.8 s after the last blast, i.e. once a second one is ruled out."""

    def __init__(self, fs: float, freq_hz: Optional[float] = None, tol: float = .05, ratio: float = 8.0):
        self.fs, self.tones, self.tol, self.ratio = fs, ((freq_hz,) if freq_hz else TONES), tol, ratio
        self.n = int(.064 * fs)
        self.hop = self.n // 2
        fr = np.fft.rfftfreq(self.n, 1 / fs)
        self._win = np.hanning(self.n)
        self._bands = [(fr > f * (1 - tol) - 8) & (fr < f * (1 + tol) + 8) for f in self.tones]
        self._ref = (fr > 350) & (fr < 1700)
        self.reset()

    def reset(self) -> None:
        self._buf = np.zeros(0)
        self._on: Optional[tuple[int, float, float]] = None          # tone index, start, last heard
        self._pulses: list[tuple[int, float, float]] = []

    def feed(self, x: np.ndarray, t_end: float) -> Optional[Blast]:
        self._buf = np.concatenate([self._buf, np.asarray(x, float)])
        out = None
        while len(self._buf) >= self.n:
            t = t_end - (len(self._buf) - self.n / 2) / self.fs
            P = np.abs(np.fft.rfft(self._buf[:self.n] * self._win)) ** 2
            self._buf = self._buf[self.hop:]
            i = int(np.argmax([P[b].max() for b in self._bands]))
            floor = np.median(P[self._ref]) + 1e-20
            # a tone is one narrow line: well above the floor, and holding most of the energy in 350-1700 Hz
            k = int(np.argmax(np.where(self._bands[i], P, 0)))
            line = P[max(k - 2, 0):k + 3].sum()
            out = self._step(t, i if P[k] > self.ratio ** 2 * floor and line > .35 * P[self._ref].sum() else None) or out
        return out

    def _step(self, t: float, tone: Optional[int]) -> Optional[Blast]:
        if tone is not None:
            if self._on and self._on[0] == tone and t - self._on[2] < .15:
                self._on = (tone, self._on[1], t)
            else:
                self._close()
                self._on = (tone, t, t)
            return None
        if self._on and t - self._on[2] >= .15:
            self._close()
        if self._pulses and self._on is None and t - self._pulses[-1][2] > .8:
            p, self._pulses = self._pulses, []
            w = [b - a + self.hop / self.fs for _, a, b in p]
            tone_hz = self.tones[p[-1][0]]
            if len(p) == 1 and .75 < w[0] < 1.35:
                return Blast(p[0][2], tone_hz, 1)
            if len(p) == 2 and p[0][0] == p[1][0] and all(.3 < d < .75 for d in w) and .3 < p[1][1] - p[0][2] < .75:
                return Blast(p[1][2], tone_hz, 2)
        return None

    def _close(self) -> None:
        if self._on and self._on[2] - self._on[1] > .2:
            self._pulses.append(self._on)
        self._on = None
