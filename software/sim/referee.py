"""Independent scorer. It sees the true track, true objects and true water/ball impacts, and nothing the boat claims.

Each task is judged from the recorded track after the run, except impacts, which must be live because lights react to them.
A run is a success only if every element of the tier is done, in order, with no contact and without leaving the course.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from helm.types import Color, Kind, PayloadCommand, TaskId, Tier
from sim.world import Obj, Scene, World

TAU = 2 * math.pi


def wrap(a):
    return (a + math.pi) % TAU - math.pi


@dataclass
class Score:
    task: TaskId
    tier: Tier
    success: bool
    time: Optional[float]                # when the last required element was done; sprint: start buoy to field exit
    contacts: int
    failures: list = field(default_factory=list)
    detail: dict = field(default_factory=dict)


# -- geometry ------------------------------------------------------------------------------------------------------------
def box_disc_gap(bx, by, hl, hb, r) -> float:
    """Distance from a boat-centred box (half length hl, half beam hb) to a disc at body coordinates (bx, by)."""
    return math.hypot(max(abs(bx) - hl, 0.0), max(abs(by) - hb, 0.0)) - r


def boxes_touch(p, hp, q, hq) -> bool:
    """Separating-axis test for two boxes (x, y, psi), (half length, half width)."""
    dx, dy, d = q[0] - p[0], q[1] - p[1], q[2] - p[2]
    c, s = abs(math.cos(d)), abs(math.sin(d))
    for (ang, a, b) in ((p[2], hp, hq), (q[2], hq, hp)):
        ca, sa = math.cos(ang), math.sin(ang)
        if abs(ca * dx + sa * dy) > a[0] + b[0] * c + b[1] * s or abs(-sa * dx + ca * dy) > a[1] + b[0] * s + b[1] * c:
            return False
    return True


def turned(track: np.ndarray, x: float, y: float) -> np.ndarray:
    """Cumulative clockwise angle of the line from (x, y) to the boat along the track, starting at 0."""
    a = np.arctan2(track[:, 2] - y, track[:, 1] - x)
    return np.r_[0.0, np.cumsum(wrap(np.diff(a)))]


class Referee:
    CIRCLE_RANGE = 6.0                   # m; "circling" a buoy from further away does not count
    CLOSE_PASS = 3.0                     # m; a pass this close must also be on the right side at the closest point

    def __init__(self, cfg: dict, world: World, rng):
        d = cfg['design']
        self.cfg, self.w, self.rng = cfg, world, rng
        self.hl, self.hb = d['hull']['loa'] / 2, d['hull']['overall_beam'] / 2
        self.pay = d['payload']
        self.track: list = []            # t, x, y, psi
        self.contacts: list = []         # (t, object), one per touch
        self._touching: set = set()
        self.out_of_bounds: Optional[float] = None
        self._pump_t = 0.0; self._pan = 0.0; self._jet_noise = 0.0
        self.water: dict = {}            # id(obj) -> [current streak, gap, best streak, t when hit_s was reached, total]
        self.balls: list = []            # (t, object or None)
        self._gate, self._rolling = False, []          # gate open?, times at which a released ball leaves the ramp
        self._reach_error = rng.normal(0, cfg['sim']['ball']['reach_error_m'])
        self.pumping = False
        self.docked: dict = {}           # slip -> [streak, t when dock_hold_s was reached]

    # -- live ------------------------------------------------------------------------------------------------------
    def step(self, dt: float, x: float, y: float, psi: float, pay: PayloadCommand) -> None:
        t = self.w.t
        if not self.track or t - self.track[-1][0] >= 0.1 - 1e-6:
            self.track.append((t, x, y, psi))
        self._contacts(t, x, y, psi)
        b = self.w.bounds
        if self.out_of_bounds is None and not (b[0] <= x <= b[1] and b[2] <= y <= b[3]):
            self.out_of_bounds = t
        for s in self.w.scenes:
            if s.task == TaskId.MARINA:
                self._dock(s, dt, x, y, psi)
        self._jet(dt, x, y, psi, pay)
        r = self.cfg['ball_ramp']
        if pay.drop_ball and not self._gate and len(self.balls) + len(self._rolling) < r['balls']:
            self._rolling.append(t + r['gate_s'])
        self._gate = pay.drop_ball
        while self._rolling and t >= self._rolling[0]:
            self._rolling.pop(0)
            self._ball(t, x, y, psi)

    def _contacts(self, t, x, y, psi) -> None:
        c, s = math.cos(psi), math.sin(psi)
        for o in self.w.objs:
            if not o.solid:
                continue
            dx, dy = o.x - x, o.y - y
            if dx * dx + dy * dy > 36.0:
                continue
            if o.rect:
                hit = boxes_touch((x, y, psi), (self.hl, self.hb), (o.x, o.y, o.psi), (o.rect[0] / 2, o.rect[1] / 2))
            else:
                hit = box_disc_gap(c * dx + s * dy, -s * dx + c * dy, self.hl, self.hb, o.r) < 0
            if hit and id(o) not in self._touching:
                self.contacts.append((t, o)); self._touching.add(id(o))
            elif not hit:
                self._touching.discard(id(o))

    def _dock(self, s: Scene, dt, x, y, psi) -> None:
        """In a slip: whole hull between the fingers (stern may stick out 0.3 m), bow short of the pier, within 20 deg."""
        w = self.cfg['sim']['world']['marina']
        a, b = s.truth['frame'].inv(x, y)
        n = round(b / (w['slip_width'] + w['cube'])) + 2
        off = abs(b - (n - 2) * (w['slip_width'] + w['cube']))
        ok = 1 <= n <= 3 and off < w['slip_width'] / 2 - self.hb + 0.05 and a + self.hl < 0.05 and \
            a - self.hl > -w['finger_len'] - 0.3 and abs(wrap(psi - s.truth['frame'].psi)) < math.radians(20)
        for k in (1, 2, 3):
            st = self.docked.setdefault(k, [0.0, None])
            st[0] = st[0] + dt if ok and k == n else 0.0
            if st[0] >= self.cfg['assume']['dock_hold_s'] and st[1] is None:
                st[1] = self.w.t

    def _jet(self, dt, x, y, psi, pay) -> None:
        j = self.cfg['sim']['jet']
        self._pump_t = self._pump_t + dt if pay.pump else 0.0
        lim = math.radians(self.pay['nozzle_pan_deg'])
        want = max(-lim, min(lim, pay.nozzle_pan))
        step = math.radians(j['pan_rate_dps']) * dt
        self._pan += max(-step, min(step, want - self._pan))
        self._jet_noise += -self._jet_noise * dt / 0.5 + math.sqrt(2 * dt / 0.5) * math.radians(j['sigma_deg']) * self.rng.standard_normal()
        self.pumping = self._pump_t > j['lag_s']
        hit = None
        if self.pumping:
            nx, ny = x + self.pay['nozzle_x'] * math.cos(psi), y + self.pay['nozzle_x'] * math.sin(psi)
            a = psi + self._pan + self._jet_noise
            cross = -math.sin(a) * self.w.wind[0] + math.cos(a) * self.w.wind[1]
            hit = self._first_hit(nx, ny, a + math.radians(j['wind_deg_per_ms']) * cross, self.pay['water_range_m'], j['target_half_width'])
        need = self.cfg['assume']['water_hit_s']
        if hit is not None:
            self.water.setdefault(id(hit), [0.0, 0.0, 0.0, None, 0.0])
        for k, h in self.water.items():
            if hit is not None and k == id(hit):
                h[0] += dt; h[1] = 0.0; h[4] += dt
                h[2] = max(h[2], h[0])
                if h[0] >= need and h[3] is None:
                    h[3] = self.w.t
                    self._soaked(hit)
            else:
                h[1] += dt
                if h[1] > 0.5:                                   # "steady stream": a gap this long restarts the count
                    h[0] = 0.0

    def _targets(self):
        for o in self.w.objs:
            if o.kind == Kind.VESSEL:
                yield o, o.psi
            elif o.kind == Kind.LIGHT and o.color == Color.RED:
                yield o, o.facing + math.pi / 2

    def _first_hit(self, nx, ny, a, reach, half) -> Optional[Obj]:
        """First target whose marked face (a segment 2*half long) the ray crosses within reach."""
        best, who = reach, None
        ca, sa = math.cos(a), math.sin(a)
        for o, along in self._targets():
            dx, dy = o.x - nx, o.y - ny
            if abs(dx) > 6 or abs(dy) > 6:
                continue
            ux, uy = math.cos(along), math.sin(along)
            den = ca * uy - sa * ux
            if abs(den) < 0.17:                                  # grazing: the face is edge-on
                continue
            r = (dx * uy - dy * ux) / den
            m = (dx * sa - dy * ca) / den
            if 0.2 < r < best and abs(m) <= half:
                best, who = r, o
        return who

    def _soaked(self, o: Obj) -> None:
        for s in self.w.scenes:
            if s.task == TaskId.MARINA and s.tier != Tier.CORE and o is s.truth['fire'] and s.truth['fire_out_t'] is None:
                if self.docked[s.truth['slip']][1] is None:      # water before docking does not count: "after docking"
                    self.water[id(o)][3] = None
                else:
                    self.w.extinguish(s)

    def _ball(self, t, x, y, psi) -> None:
        """The ball rolls off the bow and falls. It counts where it crosses deck height: on a hull, or beside it into the water."""
        r = self.cfg['ball_ramp']
        fall = math.sqrt(max(r['release_height_m'] - self.cfg['assume']['ball_deck_height_m'], 0.0) / r['release_height_m'])
        d = self.hl + fall * (r['reach_m'] + self._reach_error + r['spread_m'] * self.rng.standard_normal())
        b = r['side_m'] + fall * r['spread_side_m'] * self.rng.standard_normal()
        px, py = x + d * math.cos(psi) - b * math.sin(psi), y + d * math.sin(psi) + b * math.cos(psi)
        for o in self.w.objs:
            if o.kind == Kind.VESSEL:
                c, s = math.cos(o.psi), math.sin(o.psi)
                dx, dy = px - o.x, py - o.y
                if abs(c * dx + s * dy) < o.rect[0] / 2 and abs(-s * dx + c * dy) < o.rect[1] / 2:
                    self.balls.append((t, o))
                    return
        self.balls.append((t, None))

    # -- verdict ---------------------------------------------------------------------------------------------------
    def score(self, scene: Optional[Scene] = None) -> Score:
        s = scene or self.w.scenes[0]
        tr = np.array(self.track)
        mine = {id(o) for o in s.objs}
        contacts = [(t, o) for t, o in self.contacts if id(o) in mine]
        fails: list = []
        detail: dict = {}
        done = getattr(self, '_judge_' + s.task.value)(s, tr, fails, detail)
        if contacts:
            t, o = contacts[0]
            fails.append(f'contact with {o.role or o.kind.value} at {t:.0f} s')
        if self.out_of_bounds is not None:
            fails.append(f'left the course at {self.out_of_bounds:.0f} s')
        return Score(s.task, s.tier, not fails, done if not fails else None, len(contacts), fails, detail)

    def _circled(self, tr, x, y, direction: int, after: float = -1.0):
        """First full turn around (x, y) in `direction` (+1 clockwise) within CIRCLE_RANGE. -> (begin, end) index or None."""
        ang = turned(tr, x, y) * direction
        near = np.hypot(tr[:, 1] - x, tr[:, 2] - y) <= self.CIRCLE_RANGE
        base, i0 = None, 0
        for i in range(len(tr)):
            if not near[i] or tr[i, 0] < after:
                base = None
                continue
            if base is None or ang[i] < base:
                base, i0 = ang[i], i
            if ang[i] - base >= TAU:
                j = i0 + int(np.nonzero(ang[i0:i + 1] <= ang[i] - TAU)[0][-1])      # latest start of that full turn
                return j, i
        return None

    @staticmethod
    def _color_at(changes, o: Obj, t: float) -> Color:
        """Colour of a light at time t: its first colour with every change up to t applied."""
        col = o.color0
        for tc, who, new in changes:
            if who is o and tc <= t:
                col = new
        return col

    def _judge_safe_passage(self, s, tr, fails, detail):
        T = s.truth
        ent = self._circled(tr, T['entry'].x0, T['entry'].y0, +1)
        if ent is None:
            fails.append('ENTRY not circled clockwise')
            return None
        t_in = tr[ent[1], 0]
        ex = self._circled(tr, T['exit'].x0, T['exit'].y0, -1, after=max(t_in, *(c[0] for c in T['changes']), 0.0) if T['changes'] else t_in)
        if ex is None:
            fails.append('EXIT not circled counterclockwise')
            return None
        while True:                                              # circling ENTRY again starts the task over, also after an interruption
            again = self._circled(tr, T['entry'].x0, T['entry'].y0, +1, after=tr[ent[1], 0])
            if again is None or again[1] >= ex[0]:
                break
            ent = again
        # The passage ends where the boat arrives at EXIT. A full turn counted from CIRCLE_RANGE may have begun while it was still
        # among the last marks: those must be judged too, and on their whole pass.
        there = np.nonzero(np.hypot(tr[ex[0]:ex[1], 1] - T['exit'].x0, tr[ex[0]:ex[1], 2] - T['exit'].y0) < self.CLOSE_PASS)[0]
        run = tr[ent[1]:ex[0] + (int(there[0]) if len(there) else 0) + 1]
        if len(run) < 3:
            fails.append('no transit between ENTRY and EXIT')
            return None
        detail['wrong_side'] = 0
        for o in s.objs:
            if o.role != 'mark':
                continue
            dist = np.hypot(run[:, 1] - o.x0, run[:, 2] - o.y0)
            i = int(dist.argmin())
            col = self._color_at(T['changes'], o, run[i, 0])
            if col not in (Color.RED, Color.GREEN):
                continue
            want = 1 if col == Color.RED else -1                 # red to starboard: the boat goes clockwise around it
            total = float(turned(run, o.x0, o.y0)[-1])
            wrong = not (0 < want * total < TAU) and abs(total) > math.radians(60)
            if 0 < i < len(run) - 1 and dist[i] < self.CLOSE_PASS:
                # direction of travel over 1 m either side of the closest point, or more if the boat stopped or backed up there:
                # at the turning point of a to and fro neither the velocity nor a short chord says on which side it passed
                for reach in (1.0, 1.5, 2.0, 3.0, 4.0):
                    far = np.nonzero(np.hypot(run[:, 1] - run[i, 1], run[:, 2] - run[i, 2]) >= reach)[0]
                    j0, j1 = far[far < i], far[far > i]
                    j0, j1 = (j0[-1] if len(j0) else 0), (j1[0] if len(j1) else len(run) - 1)
                    vx, vy = run[j1, 1] - run[j0, 1], run[j1, 2] - run[j0, 2]
                    if math.hypot(vx, vy) > reach:
                        break
                starboard = vx * (o.y0 - run[i, 2]) - vy * (o.x0 - run[i, 1]) > 0
                wrong |= starboard != (col == Color.RED)
            if wrong:
                detail['wrong_side'] += 1
                fails.append(f'{col.value} passed on the wrong side at {run[i, 0]:.0f} s')
        return tr[ex[1], 0]

    def _judge_sprint(self, s, tr, fails, detail):
        T, A = s.truth, self.cfg['assume']
        near = lambda o, r: np.nonzero(np.hypot(tr[:, 1] - o.x0, tr[:, 2] - o.y0) <= r)[0]
        at = near(T['start'], A['sprint_start_radius_m'])
        if not len(at):
            fails.append('START buoy not visited')
            return None
        i0 = at[0]
        need = math.radians(A['sprint_loop_min_deg'])
        loop = None
        for o in [o for o in s.objs if o.role == 'ball']:
            run = tr[i0:]
            close = np.hypot(run[:, 1] - o.x0, run[:, 2] - o.y0) <= self.CIRCLE_RANGE
            ang, lo, hi = turned(run, o.x0, o.y0), None, None
            for i in range(len(run)):
                if not close[i]:
                    lo = hi = None
                    continue
                lo, hi = (ang[i], ang[i]) if lo is None else (min(lo, ang[i]), max(hi, ang[i]))
                if hi - lo >= need:
                    if o is T['target']:
                        loop = i0 + i
                    else:
                        fails.append(f'looped the {o.color.value} ball instead')
                    break
        if loop is None:
            fails.append('target not looped')
            return None
        m = self.cfg['sim']['world']['sprint']['exit_margin_m']
        loc = np.array([T['frame'].inv(x, y) for x, y in tr[loop:, 1:3]])
        out = np.nonzero((np.abs(loc[:, 0]) > T['area'][0] + m) | (np.abs(loc[:, 1]) > T['area'][1] + m))[0]
        if not len(out):
            fails.append('field not exited')
            return None
        e = loop + int(out[0])
        if s.tier != Tier.CORE:
            d = float(np.hypot(tr[loop:e + 1, 1] - T['end'].x0, tr[loop:e + 1, 2] - T['end'].y0).min())
            posts = [o for o in s.objs if o.role == 'post']
            exit_post = min(posts, key=lambda o: math.hypot(o.x0 - tr[e, 1], o.y0 - tr[e, 2]))
            if d > A['sprint_end_radius_m'] or exit_post is not T['end']:
                fails.append('exited away from the END buoy')
        return tr[e, 0] - tr[i0, 0]

    def _judge_marina(self, s, tr, fails, detail):
        T = s.truth
        t = self.docked.get(T['slip'], [0, None])[1]
        others = [k for k, v in self.docked.items() if v[1] is not None and k != T['slip']]
        if others:
            fails.append('docked in a RED slip')
        if t is None:
            fails.append('not docked in the GREEN slip')
            return None
        if s.tier == Tier.CORE:
            return t
        if T['fire_out_t'] is None:
            fails.append('fire not put out')
            return None
        if s.tier == Tier.ADVANCED:
            return T['fire_out_t']
        return self._payload(s, T['vessel'], T['payload'], fails)

    def _payload(self, s, vessel, payload, fails):
        wrong = [o for o in s.objs if o.kind == Kind.VESSEL and o is not vessel and self.water.get(id(o), [0] * 5)[4] > 1.0]
        wrong += [o for _, o in self.balls if o is not None and o is not vessel]
        if wrong:
            fails.append('delivered to the wrong vessel')
        if payload == 'water':
            t = self.water.get(id(vessel), [0, 0, 0, None])[3]
        else:
            t = next((t for t, o in self.balls if o is vessel), None)
            if self.water.get(id(vessel), [0] * 5)[4] > 1.0:
                fails.append('water delivered where a ball was asked for')
        if t is None:
            fails.append(f'{payload} not delivered')
        return t

    def _judge_delivery(self, s, tr, fails, detail):
        t0 = s.taskings[0].t
        want = [o for o in s.objs if o.role == 'assigned']
        times = [self.water.get(id(o), [0, 0, 0, None])[3] for o in want]
        if any(o.role == 'other' and self.water.get(id(o), [0] * 5)[4] > 1.0 for o in s.objs):
            fails.append('watered a vessel that was not assigned')
        missing = sum(t is None for t in times)
        if missing:
            fails.append(f'{missing} of {len(want)} vessels not watered')
            return None
        return max(times) - t0

    def _judge_dynamic_response(self, s, tr, fails, detail):
        t0, (x, y) = s.taskings[0].t, s.truth['point']
        streak = 0.0
        for a, b in zip(tr[:-1], tr[1:]):
            inside = b[0] > t0 and math.hypot(b[1] - x, b[2] - y) <= s.truth['radius']
            streak = streak + b[0] - a[0] if inside else 0.0
            if streak >= self.cfg['assume']['rally_hold_s']:
                return b[0] - t0
        fails.append('rally point not held')
        return None
