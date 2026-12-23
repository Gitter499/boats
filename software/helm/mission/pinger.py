"""Where is the pinger? Fuses single bearings taken from different places into a position or a choice among known floats.

Two hydrophones side by side measure only sin(bearing): a source ahead to starboard and its mirror image astern to starboard
sound the same. helm.acoustics reports the forward one of the two. Everything here is therefore done in sin(bearing), which
treats both alike; turning and moving the boat sorts them out, because the mirror image moves with the boat and the pinger does not.
"""
from __future__ import annotations
import math
from typing import Optional, Sequence

import numpy as np

from helm.types import Context


class PingerMap:
    """Stores every ping with where the boat was. Outliers (echoes, false peaks) are part of the likelihood, so a few
    wild bearings only slow the decision down."""

    def __init__(self, sigma_sin: float = 0.17, outlier: float = 0.15):
        self.k, self.out = 1.0 / sigma_sin ** 2, outlier
        self.peak = math.sqrt(self.k / (2 * math.pi))
        self.pings: list = []                    # x, y, psi, sin(bearing)
        self.trail: list = []                    # x, y, number of pings heard before being there

    def reset(self) -> None:
        self.pings, self.trail = [], []

    def add(self, ctx: Context) -> bool:
        n = ctx.nav
        if not self.trail or math.hypot(n.x - self.trail[-1][0], n.y - self.trail[-1][1]) > 0.25:
            self.trail.append((n.x, n.y, len(self.pings)))
        if ctx.pinger_bearing is None:
            return False
        self.pings.append((n.x, n.y, n.psi, math.sin(ctx.pinger_bearing)))
        return True

    def _each(self, xy) -> np.ndarray:
        """Log-likelihood of every ping (rows) for a source at each of the points (columns)."""
        xy = np.asarray(xy, float).reshape(-1, 2)
        p = np.array(self.pings).reshape(-1, 4)
        e = np.sin(np.arctan2(xy[None, :, 1] - p[:, None, 1], xy[None, :, 0] - p[:, None, 0]) - p[:, None, 2]) - p[:, None, 3]
        return np.log((1 - self.out) * self.peak * np.exp(-0.5 * self.k * e * e) + self.out / 2)

    def _grid(self, center, half: float = 16.0) -> np.ndarray:
        g = np.arange(-half, half + 0.5, 1.0)
        return np.stack(np.meshgrid(g + center.x, g + center.y, indexing='ij'), axis=-1).reshape(-1, 2)

    def locate(self, center, first: int = 0) -> Optional[tuple[float, float]]:
        """Most likely point on a 1 m grid around center, from ping number `first` on: used while the float is not on the map."""
        if len(self.pings) - first < 2:
            return None
        xy = self._grid(center)
        return tuple(float(v) for v in xy[int(self._each(xy)[first:].sum(axis=0).argmax())])

    # Both estimators return log-probabilities for each candidate plus one more: "the pinger is on none of these floats", i.e.
    # anywhere around center. That keeps the boat from settling for the best of the floats it happens to have seen.
    def fixed(self, candidates: Sequence, center, first: int = 0) -> np.ndarray:
        """A pinger that has not moved since ping number `first`."""
        L = np.append(self._each([(c.x, c.y) for c in candidates])[first:].sum(axis=0), self._elsewhere(center)[first])
        return L - np.logaddexp.reduce(L)

    def _elsewhere(self, center) -> np.ndarray:
        """Entry k: log-likelihood of pings k, k+1, ... for one source at an unknown place on the grid."""
        each = self._each(self._grid(center))
        tail = np.vstack([np.cumsum(each[::-1], axis=0)[::-1], np.zeros(each.shape[1])])
        return np.logaddexp.reduce(tail, axis=1) - math.log(each.shape[1])

    def hop(self, candidates: Sequence, center, radius: float, slack: int = 2) -> np.ndarray:
        """Which float is START, if the pinger sounds at START until the boat comes within `radius` of it and at END from then on?

        The boat cannot tell when it "arrives" before it knows which float is START, so all (START, END) pairs are judged
        together, each with the change at the moment that START was first reached. Pings around that moment (from 1.5 radii
        away to `slack` pings after) may come from either, because how the change is triggered on the day is not known."""
        n, N = len(candidates), len(self.pings)
        each = np.hstack([self._each([(c.x, c.y) for c in candidates]), np.full((N, 1), math.log(0.5))])     # last column: elsewhere
        cum, far = np.vstack([np.zeros(n + 1), np.cumsum(each, axis=0)]), self._elsewhere(center)
        trail, L = np.array(self.trail), np.empty(n + 1)
        for i, c in enumerate(candidates):
            d = np.hypot(trail[:, 0] - c.x, trail[:, 1] - c.y)
            hit = np.nonzero(d < radius)[0]
            when = [(N, N)] if not len(hit) else []              # not there yet
            if len(d) and d.min() < 1.5 * radius:                # there, or on a map that is a little off perhaps there
                k = int(hit[0]) if len(hit) else int(d.argmin())
                out = np.nonzero(d[:k] >= 1.5 * radius)[0]
                when.append((int(trail[out[-1] + 1, 2]) if len(out) else 0, min(N, int(trail[k, 2]) + slack)))
            L[i] = -math.log(n * len(when))
            each_way = []
            for before, after in when:
                either = np.logaddexp(each[before:after, i, None], each[before:after]).sum(axis=0) - (after - before) * math.log(2)
                end = either + np.append(cum[N, :n] - cum[after, :n], far[after])
                each_way.append(cum[before, i] + np.logaddexp.reduce(np.delete(end, i)))
            L[i] += np.logaddexp.reduce(each_way)
        L[n] = far[0]
        return L - np.logaddexp.reduce(L)

    @staticmethod
    def pick(logp: np.ndarray, ratio: float) -> tuple[Optional[int], Optional[int]]:
        """(most likely candidate, the same if it is `ratio` times likelier than anything else); None for "none of these"."""
        o = np.argsort(logp)[::-1]
        best = int(o[0]) if o[0] < len(logp) - 1 else None
        return best, best if logp[o[0]] - logp[o[1]] > math.log(ratio) else None
