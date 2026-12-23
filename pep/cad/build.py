"""Generate every PEP CAD output from pep/design.yaml: STEP assembly, printable STLs, DXF cut files, viewer meshes, mass roll-up.

    python pep/cad/build.py            # writes pep/cad/out/, about a minute
    python pep/cad/build.py --no-check # without the clash check

Every part is drawn as it has to be made. Its mass is the drawn volume times the density, or the maker's figure for bought parts.
Axes: x forward from the transom, y to port, z up from the keel [mm]. s is the distance along the shaft, forward from the propeller centre.
pep/drawings/parts.py takes its geometry from here.
"""
import json
import sys
from pathlib import Path
import numpy as np
import cadquery as cq
import yaml
from shapely.geometry import Polygon, box as rect_poly

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'shared/cad'), str(ROOT / 'engineering'), str(ROOT / 'pep/cad')]
import lines as L                                     # noqa: E402
from util import Assembly, foil, dxf_polylines, loft_sections   # noqa: E402
from propeller import propeller as make_propeller     # noqa: E402

D = yaml.safe_load((ROOT / 'pep/design.yaml').read_text())
C, Y, ST = D['components'], D['layout'], D['structure']
OUT = ROOT / 'pep/cad/out'
MM = 1000.0
PLY = ST['ply_mm']
DEPTH = L.DEPTH * MM
TANB = float(np.tan(L.BETA))
WOOD, WHITE, NAVY, GOLD, STEEL, BLACK, RED, FOAM, GREEN, ALU, PINE, HOSE, BRASS, POLY = (
    (.80, .62, .40), (.93, .95, .97), (.05, .16, .36), (.93, .70, .13), (.55, .58, .62), (.13, .14, .16), (.85, .10, .12),
    (.96, .72, .80), (.13, .55, .33), (.78, .80, .83), (.90, .78, .55), (.25, .50, .75), (.80, .65, .25), (.90, .88, .80))
# densities [kg/m3]
SS, PH17, AL, CU, BR, POLYMER, PINE_D, BIRCH, SIL, ASA = 7930, 7800, 2700, 8900, 8500, 1490, 450, 700, 1200, 1070
THIN_D, THICK_D = ST['inside_ply_kg_m3']['thin'], ST['inside_ply_kg_m3']['thick']

# ------------------------------------------------------------------ shaft line
ANG = D['propulsion']['shaft_angle_deg']
_t = np.radians(ANG)
P0 = np.array(Y['propeller'], float)
DIR = np.array([np.cos(_t), 0, np.sin(_t)])
PR, RD = D['propulsion']['prop'], D['propulsion']['rudder']
SD, TB, CP, SEAL, BUSH, PIN, MNT = C['shaft']['dia_mm'], C['thrust_bearing'], C['coupling'], C['seal'], C['bush'], C['shear_pin'], C['motor_mount']
HUB_AFT, HUB_FWD = -PR['hub_l_mm'] * .62, PR['hub_l_mm'] * .38
SM = (Y['motor'][0] - P0[0]) / np.cos(_t)             # motor middle
MOT_AFT = SM - C['motor']['len_mm'] / 2
COUP_FWD, COUP_AFT = MOT_AFT, MOT_AFT - CP['len_mm']
SHAFT_AFT, SHAFT_FWD = -34.0, COUP_AFT + C['shaft']['fwd_hub_bore_mm']
PIN_S = HUB_FWD - PIN['slot_mm'][2] + PIN['dia_mm'] / 2      # pin lies on the bottom of its pocket
PLATE_S = MOT_AFT - MNT['plate_mm']
BLOCK_S, BLOCK_L = TB['block_s_mm'], TB['block_mm'][0]
WEB_S = BLOCK_S + BLOCK_L                             # thrust web lies against the front of the block
TUBE_S, TUBE_END = C['shaft']['tube_start_mm'], C['shaft']['tube_start_mm'] + C['shaft']['tube_len_mm']
BRG_OD, BRG_W = TB['bearing_mm']
COLLAR_AFT, COLLAR_FWD = BLOCK_S - TB['spacer_aft_mm'] - TB['collar_mm'][0], TB['collar_fwd_s_mm']      # aft faces of the two collars


def along(s): return P0 + DIR * s
def loc(s=0): return cq.Location(cq.Vector(*along(s)), cq.Vector(0, 1, 0), -ANG)      # part axis +x -> shaft line
def placed(w, s=0): return w.val().moved(loc(s))


def cyl(d, l, s=0, bore=0):
    w = cq.Workplane('YZ', origin=(s, 0, 0)).circle(d / 2)
    return (w.circle(bore / 2) if bore else w).extrude(l)


# ------------------------------------------------------------------ hull
CUR = L.curves(401)
AT = lambda q, x, j: float(np.interp(x / MM, q[:, 0], q[:, j])) * MM


def hull_solid(inset=0.0, x_end=2193.0):
    """Closed solid of the hull envelope. inset [mm] shrinks the sections to the inner skin."""
    secs = []
    for x in np.r_[np.linspace(0, 1985, 34), 2020, 2055, 2090, 2120, 2145, 2168, 2182, 2193]:
        if x > x_end: break
        k, c, s = CUR
        zk, yc, zc, ys, zs = AT(k, x, 2), AT(c, x, 1), AT(c, x, 2), AT(s, x, 1), AT(s, x, 2)
        m, n = (zc - zk) / max(yc, 1), (ys - yc) / (zs - zc)          # bottom z = zk + m y, side y = yc + n (z - zc); both moved in by inset
        zb, y0 = zk + inset * np.hypot(1, m), yc - inset * np.hypot(1, n)
        yi = max((y0 + n * (zb - zc)) / (1 - n * m), .8)
        zi = zb + m * yi
        yj = max(y0 + n * (zs - zc), .9)
        secs.append([(x, 0, zb), (x, yi, zi), (x, yj, zs), (x, -yj, zs), (x, -yi, zi)])
    return loft_sections(secs)


def sec_pts(x, inset=0.0, top=None):
    """Outline (y, z) of the hull section at x [m]."""
    p = L.section(x).buffer(-inset / MM, join_style=2)
    q = (np.array(p.exterior.xy).T * MM)[:-1]
    if top is not None: q = np.array(Polygon(q).intersection(rect_poly(-999, -999, 999, top)).exterior.coords)[:-1]
    return q


def strake_section(x):
    """Spray strake at x [mm]: inner and outer edge on the bottom and the sharp lower corner, as (y, z), port side."""
    k = ST['strakes']
    line = lambda x, j: AT(CUR[1], x, j)
    yc, zc, zk = line(x, 1), line(x, 2), AT(CUR[0], x, 2)
    yo = (k['y_mm'] + k['width_mm'] / 2) * min(1, yc / line(k['converge_from_mm'], 1))
    w = k['width_mm'] * float(np.clip((k['x_mm'][1] - x) / (k['x_mm'][1] - k['fade_from_mm']), .02, 1))
    zb = lambda y: zk + (zc - zk) * y / yc
    return np.array([(yo - w, zb(yo - w)), (yo, zb(yo)), (yo, zb(yo - w))])


def strake(sg=1):
    """One glue-on strake, cut to the outside of the hull."""
    (x0, x1), out = ST['strakes']['x_mm'], []
    for x in np.r_[np.arange(x0, x1, 20.), x1]:
        i, o, t = strake_section(x)
        out.append([(x, sg * i[0], i[1]), (x, sg * i[0], i[1] + 2), (x, sg * o[0], o[1] + 2), (x, sg * t[0], t[1])])
    return cq.Workplane(obj=loft_sections(out)).cut(cq.Workplane(obj=hull_solid()))


def side_y(x, z, inset=0.0):
    """Half width of the hull side at height z, inset [mm] square to the skin."""
    yc, zc, ys = AT(CUR[1], x, 1), AT(CUR[1], x, 2), AT(CUR[2], x, 1)
    m = (ys - yc) / (DEPTH - zc)
    return yc + (z - zc) * m - inset * np.hypot(1, m)


def inner_z(y, x=0.0, gap=.8):
    """Height of the inside face of the bottom at x, y, plus a glue gap."""
    zk = AT(CUR[0], x, 2)
    m = (AT(CUR[1], x, 2) - zk) / AT(CUR[1], x, 1)
    return zk + abs(y) * m + PLY * np.hypot(1, m) + gap


def section_outline(x, top, half=None, inset=PLY + .6):
    """Outline of a cross web or frame at x [m], lower corners first. At deck height the sides run up to the underside of the deck."""
    q = Polygon(sec_pts(x, inset))
    if top >= DEPTH - .1:
        r = np.array(q.exterior.coords)
        e = r[:, 1] > r[:, 1].max() - .5
        r[e, 0] = np.sign(r[e, 0]) * side_y(x * MM, DEPTH, inset)
        r[e, 1] = DEPTH
        q = Polygon(r)
    h = half or 999
    r = np.array(q.intersection(rect_poly(-h, -999, h, top)).simplify(.05).exterior.coords)[:-1]
    if ((np.roll(r[:, 0], -1) - r[:, 0]) * (np.roll(r[:, 1], -1) + r[:, 1])).sum() > 0: r = r[::-1]
    return np.roll(r, -int(np.argmin(r[:, 1])), 0)


def plate_from(outline, holes, x, t):
    w = cq.Workplane('YZ', origin=(x, 0, 0)).polyline([tuple(p) for p in outline]).close().extrude(t)
    for h in holes: w = w.cut(cq.Workplane('YZ', origin=(x - 1, 0, 0)).polyline([tuple(p) for p in h]).close().extrude(t + 2))
    return w


def rounded(w, h, r, c=(0, 0), n=8):
    a = np.linspace(0, np.pi / 2, n)
    k = np.array([[w / 2 - r, h / 2 - r]])
    q = [k * s + r * np.c_[np.cos(a + i * np.pi / 2), np.sin(a + i * np.pi / 2)] for i, s in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))]
    return np.concatenate(q) + c


def box_at(dims, pos, fillet=0):
    b = cq.Workplane('XY').box(*dims)
    if fillet: b = b.edges('|Z').fillet(fillet)
    return b.translate(tuple(pos))


def sheer_strip(sg):
    s = ST['sheer_strip']
    secs = []
    for x in np.linspace(*s['x_mm'], 34):
        a, b = side_y(x, DEPTH, PLY + .4), side_y(x, DEPTH - s['h_mm'], PLY + .4)
        w = min(s['w_mm'], b - 1.5)
        secs.append([(x, sg * a, DEPTH), (x, sg * b, DEPTH - s['h_mm']), (x, sg * (b - w), DEPTH - s['h_mm']), (x, sg * (b - w), DEPTH)])
    return cq.Workplane(obj=loft_sections(secs))


def transom_outline(): return section_outline(.002, DEPTH, inset=PLY + .2)
def pad_outline():
    k = ST['transom_pad_step']
    p = Polygon(section_outline(.012, DEPTH, ST['transom_pad_w_mm'] / 2)).difference(rect_poly(k['w_mm'] / 2, k['z_mm'], 999, 999)).difference(rect_poly(-999, k['z_mm'], -k['w_mm'] / 2, 999))
    r = np.array(p.exterior.coords)[:-1]
    if ((np.roll(r[:, 0], -1) - r[:, 0]) * (np.roll(r[:, 1], -1) + r[:, 1])).sum() > 0: r = r[::-1]
    return np.roll(r, -int(np.argmin(r[:, 1])), 0)


def frame_outline(f):
    """Frame with notches for the two sheer strips, and its opening."""
    o, s, x = f.get('open'), ST['sheer_strip'], f['x'] * MM
    q = Polygon(section_outline(f['x'], DEPTH))
    b = side_y(x, DEPTH - s['h_mm'], PLY + .4) - s['w_mm'] - .4
    for sg in (1, -1): q = q.difference(Polygon([(sg * b, DEPTH - s['h_mm'] - .4), (sg * 999, DEPTH - s['h_mm'] - .4), (sg * 999, 999), (sg * b, 999)]))
    r = np.array(q.exterior.coords)[:-1]
    if ((np.roll(r[:, 0], -1) - r[:, 0]) * (np.roll(r[:, 1], -1) + r[:, 1])).sum() > 0: r = r[::-1]
    return np.roll(r, -int(np.argmin(r[:, 1])), 0), ([rounded(o[0], o[1], 25, (0, o[2]))] if o else [])


# ------------------------------------------------------------------ strut, boat axes
STR = C['strut']


def strut_geom():
    """Legs run from the barrel out at the cant angle to a bend just below the skin, then straight up. b: barrel point, bend and top: (y, z)."""
    c, yt = np.radians(STR['cant_deg']), STR['tang_y_mm']
    b = along(STR['from_prop_mm'])
    zb = yt * TANB - STR['bend_below_skin_mm']
    cant = np.arctan2(yt, zb - b[2])                  # the bend sits on the tang line, so the cant follows from it
    assert abs(np.degrees(cant - c)) < 1.5, f'cant_deg should be {np.degrees(cant):.1f}'
    return dict(b=b, c=cant, bend=np.array([yt, zb]), top=np.array([yt, STR['tang_top_mm']]), skin=yt * TANB, leg=np.hypot(yt, zb - b[2]))


def foil_wire(plane, chord, thick, le, sign=-1):
    """Smooth foil outline on a workplane: nose at `le` along the first axis, tail in direction `sign`."""
    q = foil(chord, thick)
    n = (len(q) + 1) // 2
    up, lo = q[:n], q[n:]
    f = lambda a: [(le + sign * x, y) for x, y in a]
    return plane.moveTo(*f(up[:1])[0]).spline(f(up[1:]), includeCurrent=True).lineTo(*f(lo[:1])[0]).spline(f(np.r_[lo[1:], up[:1]]), includeCurrent=True).close()


BOLT_DX = 6.0                                         # strut leg bolts sit this far forward of the leg middle


def leg_path():
    """Middle line of a port leg (y, z), with the bend as an arc."""
    g = strut_geom()
    a, k, e = np.array([0, g['b'][2]]), g['bend'], g['top']
    u, w = (a - k) / np.linalg.norm(a - k), (e - k) / np.linalg.norm(e - k)
    rad = STR['bend_r_mm'] + STR['thick_mm'] / 2
    half = np.arccos(-u @ w) / 2
    d = rad * np.tan(half)                            # tangent length
    m = (u + w) / np.linalg.norm(u + w)
    o = k + m * rad / np.cos(half)
    p0, p1 = k + u * d, k + w * d
    th0, th1 = np.arctan2(*(p0 - o)[::-1]), np.arctan2(*(p1 - o)[::-1])
    th = th0 + np.linspace(0, 1, 12) * ((th1 - th0 + np.pi) % (2 * np.pi) - np.pi)
    return a, p0, np.c_[o[0] + rad * np.cos(th), o[1] + rad * np.sin(th)], e


def strut():
    """Barrel with two legs and no pads. Each leg is one bar with one bend. Its upright end (tang) passes up through the skin and bolts to a plywood knee."""
    g = strut_geom()
    b, ch, th = g['b'], STR['chord_mm'], STR['thick_mm']
    s0, s1 = STR['barrel_s_mm']
    out = cq.Workplane(obj=placed(cyl(STR['barrel_od_mm'], s1 - s0, s0)))
    a, p0, arc, e = leg_path()
    wet = np.linalg.norm(p0 - a) - 3                  # foil shape up to 3 mm before the bend
    m = len(arc) // 2
    A_ = 2 * np.array([arc[m] - arc[0], arc[-1] - arc[0]])
    o = np.linalg.solve(A_, [arc[m] @ arc[m] - arc[0] @ arc[0], arc[-1] @ arc[-1] - arc[0] @ arc[0]])        # middle of the bend
    u = (a - p0) / np.linalg.norm(a - p0) * 5
    side = lambda k: [arc[i_] + (arc[i_] - o) / np.linalg.norm(arc[i_] - o) * k * th / 2 for i_ in (0, m, -1)]
    for sg in (1, -1):
        leg = foil_wire(cq.Workplane('XY'), ch, th, ch / 2).extrude(wet).rotate((0, 0, 0), (1, 0, 0), -sg * np.degrees(g['c'])).translate(tuple(b))      # round edge forward
        f = lambda q: (sg * float(q[0]), float(q[1]))
        (i0, i1, i2), (o0, o1, o2) = side(-1), side(1)
        up = e - arc[-1]
        tang = (cq.Workplane('YZ', origin=(b[0] - ch / 2, 0, 0)).moveTo(*f(i0 + u)).lineTo(*f(i0)).threePointArc(f(i1), f(i2)).lineTo(*f(i2 + up)).lineTo(*f(o2 + up)).lineTo(*f(o2))
                .threePointArc(f(o1), f(o0)).lineTo(*f(o0 + u)).close().extrude(ch))
        for z in STR['bolt_z_mm']: tang = tang.cut(cq.Workplane('XZ', origin=(b[0] + BOLT_DX, sg * STR['tang_y_mm'] + 20, z)).circle(2.65).extrude(40))
        out = out.union(leg.union(tang))
    return out.cut(cq.Workplane(obj=placed(cyl(STR['barrel_bore_mm'], s1 - s0 + 40, s0 - 20))))


def strut_slots(extra=0.0):
    """Upright holes for the two tangs in the bottom."""
    b, w = strut_geom()['b'], STR['slot_w_mm'] + extra
    return cq.Workplane('XY', origin=(b[0], 0, 5)).pushPoints([(0, STR['tang_y_mm']), (0, -STR['tang_y_mm'])]).rect(STR['chord_mm'] + 1, w).extrude(60)


def strut_knee(sg=1):
    """12 mm birch knee, upright and fore and aft, on the inboard face of a tang: from the strut web to frame A, cut to the bottom, with two bolt holes and a limber hole."""
    k, (z0, z1) = ST['strut_knee'], STR['bolt_z_mm']
    (x0, x1), (y0, y1), (lw, lh) = k['x_mm'], k['y_mm'], k['limber_mm']
    q = [(y0, inner_z(y0)), (y1, inner_z(y1)), (y1, k['top_mm']), (y0, k['top_mm'])]
    w = cq.Workplane('YZ', origin=(x0, 0, 0)).polyline(q).close().extrude(x1 - x0)
    w = w.cut(cq.Workplane('XZ', origin=(strut_geom()['b'][0] + BOLT_DX, y1 + 5, 0)).pushPoints([(0, z0), (0, z1)]).circle(2.65).extrude(30))
    w = w.cut(cq.Workplane('XY').box(lw, 40, 2 * lh).translate(((x0 + x1) / 2 + 20, y0, inner_z(y0))))
    return w if sg > 0 else w.mirror('XZ')


def strut_web_outline():
    f, w, y = ST['strut_floor'], STR['slot_w_mm'] / 2, STR['tang_y_mm']
    p = Polygon(section_outline(.03, f['top_mm'], f['width_mm'] / 2))
    for sg in (1, -1): p = p.difference(rect_poly(sg * y - w, -50, sg * y + w, STR['tang_top_mm'] + 2))        # upright slot for each tang, open at the bottom
    return np.array(p.exterior.coords)[:-1]


def strut_web_drain():
    """Hole that lets water out from behind the strut web, just above the filler."""
    k = ST['strut_filler']
    r = k['drain_mm'] / 2
    return np.array([(r * np.cos(a), inner_z(0) + k['deep_mm'] + r + 1 + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 25)[:-1]])


def strut_filler():
    """Thickened epoxy between the strut web and the transom with its pad and backing plate."""
    h, y = ST['strut_filler']['deep_mm'], ST['strut_floor']['width_mm'] / 2
    q = [(-y, inner_z(-y)), (0, inner_z(0)), (y, inner_z(y)), (y, inner_z(y) + h), (0, inner_z(0) + h), (-y, inner_z(-y) + h)]
    w = cq.Workplane('YZ', origin=(PLY + .4, 0, 0)).polyline(q).close().extrude(ST['strut_floor']['x_mm'][0] - PLY - .4)
    return w.cut(plate_from(pad_outline(), [], PLY, ST['transom_mm'] + .2)).cut(backing_plate())


# ------------------------------------------------------------------ drive line, shaft axes
def shaft():
    w = cyl(SD, SHAFT_FWD - SHAFT_AFT, SHAFT_AFT).faces('<X or >X').chamfer(.8)
    w = w.cut(cq.Workplane('XY', origin=(PIN_S, 0, -10)).circle(PIN['dia_mm'] / 2).extrude(20))
    w = w.cut(cq.Workplane('XY', origin=(SHAFT_AFT + 5, 0, -10)).circle(.9).extrude(20))
    for s in (SHAFT_FWD - 10, COLLAR_AFT + TB['collar_mm'][0] / 2, COLLAR_FWD + TB['collar_mm'][0] / 2):       # flats under the coupling and collar screws
        w = w.cut(cq.Workplane('XY').box(8 if s < SHAFT_FWD - 10 else 12, 20, 3).translate((s, 0, SD / 2 - .5 + 1.5)))
    return w


def right_handed(p):
    """True if the propeller turns clockwise seen from aft to push forward: the front edge leads towards starboard at the top."""
    ring = cyl(90, 60, -30, 84).intersect(p).solids().vals()[0]
    v = np.array([q.toTuple() for q in ring.tessellate(.2, .3)[0]])
    f, a = v[v[:, 0].argmax()], v[v[:, 0].argmin()]
    return bool(a[1] * f[2] - a[2] * f[1] > 0)          # aft edge to front edge turns from +z (up) towards -y (starboard)


def propeller():
    p = make_propeller(d=PR['d_mm'], pitch_ratio=PR['p_d'], ear=PR['ear'], z=PR['z'], bore=SD + .01, hub_d=PR['hub_d_mm'], hub_l=PR['hub_l_mm'],
                       camber=PR['camber'], t_scale=PR['t_scale'], pitch_root=PR['pitch_root'], pitch_tip=PR['pitch_tip'], hand=1)
    assert right_handed(p), 'the propeller must be right-handed'
    l, w, d = PIN['slot_mm']
    return p.cut(cq.Workplane('YZ', origin=(HUB_FWD - d, 0, 0)).slot2D(l, w, 90).extrude(d + 1))


def shear_pin(): return cq.Workplane('XY', origin=(PIN_S, 0, -PIN['len_mm'] / 2)).circle(PIN['dia_mm'] / 2).extrude(PIN['len_mm'])


def cone():
    """Tail cone, threaded 3/8-24 on the shaft end and locked with a 1/16 in split pin. Bore drawn at the thread middle."""
    hr = PR['hub_d_mm'] / 2
    w = cq.Workplane('XY').polyline([(0, 0), (0, hr), (-10, hr - 1.5), (-24, hr * .45), (-28, 0)]).close().revolve(360, (0, 0, 0), (1, 0, 0))
    w = w.cut(cyl(8.6, 16, -16)).cut(cq.Workplane('XY', origin=(SHAFT_AFT + 5 - HUB_AFT, 0, -20)).circle(.9).extrude(40))
    return w.translate((HUB_AFT, 0, 0))


def bush(s, aft=True):
    """Flanged polymer bush. s: the face its flange sits on."""
    f, l = BUSH['flange_mm'], BUSH['len_mm']
    a, b = (s - f, s) if aft else (s, s - l + f)
    return cyl(BUSH['flange_od_mm'], f, a, SD).union(cyl(BUSH['od_mm'], l - f, b, SD))


def tube(): return cyl(C['shaft']['tube_od_mm'], C['shaft']['tube_len_mm'], TUBE_S, C['shaft']['tube_id_mm'])


def seal_housing():
    s0, l = TUBE_END - 10, SEAL['housing_len_mm']
    return cyl(SEAL['housing_od_mm'], l, s0).cut(cyl(C['shaft']['tube_od_mm'] + .1, 10, s0)).cut(cyl(12, 30, s0)).cut(cyl(SEAL['od_mm'], SEAL['width_mm'] + .5, s0 + l - SEAL['width_mm'] - .5))


def shaft_seal(): return cyl(SEAL['od_mm'], SEAL['width_mm'], TUBE_END - 10 + SEAL['housing_len_mm'] - SEAL['width_mm'], SD)


def thrust_block():
    l, w, h = TB['block_mm']
    b = cq.Workplane('YZ', origin=(BLOCK_S, 0, 0)).rect(w, h).extrude(l).cut(cyl(BRG_OD, 2 * BRG_W, BLOCK_S)).cut(cyl(20, 40, BLOCK_S))
    return b.faces('<X').workplane(origin=(0, 0, 0)).rect(*TB['bolts_mm'], forConstruction=True).vertices().hole(5.3)


def bearings(): return cyl(BRG_OD, 2 * BRG_W, BLOCK_S, SD)
def spacers(): return cyl(TB['spacer_od_mm'], TB['spacer_aft_mm'], BLOCK_S - TB['spacer_aft_mm'], SD), cyl(TB['spacer_od_mm'], COLLAR_FWD - BLOCK_S - 2 * BRG_W, BLOCK_S + 2 * BRG_W, SD)
def collar(s): return cyl(TB['collar_mm'][1], TB['collar_mm'][0], s, SD)


def coupling():
    g, l, d = C['shaft']['fwd_hub_bore_mm'], CP['len_mm'], CP['od_mm']
    return cyl(d, g, COUP_AFT, SD).union(cyl(d - 2, l - 2 * g, COUP_AFT + g, 12)).union(cyl(d, g, COUP_FWD - g, C['motor']['shaft_mm']))


def motor(): return cyl(C['motor']['dia_mm'], C['motor']['len_mm'], MOT_AFT).union(cyl(C['motor']['shaft_mm'], 11, MOT_AFT - 11))


COOL_R = 36.0


def _loop(s, r=MNT['tube_mm'] / 2):
    """270 degree ring of 1/4 in tube round the coupling hole, open at the bottom."""
    y0 = COOL_R * np.sin(np.pi / 4)
    path = cq.Workplane('YZ', origin=(s, 0, 0)).moveTo(-y0, -y0).threePointArc((0, COOL_R), (y0, -y0))
    return cq.Workplane(cq.Plane((s, -y0, -y0), (1, 0, 0), (0, -1, 1))).circle(r).sweep(path)


def motor_plate(s=None, bolts=True):
    s = PLATE_S if s is None else s
    h, r, t = MNT['half_width_mm'], C['motor']['dia_mm'] / 2, MNT['plate_mm']
    top = r + 2
    low = -6 - (r - 4 - 6) * (r + 40 - h) / (r + 40 - (r - 14))      # lower corners cut off to clear the bottom
    w = cq.Workplane('YZ', origin=(s, 0, 0)).polyline([(-h, top), (h, top), (h, low), (r - 14, -r + 4), (14 - r, -r + 4), (-h, low)]).close().extrude(t)
    w = w.cut(cyl(MNT['hole_mm'], 30, s - 10))
    if bolts:
        w = w.cut(cq.Workplane('YZ', origin=(s, 0, 0)).pushPoints([(y, z) for y in (-48, 48) for z in (4, 30)]).circle(2.5).extrude(t))
        w = w.cut(cq.Workplane('YZ', origin=(s, 0, 0)).polarArray(25, 45, 360, 4).circle(3.2).extrude(t))      # motor bolt circle is a guess: measure on arrival
        w = w.cut(_loop(s))
    return w


def cooling_tube(s=None, solid=False):
    s = PLATE_S if s is None else s
    y0 = COOL_R * np.sin(np.pi / 4)
    tor = _loop(s)
    for y in (-y0, y0): tor = tor.union(cyl(MNT['tube_mm'], 20, s - 20).translate((0, y, -y0)))
    return tor


def plate_angle(sg=1):
    """50 x 50 x 6 mm angle, 45 long, one flange cut to 20: slotted flange on the inside of the bed, square flange on the back of the motor plate."""
    h, (a, t, l) = ST['engine_bed_y_mm'] - 6, MNT['angle_mm']
    w = cq.Workplane('XY', origin=(PLATE_S - a, sg * h - (t if sg > 0 else 0), -10)).rect(a, t, centered=False).extrude(l)
    w = w.union(cq.Workplane('XY', origin=(PLATE_S - t, sg * h - (20 if sg > 0 else 0), -10)).rect(t, 20, centered=False).extrude(l))
    for z in (2, 23): w = w.cut(cq.Workplane('XZ', origin=(PLATE_S - 30, sg * h + 10, z)).slot2D(16, 6.6).extrude(20))
    return w


def thrust_web_outline(half=None, top=None):
    """In the plane square to the shaft: across, up. The web leans 10 degrees, so heights are measured along it."""
    w = ST['thrust_web']
    half, top = half or w['width_mm'] / 2, top or w['top_mm']
    c = along(WEB_S)[2]
    q = (section_outline(along(WEB_S)[0] / MM, top, half) - [0, c]) / [1, np.cos(_t)]
    r = w['hole_mm'] / 2
    return q, np.array([(np.cos(a) * r, np.sin(a) * r) for a in np.linspace(0, 2 * np.pi, 49)[:-1]])


def engine_bed(sg=1):
    """Bed between the two webs. Its aft end follows the lean of the thrust web; it is higher where the plate angles have their slots."""
    y, x1, top, hi = ST['engine_bed_y_mm'], ST['engine_bed_x_mm'][1], ST['engine_bed_top_mm'], ST['engine_bed_high_mm']
    f = along(WEB_S + ST['thrust_web']['thick_mm'])
    aft = lambda z: f[0] - (z - f[2]) * np.tan(_t) + .2
    side = cq.Workplane('XZ', origin=(0, sg * y + 6, 0)).polyline([(aft(15), 15), (x1, 15), (x1, top), (hi['x_to'] + 20, top), (hi['x_to'], hi['top']), (aft(hi['top']), hi['top'])]).close().extrude(12)
    q = [(y - 6, inner_z(y - 6)), (y + 6, inner_z(y + 6)), (y + 6, 200), (y - 6, 200)]
    return side.intersect(cq.Workplane('YZ', origin=(600, 0, 0)).polyline([(sg * a, b) for a, b in q]).close().extrude(400))


def bearer(x, y0, y1, top, t=12):
    """Cross-bearer cut to the V, for trays and cases."""
    z = lambda y: inner_z(y, x + t / 2)
    q = [(y0, z(y0)), (y1, z(y1)), (y1, top), (y0, top)]
    assert top - max(z(y0), z(y1)) > 3, ('bearer has no height at its end', x, y0, y1)
    if y0 < 0 < y1: q.insert(1, (0, z(0)))
    w = cq.Workplane('YZ', origin=(x - t / 2, 0, 0)).polyline(q).close().extrude(t)
    sw, sh = ST['straps']['slot_mm']
    for _, y, zs, _, _, _, xs in ST['straps']['loops']:
        if x in xs and y0 < y < y1:
            assert zs - sh / 2 - z(abs(y) + sw / 2) > 4 and top - zs - sh / 2 > 4, ('strap slot too close to an edge', x, y)
            w = w.cut(cq.Workplane('YZ', origin=(x - t, y, zs)).rect(sw, sh).extrude(2 * t))
    return w


def strap(loop):
    """Closed loop of webbing in the x-z plane. Returns shape and length [mm]."""
    _, y, zs, x0, x1, top, _ = loop
    cx, cz, l, h = (x0 + x1) / 2, (zs + top) / 2, x1 - x0, top - zs
    w = ST['straps']['width_mm']
    s = cq.Workplane('XZ', origin=(0, y + w / 2, 0)).center(cx, cz).rect(l + .8, h + .8).rect(l - .8, h - .8).extrude(w)
    return s, 2 * (l + h)


def tray(l, w, h=14, base=4, lip=6):
    return cq.Workplane('XY').box(l + 2 * lip + 2, w + 2 * lip + 2, h, centered=(True, True, False)).cut(cq.Workplane('XY', origin=(0, 0, base)).box(l + 1, w + 1, 99, centered=(True, True, False)))


def payload_tray():
    """Printed tray with a hole in the middle, screwed to inserts in the bearers."""
    k, p, q = C['payload_tray'], C['payload_block'], Y['payload'][1]
    w = tray(p['l_mm'], p['w_mm'], k['h_mm'], k['base_mm'], k['wall_mm']).cut(cq.Workplane('XY').center(k['window_x_mm'], 0).rect(100, 60).extrude(9, both=True))
    pts = [(b[0] - q[0], sg * 21) for b in ST['bearers'] if b[0] < 600 and b[1] > 0 for sg in (1, -1)]
    return w.cut(cq.Workplane('XY', origin=(0, 0, -1)).pushPoints(pts).circle(2.2).extrude(9))


def battery_tray():
    """Plywood and strip tray for the two packs, 30 high on the motor side."""
    b = C['battery']
    return tray(b['l_mm'], b['w_mm'], 24, 3, 4)


# ------------------------------------------------------------------ steering, boat axes
RX, _, RZ = Y['rudder']
BK, SV = C['rudder_bracket'], C['servo']


def rudder_blade():
    ch, (bd, bh) = RD['chord_mm'], RD['boss_mm']
    b = foil_wire(cq.Workplane('XY', origin=(RX + ch * RD['balance'], 0, RZ)), ch, RD['thick_mm'], 0).extrude(-RD['span_mm'])
    boss = cq.Workplane('XY', origin=(RX, 0, RZ)).circle(bd / 2).extrude(-bh).faces('<Z').chamfer(4)
    w = b.union(boss).cut(cq.Workplane('XY', origin=(RX, 0, RZ - bh + 2)).circle(RD['stock_mm'] / 2 + .05).extrude(60))
    w = w.cut(cq.Workplane('XZ', origin=(RX, 30, RZ - RD['bolt_down_mm'])).circle(2.15).extrude(60))      # one cross bolt: an upper one would cut the stock where it bends most
    return w


def rudder_stock():
    bh, up, d = RD['boss_mm'][1], RD['stock_len_mm'], RD['stock_mm']
    w = cq.Workplane('XY', origin=(RX, 0, RZ - bh + 2)).circle(d / 2).extrude(bh - 2 + up).faces('>Z').chamfer(.8)
    w = w.cut(cq.Workplane('XZ', origin=(RX, 30, RZ - RD['bolt_down_mm'])).circle(2.15).extrude(60))      # one cross bolt: an upper one would cut the stock where it bends most
    return w.cut(cq.Workplane('XY').box(4, 20, 14).translate((RX + d / 2 + 1, 0, RZ + up - 7)))


def bracket():
    (z0, z1), t, (a0, b0) = BK['z_mm'], BK['lug_mm'], BK['lug_z_mm']
    w = cq.Workplane('XY').box(8, 46, z1 - z0).translate((-4, 0, (z0 + z1) / 2))
    for z in (a0, b0):
        lug = cq.Workplane('XY', origin=(0, 0, z)).polyline([(-8, -20), (RX, -13), (RX, 13), (-8, 20)]).close().extrude(t)
        w = w.union(lug.union(cq.Workplane('XY', origin=(RX, 0, z)).circle(13).extrude(t)))
    a, b = a0 + t, b0
    w = w.union(cq.Workplane('XZ', origin=(0, 4, 0)).polyline([(-8, a), (RX + 18, a), (-40, a + 14), (-40, b - 14), (RX + 18, b), (-8, b)]).close().extrude(8))
    w = w.cut(cq.Workplane('XY', origin=(RX, 0, 0)).circle(7).extrude(300))
    return w.cut(cq.Workplane('YZ', origin=(-20, 0, 0)).pushPoints([(sg * y, z) for y, z in BK['bolts_yz_mm'] for sg in (1, -1)]).circle(3.3).extrude(40))


def rudder_bushes():
    w = None
    for z in BK['lug_z_mm']:
        b = cq.Workplane('XY', origin=(RX, 0, z)).circle(7).circle(6).extrude(BK['lug_mm']).union(cq.Workplane('XY', origin=(RX, 0, z - 1)).circle(10).circle(6).extrude(1))
        w = b if w is None else w.union(b)
    return w


def backing_plate():
    t, w, h = BK['backing_mm']
    return (cq.Workplane('XY').box(t, w, h).translate((PLY + ST['transom_mm'] + t / 2 + .2, 0, sum(BK['z_mm']) / 2))
            .cut(cq.Workplane('YZ').pushPoints([(sg * y, q) for y, q in BK['bolts_yz_mm'] for sg in (1, -1)]).circle(2.5).extrude(60)))


def steering():
    """Tiller, servo, horn, push rod and servo shelf by name. Horn 25 mm against tiller 37.5 mm: the servo has 1.5 times the leverage."""
    zr, r, (sx, sy, sz) = C['servo']['pushrod_z_mm'], SV['tiller_r_mm'], Y['servo']
    horn = r / SV['ratio']
    ax = sx + 10                                      # output shaft sits 10 mm forward of the body centre
    bar = lambda x, y0, y1, z, t, hole: (cq.Workplane('XY', origin=(x, 0, z)).slot2D(abs(y1 - y0) + 20, 18, 90).extrude(t).translate((0, (y0 + y1) / 2, 0))
                                         .cut(cq.Workplane('XY', origin=(x, y0, z - 1)).circle(hole).extrude(t + 2)))
    base = sz - SV['h_mm'] / 2 - 12                  # underside of the shelf
    shelf = cq.Workplane('XY').box(84, 62, 12, centered=False).translate((16.5, sy - 31, base))
    web = cq.Workplane('XZ', origin=(0, sy + 6, 0)).polyline([(16.5, base), (90, base), (16.5, base - 46)]).close().extrude(12)
    return {'tiller arm': (bar(RX, 0, r, zr - 11, 6, RD['stock_mm'] / 2 + .05), ALU, AL),
            'servo horn': (bar(ax, sy, sy + horn, zr - 11, 6, 3), ALU, AL),
            'rudder push rod': (cq.Workplane('YZ', origin=(RX - 8, r, zr)).circle(2.5).extrude(ax - RX + 16)
                                .union(cq.Workplane('XY', origin=(RX, r, zr - 5)).circle(5).extrude(9)).union(cq.Workplane('XY', origin=(ax, r, zr - 5)).circle(5).extrude(9)), STEEL, SS),
            'push rod bellows': (cq.Workplane('YZ', origin=(-32, r, zr)).circle(10).circle(6).extrude(31.8), BLACK, SIL),
            'rudder servo': (box_at((SV['l_mm'], SV['w_mm'], SV['h_mm']), (sx, sy, sz)), BLACK, SV['mass_kg']),
            'servo shelf': (shelf.union(web), WOOD, THICK_D)}


def trim_tab():
    """Tab in its own axes: flat plate aft of x 0, flange up, thickness forward faces on x 0."""
    tb = ST['trim_tab']
    t = tb['thick_mm']
    return (cq.Workplane('XY').box(tb['chord_mm'], tb['span_mm'], t).translate((-tb['chord_mm'] / 2, 0, t / 2))
            .union(cq.Workplane('XY').box(t, tb['span_mm'], tb['flange_mm']).translate((-t / 2, 0, tb['flange_mm'] / 2)))
            .cut(cq.Workplane('YZ', origin=(-5, 0, 14)).pushPoints([(-50, 0), (0, 0), (50, 0)]).circle(2.25).extrude(10)))


def tab_shim(angle=None):
    """Wedge between transom and tab flange, thick edge up: the flange top moves aft, so the aft edge of the tab goes down."""
    tb = ST['trim_tab']
    a, h, m = np.tan(np.radians(tb['angle_deg'] if angle is None else angle)), tb['flange_mm'], tb['shim_min_mm']
    return cq.Workplane('XZ', origin=(0, tb['span_mm'] / 2, 0)).polyline([(0, 0), (0, h), (-m - h * a, h), (-m, 0)]).close().extrude(tb['span_mm']).cut(
        cq.Workplane('YZ', origin=(-8, 0, 14)).pushPoints([(-50, 0), (0, 0), (50, 0)]).circle(2.25).extrude(16))


# ------------------------------------------------------------------ tow point, hatch, hoses
def bow_frame():
    """Point on the keel line, unit vector along it, unit vector up into the boat (x, z)."""
    x = Y['bow_eye'][0]
    for _ in range(30):                               # foot of the square line from the tube axis to the keel
        m = (AT(CUR[0], x + 5, 2) - AT(CUR[0], x - 5, 2)) / 10
        x = Y['bow_eye'][0] + C['bow_eye']['tube_up_mm'] * m / np.hypot(1, m)
    z, m = AT(CUR[0], x, 2), (AT(CUR[0], x + 5, 2) - AT(CUR[0], x - 5, 2)) / 10
    t = np.array([1, m]) / np.hypot(1, m)
    return np.array([x, z]), t, np.array([-t[1], t[0]])


def _bow_box(t0, t1, w, n0, n1):
    o, t, n = bow_frame()
    l, c = t1 - t0, o + n * (n0 + n1) / 2 + t * (t0 + t1) / 2
    return cq.Workplane('XY').box(l, w, n1 - n0).rotate((0, 0, 0), (0, 1, 0), -np.degrees(np.arctan2(t[1], t[0]))).translate((c[0], 0, c[1]))


def tow_point():
    """Tube glassed in across the bow through a birch plywood block, a spliced rope strop through it and a ring on the centreline. Returns tube, block, strop, ring, hole."""
    e = C['bow_eye']
    o, t, n = bow_frame()
    c = o + n * e['tube_up_mm']
    rod = lambda d, half: cq.Workplane('XZ', origin=(c[0], half, c[1])).circle(d / 2).extrude(2 * half)
    outside = cq.Workplane(obj=hull_solid())
    tube_ = rod(e['tube_od_mm'], 90).intersect(outside).cut(rod(e['tube_id_mm'], 95))
    hole = rod(e['tube_od_mm'] + .3, 95)
    block = _bow_box(e['block_ahead_mm'] - e['block_mm'][0], e['block_ahead_mm'], e['block_mm'][1], 0, e['block_mm'][2]).intersect(cq.Workplane(obj=hull_solid(PLY + .8, 2170))).cut(hole)
    y = AT(CUR[1], c[0], 1) * (c[1] - AT(CUR[0], c[0], 2)) / (AT(CUR[1], c[0], 2) - AT(CUR[0], c[0], 2)) + e['rope_mm']      # just outside the skin
    d = np.array([.80, -.60])                         # the strop hangs forward and down
    a = c + d * 62
    strop, _ = hose([(c[0], -y, c[1]), (c[0], y, c[1])], e['rope_mm'], 0)
    for sg in (1, -1):
        s, _ = hose([(c[0], sg * y, c[1]), (a[0], 0, a[1])], e['rope_mm'], 0)
        strop = strop.union(s).union(cq.Workplane('XY').sphere(e['rope_mm'] / 2).translate((c[0], sg * y, c[1])))
    strop = strop.union(cq.Workplane('XY').sphere(e['rope_mm'] / 2).translate((a[0], 0, a[1])))
    ri, w = e['ring_mm']
    m = a + d * (ri / 2 - e['rope_mm'] / 2 - 1)
    ring_ = cq.Workplane(obj=cq.Solid.makeTorus(ri / 2 + w / 2, w / 2, cq.Vector(m[0], 0, m[1]), cq.Vector(0, 1, 0)))
    return tube_, block, strop, ring_, hole


def hose(pts, od, idm):
    """Round hose along straight legs with ball corners. Returns shape and length [mm]."""
    w, n = None, 0
    P = [cq.Vector(*map(float, p)) for p in pts]
    for a, b in zip(P, P[1:]):
        d = b - a
        s = cq.Workplane(obj=cq.Solid.makeCylinder(od / 2, d.Length, a, d))
        w = s if w is None else w.union(s)
        n += d.Length
    for p in P[1:-1]: w = w.union(cq.Workplane('XY').sphere(od / 2).translate(p.toTuple()))
    return w, n


def ring(l, w, t, z, h, cx, r=0):
    """Rectangular ring round an inside opening l x w, wall t."""
    a = cq.Workplane('XY', origin=(cx, 0, z)).rect(l + 2 * t, w + 2 * t).extrude(h)
    if r: a = a.edges('|Z').fillet(r)
    return a.cut(cq.Workplane('XY', origin=(cx, 0, z - 1)).rect(l, w).extrude(h + 2))


def power_box_mass():
    """Mass and centre from pep/electrical/packaging.yaml: case at its middle, each item where it is packed."""
    k = yaml.safe_load((ROOT / 'pep/electrical/packaging.yaml').read_text())['boxes']['power_box']
    li, wi, hi = k['inside']
    c = np.array(Y['power_box'], float)
    m = [(k['empty_kg'], c)]
    for q in k['items'].values():
        x, y, l, w, h = q['at']
        m.append((q['kg'], c + [x + l / 2 - li / 2, y + w / 2 - wi / 2, -hi / 2 + h / 2]))
    t = sum(a for a, _ in m)
    return t, tuple(sum(a * b for a, b in m) / t)


# ------------------------------------------------------------------ the boat
def build():
    a = Assembly('monongahela')
    vol = lambda w: sum(q.Volume() for q in w.vals()) * 1e-9 if isinstance(w, cq.Workplane) else w.Volume() * 1e-9
    add = lambda n, w, col, rho, g='structure', **k: a.add(n, w, col, vol(w) * rho, group=g, **k)
    lam = ST['laminate']
    skin_d = lam['ply_kg_m3'] + lam['coating_kg_m2'] / (PLY / MM)                   # ply plus glass, resin and paint per area
    inner = cq.Workplane(obj=hull_solid(PLY, 2170))
    fr = {}

    # hose routes, needed for the holes
    ho, y0 = C['hose'], COOL_R * np.sin(np.pi / 4)
    q = np.array(placed(cyl(1, 1, PLATE_S - 20).translate((0, 0, -y0))).Center().toTuple())
    tail = lambda y: (q[0] + 1, y, q[2])
    ex, ey, ez = Y['esc']
    scx, scy = Y['scoop']
    ox, oy, oz = Y['cooling_outlet']
    ep = C['esc']['plate_mm']
    pz = ez - C['esc']['h_mm'] / 2 - ep[2] / 2
    h1, l1 = hose([(scx, scy, 45), (scx, scy, 128), (600, -20, 134), (655, -y0, 120), (700, -y0, 104), (712, -y0, 50), tail(-y0)], ho['cooling_od_mm'], 0)
    h2, l2 = hose([tail(y0), (710, y0 + 2, 50), (700, 32, 104), (700, 112, 104), (704, 112, pz), (ex - ep[0] / 2 - 1, 112, pz)], ho['cooling_od_mm'], 0)
    h3, l3 = hose([(ex - ep[0] / 2 - 1, 138, pz), (704, 138, pz), (704, 138, 150), (420, 128, 190), (250, 40, 230), (208, 16, 292), (192, 16, 292), (186, 96, 262), (150, 112, 260), (40, oy, oz), (22, oy, oz)], ho['cooling_od_mm'], 0)
    bx, by, bz = Y['bilge_pump']
    qx, qy, qz = Y['bilge_outlet']
    h4, l4 = hose([(bx + 15, by - 15, bz + C['bilge_pump']['h_mm'] / 2 - 3), (bx + 15, by - 15, 160), (212, -34, 215), (201, -34, 280), (201, -100, 280), (225, -185, 256), (qx, -215, qz), (qx, -side_y(qx, qz, 24), qz)], ho['bilge_od_mm'], 0)
    side_hole = cq.Workplane('XZ', origin=(qx, -180, qz)).circle(15).extrude(140)

    # hull
    shell = cq.Workplane(obj=hull_solid()).cut(inner)
    shell = shell.cut(cq.Workplane(obj=placed(cyl(C['shaft']['tube_od_mm'] + .6, 300, 380)))).cut(strut_slots(.4)).cut(side_hole)
    shell = shell.cut(cq.Workplane('XY', origin=(scx, scy, -5)).circle(3.8).extrude(60))
    t_tube, block, strop, t_ring, hole = tow_point()
    shell = shell.cut(hole)
    a.add('hull shell', shell, NAVY, vol(shell) * skin_d + lam['seams_kg'], group='hull')
    if ST['strakes']['fitted']:
        for sg, n in ((1, 'port'), (-1, 'stbd')): add(f'spray strake {n}', strake(sg), GOLD, ST['strakes']['kg_m3'], 'hull')
    o = transom_outline()
    rod_hole = cq.Workplane('YZ', origin=(-5, SV['tiller_r_mm'], C['servo']['pushrod_z_mm'])).circle(7).extrude(40)
    out_hole = cq.Workplane('YZ', origin=(-5, oy, oz)).circle(4).extrude(40)
    bolts = cq.Workplane('YZ', origin=(-5, 0, 0)).pushPoints([(sg * y, z) for y, z in BK['bolts_yz_mm'] for sg in (1, -1)]).circle(3.25).extrude(40)
    add('transom', plate_from(o, [], 0, PLY).cut(rod_hole).cut(out_hole).cut(bolts), NAVY, ST['inside_ply_kg_m3']['transom'], 'hull')
    fr['transom'] = (o, None)
    strips = {n: sheer_strip(sg) for sg, n in ((1, 'port'), (-1, 'stbd'))}
    for n, w in strips.items(): add(f'sheer strip {n}', w, PINE, PINE_D, 'hull')

    # deck: long hatch opening, coaming stands in it
    (hx0, hx1), hw, ch, hc = ST['hatch_x_mm'], ST['hatch_w_mm'], ST['coaming_mm'], ST['hatch_cover']
    hl, hm, lg = hx1 - hx0, (hx0 + hx1) / 2, ST['coaming_ledge_mm']
    prof = [(p[0] * MM, p[1] * MM) for p in CUR[2][::8]]
    deck = cq.Workplane('XY', origin=(0, 0, DEPTH)).polyline(prof + [(x, -y) for x, y in prof[::-1]][1:]).close().extrude(PLY)
    ip = ST['inspection_plate']
    drill = lambda x, y, d: cq.Workplane('XY', origin=(x, y, DEPTH - 20)).circle(d / 2).extrude(40)
    deck = deck.cut(cq.Workplane('XY').box(hl + 2 * PLY, hw + 2 * PLY, 60).translate((hm, 0, DEPTH))).cut(drill(ip['x_mm'], 0, ip['opening_mm']))
    add('deck', deck, WHITE, skin_d, 'hull')
    add('hatch coaming', ring(hl, hw, PLY, DEPTH, ch, hm), WHITE, THIN_D, 'hull')
    add('coaming ledge', ring(hl + 2 * PLY, hw + 2 * PLY, lg, DEPTH + ch - lg, lg, hm), PINE, PINE_D, 'hull')
    add('hatch seal', ring(hl + 2, hw + 2, 9.5, DEPTH + ch, hc['gap_mm'], hm), BLACK, 200, 'lid')
    zl, ov = DEPTH + ch + hc['gap_mm'], hc['overhang_mm']
    lid = cq.Workplane('XY', origin=(hm, 0, zl)).rect(hl + 2 * ov, hw + 2 * ov).extrude(PLY).edges('|Z').fillet(18)
    lid = lid.union(ring(hl + 2 * ov - 2 * PLY, hw + 2 * ov - 2 * PLY, PLY, zl - hc['skirt_mm'], hc['skirt_mm'], hm).edges('|Z').edges('<X or >X').chamfer(1))
    add('hatch cover', lid, GOLD, hc['ply_kg_m3'], 'lid')
    sw, sh = hc['stiffener_mm']
    s = None
    for x in hc['stiffener_x_mm']:
        w = box_at((sw, hw - 12, sh), (x, 0, zl - sh / 2))
        s = w if s is None else s.union(w)
    add('hatch cover stiffeners', s, PINE, PINE_D, 'lid')
    s = None
    for x in ST['latches']['x_mm']:
        for sg in (1, -1):
            w = box_at((30, 9, 42), (x, sg * (hw / 2 + ov + 4.7), DEPTH + PLY + 21.5))
            s = w if s is None else s.union(w)
    a.add('hatch latches', s, STEEL, 2 * len(ST['latches']['x_mm']) * ST['latches']['mass_kg'], group='lid')
    dbl = ST['foredeck_doubler']
    xs = np.linspace(*dbl['x_mm'], 14)
    e = [(x, min(side_y(x, DEPTH - ST['sheer_strip']['h_mm'], PLY + .4) - ST['sheer_strip']['w_mm'] - .5, 150)) for x in xs]
    w = cq.Workplane('XY', origin=(0, 0, DEPTH - dbl['thick_mm'])).polyline(e + [(x, -y) for x, y in e[::-1]]).close().extrude(dbl['thick_mm']).cut(drill(ip['x_mm'], 0, ip['opening_mm']))
    add('foredeck doubler', w, WOOD, THIN_D)
    a.add('inspection plate', cq.Workplane('XY', origin=(ip['x_mm'], 0, DEPTH + PLY)).circle(ip['flange_mm'] / 2).extrude(5)
          .union(cq.Workplane('XY', origin=(ip['x_mm'], 0, DEPTH - 14)).circle(ip['opening_mm'] / 2 - .5).extrude(20)).cut(cq.Workplane('XY', origin=(ip['x_mm'], 0, DEPTH - 15)).circle(48).extrude(17)),
          BLACK, ip['mass_kg'], group='hull')

    # frames, webs, beds, bearers
    for f in ST['frames']:
        o, h = frame_outline(f)
        add(f['name'], plate_from(o, h, f['x'] * MM - PLY / 2, PLY), WOOD, THIN_D)
        fr[f['name']] = (o, h)
    o = pad_outline()
    add('transom doubler', plate_from(o, [], PLY, ST['transom_mm']).cut(rod_hole).cut(bolts), WOOD, THICK_D)
    fr['transom doubler'] = (o, None)
    x0, x1 = ST['strut_floor']['x_mm']
    o = strut_web_outline()
    add('strut web', plate_from(o, [strut_web_drain()], x0, x1 - x0), WOOD, THICK_D)
    add('strut web filler', strut_filler(), FOAM, ST['strut_filler']['kg_m3'])
    fr['strut web'] = (o, [strut_web_drain()])
    o, h = thrust_web_outline()
    web = plate_from(o, [h], WEB_S, ST['thrust_web']['thick_mm']).faces('<X').workplane(origin=(0, 0, 0)).rect(*TB['bolts_mm'], forConstruction=True).vertices().hole(5.3)
    add('thrust web', cq.Workplane(obj=placed(web)), WOOD, THICK_D)
    fr['thrust web'] = (o, [h])
    w = ST['motor_web']
    o = section_outline(sum(w['x_mm']) / 2 / MM, w['top_mm'], w['width_mm'] / 2)
    add('motor web', plate_from(o, [], w['x_mm'][0], w['x_mm'][1] - w['x_mm'][0]), WOOD, THICK_D)
    fr['motor web'] = (o, None)
    for sg, n in ((1, 'port'), (-1, 'stbd')): add(f'engine bed {n}', engine_bed(sg), WOOD, THICK_D)
    s = None
    for b in ST['bearers']:
        w = bearer(*b)
        s = w if s is None else s.union(w)
    add('bearers', s, WOOD, THICK_D)

    # foam, three lengths a side
    fo = ST['side_foam']
    core = cq.Workplane(obj=hull_solid(PLY + 1, 2170))
    cuts = [fo['x_mm'][0] - fo['gap_mm']] + [f['x'] * MM for f in ST['frames'][:2]] + [fo['x_mm'][1] + fo['gap_mm']]
    top = DEPTH - .5
    for sg, n in ((1, 'port'), (-1, 'stbd')):
        for i, (c0, c1) in enumerate(zip(cuts, cuts[1:])):
            c0, c1 = c0 + fo['gap_mm'], c1 - fo['gap_mm']
            s = box_at((c1 - c0, 200, top - fo['z_bottom_mm']), ((c0 + c1) / 2, sg * (fo['y_in_mm'] + 100), (top + fo['z_bottom_mm']) / 2)).intersect(core).cut(strips[n])
            if n == 'stbd' and i == 1: s = s.cut(h4).cut(side_hole)
            add(f'side flotation foam {n} {i + 1}', s, FOAM, fo['kg_m3'], 'foam')

    # trim tabs on the transom, 5 % beam chord, set on the bottom plane either side of the shaft
    tb = ST['trim_tab']
    for sg, n in ((1, 'port'), (-1, 'stbd')):
        ym = tb['inner_mm'] + tb['span_mm'] / 2 * np.cos(L.BETA)
        put = lambda w: w.rotate((0, 0, 0), (1, 0, 0), sg * np.degrees(L.BETA)).translate((-.2, sg * ym, ym * TANB + .5))
        tab = put(trim_tab().rotate((0, 0, 0), (0, 1, 0), -tb['angle_deg']).translate((-tb['shim_min_mm'] - .05, 0, 0)))
        assert tb['angle_deg'] == 0 or min(v.toTuple()[2] for v in trim_tab().rotate((0, 0, 0), (0, 1, 0), -tb['angle_deg']).vertices().vals()) < -.1, 'the tab must bend down'
        add(f'trim tab {n}', tab, ALU, AL, 'drive')
        add(f'trim tab shim {n}', put(tab_shim()), BLACK, ASA, 'drive')

    # drive line
    dr = lambda n, w, col, rho: add(n, cq.Workplane(obj=placed(w)), col, rho, 'drive')
    dr('propeller', propeller(), GOLD, AL)
    dr('shear pin', shear_pin(), BRASS, BR)
    dr('shaft', shaft().cut(shear_pin()), STEEL, PH17)
    dr('propeller nut cone', cone(), ALU, AL)
    hs = C['hub_sleeve']
    dr('hub sleeve', cyl(hs['od_mm'], hs['len_mm'], HUB_FWD, hs['bore_mm']), POLY, 1410)
    add('shaft strut', strut(), STEEL, STR[STR['version']]['kg_m3'], 'drive')
    for sg, n in ((1, 'port'), (-1, 'stbd')): add(f'strut knee {n}', strut_knee(sg), WOOD, ST['strut_knee']['kg_m3'])
    dr('strut bush', bush(STR['barrel_s_mm'][0]), POLY, POLYMER)
    dr('stern tube', tube(), STEEL, SS)
    dr('stern tube bush aft', bush(TUBE_S), POLY, POLYMER)
    dr('stern tube bush fwd', cyl(BUSH['od_mm'], BUSH['len_mm'] - BUSH['flange_mm'], TUBE_END - BUSH['len_mm'] + BUSH['flange_mm'], SD), POLY, POLYMER)    # flange cut off: the seal housing sits there
    dr('seal housing', seal_housing(), ALU, AL)
    dr('shaft seal', shaft_seal(), BLACK, 1800)
    dr('thrust bearing block', thrust_block(), ALU, AL)
    w, h = TB['block_mm'][1:]
    dr('bearing cover', cq.Workplane('YZ', origin=(BLOCK_S - TB['cover_mm'], 0, 0)).rect(w, h).circle(10).extrude(TB['cover_mm']).faces('<X').workplane(origin=(0, 0, 0)).rect(*TB['bolts_mm'], forConstruction=True).vertices().hole(5.3), ALU, AL)
    a.add('thrust bearings', placed(bearings()), STEEL, 2 * TB['bearing_kg'], group='drive')
    dr('shaft collar aft', collar(COLLAR_AFT), STEEL, SS)
    dr('shaft collar fwd', collar(COLLAR_FWD), STEEL, SS)
    for n, w in zip(('aft', 'fwd'), spacers()): dr(f'bearing spacer {n}', w, ALU, AL)
    a.add('coupling', placed(coupling()), RED, CP['mass_kg'], group='drive')
    a.add('motor', placed(motor()), BLACK, C['motor']['mass_kg'], group='drive', com=tuple(along(SM)))
    dr('motor mount plate', motor_plate(), ALU, AL)
    for sg, n in ((1, 'port'), (-1, 'stbd')): dr(f'motor plate angle {n}', plate_angle(sg), ALU, AL)
    w = cooling_tube()
    a.add('cooling tube', placed(w), BRASS, vol(w) * (1 - (MNT['tube_bore_mm'] / MNT['tube_mm']) ** 2) * CU, group='drive')

    # steering
    add('rudder', rudder_blade(), ALU, AL, 'steering')
    add('rudder stock', rudder_stock(), STEEL, PH17, 'steering')
    add('rudder bracket', bracket(), ALU, AL, 'steering')
    add('rudder bushes', rudder_bushes(), POLY, POLYMER, 'steering')
    add('rudder backing plate', backing_plate(), ALU, AL, 'steering')
    for n, (w, col, rho) in steering().items():
        a.add(n, w, col, rho if n == 'rudder servo' else vol(w) * rho, group='steering')

    # energy, electronics, payload
    b = C['battery']
    for i, pos in enumerate(Y['battery']): a.add(f'battery 6S pack {i + 1}', box_at((b['l_mm'], b['w_mm'], b['h_mm']), pos, 5), (.10, .35, .62), b['mass_kg'], group='electrical')
    p1, p2 = (np.array(p, float) for p in Y['battery'])
    zt = p1[2] - b['h_mm'] / 2 - 3
    add('battery tray', battery_tray().translate((p1[0], p1[1], zt)), WOOD, THIN_D)
    add('battery spacer', box_at((b['l_mm'] - 20, b['w_mm'] - 10, 2), (p1[0], p1[1], (p1[2] + p2[2]) / 2)), BLACK, 200)      # soft foam between the packs
    pl = C['payload_block']
    for i, pos in enumerate(Y['payload']):
        a.add(f'payload block {i + 1} (15 lb)', box_at((pl['l_mm'], pl['w_mm'], pl['h_mm']), pos, 4), GREEN, pl['mass_kg'], group='payload')
        add(f'payload tray {i + 1}', payload_tray().translate((pos[0], pos[1], pos[2] - pl['h_mm'] / 2 - C['payload_tray']['base_mm'] - .1)), BLACK, ASA * .7, 'payload')     # printed, 70 % of solid
    c = C['esc']
    a.add('esc', box_at((c['l_mm'], c['w_mm'], c['h_mm']), Y['esc'], 6), BLACK, c['mass_kg'], group='electrical')
    add('esc cooling plate', box_at(ep, (ex, ey, pz - .02)), ALU, AL, 'electrical')
    c = C['power_box']
    m, com = power_box_mass()
    a.add('power box', box_at((c['l_mm'], c['w_mm'], c['h_mm']), Y['power_box'], 6), (.30, .33, .37), m, group='electrical', com=com)
    for lp in ST['straps']['loops']:
        w, n = strap(lp)
        a.add(f'strap {lp[0]}', w, RED, n / 1000 * ST['straps']['kg_m'] + ST['straps']['buckle_kg'], group='electrical' if lp[0][0] != 'p' or lp[0] == 'packs' else 'payload')
    c = C['fan']
    a.add('cooling fan', box_at((c['thick_mm'], c['size_mm'], c['size_mm']), Y['fan']).cut(cq.Workplane('YZ', origin=(Y['fan'][0] - 20, Y['fan'][1], Y['fan'][2])).circle(37).extrude(40))
          .union(cq.Workplane('YZ', origin=(Y['fan'][0] - 10, Y['fan'][1], Y['fan'][2])).circle(20).extrude(20)).union(box_at((4, 78, 8), Y['fan'])), BLACK, c['mass_kg'], group='electrical')
    c = C['bilge_pump']
    a.add('bilge pump', cq.Workplane('XY', origin=(bx, by, bz - c['h_mm'] / 2)).circle(c['dia_mm'] / 2).extrude(c['h_mm']), (.2, .4, .75), c['mass_kg'], group='electrical')
    lin = lambda od, idm: np.pi / 4 * (od ** 2 - idm ** 2) * 1e-9 * SIL
    s = h1.union(h2).union(h3)
    a.add('cooling hoses', s, HOSE, (l1 + l2 + l3) * lin(ho['cooling_od_mm'], ho['cooling_id_mm']), group='drive')
    a.add('bilge hose', h4, HOSE, l4 / 1000 * ho['bilge_kg_m'], group='electrical')
    s = cq.Workplane('XY', origin=(scx, scy, -10 + abs(scy) * TANB)).circle(3.175).extrude(44 - abs(scy) * TANB + 10)
    s = s.cut(box_at((12, 12, 8), (scx + 6, scy, abs(scy) * TANB - 9))).union(cq.Workplane('YZ', origin=(-16, oy, oz)).circle(3.175).extrude(37.5))
    a.add('cooling scoop and outlet', s, BRASS, vol(s) * (1 - (MNT['tube_bore_mm'] / MNT['tube_mm']) ** 2) * CU + .02, group='drive')       # plus two washer plates

    # deck fittings
    dz = DEPTH + PLY
    sx, sy = Y['estop']
    a.add('emergency stop button', cq.Workplane('XY', origin=(sx, sy, dz)).circle(30).extrude(22).faces('>Z').workplane().circle(20).extrude(22), RED, C['estop']['mass_kg'], group='safety')
    sx, sy = Y['disconnect']
    a.add('main disconnect switch', cq.Workplane('XY', origin=(sx, sy, dz)).rect(68, 68).extrude(24).faces('>Z').workplane().rect(52, 16).extrude(18), RED, C['disconnect']['mass_kg'], group='safety')
    sx, sy = Y['operator_panel']
    w = None
    for k, (y, d_) in C['operator_panel']['holes_yd_mm'].items():
        q = cq.Workplane('XY', origin=(sx, sy + y, dz)).circle(d_ / 2 + 2).extrude(10)
        w = q if w is None else w.union(q)
    a.add('reset button, lamps, buzzer', w, GOLD, C['operator_panel']['mass_kg'], group='safety')
    sx, sy = Y['switch_12v']
    a.add('12 V switch', cq.Workplane('XY', origin=(sx, sy, dz)).circle(C['switch_12v']['dia_mm'] / 2).extrude(8).faces('>Z').workplane().circle(3).extrude(16), RED, C['switch_12v']['mass_kg'], group='safety')
    sx, sy = Y['mast']
    mast = cq.Workplane('XY', origin=(sx, sy, dz)).circle(26).extrude(6).faces('>Z').workplane().circle(8).extrude(210)
    a.add('GNSS and compass mast', mast.union(cq.Workplane('XY', origin=(sx, sy, dz + 216)).circle(34).extrude(16).edges('>Z').fillet(6)), WHITE, C['mast']['mass_kg'], group='electrical')
    a.add('kill link antenna', cq.Workplane('XY', origin=(sx - 70, sy + 60, dz)).circle(5).extrude(180), BLACK, .04, group='safety')
    a.add('status light', cq.Workplane('XY', origin=(sx - 70, sy - 60, dz)).circle(16).extrude(70), (.2, .85, .35), .10, group='safety')
    add('bow cross tube', t_tube, STEEL, SS, 'safety')
    add('bow block', block, WOOD, BIRCH, 'safety')
    add('tow strop', strop, WHITE, 800, 'safety')
    add('tow ring', t_ring, STEEL, SS, 'safety')
    sm = np.array(list(D['small_items'].values()), float)
    a.add('wiring and fasteners', cq.Workplane('XY').box(1, 1, 1).translate(tuple(Y['wiring_cg'])), BLACK, sm[:, 0].sum(), group='', com=tuple((sm[:, :1] * sm[:, 1:]).sum(0) / sm[:, 0].sum()))
    return a, fr


# ------------------------------------------------------------------ cut files
def panels():
    """Flat outlines of the bottom and side panels [mm], with the arc length along both edges."""
    out = {}
    for n, p in L.panels().items():
        a, b, pa, pb = (p[k] * MM for k in ('fa', 'fb', 'pa', 'pb'))
        arc = lambda q: np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        out[n] = dict(a=a, b=b, pa=pa, pb=pb, sa=arc(a), sb=arc(b), loop=np.r_[a, b[::-1]])
    return out


def inset_holes(edge, arc, inner, pitch=100, first=50, inset=8):
    """Stitch holes at equal distances along the seam, so the two panels match hole for hole. inner: +1 when the panel lies on the left of the edge."""
    s = np.r_[first:arc[-1] - 25:pitch]
    at = lambda q: np.c_[np.interp(q, arc, edge[:, 0]), np.interp(q, arc, edge[:, 1])]
    d = at(s + 2) - at(s)
    d /= np.linalg.norm(d, axis=1)[:, None]
    return at(s) + np.c_[-d[:, 1], d[:, 0]] * inset * inner


def station_line(p, x, n=25):
    """Where the plane x [mm from transom] crosses a flat panel: points from edge a to edge b."""
    out = []
    for u in np.linspace(0, 1, n):
        q, f = p['pa'] + (p['pb'] - p['pa']) * u, p['a'] + (p['b'] - p['a']) * u
        out.append((np.interp(x, q[:, 0], f[:, 0]), np.interp(x, q[:, 0], f[:, 1])))
    return np.array(out)


def cut_files(fr):
    """Hull panels on one plywood sheet, frames and webs, deck and hatch, as DXF at 1:1 mm. The nested layout for both sheets is in pep/drawings/dxf."""
    lay = {'CUT': [('poly', [(0, 0), (2440, 0), (2440, 1220), (0, 1220)], True)], 'ENGRAVE': [], 'DRILL': []}
    y = 15.0
    for n, p in panels().items():
        lo = p['loop'].min(0)
        w = (p['loop'] - lo)[:, 1].max()
        for i, side in enumerate(('STBD', 'PORT')):
            put = lambda q: (np.asarray(q) - lo) * [1, 1 - 2 * i] + [15, y + i * w]
            lay['CUT'].append(('poly', put(p['loop']), True))
            lay['ENGRAVE'].append(('text', (300, y + w / 2), f'{n.upper()} {side}  transom <- -> bow', 18))
            for f in ST['frames']: lay['ENGRAVE'].append(('poly', put(station_line(p, f['x'] * MM)), False))
            for h in [inset_holes(p['a'], p['sa'], 1)] + ([inset_holes(p['b'], p['sb'], -1)] if n == 'bottom' else []):       # the deck is glued to the sheer, no stitches there
                lay['DRILL'] += [('circle', tuple(q), 1.0) for q in put(h)]
            y += w + 14
    dxf_polylines(OUT / 'dxf/panels_4x8_sheet.dxf', lay)
    k, x0 = {'CUT': [], 'ENGRAVE': []}, 20
    for n, (q, h) in fr.items():
        o = np.array([x0, 20]) - q.min(0)
        k['CUT'] += [('poly', r + o, True) for r in [q, *(h or [])]]
        k['ENGRAVE'].append(('text', (x0 + 40, 20 + np.ptp(q[:, 1]) * .8), n.upper(), 12))
        x0 += np.ptp(q[:, 0]) + 20
    dxf_polylines(OUT / 'dxf/frames_and_transom.dxf', k)
    prof = np.array([(p[0] * MM, p[1] * MM) for p in CUR[2][::8]])
    (hx0, hx1), hw, ov, ip = ST['hatch_x_mm'], ST['hatch_w_mm'], ST['hatch_cover']['overhang_mm'], ST['inspection_plate']
    rect = lambda x0, x1, w, yc: [(x0, yc - w / 2), (x1, yc - w / 2), (x1, yc + w / 2), (x0, yc + w / 2)]
    dxf_polylines(OUT / 'dxf/deck_and_hatch.dxf', {'CUT': [('poly', np.r_[prof, prof[::-1] * [1, -1]] + [0, 300], True), ('poly', rect(hx0 - PLY, hx1 + PLY, hw + 2 * PLY, 300), True),
                                                            ('circle', (ip['x_mm'], 300), ip['opening_mm'] / 2), ('poly', rect(0, hx1 - hx0 + 2 * ov, hw + 2 * ov, 800), True)]})
    return y


# ------------------------------------------------------------------ checks
_PS = []                                              # parts, sent to each worker process once


def _take(ps): _PS[:] = ps


def _overlap(ij):
    return _PS[ij[0]]['shape'].intersect(_PS[ij[1]]['shape']).Volume() / 1000


def _touches(i, tol=1.2):
    """Does the part meet another one when it is pushed tol [mm] along any axis? The big hull parts are tried last."""
    s, A = _PS[i]['shape'], _PS[i]['shape'].BoundingBox()
    near = []
    for j, p in enumerate(_PS):
        B = p['shape'].BoundingBox()
        if j != i and min(A.xmax - B.xmin, B.xmax - A.xmin, A.ymax - B.ymin, B.ymax - A.ymin, A.zmax - B.zmin, B.zmax - A.zmin) > -tol: near.append((p['name'] in ('hull shell', 'deck', 'propeller'), j))
    for _, j in sorted(near):
        for d in ((0, 0, -tol), (0, 0, tol), (tol, 0, 0), (-tol, 0, 0), (0, tol, 0), (0, -tol, 0)):
            if s.moved(cq.Location(cq.Vector(*d))).intersect(_PS[j]['shape']).Volume() > .1: return True
    return False


def clashes(a, tol=.03):
    """Overlaps above tol [cm3] with their volume, and the parts that touch nothing. Wiring is only a point mass."""
    import multiprocessing as mp
    _PS[:] = [dict(name=p['name'], shape=p['shape']) for p in a.parts if p['name'] != 'wiring and fasteners']
    bb = [p['shape'].BoundingBox() for p in _PS]
    near = lambda A, B: min(A.xmax - B.xmin, B.xmax - A.xmin, A.ymax - B.ymin, B.ymax - A.ymin, A.zmax - B.zmin, B.zmax - A.zmin) > 0
    ij = [(i, j) for i in range(len(_PS)) for j in range(i + 1, len(_PS)) if near(bb[i], bb[j])]
    with mp.get_context('spawn').Pool(4, _take, (_PS,)) as pool:
        v = pool.map(_overlap, ij, chunksize=4)
        t = pool.map(_touches, range(len(_PS)), chunksize=1)
        ins = insertion(a, pool)
    return ins, [(_PS[i]['name'], _PS[j]['name'], round(q, 2)) for (i, j), q in zip(ij, v) if q > tol], [p['name'] for p, ok in zip(_PS, t) if not ok]


def fitting_paths():
    """Parts that go in last or from outside: name, parts that move together, legs of the way OUT from the final place [mm], parts not yet there (or taken off before). Checked in 12 mm steps."""
    d = DIR
    pay = 'payload block '
    return [
        ('strut, up from below', ['shaft strut', 'strut bush'], [(0, 0, -170)], ['shaft', 'propeller', 'shear pin', 'hub sleeve', 'propeller nut cone', 'stern tube', 'rudder']),
        ('shaft, from aft', ['shaft'], [tuple(-d * 800)], ['propeller', 'shear pin', 'hub sleeve', 'rudder', 'shaft seal', 'coupling', 'shaft collar', 'tiller', 'push rod']),
        ('propeller, from aft', ['propeller'], [tuple(-d * 60), (0, 0, -120)], ['rudder', 'shear pin', 'propeller nut cone']),
        ('rudder and stock, up from below', ['rudder', 'rudder stock'], [(0, 0, -300)], ['tiller arm', 'rudder push rod']),
        ('thrust block with bearings', ['thrust bearing block', 'thrust bearings', 'bearing cover'], [tuple(-d * 3), (-320 * np.tan(_t), 0, 320)], ['shaft', 'shaft collar', 'bearing spacer', 'payload', 'hatch', 'cooling hoses', 'strap']),
        ('motor on its plate, with angles', ['motor', 'motor mount plate', 'motor plate angle port', 'motor plate angle stbd', 'cooling tube'], [tuple(d * 16), (0, 0, 330)], ['coupling', 'cooling hoses', 'hatch', 'cooling fan', 'strap']),
        ('battery packs', ['battery 6S pack 1', 'battery 6S pack 2', 'battery spacer'], [(0, 0, 330)], ['hatch', 'strap']),
        ('payload 1', [pay + '1 (15 lb)'], [(0, 0, 330)], ['hatch', 'strap', 'cooling hoses']),
        ('payload 2', [pay + '2 (15 lb)'], [(0, 0, 330)], ['hatch', 'strap', 'cooling hoses']),
        ('payload trays', ['payload tray 1', 'payload tray 2'], [(0, 0, 330)], ['hatch', 'strap', 'cooling hoses', 'payload block']),
        ('power box', ['power box'], [(0, 0, 330)], ['hatch', 'strap']),
        ('controller', ['esc', 'esc cooling plate'], [(0, 0, 330)], ['hatch', 'strap', 'cooling hoses']),
        ('bilge pump', ['bilge pump'], [(0, 0, 330)], ['hatch', 'bilge hose', 'cooling hoses']),
        ('hatch cover', ['hatch cover', 'hatch cover stiffeners'], [(0, 0, 200)], ['hatch latches', 'hatch seal']),
    ]


def _way(q):
    """Largest overlap of part i with part j on the way ds, and where. Part j is first cut down to the space the part sweeps, which makes each step cheap."""
    i, j, ds = q
    s, o = _PS[i]['shape'], _PS[j]['shape']
    A, D_ = s.BoundingBox(), np.array(ds)
    lo, hi = np.array([A.xmin, A.ymin, A.zmin]) + D_.min(0) - 1, np.array([A.xmax, A.ymax, A.zmax]) + D_.max(0) + 1
    o = o.intersect(cq.Solid.makeBox(*map(float, hi - lo), cq.Vector(*map(float, lo))))
    if o.Volume() < 1: return 0, None
    B, best = o.BoundingBox(), (0, None)
    for d in ds:
        if min(A.xmax + d[0] - B.xmin, B.xmax - A.xmin - d[0], A.ymax + d[1] - B.ymin, B.ymax - A.ymin - d[1], A.zmax + d[2] - B.zmin, B.zmax - A.zmin - d[2]) <= 0: continue
        v = s.moved(cq.Location(cq.Vector(*map(float, d)))).intersect(o).Volume() / 1000
        if v > best[0]: best = (round(v, 2), [int(round(x)) for x in d])
    return best


def insertion(a, pool, tol=.03, step=12):
    """Moves each part along its fitting path and looks for clashes on the way. Hatch opening parts named 'hatch coaming' always stay in place."""
    names = [p['name'] for p in _PS]
    bb = [p['shape'].BoundingBox() for p in _PS]
    jobs, tags = [], []
    for title, parts, legs, away in fitting_paths():
        assert all(n in names for n in parts), (title, parts)
        gone = {n for n in names if n != 'hatch coaming' and any(n.startswith(k) for k in away)} | set(parts)
        if 'shaft' in away or 'shaft' in parts: gone -= {n for n in names if n.startswith(('shaft strut', 'shaft seal')) and n not in parts and not any(k in ('shaft seal', 'shaft strut') for k in away)}
        pos, at = [], np.zeros(3)
        for l in legs:
            l = np.array(l, float)
            k = int(np.ceil(np.linalg.norm(l) / step))
            pos += [at + l * i / k for i in range(1, k + 1)]
            at = at + l
        P = np.array(pos)
        for n in parts:
            i = names.index(n)
            A, lo, hi = bb[i], P.min(0), P.max(0)
            for j, m in enumerate(names):
                B = bb[j]
                if m in gone or min(A.xmax + hi[0] - B.xmin, B.xmax - A.xmin - lo[0], A.ymax + hi[1] - B.ymin, B.ymax - A.ymin - lo[1], A.zmax + hi[2] - B.zmin, B.zmax - A.zmin - lo[2]) <= 0: continue
                jobs.append((i, j, [tuple(d) for d in pos])); tags.append([title, n, m])
    out = pool.map(_way, jobs, chunksize=1)
    return dict(paths=[q[0] for q in fitting_paths()], pairs=len(jobs), blocked=[[*k, *v] for k, v in zip(tags, out) if v[0] > tol])


SEALED = ('battery', 'motor', 'payload block')        # solid enough to push water aside when the boat is flooded
FLOODS = ('power box', 'esc', 'bilge pump', 'cooling hoses', 'bilge hose', 'inspection plate', 'main disconnect switch', 'emergency stop button', '12 V switch', 'reset button, lamps, buzzer', 'status light', 'cooling fan', 'rudder servo', 'wiring and fasteners', 'hatch seal', 'hatch latches')


def main():
    a, fr = build()
    a.export(OUT)
    used = cut_files(fr)
    (OUT / 'print').mkdir(exist_ok=True)
    cq.exporters.export(propeller(), str(OUT / 'print/propeller.stl'), tolerance=.03, angularTolerance=.12)
    for n in ('rudder bracket', 'motor mount plate', 'shaft strut', 'rudder', 'thrust bearing block'):
        cq.exporters.export(cq.Workplane(obj=next(p['shape'] for p in a.parts if p['name'] == n)), str(OUT / 'print' / (n.replace(' ', '_') + '.step')))
    rows, tot, cg = a.mass_table()
    from navarch import sections as S, RHO_BRACKISH
    fl = S.float_at(L.stations(), tot, cg[0], cg[2], RHO_BRACKISH)
    h3 = S.float_at(L.stations(), tot, cg[0], cg[2], RHO_BRACKISH, heel=3.0)
    gm = h3['gz'] / np.sin(np.radians(3))
    wl = lambda x: fl['z0'] - x / MM * np.tan(np.radians(fl['trim']))          # waterline height above the keel line
    top = DEPTH + ST['coaming_mm']
    openings = {'hatch edge, aft end': (ST['hatch_x_mm'][0], top, 'open, this is the marked downflooding point'),
                'inspection plate': (ST['inspection_plate']['x_mm'], DEPTH + PLY, 'screwed shut, O-ring'),
                'rudder push rod': (0, C['servo']['pushrod_z_mm'] - 7, 'rubber bellows'),
                'cooling outlet': (0, Y['cooling_outlet'][2] - 3, 'hose; opens to the hull only if it comes off'),
                'bilge outlet': (Y['bilge_outlet'][0], Y['bilge_outlet'][2] - 15, 'hose; opens to the hull only if it comes off')}
    op = {k: dict(above_waterline_m=round(z / MM - wl(x), 3), closed_by=w) for k, (x, z, w) in openings.items()}
    # flooded: only solids push water aside. Boxes, hoses and fittings are taken as full of water
    volume = {p['name']: p['shape'].Volume() * 1e-9 for p in a.parts}
    solid = sum(v for n, v in volume.items() if n not in FLOODS)
    foam = sum(v for n, v in volume.items() if 'foam' in n)
    allow = {frozenset(q[:2]): q[2] for q in ST.get('allowed_overlap') or []}
    ins, hit, alone = ({}, [], []) if '--no-check' in sys.argv else clashes(a)
    grp = {}
    for p in a.parts: grp[p['group'] or 'wiring and small items'] = grp.get(p['group'] or 'wiring and small items', 0) + (p['mass'] or 0)
    alt = {k: round(strut().val().Volume() * 1e-9 * STR[k]['kg_m3'], 3) for k in ('welded', 'bolted')}
    lim = [('all-up mass [kg]', tot, 0, D['mass_kg']['limit']), ('centre of gravity from transom [m]', cg[0], *D['cg_window_m']['x']), ('centre of gravity to port [m]', cg[1], *D['cg_window_m']['y'])]
    over = [f'{n} is {v:.4g}, allowed {lo:g} to {hi:g}' for n, v, lo, hi in lim if not lo <= v <= hi]
    rep = dict(outside_limits=over, all_up_kg=round(tot, 2), without_payload_kg=round(tot - sum(r[1] for r in rows if r[0].startswith('payload block')), 2), lcg_m=round(cg[0], 3), tcg_m=round(cg[1], 4), vcg_m=round(cg[2], 3),
               bbox_mm={k: [round(q) for q in w] for k, w in a.bbox().items()}, static_draft_transom_m=round(fl['z0'], 3), static_trim_deg=round(fl['trim'], 2), gm_m=round(gm, 3),
               static_heel_deg_to_starboard=round(-np.degrees(cg[1] / gm), 2), downflood_height_m=op['hatch edge, aft end']['above_waterline_m'], openings=op,
               flooded_reserve_kg=round(solid * RHO_BRACKISH - tot, 1), foam_volume_l=round(foam * 1000, 1), panel_sheet_used_mm=round(used), strut_version=STR['version'], strut_mass_kg=alt,
               shaft_length_mm=round(SHAFT_FWD - SHAFT_AFT, 1), mass_groups={k: round(w, 2) for k, w in grp.items()}, masses={r[0]: round(r[1], 4) for r in rows},
               centres_mm={r[0]: [round(q * MM) for q in r[2:]] for r in rows})
    rep['interference'] = [h for h in hit if frozenset(h[:2]) not in allow]
    rep['allowed_overlap'] = [[*h, allow[frozenset(h[:2])]] for h in hit if frozenset(h[:2]) in allow]
    rep['unused_allowance'] = [sorted(k) for k in allow if k not in {frozenset(h[:2]) for h in hit}]
    rep['touching_nothing'] = alone
    rep['fitting'] = ins
    OUT.mkdir(exist_ok=True)
    (OUT / 'summary.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: w for k, w in rep.items() if k not in ('centres_mm',)}, indent=1))
    for n, want, have in listed(a):
        if abs(want - have) > max(.03 * have, .006): print(f'design.yaml lists {want} kg for {n}, the model gives {have:.3f}')
    if over: raise SystemExit('Outside the limits: ' + '; '.join(over))


def listed(a):
    """Masses that other studies read from design.yaml, against the model."""
    m = {p['name']: p['mass'] for p in a.parts}
    s = lambda *k: sum(v for n, v in m.items() if n.startswith(k))
    g = lambda d, k='mass_kg': d.get(k) or 0
    yield 'shaft', g(C['shaft']), s('shaft') - s('shaft strut', 'shaft seal', 'shaft collar')
    yield 'stern tube, bushes, seal housing', g(C['shaft'], 'tube_mass_kg'), s('stern tube', 'seal housing', 'shaft seal')
    yield 'strut', g(STR), s('shaft strut', 'strut bush')
    yield 'propeller', g(C['propeller']), m['propeller']
    yield 'motor mount', g(MNT), s('motor mount plate', 'motor plate angle', 'cooling tube')
    yield 'thrust bearing', g(TB), s('thrust bear', 'shaft collar', 'bearing cover', 'bearing spacer')
    yield 'rudder', g(C['rudder']), m['rudder'] + m['rudder stock']
    yield 'rudder bracket', g(BK), s('rudder bracket', 'rudder bush', 'rudder backing')
    yield 'strut floor', g(ST['strut_floor']), m['strut web']
    yield 'power box', g(C['power_box']), m['power box']
    yield 'all_up', D['mass_kg']['all_up'], sum(m.values())


if __name__ == '__main__':
    main()
