"""Local planner for buoy fields, docks and open water.

How it works, and why: the objects on the map (plus a ring of virtual points standing for open water around them) are
Delaunay-triangulated, so every triangle edge is a GAP between two neighbours and any route is a sequence of gap crossings.
"Green to port, red to starboard" is a statement about topology, not about distance: it fixes the direction in which the line
from each coloured buoy to the boat turns while the boat goes by, even when the pass is wide or another buoy lies in between.
A* therefore searches over (gap, winding signature), where the signature is an integer that records how the route so far has
gone around every coloured buoy, and it adds the sweep already sailed (Disc.turned), so re-planning in mid-field never forgets
what was passed. A finished route pays `wrong_side_cost` metres per buoy passed on the wrong side instead of being forbidden,
so a contradictory map (a misread colour) still yields the least bad route. The chosen route is relaxed as an elastic band that
trades length against clearance; nodes are projected out of a hard disc around each object, so smoothing cannot change sides.
"""
from __future__ import annotations
import heapq
import math
from dataclasses import dataclass
from typing import Optional, Sequence

import numpy as np
from scipy.spatial import Delaunay, QhullError

PORT, FREE, STARBOARD = -1, 0, 1      # side an object must be passed on = sign of the clockwise sweep seen from it
OPEN = 2                              # either side, but do not go around it
TAU = 2 * math.pi


@dataclass
class Disc:
    x: float
    y: float
    r: float = 0.2
    side: int = FREE
    turned: float = 0.0               # clockwise sweep of the line from it to the boat so far, rad: how the boat has gone round it
    low: float = 0.0                  # smallest and largest value `turned` has had
    high: float = 0.0


@dataclass
class Plan:
    path: np.ndarray                  # N x 2, starts at the boat
    cost: float
    wrong: int                        # coloured buoys this route passes on the wrong side
    clearance: float                  # smallest distance from the path to an object's edge, end points excluded
    length: float


def sweep(path: np.ndarray, x: float, y: float) -> float:
    """Angle the line of sight from (x, y) to a point moving along path turns through; clockwise positive."""
    a = np.arctan2(path[:, 1] - y, path[:, 0] - x)
    d = np.diff(a)
    return float(((d + math.pi) % TAU - math.pi).sum())


def resample(pts: np.ndarray, step: float) -> np.ndarray:
    pts = np.asarray(pts, float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    pts, seg = pts[np.r_[True, seg > 1e-6]], seg[seg > 1e-6]
    if len(pts) < 2:
        return np.vstack([pts[0], pts[0]])
    s = np.r_[0.0, np.cumsum(seg)]
    q = np.linspace(0.0, s[-1], max(2, int(math.ceil(s[-1] / step)) + 1))
    return np.c_[np.interp(q, s, pts[:, 0]), np.interp(q, s, pts[:, 1])]


class Planner:
    NOT_PASSED = math.radians(60)     # a smaller total sweep means the object was never gone past
    NOT_AROUND = math.radians(245)    # more than this counts as having gone around (assume.sprint_loop_min_deg, less a margin)

    def __init__(self, cfg: dict):
        self.c = {'boat_half_width': cfg['design']['hull']['overall_beam'] / 2, **cfg['planner']}

    def plan(self, start, goal, discs: Sequence[Disc], fence: Optional[tuple] = None,
             previous: Optional[np.ndarray] = None) -> Optional[Plan]:
        """fence = (xmin, xmax, ymin, ymax).
        `previous` route gets a small discount so that two equal routes do not alternate."""
        start, goal = np.asarray(start, float), np.asarray(goal, float)
        for margin in (self.c['margin'], 0.12):                  # the second try squeezes through tight gaps
            route = self._route(start, goal, discs, fence, previous, margin)
            if route is not None:
                break
        else:
            return None
        pts, cost, wrong = route
        path = self._relax(pts, discs)
        seg = np.hypot(*np.diff(path, axis=0).T)
        return Plan(path, cost, wrong, self.clearance(path, discs), float(seg.sum()))

    @staticmethod
    def clearance(path: np.ndarray, discs: Sequence[Disc]) -> float:
        if not discs:
            return math.inf
        o = np.array([(d.x, d.y, d.r) for d in discs])
        mid = path[2:-2] if len(path) > 6 else path
        return float((np.hypot(mid[:, None, 0] - o[None, :, 0], mid[:, None, 1] - o[None, :, 1]) - o[None, :, 2]).min())

    def wrong_side(self, total: float, d: Disc) -> bool:
        """Is this total clockwise sweep around a buoy against its rule?"""
        if d.side == OPEN:                                       # going back and forth on one side adds nothing, hence the range
            return max(d.high, total) - min(d.low, total) > self.NOT_AROUND
        return not (0 < total * d.side < TAU) and abs(total) > self.NOT_PASSED

    # -- gap graph -------------------------------------------------------------------------------------------------
    def _gaps(self, start, goal, discs, fence, previous, margin):
        """Triangulate and place crossing points. -> triangle of start and goal, per-triangle list of (node, next triangle),
        node coordinates, node extra cost; or None when a straight line is all we can offer."""
        c = self.c
        obs = np.array([(d.x, d.y) for d in discs]).reshape(-1, 2)
        every = np.vstack([obs, start, goal])
        lo, hi = every.min(axis=0) - c['ring_m'], every.max(axis=0) + c['ring_m']
        if fence is not None:                                    # ring just outside the fence: gaps to it stay usable
            lo = np.maximum(lo, np.array([fence[0], fence[2]]) - 1.0)
            hi = np.minimum(hi, np.array([fence[1], fence[3]]) + 1.0)
        n = 5
        ring = np.array([(x, y) for x in np.linspace(lo[0], hi[0], n) for y in np.linspace(lo[1], hi[1], n)
                         if x in (lo[0], hi[0]) or y in (lo[1], hi[1])])
        pts = np.vstack([obs, ring])
        rad = np.r_[[d.r for d in discs], np.full(len(ring), 0.3)]
        try:
            tri = Delaunay(pts + 1e-6 * np.random.default_rng(0).standard_normal(pts.shape))
        except QhullError:
            return None
        ends = tri.find_simplex(np.vstack([start, goal]))
        if ends.min() < 0:                                       # outside the fence: the safety supervisor handles it
            return None
        half, ideal = c['boat_half_width'] + margin, c['boat_radius'] + c['prefer']
        prev = previous[::2] if previous is not None and len(previous) > 3 else None
        exits: list[list] = [[] for _ in tri.simplices]
        nodes: list = []
        extra: list = []
        for t, (simp, nbr) in enumerate(zip(tri.simplices.tolist(), tri.neighbors.tolist())):
            for k in range(3):
                nxt = nbr[k]
                if nxt < t:                                      # hull edge (-1) or already done from the other side
                    continue
                a, b = simp[(k + 1) % 3], simp[(k + 2) % 3]
                (ax, ay), (bx, by) = pts[a].tolist(), pts[b].tolist()
                L = math.hypot(bx - ax, by - ay)
                free = L - rad[a] - rad[b]
                if free < 2 * half:
                    continue
                if free < 2 * ideal + 1.0:
                    at = [rad[a] + 0.5 * free]
                else:
                    at = [rad[a] + ideal, L - rad[b] - ideal] + ([0.5 * L] if free > 8.0 else [])
                for s in at:
                    x, y = ax + (bx - ax) * s / L, ay + (by - ay) * s / L
                    if fence is not None and not (fence[0] <= x <= fence[1] and fence[2] <= y <= fence[3]):
                        continue
                    short = max(0.0, ideal - min(s - rad[a], L - s - rad[b])) / ideal
                    cost = c['clearance_weight'] * short * short
                    if prev is not None and np.min((prev[:, 0] - x) ** 2 + (prev[:, 1] - y) ** 2) > 1.0:
                        cost += 0.4                              # hysteresis: leaving the previous route is not free
                    exits[t].append((len(nodes), nxt)); exits[nxt].append((len(nodes), t))
                    nodes.append((x, y)); extra.append(cost)
        return int(ends[0]), int(ends[1]), exits, nodes, extra

    def _route(self, start, goal, discs, fence, previous, margin):
        straight = np.vstack([start, goal])
        g = self._gaps(start, goal, discs, fence, previous, margin)
        if g is None:
            return straight, float(np.hypot(*(goal - start))), 0
        t0, t1, exits, nodes, extra = g
        S, G = len(nodes), len(nodes) + 1
        xy = np.array([*nodes, start.tolist(), goal.tolist()])
        extra = extra + [0.0, 0.0]
        rules = [d for d in discs if d.side != FREE]
        m = len(rules)
        # Bearing from every coloured buoy to every node. A step p -> q turns the line of sight by the principal value of
        # ang[q] - ang[p]; the multiples of 2 pi this drops are the winding numbers, packed 4 bits per buoy in one integer.
        ang = np.stack([np.arctan2(xy[:, 1] - d.y, xy[:, 0] - d.x) for d in rules], axis=1) if m else np.zeros((len(xy), 0))
        weight = [1 << (4 * i) for i in range(m)]
        past = [d.turned for d in rules]
        ang_l, xy_l = ang.tolist(), xy.tolist()
        wind_cache: dict = {}

        def wind(p: int, q: int) -> int:
            key = (p, q)
            w = wind_cache.get(key)
            if w is None:
                w = 0
                for i in range(m):
                    d = ang_l[q][i] - ang_l[p][i]
                    if d > math.pi:
                        w -= weight[i]
                    elif d < -math.pi:
                        w += weight[i]
                wind_cache[key] = w
            return w

        # which winding numbers at the goal are acceptable, buoy by buoy
        ok = [{k for k in range(-3, 4) if not self.wrong_side(past[i] + ang_l[G][i] - ang_l[S][i] + TAU * k, d)}
              for i, d in enumerate(rules)]

        def penalty(code: int) -> int:
            bad = 0
            for i in range(m):
                k = ((code + 8 * weight[i]) >> (4 * i)) & 15     # undo the borrow from lower, negative digits
                k = k - 8
                code -= k * weight[i]
                bad += k not in ok[i]
            return bad

        h = [math.hypot(x - goal[0], y - goal[1]) for x, y in xy_l]
        heap = [(h[S], 0, 0.0, t0, S, 0, None)]
        best: dict = {}
        count = 0
        finished = None
        while heap:
            f, _, cost, t, p, code, parent = heapq.heappop(heap)
            if finished is not None and f >= finished[0] or count > 60000:
                break
            if (t, p, code) in best:
                continue
            best[(t, p, code)] = True
            node = (p, parent)
            if t == t1:
                code_g = code + wind(p, G)
                bad = penalty(code_g)
                total = cost + h[p] + bad * self.c['wrong_side_cost']
                if finished is None or total < finished[0]:
                    finished = (total, bad, node)
            for q, nxt in exits[t]:
                if q == p:
                    continue
                code_q = code + wind(p, q)
                if (nxt, q, code_q) in best:
                    continue
                a, b = xy_l[p], xy_l[q]
                c2 = cost + math.hypot(a[0] - b[0], a[1] - b[1]) + extra[q]
                count += 1
                heapq.heappush(heap, (c2 + h[q], count, c2, nxt, q, code_q, node))
        if finished is None:
            return None
        total, bad, node = finished
        route = [xy_l[G]]
        while node is not None:
            route.append(xy_l[node[0]]); node = node[1]
        return np.array(route[::-1]), total, bad

    # -- elastic band ----------------------------------------------------------------------------------------------
    def _relax(self, pts: np.ndarray, discs: Sequence[Disc], step: float = 0.4, iters: int = 60) -> np.ndarray:
        path = resample(pts, step)
        lo, hi = path.min(axis=0) - 3.0, path.max(axis=0) + 3.0  # objects far from the route do not push it
        near_by = [d for d in discs if lo[0] < d.x < hi[0] and lo[1] < d.y < hi[1]]
        if len(path) < 4 or not near_by:
            return path
        ox, oy, r = np.array([(d.x, d.y, d.r) for d in near_by]).T
        ideal, hard = self.c['boat_radius'] + self.c['prefer'], self.c['boat_half_width'] + 0.12
        x, y = path.T
        for i in range(iters):
            mx = 0.6 * (0.5 * (x[:-2] + x[2:]) - x[1:-1])        # pull towards a straight line
            my = 0.6 * (0.5 * (y[:-2] + y[2:]) - y[1:-1])
            dx, dy = x[1:-1, None] - ox, y[1:-1, None] - oy
            d = np.sqrt(dx * dx + dy * dy) + 1e-6
            near = np.maximum(ideal + r - d, 0.0) / ideal        # push away from objects closer than ideal
            push = 0.45 * np.minimum(near, 1.0) ** 2 / d
            mx += (dx * push).sum(axis=1); my += (dy * push).sum(axis=1)
            k = np.minimum(1.0, 0.12 / (np.sqrt(mx * mx + my * my) + 1e-9))
            px, py = x[1:-1] + k * mx, y[1:-1] + k * my
            # hard limit: wider than half the node spacing, so the band cannot slip across an object between two nodes
            dx, dy = px[:, None] - ox, py[:, None] - oy
            d = np.sqrt(dx * dx + dy * dy) + 1e-6
            out = np.minimum(np.maximum(hard + r - d, 0.0), 0.3) / d
            x[1:-1], y[1:-1] = px + (dx * out).sum(axis=1), py + (dy * out).sum(axis=1)
            if i % 20 == 19:
                x, y = resample(np.c_[x, y], step).T
        path = np.c_[x, y]
        for k in near_by:                                        # smoothing must not change how anything is passed
            if abs(sweep(path, k.x, k.y) - sweep(resample(pts, step), k.x, k.y)) > math.pi:
                return resample(pts, step)
        return path
