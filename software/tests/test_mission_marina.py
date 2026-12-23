"""Reading the two-colour flash from a camera that misses and misreads frames."""
import numpy as np
import pytest

from helm.mission.marina import FlashReader
from helm.types import Color

R, B, K, Y = Color.RED, Color.BLUE, Color.BLACK, Color.YELLOW


def looks(pair, rng, on=1.0, gap=0.4, pause=1.6, rate=10, p_miss=0.08, p_wrong=0.02, secs=20):
    period, t0 = 2 * on + gap + pause, rng.uniform(0, 4)
    for k in range(int(secs * rate)):
        t = k / rate
        s = (t + t0) % period
        c = pair[0] if s < on else pair[1] if on + gap <= s < 2 * on + gap else K
        if rng.random() > p_miss:
            yield t, c if rng.random() > p_wrong else (R, B, K, Y)[rng.integers(4)]


@pytest.mark.parametrize('pair', [(R, B), (B, R), (R, R), (B, B)])
def test_flash_pairs_are_read_through_missed_and_misread_frames(pair):
    right = wrong = 0
    for seed in range(100):
        r = FlashReader()
        out = None
        for t, c in looks(pair, np.random.default_rng(seed)):
            out = r.push(t, c)
            if out:
                break
        right += out == pair
        wrong += out is not None and out != pair
    assert right >= 97 and wrong <= 1, (right, wrong)


def test_no_pair_is_read_from_a_fire_or_a_dark_window():
    for steady in (R, K):
        for seed in range(30):
            rng, r = np.random.default_rng(seed), FlashReader()
            assert not any(r.push(k / 10, steady) for k in range(200) if rng.random() > 0.1)
