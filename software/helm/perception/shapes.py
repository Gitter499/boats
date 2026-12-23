"""Reads the black symbol on a white panel: sail shapes, slip digits 1-3, and the diamond on beacon floats.

The symbol is normalised to its bounding box (which cancels size and most perspective) and correlated with a template
bank. Digit templates are drawn from strokes in several styles, not from one font, because the banner font is unknown.
"""
from __future__ import annotations
import math
from functools import lru_cache
from typing import Iterable, Optional

import cv2
import numpy as np

from helm.types import Shape

N = 24
SAILS = (Shape.TRIANGLE, Shape.SQUARE, Shape.CIRCLE, Shape.CRUCIFORM)
DIAMOND = 'diamond'


def _arc(cx, cy, rx, ry, a0, a1, n=16):
    a = np.radians(np.linspace(a0, a1, n))
    return np.column_stack([cx + rx * np.cos(a), cy + ry * np.sin(a)])


def _strokes():
    """label -> stroke variants in a unit box, y down."""
    two = np.vstack([_arc(.5, .30, .36, .26, 190, 360 + 40), [(.12, .96)]])
    return {
        1: [[np.array([(.5, 0), (.5, 1)]), np.array([(.5, .02), (.18, .24)])],
            [np.array([(.5, 0), (.5, 1)]), np.array([(.5, .02), (.15, .26)]), np.array([(.12, 1), (.88, 1)])]],
        2: [[two, np.array([(.12, .96), (.9, .96)])],
            [np.array([(.1, .05), (.88, .05), (.88, .5), (.12, .5), (.12, .96), (.9, .96)])]],
        3: [[_arc(.44, .27, .36, .24, 200, 440), _arc(.44, .73, .40, .25, 280, 520)],
            [np.array([(.12, .04), (.84, .04), (.42, .42)]), _arc(.42, .69, .42, .28, 270, 510)]],
    }


def _solid(label, im, c, s):
    p = {Shape.TRIANGLE: [(-1, 1), (1, 1), (0, -1)], Shape.SQUARE: [(-1, -1), (1, -1), (1, 1), (-1, 1)],
         DIAMOND: [(0, -1), (1, 0), (0, 1), (-1, 0)]}.get(label)
    if label == Shape.CIRCLE:
        p = _arc(0, 0, 1, 1, 0, 360, 48)
    return np.array(p, float) * s + c


@lru_cache(None)
def _bank() -> tuple[np.ndarray, list]:
    rows, labels = [], []

    def add(label, mask, tilt):
        h, w = mask.shape
        if tilt:
            mask = cv2.warpAffine(mask, cv2.getRotationMatrix2D((w / 2, h / 2), tilt, 1), (w, h))
        rows.append(_unit(normalise(mask.astype(np.float32) / 255))); labels.append(label)

    for tilt in (-14, -7, 0, 7, 14):
        for label in (Shape.TRIANGLE, Shape.SQUARE, Shape.CIRCLE, DIAMOND):
            im = np.zeros((160, 160), np.uint8)
            cv2.fillPoly(im, [_solid(label, im, 80, 50).astype(np.int32)], 255)
            add(label, im, tilt)
        for arm in (.26, .34, .44):
            im = np.zeros((160, 160), np.uint8)
            a = int(50 * arm)
            im[80 - a:80 + a, 30:130] = 255; im[30:130, 80 - a:80 + a] = 255
            add(Shape.CRUCIFORM, im, tilt)
        for digit, variants in _strokes().items():
            for strokes in variants:
                for thick in (9, 15, 21):
                    im = np.zeros((160, 160), np.uint8)
                    for s in strokes:
                        cv2.polylines(im, [(s * (62, 96) + (49, 32)).astype(np.int32)], False, 255, thick)
                    add(digit, im, tilt)
    return np.array(rows, np.float32), labels


def _unit(v: np.ndarray) -> np.ndarray:
    v = v.ravel() - v.mean()
    return v / (np.linalg.norm(v) + 1e-6)


def normalise(soft: np.ndarray) -> np.ndarray:
    """Crop to the half-height bounding box and resample to N x N."""
    ys, xs = np.nonzero(soft > .5)
    if len(ys) < 4:
        return np.zeros((N, N), np.float32)
    c = soft[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return cv2.resize(c, (N, N), interpolation=cv2.INTER_AREA if min(c.shape) >= N else cv2.INTER_LINEAR)


def classify(soft: np.ndarray, allowed: Optional[Iterable] = None) -> tuple[object, float, float]:
    """soft: darkness of each pixel, 0 panel ... 1 symbol. -> (label, correlation 0-1, margin over the runner-up)."""
    n = normalise(soft)
    tall = np.ptp(np.nonzero(soft > .5)[0]) + 1 if n.any() else 0
    if tall < 5:
        return None, 0.0, 0.0
    bank, labels = _bank()
    v = n.ravel() - n.mean()
    fill = float(n.mean())
    norm = np.linalg.norm(v)
    score = bank @ (v / norm) if norm > .05 * N else np.zeros(len(labels), np.float32)
    best: dict = {}
    for lab, s in zip(labels, score):
        if lab != Shape.SQUARE:
            best[lab] = max(best.get(lab, 0.0), float(s))
    # an upright square fills its box, so it has no contrast to correlate: judge it by fill instead
    best[Shape.SQUARE] = max(float(np.interp(fill, (.84, .95), (0, 1))),
                             max((float(s) for lab, s in zip(labels, score) if lab == Shape.SQUARE), default=0) * .9)
    if fill > .9:
        best = {k: s * (1 if k == Shape.SQUARE else .7) for k, s in best.items()}
    if allowed is not None:
        allowed = set(allowed)
        best = {k: s for k, s in best.items() if k in allowed}
    rank = sorted(best.items(), key=lambda kv: -kv[1])
    second = rank[1][1] if len(rank) > 1 else 0.0
    return rank[0][0], rank[0][1], rank[0][1] - second
