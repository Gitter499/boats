"""Parts as they have to be made. Starts from pep/cad/build.py and applies the fixes listed in pep/docs/design-issues.md where the CAD part cannot be made or fitted.
Used by make.py (drawings) and pep/docs/render.py (pictures). Every constant that is not in design.yaml sits in FIX, with the issue it answers."""
import sys
from pathlib import Path
import numpy as np
import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'shared/cad'), str(ROOT / 'engineering'), str(ROOT / 'pep/cad')]
import build as B                                     # noqa: E402
import lines as L                                     # noqa: E402
from util import foil                                 # noqa: E402

D, C, Y = B.D, B.C, B.Y
ST = D['structure']
PLY = ST['ply_mm']
DEPTH = L.DEPTH * 1000
TANB = float(np.tan(L.BETA))
ANG = D['propulsion']['shaft_angle_deg']
_t = np.radians(ANG)
P0 = np.array(Y['propeller'], float)
DIR = np.array([np.cos(_t), 0, np.sin(_t)])
SM = (Y['motor'][0] - P0[0]) / np.cos(_t)             # motor middle on the shaft line
MOT_AFT = SM - C['motor']['len_mm'] / 2
PR, RD = D['propulsion']['prop'], D['propulsion']['rudder']
HUB_AFT, HUB_FWD = -PR['hub_l_mm'] * .62, PR['hub_l_mm'] * .38

# The shaft line that is on the parts list (bom/sources/shaftline.yaml, 3/8 in). design.yaml still says 10 mm (issue A1).
IN = 25.4
BUY = dict(shaft=3 / 8 * IN, tube_od=5 / 8 * IN, tube_id=IN / 2, barrel_od=IN, barrel_len=44.0, bush=(3 / 8 * IN, IN / 2, 3 / 4 * IN), bearing=(3 / 8 * IN, 7 / 8 * IN, 9 / 32 * IN), collar=(3 / 8 * IN, 3 / 4 * IN),
           seal=(9.5, 20, 7), coupling=(30.0, 35.0), blank=(5.25 * IN, 39.7), servo_nm=45 * .0981)
SD = BUY['shaft']

FIX = dict(
    tube_len=150, seal_od=26, seal_len=22,                                    # A9
    block_s=664, collar=BUY['collar'], web_t=12,                                    # A2, A3
    coupling_od=BUY['coupling'][0], coupling_len=BUY['coupling'][1], hub_len=11.0,      # A6: hub length is a guess, measure it
    plate_hole=36, plate_half=56,                                             # A14, B16
    bed_top=60,                                                               # B4
    pin_d=3.0, slot_w=3.1, slot_l=20, slot_depth=4.0,                         # A7
    strut_web_x=(24, 36), tang=48,                                            # A4
    stock_above=205, boss_d=18, boss_h=30,                                    # A10, A12
    brk_z=(30, 130), brk_bolts=((15, 37), (15, 123)), lug_t=10, lug_z=(45, 105),   # A11, A13
    )
F = FIX
BLOCK_L = 22
WEB_S = F['block_s'] + BLOCK_L                        # thrust web lies against the front of the block
COUP_FWD = MOT_AFT                                    # front hub ends at the motor face
COUP_AFT = COUP_FWD - F['coupling_len']
SHAFT_AFT, SHAFT_FWD = -34.0, COUP_AFT + F['hub_len']
PIN_S = HUB_FWD - F['slot_depth'] + F['pin_d'] / 2    # pin lies on the bottom of the slot
PLATE_S = MOT_AFT - 6                                 # front of the plate against the motor


def along(s): return P0 + DIR * s
def loc(s): return cq.Location(cq.Vector(*along(s)), cq.Vector(0, 1, 0), -ANG)      # part axis +x -> shaft line


def cyl(d, l, s=0, bore=0):
    w = cq.Workplane('YZ', origin=(s, 0, 0)).circle(d / 2)
    return (w.circle(bore / 2) if bore else w).extrude(l)


# ---- drive line, all in shaft axes: x = s, distance forward from the propeller centre
def foil_wire(plane, chord, thick, le, sign=-1):
    """Smooth foil outline on a workplane: nose at `le` along the first axis, tail in direction `sign`."""
    q = foil(chord, thick)
    n = (len(q) + 1) // 2
    up, lo = q[:n], np.r_[q[n:][::-1][:0], q[n:]]
    f = lambda a: [(le + sign * x, y) for x, y in a]
    return plane.moveTo(*f(up[:1])[0]).spline(f(up[1:]), includeCurrent=True).lineTo(*f(lo[:1])[0]).spline(f(np.r_[lo[1:], up[:1]]), includeCurrent=True).close()


def shaft():
    d = SD
    w = cyl(d, SHAFT_FWD - SHAFT_AFT, SHAFT_AFT).faces('<X or >X').chamfer(.8)
    w = w.cut(cq.Workplane('XY', origin=(PIN_S, 0, -10)).circle(F['pin_d'] / 2 + .05).extrude(20))
    w = w.cut(cq.Workplane('XY', origin=(SHAFT_AFT + 5, 0, -10)).circle(1.1).extrude(20))
    return w.cut(cq.Workplane('XY').box(12, 20, 3).translate((SHAFT_FWD - 10, 0, d / 2 - .5 + 1.5)))


def right_handed(p):
    """True if the propeller turns clockwise seen from aft to push forward: the front edge leads towards starboard at the top."""
    ring = cyl(90, 60, -30, 84).intersect(p).solids().vals()[0]
    v = np.array([q.toTuple() for q in ring.tessellate(.2, .3)[0]])
    f, a = v[v[:, 0].argmax()], v[v[:, 0].argmin()]
    return bool(a[1] * f[2] - a[2] * f[1] > 0)          # aft edge to front edge turns from +z (up) towards -y (starboard)


def propeller():
    from propeller import propeller as pp
    for hand in (1, -1):                              # pick by shape, not by the flag: hand=1 has come out left-handed (issue A17)
        p = pp(d=PR['d_mm'], pitch_ratio=PR['p_d'], ear=PR['ear'], z=PR['z'], bore=SD + .01, hub_d=PR['hub_d_mm'], hub_l=PR['hub_l_mm'],
               camber=PR['camber'], t_scale=PR['t_scale'], pitch_root=PR['pitch_root'], pitch_tip=PR['pitch_tip'], hand=hand)
        if right_handed(p): break
    else:
        raise ValueError('no right-handed propeller found')
    slot = cq.Workplane('YZ', origin=(HUB_FWD - F['slot_depth'], 0, 0)).slot2D(F['slot_l'], F['slot_w'], 90).extrude(F['slot_depth'] + 1)
    return p.cut(slot)


def cone():
    hr = PR['hub_d_mm'] / 2
    w = cq.Workplane('XY').polyline([(0, 0), (0, hr), (-10, hr - 1.5), (-24, hr * .45), (-28, 0)]).close().revolve(360, (0, 0, 0), (1, 0, 0))
    w = w.cut(cyl(8.6, 16, -16))
    w = w.cut(cq.Workplane('XY', origin=(SHAFT_AFT + 5 - HUB_AFT, 0, -20)).circle(1.1).extrude(40))
    return w.translate((HUB_AFT, 0, 0))


def tube():
    c = C['shaft']
    return cyl(BUY['tube_od'], F['tube_len'], c['tube_start_mm'], BUY['tube_id'])


TUBE_END = C['shaft']['tube_start_mm'] + F['tube_len']


def seal_housing():
    s0 = TUBE_END - 10
    return (cyl(F['seal_od'], F['seal_len'], s0).cut(cyl(BUY['tube_od'] + .1, 10, s0)).cut(cyl(12, 30, s0)).cut(cyl(20, 7.5, s0 + F['seal_len'] - 7.5)))


def thrust_block():
    w = cq.Workplane('YZ', origin=(F['block_s'], 0, 0)).rect(44, 36).extrude(BLOCK_L).cut(cyl(BUY['bearing'][1], 2 * BUY['bearing'][2], F['block_s'])).cut(cyl(20, 40, F['block_s']))
    return w.faces('<X').workplane(origin=(0, 0, 0)).rect(34, 26, forConstruction=True).vertices().hole(5.3)


def collar(s): return cyl(F['collar'][1], F['collar'][0], s, SD)


def coupling():
    g = F['hub_len']
    return cyl(F['coupling_od'], g, COUP_AFT, SD).union(cyl(28, F['coupling_len'] - 2 * g, COUP_AFT + g, 12)).union(cyl(F['coupling_od'], g, COUP_FWD - g, 12))


def motor(): return cyl(C['motor']['dia_mm'], C['motor']['len_mm'], MOT_AFT).union(cyl(12, 24, MOT_AFT - 24))


COOL_R = 36.0


def motor_plate(s=PLATE_S, bolts=True):
    h, r = F['plate_half'], C['motor']['dia_mm'] / 2
    top = r + 2
    edge = lambda y: -6 - (r - 4 - 6) * (r + 40 - y) / (r + 40 - (r - 14))   # the CAD's lower chamfer, cut off at the narrower side
    w = cq.Workplane('YZ', origin=(s, 0, 0)).polyline([(-h, top), (h, top), (h, edge(h)), (r - 14, -r + 4), (14 - r, -r + 4), (-h, edge(h))]).close().extrude(6)
    w = w.cut(cyl(F['plate_hole'], 30, s - 10))
    if bolts:
        w = w.cut(cq.Workplane('YZ', origin=(s, 0, 0)).pushPoints([(y, z) for y in (-48, 48) for z in (4, 30)]).circle(2.5).extrude(6))
        w = w.cut(cq.Workplane('YZ', origin=(s, 0, 0)).polarArray(25, 45, 360, 4).circle(3.2).extrude(6))
        w = w.cut(_loop(s))
    return w


def _loop(s):
    """270 degree ring of 5 mm tube round the coupling hole, open at the bottom."""
    y0 = COOL_R * np.sin(np.pi / 4)
    path = cq.Workplane('YZ', origin=(s, 0, 0)).moveTo(-y0, -y0).threePointArc((0, COOL_R), (y0, -y0))
    return cq.Workplane(cq.Plane((s, -y0, -y0), (1, 0, 0), (0, -1, 1))).circle(2.5).sweep(path)


def cooling_tube(s=PLATE_S):
    tor = _loop(s)
    y0 = COOL_R * np.sin(np.pi / 4)
    for y in (-y0, y0):
        tor = tor.union(cyl(5, 22, s - 20).translate((0, y, -y0)))
    return tor


# ---- strut, boat axes
def strut_geom():
    ss = C['strut']
    c = np.radians(ss['cant_deg'])
    b = along(ss['from_prop_mm'])
    yf = -b[2] * np.tan(c) / (1 - TANB * np.tan(c))
    return dict(b=b, c=c, yf=yf, zf=yf * TANB, leg=np.hypot(yf, yf * TANB - b[2]), u=np.array([0, np.sin(c), np.cos(c)]))


def strut():
    ss, g = C['strut'], strut_geom()
    b, ch = g['b'], ss['chord_mm']
    out = cq.Workplane(obj=cyl(BUY['barrel_od'], ss['barrel_len_mm'], ss['from_prop_mm'] - ss['barrel_len_mm'] / 2).val().moved(loc(0)))
    for sg in (1, -1):
        leg = foil_wire(cq.Workplane('XY'), ch, ss['thick_mm'], ch / 2).extrude(g['leg'] - 2)     # round edge forward
        tang = cq.Workplane('XY', origin=(0, 0, g['leg'] - 2)).rect(ch, ss['thick_mm']).extrude(F['tang'] + 2)
        for z in (18, 38):
            tang = tang.cut(cq.Workplane('XZ', origin=(6.0, 20, g['leg'] + z)).circle(2.65).extrude(40))
        out = out.union(leg.union(tang).rotate((0, 0, 0), (1, 0, 0), -sg * ss['cant_deg']).translate(tuple(b)))
    return out.cut(cq.Workplane(obj=cyl(BUY['bush'][1], 120, ss['from_prop_mm'] - 60).val().moved(loc(0))))


def strut_angle(sg=1):
    """25 x 25 x 3 mm angle on the inboard face of a leg tang and the front face of the web, in place."""
    g = strut_geom()
    x1 = F['strut_web_x'][1]
    a = cq.Workplane('XY').polyline([(0, 0), (22, 0), (22, 3), (3, 3), (3, 25), (0, 25)]).close().extrude(38)      # x fore-aft, y inboard, z up the leg
    a = a.cut(cq.Workplane('XZ', origin=(x_ := (g['b'][0] + 6 - x1), 30, 0)).pushPoints([(0, 8), (0, 28)]).circle(2.65).extrude(60, both=True).intersect(cq.Workplane('XY').box(200, 6, 200)))
    a = a.cut(cq.Workplane('YZ').pushPoints([(15, 10), (15, 28)]).circle(2.65).extrude(3))
    a = a.translate((x1, 3, g['leg'] + 10)).mirror('XZ') if sg > 0 else a.translate((x1, 3, g['leg'] + 10))
    return a.rotate((0, 0, 0), (1, 0, 0), -sg * C['strut']['cant_deg']).translate((0, 0, g['b'][2]))


# ---- rudder and bracket, boat axes
def rudder_blade():
    ch, rx, rz = RD['chord_mm'], Y['rudder'][0], Y['rudder'][2]
    b = foil_wire(cq.Workplane('XY', origin=(rx + ch * RD['balance'], 0, rz)), ch, RD['thick_mm'], 0).extrude(-RD['span_mm'])
    boss = cq.Workplane('XY', origin=(rx, 0, rz)).circle(F['boss_d'] / 2).extrude(-F['boss_h']).faces('<Z').chamfer(4)
    w = b.union(boss).cut(cq.Workplane('XY', origin=(rx, 0, rz - F['boss_h'] + 2)).circle(RD['stock_mm'] / 2 + .05).extrude(60))
    for z in (-9, -19):
        w = w.cut(cq.Workplane('XZ', origin=(rx, 30, rz + z)).circle(2.15).extrude(60))
    return w


def rudder_stock():
    rx, _, rz = Y['rudder']
    w = cq.Workplane('XY', origin=(rx, 0, rz - F['boss_h'] + 2)).circle(RD['stock_mm'] / 2).extrude(F['boss_h'] - 2 + F['stock_above']).faces('>Z').chamfer(.8)
    for z in (-9, -19):
        w = w.cut(cq.Workplane('XZ', origin=(rx, 30, rz + z)).circle(2.15).extrude(60))
    return w.cut(cq.Workplane('XY').box(4, 20, 14).translate((rx + RD['stock_mm'] / 2 + 1, 0, rz + F['stock_above'] - 7)))


def bracket():
    rx = Y['rudder'][0]
    z0, z1 = F['brk_z']
    w = cq.Workplane('XY').box(8, 46, z1 - z0).translate((-4, 0, (z0 + z1) / 2))
    for z in F['lug_z']:
        lug = cq.Workplane('XY', origin=(0, 0, z)).polyline([(-8, -20), (rx, -13), (rx, 13), (-8, 20)]).close().extrude(F['lug_t'])
        w = w.union(lug.union(cq.Workplane('XY', origin=(rx, 0, z)).circle(13).extrude(F['lug_t'])))
    a, b = F['lug_z'][0] + F['lug_t'], F['lug_z'][1]
    w = w.union(cq.Workplane('XZ', origin=(0, 4, 0)).polyline([(-8, a), (rx + 18, a), (-40, a + 14), (-40, b - 14), (rx + 18, b), (-8, b)]).close().extrude(8))
    w = w.cut(cq.Workplane('XY', origin=(rx, 0, 0)).circle(7).extrude(300))
    return w.cut(cq.Workplane('YZ', origin=(-20, 0, 0)).pushPoints([(sg * y, z) for y, z in F['brk_bolts'] for sg in (1, -1)]).circle(3.3).extrude(40))


def backing_plate():
    z = sum(F['brk_z']) / 2
    return (cq.Workplane('XY').box(6, 70, 110).translate((PLY + ST['transom_mm'] + 3, 0, z))
            .cut(cq.Workplane('YZ', origin=(0, 0, 0)).pushPoints([(sg * y, q) for y, q in F['brk_bolts'] for sg in (1, -1)]).circle(2.5).extrude(60)))


# ---- plywood parts: outlines in (y, z)
def _sec(x, top, half=None, inset=PLY + .6):
    from shapely.geometry import box, Polygon
    q = Polygon(B.sec_pts(x, 0)).buffer(-inset, join_style=2).union(Polygon(B.sec_pts(x, 0)).buffer(-inset, join_style=2))
    if top >= DEPTH - .1:                             # carry the sides up to the underside of the deck (issue B7)
        r = np.array(q.exterior.coords)
        e = r[:, 1] > r[:, 1].max() - .5
        k = (np.interp(x * 1000, L.curves(401)[2][:, 0] * 1000, L.curves(401)[2][:, 1] * 1000) - np.interp(x * 1000, L.curves(401)[1][:, 0] * 1000, L.curves(401)[1][:, 1] * 1000))
        slope = k / (DEPTH - np.interp(x * 1000, L.curves(401)[1][:, 0] * 1000, L.curves(401)[1][:, 2] * 1000))
        r[e, 0] += np.sign(r[e, 0]) * slope * (DEPTH - r[e, 1])
        r[e, 1] = DEPTH
        q = Polygon(r)
    h = half or 999
    q = q.intersection(box(-h, -999, h, top))
    r = np.array(q.simplify(.05).exterior.coords)[:-1]
    if ((np.roll(r[:, 0], -1) - r[:, 0]) * (np.roll(r[:, 1], -1) + r[:, 1])).sum() > 0:
        r = r[::-1]
    return np.roll(r, -int(np.argmin(r[:, 1])), 0)


def frame_outline(f):
    o = f.get('open')
    q = _sec(f['x'], DEPTH)
    return q, ([rounded(o[0], o[1], 25, (0, o[2]))] if o else [])


def rounded(w, h, r, c=(0, 0), n=8):
    a = np.linspace(0, np.pi / 2, n)
    k = np.array([[w / 2 - r, h / 2 - r]])
    q = [k * s + r * np.c_[np.cos(a + i * np.pi / 2), np.sin(a + i * np.pi / 2)] for i, s in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))]
    return np.concatenate(q) + c


def strut_web_outline():
    g = strut_geom()
    q = _sec(.03, ST['strut_floor']['top_mm'], ST['strut_floor']['width_mm'] / 2)
    notch = []
    for sg in (1, -1):                                # slot for each leg tang, 7 mm wide, open at the bottom
        u, n = np.array([sg * np.sin(g['c']), np.cos(g['c'])]), np.array([np.cos(g['c']), -sg * np.sin(g['c'])]) * 3.5
        p0, p1 = np.array([0, g['b'][2]]) + u * (g['leg'] - 6), np.array([0, g['b'][2]]) + u * (g['leg'] + F['tang'] + 3)
        notch.append(np.array([p0 - n, p0 + n, p1 + n, p1 - n]))
    from shapely.geometry import Polygon
    p = Polygon(q)
    for n in notch: p = p.difference(Polygon(n))
    return np.array(p.exterior.coords)[:-1]


def thrust_web_outline(half=205.0, top=95.0):
    """In the plane square to the shaft: across, up. The web leans 10 degrees, so heights are measured along it. Notched over the engine beds."""
    from shapely.geometry import Polygon, box
    c = along(WEB_S)[2]
    q = _sec(along(WEB_S)[0] / 1000, top, half)
    q = (q - [0, c]) / [1, np.cos(_t)]
    p = Polygon(q)
    return np.array(p.exterior.coords)[:-1], np.array([(np.cos(a) * 14, np.sin(a) * 14) for a in np.linspace(0, 2 * np.pi, 49)[:-1]])


def plate_from(outline, holes, x, t):
    w = cq.Workplane('YZ', origin=(x, 0, 0)).polyline([tuple(p) for p in outline]).close().extrude(t)
    for h in holes:
        w = w.cut(cq.Workplane('YZ', origin=(x - 1, 0, 0)).polyline([tuple(p) for p in h]).close().extrude(t + 2))
    return w


def engine_bed(sg=1):
    y, (x0, x1) = ST['engine_bed_y_mm'], ST['engine_bed_x_mm']
    x0 = round(along(WEB_S + F['web_t'])[0] + 6)
    z = lambda q: q * TANB + PLY + .8
    q = [(y - 6, z(y - 6)), (y + 6, z(y + 6)), (y + 6, F['bed_top']), (y - 6, F['bed_top'])]
    return cq.Workplane('YZ', origin=(x0, 0, 0)).polyline([(sg * a, b) for a, b in q]).close().extrude(x1 - x0)


def plate_angle(sg=1):
    """50 x 50 x 6 mm angle, 45 long: slotted flange on the bed, square flange on the back of the motor plate. In shaft axes."""
    h = F['plate_half']
    a = cq.Workplane('XY', origin=(PLATE_S - 50, sg * (h + 4) - (6 if sg > 0 else 0), -10)).rect(50, 6, centered=False).extrude(45)
    return a.union(cq.Workplane('XY', origin=(PLATE_S - 6, sg * (h + 4) - (20 if sg > 0 else 0), -10)).rect(6, 20, centered=False).extrude(45))


def bearer(x, y0, y1, top, t=12):
    """Cross-bearer cut to the V, for trays and cases (issue A16)."""
    z = lambda y: abs(y) * TANB + PLY + .8
    return cq.Workplane('YZ', origin=(x - t / 2, 0, 0)).polyline([(y0, z(y0)), (y1, z(y1)), (y1, top), (y0, top)]).close().extrude(t)


def tray(l, w, h=14, base=4, lip=6):
    return cq.Workplane('XY').box(l + 2 * lip + 2, w + 2 * lip + 2, h, centered=(True, True, False)).cut(cq.Workplane('XY', origin=(0, 0, base)).box(l + 1, w + 1, 99, centered=(True, True, False)))


def trim_tab():
    tb = ST['trim_tab']
    return (cq.Workplane('XY').box(tb['chord_mm'], tb['span_mm'], 2).translate((-tb['chord_mm'] / 2, 0, 1))
            .union(cq.Workplane('XY').box(2, tb['span_mm'], 24).translate((-1, 0, 12)))
            .cut(cq.Workplane('YZ', origin=(-5, 0, 14)).pushPoints([(-50, 0), (0, 0), (50, 0)]).circle(2.25).extrude(10)))


# ---- hull panels: flat outlines, stations and stitch holes [mm]
def panels():
    P, out = L.panels(), {}
    for n, p in P.items():
        a, b, pa, pb = (p[k] * 1000 for k in ('fa', 'fb', 'pa', 'pb'))
        arc = lambda q: np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        out[n] = dict(a=a, b=b, pa=pa, pb=pb, sa=arc(a), sb=arc(b), loop=np.r_[a, b[::-1]])
    return out


def inset_holes(edge, arc, inner, pitch=100, first=50, inset=8):
    """Stitch holes at equal distances along the seam, so the two panels match hole for hole. inner: +1 when the panel lies on the left of the edge."""
    s = np.r_[first:arc[-1] - 25:pitch]
    p = np.c_[np.interp(s, arc, edge[:, 0]), np.interp(s, arc, edge[:, 1])]
    d = np.c_[np.interp(s + 2, arc, edge[:, 0]), np.interp(s + 2, arc, edge[:, 1])] - p
    d /= np.linalg.norm(d, axis=1)[:, None]
    return p + np.c_[-d[:, 1], d[:, 0]] * inset * inner


def station_line(p, x, n=25):
    """Where the plane x [mm from transom] crosses a flat panel: points from edge a to edge b."""
    out = []
    for u in np.linspace(0, 1, n):
        q, f = p['pa'] + (p['pb'] - p['pa']) * u, p['a'] + (p['b'] - p['a']) * u
        out.append((np.interp(x, q[:, 0], f[:, 0]), np.interp(x, q[:, 0], f[:, 1])))
    return np.array(out)


def edge_y(e, x):
    return float(np.interp(x, e[:, 0], e[:, 1])) if e[0, 0] - 1e-6 <= x <= e[-1, 0] + 1e-6 else None


def built():
    """Every remade part in place, by name, for renders and checks."""
    m = lambda w: w.val().moved(loc(0))
    out = {'shaft': m(shaft()), 'propeller': m(propeller()), 'tail cone': m(cone()), 'stern tube': m(tube()), 'seal housing': m(seal_housing()), 'thrust block': m(thrust_block()),
           'collar aft': m(collar(F['block_s'] - F['collar'][0])), 'collar fwd': m(collar(F['block_s'] + 2 * BUY['bearing'][2])), 'coupling': m(coupling()), 'motor': m(motor()),
           'motor plate': m(motor_plate()), 'cooling tube': m(cooling_tube()), 'strut': strut().val(), 'strut angle port': strut_angle(1).val(), 'strut angle stbd': strut_angle(-1).val(),
           'rudder blade': rudder_blade().val(), 'rudder stock': rudder_stock().val(), 'rudder bracket': bracket().val(), 'rudder backing plate': backing_plate().val(),
           'engine bed port': engine_bed(1).val(), 'engine bed stbd': engine_bed(-1).val(), 'plate angle port': m(plate_angle(1)), 'plate angle stbd': m(plate_angle(-1))}
    x0, x1 = F['strut_web_x']
    out['strut web'] = plate_from(strut_web_outline(), [], x0, x1 - x0).val()
    w, h = thrust_web_outline()
    out['thrust web'] = m(plate_from(w, [h], WEB_S, F['web_t']))
    for f in ST['frames']:
        o, h = frame_outline(f)
        out[f['name']] = plate_from(o, h, f['x'] * 1000 - PLY / 2, PLY).val()
    out['transom'] = plate_from(_sec(.002, DEPTH, inset=.05), [], 0, PLY).val()
    out['transom pad'] = plate_from(_sec(.012, DEPTH, ST['transom_pad_w_mm'] / 2), [], PLY, ST['transom_mm']).val()
    return out


if __name__ == '__main__':                            # mass and clash check of the remade parts
    P = built()
    base, _, _ = B.build()
    for p in base.parts:
        if p['name'] in ('payload tray 1', 'payload tray 2', 'battery 6S pack 1', 'battery 6S pack 2', 'esc', 'power box', 'side flotation foam port', 'side flotation foam stbd', 'hull shell', 'rudder servo'):
            P[p['name']] = p['shape']
    for n, s in P.items(): print(f'{n:26s} {s.Volume() / 1000:8.1f} cm3   {"ok" if s.isValid() else "INVALID"}')
    k = list(P)
    for i in range(len(k)):
        for j in range(i + 1, len(k)):
            a, b = P[k[i]].BoundingBox(), P[k[j]].BoundingBox()
            if min(a.xmax - b.xmin, b.xmax - a.xmin, a.ymax - b.ymin, b.ymax - a.ymin, a.zmax - b.zmin, b.zmax - a.zmin) > 0:
                v = P[k[i]].intersect(P[k[j]]).Volume() / 1000
                if v > .02: print('overlap', k[i], '|', k[j], round(v, 2), 'cm3')
