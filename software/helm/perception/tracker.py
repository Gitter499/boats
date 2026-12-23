"""Landmark tracker: fuses noisy bearing/range detections into a map of static objects in the local frame.

Position   : 2-state Kalman filter per landmark, measurement noise expressed along/across the line of sight. Camera
             range errors are correlated from frame to frame, so a landmark is never claimed better than `corr` times
             the single-frame sigma, and far views cannot drag a landmark that was measured close up.
Time       : everything about a landmark is kept in capture time (Detection.t). Detections are projected with the pose
             at capture, frames delivered together are associated one after the other, and absence is judged against
             the pose of the newest frame, not of now. `_lag` is the measured pipeline latency.
Attributes : Bayesian beliefs with evidence tempered to one independent look per `look_s`, so that correlated
             misreads need time to win but a real colour change flips in about 2 s at any frame rate.
Existence  : log-odds; hits raise it, being absent while inside the camera's view lowers it with a per-kind time
             constant. Out of view nothing is forgotten. Empty updates between camera frames are harmless.
"""
from __future__ import annotations
import math
from bisect import bisect_left
from collections import deque
from typing import Optional, Sequence

import numpy as np
from scipy.optimize import linear_sum_assignment

from helm.types import Color, Detection, Kind, Landmark, Light, NavState, Shape
from helm.perception.flash import FlashDecoder, SequenceDecoder

DEFAULTS = {
    'fov_deg': 85.0,            # camera horizontal field of view, used only for negative evidence
    'fov_margin_deg': 5.0,
    'visible_range': {'default': [1.5, 12.0], 'vessel': [2.0, 15.0], 'dock': [2.0, 12.0], 'light': [1.5, 8.0]},
    'miss_grace_s': 0.5,        # shorter gaps are normal (missed frames, control loop faster than the camera)
    'delete_s': {'default': 2.5, 'light': 15.0, 'dock': 6.0},   # then absent-while-visible time to delete
    'tentative_delete_s': 0.6,
    'forget_s': 1200.0,         # drop landmarks not seen for this long even when out of view
    'confirm_hits': 4, 'confirm_s': 0.25, 'confirm_score': 2.5, 'max_score': 8.0,
    'gate': 11.8,               # chi-square, 2 dof, 99.7 %
    'attr_gate': 16.0,          # position + attribute cost above this starts a new landmark
    'assoc_floor_m': 0.35,      # GNSS wander and buoys swinging on their lines, between looks
    'assoc_range_bias': 0.12,   # fraction of range: camera range errors are systematic, so gate wider than sigma
    'heading_sigma': 0.03,      # rad, added to every bearing sigma
    'corr': 0.30, 'drift_m_per_rt_s': 0.03, 'sigma_floor_m': 0.05,
    'look_s': 0.5, 'look_s_light': 0.07, 'belief_floor': 0.002,
    'merge_m': 0.7, 'max_landmarks': 60,
    'radius': {'default': 0.2, 'vessel': 0.8, 'dock': 0.5, 'light': 0.1},
    'flash': {}, 'sequence': {},
}
_GROUP = {Kind.BUOY: 0, Kind.BEACON: 0, Kind.VESSEL: 1, Kind.DOCK: 2, Kind.LIGHT: 3}
_CONFUSED = {frozenset(p) for p in (
    (Color.RED, Color.ORANGE), (Color.ORANGE, Color.YELLOW), (Color.BLACK, Color.BLUE), (Color.BLACK, Color.GREEN))}
_CHROMATIC = (Color.RED, Color.GREEN, Color.BLUE, Color.YELLOW, Color.ORANGE)


def wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


class Belief:
    """Categorical belief with time-tempered evidence and a floor that keeps every state reachable."""

    def __init__(self, states: Sequence, p_ok: float, look_s: float, floor: float, confused=frozenset()):
        self.states, self.look_s, self.floor = tuple(states), look_s, floor
        n = len(self.states)
        lik = np.full((n, n), (1 - p_ok) / (n - 1))
        for i, a in enumerate(self.states):
            for j, b in enumerate(self.states):
                if frozenset((a, b)) in confused:
                    lik[i, j] = 3 * (1 - p_ok) / (n - 1)
        np.fill_diagonal(lik, p_ok)
        self._idx = {s: i for i, s in enumerate(self.states)}
        self._log = np.log(lik)                                  # [observed, true]
        self.b = np.full(n, 1.0 / n)
        self.t = -math.inf

    def update(self, obs, t: float, weight: float = 1.0) -> None:
        i = self._idx.get(obs)
        if i is None:
            return
        w = weight * min(1.0, max(t - self.t, 0.02) / self.look_s)
        self.t = max(t, self.t)
        b = self.b * np.exp(w * self._log[i])
        self.b = np.maximum(b / b.sum(), self.floor)
        self.b /= self.b.sum()

    def nll(self, obs) -> float:
        """Association cost of an observation: 0 when it matches the belief, about 8 when it contradicts it."""
        i = self._idx.get(obs)
        return 0.0 if i is None else -2.0 * math.log(float(np.exp(self._log[i]) @ self.b) / float(np.exp(self._log[i, i])))

    def best(self, default):
        i = int(np.argmax(self.b))
        return self.states[i] if self.b[i] > 0.6 else default


class _Track:
    __slots__ = ('id', 'x', 'y', 'pxx', 'pxy', 'pyy', 'score', 'hits', 't_first', 't_last', 'confirmed',
                 'kinds', 'color', 'shape', 'slip', 'flash', 'seq', 't_lamp', 't_lit', 'group')

    def __init__(self, det: Detection, cfg: dict):
        fl = cfg['belief_floor']
        look = cfg['look_s_light'] if det.kind == Kind.LIGHT else cfg['look_s']
        self.id = 0
        self.score = 0.0; self.hits = 0; self.confirmed = False
        self.t_first = self.t_last = self.t_lamp = det.t; self.t_lit = -math.inf    # capture times
        self.group = _GROUP.get(det.kind)
        self.kinds = Belief((Kind.BUOY, Kind.BEACON), 0.8, cfg['look_s'], fl) if self.group == 0 else det.kind
        self.color = Belief((*_CHROMATIC, Color.BLACK), 0.85, look, fl, _CONFUSED)
        self.shape = Belief((Shape.CRUCIFORM, Shape.CIRCLE, Shape.SQUARE, Shape.TRIANGLE), 0.8, cfg['look_s'], fl)
        self.slip = Belief((1, 2, 3), 0.85, cfg['look_s'], fl)
        self.flash = FlashDecoder(**cfg['flash'])
        self.seq = SequenceDecoder(**cfg['sequence'])

    @property
    def kind(self) -> Kind:
        return self.kinds.best(Kind.BUOY) if isinstance(self.kinds, Belief) else self.kinds

    def attr_cost(self, d: Detection) -> float:
        """Colour of a ball or hull is permanent; colour of a light is not, so it barely counts for association."""
        lamp = Kind.BEACON in (d.kind, self.kind) or d.kind == Kind.LIGHT
        c = (0.2 if lamp else 1.0) * self.color.nll(d.color) + self.shape.nll(d.shape) + self.slip.nll(d.slip)
        if Kind.UNKNOWN in (d.kind, self.kind):
            return c + 1.0
        return c + (0.6 * self.kinds.nll(d.kind) if isinstance(self.kinds, Belief) else 0.0)

    def absorb(self, d: Detection) -> None:
        """Attribute evidence of one associated detection."""
        w = min(max(d.conf, 0.1), 1.0)
        if self.group is None and d.kind in _GROUP:              # an UNKNOWN obstacle got a name
            self.group = _GROUP[d.kind]
            self.kinds = Belief((Kind.BUOY, Kind.BEACON), 0.8, 0.5, self.color.floor) if self.group == 0 else d.kind
        if isinstance(self.kinds, Belief):
            self.kinds.update(d.kind, d.t, w)
        self.shape.update(d.shape, d.t, w)
        self.slip.update(d.slip, d.t, w)
        if d.kind in (Kind.BEACON, Kind.LIGHT):
            lit = d.light in (Light.STEADY, Light.FLASHING) or (d.light == Light.UNKNOWN and d.color in _CHROMATIC)
            if lit or d.light == Light.OFF:
                self.t_lamp = d.t                                # last frame that said lit or dark
                self.flash.push(d.t, lit, d.light == Light.FLASHING)
                self.seq.push(d.t, d.color if lit else None)
            if lit:
                self.color.update(d.color, d.t, w)
                self.t_lit = d.t
        else:
            self.color.update(d.color, d.t, w)

    def landmark(self, t: float, cfg: dict) -> Landmark:
        kind = self.kind
        light = self.flash.state if kind in (Kind.BEACON, Kind.LIGHT) else Light.UNKNOWN
        color = self.color.best(Color.UNKNOWN)
        if light == Light.OFF or (kind == Kind.LIGHT and self.t_lamp - self.t_lit > 0.15):
            color = Color.BLACK                                  # the rules call an unlit indicator BLACK (OFF)
        s, dlt = 0.5 * (self.pxx + self.pyy), math.hypot(0.5 * (self.pxx - self.pyy), self.pxy)
        return Landmark(self.id, kind, self.x, self.y, math.sqrt(s + dlt), color, self.shape.best(Shape.NONE), light,
                        self.slip.best(None), self.hits, self.t_first, self.t_last, _by_kind(cfg['radius'], kind),
                        sequence=self.seq.result if kind == Kind.LIGHT else None)


def _by_kind(table: dict, kind: Kind):
    return table.get(kind.value, table['default'])


def _angular_half(radius: float, rng: float) -> float:
    return math.atan2(radius, max(rng, 0.1))


class Tracker:
    """update() may be called at any rate, with or without new detections; landmarks() returns confirmed objects."""

    def __init__(self, cfg: Optional[dict] = None):
        cfg = dict((cfg or {}).get('tracker', cfg or {}))
        self.cfg = {k: ({**v, **cfg.get(k, {})} if isinstance(v, dict) else cfg.get(k, v)) for k, v in DEFAULTS.items()}
        self.reset()

    def reset(self) -> None:
        self._tracks: list[_Track] = []
        self._poses: deque[tuple] = deque(maxlen=200)            # t, x, y, psi (unwrapped), u, v, r
        self._t: Optional[float] = None                          # time of the last update
        self._lag = 0.0
        self._next_id = 1
        self._t_merge = -math.inf

    # -- public -------------------------------------------------------------------------------------------------
    def update(self, nav: NavState, detections: Sequence[Detection], camera_ok: bool = True) -> None:
        """Pass camera_ok=False while frames are not arriving, so that a dead camera does not erase the map."""
        if not nav.nav_ok:                                       # a bad pose would corrupt the map; skip the frame
            self._t = nav.t
            self._poses.clear()
            return
        dt = 0.0 if self._t is None else min(max(nav.t - self._t, 0.0), 1.0)
        self._t = nav.t
        self._remember(nav)
        for tr in self._tracks:
            q = self.cfg['drift_m_per_rt_s'] ** 2 * dt
            tr.pxx += q; tr.pyy += q
        frames: dict[float, list] = {}
        for d in detections:
            if (m := self._project(d)) is not None:
                frames.setdefault(d.t, []).append(m)
        for t in sorted(frames):                                 # one landmark can appear once per frame, not per poll
            self._associate(frames[t])
        if frames:
            self._lag = min(max(nav.t - max(frames), 0.0), 1.0)
        self._existence(dt, camera_ok)
        if nav.t - self._t_merge > 0.5:
            self._t_merge = nav.t
            self._merge()
        if len(self._tracks) > self.cfg['max_landmarks']:
            self._tracks.sort(key=lambda k: (k.confirmed, k.score, k.t_last), reverse=True)
            del self._tracks[self.cfg['max_landmarks']:]

    def landmarks(self) -> list[Landmark]:
        t = self._t or 0.0
        return sorted((k.landmark(t, self.cfg) for k in self._tracks if k.confirmed), key=lambda m: m.id)

    # -- geometry -----------------------------------------------------------------------------------------------
    def _remember(self, n: NavState) -> None:
        psi = n.psi
        if self._poses:
            if n.t < self._poses[-1][0]:                         # clock went back: new run
                self._poses.clear()
            else:
                psi = self._poses[-1][3] + wrap(n.psi - self._poses[-1][3])
        self._poses.append((n.t, n.x, n.y, psi, n.u, n.v, n.r))

    def _pose_at(self, t: float) -> tuple[float, float, float]:
        ps = self._poses
        i = bisect_left(ps, (t,))
        if i >= len(ps):                                         # newer than the last pose: dead-reckon briefly
            t0, x, y, psi, u, v, r = ps[-1]
            h = min(t - t0, 0.3)
            c, s = math.cos(psi + 0.5 * r * h), math.sin(psi + 0.5 * r * h)
            return x + h * (c * u - s * v), y + h * (s * u + c * v), psi + r * h
        if i == 0:
            return ps[0][1:4]
        a, b = ps[i - 1], ps[i]
        f = (t - a[0]) / max(b[0] - a[0], 1e-9)
        return tuple(a[k] + f * (b[k] - a[k]) for k in (1, 2, 3))

    def _project(self, d: Detection) -> Optional[tuple]:
        """-> detection, x, y, los cos, los sin, variance along, variance across the line of sight."""
        if not (math.isfinite(d.range) and math.isfinite(d.bearing)) or d.range <= 0 or d.conf <= 0:
            return None
        x, y, psi = self._pose_at(d.t)
        c, s = math.cos(psi + d.bearing), math.sin(psi + d.bearing)
        fl = self.cfg['sigma_floor_m'] ** 2
        vr = d.range_sigma ** 2 + fl
        vt = d.range ** 2 * (d.bearing_sigma ** 2 + self.cfg['heading_sigma'] ** 2) + fl
        return d, x + d.range * c, y + d.range * s, c, s, vr, vt

    # -- association and position ---------------------------------------------------------------------------------
    def _associate(self, obs: list[tuple]) -> None:
        used: set[int] = set()
        tracks, floor, limit = self._tracks, self.cfg['assoc_floor_m'] ** 2, self.cfg['attr_gate']
        bias2 = self.cfg['assoc_range_bias'] ** 2
        if obs and tracks:
            cost = np.full((len(obs), len(tracks)), limit)
            for i, (d, x, y, c, s, vr, vt) in enumerate(obs):
                group = _GROUP.get(d.kind)
                vr = vr + bias2 * d.range ** 2
                for j, k in enumerate(tracks):
                    if group is not None and k.group is not None and group != k.group:
                        continue
                    ex, ey = x - k.x, y - k.y
                    sxx = k.pxx + c * c * vr + s * s * vt + floor
                    syy = k.pyy + s * s * vr + c * c * vt + floor
                    sxy = k.pxy + c * s * (vr - vt)
                    det = sxx * syy - sxy * sxy
                    m2 = (syy * ex * ex - 2 * sxy * ex * ey + sxx * ey * ey) / det
                    if m2 < self.cfg['gate']:
                        total = m2 + k.attr_cost(d) + (0.0 if k.confirmed else 1.0)
                        cost[i, j] = min(total, limit)
            for i, j in zip(*linear_sum_assignment(cost)):
                if cost[i, j] < limit:
                    self._fuse(tracks[j], obs[i])
                    used.add(i)
        for i, o in enumerate(obs):
            if i not in used:
                k = _Track(o[0], self.cfg)
                _, k.x, k.y, c, s, vr, vt = o
                k.pxx, k.pyy, k.pxy = c * c * vr + s * s * vt, s * s * vr + c * c * vt, c * s * (vr - vt)
                self._count(k, o[0])
                tracks.append(k)

    def _fuse(self, k: _Track, o: tuple) -> None:
        d, x, y, c, s, vr, vt = o
        corr2 = self.cfg['corr'] ** 2
        # covariance and residual in the line-of-sight frame
        prr = c * c * k.pxx + 2 * c * s * k.pxy + s * s * k.pyy
        ptt = s * s * k.pxx - 2 * c * s * k.pxy + c * c * k.pyy
        prt = c * s * (k.pyy - k.pxx) + (c * c - s * s) * k.pxy
        er, et = c * (x - k.x) + s * (y - k.y), -s * (x - k.x) + c * (y - k.y)
        er_eff, et_eff = vr * max(1.0, corr2 * vr / prr), vt * max(1.0, corr2 * vt / ptt)
        srr, stt = prr + er_eff, ptt + et_eff
        det = srr * stt - prt * prt
        k11, k12 = (prr * stt - prt * prt) / det, (-prr * prt + prt * srr) / det
        k21, k22 = (prt * stt - ptt * prt) / det, (-prt * prt + ptt * srr) / det
        dr, dtg = k11 * er + k12 * et, k21 * er + k22 * et
        nrr, ntt = prr - k11 * prr - k12 * prt, ptt - k21 * prt - k22 * ptt
        nrt = prt - k11 * prt - k12 * ptt
        # correlated frames carry no more information than one look: do not shrink below corr * single-frame sigma
        frr = max(nrr, min(prr, corr2 * vr)); ftt = max(ntt, min(ptt, corr2 * vt))
        nrt *= min(1.0, math.sqrt(max(nrr * ntt, 1e-12) / (frr * ftt)))
        k.x += c * dr - s * dtg; k.y += s * dr + c * dtg
        k.pxx = c * c * frr - 2 * c * s * nrt + s * s * ftt
        k.pyy = s * s * frr + 2 * c * s * nrt + c * c * ftt
        k.pxy = c * s * (frr - ftt) + (c * c - s * s) * nrt
        self._count(k, d)

    def _count(self, k: _Track, d: Detection) -> None:
        k.absorb(d)
        k.hits += 1
        k.score = min(k.score + min(max(d.conf, 0.0), 1.0), self.cfg['max_score'])
        k.t_last = max(k.t_last, d.t)
        if not k.confirmed and k.hits >= self.cfg['confirm_hits'] and k.score >= self.cfg['confirm_score'] \
                and k.t_last - k.t_first >= self.cfg['confirm_s'] - 1e-6:
            k.confirmed, k.id = True, self._next_id
            self._next_id += 1

    # -- existence ------------------------------------------------------------------------------------------------
    def _existence(self, dt: float, camera_ok: bool) -> None:
        cfg = self.cfg
        now = self._t - self._lag                                # what the newest frame could have shown
        x, y, psi = self._pose_at(now)
        half = math.radians(0.5 * cfg['fov_deg'] - cfg['fov_margin_deg'])
        view = [(math.hypot(k.x - x, k.y - y), wrap(math.atan2(k.y - y, k.x - x) - psi)) for k in self._tracks]
        keep = []
        for k, (rng, brg) in zip(self._tracks, view):
            unseen = now - k.t_last
            if unseen > 1e-6 and dt > 0:
                kind = k.kind
                lo, hi = _by_kind(cfg['visible_range'], kind)
                if not k.confirmed:
                    k.score -= dt / cfg['tentative_delete_s'] * max(1.0, 0.5 * k.hits)
                elif camera_ok and unseen > cfg['miss_grace_s'] and lo < rng < hi and abs(brg) < half \
                        and not self._occluded(k, rng, brg, view):
                    k.score -= cfg['max_score'] * dt / _by_kind(cfg['delete_s'], kind)
            if k.score > 0 and unseen < cfg['forget_s']:
                keep.append(k)
        self._tracks = keep

    def _occluded(self, k: _Track, rng: float, brg: float, view: list) -> bool:
        for o, (r, b) in zip(self._tracks, view):
            if o is not k and o.confirmed and r < rng - 0.3 and \
                    abs(wrap(b - brg)) < _angular_half(_by_kind(self.cfg['radius'], o.kind) + 0.15, r):
                return True
        return False

    def _merge(self) -> None:
        """Fold duplicates (same kind, compatible attributes, closer than any two real objects are moored)."""
        ks = sorted(self._tracks, key=lambda k: (not k.confirmed, k.id or 1 << 30))
        gone = set()
        for i, a in enumerate(ks):
            if id(a) in gone or not a.confirmed:
                continue
            for b in ks[i + 1:]:
                if id(b) in gone or a.group != b.group or math.hypot(a.x - b.x, a.y - b.y) > self.cfg['merge_m']:
                    continue
                lamp = Kind.BEACON in (a.kind, b.kind)
                differs = any(p is not None and q is not None and p != q for p, q in (
                    (a.slip.best(None), b.slip.best(None)), (a.shape.best(None), b.shape.best(None)),
                    (None, None) if lamp else (a.color.best(None), b.color.best(None))))
                if differs:
                    continue
                if b.pxx + b.pyy < a.pxx + a.pyy:
                    a.x, a.y, a.pxx, a.pxy, a.pyy = b.x, b.y, b.pxx, b.pxy, b.pyy
                a.hits += b.hits; a.t_last = max(a.t_last, b.t_last); a.score = max(a.score, b.score)
                gone.add(id(b))
        if gone:
            self._tracks = [k for k in self._tracks if id(k) not in gone]
