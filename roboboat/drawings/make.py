"""All RoboBoat shop drawings and laser files.   python roboboat/drawings/make.py [sheet ...]   -> roboboat/drawings/out/   (about a minute)
Numbers come from roboboat/design.yaml through params.py. Run again after every design change."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import cadquery as cq
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import params as P                                     # noqa: E402
import assembly as A                                   # noqa: E402
from drawing import Sheet, INK                         # noqa: E402
from util import dxf_polylines                         # noqa: E402

OUT = Path(__file__).resolve().parent / 'out'
L = P.L
REV = ['roboboat/design.yaml', 'roboboat/cad', 'roboboat/drawings']
N_PIECE = 3                                            # templates are cut in three to fit the laser (A8)
CUTS = [0, 593.5, 1186.5, P.LOA]
PLY_SHEET = 762.
GAUGE_X = (260, 440, 890, 1400, 1480, 1620)


def sheet(no, title, material='', qty=1, size='B', **k):
    return Sheet(title, boat='Allegheny', number=no, material=material, qty=qty, size=size, rev_paths=REV, **k)


def rect(x0, y0, x1, y1): return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
def circ(x, y, d, n=28): t = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.c_[x + d / 2 * np.cos(t), y + d / 2 * np.sin(t)]


# ---------------------------------------------------------------- outlines
def prof():
    x = np.linspace(0, L.LOA, 300)
    return np.r_[np.c_[x, L.keel(x)] * 1000, [[P.LOA, P.DZ], [0, P.DZ]]]


def plan():
    x = np.linspace(0, L.LOA, 300)
    return np.r_[np.c_[x, L.half_breadth(x)], np.c_[x, -L.half_breadth(x)][::-1]] * 1000


def pieces(kind):
    """Three template pieces: (outline, holes [(x, y, d)], ticks). Whole-template coordinates."""
    from shapely.geometry import Polygon, box
    pg = Polygon(prof() if kind == 'profile' else plan())
    out = []
    for i in range(N_PIECE):
        a, b = CUTS[i], CUTS[i + 1]
        q = np.array(pg.intersection(box(a, -500, b, 500)).exterior.coords)[:-1]
        h = []
        for j in CUTS[1:-1]:                            # screws of the splice plates, 25 and 60 mm from the joint
            for d in (-60, -25, 25, 60):
                if a < j + d < b:
                    for y in ((70, 170) if kind == 'profile' else (-42, 42)):
                        h.append((j + d, y, 3.3))
        for x in (120, 420, 720, 1060, 1320, 1540):     # nails into the foam
            if a < x < b:
                h.append((x, 150 if kind == 'profile' else 0, 3.0))
        t = []
        for x in range(100, 1701, 100):
            if a < x < b:
                hb = float(L.half_breadth(x / 1000)) * 1000
                t.append(np.array([(x, 185), (x, 200)]) if kind == 'profile' else np.array([(x, hb - 12), (x, hb)]))
        if kind == 'plan':
            t.append(np.array([(a, 0), (b, 0)]))
        out.append((q, h, t))
    return out


def hp_top_outline(i):
    x = P.XB[i] + np.linspace(-70, 70, 15)
    hb = L.half_breadth(x / 1000) * 1000
    return np.r_[np.c_[x - P.XB[i], hb], np.c_[x - P.XB[i], -hb][::-1]]


HP_HOLES = [(sx * 20, sy * 10, 8.0) for sx in (-1, 1) for sy in (-1, 1)]


def gauge(x):
    """Female gauge for the hull bottom at station x: bilge radius and bottom, open upward to 110 mm."""
    s = L.section(x / 1000, n=14) * 1000
    b, k = float(L.half_breadth(x / 1000)) * 1000, float(L.keel(x / 1000)) * 1000
    low = np.array([q for q in s if q[1] < P.DZ - 1])
    low = low[np.argsort(np.arctan2(low[:, 0], -(low[:, 1] - 150)))]
    return np.r_[[[-b - 18, 105], [-b - 18, k - 20], [b + 18, k - 20], [b + 18, 105], [b, 105]], low[::-1], [[-b, 105]]] - [0, k]


def jig():
    """Pad alignment jig, screwed to a pad through the pylon holes. Long edges run parallel to the hull centre line."""
    from printed_names import SCREW
    return rect(-230, -40, 230, 40), [(*q, 3.4) for q in SCREW] + [(-215, 0, 4), (215, 0, 4), (-13, 0, 12), (13, 0, 12)]


def laser_parts():
    """Every 3 mm birch part: name, outline, holes, ticks, text."""
    o = []
    for kind in ('profile', 'plan'):
        for c in (1, 2):
            for i, (q, h, t) in enumerate(pieces(kind)):
                o.append((f'{kind} {"AFT MID FWD".split()[i]} {c}', q, h, t))
    sp = [(sx, sy, 3.3) for sx in (-60, -25, 25, 60) for sy in (-50, 50)]
    sq = [(sx, sy, 3.3) for sx in (-60, -25, 25, 60) for sy in (-42, 42)]
    for c in range(4): o.append(('splice profile', rect(-75, -62, 75, 62), sp, []))
    for c in range(4): o.append(('splice plan', rect(-75, -50, 75, 50), sq, []))
    for i in (0, 1):
        for c in range(8): o.append((f'deck hardpoint {"AFT" if i == 0 else "FWD"}', hp_top_outline(i), HP_HOLES, []))
    for c in range(16): o.append(('bottom hardpoint', rect(-80, -31, 80, 31), [], []))
    o.append(('pad jig', *jig(), [np.array([(-230, 0), (230, 0)])]))
    for x in GAUGE_X: o.append((f'gauge x {x}', gauge(x), [], []))
    return o


def nest(parts, W=PLY_SHEET, gap=3., edge=4.):
    """Shelf packing by bounding box, tallest first, turning a part 90 degrees when that is lower. Returns sheets of placed parts."""
    it = []
    for n, q, h, t in parts:
        lo, hi = q.min(0), q.max(0)
        w = hi - lo
        rot = w[1] > w[0] and w[1] <= W - 2 * edge
        it.append((n, q, h, t, rot, (w[1], w[0]) if rot else tuple(w)))
    it.sort(key=lambda k: (-round(k[5][1]), -k[5][0]))
    sheets = []                                         # each: list of shelves [y, height, x], list of placed parts
    for n, q, h, t, rot, (w, ht) in it:
        best = None                                      # lowest waste on any open shelf, either way round
        for sh in sheets:
            for s in sh['shelves']:
                for ro, ww, hh_ in ((rot, w, ht), (not rot, ht, w)):
                    if s[1] >= hh_ and s[2] + ww <= W - edge and (best is None or s[1] - hh_ < best[0]):
                        best = (s[1] - hh_, sh, s, ro, ww)
        if best:
            _, sh, s, rot, w = best
        else:
            sh = next((k for k in sheets if k['shelves'][-1][0] + k['shelves'][-1][1] + gap + ht <= W - edge), None)
            if sh:
                s = [sh['shelves'][-1][0] + sh['shelves'][-1][1] + gap, ht, edge]; sh['shelves'].append(s)
            else:
                s = [edge, ht, edge]; sh = dict(shelves=[s], parts=[]); sheets.append(sh)
        R = (lambda p: np.c_[-p[:, 1], p[:, 0]]) if rot else (lambda p: np.array(p, float))
        a = R(np.array(q)); off = np.array([s[2], s[0]]) - a.min(0)
        hh = [(*(R(np.array([[x, y]]))[0] + off), d) for x, y, d in h]
        sh['parts'].append((n, a + off, hh, [R(np.array(k)) + off for k in t]))
        s[2] += w + gap
    return [s['parts'] for s in sheets]


# ---------------------------------------------------------------- sheets
def general():
    a = A.full(simple=True)
    c = cq.Compound.makeCompound([p['shape'] for p in a.parts if p['name'] not in ('wiring and fasteners',)])
    b = c.BoundingBox()
    s = sheet('RB-01', 'General arrangement', 'see parts', size='C')
    t = s.view(c, 'top', at=(175, 335), scale=.15, hidden=False, title='Top (bow to the right)', width=.3)
    t.dim((0, P.HS + 76, 0), (P.LOA, P.HS + 10, 0), 14, 'h').dim((P.LOA, -P.HS, 0), (P.LOA, P.HS, 0), -14, 'v', text='{} hull centres')
    t.dim((0, -376, 0), (P.XB[0], -376, 0), -8, 'h').dim((P.XB[0], -376, 0), (P.XB[1], -376, 0), -8, 'h', text='{} crossbeams')
    f = s.view(c, 'front', at=(175, 205), scale=.15, hidden=False, title='Starboard side', width=.3)
    wl = P.WL
    f.line([(-60, wl), (P.LOA + 60, wl)], .25, '#1b6ca8', dash=(8, 3))
    f.label((-60, wl), 'waterline', 2.4, '#1b6ca8', dy=1.5, ha='right', dx=16, va='bottom')
    f.dim((0, b.zmin), (0, b.zmax), 20, 'v', text='{} over all').dim((P.LOA, 0), (P.LOA, P.DZ), -10, 'v')
    f.dim((0, b.zmin), (P.TX[0], b.zmin), -8, 'h').dim((P.TX[0], b.zmin), (P.TX[1], b.zmin), -8, 'h', text='{} thrusters')
    f.dim((P.LOA, P.DZ), (P.LOA, P.ZD), -20, 'v', text='{} deck plate')
    r = s.view(c, 'right', at=(415, 205), scale=.15, hidden=False, title='Bow', width=.3)
    r.dim((-376, b.zmin), (376, b.zmin), -8, 'h', text='{} over all')
    r.dim((0, wl), (0, P.CAM[2]), -72, 'v', text='{} lens above water')
    s.view(c, 'iso', at=(445, 345), scale=.115, hidden=False, width=.25)
    a = A.full()
    rows, tot, cg = a.mass_table()
    g = {}
    for p in a.parts: g[p['group'] or 'wiring, harness'] = g.get(p['group'] or 'wiring, harness', 0) + (p['mass'] or 0)
    s.table([['Group', 'kg']] + [[k, f'{v:.1f}'] for k, v in g.items()] + [['total', f'{tot:.1f}']], at=(290, 100), widths=[45, 20], title='Calculated mass')
    s.table([['', 'mm'], ['length', f'{b.xmax - b.xmin:.0f} of 1829'], ['width', f'{b.ymax - b.ymin:.0f} of 914'], ['height', f'{b.zmax - b.zmin:.0f} of 914']], at=(390, 100), widths=[22, 40], title='Transport box 6 x 3 x 3 ft')
    s.notes(['x is measured forward from the transom, y to port, z up from the lowest point of the hull bottom.',
             'Thrusters are toed 30 degrees: forward pair toward the centre line, aft pair away from it (thrust ahead, seen from above).',
             'Deck gear is shown with every printed part fitted. The optional ball ramp (RB-14) is not shown and not counted.',
             'Masses are calculated. Weigh each group and write the result next to this table.',
             f'Calculated centre of gravity: {cg[0] * 1000:.0f} mm from the transom, {cg[2] * 1000:.0f} mm above the keel.'], at=(14, 92), width=210)
    return s.save(OUT / 'RB-01_general_arrangement')


def foam():
    s = sheet('RB-02', 'Foam cutting plan', '2 in XPS, 25 psi, 4 x 8 ft', '1 sheet + 1 spare')
    pl = [rect(0, 1 + i * 203, P.LOA, 1 + i * 203 + 200) for i in range(6)]
    v = s.outline([rect(0, 0, 2438, 1219)] + pl, at=(175, 176), scale=.11, title='Sheet 1', title_gap=6)
    for i in range(6): v.label((890, 101 + i * 203), f'plank {i + 1}   {"port" if i < 3 else "starboard"} hull', 2.6)
    v.label((2110, 610), 'offcut: hard-point\nplugs, test blocks', 2.4)
    v.dim((0, 1219), (P.LOA, 1219), 8).dim((0, 1219), (2438, 1219), 18).dim((0, 0), (0, 1219), 14).dim((P.LOA, 813), (P.LOA, 1013), -8)
    sec = [rect(-76.2 + 50.8 * k, 0, -76.2 + 50.8 * (k + 1), 200) for k in range(3)]
    w = s.outline(sec, at=(370, 200), scale=.25, title='Three planks make one hull')
    w.dim((-76.2, 200), (76.2, 200), 7).dim((76.2, 0), (76.2, 200), -7).leader((-25.4, 120), 'glue line', -22, 8)
    s.notes(['Cut lengthwise first. Six planks and five 3 mm saw cuts use 1215 of 1219 mm: set the fence to 200.0 and check it on scrap.',
             'Mark one straight edge of every plank "DECK". It is the reference for everything after this.',
             'Sand the shiny skin off both faces with 80 grit. Glue does not hold on it.',
             'Do not glue yet. Cut the side profile through three dry planks first (RB-03), then glue.',
             'If a plank is spoiled, cut another from the second sheet.'], at=(14, 84), width=205)
    return s.save(OUT / 'RB-02_foam_plan')


def templates():
    r = []
    s = sheet('RB-03', 'Hot-wire templates', '3 mm birch plywood', '2 of each', size='C')
    ys = {'profile': 350, 'plan': 235}
    for kind in ('profile', 'plan'):
        ps = pieces(kind)
        v = s.outline([q for q, _, _ in ps], at=(279, ys[kind]), scale=.25, title=f'{kind.capitalize()} template: {"side view, deck edge up" if kind == "profile" else "seen from above"}')
        for q, h, t in ps:
            for x, y, d in h: v.line(circ(x, y, d * 1.6)[list(range(28)) + [0]], .2)
            for k in t: v.line(k, .15, '#1f3f7a')
        y0, y1 = (0, 200) if kind == 'profile' else (-76, 76)
        for a, b in zip(CUTS[:-1], CUTS[1:]): v.dim((a, y1), (b, y1), 8, 'h')
        v.dim((0, y1), (P.LOA, y1), 17, 'h').dim((0, float(L.keel(0)) * 1000 if kind == 'profile' else -72), (0, y1 if kind == 'profile' else 72), 10, 'v')
        for i, n in enumerate(('AFT', 'MID', 'FWD')): v.label(((CUTS[i] + CUTS[i + 1]) / 2, 100 if kind == 'profile' else 20), n, 4)
    xs = list(range(0, 1701, 100)) + [1740, 1780]
    s.table([['x'] + xs, ['keel z'] + [f'{float(L.keel(x / 1000)) * 1000:.1f}' for x in xs], ['half width'] + [f'{float(L.half_breadth(x / 1000)) * 1000:.1f}' for x in xs]], at=(14, 172), widths=[20] + [24.5] * len(xs), size=2.1, title='Offsets, mm. Check the cut templates against these at five stations')
    s.notes(['Laser files: out/dxf/birch_sheet_*.dxf. Full-size paper copies: RB-03P and RB-03L, print at 100 %, one roll 610 mm wide.',
             'Measure the 500 mm check line on the paper before using it. Pass: 500 +/- 1 mm.',
             'Join the three pieces on a flat table against a straight edge. Splice plates go on the outside, M3 screws, two per side and row.',
             'The wire must slide without catching: sand the edge with 220 grit, rub with candle wax.',
             'Profile cut: templates on both sides of three dry planks, deck edges flush. Plan cut: one on the deck, one on the bottom with the offcut of the first cut taped back on.'],
            at=(14, 128), width=300)
    r.append(s.save(OUT / 'RB-03_templates'))
    for kind, no in (('profile', 'RB-03P'), ('plan', 'RB-03L')):       # full-size plots
        w, h = P.LOA + 120, 330.
        s = Sheet(f'{kind} template, full size', boat='Allegheny', number=no, material='paper', qty=2, size=(w, h), rev_paths=REV, scale_note='1:1')
        q = prof() if kind == 'profile' else plan()
        v = s.outline([q], at=(w / 2, h - 125), scale=1, width=.35)
        for _, hs, ts in pieces(kind):
            for x, y, d in hs: v.line(np.r_[circ(x, y, d), circ(x, y, d)[:1]], .2)
            for t in ts: v.line(t, .15, '#1f3f7a')
        for j in CUTS[1:-1]: v.line([(j, 0 if kind == 'profile' else -80), (j, 200 if kind == 'profile' else 80)], .25, '#1f3f7a', dash=(8, 3))
        for x in range(100, 1701, 100): v.label((x, 178 if kind == 'profile' else float(L.half_breadth(x / 1000)) * 1000 - 16), str(x), 3)
        s.line([(20, 22), (520, 22)], .4); [s.line([(20 + k, 18), (20 + k, 26)], .3) for k in (0, 100, 200, 300, 400, 500)]
        s.text((20, 29), 'Check line: 500 mm. Print at 100 %, no "fit to page". If it measures under 499 or over 501, do not use this print.', 3.5)
        s.save(OUT / f'{no}_{kind}_full_size', dpi=45)
        r.append(no)
    return r


def birch():
    ns = nest(laser_parts())
    for f in (OUT / 'dxf').glob('birch_sheet_*.dxf'): f.unlink()
    for i, ps in enumerate(ns):
        lay = {'CUT': [], 'ENGRAVE': []}
        for n, q, h, t in ps:
            lay['CUT'].append(('poly', q, True)); lay['CUT'] += [('circle', (x, y), d / 2) for x, y, d in h]
            lay['ENGRAVE'] += [('poly', k, False) for k in t]
            lo, hi = q.min(0), q.max(0)
            lay['ENGRAVE'].append(('text', (lo[0] * .75 + hi[0] * .25, lo[1] * .6 + hi[1] * .4), n, 7))
        dxf_polylines(OUT / f'dxf/birch_sheet_{i + 1}.dxf', lay)
    s = sheet('RB-04', 'Laser plan for 3 mm birch', '3 mm (1/8 in) birch, 762 x 762', f'{len(ns)} sheets', size='C')
    for i, ps in enumerate(ns):
        at = (78 + 133 * (i % 4), 345 - 145 * (i // 4))
        v = s.outline([rect(0, 0, PLY_SHEET, PLY_SHEET)] + [q for _, q, _, _ in ps], at=at, scale=.16, title=f'Sheet {i + 1}', width=.3)
        for n, q, h, t in ps:
            for x, y, d in h: v.line(np.r_[circ(x, y, d), circ(x, y, d)[:1]], .15)
            c = (q.min(0) + q.max(0)) / 2; w = np.ptp(q, 0)
            v.label(c, n if w[0] > 130 else n.replace(' ', '\n'), 1.5, dy=5 if 'deck' in n else 0)
    k = {}
    for n, *_ in laser_parts():
        n = n[:-2] if n[-2:] in (' 1', ' 2') else n
        k[n] = k.get(n, 0) + 1
    s.table([['Part', 'Pieces']] + [[a, b] for a, b in k.items()], at=(14, 225), widths=[42, 16], size=2.1, align=['left', 'center'], title='Pieces')
    s.notes(['The laser bed is assumed to take 762 x 762 mm. If it is smaller, each template piece still fits 600 x 210 mm.',
             'Red = cut, blue = engrave. Cut one 100 mm square first and measure it: allow for the width of the beam.',
             'Hardpoints are four layers glued with epoxy: 12 mm. Deck hardpoints: 8 mm holes take the barrels of M6 tee nuts.',
             'Birch plywood is not waterproof. Every hardpoint is sealed inside glass and epoxy.'], at=(110, 235), width=200)
    s.save(OUT / 'RB-04_birch_laser_plan')
    return len(ns)


def hardpoints():
    s = sheet('RB-05', 'Hardpoints in the hull', '12 mm birch (4 x 3 mm)', '4 + 4', size='C')
    h = L.section
    x = np.linspace(0, L.LOA, 100)
    v = s.outline([np.r_[np.c_[x, L.half_breadth(x)], np.c_[x, -L.half_breadth(x)][::-1]] * 1000], at=(200, 375), scale=.2, title='Port hull from above (starboard is the mirror image)', title_gap=24)
    for i, xb in enumerate(P.XB):
        q = hp_top_outline(i) + [xb, 0]
        v.line(np.r_[q, q[:1]], .4); [v.line(np.r_[circ(xb + a, b, d), circ(xb + a, b, d)[:1]], .2) for a, b, d in HP_HOLES]
        v.leader((xb, 50), f'deck hardpoint\n140 x {2 * float(L.half_breadth(xb / 1000)) * 1000:.0f}', 14, 16)
        v.dim((0, -76), (xb, -76), -8 - 8 * i, 'h')
    for i, xt in enumerate(P.TX):
        v.line(rect(xt - 80, -31, xt + 80, 31)[[0, 1, 2, 3, 0]], .2, '#777777', dash=(4, 2))
        v.leader((xt, 0), 'bottom hardpoint\n160 x 62', -30 if i == 0 else 22, -17 if i == 1 else 26)
    p = prof()
    w = s.outline([p], at=(200, 285), scale=.2, title='Port hull from the side', title_gap=24)
    for xb in P.XB: w.line(rect(xb - 70, 188, xb + 70, 200)[[0, 1, 2, 3, 0]], .4)
    for i, xt in enumerate(P.TX):
        k = float(L.keel(xt / 1000)) * 1000; sl = (float(L.keel(xt / 1000 + .02)) - float(L.keel(xt / 1000 - .02))) / .04
        w.line([(xt - 80, k - 80 * sl), (xt + 80, k + 80 * sl), (xt + 80, k + 80 * sl + 12), (xt - 80, k - 80 * sl + 12), (xt - 80, k - 80 * sl)], .4)
        w.dim((0, 0), (xt, 0), -9 - 8 * i, 'h')
        w.leader((xt, k + 12), f'{np.degrees(np.arctan(sl)):.1f} deg', 8, 10)
    for j, (xs, ttl) in enumerate(((P.XB[0], f'Section at x = {P.XB[0]}'), (P.TX[1], f'Section at x = {P.TX[1]}'))):
        q = h(xs / 1000, n=12) * 1000
        z = s.outline([q], at=(95 + 175 * j, 175), scale=.5, title=ttl)
        b, k = float(L.half_breadth(xs / 1000)) * 1000, float(L.keel(xs / 1000)) * 1000
        if j == 0:
            z.line(rect(-b, 188, b, 200)[[0, 1, 2, 3, 0]], .5)
            for y in (-10, 10):
                z.line(rect(y - 4, 188, y + 4, 200)[[0, 1, 2, 3, 0]], .3); z.line(rect(y - 9, 186.5, y + 9, 188)[[0, 1, 2, 3, 0]], .3)
            z.dim((-10, 200), (10, 200), 8, 'h').leader((10, 187), 'M6 tee nut,\nprongs up,\nglued', 6, -22).dim((-b, k), (b, k), -10, 'h').dim((-b, k + 45), (-b, 200), 8, 'v')
            z.leader((b - 13, k + 13), 'R45', 14, -10)
        else:
            z.line([(-31, k + 12), (31, k + 12)], .5); z.line([(-31, k + 12), (-31, k + 5.5)], .5); z.line([(31, k + 12), (31, k + 5.5)], .5)
            z.leader((20, k + 11), 'plywood let in 12 mm,\nthen sanded to the hull', 26, 14).dim((-31, k + 12), (31, k + 12), 9, 'h').dim((-b, k), (b, k), -10, 'h')
    d = s.outline([hp_top_outline(0)] + [circ(*q) for q in HP_HOLES], at=(455, 330), scale=.5, title='Deck hardpoint, aft')
    d.dim((-70, 76), (70, 76), 8, 'h').dim((-20, 10), (20, 10), 24, 'h').dim((20, -10), (20, 10), -14, 'v').leader((-20, -10), '8.0, four holes', 8, -18)
    s.notes(['Route or cut the deck pockets 12.5 mm deep, right across the hull. Glue the block in flush with the deck.',
             'Screw a waxed M6 bolt into each tee nut before gluing. It keeps resin out and marks the hole through the glass.',
             'The bottom block lies along the keel line, not level. Glue it in proud by up to 6 mm, then sand to the gauge.',
             'Hole centres: 440 and 1400 mm from the transom, on the hull centre line, within 1 mm. Hull to hull within 2 mm.',
             'Glass runs over every block and 100 mm beyond it.'], at=(365, 235), width=175)
    return s.save(OUT / 'RB-05_hardpoints')


def frame():
    s = sheet('RB-06', 'Deck frame', '6063 T-slot 20x40 and 20x20', 1, size='C')
    bars = [A.cq.Workplane('XY').box(20, P.BEAM_L, 40).translate((x, 0, P.BEAM_Z)) for x in P.XB]
    rl = P.RAIL_X[1] - P.RAIL_X[0]
    bars += [cq.Workplane('XY').box(rl, 20, 20).translate(((P.RAIL_X[0] + P.RAIL_X[1]) / 2, q * P.RAIL_Y, P.RAIL_Z)) for q in (-1, 1)]
    bars.append(cq.Workplane('XY').box(20, P.BAR_L, 20).translate((P.BAR_X, 0, P.ZD + 10)))
    c = cq.Compound.makeCompound([b.val() for b in bars])
    v = s.view(c, 'top', at=(185, 325), scale=.2, title='Top', title_gap=6)
    v.dim((P.RAIL_X[0], P.RAIL_Y, 0), (P.RAIL_X[1], P.RAIL_Y, 0), 58, 'h').dim((P.XB[0], P.BEAM_L / 2, 0), (P.XB[1], P.BEAM_L / 2, 0), 9, 'h')
    v.dim((P.RAIL_X[0], -P.RAIL_Y, 0), (P.XB[0], -P.RAIL_Y, 0), -12, 'h').dim((P.XB[0], -P.RAIL_Y, 0), (P.BAR_X, -P.RAIL_Y, 0), -12, 'h')
    v.dim((P.RAIL_X[1], -P.RAIL_Y, 0), (P.RAIL_X[1], P.RAIL_Y, 0), -10, 'v', text='{} centres').dim((P.XB[1], -P.BEAM_L / 2, 0), (P.XB[1], P.BEAM_L / 2, 0), -72, 'v')
    v.leader((P.BAR_X, 90, 0), 'cross bar, on top\nof the deck plate', 14, 8)
    w = s.view(c, 'right', at=(195, 165), scale=.4, title='Seen from the bow')
    for q in (-1, 1):
        w.line([(q * 224, 140), (q * 224, P.DZ), (q * 376, P.DZ), (q * 376, 140)], .3, '#777777')
        w.line(rect(q * P.TOW_Y - 4, P.BEAM_Z - 33.5, q * P.TOW_Y + 4, P.BEAM_Z + 33.5)[[0, 1, 2, 3, 0]], .3, '#1b6ca8')
    w.dim((-P.HS, P.DZ), (P.HS, P.DZ), -32, 'h', text='{} hull centres').line([(-P.HS, 140), (-P.HS, P.DZ)], .15).dim((0, P.BEAM_Z), (P.TOW_Y, P.BEAM_Z), 40, 'h', text='{} U-bolt')
    w.dim((370, P.DZ + 1), (370, P.DZ + 41), -10, 'v').leader((-P.TOW_Y, P.BEAM_Z - 30), 'tow U-bolt,\nboth beams', 12, -14)
    for q in (-1, 1): w.line(rect(q * P.RAIL_Y - 9, P.DZ + 21, q * P.RAIL_Y + 9, P.DZ + 41)[[0, 1, 2, 3, 0]], .35)
    w.leader((P.RAIL_Y - 5, P.DZ + 26), 'bracket under\nthe rail, note 2', -34, -16)
    s.table([['Bar', 'Length', 'Qty', 'From'], ['20 x 40 crossbeam', f'{P.BEAM_L:.0f}', 2, '2 x 2464 bar'], ['20 x 20 rail', f'{rl:.0f}', 2, '2 x 2464 bar'], ['20 x 20 cross bar', f'{P.BAR_L:.0f}', 1, 'rail offcut']], at=(400, 395), widths=[45, 22, 14, 32], title='Cut list')
    s.table([['Joint', 'Brackets', 'Bolts'], ['beam to hull (4)', 16, 'M6 x 25 down, M5 x 10 into the beam'], ['rail to beam (4)', 14, 'M5 x 10; aft 3 each, forward 4 each'], ['cross bar to plate (2)', 4, 'M5 x 10; M5 x 14 and lock nut in the plate']], at=(400, 355), widths=[42, 20, 78], title='Joints')
    s.notes(['Put the T-nuts in before the bars meet: 9 per rail for the plate, 4 for the mast feet, 4 for the case blocks, 7 for brackets. 87 in the whole boat.',
             'Rail joints: three brackets at each aft one, four at each forward one. Two stand beside the rail on top of the beam. The others hang under the rail: one on the front face of each beam, one more on the rear face of the forward beam.',
             'The joints hold by friction. Torque every bolt. Calculated factors with these brackets: tow on one leg 4.0, 30 degrees up 4.1, dock hit 2.9.',
             'Cross bar: drill 5.5 mm down through both ends at y +/-170. M5 x 30 starboard, M5 x 40 port (through the button box arm) into the rail. Drill the plate through the four brackets at y +/-60.',
             'Square: measure both diagonals between the beam ends at x 440 and x 1400. They must agree within 2 mm.',
             'M5 to 4.5 N m, M6 into tee nuts to 6 N m. Medium thread lock on every bolt.',
             '16 brackets: drill the hull leg to 6.6 mm for M6.',
             'Rubber or tape 1 mm thick between beam and painted hull.',
             'Aluminium and stainless steel corrode together in salt water. Rinse after each day.'], at=(400, 300), width=140)
    return s.save(OUT / 'RB-06_frame')


def deckplate():
    x0, x1 = P.PLATE_X
    ci, sl = A.plate_holes()
    s = sheet('RB-07', 'Deck plate', '4 mm okoume, sealed', 1, size='C')

    def slot(x, y, l, w, a):
        t = np.linspace(-90, 90, 8)
        q = np.r_[np.c_[(l - w) / 2 + w / 2 * np.cos(np.radians(t)), w / 2 * np.sin(np.radians(t))], np.c_[-(l - w) / 2 - w / 2 * np.cos(np.radians(t)), -w / 2 * np.sin(np.radians(t))]]
        r = np.radians(a); return q @ np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]]) + [x, y]
    slots = [slot(*q) for q in sl]
    o = rect(x0, -P.PLATE_W / 2, x1, P.PLATE_W / 2)
    dxf_polylines(OUT / 'dxf/deck_plate.dxf', {'CUT': [('poly', o, True)] + [('circle', (x, y), d / 2) for x, y, d in ci] + [('poly', q, True) for q in slots]})
    v = s.outline([o], at=(265, 320), scale=.3, title='From above, bow to the right')
    for q in slots: v.line(np.r_[q, q[:1]], .35)
    for x, y, d in ci: v.line(np.r_[circ(x, y, d), circ(x, y, d)[:1]], .35)
    for nm, k in (('battery_box', 'battery box'), ('case', 'computer case')):
        c, y = P.C[nm], P.Y[nm]
        v.line(rect(y[0] - c['l_mm'] / 2, -c['w_mm'] / 2, y[0] + c['l_mm'] / 2, c['w_mm'] / 2)[[0, 1, 2, 3, 0]], .2, '#777777', dash=(5, 3)); v.label((y[0], 0), k, 3.2, '#777777')
    v.label((1160, -78), 'pump', 2.6, '#777777').label((1560, -128), 'nozzle', 2.6, '#777777').label((1290, 20), 'mast above', 2.6, '#777777')
    v.dim((x0, P.PLATE_W / 2), (x1, P.PLATE_W / 2), 14, 'h').dim((x0, -180), (x0, 180), 10, 'v').dim((x1, -P.RAIL_Y), (x1, P.RAIL_Y), -12, 'v', text='{} rail slots')
    v.leader((x0, 0), f'x = {x0:.0f} from\nthe transom', -12, -30)
    P_ = sorted([(x, y, f'{d:g}') for x, y, d in ci] + [(x, y, f'slot {l:g} x {w:g}' + (' across' if a else '')) for x, y, l, w, a in sl])
    rows = [[f'{x - x0:.1f}', f'{y:.1f}', d] for x, y, d in P_]
    n = -(-len(rows) // 4)
    for k in range(4):
        s.table([['from aft edge', 'y', 'size']] + rows[k * n:(k + 1) * n], at=(14 + 82 * k, 222), widths=[26, 20, 32], size=2.1, row=4.6, title='Holes (y to port)' if k == 0 else None)
    s.notes(['Drill from the full-size DXF or this table. Hole centres within 1 mm.',
             'Pump and nozzle holes: check against the real part first.',
             'Round every edge. Two thin coats of epoxy on both faces and in every hole, then paint the top.',
             'Slots and blocks together let each case slide 20 mm each way for trim.'], at=(362, 215), width=180)
    return s.save(OUT / 'RB-07_deck_plate')


def pylon_sheet():
    import pylon as py, pylon_pad as pad
    s = sheet('RB-08', 'Thruster pylon and hull pads', 'pylon PA6-CF, pad ASA; solid', '5 + 4 pads', size='C')
    p = py.pylon(1)
    straight = py.cq.Workplane(obj=p.val()).rotate((0, 0, 0), (0, 0, 1), -P.TOE)          # turned so that the strut is square to the paper
    a = s.view(p, 'bottom', at=(80, 350), scale=1, title='Pylon A from below. B is its mirror image', title_gap=34)
    a.dim((-39, -28, 0), (39, -28, 0), 10, 'h').dim((39, 28, 0), (39, -28, 0), -12, 'v').dim((-29, 18, 0), (29, 18, 0), -20, 'h', text='{} M3').dim((-29, 18, 0), (-29, -18, 0), 18, 'v', text='{} M3')
    m4 = lambda x, y: (x * np.cos(np.radians(P.TOE)) - y * np.sin(np.radians(P.TOE)), x * np.sin(np.radians(P.TOE)) + y * np.cos(np.radians(P.TOE)), 0)
    a.line([m4(-52, 0), m4(52, 0)], .3, '#1b6ca8'); a.label(m4(-54, 0), f'thrust axis\n{P.TOE} deg', 2.6, '#1b6ca8', dx=-8, dy=3)
    a.leader(m4(py.M4_X / 2, py.M4_Y / 2), f'4 x M4, {py.M4_X:.0f} x {py.M4_Y:.0f}: measure', 44, -30)
    b = s.view(p, 'front', at=(80, 262), scale=1, title='Side', title_gap=6)
    b.dim((39, 0, P.DROP), (39, 0, P.DROP - 8), 8, 'v').leader((22, 0, P.DROP - 11), 'collar', 30, -10)
    c = s.view(straight, 'right', at=(220, 350), scale=1, title='End, cut through M4 screws', cut=('x', py.M4_X / 2))
    c.leader((py.M4_X / 2, 10, P.DROP - 2), 'M4 head sunk 4.6', 26, 6).leader((py.M4_X / 2, 0, 48.8), f'R{P.R_T + .3:.1f}', 22, -14)
    for i, e in enumerate(('aft', 'forward')):
        q = pad.pad(i, 1)
        v = s.view(q, 'top', at=(330 + 125 * i, 350), scale=.8, title=f'Pad {e}, from above')
        x, y = P.TX[i], P.HS
        v.centerline((x - 55, y, 0), (x + 55, y, 0)).centerline((x, y - 48, 0), (x, y + 48, 0))
        w = s.view(q, 'front', at=(330 + 125 * i, 270), scale=.8, title='Side')
        bb = q.val().BoundingBox(); w.dim((bb.xmax, y, 0), (bb.xmax, y, bb.zmax), -8, 'v')
    s.notes(['Pylon A: aft port and forward starboard. Pylon B: forward port and aft starboard. A spare of A; print another B if one breaks.',
             'Pads: two aft, two forward. Port and starboard are the same. Base plate and pad stand square to the hull: every M3 screw is 13 mm inside the edge of the plywood.',
             'MEASURE A THRUSTER BEFORE PRINTING. Hole spacing and the shape of its foot are assumed.',
             'PA6-CF, solid, base on the bed, hardened nozzle. Dry the filament as its label says. Calculated fatigue factor 4.9 soaked with water, 2 needed. ASA has 3.8 in this shape: good enough as a spare.',
             'Pads: epoxy with cotton flock and two no. 8 x 1-1/4 in stainless wood screws into the plywood. Before paint.',
             'Pylon to thruster: four M4 x 20 stainless, blue thread lock. Do this on the bench.',
             'Pylon to pad: four M3 x 12 NYLON screws, finger tight plus a quarter turn. They break first in a collision. Never use steel.',
             '2 mm cord through the pylon to the crossbeam, so that a thruster that breaks off is not lost.',
             'Pass: a 120 N pull along the thrust line for 1 minute, no movement.'], at=(14, 205), width=200)
    # one mount, exploded along z
    lay = A.full_mount()
    s.view(lay, 'front', at=(405, 150), scale=.5, title='One mount in place, port forward', hidden=False)
    return s.save(OUT / 'RB-08_pylon')


def jig_sheet():
    s = sheet('RB-09', 'Pad alignment jig', '3 mm birch plywood', 1)
    o, h = jig()
    v = s.outline([o] + [circ(*q) for q in h], at=(215, 205), scale=.75, title='Jig, bow to the right. The same for all four pads', title_gap=26)
    v.centerline((-230, 0), (230, 0))
    v.dim((-230, 40), (230, 40), 8).dim((230, -40), (230, 40), -9).dim((-215, 0), (215, 0), -52, 'h', text='{} sighting holes')
    s.table([['Hole', 'x', 'y'], *[[f'M3 {i + 1}', f'{x:.1f}', f'{y:.1f}'] for i, (x, y, d) in enumerate(h[:4])]], at=(320, 115), widths=[22, 24, 24], title='Pylon holes')
    s.notes(['Hull upside down. Snap a centre line from the middle of the transom to the bow. Mark x = 260 and x = 1480 on it.',
             'Screw the jig under the pad with four M3 screws. Put glue on the pad and set it down on the mark.',
             'The two 12 mm holes are for drill and screwdriver: the wood screws go in with the jig in place.',
             'Turn the pad until both sighting holes lie over the centre line. 1 mm off at one hole is 0.27 degrees.',
             'The toe angle of 30 degrees is printed into the pylon. The pad only has to stand square.',
             'Pass: both holes within 2 mm of the line (0.5 degrees), pad centre within 2 mm of its mark, jig level across within 1 degree.',
             'Check at the end, looking from above with the boat upright: the forward thrusters point ahead and inward, the aft ones ahead and outward.'], at=(14, 118), width=285)
    return s.save(OUT / 'RB-09_pad_jig')


def cases():
    import yaml, cable_port as cp
    pk = yaml.safe_load((P.ROOT / 'roboboat/electrical/packaging.yaml').read_text())['boxes']
    for no, k, nm, up in (('RB-10', 'battery_box', 'Battery box layout', 'BOW'), ('RB-11', 'case', 'Computer case layout', 'PORT')):
        b = pk[k]; li, wi, hi = b['inside']
        s = sheet(no, nm, 'Apache 2800 case, white' if k == 'battery_box' else 'Apache 3800 case, white', 1)
        fl = lambda q: np.c_[q[:, 0], wi - q[:, 1]]
        v = s.outline([rect(0, 0, li, wi)], at=(135, 184), scale=.5, title='From above, lid off', title_gap=5)
        no_ = 0; rows = [['No', 'Part', 'x', 'y', 'size l x w x h', 'kg']]
        for n, i in b['items'].items():
            x, y, l, w, h = i['at']
            v.line(fl(rect(x, y, x + l, y + w))[[0, 1, 2, 3, 0]], .35, INK, dash=(4, 2) if i.get('est') else None)
            if not i['text']:
                i['text'] = 'divider, 3 mm'
            no_ += 1; v.label((x + l / 2, wi - y - w / 2), str(no_), 3.2 if min(l, w) > 9 else 2.2)
            rows.append([no_, i['text'].replace('\n', ' '), x, y, f'{l} x {w} x {h}', i['kg']])
        v.dim((0, wi), (li, wi), 8, 'h').dim((0, 0), (0, wi), 8, 'v')
        s.text((135, 184 + wi * .25 + 14), f'{up} side', 3.2, '#1b6ca8', ha='center', bold=True)
        s.table(rows, at=(262, 262), widths=[10, 52, 14, 14, 42, 14], size=2.1, title='Positions from the top left inside corner. Dashed: size assumed, measure')
        r2 = {'battery_box': [('power', 'starboard end wall'), ('battery_signal', 'port end wall')], 'case': [('computer', 'bow end wall')]}[k]
        y = 74
        for j, (q, wall) in enumerate(r2):
            sh, cut = cp.port(cp.LAYOUT[q], q == 'computer')
            w = s.view(sh, 'top', at=(80 + 125 * j, y), scale=.75, title=f'Port {q.replace("_", " ")}: {wall}', hidden=False, title_gap=5)
            s.text((80 + 125 * j, y + 20), f'cut-out {cut[0] + 1:.0f} x {cut[1] + 1:.0f}, R3, centre 75 above the plate', 2.2, ha='center')
        s.notes((['Batteries sit at the bow side, next to the latches. The lid opens aft.', 'Negative leads go to the bus bar NB behind the kill board on no. 8 rings, contactor output parts to the M6 stud DS. At most three lugs on a stud.', 'One cell alarm on the balance plug of each pack, on top of the pack.',
                  'Everything is screwed to a 6 mm plywood floor held by hook-and-loop, so nothing is drilled through the bottom.'] if k == 'battery_box' else
                 ['The lid opens to starboard.', 'Autopilot arrow points to the bow. Mount it on 3 mm foam tape, away from the fan.',
                  'The camera cable leaves through the slot in the port, closed by the split plug.']) + ['Wire list: roboboat/electrical/out/harness.csv.'], at=(262, 96 if k == 'case' else 118), width=155, size=2.3)
        s.save(OUT / f'{no}_{k}')
    return 2


def mast_sheet():
    import mast_parts as m, camera_housing as cam
    import post_mounts as post
    a = A.full(simple=True)
    pick = lambda pre: cq.Compound.makeCompound([p['shape'] for p in a.parts if p['name'].startswith(pre)])
    c = pick(('camera', 'mast'))
    s = sheet('RB-12', 'Camera mast and posts', '16 x 1.6 aluminium tube, ASA', 1, size='C')
    f = s.view(c, 'front', at=(105, 300), scale=.4, title_gap=22, title='Mast from starboard', hidden=False)
    x0, x1 = m.FOOT['side'][0], P.BRACE_X
    f.dim((x0, P.ZD), (x1, P.ZD), -14, 'h').dim((x0, P.ZD), (P.CAM[0], P.CAM[2]), 32, 'v', text='{} plate to lens')
    r = s.view(c, 'right', at=(245, 300), scale=.4, title_gap=22, title='From the bow', hidden=False)
    r.dim((-P.RAIL_Y, P.ZD), (P.RAIL_Y, P.ZD), -14, 'h')
    q = pick(('cross bar', 'post', 'GNSS', 'light', 'stop button', 'kill link'))
    v = s.view(q, 'right', at=(445, 290), scale=.4, title_gap=22, title='Cross bar and posts from the bow', hidden=False)
    top = post.TIE_Z + 172
    v.dim((0, P.ZD), (0, P.GNSS_Z), 82, 'v', text='{} to GNSS').dim((0, P.ZD), (P.LIGHT[1], P.ZD), -14, 'h').leader((P.LIGHT[1] + 34, top), f'antenna tip\nz = {top:.0f}, limit 799', 10, 14)
    ln = {k: m.tube(k, 1)[1] for k in m.TOP}
    s.table([['Tube 16 mm', 'Cut length', 'Qty'], ['mast side leg', f'{ln["side"]:.0f}', 2], ['mast forward leg', f'{ln["brace"]:.0f}', 2], ['GNSS post', f'{P.GNSS_Z - 1 - post.ZB - 4:.0f}', 1], ['light post', f'{post.LIGHT_Z - 1 - post.ZB - 4:.0f}', 1]], at=(330, 150), widths=[45, 28, 16], title='Cut list')
    s.notes(['Dry fit all four legs in head and feet on the bolted-down frame. Only then glue with epoxy and flock, and pin with M4.',
             'Lens axis: 5 degrees nose down, from the printed wedge. Check with a phone level: 5 +/- 1 degrees.',
             'Pass: push the head sideways and fore and aft with 10 N (1 kg). It moves less than 1 mm.',
             'Calculated first vibration mode: 131 to 182 Hz with four legs, 11 to 27 Hz with two (checks.py). Thruster shafts reach 65 Hz.',
             'Forward legs pass outside the pump and under the camera view. Aft legs would block the lid of the computer case.',
             'Compass: at least 300 mm from battery and thruster leads. Arrow forward. No steel screws in its housing.'], at=(14, 150), width=290)
    return s.save(OUT / 'RB-12_mast')


def ramp_sheet():
    import ball_ramp as br
    s = sheet('RB-14', 'OPTIONAL: ball ramp', 'ASA; gate PETG; 16 mm tube', 1, size='C')
    ts = [q['shape'] for q in br.parts() if 'trough' in q['name']]
    sup = [br.support(x) for x in br.SUP]
    allp = cq.Compound.makeCompound(ts + [A.val(k) for q in sup for k in q[:3]] + [A.val(br.rocker_at())])
    v = s.view(allp, 'front', at=(195, 325), scale=.4, hidden=False, title='From starboard, bow to the right', title_gap=30)
    b = br.balls(); lip = br.LIP
    for x, z in b: v.line(np.r_[circ(x, z, br.BALL), circ(x, z, br.BALL)[:1]], .25, '#1b6ca8')
    v.line(br.PTS, .2, '#1b6ca8', dash=(6, 2))
    v.dim((lip[0], lip[2]), (b[0][0], b[0][1]), -14, 'v', text='{} drop').dim((lip[0], P.ZD), (lip[0], lip[2]), -14, 'v', text='{} over plate')
    v.dim((br.SUP[0], P.ZD), (lip[0], P.ZD), -12, 'h').dim((b[0][0], P.ZD), (lip[0], P.ZD), -20, 'h', text='{} gate to lip')
    for j, (turn, ttl) in enumerate(((0, 'HOLD'), (br.SWING, f'RELEASE, {br.SWING:.0f} degrees'))):
        m = np.radians(turn); R = np.array([[np.cos(m), -np.sin(m)], [np.sin(m), np.cos(m)]])
        f = [q @ R.T + br.PIV for q in br.fingers()]
        hub = circ(*br.PIV, 20)
        ball = [circ(-br.BALL * i - (0 if turn == 0 else 6 if i else -45), 0, br.BALL) for i in range(3)]
        w = s.outline([hub, *f, *ball, np.array([(-160, -31), (75, -31), (75, -28.5), (-160, -28.5)])], at=(95 + 170 * j, 165), scale=.6, title=f'Gate: {ttl}', width=.35)
        w.leader((br.PIV[0], br.PIV[1]), 'servo shaft', -16, 9)
    s.view(ts[1], 'left', at=(420, 180), scale=.8, title='Trough section, aft end', hidden=False)
    e, e2 = br.reach(), br.reach(.2)
    s.table([['Estimate', 'no losses', '20 % of speed lost'], ['speed at the lip, m/s', e['speed_m_s'], e2['speed_m_s']], ['height of the ball at the lip above water, m', e['release_height_m'], e2['release_height_m']],
             ['lands ahead of the bow, m', e['ahead_of_bow_m'], e2['ahead_of_bow_m']]], at=(395, 400), widths=[80, 24, 38], align=['left', 'center', 'center'], title='Reach. To be tested, T-39')
    s.table([['Post, 16 mm tube', 'Length'], ['aft', f'{sup[0][3]:.0f}'], ['forward', f'{sup[1][3]:.0f}']], at=(395, 355), widths=[45, 25], title='Cut list')
    h = A.ramp_holes()
    s.notes(['OPTIONAL. Not part of the boat. Do not build it first: no planned task needs it.',
             'Four extra 5.5 mm holes in the deck plate, on the port rail (y ' + f'{P.RAIL_Y:.0f}), at x ' + ', '.join(f'{x:.0f}' for x, _ in h) + ' from the transom. They are not in RB-07.',
             'Gravity only. No spring and no stored energy.', 'One finger always blocks: the front one lets go only after the rear one is down.',
             'Four trough pieces, two M4 at each joint. Sand the inside and the joints smooth: a step stops a slow ball.',
             'Lip level across and level fore and aft within 1 degree, with the boat floating.',
             'Every part stays below the camera picture (assembly.py checks it).'], at=(14, 96), width=300)
    return s.save(OUT / 'RB-14_optional_ball_ramp')


def cradle():
    s = sheet('RB-13', 'Cradle for bench, cart and scales', '2 x 4 and 2 x 6 timber, foam', 2)
    q = L.section(P.CRADLE_X[0] / 1000, n=12) * 1000
    H0 = 170.
    v = None
    base = rect(-430, 0, 430, 38)
    ups = []
    for c in (-1, 1):
        for t in (-1, 1):
            ups.append(rect(c * P.HS + t * 98 - 19, 38, c * P.HS + t * 98 + 19, H0 + 40))
        ups.append(rect(c * P.HS - 79, H0 - 58 - 20, c * P.HS + 79, H0 - 20))
        ups.append(rect(c * P.HS - 76, H0 - 20, c * P.HS + 76, H0))
    v = s.outline([base] + ups, at=(180, 178), scale=.25, title='One of two frames, seen from the bow')
    for c in (-1, 1): v.line(np.r_[q, q[:1]] + [c * P.HS, H0], .3, '#1b6ca8')
    v.dim((-430, 0), (430, 0), -8).dim((-P.HS, H0 + 200), (P.HS, H0 + 200), 8, 'h', text='{} hull centres').dim((430, 0), (430, H0), -10, 'v').leader((P.HS + 40, H0 - 8), '20 mm foam and carpet', 30, 26)
    w = s.outline([prof() + [0, H0]] + [rect(x - 45, 0, x + 45, H0) for x in P.CRADLE_X], at=(330, 100), scale=.1, title='Where they stand')
    for x in P.TX: w.line(np.r_[circ(x, H0 - P.DROP, 97), circ(x, H0 - P.DROP, 97)[:1]], .3)
    w.dim((0, 0), (P.CRADLE_X[0], 0), -7, 'h').dim((P.CRADLE_X[0], 0), (P.CRADLE_X[1], 0), -7, 'h')
    s.notes([f'Thrusters hang {P.DROP + P.R_T:.0f} mm below the keel. The bunk is {H0:.0f} mm high, so they clear the floor by {H0 - P.DROP - P.R_T:.0f} mm.',
             'Build it before the pylons go on. From then on the boat never stands on anything else.',
             'Join the two frames with two lengths of 2 x 4, 480 mm between centres. Strap it to the cart.',
             'Cart and cradle together must stay under 914 mm (36 in) wide and must sink. Check both.',
             'Weigh boat and cradle, then the cradle alone.', 'Water needed to float off: bed of the cart + 170 mm + 70 mm draft, about 0.50 to 0.55 m. Measure the bed first. Test that the loaded cart sinks.'], at=(14, 112), width=230)
    return s.save(OUT / 'RB-13_cradle')


SHEETS = dict(general=general, foam=foam, templates=templates, birch=birch, hardpoints=hardpoints, frame=frame, deckplate=deckplate, pylon=pylon_sheet, jig=jig_sheet, cases=cases, mast=mast_sheet, cradle=cradle, ramp=ramp_sheet)


def run(k):
    try:
        return k, SHEETS[k](), None
    except Exception:
        import traceback
        return k, None, traceback.format_exc()


if __name__ == '__main__':
    todo = sys.argv[1:] or list(SHEETS)
    OUT.mkdir(exist_ok=True); (OUT / 'dxf').mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        bad = 0
        for k, r, e in ex.map(run, todo):
            print(k, 'ok' if not e else e, r if isinstance(r, int) else '')
            bad += bool(e)
    sys.exit(bad)
