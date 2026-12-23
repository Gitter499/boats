"""Synthetic course images, rendered through CameraModel. For development and regression only.

Linear-light rendering of sky, tree line, rippled water with Fresnel reflection and sun glitter, and the RoboBoat
objects with shading, reflections, lamps with bloom, haze, exposure error, blur, noise and JPEG. Dimensions come from
the 2026 handbook section 3.2; anything the rules do not state (float height, sail size, lamp size) is randomised.

What it does NOT model: real plastics and fading, water drops on the lens, algae, people and boats in detail, LED PWM
banding against the rolling shutter, lens flare. Scores on these images are an upper bound for the real course.
"""
from __future__ import annotations
import math
import zlib
from dataclasses import dataclass, field, replace
from typing import Optional, Sequence

import cv2
import numpy as np

from helm.types import Color, Kind, Light, Shape
from helm.perception.camera import CameraModel, _rot

# linear RGB albedo
PAINT = {Color.RED: (.58, .03, .025), Color.GREEN: (.02, .26, .07), Color.BLUE: (.015, .06, .42),
         Color.YELLOW: (.80, .52, .02), Color.BLACK: (.015, .015, .017), Color.ORANGE: (.80, .19, .015),
         Color.UNKNOWN: (.75, .75, .73)}
LAMP = {Color.RED: (1.0, .035, .02), Color.GREEN: (.03, 1.0, .10), Color.BLUE: (.02, .07, 1.0)}
WHITE = (.80, .80, .78)


@dataclass
class Obj:
    """x forward, y starboard of the boat [m] (or world north/east when rendered with a pose)."""
    kind: Kind
    x: float
    y: float
    color: Color = Color.UNKNOWN          # paint, or lamp colour when lit
    shape: Shape = Shape.NONE
    lit: bool = False
    number: Optional[int] = None          # slip banner number, or number on a sprint float
    yaw: float = 0.0                      # hull heading, or outward normal of a dock banner [rad]
    size: float = 0.0                     # ball diameter, float base, sail width; 0 = nominal
    window: Optional[Color] = None        # dock banner: lit window colour
    name: str = ''


@dataclass
class Light_:
    """Scene illumination and camera state."""
    sun_az: float = 2.4                   # relative to the bow; near 0 means shooting into the sun
    sun_el: float = 0.9
    sun: float = 1.0                      # direct light relative to ambient 0.35
    warmth: float = 0.0                   # 0 noon ... 1 sunset
    exposure: float = 1.0
    wind: float = 0.5                     # ripple slope scale, 0 calm ... 1 choppy
    haze_m: float = 2000.0
    blur_px: float = 0.6
    motion_px: float = 0.0
    noise: float = 0.006
    jpeg: int = 92
    water: tuple = (.020, .040, .035)     # body colour


PRESETS = {
    'noon': Light_(),
    'overcast': Light_(sun=0.12, exposure=1.7, wind=.35, haze_m=900),
    'into_sun': Light_(sun_az=0.25, sun_el=0.45, warmth=.25, wind=.6),
    'low_sun_behind': Light_(sun_az=2.9, sun_el=.25, warmth=.75, exposure=1.2),
    'dusk': Light_(sun=0.10, warmth=.6, exposure=0.7, noise=.018, blur_px=1.0),
    'overexposed': Light_(exposure=1.7),
    'underexposed': Light_(exposure=.5, noise=.012),
    'choppy_blur': Light_(wind=1.0, motion_px=5, blur_px=1.0),
}


def _polygon_shape(shape, s: float) -> list[np.ndarray]:
    """Outlines of a sail symbol / float marking, centred, `s` tall, in (right, up) metres."""
    h = s / 2
    if shape == Shape.TRIANGLE:
        return [np.array([(-h, -h), (h, -h), (0, h)])]
    if shape == Shape.SQUARE:
        return [np.array([(-h, -h), (h, -h), (h, h), (-h, h)])]
    if shape == Shape.CIRCLE:
        a = np.linspace(0, 2 * math.pi, 32, endpoint=False)
        return [np.column_stack([h * np.cos(a), h * np.sin(a)])]
    if shape == Shape.CRUCIFORM:
        w = h / 3
        return [np.array([(-w, -h), (w, -h), (w, -w), (h, -w), (h, w), (w, w), (w, h), (-w, h), (-w, w), (-h, w),
                          (-h, -w), (-w, -w)])]
    return [np.array([(0, -h), (h, 0), (0, h), (-h, 0)])]            # diamond on the beacon floats


def _digit(n: int, s: float, font: int, thick: float) -> list[np.ndarray]:
    """Digit outline as polygons (outer contours only, enough for 1, 2, 3)."""
    im = np.zeros((160, 160), np.uint8)
    (w, h), _ = cv2.getTextSize(str(n), font, 4, int(thick))
    cv2.putText(im, str(n), (80 - w // 2, 80 + h // 2), font, 4, 255, int(thick), cv2.LINE_AA)
    cs, _ = cv2.findContours(im, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c = max(cs, key=cv2.contourArea).reshape(-1, 2).astype(float)
    c -= (c.min(0) + c.max(0)) / 2
    return [np.column_stack([c[:, 0], -c[:, 1]]) * s / np.ptp(c[:, 1])]


class Renderer:
    def __init__(self, cam: CameraModel, seed: int = 0):
        self.cam, self.rng = cam, np.random.default_rng(seed)
        vv, uu = np.mgrid[0:cam.height, 0:cam.width]
        self._grid = np.stack([uu, vv], -1).reshape(-1, 2).astype(float)
        self._base_rays = cam.rays(self._grid).astype(np.float32)

    # -- public -------------------------------------------------------------------------------------------------
    def render(self, objs: Sequence[Obj], light: Light_ = PRESETS['noon'], roll: float = 0.0, pitch: float = 0.0,
               t: float = 0.0, backdrop_seed: Optional[int] = None) -> tuple[np.ndarray, list[dict]]:
        """-> BGR uint8 image and one truth dict per object that is at least partly in view."""
        cam, L = self.cam, light
        self.L, self.att = L, (roll, pitch)
        self.origin = cam.origin(roll, pitch)
        warm = np.array([1 + .25 * L.warmth, 1 - .06 * L.warmth, 1 - .45 * L.warmth])
        self.sun_col = 1.0 * L.sun * warm
        self.amb_col = 0.35 * np.array([.92, 1.0, 1.10]) * (1 - .25 * L.warmth)
        self.sun_dir = np.array([math.cos(L.sun_el) * math.cos(L.sun_az), math.cos(L.sun_el) * math.sin(L.sun_az),
                                 -math.sin(L.sun_el)])
        rng = np.random.default_rng(backdrop_seed) if backdrop_seed is not None else self.rng
        img = self._background(rng, t)
        order = sorted(objs, key=lambda o: -math.hypot(o.x, o.y))
        faces = [(o, self._faces(o)) for o in order]
        self._reflect(img, faces, rng)
        self.emit = np.zeros_like(img)
        for o, fs in faces:
            self._draw(img, o, fs)
        for s, k in ((1.6, .5), (7.0, .16)):                         # lamp bloom
            img += k * cv2.GaussianBlur(self.emit, (0, 0), s)
        return self._expose(img, rng), [r for o in objs if (r := self._truth(o)) is not None]

    # -- background ---------------------------------------------------------------------------------------------
    def _sky(self, el: np.ndarray, az: np.ndarray) -> np.ndarray:
        """Radiance from elevation/azimuth [rad]."""
        L = self.L
        f = np.exp(-np.clip(el, 0, 2) * 3.0)[..., None]
        horizon = np.array([.75, .80, .85]) * np.array([1 + .35 * L.warmth, 1, 1 - .5 * L.warmth])
        zenith = np.array([.16, .30, .62]) if L.sun > .3 else np.array([.55, .58, .62])
        s = (.45 + .55 * min(L.sun + .35, 1.0)) * (f * horizon + (1 - f) * zenith)
        glow = np.exp(-((az - L.sun_az) ** 2 + (el - L.sun_el) ** 2) / .06)[..., None]
        return (s + glow * self.sun_col * .8).astype(np.float32)

    def _background(self, rng, t: float) -> np.ndarray:
        cam, L = self.cam, self.L
        d = (self._base_rays @ (_rot(*self.att)).T.astype(np.float32)).reshape(cam.height, cam.width, 3)
        az = np.arctan2(d[..., 1], d[..., 0])
        el = np.arcsin(np.clip(-d[..., 2], -1, 1))
        img = self._sky(el, az)
        # shoreline 60-250 m away with trees, buildings and small coloured clutter
        n = 720
        prof = np.interp(np.linspace(0, 40, n), np.arange(41), rng.uniform(.3, 1, 41)) + rng.normal(0, .06, n)
        dist, tall = rng.uniform(60, 250), rng.uniform(4, 11)
        i = np.clip((az + 1.0) / 2.0 * (n - 1), 0, n - 1).astype(int)
        shore = (el > -self.cam.mount[2] / dist) & (el < prof[i] * tall / dist)
        tex = cv2.resize(rng.uniform(.45, 1.5, (90, 160)).astype(np.float32), (cam.width, cam.height), interpolation=cv2.INTER_CUBIC)
        tree = np.array([.030, .060, .020]) * (self.sun_col * .6 + self.amb_col)
        img[shore] = (tree * tex[..., None])[shore] * .8 + .06 * np.array([.75, .8, .85])
        for _ in range(rng.integers(3, 10)):
            a0, w, h = rng.uniform(-.7, .7), rng.uniform(.4, 5) / dist, rng.uniform(.5, 3.0) / dist
            c = np.array(rng.choice([WHITE, PAINT[Color.RED], PAINT[Color.BLUE], PAINT[Color.ORANGE], (.3, .3, .3),
                                     PAINT[Color.YELLOW]]))
            m = (abs(az - a0) < w / 2) & (el > -self.cam.mount[2] / dist) & (el < h)
            img[m] = c * (self.sun_col * .7 + self.amb_col)
        # water
        v = np.nonzero((d[..., 2] > .004).any(1) & (el < -self.cam.mount[2] / dist).any(1))[0]
        if len(v):
            v0 = v[0]
            dw, wet = d[v0:], (el < -self.cam.mount[2] / dist)[v0:]
            h = -self.origin[2]
            dist_px = h / np.maximum(dw[..., 2], .002)
            X, Y = dw[..., 0] * dist_px + .8 * t, dw[..., 1] * dist_px
            foot = dist_px ** 2 / h / cam.fy                          # metres of water per pixel row
            sx = np.zeros_like(X); sy = np.zeros_like(X)
            th0 = rng.uniform(0, 2 * math.pi)
            for lam in np.geomspace(.07, 2.5, 11):
                k = 2 * math.pi / lam
                th = th0 + rng.normal(0, .7)
                slope = .055 * L.wind * rng.uniform(.6, 1.4) * np.exp(-(k * foot) ** 2 / 10)
                ph = np.cos(k * (math.cos(th) * X + math.sin(th) * Y) + rng.uniform(0, 6.3) + 3 * t * math.sqrt(k))
                sx += slope * math.cos(th) * ph; sy += slope * math.sin(th) * ph
            rough = .05 * L.wind
            noise = cv2.GaussianBlur(rng.normal(0, 1, X.shape).astype(np.float32), (0, 0), .7) * 1.6
            sx += rough * noise; sy += rough * noise[:, ::-1]
            nrm = np.stack([sx, sy, -np.ones_like(sx)], -1)
            nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
            dn = (dw * nrm).sum(-1, keepdims=True)
            r = dw - 2 * dn * nrm
            up = np.maximum(-r[..., 2], .01)
            fres = .02 + .98 * (1 - np.clip(-dn, 0, 1)) ** 5
            w = fres * self._sky(np.arcsin(np.clip(up, 0, 1)), np.arctan2(r[..., 1], r[..., 0])) \
                + (1 - fres) * np.array(L.water) * (self.sun_col + 1.5 * self.amb_col)
            glint = np.exp((r @ self.sun_dir - 1) / .0035)[..., None] * self.sun_col * 18 * (fres + .05)
            img[v0:][wet] = (w + glint)[wet]
        return img.astype(np.float32)

    # -- objects ------------------------------------------------------------------------------------------------
    def _shade(self, albedo, normal) -> np.ndarray:
        n = np.asarray(normal, float) / np.linalg.norm(normal)
        return np.asarray(albedo) * (self.sun_col * max(float(n @ self.sun_dir), 0) + self.amb_col * (.75 - .25 * n[2]))

    def _panel(self, origin, right, polys, albedo, up=(0, 0, -1.0), emit=0.0) -> list:
        """Flat polygons in a plane: polys in (right, up) metres about origin. -> [(pts3d, colour, emit)]"""
        o, r, u = (np.asarray(a, float) for a in (origin, right, up))
        n = np.cross(r, u)
        if n @ (o - self.origin) > 0:
            n = -n
        col = self._shade(albedo, n)
        return [(o + p[:, :1] * r + p[:, 1:] * u, col, emit) for p in polys]

    def _faces(self, o: Obj) -> list:
        rng = np.random.default_rng(zlib.crc32(f'{o.size:.4f}{o.name}{o.kind.value}'.encode()))     # stable per object
        p = np.array([o.x, o.y, 0.0])
        self._lamp_gain = rng.uniform(.9, 5.0)                       # dim to badly overexposed
        look = np.array([o.x, o.y, 0]) - self.origin * (1, 1, 0)
        rng_h = np.linalg.norm(look)
        right = np.array([-look[1], look[0], 0]) / rng_h             # billboard direction, starboard-ish
        rect = lambda w, h, cx=0., cy=0.: np.array([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
                                                    (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)])
        if o.kind == Kind.BEACON:
            b = o.size or .36
            h, top = b * rng.uniform(.55, .75), b * rng.uniform(.55, .7)
            f = self._panel(p, right, [np.array([(-b / 2, -.03), (b / 2, -.03), (top / 2, h), (-top / 2, h)])], WHITE)
            mark = _digit(o.number, h * .5, cv2.FONT_HERSHEY_DUPLEX, 14) if o.number else _polygon_shape(None, h * .55)
            f += self._panel(p + (0, 0, -h * .45), right, mark, PAINT[Color.BLACK])
            tw, th = rng.uniform(.05, .08), rng.uniform(.14, .24)
            f += self._panel(p + (0, 0, -h - .015), right, [rect(tw + .03, .03)], WHITE)
            f += self._lamp(p + (0, 0, -h - .03 - th / 2), right, rect(tw, th), o.color if o.lit else None)
            return f
        if o.kind == Kind.VESSEL:
            c, s = math.cos(o.yaw), math.sin(o.yaw)
            fwd, sid, z = np.array([c, s, 0]), np.array([-s, c, 0]), .20
            L, B = 1.07, .41
            deck = [(-L / 2, -B / 2), (L / 2, -B / 2), (L / 2 + .50, 0), (L / 2, B / 2), (-L / 2, B / 2)]
            ring = [p + a * fwd + b * sid for a, b in deck]
            f = []
            for q0, q1 in zip(ring, ring[1:] + ring[:1]):
                out = np.cross(q1 - q0, (0, 0, -1.0))
                if out @ (.5 * (q0 + q1) - p) < 0:
                    out = -out
                if out @ (.5 * (q0 + q1) - self.origin) < 0:
                    f.append((np.array([q0, q1, q1 + (0, 0, -z), q0 + (0, 0, -z)]), self._shade(PAINT[o.color], out), 0.))
            f.sort(key=lambda g: -np.linalg.norm(g[0].mean(0) - self.origin))
            near = sid if sid @ (p - self.origin) < 0 else -sid
            f += self._panel(p + near * (B / 2 + .10) + (0, 0, -.03), fwd, [rect(.62, .09)], PAINT[Color.BLUE])
            sw = o.size or .75
            sh, zc = sw * .55, z + .05 + sw * .275
            f += self._panel(p + (0, 0, -zc), fwd, [rect(.03, sh + .1, k * (sw / 2 + .02)) for k in (-1, 1)], WHITE)
            f += self._panel(p + (0, 0, -zc), fwd, [rect(sw, sh)], WHITE)
            f += self._panel(p + (0, 0, -zc), fwd, _polygon_shape(o.shape, sh * rng.uniform(.6, .78)), PAINT[Color.BLACK])
            return f
        if o.kind == Kind.DOCK:                                      # one slip: pier section, banner, windows, indicator
            n = np.array([math.cos(o.yaw), math.sin(o.yaw), 0])
            r = np.array([-n[1], n[0], 0])
            if r @ right < 0:
                r = -r
            tan, z = (.45, .36, .25), .30
            f = self._panel(p + (0, 0, -z / 2), r, [rect(.49, z, .508 * k) for k in (-1, 0, 1)], tan)
            bot, w = z + .02, .61
            pc = p + (0, 0, -bot - w / 2)
            f += self._panel(pc, r, [rect(w, w)], WHITE)
            if o.window is not None or o.name == 'windows':          # 2027 style: two windows and a small number
                for k, (cx, cy) in enumerate(((-.12, .14), (.14, -.05))):
                    lit = o.window if k == 1 else None
                    f += self._panel(pc, r, [rect(.20, .20, cx, cy)], PAINT[Color.BLACK])
                    f += (self._lamp(pc + cx * r + (0, 0, -cy), r, rect(.16, .16), lit) if lit else
                          self._panel(pc + cx * r + (0, 0, -cy), r, [rect(.16, .16)], (.55, .55, .55)))
                f += self._panel(pc - .17 * r + (0, 0, .17), r, _digit(o.number, .16, cv2.FONT_HERSHEY_DUPLEX, 14), PAINT[Color.BLACK])
            else:
                f += self._panel(pc, r, _digit(o.number, .40, cv2.FONT_HERSHEY_DUPLEX, 16), PAINT[Color.BLACK])
            f += self._lamp(p + .10 * n + (0, 0, -z - .02 - .07), r, rect(.07, .14), o.color if o.lit else None)
            return f
        if o.kind == Kind.UNKNOWN:                                   # floating junk
            return self._panel(p, right, [rect(.3, .2)], (.10, .07, .04))
        return []

    def _lamp(self, c, right, poly, color: Optional[Color]) -> list:
        if color is None:
            return self._panel(c, right, [poly], (.22, .22, .22))
        return [(q, np.array(LAMP[color]) * self._lamp_gain, 1.0) for q, _, _ in self._panel(c, right, [poly], WHITE)]

    def _fill(self, img, pts3, col, emit, haze=1.0, layer_mask=None) -> None:
        uv, z = self.cam.project(pts3, *self.att)
        if (z < .15).any():
            return
        lo = np.maximum(np.floor(uv.min(0)).astype(int) - 1, 0)
        hi = np.minimum(np.ceil(uv.max(0)).astype(int) + 2, (self.cam.width, self.cam.height))
        if (hi <= lo).any():
            return
        ss = 4 if (hi - lo).max() < 160 else 1
        m = np.zeros(((hi - lo)[1] * ss, (hi - lo)[0] * ss), np.uint8)
        cv2.fillPoly(m, [np.round(((uv - lo + .5) * ss - .5) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        a = cv2.resize(m, tuple(int(k) for k in hi - lo), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        img[s] = img[s] * (1 - a) + a * (haze * np.asarray(col, np.float32) + (1 - haze) * .7)
        if emit and layer_mask is None:
            self.emit[s] += a * np.asarray(col, np.float32)
        if layer_mask is not None:
            layer_mask[s] = np.maximum(layer_mask[s], a)

    def _draw(self, img, o: Obj, faces, mirror: bool = False, mask=None) -> None:
        haze = math.exp(-math.hypot(o.x, o.y) / self.L.haze_m)
        if o.kind == Kind.BUOY:
            return self._ball(img, o, haze, mirror, mask)
        for pts, col, emit in faces:
            self._fill(img, pts * (1, 1, -1) if mirror else pts, col, emit, haze, mask)

    def _ball(self, img, o: Obj, haze, mirror, mask) -> None:
        R = (o.size or .368) / 2
        zc = -R * .62                                                # centre height: floats 81 % of its diameter out
        c = np.array([o.x, o.y, -zc if mirror else zc])
        (uv,), (z,) = self.cam.project([c], *self.att)
        if z < .2:
            return
        rp = 1.25 * R / z * self.cam.fx + 2
        lo = np.maximum(np.floor(uv - rp).astype(int), 0)
        hi = np.minimum(np.ceil(uv + rp).astype(int) + 1, (self.cam.width, self.cam.height))
        if (hi <= lo).any():
            return
        ss = 3 if rp < 60 else 1
        u, v = np.meshgrid(*(np.arange(int(a) * ss, int(b) * ss) / ss + (.5 / ss - .5) for a, b in zip(lo, hi)))
        d = self.cam.rays(np.column_stack([u.ravel(), v.ravel()]), *self.att)
        oc = c - self.origin
        b = d @ oc
        disc = b * b - (oc @ oc - R * R)
        t = b - np.sqrt(np.maximum(disc, 0))
        hit = self.origin + t[:, None] * d
        ok = (disc > 0) & ((hit[:, 2] < 0) != mirror)
        n = (hit - c) / R
        if mirror:
            n = n * (1, 1, -1)
        diff = np.maximum(n @ self.sun_dir, 0)
        half = self.sun_dir - d
        half /= np.linalg.norm(half, axis=1, keepdims=True)
        spec = np.maximum((n * half).sum(1), 0) ** 60 * .9
        col = np.array(PAINT[o.color]) * (diff[:, None] * self.sun_col + self.amb_col * (.75 - .25 * n[:, 2:3])) \
            + spec[:, None] * self.sun_col + .03 * self.amb_col
        col = np.where(ok[:, None], col, 0).reshape(*u.shape, 3).astype(np.float32)
        size = (int(hi[0] - lo[0]), int(hi[1] - lo[1]))
        a = cv2.resize(ok.reshape(u.shape).astype(np.float32), size, interpolation=cv2.INTER_AREA)[..., None]
        col = cv2.resize(col, size, interpolation=cv2.INTER_AREA)
        s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        img[s] = img[s] * (1 - a) + haze * col + (1 - haze) * .7 * a
        if mask is not None:
            mask[s] = np.maximum(mask[s], a)

    def _reflect(self, img, faces, rng) -> None:
        layer, mask = img.copy(), np.zeros((*img.shape[:2], 1), np.float32)
        self.emit = np.zeros_like(img)
        for o, fs in faces:
            self._draw(layer, o, fs, True, mask)
        if not mask.any():
            return
        ys, xs = np.nonzero(mask[..., 0])
        y0, y1, x0, x1 = max(ys.min() - 20, 0), ys.max() + 20, max(xs.min() - 20, 0), xs.max() + 20
        s = np.s_[y0:y1, x0:x1]
        sub, m = layer[s], mask[s]
        amp = (1 + 5 * self.L.wind) * np.linspace(.3, 1.6, sub.shape[0])[:, None]
        nz = cv2.GaussianBlur(rng.normal(0, 1, sub.shape[:2]).astype(np.float32), (0, 0), 3, sigmaY=1.2)
        nz /= nz.std() + 1e-6
        gy, gx = np.mgrid[0:sub.shape[0], 0:sub.shape[1]].astype(np.float32)
        mx, my = (gx + amp * nz).astype(np.float32), (gy + 1.5 * amp * nz[::-1]).astype(np.float32)
        sub, m = cv2.remap(sub, mx, my, cv2.INTER_LINEAR), cv2.remap(m, mx, my, cv2.INTER_LINEAR)
        k = (.45 - .2 * self.L.wind) * cv2.GaussianBlur(m, (0, 0), 1.0)[..., None]
        img[s] = img[s] * (1 - k) + k * sub

    # -- camera ---------------------------------------------------------------------------------------------------
    def _expose(self, img, rng) -> np.ndarray:
        L = self.L
        if L.motion_px > .5:
            k = np.zeros((1, 2 * int(L.motion_px / 2) + 1), np.float32); k[:] = 1 / k.size
            img = cv2.filter2D(img, -1, k)
        if L.blur_px > .1:
            img = cv2.GaussianBlur(img, (0, 0), L.blur_px)
        x = np.clip(img * L.exposure * .95, 0, 1)
        x += (rng.normal(0, 1, x.shape) * np.sqrt(L.noise ** 2 * .15 + L.noise * .02 * x)).astype(np.float32)
        out = (np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1]
        return cv2.imdecode(cv2.imencode('.jpg', out, [cv2.IMWRITE_JPEG_QUALITY, L.jpeg])[1], 1)

    def _truth(self, o: Obj) -> Optional[dict]:
        half, top = {Kind.BUOY: ((o.size or .368) / 2, .8 * (o.size or .368)), Kind.BEACON: ((o.size or .36) / 2, .45),
                     Kind.VESSEL: (.65, .7), Kind.DOCK: (.31, .93)}.get(o.kind, (.15, .2))
        r = math.hypot(o.x, o.y)
        ux, uy = -o.y / r, o.x / r
        low = -.32 if o.kind == Kind.DOCK else 0.0                  # the box of a dock is its banner, without the pier
        uv, z = self.cam.project([(o.x - half * ux, o.y - half * uy, low), (o.x + half * ux, o.y + half * uy, low),
                                  (o.x, o.y, -top)], *self.att)
        x0, y0, x1, y1 = uv[:, 0].min(), uv[2, 1], uv[:, 0].max(), uv[:2, 1].max()
        if z.min() < .2 or x0 < 2 or x1 > self.cam.width - 2 or y1 > self.cam.height - 2 or y0 < 2:
            return None
        return dict(obj=o, bearing=math.atan2(o.y, o.x), range=r, bbox=tuple(float(k) for k in (x0, y0, x1, y1)))


def to_level(objs: Sequence[Obj], x: float, y: float, psi: float) -> list[Obj]:
    """World objects (north, east) -> level frame of a boat at x, y, psi."""
    c, s = math.cos(psi), math.sin(psi)
    return [replace(o, x=c * (o.x - x) + s * (o.y - y), y=-s * (o.x - x) + c * (o.y - y), yaw=o.yaw - psi) for o in objs]


def random_scene(rng: np.random.Generator, n: int = 7, r_max: float = 16.0, half_fov: float = .62) -> list[Obj]:
    """A mixed scene with objects at least 1.2 m apart and not hiding each other."""
    objs: list[Obj] = []
    for _ in range(200):
        if len(objs) >= n:
            break
        r, b = rng.uniform(2.2, r_max), rng.uniform(-half_fov, half_fov)
        k = rng.choice(['ball', 'beacon', 'vessel', 'dock', 'junk'], p=[.36, .36, .14, .09, .05])
        half = {'ball': .2, 'beacon': .2, 'vessel': .8, 'dock': .8, 'junk': .15}[k]
        if any(math.hypot(r * math.cos(b) - o.x, r * math.sin(b) - o.y) < 1.2 or
               abs(b - math.atan2(o.y, o.x)) < half / r + {Kind.VESSEL: .8, Kind.DOCK: .8}.get(o.kind, .2) / math.hypot(o.x, o.y) + .012
               for o in objs):
            continue
        x, y, i = r * math.cos(b), r * math.sin(b), str(len(objs))
        if k == 'ball':
            objs.append(Obj(Kind.BUOY, x, y, Color(rng.choice(['red', 'green', 'blue', 'yellow', 'black'])),
                            size=float(rng.choice([.203, .368])), name=i))
        elif k == 'beacon':
            lit = rng.random() < .75
            objs.append(Obj(Kind.BEACON, x, y, Color(rng.choice(['red', 'green', 'blue'])) if lit else Color.BLACK, lit=lit,
                            number=int(rng.integers(1, 4)) if rng.random() < .25 else None, size=float(rng.uniform(.30, .40)), name=i))
        elif k == 'vessel':
            objs.append(Obj(Kind.VESSEL, x, y, Color(rng.choice(['yellow', 'black', 'orange'])),
                            Shape(rng.choice(['cruciform', 'circle', 'square', 'triangle'])),
                            yaw=b + math.pi / 2 * rng.choice([-1, 1]) + rng.uniform(-.7, .7), size=float(rng.uniform(.65, .85)), name=i))
        elif k == 'dock' and r < 12:
            lit = rng.random() < .9
            objs.append(Obj(Kind.DOCK, x, y, Color(rng.choice(['red', 'green'])) if lit else Color.BLACK, lit=lit,
                            number=int(rng.integers(1, 4)), yaw=b + math.pi + rng.uniform(-.5, .5),
                            window=Color(rng.choice(['red', 'blue'])) if (w := rng.random()) < .35 else None,
                            name='windows' if w < .6 else 'plain'))
        elif k == 'junk':
            objs.append(Obj(Kind.UNKNOWN, x, y, name=i))
    return objs


def random_light(rng: np.random.Generator, preset: Optional[str] = None) -> Light_:
    L = PRESETS[preset or str(rng.choice(list(PRESETS)))]
    u = lambda a, b: float(rng.uniform(a, b))
    return replace(L, sun_az=L.sun_az * u(.7, 1.1) * float(rng.choice([-1, 1])), sun_el=L.sun_el * u(.8, 1.2),
                   exposure=L.exposure * u(.85, 1.15), wind=L.wind * u(.6, 1.3), blur_px=L.blur_px * u(.8, 1.4),
                   water=tuple(np.array([(.020, .040, .035), (.012, .030, .045), (.035, .040, .022)][rng.integers(3)]) * u(.7, 1.4)))
