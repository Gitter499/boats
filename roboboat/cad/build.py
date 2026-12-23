"""Generate every RoboBoat CAD output from roboboat/design.yaml.   python roboboat/cad/build.py  -> roboboat/cad/out/"""
import json
import sys
from pathlib import Path
import numpy as np
import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'shared/cad'), str(ROOT / 'engineering'), str(ROOT / 'roboboat/cad')]
import lines as L                                                   # noqa: E402
from util import Assembly, loft_sections, dxf_polylines, interference   # noqa: E402

D = L.D
C, Y, S = D['components'], D['layout'], D['structure']
OUT = ROOT / 'roboboat/cad/out'
MM = 1000.0
WHITE, NAVY, GOLD, ALU, BLACK, RED, BLUE, GREY, GREEN = ((.94, .95, .97), (.05, .16, .36), (.95, .72, .12), (.74, .76, .79),
    (.12, .13, .15), (.85, .1, .12), (.1, .4, .75), (.32, .35, .39), (.15, .8, .35))
DZ = L.DEPTH * MM
E20 = S['extrusion_mm']


def hull(dy):
    secs = [[(x * MM, p[0] * MM, p[1] * MM) for p in L.section(x, dy)] for x in np.r_[np.linspace(0, .92, 24) * L.LOA, np.linspace(.935, 1, 8) * L.LOA]]
    return loft_sections(secs)


def ext(length, axis, pos, tall=1):
    """20 mm T-slot, `tall` modules high on edge, simplified with its slots."""
    h = E20 * tall
    w = cq.Workplane('YZ').rect(E20, h).extrude(length)
    slot = lambda y, z, a, b: cq.Workplane('YZ').center(y, z).rect(a, b).extrude(length)
    for s in (1, -1):
        w = w.cut(slot(0, s * (h / 2 - 2.5), 6.2, 5.2))
        for k in range(tall):
            w = w.cut(slot(s * (E20 / 2 - 2.5), (k - (tall - 1) / 2) * E20, 5.2, 6.2))
    if axis == 'y':
        w = w.rotate((0, 0, 0), (0, 0, 1), 90)
    return w.translate(tuple(pos))


def thruster():
    """Ducted thruster, axis +x, with nose cone. The duct is the shroud; there are no guard bars."""
    c = C['thruster']
    r, l = c['dia_mm'] / 2, c['len_mm']
    duct = cq.Workplane('YZ').circle(r).circle(r - 5).extrude(l * .42).translate((-l * .21, 0, 0))
    pod = cq.Workplane('YZ').circle(15).extrude(l * .72).translate((-l * .3, 0, 0)).edges().fillet(9)
    t = duct.union(pod)
    for a in range(3):
        t = t.union(cq.Workplane('XY').box(6, 3, r - 4).translate((-l * .12, 0, (r - 4) / 2 + 2)).rotate((0, 0, 0), (1, 0, 0), 60 + 120 * a))
        blade = cq.Workplane('XY').box(2.2, 15, r - 16).rotate((0, 0, 0), (0, 0, 1), 32).translate((l * .06, 0, (r - 16) / 2 + 11))
        t = t.union(blade.rotate((0, 0, 0), (1, 0, 0), 120 * a))
    return t


def pylon(drop, ang=0.):
    """Printed pylon: 8 mm base plate square to the hull, strut with collar turned by the toe angle, saddle on the duct."""
    r = C['thruster']['dia_mm'] / 2
    base = cq.Workplane('XY').box(78, 56, 8).edges('|Z').fillet(10).translate((0, 0, drop - 4))
    h = drop - r + 3
    strut = cq.Workplane('XY').ellipse(24, 8).extrude(max(h, 4)).translate((0, 0, r - 4))
    col = cq.Workplane('XY', origin=(0, 0, drop - 16)).ellipse(24, 8).workplane(offset=8).ellipse(28, 12).loft()
    p = base.union(strut.union(col).rotate((0, 0, 0), (0, 0, 1), ang))
    for x in (-29, 29):
        for y in (-18, 18):
            p = p.cut(cq.Workplane('XY', origin=(x, y, drop - 20)).circle(2.7).extrude(40))
    return p


def ramp_path(length=False):
    """Ball-centre line (x, z) of the ball ramp from the back of the queue to the lip. length=True: distance from the gate to the lip."""
    r = Y['ball_ramp']
    (xl, _, zl), a, q, R = r['lip'], np.radians(r['slope_deg']), np.radians(r['queue_deg']), r['bend_r']
    arc = [np.array([xl - R * np.sin(t), zl + R * (1 - np.cos(t))]) for t in np.linspace(0, a, 9)]           # level at the lip
    up = r['drop'] - R * (1 - np.cos(a))                                                                    # still to climb to the gate
    bend = [np.array([-R * (np.sin(a) - np.sin(t)), R * (np.cos(t) - np.cos(a))]) for t in np.linspace(a, q, 7)]
    run = (up - bend[-1][1]) / np.sin(a)
    p0 = arc[-1] + run * np.array([-np.cos(a), np.sin(a)])
    pts = arc + [p0 + b for b in bend]
    gate = len(pts) - 1
    pts.append(pts[-1] + (2 * 57 + 50) * np.array([-np.cos(q), np.sin(q)]))
    p = np.array(pts)[::-1]
    if length:
        return float(np.hypot(*np.diff(np.array(pts[:gate + 1]), axis=0).T).sum())
    return p


def ramp_profile(ri=32., t=2.4, up=10.):
    """Open U section (across, up from the ball centre): round bottom that the ball touches, straight sides."""
    c, a = ri - 28.5, np.linspace(np.pi, 2 * np.pi, 13)
    inn, out = np.c_[ri * np.cos(a), c + ri * np.sin(a)], np.c_[(ri + t) * np.cos(a), c + (ri + t) * np.sin(a)]
    return np.r_[[[-ri - t, up]], out, [[ri + t, up], [ri, up]], inn[::-1], [[-ri, up]]]


def build():
    a = Assembly('allegheny')
    hs = L.SEP / 2 * MM
    foam_vol = 0
    for s, n in ((1, 'port'), (-1, 'stbd')):
        h = hull(s * L.SEP / 2)
        foam_vol += h.Volume() * 1e-9
        a.add(f'hull {n}', h, NAVY, h.Volume() * 1e-9 * S['foam_density'] + S['skin_kg_per_hull'], group='hull')
        for i, x in enumerate(S['crossbeam_x_mm']):
            hp = cq.Workplane(obj=h).intersect(cq.Workplane('XY').box(S['hardpoint_l_mm'], 200, 12).translate((x, s * hs, DZ - 6)))
            a.add(f'hardpoint {n} {i + 1}', hp, (.80, .62, .40), hp.val().Volume() * 680e-9, group='hull')
        for x, k in zip(Y['thruster_x'], ('aft', 'fwd')):        # plywood in the hull bottom under each pylon
            zb = float(L.keel(x / MM)) * MM
            hp = cq.Workplane(obj=h).intersect(cq.Workplane('XY').box(160, 62, 24).translate((x, s * hs, zb)))
            a.add(f'bottom hardpoint {k} {n}', hp, (.80, .62, .40), hp.val().Volume() * 680e-9, group='hull')
    z1 = DZ + E20 + 1                                            # crossbeam centre: 20x40 on edge
    for s, n in ((1, 'port'), (-1, 'stbd')):                     # U-bolts round both crossbeams, outboard of the rails
        for i, x in enumerate(S['crossbeam_x_mm']):
            eye = cq.Workplane('XZ', origin=(x, s * Y['tow_eye_y'] + 4, z1)).rect(46, 67).rect(30, 51).extrude(8).edges('|Y').fillet(5)
            a.add(f"tow U-bolt {'fwd' if i else 'aft'} {n}", eye, ALU, .10, group='safety')
    for i, x in enumerate(S['crossbeam_x_mm']):
        a.add(f'crossbeam {i + 1}', ext(S['crossbeam_len_mm'], 'y', (x, -S['crossbeam_len_mm'] / 2, z1), 2), ALU, S['crossbeam_len_mm'] / 1000 * .84, group='frame')
    rx0, rx1 = S['rail_x_mm']
    for s, n in ((1, 'port'), (-1, 'stbd')):
        a.add(f'rail {n}', ext(rx1 - rx0, 'x', (rx0, s * S['rail_y_mm'], z1 + 1.5 * E20)), ALU, (rx1 - rx0) / 1000 * .50, group='frame')
    # thrusters: forward pair toed in, aft pair toed out (X layout) -> matches navarch.allocation_matrix
    t = thruster()
    toe = D['propulsion']['toe_deg']
    for i, x in enumerate(Y['thruster_x']):
        fwd = i == 1
        for s, n in ((1, 'port'), (-1, 'stbd')):
            ang = -s * toe if fwd else s * toe               # +ang turns the thrust axis to port (+y)
            loc = cq.Location(cq.Vector(x, s * hs, -Y['thruster_drop']), cq.Vector(0, 0, 1), ang)
            k = f'{"fwd" if fwd else "aft"} {n}'
            a.add(f'thruster {k}', t, BLACK, C['thruster']['mass_kg'], at=loc, group='drive')
            a.add(f'thruster pylon {k}', pylon(Y['thruster_drop'], ang).translate((x, s * hs, -Y['thruster_drop'])), GOLD, C['thruster_mount']['mass_kg'], group='drive')
            zb = float(L.keel(x / MM)) * MM
            pad = cq.Workplane('XY').box(84, 62, 40).edges('|Z').fillet(10).translate((x, s * hs, 20)).cut(cq.Workplane(obj=hull(s * L.SEP / 2)))
            pad = cq.Workplane(obj=max(pad.val().Solids(), key=lambda q: -q.Center().z)) if len(pad.val().Solids()) > 1 else pad
            a.add(f'pylon pad {k}', pad, GOLD, pad.val().Volume() * 1.1e-6, group='drive')
    # deck-level equipment
    zr = z1 + E20 * 2
    c = C['case']
    tray = cq.Workplane('XY').box(rx1 - rx0 - 60, 2 * S['rail_y_mm'] + 20, 4).translate(((rx0 + rx1) / 2, 0, zr + 2))
    a.add('deck plate', tray, WHITE, .95, group='frame')
    z2 = zr + 4
    cx, cy, _ = Y['case']
    body = cq.Workplane('XY').box(c['l_mm'], c['w_mm'], c['h_mm']).edges('|Z').fillet(18).translate((cx, cy, z2 + c['h_mm'] / 2))
    a.add('electronics case', body, GREY, c['mass_kg'], group='electrical')
    b = C['battery_box']
    bx, by, _ = Y['battery_box']
    a.add('battery box', cq.Workplane('XY').box(b['l_mm'], b['w_mm'], b['h_mm']).edges('|Z').fillet(8).translate((bx, by, z2 + b['h_mm'] / 2)), BLUE, b['mass_kg'], group='electrical')
    q = C['esc']
    for i, (x, y) in enumerate(Y['esc']):
        for s, n in ((1, 'port'), (-1, 'stbd')):
            a.add(f"speed controller {'fwd' if i else 'aft'} {n}", cq.Workplane('XY').box(q['l_mm'], q['w_mm'], q['h_mm']).edges('|Z').fillet(3).translate((x, s * y, z1 + E20 + q['h_mm'] / 2 + .5)),
                  BLACK, q['mass_kg'], group='electrical')
    gx, gy, gz = Y['gnss']
    px, _, pz = Y['camera']
    # camera tripod: two legs from the rails meeting at the camera head, GNSS on its own post
    head = cq.Workplane('XY').box(46, 110, 34).edges('|X').fillet(6).translate((px, 0, pz))
    lens = cq.Workplane('YZ', origin=(px + 23, 0, pz)).circle(11).extrude(8)
    hood = cq.Workplane('XY').box(66, 122, 3).translate((px + 8, 0, pz + 19))
    a.add('camera', head.union(lens).union(hood), BLACK, C['camera']['mass_kg'], group='sensors')
    for s, n in ((1, 'port'), (-1, 'stbd')):
        p0, p1 = np.array([px, s * S['rail_y_mm'], z2]), np.array([px, s * 30, pz - 17])
        d = p1 - p0
        leg = cq.Solid.makeCylinder(8, float(np.linalg.norm(d)), cq.Vector(*p0), cq.Vector(*d))
        a.add(f'camera mast leg {n}', leg, ALU, C['mast']['mass_kg'] / 5, group='sensors')
        p0, p1 = np.array([S['crossbeam_x_mm'][1], s * S['rail_y_mm'], z2]), np.array([px + 20, s * 27, pz - 17])
        d = p1 - p0
        a.add(f'camera mast brace {n}', cq.Solid.makeCylinder(8, float(np.linalg.norm(d)), cq.Vector(*p0), cq.Vector(*d)), ALU, C['mast']['mass_kg'] / 5, group='sensors')
    a.add('post cross bar', ext(2 * S['rail_y_mm'] + 90, 'y', (gx, -S['rail_y_mm'] - 45, z2 + E20 / 2)), ALU, .215, group='sensors')      # both posts and the red button stand on it
    a.add('GNSS post', cq.Workplane('XY', origin=(gx, gy, z2 + E20)).circle(8).extrude(gz - z2 - E20), ALU, C['mast']['mass_kg'] / 5, group='sensors')
    a.add('GNSS and compass', cq.Workplane('XY', origin=(gx, gy, gz)).circle(34).extrude(16).edges('>Z').fillet(6), WHITE, C['gnss']['mass_kg'], group='sensors')
    lx, ly, lz = Y['light']
    a.add('status light', cq.Workplane('XY', origin=(lx, ly, z2 + E20)).circle(6).extrude(310).faces('>Z').workplane().circle(18).extrude(80), GREEN, C['light']['mass_kg'], group='safety')
    ex, ey, _ = Y['estop']
    a.add('emergency stop button', cq.Workplane('XY', origin=(ex, ey, z2 + E20)).rect(70, 70).extrude(70).faces('>Z').workplane().circle(20).extrude(24), RED, C['estop']['mass_kg'], group='safety')
    nx, ny = L.LOA * 500 + D['payload']['nozzle_x'] * MM, D['payload']['nozzle_y'] * MM      # pan axis
    noz = (cq.Workplane('XY', origin=(nx, ny, z2)).circle(22).extrude(44).union(
        cq.Workplane('YZ', origin=(nx, ny, z2 + 58)).circle(8).extrude(120)).union(cq.Workplane('XY').box(36, 30, 26).translate((nx, ny, z2 + 56))))
    a.add('water nozzle with pan servo', noz, BLUE, C['nozzle']['mass_kg'], group='payload')
    ux, uy, _ = Y['pump']
    a.add('water pump', cq.Workplane('YZ', origin=(ux - 60, uy, z2 + 34)).circle(32).extrude(120), BLACK, C['pump']['mass_kg'], group='payload')
    if Y['ball_ramp']['fitted']:
        pr = ramp_profile()
        path = ramp_path()
        secs = []
        for i, p in enumerate(path):
            t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
            t = t / np.hypot(*t)
            secs.append([(p[0] - t[1] * w, Y['ball_ramp']['lip'][1] + v, p[1] + t[0] * w) for v, w in pr])
        ramp = cq.Workplane(obj=loft_sections(secs))
        for x in (1300., 1590.):                                     # leaning posts from the port rail
            z = float(np.interp(x, path[:, 0], path[:, 1])) - 34
            p0, p1 = np.array([x, S['rail_y_mm'], z2]), np.array([x, Y['ball_ramp']['lip'][1], z])
            ramp = ramp.union(cq.Workplane(obj=cq.Solid.makeCylinder(8, float(np.linalg.norm(p1 - p0)), cq.Vector(*p0), cq.Vector(*(p1 - p0)))))
        a.add('ball ramp', ramp, GOLD, C['ball_ramp']['mass_kg'], group='payload')
        s1 = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
        for i in range(3):                                           # ball 1 waits at the gate
            q = [np.interp(s1[-1] - ramp_path(length=True) - 57 * i, s1, path[:, k]) for k in (0, 1)]
            a.add(f'racquetball {i + 1}', cq.Workplane('XY').sphere(28.4).translate((q[0], Y['ball_ramp']['lip'][1], q[1])), (.1, .3, .9), .04, group='payload')
    a.add('wiring and fasteners', cq.Workplane('XY').box(1, 1, 1).translate((800, 0, 260)), BLACK, C['wiring']['mass_kg'] + C['tow_harness']['mass_kg'], group='')
    return a, foam_vol


def cut_files():
    """Foam plank nesting, hot-wire templates, hardpoints."""
    x = np.linspace(0, L.LOA, 90)
    prof = np.r_[np.c_[x, L.keel(x)], [[L.LOA, L.DEPTH], [0, L.DEPTH]]] * MM
    plan = np.r_[np.c_[x, L.half_breadth(x)], np.c_[x, -L.half_breadth(x)][::-1]] * MM
    lip = lambda p: p
    dxf_polylines(OUT / 'dxf/template_profile.dxf', {'CUT': [('poly', prof, True)], 'ENGRAVE': [('text', (500, 100), 'PROFILE (side view) make 2', 20)] +
                  [('poly', [(k, 185), (k, 200)], False) for k in range(100, int(L.LOA * MM) - 20, 100)]})
    dxf_polylines(OUT / 'dxf/template_plan.dxf', {'CUT': [('poly', plan + [0, 90], True)], 'ENGRAVE': [('text', (500, 85), 'PLAN (top view) make 2', 20)] +
                  [('poly', [(k, 80), (k, 100)], False) for k in range(100, int(L.LOA * MM) - 20, 100)]})
    # the laser bed may be shorter than 1.52 m: split templates with a dovetail-free butt joint amidships plus a doubler
    for n, p in (('profile', prof), ('plan', plan + [0, 90])):
        from shapely.geometry import Polygon, box
        for i, b in enumerate((box(-5, -5, L.LOA * 500, 999), box(L.LOA * 500, -5, L.LOA * 1000 + 5, 999))):
            q = np.array(Polygon(p).intersection(b).exterior.coords) - [L.LOA * 500 * i, 0]
            dxf_polylines(OUT / f'dxf/template_{n}_half{i + 1}.dxf', {'CUT': [('poly', q, True)], 'ENGRAVE': [('text', (250, 90), f'{n.upper()} {"AFT" if i == 0 else "FWD"}', 16)]})
    pl = [('poly', [(0, 0), (2440, 0), (2440, 1219), (0, 1219)], True)]
    for i in range(6):
        y0 = 1 + i * 203
        pl.append(('poly', [(0, y0), (L.LOA * MM, y0), (L.LOA * MM, y0 + 200), (0, y0 + 200)], True))
    dxf_polylines(OUT / 'dxf/foam_sheet_4x8.dxf', {'CUT': pl})
    hp = []
    for i in range(4):
        o = np.array([i * 110 + 5, 5])
        hp.append(('poly', np.array([(0, 0), (90, 0), (90, 110), (0, 110)]) + o, True))
        for q in ((25, 45), (65, 45), (25, 65), (65, 65)):
            hp.append(('circle', tuple(o + q), 3.3))
    dxf_polylines(OUT / 'dxf/hardpoints_12mm_ply.dxf', {'CUT': hp})


def main():
    a, foam = build()
    a.export(OUT)
    cut_files()
    (OUT / 'print').mkdir(exist_ok=True)
    cq.exporters.export(pylon(Y['thruster_drop']), str(OUT / 'print/thruster_pylon.stl'), tolerance=.05, angularTolerance=.15)
    rows, tot, cg = a.mass_table()
    from navarch import sections as SS, slender as sl, RHO_FRESH as rho
    from scipy.optimize import brentq
    fl = SS.float_at(L.stations(), tot, cg[0], cg[2], rho)
    gz = {h: round(SS.float_at(L.stations(), tot, cg[0], cg[2], rho, h)['gz'], 3) for h in (5, 10, 15, 20)}
    draft = brentq(lambda t: 2 * sl.hydrostatics(*L.offsets(t))['volume'] * rho - tot, .03, .2)      # level draft that carries the mass
    x, z, y = L.offsets(draft)
    bb = a.bbox()
    rep = dict(mass_kg=round(tot, 2), mass_lb=round(tot / .45359, 1), lcg_m=round(cg[0], 3), tcg_m=round(cg[1], 4), vcg_m=round(cg[2], 3),
               bbox_m={k: [round(q / 1000, 3) for q in w] for k, w in bb.items()}, size_m={k: round((w[1] - w[0]) / 1000, 3) for k, w in bb.items()},
               draft_keel_m=round(fl['z0'] - L.LOA / 2 * np.tan(np.radians(fl['trim'])), 3), trim_deg=round(fl['trim'], 2), gz_m=gz,
               foam_volume_l=round(foam * 1000, 1), reserve_buoyancy_ratio=round(foam * rho / tot, 2),
               drag_n={str(v): round(sl.total(x, z, y, v, rho, L.SEP)['total'], 1) for v in (1, 1.5, 2, 2.5, 3)},
               interference=interference(a, {frozenset(q) for q in S.get('allowed_overlap', [])}), masses={r[0]: round(r[1], 3) for r in rows})
    (OUT / 'summary.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: w for k, w in rep.items() if k != 'masses'}))


if __name__ == '__main__':
    main()
