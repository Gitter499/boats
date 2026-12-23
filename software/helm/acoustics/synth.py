"""Simulated pings: image sources for surface and bottom, lateral reflectors, hull scatter, thruster noise and clicks."""
from __future__ import annotations
import math
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Tank:
    depth: float = 3.0                    # water depth [m]
    pinger_depth: float = 1.5
    hydro_depth: float = 0.25
    surface: float = -0.8                 # reflection coefficients
    bottom: float = 0.45
    walls: tuple = ()                     # (x or y axis, position, coefficient) vertical seawalls in the body frame
    hull: tuple = ()                      # ((x, y), coefficient) point scatterers near the hydrophones
    c: float = 1490.0
    ping_s: float = 0.004
    rise_s: float = 0.0002                # transducer build-up time constant
    noise: float = 0.0                    # rms in the receiver band, relative to a direct-path amplitude of 1 at 1 m
    clicks_hz: float = 0.0


def synth(tank: Tank, elements, src_xy, freq: float, fs: float = 192000, dur: float = 0.1, t_ping: float = 0.03,
          rng=None, phase_offset=None) -> np.ndarray:
    """-> samples (n, channels). src_xy is relative to the hydrophone array, x forward, y starboard."""
    rng = rng or np.random.default_rng(0)
    el = np.asarray(elements, float)
    t = np.arange(int(dur * fs)) / fs
    out = np.zeros((len(t), len(el)))
    # vertical images: (vertical offset, coefficient)
    H, zs, zr = tank.depth, tank.pinger_depth, tank.hydro_depth
    vert = [(zs - zr, 1.0), (zs + zr, tank.surface), (2 * H - zs - zr, tank.bottom), (2 * H - zs + zr, tank.bottom * tank.surface),
            (2 * H + zs - zr, tank.bottom * tank.surface), (2 * H + zs + zr, tank.bottom * tank.surface ** 2)]
    horiz = [(np.asarray(src_xy, float), 1.0)]
    for axis, pos, k in tank.walls:
        im = np.array(src_xy, float); im['xy'.index(axis)] = 2 * pos - im['xy'.index(axis)]
        horiz.append((im, k))
    offs = np.zeros(len(el)) if phase_offset is None else np.asarray(phase_offset, float)

    def add(ch, dist, gain):
        tau = t - t_ping - dist / tank.c
        on = (tau > 0) & (tau < tank.ping_s + 6 * tank.rise_s)
        x = tau[on]
        env = np.where(x < tank.ping_s, 1 - np.exp(-x / tank.rise_s), (1 - math.exp(-tank.ping_s / tank.rise_s)) *
                       np.exp(-(x - tank.ping_s) / tank.rise_s))
        out[on, ch] += gain * env * np.sin(2 * math.pi * freq * x + offs[ch])

    for s, k in horiz:
        for dz, kv in vert:
            for ch, p in enumerate(el):
                d = math.sqrt(float(((s - p) ** 2).sum()) + dz * dz)
                add(ch, d, k * kv / d)
            for q, kh in tank.hull:
                q = np.asarray(q, float)
                d1 = math.sqrt(float(((s - q) ** 2).sum()) + dz * dz)
                for ch, p in enumerate(el):
                    d2 = float(np.linalg.norm(q - p))
                    add(ch, d1 + d2, k * kv * kh / d1 * min(.15 / max(d2, .05), 1))
    if tank.noise:                                                # flat to 60 kHz plus an ESC switching comb
        w = rng.normal(0, tank.noise * math.sqrt(fs / 2 / 20000), out.shape)
        esc = sum(rng.uniform(.2, .6) * np.sin(2 * math.pi * f * t + rng.uniform(0, 6)) for f in (8000, 16000, 24000, 48000))
        out += w + tank.noise * esc[:, None]
    for _ in range(rng.poisson(tank.clicks_hz * dur)):
        k = rng.integers(0, len(t) - 40)
        out[k:k + 40] += 30 * tank.noise * rng.normal(0, 1, (40, 1)) * np.exp(-np.arange(40) / 10)[:, None]
    return out
