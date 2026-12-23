"""Camera detector: frame -> Detections. Classical OpenCV pipeline that needs no training data, plus an ONNX hook.

Classical pipeline, one frame:
  1. RGB565 lookup table assigns each pixel a hue class; grey level against the water in the same rows finds black.
  2. Dark blobs with a bright, neutral, bounded surround are symbols on a white panel. The symbol, what is above it
     (lamp) and below it (hull), and the range geometry decide: beacon float, delivery vessel or dock banner.
  3. Remaining coloured/dark blobs become balls, far beacons, hulls or lit windows by shape.
  4. Every candidate is ranged by size and by waterline; if the two disagree it is not floating on our water: dropped.
     This is what removes shirts, tents, trees and the sun.

Per-frame light state is raw: lit -> Light.UNKNOWN plus colour, dark -> Light.OFF. Flashing is decoded by the Tracker,
which can associate frames while the boat moves.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, replace
from typing import Callable, Iterator, Optional, Protocol, Sequence

import cv2
import numpy as np

from helm.types import Color, Detection, Kind, Light, Shape
from helm.perception.camera import CameraModel
from helm.perception.shapes import DIAMOND, SAILS, classify

DEFAULTS = {
    'backend': 'classical', 'onnx': {}, 'max_range': 18.0, 'min_conf': 0.25,
    'sigma_att_imu': 0.012, 'sigma_att_none': 0.030, 'gate_sigma': 3.0,
    'hue': {'red': {'h': [[0, 7], [170, 179]], 's': 115, 'v': 45}, 'orange': {'h': [[8, 16]], 's': 130, 'v': 60},
            'yellow': {'h': [[17, 34]], 's': 120, 'v': 60}, 'green': {'h': [[42, 93]], 's': 105, 'v': 40},
            'blue': {'h': [[101, 130]], 's': 150, 'v': 45}},
    'black': {'of_median': 0.64, 'of_dark_water': 0.80, 'max': 95, 'hull': 0.38},
    'sizes': {'ball': [[0.203, 0.05], [0.368, 0.05]], 'float': [0.355, 0.09], 'sail_h': [0.41, 0.15], 'sail_mark': [0.285, 0.20],
              'float_mark': [0.125, 0.30, 0.10], 'lamp': [0.19, 0.25, 0.25], 'column': [0.34, 0.18],
              'banner': [0.61, 0.07], 'banner_z': 0.32, 'banner_digit': [[0.40, 0.15, 0.62], [0.16, 0.25, 0.46]],
              'hull_l': [1.15, 0.20], 'window': [0.16, 0.30]},
}
HUES = (Color.RED, Color.ORANGE, Color.YELLOW, Color.GREEN, Color.BLUE)
LAMPS = (Color.RED, Color.GREEN, Color.BLUE)
EDGE = 1.0                                      # px lost in total at the blurred outline of a segmented object


@dataclass
class Blob:
    color: Color
    x: int; y: int; w: int; h: int
    area: int
    cu: float                                   # centroid column
    mask: np.ndarray                            # bool, bounding-box sized
    used: bool = False
    shaded: bool = False                        # dark part of a coloured object

    @property
    def x1(self): return self.x + self.w

    @property
    def y1(self): return self.y + self.h

    @property
    def fill(self): return self.area / (self.w * self.h)


@dataclass
class Panel:
    x: float; y: float; w: float; h: float      # w is measured at the base
    level: float                                # grey level of the white
    marks: list                                 # Blobs
    taper: float                                # width at the top / width at the base


class Backend(Protocol):
    def detect(self, img: np.ndarray, t: float, roll: float, pitch: float, sigma_att: float) -> list[Detection]: ...


def merged(cfg: Optional[dict], defaults: dict) -> dict:
    cfg = cfg or {}
    return {k: merged(cfg.get(k), v) if isinstance(v, dict) and v else cfg.get(k, v) for k, v in defaults.items()}


def build_lut(hue_cfg: dict) -> np.ndarray:
    """65536-entry table, BGR565 -> 0 or 1 + index into HUES."""
    v = np.arange(65536, dtype=np.uint32)
    bgr = np.stack([(v & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v >> 11) * 255 // 31], -1).astype(np.uint8)
    hsv = cv2.cvtColor(bgr[None], cv2.COLOR_BGR2HSV)[0]
    lut = np.zeros(65536, np.uint8)
    for i, c in enumerate(HUES):
        r = hue_cfg[c.value]
        ok = np.zeros(65536, bool)
        for lo, hi in r['h']:
            ok |= (hsv[:, 0] >= lo) & (hsv[:, 0] <= hi)
        lut[ok & (hsv[:, 1] >= r['s']) & (hsv[:, 2] >= r['v'])] = i + 1
    return lut


def pct(v, p) -> float:
    """Nearest-rank percentile; ten times faster than np.percentile on the short vectors used here."""
    v = np.sort(v, axis=None)
    return float(v[int(p / 100 * (len(v) - 1) + .5)])


def fit_line(x, y) -> tuple[float, float]:
    """np.polyfit(x, y, 1) without the overhead."""
    mx, my = x.mean(), y.mean()
    dx = x - mx
    k = float(dx @ (y - my)) / max(float(dx @ dx), 1e-9)
    return k, float(my - k * mx)


class ClassicalBackend:
    def __init__(self, cam: CameraModel, cfg: Optional[dict] = None):
        self.cam, self.cfg = cam, merged(cfg, DEFAULTS)
        self.lut = build_lut(self.cfg['hue'])
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

    # -- pixels to blobs ------------------------------------------------------------------------------------------
    def _segment(self, bgr: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict]:
        """bgr: region of interest. -> smoothed image, grey, {color: [Blob]}"""
        self._soft = soft = cv2.blur(bgr, (3, 3))
        code = cv2.cvtColor(soft, cv2.COLOR_BGR2BGR565).view(np.uint16)[..., 0]
        try:
            classes = cv2.LUT(code, self.lut)                       # 16-bit tables need a recent OpenCV
        except cv2.error:
            classes = np.take(self.lut, code, mode='clip')
        self._grey = grey = cv2.cvtColor(soft, cv2.COLOR_BGR2GRAY)
        # water brightness by row band; median and dark decile
        H, b = grey.shape[0], 8
        rows = grey[:H // b * b, ::5].reshape(H // b, b, -1)[:, ::3].reshape(H // b, -1)
        k10, k50, k85 = rows.shape[1] // 10, rows.shape[1] // 2, int(.85 * rows.shape[1])
        part = np.partition(rows, (k10, k50, k85), axis=1).astype(np.float32)
        q = self.cfg['black']
        # A black hull close by fills a tenth of the row, or even half, and must not count as water. The dark decile of water
        # stays above .66 of its median, and the median above .62 of the bright end (.85 is typical).
        lo, mid, hi = part[:, k10], part[:, k50], part[:, k85]
        mid = np.where((mid < .5 * hi) & (mid < 1.2 * lo), .85 * hi, np.maximum(mid, .62 * hi))     # flat and dark: that is hull
        lim = np.minimum(np.minimum(q['of_median'] * mid, q['of_dark_water'] * np.maximum(lo, .66 * mid)), q['max'])
        self._water = np.repeat(np.maximum(part[:, k50], .85 * hi), b)      # typical level of open water in the row
        lim = np.ceil(cv2.resize(lim.astype(np.float32)[:, None], (1, H), interpolation=cv2.INTER_LINEAR)).astype(np.uint8)
        out = {c: self._blobs(cv2.compare(classes, i + 1, cv2.CMP_EQ), c) for i, c in enumerate(HUES)}
        out[Color.BLACK] = self._blobs(cv2.compare(grey, np.repeat(lim.reshape(-1, 1), grey.shape[1], 1), cv2.CMP_LT), Color.BLACK)
        return soft, grey, out

    def _blobs(self, m: np.ndarray, color: Color, min_area: int = 9) -> list[Blob]:
        """Connected regions. External contours find them 20 times faster than labelling an image that is mostly empty."""
        x, y, w, h = cv2.boundingRect(m)
        if w == 0:
            return []
        m = cv2.morphologyEx(cv2.copyMakeBorder(m[y:y + h, x:x + w], 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=0),
                             cv2.MORPH_CLOSE, self._kernel)
        found = [(*cv2.boundingRect(c), c) for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if len(c) > 5]
        found = sorted((f for f in found if f[2] * f[3] >= min_area), key=lambda f: -f[2] * f[3])[:150]    # glitter storm: the largest
        out = []
        for a, b, c, d, line in found:
            fill = np.zeros((d, c), np.uint8)
            cv2.drawContours(fill, [line], 0, 1, -1, offset=(-a, -b))
            fill &= m[b:b + d, a:a + c]
            area = cv2.countNonZero(fill)
            if area >= min_area:
                cols = cv2.reduce(fill, 0, cv2.REDUCE_SUM, dtype=cv2.CV_32S)[0]
                out.append(Blob(color, a + x - 2, b + y - 2, c, d, area, float(cols @ np.arange(c)) / area + a + x - 2, fill.astype(bool)))
        return out

    # -- white panels -----------------------------------------------------------------------------------------------
    def _panel_around(self, grey, m: Blob, darks: list[Blob]) -> Iterator[Panel]:
        """Candidates for the flat white region around dark blob m, found by walking outwards until the level changes.

        On a panel the walks end on straight edges. On water they end at random, and the candidate is refused.
        """
        H, W = grey.shape
        g = max(2, int(.18 * max(m.w, m.h)))
        x0, y0, x1, y1 = m.x - g, m.y - g, m.x1 + g, m.y1 + g
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            return
        k = max(g // 2, 1)
        med = [pct(q, 50) for q in (grey[y0:y0 + k, x0:x1], grey[y0:y1, x0:x0 + k], grey[y0:y1, x1 - k:x1])]
        level = sorted(med)[1]
        dark = float(grey[m.y:m.y1, m.x:m.x1][m.mask].mean())
        if level < 1.35 * dark + 8 or max(med) - min(med) > .3 * level:
            return
        soft = self._soft
        ink = cv2.mean(soft[m.y:m.y1, m.x:m.x1], m.mask.astype(np.uint8))[:3]
        if max(ink) - min(ink) > .3 * max(ink) + 10:                # symbols are black, not dark blue
            return
        ring = np.concatenate([soft[y0:y0 + k, x0:x1].reshape(-1, 3), soft[y0:y1, x0:x0 + k].reshape(-1, 3),
                               soft[y0:y1, x1 - k:x1].reshape(-1, 3)])
        white = np.sort(ring, 0)[len(ring) // 2].astype(np.float32)
        if np.ptp(white) > .30 * white.max() + 10:                  # not neutral
            return
        # tight tolerance: the only way to see a white panel against equally bright hazy water
        # gap: step over windows, frames and lamps on a dock banner
        out: list[Panel] = []
        size = max(m.w, m.h)
        loose, tight = max(.09 * level, 8.0), max(.045 * level, 5.0)
        k = 5 * size + 10
        X0, Y0 = max(m.x - k, 0), max(m.y - k, 0)
        roi = soft[Y0:m.y1 + k, X0:m.x1 + k]
        off = [cv2.inRange(roi, white - t, white + t) == 0 for t in (loose, tight)]     # pixels that are not panel
        for i, gap in ((0, 0), (1, 0), (0, int(1.8 * size)), (1, int(1.8 * size)))[:4 if min(m.w, m.h) > 6 else 1]:
            p = self._panel_edges(m, darks, level, (off[i], X0, Y0), gap)
            if p and all(abs(p.w - q.w) + abs(p.h - q.h) > .12 * (p.w + p.h) for q in out):
                out.append(p)
                yield p

    def _panel_edges(self, m, darks, level, off, gap) -> Optional[Panel]:
        marks, box = [m], [m.x, m.y, m.x1, m.y1]
        for _ in range(4):                                          # grow over neighbouring marks on the same panel
            ends, other = self._walk(off, box, np.linspace(0, 1, 9), gap), None
            for (d, _), (sx, sy) in zip(ends, ((-1, 0), (1, 0), (0, -1), (0, 1))):
                ex = (box[0] if sx < 0 else box[2]) + sx * (d + 3) if sx else .5 * (box[0] + box[2])
                ey = (box[1] if sy < 0 else box[3]) + sy * (d + 3) if sy else .5 * (box[1] + box[3])
                for q in darks:
                    if q not in marks and max(q.w, q.h) < 3.0 * max(box[2] - box[0], box[3] - box[1]) and q.w < 3 * q.h \
                            and q.x - 3 <= ex <= q.x1 + 3 and q.y - 3 <= ey <= q.y1 + 3:
                        other = q
            if other is None or gap:
                break
            marks.append(other)
            box = [min(box[0], other.x), min(box[1], other.y), max(box[2], other.x1), max(box[3], other.y1)]
        size = max(box[2] - box[0], box[3] - box[1])
        lim = max(2.0, .10 * size)
        if sum(s > lim for _, s in ends) > 1:
            return None
        # side edges row by row; the base is where they stop being straight (the reflection of a float tapers back)
        top, bot = int(box[1] - self._reach[0]), int(box[3] + self._reach[1])
        rows = np.unique(np.linspace(top, bot - 1, min(bot - top, 48)).astype(int))
        self._walk(off, [box[0], top, box[2], bot], (rows - top) / max(bot - 1 - top, 1), gap, True)
        dl, dr = self._sides
        if gap:                                                     # windows interrupt many rows: consensus lines
            fl, inl = self._consensus(rows, dl)
            fr, inr = self._consensus(rows, dr)
            if min(inl.mean(), inr.mean()) < .45:
                return None
            span = np.nonzero(inl | inr)[0]
            lo, hi = span[0], span[-1]
        else:
            fit = self._grow_edges(rows, dl, dr, box)
            if fit is None:
                return None
            fl, fr, lo, hi = fit
        top, bot = rows[lo], rows[hi] + 1
        width = lambda r: box[2] - box[0] + fl[0] * r + fl[1] + fr[0] * r + fr[1]
        l, w, h = box[0] - fl[0] * bot - fl[1], width(bot), bot - top
        if w < 7 or h < 5 or w > 8 * (box[2] - box[0]) or h > 6 * (box[3] - box[1]):
            return None
        taper = width(top) / w
        return Panel(float(l), float(top), float(w), float(h), level, marks, float(taper))

    @staticmethod
    def _consensus(rows, d, tol: float = 2.2):
        """Line through d(rows) with the most inliers."""
        k = np.unique(np.linspace(0, len(rows) - 1, 14).astype(int))
        i, j = np.triu_indices(len(k), 3)
        i, j = k[i], k[j]
        m = (d[j] - d[i]) / (rows[j] - rows[i])
        c = d[i] - m * rows[i]
        ins = np.abs(m[:, None] * rows + c[:, None] - d) < tol
        best = ins[np.argmax(ins.sum(1) - 40 * (np.abs(m) > .5))]
        f = fit_line(rows[best], d[best])
        return f, np.abs(f[0] * rows + f[1] - d) < tol

    @staticmethod
    def _grow_edges(rows, dl, dr, box):
        """Fit both edges on the symbol's rows, then extend up and down while they stay straight."""
        core = (rows >= box[1]) & (rows < box[3])
        if core.sum() < 4:
            return None
        for _ in range(2):
            fl, fr = fit_line(rows[core], dl[core]), fit_line(rows[core], dr[core])
            el, er = np.abs(fl[0] * rows + fl[1] - dl), np.abs(fr[0] * rows + fr[1] - dr)
            w = box[2] - box[0] + pct(dl[core], 50) + pct(dr[core], 50)
            good = np.maximum(el, er) < max(2.2, .06 * w)
            hi = lo = int(np.searchsorted(rows, .5 * (box[1] + box[3])))
            while hi + 1 < len(rows) and good[hi + 1:hi + 3].any():
                hi += 1
            while lo > 0 and good[max(lo - 2, 0):lo].any():
                lo -= 1
            core = np.zeros_like(core)
            core[lo:hi + 1] = good[lo:hi + 1]
            if core.sum() < 4:
                return None
        return (fl, fr, lo, hi) if good[lo:hi + 1].mean() > .7 else None

    def _walk(self, off, box, frac, gap=0, sides_only=False) -> list[tuple[float, float]]:
        """Distance from each side of box (left, right, up, down) to the end of the uniform region: (median, spread).
        off: (mask of pixels that are not panel, its column, its row)."""
        bad, X0, Y0 = off
        H, W = bad.shape
        x0, y0, x1, y1 = (int(round(v)) - o for v, o in zip(box, (X0, Y0, X0, Y0)))
        x0, y0 = max(x0, 0), max(y0, 0)
        K = int(3.4 * max(x1 - x0, y1 - y0)) + 8
        ys = np.minimum(np.maximum((y0 + frac * (y1 - 1 - y0) + .5).astype(int), 0), H - 1)
        lines = [bad[ys, max(x0 - K, 0):x0][:, ::-1], bad[ys, x1:x1 + K]]
        if not sides_only:
            xs = np.minimum(np.maximum((x0 + frac * (x1 - 1 - x0) + .5).astype(int), 0), W - 1)
            lines += [bad[max(y0 - K, 0):y0][:, xs].T[:, ::-1], bad[y1:y1 + K][:, xs].T]
        out, sides = [], []
        for a in lines:
            n = a.shape[1]
            if n < 4:
                out.append((0.0, 99.0)); sides.append(np.zeros(len(frac)))
                continue
            a = a.copy()
            a[:, :2] = False                                        # blurred rim of the symbol itself
            two = a[:, :-1] & a[:, 1:]
            at = two.argmax(1)
            d = np.where(two[np.arange(len(at)), at], at, n).astype(float)
            if gap:                                                 # resume behind an obstacle if white comes back
                k = np.arange(n - 2)
                last = np.maximum.accumulate(np.where(a[:, :-2] | a[:, 1:-1] | a[:, 2:], -1, k), axis=1)
                stop = (k - last >= gap) & (last >= 0)
                first = np.where(stop.any(1), stop.argmax(1), n - 3)
                end = last[np.arange(len(first)), first]
                d = np.where(end >= 0, np.maximum(d, end + 3), d)
            m = pct(d, 50)
            out.append((m, pct(np.abs(d - m), 50)))
            sides.append(d)
        if sides_only:
            self._sides = sides
        else:
            self._reach = pct(sides[2], 85), pct(sides[3], 85)      # lamps shorten some columns
        return out

    def _panels(self, grey, blobs) -> list[tuple]:
        """Every reading of every symbol and the panel around it, see _panel_object."""
        out: list[tuple] = []
        darks = sorted((b for b in blobs[Color.BLACK] if min(b.w, b.h) >= 3 and not b.shaded), key=lambda b: -b.area)[:35]
        for m in darks:
            if m.w >= 2.5 * m.h:
                continue
            for p in self._panel_around(grey, m, darks):
                p.marks += [q for q in darks if q not in p.marks and p.x <= q.x and q.x1 <= p.x + p.w and p.y <= q.y
                            and q.y1 <= p.y + p.h]
                got = self._panel_object(grey, p, blobs)
                out += got
                if any(c[0] > .9 for c in got):                     # no need to try harder
                    break
        return out

    def _read_free(self, m: Blob, allowed) -> object:
        """Read a symbol whose panel edges were not found; the panel level comes from the pixels around it."""
        a, g = max(3, m.h // 5), self._grey
        near = g[max(m.y - a, 0):m.y1 + a, max(m.x - a, 0):m.x1 + a]
        return self._read(g, Panel(m.x, m.y, m.w, m.h, pct(near, 80), [m], 1.0), m, allowed)[0]

    def _read(self, grey, p: Panel, m: Blob, allowed) -> tuple[object, float]:
        a = 2
        sub = grey[max(m.y - a, 0):m.y1 + a, max(m.x - a, 0):m.x1 + a].astype(np.float32)
        lo = pct(sub, 8)
        lab, score, margin = classify(np.clip((p.level - sub) / max(p.level - lo, 1), 0, 1), allowed)
        digit = isinstance(lab, int)
        if score < .62 or margin < .05 or m.h < (10 if digit else 6) or (digit and not (.2 < m.w / m.h < .95)) \
                or (digit and (lab == 1) != (m.w / m.h < .55) and margin < .15):
            return None, 0.0
        return lab, score

    # -- objects ------------------------------------------------------------------------------------------------------
    def detect(self, img: np.ndarray, t: float, roll: float = 0.0, pitch: float = 0.0,
               sigma_att: float = 0.012) -> list[Detection]:
        cam, S = self.cam, self.cfg['sizes']
        hz = [cam.horizon_v(u, roll, pitch) for u in (0, cam.width / 2, cam.width - 1)]
        self._att = (roll, pitch, sigma_att)
        self._t = t
        self.y0 = y0 = int(min(max(min(hz) - .25 * cam.fy, 0), img.shape[0] - 64))
        soft, grey, blobs = self._segment(img[y0:])
        # a base this close under the horizon is farther away than max_range: shore, not course
        near = .6 * cam.fy * cam.mount[2] / self.cfg['max_range']
        self._floats = lambda b: b.y1 + y0 > np.interp(b.cu, (0, cam.width / 2, cam.width), hz) + near
        for d in blobs[Color.BLACK]:                                # the shaded side of a coloured ball is dark too
            d.shaded = any(b.w > .5 * d.w and b.area > .25 * d.area and .6 < b.w / b.h < 1.8 and d.w < 1.4 * b.w
                           and max(d.x, b.x) < min(d.x1, b.x1) and max(d.y, b.y) < min(d.y1, b.y1)
                           and b.x - d.x < .3 * b.w + 2 and d.x1 - b.x1 < .3 * b.w + 2 and b.y - d.y < .4 * b.h + 2
                           and self._floats(b) for c in HUES for b in blobs[c])
        out: list[Detection] = []
        for _, dets, zone, marks in sorted(self._panels(grey, blobs), key=lambda c: -c[0]):
            if dets[0].conf > .35 and not any(m.used for m in marks):       # best reading of each symbol wins
                self._claim(blobs, *zone)
                for m in marks:
                    m.used = True
                out += dets
        out += self._marked_banners(blobs)
        out += self._windows(blobs)
        out += [h for h in self._hulls(blobs) if not any(     # the rest of a hull that was cut in two
            d.kind == Kind.VESSEL and abs(h.bearing - d.bearing) * d.range < 1.2 and abs(h.range - d.range) < .4 * d.range for d in out)]
        out += self._marked_floats(grey, blobs)
        out += self._far_beacons(grey, soft, blobs)
        out += self._lone_lamps(blobs)
        out += self._balls(blobs, out)
        return [d for d in out if d.conf >= self.cfg['min_conf'] and .5 < d.range < self.cfg['max_range']]

    def _det(self, kind, u, v_base, px, size, conf, *, color=Color.UNKNOWN, shape=Shape.NONE, light=Light.UNKNOWN,
             slip=None, elevation=0.0, offset=0.0, bbox=None, use_base=True) -> Optional[Detection]:
        """Locate, gate on the water plane, and package. v_base is in region-of-interest rows."""
        r, p, s_att = self._att
        f = self.cam.locate(u, v_base + self.y0, px, size[0], size[1], r, p, s_att, elevation=elevation,
                            base_offset=offset, use_base=use_base)
        far = self.cfg['max_range']
        if f is None or f.disagreement > self.cfg['gate_sigma'] or f.range > far or f.r_size > 1.6 * far:
            return None
        self._gap, self._r_size = f.disagreement, f.r_size
        conf *= math.exp(-.08 * f.disagreement ** 2)
        x, y, w, h = bbox
        return Detection(self._t, kind, f.bearing, f.range, color, shape, light, round(conf, 3), f.range_sigma,
                         f.bearing_sigma, slip, (x, y + self.y0, x + w, y + h + self.y0))

    def _lamp_for(self, blobs, x0, x1, y_lo, y_hi, w_max, colors=LAMPS) -> Optional[Blob]:
        """Unused coloured blob with its centre in x0..x1, its bottom in y_lo..y_hi, not wider than w_max."""
        c = [b for k in colors for b in blobs[k] if not b.used and x0 <= b.cu <= x1 and y_lo <= b.y1 <= y_hi and b.w <= w_max]
        return max(c, key=lambda b: b.area, default=None)

    def _pale_lamp(self, u: float, y_top: float, w: float) -> tuple[Color, Light]:
        """State of the tube on a float that is w wide, when no saturated blob was found there: haze and a bright sky wash
        a lit lamp out, and calling that dark would look like flashing. Its place is known, so a weak tint is enough."""
        y0, y1, a, b = int(y_top - .50 * w), int(y_top - .12 * w), max(int(.05 * w), 1), max(int(.32 * w), 3)
        c = int(round(u))
        if y0 < 0 or y1 - y0 < 2 or c - 2 * b < 0 or c + 2 * b >= self._soft.shape[1]:
            return Color.BLACK, Light.OFF
        area = self._soft[y0:y1, c - 2 * b:c + 2 * b + 1].astype(np.int16)
        prof = area.mean(0)                                         # columns x BGR
        side = np.r_[prof[:b], prof[-b:]]
        bg = np.sort(side, 0)[len(side) // 2]
        diff = np.abs(prof - bg).max(1)[b:3 * b + 1]                # tube: the column that differs most from both sides
        k = int(np.argmax(np.convolve(diff, np.ones(2 * a + 1), 'same'))) + b
        px = prof[k - a:k + a + 1].mean(0)
        c = self._tint(px, bg)
        return (c, Light.UNKNOWN) if c else (Color.BLACK, Light.OFF)

    @staticmethod
    def _tint(px, bg) -> Optional[Color]:
        """Lamp colour of a washed-out patch (BGR) next to a neutral background, or None."""
        tint = (px - px.min()) - (bg - bg.min()) * px.max() / max(bg.max(), 1)      # colour beyond that of the background
        if np.ptp(px) < .16 * px.max() + 8 or tint.max() < .12 * px.max() + 8:
            return None
        h = int(cv2.cvtColor(np.uint8([[px]]), cv2.COLOR_BGR2HSV)[0, 0, 0])
        return Color.RED if h < 20 or h > 164 else Color.GREEN if 38 <= h < 94 else Color.BLUE if 94 <= h < 134 else None

    def _pane(self, m: Blob, level: float) -> Color:
        """Inside of a window frame: a colour, BLACK if dark, UNKNOWN if it shines without a clear colour."""
        q = self._soft[m.y + m.h // 4:m.y1 - m.h // 4, m.x + m.w // 4:m.x1 - m.w // 4].reshape(-1, 3)
        if len(q) < 9:
            return Color.UNKNOWN
        px, rim = q.mean(0), self._soft[m.y:m.y1, max(m.x - max(m.w // 6, 2), 0):m.x].reshape(-1, 3)
        c = self._tint(px, np.sort(rim, 0)[len(rim) // 2].astype(float) if len(rim) else np.full(3, level))
        return c or (Color.BLACK if px.max() < .97 * level else Color.UNKNOWN)

    def _claim(self, blobs, x0, y0, x1, y1) -> None:
        for bs in blobs.values():
            for b in bs:
                if x0 <= b.cu <= x1 and y0 <= b.y + b.h / 2 <= y1:
                    b.used = True

    def _panel_object(self, grey, p: Panel, blobs) -> list[tuple]:
        """Every reading of the panel that fits the geometry: (score, detections, image zone it explains, marks)."""
        S = self.cfg['sizes']
        u, bot = p.x + p.w / 2, p.y + p.h
        cands: list[tuple] = []
        big = max(p.marks, key=lambda b: b.area)
        box = (p.x, p.y, p.w, p.h)

        # beacon float: lamp or dark tube on top, diamond or digit in the middle, stands in the water
        lamp = self._lamp_for(blobs, p.x + .2 * p.w, p.x + .8 * p.w, p.y - .5 * p.w, p.y + .30 * p.h, .55 * p.w + 1)
        mark, sm = self._read(grey, p, big, (DIAMOND, 1, 2, 3))
        aspect = p.w / p.h
        cone = .5 < p.taper < .88 and p.w > 24                       # the trapezoid itself is evidence
        if 1.0 < aspect < 2.6 and big.w < .62 * p.w and (cone or big.h < 8 or big.fill < (.70 if mark is None else .78)):
            col, state = (lamp.color, Light.UNKNOWN) if lamp else self._pale_lamp(u, p.y, p.w)
            d = self._det(Kind.BEACON, u, bot, p.w + EDGE, S['float'], .55 + .25 * (mark is not None) + .2 * (lamp is not None),
                          color=col, light=state,
                          offset=.1, bbox=(p.x, lamp.y, p.w, bot - lamp.y) if lamp else box)
            if lamp and d:                                          # panel walk stopped early or ran on: trust lamp and symbol
                r, v = self._r_size, big.y + big.h / 2
                e = self._det(Kind.BEACON, u, v, v - lamp.y + EDGE / 2, S['column'], d.conf, color=col, light=state,
                              elevation=S['float_mark'][2], bbox=(p.x, lamp.y, p.w, bot - lamp.y))
                if e and abs(math.log(r / self._r_size)) > .33:
                    d = e
            if d and (mark or lamp or cone or state != Light.OFF or self._grey_tube(grey, big)):    # else: a ball on calm water
                top = lamp.y if lamp else p.y - p.h
                cands.append((d.conf, [d], (p.x - 2, top, p.x + p.w + 2, bot + 2), p.marks))

        # delivery vessel: sail symbol, hull underneath; the sail height is the size cue because yaw does not change it
        sym, ss = self._read(grey, p, big, SAILS)
        hull = [b for c in (Color.YELLOW, Color.ORANGE, Color.BLACK) for b in blobs[c]
                if b.w > .8 * p.w and b.w > 1.3 * b.h and b.x < u < b.x1 and bot - 3 < b.y1 and b.y < bot + .7 * p.h
                and not any(b is m for m in p.marks) and b.y > big.y + .8 * big.h and self._hull_dark(b, sym is not None)]
        hull = max(hull, key=lambda b: b.area, default=None)
        if hull is not None and aspect < 3:
            base = self._hull_base(hull, blobs, u, .25 * p.w)
            for px, size in ((p.h, S['sail_h']), (big.h, S['sail_mark']))[:1 + (sym is not None)]:     # sail edge may be lost in glare
                d = self._det(Kind.VESSEL, u, base, px, size, .5 + .35 * (sym is not None) * ss + .1,
                              color=hull.color, shape=sym or Shape.NONE, offset=.2,
                              bbox=(min(hull.x, p.x), p.y, max(hull.w, p.w), hull.y1 - p.y))
                if d:
                    break
            if d:
                cands.append((d.conf + .15, [d], (hull.x - 2, p.y - .2 * p.h, hull.x1 + 2, hull.y1 + .3 * p.h), p.marks))

        # dock banner: square, stands on the pier; may hold a big digit, or windows and a small digit. The glow of the
        # indicator can hide its lower edge, so the upper edge with the width is an equally good measure.
        if .45 < aspect < 2.2:
            digit = max(((n, s) for m in p.marks if .17 < m.h / p.w < .85 for n, s in [self._read(grey, p, m, (1, 2, 3))] if n),
                        key=lambda q: q[1], default=(None, 0.0))
            side, px = S['banner'], max(p.w, p.h) + EDGE                   # glow shortens the height, a skewed view the width
            fits = [(self._gap, how, q) for how in ((bot, px, side, S['banner_z']), (p.y, px, side, S['banner_z'] + side[0]))
                    if (how[3] > .5 or aspect < 1.3)
                    and (q := self._det(Kind.DOCK, u, how[0], how[1], how[2], .55 + .4 * digit[1], slip=digit[0], elevation=how[3],
                                        bbox=(p.x, p.y, p.w, max(p.h, .9 * p.w))))]
            low = p.y + p.w                                         # lower edge as the width implies
            window, wcol = self._bay_window(blobs, (p.x, p.y, p.x + p.w, low), p.w, p.level)
            lamps = [b for c in LAMPS for b in blobs[c] if not b.used and p.x <= b.cu <= p.x + p.w and b is not window
                     and low - .25 * p.w <= b.y1 <= low + .30 * p.w and b.w <= .55 * p.w]
            ind = max(lamps, key=lambda b: b.area, default=None)
            agree = len(fits) == 2 and p.w > 60 and big.h > .3 * p.w and abs(math.log(fits[0][2].range / fits[1][2].range)) < .12
            if fits and (digit[0] or ind or agree or sum(m.h > .14 * p.w for m in p.marks) > 1):
                _, (v, px, size, z), d = min(fits, key=lambda f: f[0])
                bot = max(bot, low - .1 * p.w)
                place = lambda kind, blob, **kw: self._det(kind, blob.cu if blob else u, v, px, size, .8, elevation=z,
                                                           bbox=(blob.x, blob.y, blob.w, blob.h) if blob else box, **kw)
                lit = [d, place(Kind.BEACON, ind, slip=digit[0], color=ind.color if ind else Color.BLACK,
                                light=Light.UNKNOWN if ind else Light.OFF)]
                if wcol:
                    lit.append(place(Kind.LIGHT, window, color=wcol, light=Light.OFF if wcol == Color.BLACK else Light.UNKNOWN))
                cands.append((d.conf + .1 * bool(ind) + .1 * bool(window), [q for q in lit if q], (p.x - .7 * p.w, p.y - 2, p.x + 1.7 * p.w, bot + p.h), p.marks))
        return cands

    def _hull_dark(self, b: Blob, sail: bool = False) -> bool:
        """A black hull is really black; the planks of a pier under a banner are only darker than the water. Low sun on a hull
        makes them alike, but then the symbol above tells: a pier carries numbers and windows."""
        return b.color != Color.BLACK or \
            self._grey[b.y:b.y1, b.x:b.x1][b.mask].mean() < (1.3 if sail else 1) * self.cfg['black']['hull'] * np.median(self._water[b.y:b.y1 + 8])

    def _sail_between(self, m: Blob, hull: Blob) -> bool:
        """White sail shows between symbol and hull. Without this a black ball cut in two by a glint is a vessel."""
        gap = hull.y - m.y1
        if gap < max(.12 * m.h, 2):
            return False
        strip = self._grey[m.y1 + gap // 4:hull.y - gap // 4, m.x:m.x1]
        return strip.size > 0 and strip.mean() > .9 * np.median(self._water[m.y:hull.y1])

    @staticmethod
    def _hull_base(hull: Blob, blobs, u: float, half: float) -> float:
        """Row where the hull meets the water below u. The hull blob runs on into its reflection, which is broken by ripples,
        and a tilted hull is lower at its ends; the blue board on the side counts as hull."""
        a, b = max(int(u - half), hull.x), min(int(u + half) + 1, hull.x1)
        solid = np.zeros((hull.h, max(b - a, 1)), bool)
        for q in (hull, *blobs[Color.BLUE], *blobs[Color.BLACK]):
            x0, x1, y0, y1 = max(a, q.x), min(b, q.x1), max(hull.y, q.y), min(hull.y1, q.y1)
            if x0 < x1 and y0 < y1:
                solid[y0 - hull.y:y1 - hull.y, x0 - a:x1 - a] |= q.mask[y0 - q.y:y1 - q.y, x0 - q.x:x1 - q.x]
        full = solid.mean(1) > .75
        start = int(np.argmax(full))
        broken = np.nonzero(~full[start:])[0]
        return hull.y + start + (broken[0] if len(broken) else hull.h - start) if full.any() else hull.y1

    def _bay_window(self, blobs, box, side: float, level: float) -> tuple[Optional[Blob], Optional[Color]]:
        """Windows of a banner that is `side` px wide. One answer for the bay: (window, colour) if one is lit, (None, BLACK)
        if windows are seen and all are dark ("the fire is out" is news too), (None, None) if there is nothing to say."""
        x0, y0, x1, y1 = box
        square = lambda b, lo: x0 <= b.cu <= x1 and y0 <= b.y and b.y1 < y1 and .7 < b.w / b.h < 1.45 and lo * side < b.w < .5 * side
        # Red and blue only, says the rule book. A bright window can be white inside with colour only in a ring next to the frame.
        lit = [b for c in (Color.RED, Color.BLUE, Color.ORANGE) for b in blobs[c]
               if not b.used and square(b, .17) and not .5 < b.fill < .75 and b.y1 < y1 - .12 * side]
        if lit:
            w = max(lit, key=lambda b: b.area)
            return w, Color.RED if w.color == Color.ORANGE else w.color     # an overexposed red lamp looks orange
        panes = [m for m in blobs[Color.BLACK] if square(m, .15) and m.fill < .5]
        seen = [(m, self._pane(m, level)) for m in panes]
        for m, c in seen:
            if c not in (Color.BLACK, Color.UNKNOWN):
                return m, c
        return (None, Color.BLACK) if seen and all(c == Color.BLACK for _, c in seen) else (None, None)

    def _windows(self, blobs) -> list[Detection]:
        """Docked close up: a lit square window fills the view and the banner around it is cropped."""
        out = []
        for c in (Color.RED, Color.BLUE):
            for b in blobs[c]:
                if not b.used and min(b.w, b.h) > .09 * self.cam.fx and .7 < b.w / b.h < 1.4 and b.fill > .88 and self._bright(b):
                    d = self._det(Kind.LIGHT, b.cu, b.y1, b.h, self.cfg['sizes']['window'], .55, color=c, use_base=False,
                                  bbox=(b.x, b.y, b.w, b.h))
                    if d:
                        b.used = True
                        out.append(d)
        return out

    def _bright(self, b: Blob) -> bool:
        return self._soft[b.y:b.y1, b.x:b.x1][b.mask].max(1).mean() > 190

    def _marked_banners(self, blobs) -> list[Detection]:
        """Dock banner whose edges were lost in haze or glare: the digit carries slip, range (by height) and bearing;
        coloured blobs around it are the slip indicator and the lit window."""
        out = []
        for m in sorted(blobs[Color.BLACK], key=lambda b: -b.area):
            if m.used or m.shaded or not 9 <= m.h <= 200 or not .2 < m.w / m.h < .95:
                continue
            n, s = self._read_free(m, (1, 2, 3)), m.h
            if n is None or n == 1 and any(q is not m and abs(q.cu - m.cu) < .5 * m.h and 0 < q.y - m.y1 < 2 * m.h and self._read_free(q, (DIAMOND, 1, 2, 3))
                                           for q in blobs[Color.BLACK]):    # a dark tube above a symbol looks like a 1
                continue
            top = self._floats(m) and self._lamp_for(blobs, m.cu - .6 * s, m.cu + .6 * s, m.y - 1.6 * s - 4, m.y + 1, 1.8 * s)
            if top and top.h > 1.5 * top.w and top.h > .7 * s:
                continue                                            # tube straight above the digit: that is a float
            best = None
            for h, tol, z in self.cfg['sizes']['banner_digit']:
                d, k = self._det(Kind.DOCK, m.cu, m.y + s / 2, s, (h, tol), .55, slip=n, elevation=z, bbox=(m.x, m.y, m.w, m.h)), s / h
                if d is None:                                       # k: pixels per metre at the banner
                    continue
                near = [b for c in LAMPS for b in blobs[c] if not b.used and abs(b.cu - m.cu) < .45 * k
                        and m.y - .45 * k < b.y and b.y1 < m.y1 + .25 * k and .04 * k < b.w < .4 * k]
                low = max((b for b in near if b.h > 1.2 * b.w and b.y1 > m.y1 - .10 * k), key=lambda b: b.area, default=None)
                cost = self._gap + (2 * abs(math.log(low.h / (.14 * k))) if low else 1.0)
                if best is None or cost < best[0]:
                    best = (cost, d, k, near, low)
            if best is None:
                continue
            _, d, k, near, low = best
            y0 = m.y - (.55 if s < .25 * k else .15) * k
            window, wcol = self._bay_window(blobs, (m.cu - .45 * k, y0, m.cu + .45 * k, y0 + .7 * k), .61 * k, pct(self._grey[m.y:m.y1, m.x:m.x1], 90))
            if not near and (n == 1 or m.h <= 16):                  # any dark stroke on the shore looks like a 1
                continue
            parts = [(Kind.BEACON, low, low.color)] if low else []
            if wcol and window is not low:
                parts.append((Kind.LIGHT, window or m, wcol))
            d.conf = min(d.conf + .15 * len(parts), .95)
            out.append(d)
            for kind, b, col in parts:
                q = replace(d, kind=kind, color=col, conf=.6, slip=n if kind == Kind.BEACON else None,
                            light=Light.OFF if col == Color.BLACK else Light.UNKNOWN, bbox=(b.x, b.y + self.y0, b.x1, b.y1 + self.y0))
                q.bearing += (b.cu - m.cu) / self.cam.fx
                out.append(q)
            self._claim(blobs, m.cu - .9 * k, m.y - .5 * k, m.cu + .9 * k, m.y1 + .5 * k)
        return out

    def _marked_floats(self, grey, blobs) -> list[Detection]:
        """White float that blends into bright water: its dark symbol with a tube standing above it is enough."""
        mark_h, mark_tol, mark_z = self.cfg['sizes']['float_mark']
        out = []
        for m in sorted(blobs[Color.BLACK], key=lambda b: -b.area):
            if m.used or m.shaded or not self._floats(m) or not 3 <= m.h <= 90 or not .3 < m.w / m.h < 1.8:
                continue
            s = m.h
            lamp = self._lamp_for(blobs, m.cu - .6 * s - 1, m.cu + .6 * s + 1, m.y - 1.6 * s - 4, m.y + 1, 1.8 * s + 1)
            if lamp and (lamp.h < .8 * lamp.w or lamp.h < .5 * s):
                lamp = None
            if m.h < 5 and not lamp:
                continue
            tube = lamp or next((q for q in blobs[Color.BLACK] if q is not m and abs(q.cu - m.cu) < .5 * s + 1 and q.h > 1.5 * q.w
                                 and .6 * s < q.h < 3.2 * s and m.y - 1.6 * s - 4 < q.y1 <= m.y + 1), None)
            lab = self._read_free(m, (DIAMOND, 1, 2, 3))
            if not tube and s >= 8 and m.fill > (.70 if lab is None else .78):       # a filled blob is a ball, not a symbol
                continue
            col, state = (lamp.color, Light.UNKNOWN) if lamp else self._pale_lamp(m.cu, m.y - .6 * s, 2.6 * s)
            if not tube and (lab is None or state == Light.OFF and not self._grey_tube(grey, m)):
                continue
            v = m.y + m.h / 2                                       # symbols differ in size; lamp top to symbol does not
            px, size = (v - tube.y + EDGE / 2, self.cfg['sizes']['column']) if tube else (m.h + EDGE, (mark_h, mark_tol))
            d = self._det(Kind.BEACON, m.cu, v, px, size, .45 + .2 * (lab is not None) + .2 * (lamp is not None),
                          color=col, light=state, elevation=mark_z,
                          bbox=(m.cu - 1.4 * s, (tube or m).y, 2.8 * s, m.y1 + .4 * s - (tube or m).y))
            if d:
                self._claim(blobs, m.cu - 1.5 * s, (tube or m).y - 1, m.cu + 1.5 * s, m.y1 + 2.5 * s)
                out.append(d)
        return out

    @staticmethod
    def _grey_tube(grey, m: Blob) -> bool:
        """An unlit tube is neither dark nor coloured, but it is a vertical stripe above the symbol."""
        s, cu = m.h, int(round(m.cu))
        y0, y1, k, e = m.y - int(2.0 * s), m.y - int(1.0 * s), max(int(1.3 * s), 6), int(.25 * s) + 2
        if y0 < 0 or y1 - y0 < 3 or cu - k < 0 or cu + k + 1 > grey.shape[1]:
            return False
        prof = grey[y0:y1, cu - k:cu + k + 1].astype(np.float32).mean(0)
        c = max(int(.15 * s), 1)
        side = np.r_[prof[:k - e], prof[k + e + 1:]]
        if len(side) < 4:
            return False
        mid = np.median(side)                                       # medians: a rolling boat leans the tube into the side columns
        return abs(prof[k - c + 1:k + c].mean() - mid) > max(5 * np.median(np.abs(side - mid)), .08 * mid)

    def _lone_lamps(self, blobs) -> list[Detection]:
        """Only the lit tube is visible. Its height above the water and its length must agree on one range; a
        reflection, which seems to hang below the surface, or a light on the shore does not."""
        L, tol, z = self.cfg['sizes']['lamp']
        out = []
        for c in LAMPS:
            for b in blobs[c]:
                if b.used or not self._floats(b) or b.w < 2 or b.h < 1.4 * b.w or b.fill < .6 or b.h > 60:
                    continue
                d = self._det(Kind.BEACON, b.cu, b.y1, b.h, (L, tol), .45, color=c, elevation=z, bbox=(b.x - b.h, b.y, b.w + 2 * b.h, 2.4 * b.h))
                if d and self._gap < 1.2:
                    self._claim(blobs, b.cu - 1.2 * b.h, b.y - 1, b.cu + 1.2 * b.h, b.y1 + 3 * b.h)
                    out.append(d)
        return out

    def _far_beacons(self, grey, soft, blobs) -> list[Detection]:
        """Lit tube on a float whose diamond is too small to see: a tall narrow lamp with something pale under it."""
        S, out = self.cfg['sizes'], []
        H, W = grey.shape
        for c in LAMPS:
            for b in sorted(blobs[c], key=lambda q: q.y):
                if b.used or not self._floats(b) or b.h < 1.25 * b.w or b.h > 90 or b.w < 2:
                    continue
                w = max(int(3.2 * b.h * .5), 5)                      # float is about 1.9 lamp heights wide
                ya, yb = b.y1 + 1, min(b.y1 + 1 + max(int(1.1 * b.h), 4), H)
                xa, xb = int(b.cu - 2.2 * w), int(b.cu + 2.2 * w) + 1
                if yb - ya < 3 or xa < 0 or xb > W:
                    continue
                strip = soft[ya:yb, xa:xb].astype(np.int16)
                spread = (strip.max(2) - strip.min(2)).astype(np.float32)
                lum = grey[ya:yb, xa:xb].astype(np.float32)
                mid = np.s_[:, 2 * w - w // 3:2 * w + w // 3 + 1]
                side = np.r_[0:w, xb - xa - w:xb - xa]
                bg_l, bg_s = np.median(lum[:, side]), lum[:, side].std() + 4
                # the float differs from the water beside it (brighter, or darker when backlit) and is neutral
                prof = np.abs(lum.mean(0) - bg_l) / bg_s
                on = prof > .8
                l = r = len(prof) // 2
                while l > 0 and on[max(l - 2, 0):l].any(): l -= 1
                while r < len(on) - 1 and on[r + 1:r + 3].any(): r += 1
                wide = r - l + 1
                ok = on[mid[1]].mean() > .6 and 1.0 * b.h < wide < 4.5 * b.h and np.median(spread[mid]) < .28 * np.median(lum[mid]) + 14
                if ok:
                    base = self._base_of(lum[:, l:r + 1], lum[:, side], ya)
                else:                                               # float as bright as the water: go by its dark mark
                    mk = next((m for m in blobs[Color.BLACK] if not m.used and abs(m.cu - b.cu) < b.w + 1 and .25 * b.w < m.y - b.y1
                               < 1.2 * b.h + 2 and m.w < 1.4 * b.h + 1 and .6 < m.w / m.h < 1.7), None)
                    if mk is None:
                        continue
                    base = 1.85 * (mk.y + mk.h / 2 - b.y1) + b.y1
                    wide = 1.55 * (base - b.y1)
                    l, r = 2.2 * w - wide / 2, 2.2 * w + wide / 2
                d = self._det(Kind.BEACON, xa + (l + r) / 2, base, wide, (S['float'][0], .22), .55 if ok else .45, color=c, offset=.1,
                              bbox=(xa + l, b.y, wide, base - b.y))
                if d:
                    self._claim(blobs, xa + l - 1, b.y, xa + r + 1, base + 1.2 * (base - b.y))
                    out.append(d)
        return out

    @staticmethod
    def _base_of(obj, side, ya) -> float:
        diff = np.abs(obj.mean(1) - np.median(side, 1))
        on = np.nonzero(diff > .4 * diff[:max(len(diff) // 2, 1)].max())[0]
        return ya + (on[-1] + 1 if len(on) else len(diff))

    def _hulls(self, blobs) -> list[Detection]:
        """Vessel seen without a readable sail."""
        out = []
        for c in (Color.YELLOW, Color.ORANGE, Color.BLACK):
            for b in blobs[c]:
                if b.used or b.shaded or not self._floats(b) or b.w < 22 or b.w < 2.3 * b.h or b.fill < .4 or not self._hull_dark(b):
                    continue
                sym = max((m for m in blobs[Color.BLACK] if m is not b and not m.used and b.x < m.cu < b.x1 and m.w < .4 * b.w
                           and b.y - .55 * b.w < m.y and self._sail_between(m, b)), key=lambda m: m.area, default=None)
                shape = self._read_free(sym, SAILS) if sym else None
                if b.fill < .55 and not shape:                      # tilted hulls fill less of their box; so does junk
                    continue
                ways = [(b.x + b.w / 2, b.y1, b.w, 'hull_l')]        # length suits a far hull seen from the side, the symbol a near one
                if shape:
                    ways.append((sym.cu, self._hull_base(b, blobs, sym.cu, .5 * sym.w), sym.h, 'sail_mark'))
                fits = [(self._gap, i, d) for i, (u, v, px, size) in enumerate(ways)
                        if (d := self._det(Kind.VESSEL, u, v, px, self.cfg['sizes'][size],
                                           .45 + .2 * (sym is not None) + .15 * (shape is not None), color=c, shape=shape or Shape.NONE,
                                           offset=.2, bbox=(b.x, sym.y if sym else b.y, b.w, b.y1 - (sym.y if sym else b.y))))]
                d = min(fits)[2] if fits else None
                if d:
                    self._claim(blobs, b.x - 2, b.y - b.w * .5, b.x1 + 2, b.y1 + b.h)
                    out.append(d)
        return out

    def _balls(self, blobs, found) -> list[Detection]:
        out = []
        taken = [(d.bbox, d.color) for d in found]
        order = sorted((b for c in (*HUES, Color.BLACK) for b in blobs[c] if not (b.used or b.shaded) and self._floats(b)),
                       key=lambda b: b.y)
        for b in order:
            if b.color == Color.BLACK and not self._solid_dark(b):
                continue
            rough = b.area / max(b.w * b.h, 1)
            b = self._whole(b, blobs[Color.BLACK])
            if b.w < 4 or b.h < 3 or b.w > 2.1 * b.h or b.h > 2.6 * b.w or rough < .42:
                continue
            h = min(b.h, int(round(.84 * b.w)) or 1)                # a reflection may hang below the waterline
            top, tail = b.mask[:h], b.mask[h:]
            fill = top.mean()
            if fill < .62 or (fill > .93 and b.w > 9 and b.h > 1.3 * b.w) or (b.w < 30 and len(tail) > .6 * b.w and tail.mean() > .85 * fill):
                continue
            if any(c == b.color and x0 - 2 <= b.cu <= x1 + 2 and y1 - 3 <= b.y + self.y0 < y1 + 1.6 * (y1 - y0)
                   for (x0, y0, x1, y1), c in taken):
                continue                                            # reflection of something already found
            boxy = b.w >= 10 and self._boxy(b.mask)
            if boxy and b.color != Color.BLACK:                     # window, shirt, tent: no ball looks like that
                continue
            conf = .45 + .35 * (1 - min(abs(fill - .80) / .30, 1)) + .2 * (self._corner_fill(top) < .5)
            best = None
            for size in self.cfg['sizes']['ball']:
                d = self._det(Kind.BUOY, b.x + b.w / 2, b.y + h, b.w + EDGE, size, conf, color=b.color, offset=.42 * size[0],
                              bbox=(b.x, b.y, b.w, h))
                if d and (best is None or self._gap < best[0]):
                    best = (self._gap, d)
            if best is None:
                continue
            if boxy:                                                # a dark box is not a ball but still an obstacle
                best[1].kind = Kind.UNKNOWN
            out.append(best[1])
            taken.append((best[1].bbox, b.color))
        return out

    @staticmethod
    def _whole(b: Blob, darks: list[Blob]) -> Blob:
        """Convex outline of a ball: bridges the highlight and adds the shaded side that was segmented as black."""
        parts = [b]
        if b.color != Color.BLACK:
            k = .25 * max(b.w, b.h) + 1
            parts += [d for d in darks if d.shaded and b.x - k <= d.x and d.x1 <= b.x1 + k and b.y - k <= d.y and d.y1 <= b.y1 + k]
        pts = np.concatenate([np.argwhere(p.mask)[:, ::-1] + (p.x, p.y) for p in parts]).astype(np.int32)
        x, y, w, h = cv2.boundingRect(pts)
        m = np.zeros((h, w), np.uint8)
        cv2.fillConvexPoly(m, cv2.convexHull(pts) - (x, y), 1)
        return Blob(b.color, x, y, w, h, int(m.sum()), b.cu, m.astype(bool))

    @staticmethod
    def _boxy(m: np.ndarray) -> bool:
        pts = cv2.findNonZero(m.astype(np.uint8))
        (w, h) = cv2.minAreaRect(pts)[1]
        return m.sum() > .91 * (w + 1) * (h + 1)

    @staticmethod
    def _corner_fill(m: np.ndarray) -> float:
        k = max(int(.15 * m.shape[1]), 1)
        return float(np.mean([m[:k, :k].mean(), m[:k, -k:].mean()]))

    def _solid_dark(self, b: Blob) -> bool:
        """Wave troughs are shallow and ragged; a black object is much darker than its surroundings."""
        g, k = self._grey, max(b.w // 2, 3)
        x0, x1 = max(b.x - k, 0), min(b.x1 + k, g.shape[1])
        around = np.concatenate([g[b.y:b.y1, x0:b.x].ravel(), g[b.y:b.y1, b.x1:x1].ravel()])
        inside = g[b.y:b.y1, b.x:b.x1][b.mask]
        return len(around) > 0 and pct(inside, 50) < .68 * pct(around, 25) and pct(inside, 75) - pct(inside, 15) < 28


def make_backend(cam: CameraModel, cfg: Optional[dict] = None):
    return (OnnxBackend if merged(cfg, DEFAULTS)['backend'] == 'onnx' else ClassicalBackend)(cam, cfg)


class OnnxBackend:
    """YOLO (v8/11 export, output 1 x 4+nc x N) through cv2.dnn. Class names come from the dataset, see DATASET.md."""

    def __init__(self, cam: CameraModel, cfg: Optional[dict] = None, names: Optional[Sequence[str]] = None):
        self.cam, self.cfg = cam, merged(cfg, DEFAULTS)
        o = {'size': 640, 'conf': .35, 'nms': .5, **self.cfg['onnx'], **((cfg or {}).get('onnx') or {})}
        self.size, self.conf, self.nms = int(o['size']), o['conf'], o['nms']
        self.net = cv2.dnn.readNetFromONNX(o['path'])
        self.names = list(names or CLASS_NAMES)

    def detect(self, img, t, roll=0.0, pitch=0.0, sigma_att=0.012) -> list[Detection]:
        s = self.size / max(img.shape[:2])
        pad = np.full((self.size, self.size, 3), 114, np.uint8)
        small = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        pad[:small.shape[0], :small.shape[1]] = small
        self.net.setInput(cv2.dnn.blobFromImage(pad, 1 / 255, swapRB=True))
        y = self.net.forward()[0].T
        cls, score = y[:, 4:].argmax(1), y[:, 4:].max(1)
        y, cls, score = y[score > self.conf], cls[score > self.conf], score[score > self.conf]
        xywh = np.column_stack([y[:, 0] - y[:, 2] / 2, y[:, 1] - y[:, 3] / 2, y[:, 2], y[:, 3]]) / s
        keep = np.array(cv2.dnn.NMSBoxesBatched(xywh.tolist(), score.tolist(), cls.tolist(), self.conf, self.nms), int).ravel()
        out = [self.place(self.names[cls[i]], xywh[i], float(score[i]), t, roll, pitch, sigma_att) for i in keep]
        return [d for d in out if d is not None and d.range < self.cfg['max_range']]

    def place(self, name: str, box, conf: float, t, roll, pitch, sigma_att) -> Optional[Detection]:
        """Box of a named class -> Detection, with the same geometry and gating as the classical backend."""
        S, (x, y, w, h) = self.cfg['sizes'], box
        kind, color, shape, light, slip = parse_class(name)
        u, base = x + w / 2, y + h
        kw = dict(roll=roll, pitch=pitch, sigma_att=sigma_att, sigma_px=2.0)
        if kind == Kind.BUOY:
            fs = [self.cam.locate(u, base, w, *z, base_offset=.42 * z[0], **kw) for z in S['ball']]
            f = min(fs, key=lambda q: q.disagreement)
        elif kind == Kind.BEACON:
            f = self.cam.locate(u, base, w, *S['float'], base_offset=.1, **kw)
        elif kind == Kind.VESSEL:
            f = self.cam.locate(u, base, h, .66, .15, base_offset=.2, **kw)
        elif kind == Kind.DOCK:
            f = self.cam.locate(u, base, h, *S['banner'], elevation=S['banner_z'], **kw)
        else:
            f = self.cam.locate(u, base, h, *S['window'], use_base=False, **kw)
        if f is None or f.disagreement > self.cfg['gate_sigma']:
            return None
        return Detection(t, kind, f.bearing, f.range, color, shape, light, conf, f.range_sigma, f.bearing_sigma, slip,
                         (x, y, x + w, y + h))


# one name = every attribute the camera must read, so that a single network replaces the whole classical chain
CLASS_NAMES = tuple(f'buoy_{c}' for c in ('red', 'green', 'blue', 'yellow', 'black')) + \
    tuple(f'beacon_{c}' for c in ('red', 'green', 'blue', 'off')) + \
    tuple(f'vessel_{c}_{s}' for c in ('yellow', 'black') for s in ('cruciform', 'circle', 'square', 'triangle')) + \
    ('dock_1', 'dock_2', 'dock_3', 'light_red', 'light_blue')


def parse_class(name: str) -> tuple[Kind, Color, Shape, Light, Optional[int]]:
    kind, *a = name.split('_')
    k = Kind(kind)
    if k == Kind.DOCK:
        return k, Color.UNKNOWN, Shape.NONE, Light.UNKNOWN, int(a[0])
    if a[0] == 'off':
        return k, Color.BLACK, Shape.NONE, Light.OFF, None
    return k, Color(a[0]), Shape(a[1]) if len(a) > 1 else Shape.NONE, Light.UNKNOWN, None


class CameraDetector:
    """helm.types.Detector over a frame source.

    source.read() -> object with .t (seconds, Clock time of exposure) and .image (BGR), or None when nothing new.
    attitude(t) -> (roll, pitch) in rad from the autopilot (MAVLink ATTITUDE), or None. Without it, waterline ranging is
    down-weighted and far ranges rest on apparent size alone.
    """

    def __init__(self, source, cam: CameraModel, cfg: Optional[dict] = None,
                 attitude: Optional[Callable[[float], Optional[tuple[float, float]]]] = None, backend: Optional[Backend] = None):
        cfg = (cfg or {}).get('detector', cfg or {})
        self.source, self.cam, self.attitude = source, cam, attitude
        self.cfg = merged(cfg, DEFAULTS)
        self.backend = backend or make_backend(cam, cfg)
        self.last_frame_t = -math.inf
        self.last: list[Detection] = []

    def poll(self) -> Sequence[Detection]:
        frame = self.source.read()
        if frame is None:
            return []
        self.last_frame_t = frame.t
        att = getattr(frame, 'attitude', None) or (self.attitude(frame.t) if self.attitude else None)
        roll, pitch = att or (0.0, 0.0)
        sigma = self.cfg['sigma_att_imu' if att else 'sigma_att_none']
        self.last = self.backend.detect(frame.image, frame.t, roll, pitch, sigma)
        return self.last

    def camera_ok(self, now: float, timeout: float = 0.6) -> bool:
        """For Tracker.update(camera_ok=...)."""
        return now - self.last_frame_t < timeout


def annotate(img: np.ndarray, dets: Sequence[Detection]) -> np.ndarray:
    ink = {Color.RED: (60, 60, 255), Color.GREEN: (60, 220, 60), Color.BLUE: (255, 140, 60), Color.YELLOW: (0, 230, 255),
           Color.ORANGE: (0, 150, 255)}
    out = img.copy()
    for d in dets:
        x0, y0, x1, y1 = (int(round(k)) for k in d.bbox)
        c = ink.get(d.color, (255, 255, 255))
        cv2.rectangle(out, (x0 - 2, y0 - 2), (x1 + 2, y1 + 2), c, 2)
        what = d.shape.value if d.shape != Shape.NONE else f'#{d.slip}' if d.slip else ''
        text = f'{d.kind.value} {"off" if d.light == Light.OFF else d.color.value if d.color != Color.UNKNOWN else ""} {what} {d.range:.1f}m'
        for col, th in (((0, 0, 0), 3), (c, 1)):
            cv2.putText(out, ' '.join(text.split()), (x0 - 2, y0 - 7), cv2.FONT_HERSHEY_SIMPLEX, .45, col, th, cv2.LINE_AA)
    return out
