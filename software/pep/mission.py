#!/usr/bin/env python3
"""PEP race course: two mark coordinates in, ArduPilot waypoint file and geofence out.

The boat runs a racetrack around the line joining the marks. The straights are offset from that line by R, so the marks
are always passed on the same side at distance R.

        <----------------- lane, offset R ----------------
      (  A                                              B  )      A, B = marks
        ----------------- lane, offset R ---------------->

Only the ends of the straights are waypoints. pep_race.lua (GUIDED, fast) joins them with half circles; ArduRover's own AUTO
(safe) cuts the two square corners, so for AUTO the corners are placed `overrun` metres beyond the mark to keep clearance.

    python -m pep.mission --a 36.8585,-76.3480 --b 36.8615,-76.3455 --profile fast
    python -m pep.mission --profile qualify --a 36.8585,-76.3480 --bearing 45
"""
from __future__ import annotations
import argparse, math
from dataclasses import dataclass, field
from pathlib import Path
import yaml

NAV_WAYPOINT, FENCE_INCLUSION = 16, 5001
CFG = Path(__file__).resolve().parents[1] / 'config' / 'pep.yaml'
REARTH = 111319.49                       # m per degree, same constant ArduPilot's Location uses


def ne(origin, p):
    return (p[0] - origin[0]) * REARTH, (p[1] - origin[1]) * REARTH * math.cos(math.radians(origin[0]))


def ll(origin, n, e):
    return origin[0] + n / REARTH, origin[1] + e / (REARTH * math.cos(math.radians(origin[0])))


@dataclass
class Course:
    """a, b: marks (lat, lon). turn 'left' leaves the marks to port. radius: turn radius and half the lane spacing [m]."""
    a: tuple; b: tuple
    laps: float = 4                      # one lap = A to B and back
    turn: str = 'left'
    radius: float = 12.0
    overrun: float = 0.0                 # m past the mark before turning
    runout: float = 60.0                 # m past the finish line before throttle comes off
    runup: float = 10.0                  # m behind the start line where the boat floats before launch
    fence_margin: float = 25.0
    legs: int = 0                        # overrides laps when > 0
    half: float = field(init=False)

    def __post_init__(self):
        n, e = ne(self.a, self.b)
        self.length, self.brg = math.hypot(n, e), math.atan2(e, n)
        self.sgn = -1 if self.turn == 'left' else 1       # +1 turns to starboard
        self.n_legs = self.legs or int(round(2 * self.laps))
        self.half = self.length / 2

    def ne(self, s, off):
        """Course frame to local North/East of mark A: s along A->B, off to starboard of A->B."""
        c, d = math.cos(self.brg), math.sin(self.brg)
        return s * c - off * d, s * d + off * c

    def at(self, s, off): return ll(self.a, *self.ne(s, off))

    def path(self):
        """[(s, off, kind)], kind in start, turn, exit, finish. The finish point is `runout` past the line so the boat crosses at speed."""
        R, L, k = self.radius, self.length, self.sgn
        pts = [(0.0, -k * R, 'start')]
        for leg in range(self.n_legs):
            out = leg % 2 == 0
            d, side = (1, -k * R) if out else (-1, k * R)
            end = L if out else 0.0
            if leg == self.n_legs - 1: return pts + [(end + d * self.runout, side, 'finish')]
            pts += [(end + d * self.overrun, side, 'turn'), (end + d * self.overrun, -side, 'exit')]

    def items(self):
        """Mission items. Item 0 is home (ArduPilot replaces it); item 1 is on the start line, `runup` ahead of the boat."""
        P = [self.at(s, o) for s, o, _ in self.path()]
        return [dict(command=NAV_WAYPOINT, lat=p[0], lon=p[1]) for p in [P[0]] + P]

    def fence(self):
        """Inclusion polygon: lanes plus margin on every side, plus the run-up and run-out."""
        m, R = self.fence_margin, self.radius
        lo, hi = -max(self.runup, self.runout, self.overrun + R) - m, self.length + max(self.runout, self.overrun + R) + m
        w = R + m
        c = [self.at(*q) for q in ((lo, -w), (hi, -w), (hi, w), (lo, w))]
        return [dict(command=FENCE_INCLUSION, p1=len(c), lat=p[0], lon=p[1], frame=5) for p in c]

    def start_pose(self):
        """Where to float before launch: behind the start line, in lane, pointing at mark B. (lat, lon, heading deg)."""
        return (*self.at(-self.runup, self.path()[0][1]), math.degrees(self.brg) % 360)

    def distance(self):
        """Length sailed from start line to finish line with half-circle turns."""
        return self.n_legs * self.length + (self.n_legs - 1) * (math.pi * self.radius + 2 * self.overrun)


def qualifying(a, bearing_deg, length=50.0, **kw):
    """100 m qualifying run: 50 m out, around the buoy, 50 m back. The buoy is mark B; `a` is the start/finish point."""
    b = math.radians(bearing_deg)
    return Course(a, ll(a, length * math.cos(b), length * math.sin(b)), laps=1, **kw)


def write_waypoints(items, path):
    """QGC WPL 110, which Mission Planner, QGroundControl and MAVProxy all read."""
    rows = ['QGC WPL 110']
    for i, q in enumerate(items):
        rows.append('\t'.join(map(str, (i, int(i == 0), q.get('frame', 3) if i else 0, q['command'], *(q.get(f'p{j}', 0) for j in (1, 2, 3, 4)),
                                        f"{q.get('lat', 0):.8f}", f"{q.get('lon', 0):.8f}", 0, 1))))
    Path(path).write_text('\n'.join(rows) + '\n')


def from_config(name='fast', cfg=None, **kw):
    """name: fast, safe or qualify; each is a section of config/pep.yaml layered over `course`."""
    c = cfg or yaml.safe_load(CFG.read_text())
    k = {**c['course'], **c[name], **kw}
    keys = ('laps', 'turn', 'radius', 'overrun', 'runout', 'runup', 'fence_margin')
    o = {n: k[n] for n in keys if n in k}
    if name == 'qualify':
        o.pop('laps')
        return qualifying(tuple(k['mark_a']), k['bearing_deg'], k['length_m'], **o)
    return Course(tuple(k['mark_a']), tuple(k['mark_b']), **o)


if __name__ == '__main__':
    pair = lambda s: tuple(float(v) for v in s.split(','))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--a', type=pair, help='mark A lat,lon (default: config/pep.yaml)')
    ap.add_argument('--b', type=pair); ap.add_argument('--bearing', type=float)
    ap.add_argument('--laps', type=float); ap.add_argument('--turn', choices=('left', 'right')); ap.add_argument('--radius', type=float)
    ap.add_argument('--profile', choices=('fast', 'safe', 'qualify'), default='safe'); ap.add_argument('--out')
    a = ap.parse_args()
    cfg = yaml.safe_load(CFG.read_text())
    if a.bearing is not None: cfg['qualify']['bearing_deg'] = a.bearing
    kw = {k: v for k, v in dict(mark_a=a.a, mark_b=a.b, laps=a.laps, turn=a.turn, radius=a.radius).items() if v is not None}
    c, out = from_config(a.profile, cfg, **kw), a.out or a.profile
    write_waypoints(c.items(), out + '.waypoints'); write_waypoints([dict(command=16, lat=c.a[0], lon=c.a[1])] + c.fence(), out + '.fence')
    la, lo, h = c.start_pose()
    print(f'{c.n_legs} legs of {c.length:.1f} m, path {c.distance():.0f} m, start {la:.7f},{lo:.7f} heading {h:.0f} deg')
    if a.profile != 'qualify' and abs(c.length - 402.3) > 20: print(f'WARNING: marks are {c.length:.0f} m apart, the rules say 402 m (1/4 mile)')
