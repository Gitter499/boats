"""Live audio path: raw 32-bit samples from a recorder process to pings and blasts."""
import math
import time

import numpy as np
import pytest

from helm.acoustics.source import AudioReader, HornListener, PingerListener
from helm.acoustics.synth import Tank, synth

PAIR = [[0.0, -0.0075], [0.0, 0.0075]]


class BlockClock:
    """Advances by one block per call, so a file replayed at full speed still looks like real time."""
    def __init__(self, dt): self.t, self.dt = 0.0, dt
    def __call__(self): self.t += self.dt; return self.t


def save(path, x):
    (np.clip(x, -1, 1) * (2 ** 31 - 1)).astype('<i4').tofile(path)


def wait(cond, seconds=30):
    t0 = time.monotonic()
    while not cond() and time.monotonic() - t0 < seconds:
        time.sleep(.02)
    return cond()


def test_pings_in_a_recording_come_out_with_their_bearing(tmp_path):
    rng, brg = np.random.default_rng(0), .4
    one = synth(Tank(noise=.003), PAIR, (12 * math.cos(brg), 12 * math.sin(brg)), 35000, dur=1.0, t_ping=.3, rng=rng)
    save(tmp_path / 'a.raw', np.tile(one, (3, 1)) * .3)
    ears = PingerListener({'command': f"cat {tmp_path / 'a.raw'}"}, clock=BlockClock(.05))
    try:
        got = []
        assert wait(lambda: got.extend(ears.poll()) or len(got) >= 3)
        assert len(got) == 3 and np.diff([p.t for p in got]) == pytest.approx([1.0, 1.0], abs=.002)
        assert all(abs(p.bearing - brg) < math.radians(8) for p in got)
        assert ears.bearing(got[-1].t + 1) == got[-1].bearing and ears.bearing(got[-1].t + 5) is None
        assert ears.snr_db(got[-1].t) > 6
    finally:
        ears.close()


def test_missing_sound_card_is_reported_and_retried():
    r = AudioReader(lambda x, t: None, command='sh -c "echo no such card >&2; exit 1"', restart_s=.05)
    try:
        assert wait(lambda: r.restarts >= 2 and r.error == 'no such card')
        assert not r.ok(time.monotonic())
    finally:
        r.close()
    r = AudioReader(lambda x, t: None, command='/does/not/exist', restart_s=.05)
    try:
        assert wait(lambda: r.restarts >= 1 and 'No such file' in r.error)
    finally:
        r.close()


def test_two_blasts_from_the_deck_microphone(tmp_path):
    fs, rng = 48000, np.random.default_rng(1)
    t = np.arange(4 * fs) / fs
    on = ((t > .7) & (t < 1.2)) | ((t > 1.7) & (t < 2.2))
    save(tmp_path / 'h.raw', (.2 * on * np.sin(2 * np.pi * 800 * t) + rng.normal(0, .02, len(t)))[:, None])
    ears = HornListener(fs=fs, command=f"cat {tmp_path / 'h.raw'}", clock=BlockClock(.05))
    try:
        got = []
        assert wait(lambda: got.extend(ears.poll()) or got)
        assert [(b.count, b.freq) for b in got] == [(2, 800.0)]
    finally:
        ears.close()
