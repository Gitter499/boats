"""Pinger bearing with noise and reflections, mirror resolution by turning, homing, and horn blasts."""
import math

import numpy as np
import pytest

from helm.acoustics.horn import HornDetector
from helm.acoustics.pinger import GRID, PingerReceiver, PingerTracker
from helm.acoustics.synth import Tank, synth
from helm.types import NavState

PAIR = [[0.0, -0.0075], [0.0, 0.0075]]


def err(a, b):
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def trial(tank, brg, r, freq, rng, elements=PAIR, cfg=None, offset=None):
    rx = PingerReceiver({'elements': elements, 'phase_offset': [0] * len(elements), **(cfg or {})})
    x = synth(tank, elements, (r * math.cos(brg), r * math.sin(brg)), freq, dur=.25, t_ping=.08, rng=rng, phase_offset=offset)
    out = []
    for k in range(0, len(x), 9600):                              # 50 ms blocks, as a sound card delivers them
        out += rx.feed(x[k:k + 9600], (k + len(x[k:k + 9600]) - 1) / 192000)
    return out


@pytest.mark.parametrize('freq', [25000, 30000, 37500, 40000, 45000])
@pytest.mark.parametrize('brg', [-1.2, -0.5, 0.0, 0.3, 0.9])
def test_exact_without_noise(freq, brg):
    p, = trial(Tank(surface=0, bottom=0, noise=1e-5), brg, 15, freq, np.random.default_rng(0))
    assert err(p.bearing, brg) < math.radians(1.5) and abs(p.freq - freq) < 150
    assert abs(p.t - (.08 + 15 / 1490)) < .001


def test_bearing_error_in_a_shallow_reverberant_basin():
    """3 m deep, surface and bottom echoes, a seawall 6 m to starboard, scatter from both hulls, thruster noise."""
    rng, e, heard = np.random.default_rng(1), [], 0
    n = 120
    for _ in range(n):
        tank = Tank(depth=rng.uniform(2, 4), pinger_depth=rng.uniform(.8, 1.8), noise=.004, clicks_hz=3,
                    walls=(('y', 6.0, .5),), hull=(((.1, -.3), .25), ((.1, .3), .25)))
        brg, r = rng.uniform(-1.05, 1.05), rng.uniform(5, 25)
        if r * math.sin(brg) > 5.5:                               # behind the seawall
            brg = -brg
        ps = trial(tank, brg, r, rng.uniform(25e3, 45e3), rng)
        heard += bool(ps)
        e += [err(ps[0].bearing, brg)] if ps else []
    e = np.degrees(e)
    assert heard / n > .85
    assert np.median(e) < 5 and np.mean(e < 15) > .85


def test_silence_and_clicks_do_not_make_pings():
    rng, n = np.random.default_rng(2), 0
    for _ in range(40):
        n += len(trial(Tank(noise=.004, clicks_hz=40), 0, 1e6, 35000, rng))
    assert n <= 1                                                 # 10 s with 400 broadband clicks


def test_channel_phase_offset_calibration():
    offs = [0.0, 0.6]
    bad, = trial(Tank(noise=1e-5), .2, 10, 35000, np.random.default_rng(0), offset=offs)
    good, = trial(Tank(noise=1e-5), .2, 10, 35000, np.random.default_rng(0), cfg={'phase_offset': offs}, offset=offs)
    assert err(bad.bearing, .2) > math.radians(15) and err(good.bearing, .2) < math.radians(2)


def test_a_distant_third_hydrophone_does_not_spoil_the_answer():
    wide = [*PAIR, [0, .55]]
    rng, e2, e3 = np.random.default_rng(3), [], []
    for _ in range(60):
        brg, r, f = rng.uniform(-1, 1), rng.uniform(5, 20), rng.uniform(25e3, 45e3)
        tank, seed = Tank(noise=.004), int(rng.integers(1 << 30))
        for el, out in ((PAIR, e2), (wide, e3)):
            ps = trial(tank, brg, r, f, np.random.default_rng(seed), el)
            out += [math.degrees(err(ps[0].bearing, brg))] if ps else []
    assert np.median(e3) < np.median(e2) + 1 and np.percentile(e3, 90) < np.percentile(e2, 90) + 2


def test_wide_pair_alone_gives_a_coarse_bearing():
    """Hydrophones on the two hulls, 0.55 m apart: no usable phase, envelope delay only."""
    rng, e = np.random.default_rng(8), []
    for _ in range(50):
        brg = rng.uniform(-.8, .8)
        ps = trial(Tank(noise=.004), brg, rng.uniform(5, 20), rng.uniform(25e3, 45e3), rng, [[0, -.275], [0, .275]])
        e += [math.degrees(err(ps[0].bearing, brg))] if ps else []
    assert len(e) > 45 and np.median(e) < 20                      # good enough to turn the right way, not to home


def test_third_hydrophone_ahead_resolves_the_mirror():
    ell, rng, right = [*PAIR, [.015, 0]], np.random.default_rng(9), []
    for _ in range(50):
        brg = rng.uniform(-1, 1)
        for b in (brg, math.pi - brg):
            ps = trial(Tank(noise=.004), b, rng.uniform(5, 20), rng.uniform(25e3, 45e3), rng, ell)
            right += [err(GRID[int(ps[0].loglik.argmax())], b) < .3] if ps else []
    assert np.mean(right) > .95


def test_mirror_image_is_resolved_by_turning_and_the_pinger_is_located():
    rng, rx = np.random.default_rng(4), PingerReceiver()
    tr, src = PingerTracker(), np.array([-12.0, 9.0])             # astern to starboard: the front solution is wrong
    conf = []
    for i in range(30):                                           # one ping a second, a gentle arc at 1 m/s
        t = float(i)
        psi = .10 * i
        nav = NavState(t, 10 * math.sin(psi), 10 * (1 - math.cos(psi)), psi)
        d = src - (nav.x, nav.y)
        brg, r = math.atan2(d[1], d[0]) - psi, float(np.hypot(*d))
        x = synth(Tank(noise=.004), PAIR, (r * math.cos(brg), r * math.sin(brg)), 30000, dur=.12, rng=rng)
        for p in rx.feed(x, t + .12):
            tr.update(nav, p)
        b, c = tr.bearing(nav)
        conf.append((err(b, brg) if b is not None else 9, c))
    # near 90 deg (pings 14-22) the mirror image coincides with the truth, so low confidence there is correct
    assert np.degrees(max(e for e, _ in conf[10:])) < 15
    assert conf[11][1] > .9 and min(c for _, c in conf[25:]) > .85
    x, y, s = tr.position()
    assert math.hypot(x - src[0], y - src[1]) < 3 and s < 4


def test_homing_and_switch_to_a_second_pinger():
    """Disruptive sprint: the active pinger changes from START to END; the tracker must let go of the first."""
    rng, rx, tr = np.random.default_rng(5), PingerReceiver(), PingerTracker()
    x = y = psi = 0.0
    a, b = np.array([20.0, 8.0]), np.array([5.0, -25.0])
    reached = switched = None
    for i in range(140):
        src = a if reached is None else b
        d = src - (x, y)
        if np.hypot(*d) < 2.5:
            if reached is None:
                reached = i
                continue
            switched = i
            break
        brg, r = math.atan2(d[1], d[0]) - psi, float(np.hypot(*d))
        nav = NavState(float(i), x, y, psi)
        for p in rx.feed(synth(Tank(noise=.004), PAIR, (r * math.cos(brg), r * math.sin(brg)), 30000, dur=.12, rng=rng), i + .12):
            tr.update(nav, p)
        q, c = tr.bearing(nav)
        psi += float(np.clip(q or 0, -.35, .35))
        x += math.cos(psi); y += math.sin(psi)
    assert reached is not None and reached < 40
    assert switched is not None and switched - reached < 70


def horn(fs, freq, pulses, dur, rng, snr_db=6, start=.7):
    t = np.arange(int(dur * fs)) / fs
    x = np.zeros_like(t)
    for a, b in pulses:
        m = (t >= start + a) & (t < start + b)
        x[m] = np.sin(2 * np.pi * freq * t[m]) + .4 * np.sin(4 * np.pi * freq * t[m])
    n = np.cumsum(rng.normal(0, 1, len(t)))                       # brown wind noise plus white hiss
    n = n - np.convolve(n, np.ones(200) / 200, 'same')
    n = n / n.std() + .5 * rng.normal(0, 1, len(t))
    return x + n * 10 ** (-snr_db / 20) * .8


@pytest.mark.parametrize('freq', [600, 800, 1000])
@pytest.mark.parametrize('snr', [0, 12])
def test_horn_blast_count_and_frequency(freq, snr):
    rng, fs = np.random.default_rng(6), 16000
    for count, pulses in ((1, [(0, 1.0)]), (2, [(0, .5), (1.0, 1.5)])):
        for k in range(6):
            x, det, got = horn(fs, freq * rng.uniform(.95, 1.05), pulses, 3.2, rng, snr), HornDetector(fs), []
            for i in range(0, len(x), 1600):
                b = det.feed(x[i:i + 1600], (i + 1600) / fs)
                got += [b] if b else []
            assert [(g.count, g.freq) for g in got] == [(count, freq)]


def test_horn_ignores_noise_music_and_wrong_lengths():
    rng, fs, det, n = np.random.default_rng(7), 16000, HornDetector(16000), 0
    t = np.arange(20 * fs) / fs
    speech = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .15 * np.sin(2 * np.pi * 3 * t + k))) / fs) * (np.sin(2 * np.pi * 2.3 * t + k) > 0)
                 for k, f in enumerate((180, 420, 900)))
    for x in (rng.normal(0, 1, len(t)), speech, horn(fs, 800, [(0, 3.0)], 20, rng), horn(fs, 800, [(0, .1)], 20, rng)):
        for i in range(0, len(x), 1600):
            n += det.feed(x[i:i + 1600], (i + 1600) / fs) is not None
        det.reset()
    assert n == 0
