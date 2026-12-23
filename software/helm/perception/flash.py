"""Temporal light decoding: steady / flashing / off for one beacon, and the marina window's two-colour sequence.

Input is per-frame samples; nothing here knows about images, so the tracker, the simulator and log replay share it.
Flash rates are not in the 2027 primer: the defaults resolve on/off phases of 0.10-1.4 s (about 0.35-5 Hz at 15 fps).
"""
from __future__ import annotations
from collections import deque
from typing import Optional

from helm.types import Color, Light


class FlashDecoder:
    """Run-length decoder over (t, lit) samples. Short glitches and single-frame dropouts are ignored."""

    def __init__(self, window_s: float = 3.5, hold_s: float = 1.5, min_run_s: float = 0.09, gap_s: float = 0.2):
        self.window_s, self.hold_s, self.min_run_s, self.gap_s = window_s, hold_s, min_run_s, gap_s
        self._s: deque[tuple[float, bool, bool]] = deque()      # t, lit, source already said FLASHING
        self.state = Light.UNKNOWN

    def push(self, t: float, lit: bool, flashing: bool = False) -> Light:
        self._s.append((t, lit, flashing))
        while self._s and t - self._s[0][0] > self.window_s:
            self._s.popleft()
        self.state = self._decode(t)
        return self.state

    def _runs(self) -> list[list]:
        """[lit, t_start, t_end, samples]; a hole in a densely sampled lit run is an off phase we could not see."""
        runs: list[list] = []
        prev = None
        for t, lit, _ in self._s:
            if prev is not None and lit and runs[-1][0] and t - prev > self.gap_s and runs[-1][3] >= 3 \
                    and (prev - runs[-1][1]) / (runs[-1][3] - 1) < 0.5 * self.gap_s:
                runs.append([False, prev, t, 2])
            if not runs or runs[-1][0] != lit:
                if runs:                                         # a phase lasts until the next one starts
                    runs[-1][2] = t
                runs.append([lit, t, t, 0])
            runs[-1][2] = t
            runs[-1][3] += 1
            prev = t
        # drop glitches (interior runs that are one sample or too short), then merge neighbours of equal state
        out: list[list] = []
        for i, r in enumerate(runs):
            if 0 < i < len(runs) - 1 and (r[3] < 2 or r[2] - r[1] < self.min_run_s):
                r = [not r[0], *r[1:]]
            if out and out[-1][0] == r[0]:
                out[-1][2] = r[2]; out[-1][3] += r[3]
            else:
                out.append(r)
        if len(out) > 1 and out[-1][3] < 2:                      # newest run not established yet
            out.pop()
        return out

    def _decode(self, t: float) -> Light:
        recent = [f for ts, _, f in self._s if t - ts <= 1.5]
        if 2 * sum(recent) > len(recent):
            return Light.FLASHING
        runs = self._runs()
        lit, t0, t1, _ = runs[-1]
        if t1 - t0 >= self.hold_s:                               # longer than any plausible flash phase
            return Light.STEADY if lit else Light.OFF
        if len(runs) >= 4 or (len(runs) == 3 and self.state in (Light.UNKNOWN, Light.FLASHING)):
            return Light.FLASHING
        return self.state


class SequenceDecoder:
    """Decodes a repeating two-pulse colour sequence, e.g. RED, BLUE, pause, RED, BLUE, pause ...

    The longer dark gap marks the start of a sequence, so the order is never guessed: with equal gaps (or no gap)
    `result` stays None. RED,RED and BLUE,BLUE work as long as there is any dark gap between the two pulses.
    """

    def __init__(self, min_pulse_s: float = 0.12, min_gap_s: float = 0.17, window_s: float = 20.0, confirm: int = 2):
        self.min_pulse_s, self.min_gap_s, self.window_s, self.confirm = min_pulse_s, min_gap_s, window_s, confirm
        self._pulses: list[list] = []                            # color, t_start, t_end, samples
        self.result: Optional[tuple[Color, Color]] = None

    def push(self, t: float, color: Optional[Color]) -> Optional[tuple[Color, Color]]:
        """color None (or BLACK/UNKNOWN) means dark this frame. Frames without a detection need not be pushed."""
        p = self._pulses
        if color not in (None, Color.BLACK, Color.UNKNOWN):
            if p and p[-1][0] == color and t - p[-1][2] <= self.min_gap_s:
                p[-1][2] = t; p[-1][3] += 1
            else:
                p.append([color, t, t, 1])
        while p and t - p[0][1] > self.window_s:
            p.pop(0)
        self.result = self._decode(t) or self.result
        return self.result

    def _decode(self, t: float) -> Optional[tuple[Color, Color]]:
        good: list[list] = []
        lit_until = -1e9                                         # end of light of any colour since the last good pulse
        for q in self._pulses:
            joined = good and q[1] - lit_until <= self.min_gap_s
            if q[2] - q[1] >= self.min_pulse_s and q[3] >= 2:
                if joined and good[-1][0] == q[0]:
                    good[-1][2] = q[2]                           # rejoin a pulse split by misread frames
                else:
                    good.append(list(q))
                lit_until = q[2]
            elif joined:
                lit_until = q[2]
        if len(good) < 2 * self.confirm:
            return None
        gaps = [b[1] - a[2] for a, b in zip(good, good[1:])]
        lo, hi = min(gaps), max(gaps)
        if hi - lo < max(0.2, 0.35 * hi):
            return None
        cut, groups = 0.5 * (lo + hi), [[good[0]]]
        for g, q in zip(gaps, good[1:]):
            groups.append([q]) if g > cut else groups[-1].append(q)
        if t - good[-1][2] <= cut:
            groups = groups[:-1]                                 # still being shown
        seqs = [tuple(q[0] for q in g) for g in groups[1:]]      # the first group may have been joined half way
        if len(groups[0]) == 2:
            seqs.insert(0, tuple(q[0] for q in groups[0]))
        tail = seqs[-self.confirm:]
        return tail[0] if len(tail) == self.confirm and len(set(tail)) == 1 and len(tail[0]) == 2 else None
