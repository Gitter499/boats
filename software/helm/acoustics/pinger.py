"""Pinger bearing from 2-4 hydrophones, e.g. two 11 mm piezo tubes 15 mm apart on a 192 kHz stereo sound card.

Why phase on a close pair: at 25-45 kHz the wavelength is 33-59 mm. Two hydrophones 0.6 m apart have about 30 phase
ambiguities, and resolving them needs the arrival time to about 12 us, which a slowly rising ping in multipath does not
give. A pair closer than half a wavelength is unambiguous, and phase is far more precise than arrival time. Pairs too
wide for phase are ranged by envelope delay, and only used when no close pair exists. If a third channel is ever
available, put it 15 mm AHEAD of the pair: that removes the bow/stern mirror image from every single ping.

Why the first 0.3 ms: surface and bottom echoes come from the same azimuth, so they are harmless to a horizontal pair,
but echoes from hulls, docks and seawalls do not. They travel further, so the start of the ping is clean.

A pair cannot tell bow from stern. `ping likelihoods` therefore stay curves over 360 deg; PingerTracker multiplies them
in the world frame while the boat turns and moves, which removes the mirror image and yields a position.
"""
from __future__ import annotations
import math
from collections import deque
from dataclasses import dataclass
from typing import Optional, Sequence

import numpy as np
from scipy.signal import firwin, lfilter

from helm.types import NavState

DEFAULTS = {
    'fs': 192000,
    'band_hz': [25000, 45000],
    'freq_hz': None,                 # the course pinger if published; None = strongest line in the band, per ping
    'elements': [[0.0, -0.0075], [0.0, 0.0075]],     # x forward, y starboard [m]
    'phase_offset': [0.0, 0.0],      # rad per channel at the pinger frequency, from the tank calibration
    'sound_speed': 1490.0,           # fresh water, 22 C
    'threshold': 3.0,                # 1 ms mean envelope over the noise median
    'first_arrival_s': 0.0004,       # part of the ping used for phase
    'refractory_s': 0.15,            # ignore echoes after a ping
    'min_ping_s': 0.0008,            # shorter clicks (snapping shrimp, ESC spikes, slamming) are refused
    'sigma_phase': 0.12,             # rad, floor: calibration and local scattering
    'sigma_env_s': 1.2e-4,           # surface echoes distort the rise of the ping differently at distant elements
    'outlier': 0.15,
}


@dataclass
class Ping:
    t: float
    freq: float
    snr_db: float
    bearing: float                   # rad from the bow; the forward one of the two mirror solutions for a 2-element array
    loglik: np.ndarray               # over GRID, bearing relative to the bow
    phase: np.ndarray                # measured, per channel, relative to channel 0


GRID = np.radians(np.arange(-180, 180, 2.0))


class PingerReceiver:
    """feed(block, t) with float samples (n, channels) -> pings completed in this block."""

    def __init__(self, cfg: Optional[dict] = None):
        self.c = {**DEFAULTS, **((cfg or {}).get('acoustics', cfg) or {})}
        self.pos = np.asarray(self.c['elements'], float)
        self.fs, self.nch = float(self.c['fs']), len(self.pos)
        if self.c['freq_hz']:                                       # a known pinger: listen narrowly, 10 dB more range
            self.c['band_hz'] = [self.c['freq_hz'] - 1000, self.c['freq_hz'] + 1000]
        lo, hi = self.c['band_hz']
        self._bp = firwin(129, [lo - 1500, min(hi + 1500, .49 * self.fs)], pass_zero=False, fs=self.fs)
        self._lp = firwin(65, 4000, fs=self.fs)
        self.reset()

    def reset(self) -> None:
        self._zi = np.zeros((len(self._bp) - 1, self.nch))
        self._buf = np.zeros((0, self.nch)); self._t_end = 0.0
        self._last = -math.inf
        self._noise: deque = deque(maxlen=40)
        self._done = -math.inf                                      # start of the ping search in the buffer

    def feed(self, x: np.ndarray, t_end: float) -> list[Ping]:
        """x: newest samples; t_end: Clock time of the last one. Keep blocks between 10 and 200 ms."""
        c, fs = self.c, self.fs
        y, self._zi = lfilter(self._bp, 1, np.asarray(x, float) - np.mean(x, 0), axis=0, zi=self._zi)
        keep = int(.03 * fs)
        self._buf = np.concatenate([self._buf[-keep:], y])
        t0 = t_end - (len(self._buf) - 1) / fs
        # coarse envelope at 0.1 ms, all channels
        n = int(1e-4 * fs)
        m = len(self._buf) // n
        env = np.sqrt((self._buf[:m * n].reshape(m, n, self.nch) ** 2).mean((1, 2)))
        self._noise.append(float(np.median(env)) + 1e-12)
        noise = float(np.median(self._noise))
        w = int(c['min_ping_s'] * 1e4)
        cs = np.concatenate([[0.0], np.cumsum(env)])
        ahead = np.append(cs[w:] - cs[:-w], np.zeros(w - 1)) / w     # mean over the ping that would start here
        hot = (ahead > c['threshold'] * noise) & (env > .5 * ahead)
        out, i, need = [], 0, int(max(c['min_ping_s'], .002) * 1e4) + 2
        while i < m:
            t = t0 + i * n / fs
            if not hot[i] or t < self._last + c['refractory_s'] or t <= self._done:
                i += 1
                continue
            if i + need > m:                                        # ping still arriving: finish it with the next block
                break
            self._done = t
            if np.percentile(env[i:i + w], 25) < .5 * c['threshold'] * noise:       # a click: short and spiky
                i += 1
                continue
            p = self._measure(i * n, t, noise)
            if p:
                self._last = t
                out.append(p)
            i += need
        return out

    def _measure(self, k: int, t: float, noise: float) -> Optional[Ping]:
        c, fs = self.c, self.fs
        seg = self._buf[max(k - int(.0005 * fs), 0):k + int(.0025 * fs)]
        lo, hi = c['band_hz']
        f = c['freq_hz']
        if f is None:
            w = seg * np.hanning(len(seg))[:, None]
            S = (np.abs(np.fft.rfft(w, 8192, axis=0)) ** 2).sum(1)
            fr = np.fft.rfftfreq(8192, 1 / fs)
            S[(fr < lo) | (fr > hi)] = 0
            j = int(S.argmax())
            f = float(fr[j])
        # complex baseband per channel
        lo_ = np.exp(-2j * math.pi * f * np.arange(len(seg)) / fs)
        z = lfilter(self._lp, 1, seg * lo_[:, None], axis=0)[len(self._lp) // 2:]
        a = np.abs(z).mean(1)
        peak = np.percentile(a, 90)
        first = int(np.argmax(a > .35 * peak))
        n = max(int(c['first_arrival_s'] * fs), 8)
        head = z[first:first + n]
        if len(head) < n // 2:
            return None
        snr = 20 * math.log10(max(float(np.abs(head).mean()) * math.sqrt(2) / noise, 1e-3))
        # phase of each channel against channel 0, amplitude weighted
        ph = np.angle((head * head[:, :1].conj()).sum(0)) - (np.asarray(c['phase_offset']) - c['phase_offset'][0])
        # envelope delay against channel 0: only useful for wide pairs
        rise = np.array([self._crossing(np.abs(z[:, q]), first) for q in range(self.nch)]) / fs
        ll = self._loglik(f, ph, rise - rise[0], snr)
        front = np.abs(GRID) <= math.pi / 2
        i = int(np.argmax(np.where(front, ll, -np.inf)))
        return Ping(t, f, snr, self._refine(ll, i), ll, ph)

    @staticmethod
    def _crossing(e: np.ndarray, near: int) -> float:
        lev = .5 * np.percentile(e, 90)
        i = int(np.argmax(e > lev)) or near
        return i - (e[i] - lev) / max(e[i] - e[i - 1], 1e-12) if i > 0 else float(i)

    def _loglik(self, f, ph, rise, snr_db) -> np.ndarray:
        c = self.c
        # a plane wave from bearing b reaches element p early by p . u / c
        lead = (self.pos @ np.array([np.cos(GRID), np.sin(GRID)])) / c['sound_speed']            # (channels, grid)
        s_ph = math.hypot(c['sigma_phase'], 10 ** (-snr_db / 20))
        by_phase, by_delay = np.zeros(len(GRID)), np.zeros(len(GRID))
        for i in range(self.nch):
            for j in range(i + 1, self.nch):
                d = lead[j] - lead[i]
                w = 2 * math.pi * f * d
                if np.abs(w).max() < 1.15 * math.pi:                 # unambiguous, or nearly so at the ends
                    by_phase += (np.cos(ph[j] - ph[i] - w) - 1) / s_ph ** 2
                else:
                    by_delay -= .5 * np.minimum((rise[j] - rise[i] + d) / c['sigma_env_s'], 4) ** 2
        ll = by_phase if by_phase.any() else by_delay                # delay is 10 times worse: only when there is no close pair
        ll -= ll.max()
        return np.log((1 - c['outlier']) * np.exp(ll) + c['outlier'] / 6)

    @staticmethod
    def _refine(ll, i) -> float:
        a, b, c = ll[i - 1], ll[i], ll[(i + 1) % len(ll)]
        d = a - 2 * b + c
        off = .5 * (a - c) / d if d < -1e-9 else 0.0
        return float(GRID[i] + np.clip(off, -.5, .5) * (GRID[1] - GRID[0]))


class PingerTracker:
    """Grid filter over pinger position in the local frame. Resolves the front/back mirror from boat motion.

    Outputs what helm.types.Context carries: bearing relative to the bow and an SNR, plus a position once observable.
    """

    def __init__(self, half_width: float = 60.0, cell: float = 1.0, forget: float = .985, center=(0.0, 0.0)):
        n = int(2 * half_width / cell) + 1
        self.ax = np.linspace(-half_width, half_width, n)
        self.X, self.Y = np.meshgrid(self.ax + center[0], self.ax + center[1], indexing='ij')
        self.forget = forget                                         # per ping: lets a pinger that moves be re-acquired
        self.reset()

    def reset(self) -> None:
        self.L = np.zeros_like(self.X)
        self.n, self.t_last, self._snr = 0, -math.inf, 0.0

    def update(self, nav: NavState, ping: Ping) -> None:
        b = np.arctan2(self.Y - nav.y, self.X - nav.x) - nav.psi
        idx = np.round((b - GRID[0]) / (GRID[1] - GRID[0])).astype(int) % len(GRID)
        self.L = self.L * self.forget + ping.loglik[idx]
        self.L -= self.L.max()
        self.n += 1
        self.t_last = ping.t
        self._snr = ping.snr_db if self.n == 1 else .7 * self._snr + .3 * ping.snr_db

    def _bearing_curve(self, nav: NavState) -> np.ndarray:
        """Posterior mass per 2 deg of relative bearing."""
        b = np.arctan2(self.Y - nav.y, self.X - nav.x) - nav.psi
        r = np.hypot(self.X - nav.x, self.Y - nav.y)
        idx = np.round((b - GRID[0]) / (GRID[1] - GRID[0])).astype(int) % len(GRID)
        w = np.exp(self.L) / np.maximum(r, 1.0) * (r > 1.5)         # do not favour directions with more grid cells
        return np.bincount(idx.ravel(), w.ravel(), len(GRID))

    def bearing(self, nav: NavState, max_age: float = 10.0) -> tuple[Optional[float], float]:
        """-> (bearing or None, confidence that the mirror image is excluded: 0.5 undecided ... 1 certain)."""
        if self.n == 0 or nav.t - self.t_last > max_age:
            return None, 0.0
        m = self._bearing_curve(nav)
        m = np.convolve(np.r_[m[-3:], m, m[:3]], np.ones(7), 'valid')
        i = int(m.argmax())
        near = np.abs((GRID - GRID[i] + math.pi) % (2 * math.pi) - math.pi) < math.radians(20)
        w = m * near
        b = GRID[i] + float((w * ((GRID - GRID[i] + math.pi) % (2 * math.pi) - math.pi)).sum() / w.sum())
        other = m[~near].max()
        return float((b + math.pi) % (2 * math.pi) - math.pi), float(m[i] / (m[i] + other))

    @property
    def snr_db(self) -> float:
        return self._snr

    def position(self) -> tuple[float, float, float]:
        """Posterior mean x, y and 1-sigma radius [m]. Trust it only when sigma is small."""
        w = np.exp(self.L)
        w /= w.sum()
        x, y = float((w * self.X).sum()), float((w * self.Y).sum())
        return x, y, math.sqrt(float((w * ((self.X - x) ** 2 + (self.Y - y) ** 2)).sum()))
