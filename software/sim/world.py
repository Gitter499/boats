"""Random courses for the five RoboBoat 2027 tasks, with wind, current and lights that change while the boat is under way.

The primer gives the tasks but almost no dimensions. Everything that is ours rather than RoboNation's is a named value under
`sim.world` or `assume` in config/roboboat.yaml. What the crew could know before a run (rough positions of each area, the
assigned target colour) is put in Scene.brief with survey error; everything else must be seen.

Truth lives here. Behaviours never receive a World; only the sensors, the referee and the plots do.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from helm.types import Color, Kind, Light, Shape, TaskId, Tasking, Tier

SHAPES = (Shape.CRUCIFORM, Shape.CIRCLE, Shape.SQUARE, Shape.TRIANGLE)


@dataclass(eq=False)
class Obj:
    kind: Kind
    x: float
    y: float
    r: float = 0.18                      # contact radius; ignored when rect is set
    rect: Optional[tuple] = None         # length along psi, width: contact outline
    psi: float = 0.0
    color: Color = Color.UNKNOWN
    light: Light = Light.UNKNOWN         # OFF / STEADY / FLASHING for lamps
    shape: Shape = Shape.NONE
    slip: Optional[int] = None
    height: float = 0.35                 # visible height, sets range accuracy
    role: str = ''                       # referee only
    solid: bool = True
    seen: bool = True                    # the detector has a class for it
    facing: Optional[float] = None       # visible only from within 75 deg of this direction
    moored: bool = True
    x0: float = 0.0
    y0: float = 0.0
    phase: float = 0.0

    def __post_init__(self):
        self.x0, self.y0 = self.x, self.y
        self.color0 = self.color             # colour at the start of the run


@dataclass
class Scene:
    task: TaskId
    tier: Tier
    objs: list
    brief: dict                          # what the crew can tell the boat beforehand
    truth: dict                          # for the referee
    start: tuple = (0.0, 0.0, 0.0)
    taskings: list = field(default_factory=list)


def _pick(rng, options):
    """rng.choice would turn str enums into numpy strings."""
    return options[int(rng.integers(len(options)))]


def _spread(objs, x, y, gap) -> bool:
    return all(math.hypot(o.x - x, o.y - y) >= gap + (0.5 if o.rect else 0.0) for o in objs)


class Frame:
    """Scene-local axes: a ahead, b to starboard, placed at (x, y) with heading psi."""

    def __init__(self, x, y, psi):
        self.x, self.y, self.psi = x, y, psi
        self.c, self.s = math.cos(psi), math.sin(psi)

    def __call__(self, a, b):
        return self.x + self.c * a - self.s * b, self.y + self.s * a + self.c * b

    def inv(self, x, y):
        dx, dy = x - self.x, y - self.y
        return self.c * dx + self.s * dy, -self.s * dx + self.c * dy


class World:
    def __init__(self, cfg: dict, seed: int, task, tier=Tier.CORE, wind: float = 6.0, layout: Optional[list] = None):
        """task + tier for a single area, or layout = [(TaskId, Tier, x, y, psi), ...] for a full course."""
        self.cfg, self.w = cfg, cfg['sim']['world']
        ss = np.random.SeedSequence(seed).spawn(3)
        self.rng, self._wind_rng, self._event_rng = (np.random.default_rng(s) for s in ss)
        self.t = 0.0
        self.pinger: Optional[tuple] = None
        self.scenes: list[Scene] = []
        if layout is None:
            layout = [(TaskId(task), Tier(tier), 0.0, 0.0, self.rng.uniform(-math.pi, math.pi))]
        for tk, tr, x, y, psi in layout:
            self.scenes.append(getattr(self, '_' + TaskId(tk).value)(Tier(tr), Frame(x, y, psi)))
        self.objs = [o for s in self.scenes for o in s.objs]
        for o in self.objs:
            o.phase = float(self.rng.uniform(0, 2 * math.pi))
            o.color0 = o.color
        self.start = self.scenes[0].start
        pts = np.array([(o.x, o.y) for o in self.objs] + [self.start[:2]] + [(k.x, k.y) for s in self.scenes for k in s.taskings if k.x is not None])
        m = self.w['bounds_margin_m']
        self.bounds = (pts[:, 0].min() - m, pts[:, 0].max() + m, pts[:, 1].min() - m, pts[:, 1].max() + m)
        # weather
        self.wind_mean = float(wind)
        self.wind_from = float(self._wind_rng.uniform(-math.pi, math.pi))
        self._gust = self._veer = 0.0
        cur, a = self.cfg['sim']['current_max'] * self._wind_rng.random(), self._wind_rng.uniform(0, 2 * math.pi)
        self.current = (cur * math.cos(a), cur * math.sin(a))
        self.wind = (0.0, 0.0)
        self._blow(1e-9)

    # -- time ------------------------------------------------------------------------------------------------------
    def step(self, dt: float, boat=None) -> None:
        """boat = (x, y, psi) truth; lights react to where the boat is."""
        self.t += dt
        self._blow(dt)
        k = self.w['wander_m']
        for o in self.objs:
            if o.moored:
                o.x = o.x0 + k * math.sin(0.35 * self.t + o.phase)
                o.y = o.y0 + k * math.sin(0.27 * self.t + 2.1 * o.phase)
        if boat is not None:
            for s in self.scenes:
                f = getattr(self, '_events_' + s.task.value, None)
                if f:
                    f(s, boat)

    def _blow(self, dt: float) -> None:
        w, n = self.cfg['sim']['wind'], self._wind_rng.standard_normal
        self._gust += -self._gust * dt / w['gust_tau_s'] + math.sqrt(2 * dt / w['gust_tau_s']) * w['gust_ratio'] * self.wind_mean * n()
        self._veer += -self._veer * dt / w['veer_tau_s'] + math.sqrt(2 * dt / w['veer_tau_s']) * math.radians(w['veer_deg']) * n()
        v, a = max(0.0, self.wind_mean + self._gust), self.wind_from + self._veer
        self.wind = (-v * math.cos(a), -v * math.sin(a))

    # -- helpers ---------------------------------------------------------------------------------------------------
    def _hint(self, x, y) -> tuple:
        s = self.w['brief_sigma_m']
        return float(x + self.rng.normal(0, s)), float(y + self.rng.normal(0, s))

    def _start(self, f: Frame, a, b, target) -> tuple:
        x, y = f(a, b)
        psi = math.atan2(target[1] - y, target[0] - x) + math.radians(self.rng.uniform(-1, 1) * self.w['start_heading_deg'])
        return x, y, psi

    def _beacon(self, xy, color, **kw) -> Obj:
        return Obj(Kind.BEACON, *xy, r=self.w['safe_passage']['float_radius'], color=color, height=0.45,
                   light=Light.OFF if color == Color.BLACK else Light.STEADY, **kw)

    @staticmethod
    def set_light(o: Obj, color: Color) -> None:
        o.color, o.light = color, Light.OFF if color == Color.BLACK else Light.STEADY

    def _vessel(self, xy, psi, shape, color) -> Obj:
        d = self.w['delivery']
        return Obj(Kind.VESSEL, *xy, rect=(d['vessel_len'], d['vessel_beam']), psi=psi, color=color, shape=shape, height=0.75)

    def _clutter(self, f: Frame, objs, a, b, n, gap=3.0) -> list:
        """Loose obstacle buoys in a box of half-lengths a, b."""
        out = []
        for _ in range(200):
            if len(out) == n:
                break
            x, y = f(self.rng.uniform(-a, a), self.rng.uniform(-b, b))
            if _spread(objs + out, x, y, gap) and math.hypot(x - f.x, y - f.y) > 4.0:      # not beside the waiting boat
                out.append(Obj(Kind.BUOY, x, y, r=0.15, color=_pick(self.rng, [Color.BLACK, Color.ORANGE]), height=0.25, role='clutter'))
        return out

    # -- Task 1 ----------------------------------------------------------------------------------------------------
    def _safe_passage(self, tier: Tier, f: Frame) -> Scene:
        """Draw a hidden safe path from ENTRY to EXIT, then put greens to its left, reds to its right, blacks anywhere."""
        w, rng = self.w['safe_passage'], self.rng
        while True:
            L = rng.uniform(*w['length_m'])
            amp = rng.uniform(*w['wiggle_m']) * rng.choice([-1, 1]) * np.array([rng.uniform(-0.5, 0.5), 1.0, rng.uniform(-0.4, 0.4)])
            s = np.linspace(0, L, 121)
            ref = np.c_[s, sum(a * np.sin((k + 1) * math.pi * s / L) for k, a in enumerate(amp))]
            tan = np.gradient(ref, axis=0); tan /= np.hypot(*tan.T)[:, None]
            entry = self._beacon((0.0, 0.0), Color.BLUE, role='entry')
            exit_ = self._beacon((L, 0.0), Color.BLUE, role='exit')
            spare = self._beacon((L + rng.uniform(-2.0, 2.0), rng.uniform(4.5, 7.0) * rng.choice([-1, 1])), Color.BLACK, role='spare')
            objs = [entry, exit_, spare]
            clear = lambda a, b, d: np.hypot(ref[:, 0] - a, ref[:, 1] - b).min() >= d
            fits = lambda a, b: (_spread(objs, a, b, w['spacing_m']) and _spread([entry, exit_, spare], a, b, w['end_spacing_m']))
            n = int(rng.integers(w['n_colored'][0], w['n_colored'][1] + 1))
            colors = [Color.GREEN, Color.GREEN, Color.RED, Color.RED] + [_pick(rng, [Color.GREEN, Color.RED]) for _ in range(n - 4)]
            rng.shuffle(colors)
            slots = np.linspace(2.0, L - 2.0, n + 1)
            for i, col in enumerate(colors):
                for _ in range(40):
                    k = int(np.clip(rng.uniform(slots[i], slots[i + 1]) / L * 120, 0, 120))
                    d = rng.uniform(*w['offset_m']) * (1 if col == Color.RED else -1)
                    a, b = ref[k, 0] - tan[k, 1] * d, ref[k, 1] + tan[k, 0] * d
                    if clear(a, b, w['offset_m'][0] - 0.1) and fits(a, b):
                        objs.append(self._beacon((a, b), col, role='mark'))
                        break
            for _ in range(int(rng.integers(w['n_black'][0], w['n_black'][1] + 1)) - 1):
                for _ in range(40):
                    a, b = rng.uniform(2, L - 2), rng.uniform(-7, 7)
                    if clear(a, b, w['offset_m'][0]) and fits(a, b):
                        objs.append(self._beacon((a, b), Color.BLACK, role='mark'))
                        break
            marks = [o for o in objs if o.role == 'mark' and o.color != Color.BLACK]
            if len(marks) == n and np.hypot(*(ref[np.abs(s - L + 1).argmin()] - [spare.x, spare.y])) > 3.0:
                break
        path = np.array([f(a, b) for a, b in ref])
        for o in objs:
            o.x, o.y = f(o.x, o.y); o.x0, o.y0 = o.x, o.y
        brief = {'entry_hint': self._hint(entry.x, entry.y), 'field_hint': self._hint(*f(L / 2, 0))}
        truth = {'frame': f, 'L': L, 'entry': entry, 'exit': exit_, 'spare': spare, 'ref': path, 'changed': tier == Tier.CORE,
                 'change_at': L * rng.uniform(*w['change_at']), 'n_flips': 0 if tier != Tier.DISRUPTIVE else int(rng.integers(1, 3)),
                 'changes': []}
        return Scene(TaskId.SAFE_PASSAGE, tier, objs, brief, truth, self._start(f, rng.uniform(-8, -6), rng.uniform(-4, 4), (entry.x, entry.y)))

    def _events_safe_passage(self, s: Scene, boat) -> None:
        tr = s.truth
        if tr['changed']:
            return
        far = lambda o: math.hypot(o.x - boat[0], o.y - boat[1]) > self.w['safe_passage']['change_min_range_m']
        prog, _ = tr['frame'].inv(boat[0], boat[1])
        if prog < tr['change_at'] or not (far(tr['exit']) and far(tr['spare'])):
            return
        rng = self._event_rng
        tr['changed'] = True
        old, new = tr['exit'], tr['spare']
        self.set_light(old, Color.BLACK); self.set_light(new, Color.BLUE)
        tr['exit'], tr['spare'] = new, old
        tr['changes'].append((self.t, old, Color.BLACK)); tr['changes'].append((self.t, new, Color.BLUE))
        ahead = [o for o in s.objs if o.role == 'mark' and far(o) and tr['frame'].inv(o.x, o.y)[0] > prog - 1.0]
        rng.shuffle(ahead)
        for o in ahead[:tr['n_flips']]:
            self.set_light(o, _pick(rng, [c for c in (Color.RED, Color.GREEN, Color.BLACK) if c != o.color]))
            tr['changes'].append((self.t, o, o.color))

    # -- Task 2 ----------------------------------------------------------------------------------------------------
    def _sprint(self, tier: Tier, f: Frame) -> Scene:
        w, rng = self.w['sprint'], self.rng
        A, B = w['area_m'][0] / 2, w['area_m'][1] / 2
        while True:
            # numbered floats on the edge as drawn in the primer: far left, right, near left
            posts = [(A * rng.uniform(0.7, 1), -B * rng.uniform(0.3, 0.8)), (A * rng.uniform(-0.1, 0.6), B),
                     (-A * rng.uniform(0.7, 1), -B * rng.uniform(0.6, 1))]
            objs = [self._beacon(p, Color.RED, slip=i + 1, role='post') for i, p in enumerate(posts)]
            for col in (Color.RED, Color.GREEN, Color.BLUE, Color.YELLOW, Color.BLACK, Color.UNKNOWN):    # UNKNOWN = the white ball
                for _ in range(60):
                    x, y = rng.uniform(-A, A), rng.uniform(-B, B)
                    if _spread(objs, x, y, w['spacing_m']):
                        objs.append(Obj(Kind.BUOY, x, y, r=w['ball_radius'], color=col, height=0.34, role='ball'))
                        break
            if len(objs) == 9:
                break
        i, j = rng.choice(3, 2, replace=False)
        start, end = objs[int(i)], objs[int(j)]
        for o in objs[:3]:
            self.set_light(o, Color.BLACK if tier == Tier.DISRUPTIVE else Color.GREEN if o is start else Color.RED)
        target = objs[3 + int(rng.integers(0, 4))]
        a, b = start.x, start.y
        k = 1 + rng.uniform(5, 8) / math.hypot(a, b)            # boat waits outside the field, behind the start buoy
        for o in objs:
            o.x, o.y = f(o.x, o.y); o.x0, o.y0 = o.x, o.y
        cx, cy = self._hint(f.x, f.y)
        brief = {'target_color': target.color, 'field_hint': (cx, cy), 'field_size': (2 * A, 2 * B), 'field_psi': f.psi}
        truth = {'frame': f, 'start': start, 'end': end, 'target': target, 'area': (A, B), 'started': False}
        if tier != Tier.CORE:
            self.pinger = end if tier == Tier.ADVANCED else start
        return Scene(TaskId.SPRINT, tier, objs, brief, truth, self._start(f, a * k, b * k, (start.x, start.y)))

    def _events_sprint(self, s: Scene, boat) -> None:
        """Disruptive: one pinger is active at a time; it moves from START to END once the boat is at START (assumed)."""
        if s.tier == Tier.DISRUPTIVE and self.pinger is s.truth['start'] and \
                math.hypot(boat[0] - self.pinger.x, boat[1] - self.pinger.y) < self.cfg['assume']['sprint_start_radius_m']:
            self.pinger = s.truth['end']

    # -- Task 3 ----------------------------------------------------------------------------------------------------
    def _marina(self, tier: Tier, f: Frame) -> Scene:
        """Frame f sits on the pier face at slip 2 and looks INTO the dock: a > 0 is over the pier, b is to the right."""
        w, rng = self.w['marina'], self.rng
        pitch = w['slip_width'] + w['cube']
        out = f.psi + math.pi
        objs = [Obj(Kind.DOCK, *f(w['pier_depth'] / 2, 0), rect=(w['pier_depth'], 340 * 0.0254), psi=f.psi, moored=False, seen=False, role='pier')]
        for k in (-1.5, -0.5, 0.5, 1.5):
            objs.append(Obj(Kind.DOCK, *f(-w['finger_len'] / 2, k * pitch), rect=(w['finger_len'], w['cube']), psi=f.psi, moored=False, seen=False, role='finger'))
        green = int(rng.integers(1, 4))
        fixed = dict(moored=False, solid=False, facing=out)
        panels = {}
        for n in (1, 2, 3):
            b = (n - 2) * pitch
            col = Color.GREEN if n == green else Color.RED
            objs.append(Obj(Kind.BEACON, *f(0.15, b), color=col, light=Light.STEADY, slip=n, height=0.35, role='indicator', **fixed))
            objs.append(Obj(Kind.DOCK, *f(0.55, b), slip=n, height=0.61, role='banner', **fixed))
            panels[n] = Obj(Kind.LIGHT, *f(0.45, b + w['fire_offset_m'] * rng.choice([-1, 1])), color=Color.BLACK, light=Light.OFF,
                            height=0.25, role='window', **fixed)
            objs.append(panels[n])
        fire = panels[green]
        if tier != Tier.CORE:
            self.set_light(fire, Color.RED)
        boats = []
        for col, shp in ((Color.ORANGE, Shape.TRIANGLE), (Color.BLACK, Shape.CRUCIFORM))[:w['n_distractors']]:
            if col == Color.BLACK and rng.random() < 0.35:       # tied up in one of the red slips, as drawn
                n = int(rng.choice([k for k in (1, 2, 3) if k != green]))
                v = self._vessel(f(-1.0, (n - 2) * pitch), f.psi + rng.normal(0, 0.05), shp, col)
                v.moored = False
                boats.append(v)
                continue
            while True:
                x, y = f(rng.uniform(-11, -6.5), rng.uniform(3.5, 9) * rng.choice([-1, 1]))
                if _spread(boats, x, y, 5.0):
                    boats.append(self._vessel((x, y), rng.uniform(-math.pi, math.pi), shp, col))
                    break
        for v in boats:
            v.role = 'distractor'
        kinds = [_pick(rng, [Color.RED, Color.BLUE]) for _ in range(2)]
        hull = self.cfg['assume']['flash_color_to_hull'][kinds[1].value]
        truth = {'frame': f, 'slip': green, 'fire': fire, 'fire_out_t': None, 'sequence': tuple(kinds),
                 'payload': 'water' if kinds[0] == Color.RED else 'ball', 'vessel': next(v for v in boats if v.color.value == hull)}
        brief = {'dock_hint': self._hint(f.x, f.y), 'dock_heading': f.psi + math.radians(rng.normal(0, 8))}
        return Scene(TaskId.MARINA, tier, objs + boats, brief, truth, self._start(f, rng.uniform(-16, -13), rng.uniform(-5, 5), (f.x, f.y)))

    def _events_marina(self, s: Scene, boat) -> None:
        tr = s.truth
        if tr['fire_out_t'] is None or s.tier != Tier.DISRUPTIVE:
            return
        w, k = self.w['marina'], self.t - tr['fire_out_t'] - 2.0
        on, gap, pause = w['seq_on_s'], w['seq_gap_s'], w['seq_pause_s']
        k = k % (2 * on + gap + pause) if k >= 0 else -1.0
        c = Color.BLACK if k < 0 else tr['sequence'][0] if k < on else tr['sequence'][1] if on + gap <= k < 2 * on + gap else Color.BLACK
        self.set_light(tr['fire'], c)

    def extinguish(self, s: Scene) -> None:
        """Called by the referee when enough water has hit the fire light."""
        s.truth['fire_out_t'] = self.t
        self.set_light(s.truth['fire'], Color.BLACK)

    # -- Task 4 ----------------------------------------------------------------------------------------------------
    def _delivery(self, tier: Tier, f: Frame) -> Scene:
        w, rng = self.w['delivery'], self.rng
        A, B = w['area_m'][0] / 2, w['area_m'][1] / 2
        want = [SHAPES[i] for i in rng.permutation(4)][:{Tier.CORE: 1, Tier.ADVANCED: 2, Tier.DISRUPTIVE: 3}[tier]]
        rest = [s for s in SHAPES if s not in want]
        shapes = list(SHAPES) + [rest[int(rng.integers(len(rest)))] for _ in range(w['n_vessels'] - 4)]
        objs: list = []
        for shp in shapes:
            while True:
                a, b = rng.uniform(-A, A), rng.uniform(-B, B)
                if math.hypot(a, b) > 5 and _spread(objs, *f(a, b), w['spacing_m']):
                    break
            v = self._vessel(f(a, b), rng.uniform(-math.pi, math.pi), shp, _pick(rng, [Color.ORANGE, Color.BLACK]))
            v.role = 'assigned' if shp in want else 'other'
            objs.append(v)
        objs += self._clutter(f, objs, A, B, self.w['clutter_buoys'])
        cx, cy = self._hint(f.x, f.y)
        brief = {'area_hint': (cx, cy), 'area_size': (2 * A, 2 * B), 'area_psi': f.psi}
        task = Tasking(1, 'deliver_water', float(rng.uniform(*w['task_time_s'])), shapes=tuple(want))
        return Scene(TaskId.DELIVERY, tier, objs, brief, {'shapes': want}, (f.x, f.y, rng.uniform(-math.pi, math.pi)), [task])

    # -- Task 5 (Core only: Advanced and Disruptive need a second vessel) -------------------------------------------
    def _dynamic_response(self, tier: Tier, f: Frame) -> Scene:
        w, rng = self.w['dynamic_response'], self.rng
        d = rng.uniform(*w['distance_m'])
        x, y = f(d, 0)
        start = Obj(Kind.UNKNOWN, f.x, f.y)
        objs: list = []
        for i in range(7):                                       # traffic between here and there
            while True:
                a, b = rng.uniform(4, d + 4), rng.uniform(-6, 6)
                p = f(a, b)
                if _spread(objs + [start], *p, 3.5) and math.hypot(p[0] - x, p[1] - y) > 3.0:
                    break
            objs.append(self._vessel(p, rng.uniform(-math.pi, math.pi), SHAPES[i % 4], Color.ORANGE) if i < 2 else
                        Obj(Kind.BUOY, *p, r=0.184, color=_pick(rng, [Color.RED, Color.GREEN, Color.YELLOW, Color.BLACK]), height=0.34))
        task = Tasking(1, 'rally', float(rng.uniform(*w['task_time_s'])), x=x, y=y, radius=w['radius_m'])
        brief = {'area_hint': (f.x, f.y), 'area_size': (12.0, 12.0), 'area_psi': f.psi}
        return Scene(TaskId.DYNAMIC_RESPONSE, tier, objs, brief, {'point': (x, y), 'radius': w['radius_m']},
                     (f.x, f.y, rng.uniform(-math.pi, math.pi)), [task])
