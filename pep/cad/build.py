"""Generate every PEP CAD output from pep/design.yaml: STEP assembly, printable STLs, DXF cut files, viewer meshes, mass roll-up.

    python pep/cad/build.py            # writes pep/cad/out/
"""
import json
import sys
from pathlib import Path
import numpy as np
import cadquery as cq
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'shared/cad'), str(ROOT / 'engineering'), str(ROOT / 'pep/cad')]
import lines as L                                     # noqa: E402
from util import Assembly, foil, dxf_polylines, loft_sections, interference   # noqa: E402
from propeller import propeller                       # noqa: E402

D = yaml.safe_load((ROOT / 'pep/design.yaml').read_text())
C, Y = D['components'], D['layout']
OUT = ROOT / 'pep/cad/out'
MM = 1000.0
PLY = D['structure']['ply_mm']
WOOD, WHITE, NAVY, GOLD, STEEL, BLACK, RED, FOAM, GREEN = (
    (.80, .62, .40), (.93, .95, .97), (.05, .16, .36), (.93, .70, .13), (.70, .72, .75), (.13, .14, .16), (.85, .10, .12),
    (.96, .72, .80), (.13, .55, .33))


def hull_solid(inset=0.0):
    """Closed solid of the hull envelope. inset [mm] shrinks sections for the inner skin."""
    xs = np.linspace(0, 1.985, 34)
    secs = []
    for x in xs:
        k, c, s = CUR
        at = lambda q, j: float(np.interp(x, q[:, 0], q[:, j])) * MM
        zk, yc, zc, ys, zs = at(k, 2), at(c, 1), at(c, 2), at(s, 1), at(s, 2)
        b = np.arctan2(zc - zk, max(yc, 1e-3))
        a = np.arctan2(ys - yc, zs - zc)
        yi, yj = max(yc - inset * 1.15, .8), max(ys - inset / np.cos(a), .9)
        zi = max(zc, zk + 1) + inset * .75
        zb = min(zk + inset / np.cos(b), zi - .5)
        X = x * MM
        secs.append([(X, 0, zb), (X, yi, zi), (X, yj, zs), (X, -yj, zs), (X, -yi, zi)])
    return loft_sections(secs)


CUR = L.curves(401)


def sec_pts(x, inset=0.0, top=None):
    p = L.section(x).buffer(-inset / MM, join_style=2)
    y, z = np.array(p.exterior.xy) * MM
    q = np.c_[y, z][:-1]
    if top is not None:
        from shapely.geometry import box, Polygon
        p = Polygon(q).intersection(box(-999, -999, 999, top))
        q = np.array(p.exterior.coords)[:-1]
    return q


def frame(x, top=None, cut=None):
    q = sec_pts(x, PLY + .6, top)
    w = cq.Workplane('YZ', origin=(x * MM - PLY / 2, 0, 0)).polyline([tuple(p) for p in q]).close().extrude(PLY)
    if cut is not None:
        w = w.cut(cut)
    return w, q


def box_at(dims, pos, fillet=0):
    b = cq.Workplane('XY').box(*dims)
    if fillet:
        b = b.edges('|Z').fillet(fillet)
    return b.translate(tuple(pos))


def build():
    a = Assembly('monongahela')
    outer, inner = hull_solid(), hull_solid(PLY)
    st = D['structure']
    shell = cq.Workplane(obj=outer).cut(cq.Workplane(obj=inner))
    ang = D['propulsion']['shaft_angle_deg']
    t = np.radians(ang)
    prop_c = np.array(Y['propeller'])                         # propeller disc centre
    dirv = np.array([np.cos(t), 0, np.sin(t)])
    along = lambda s: tuple(prop_c + dirv * s)
    shaft_loc = lambda s: cq.Location(cq.Vector(*along(s)), cq.Vector(0, 1, 0), -ang)
    cyl = lambda r, l, s, r_in=0: (cq.Workplane('YZ').circle(r).extrude(l) if not r_in else
                                   cq.Workplane('YZ').circle(r).circle(r_in).extrude(l)).val().moved(shaft_loc(s))
    m_dia, m_len = C['motor']['dia_mm'], C['motor']['len_mm']
    s_motor = (Y['motor'][0] - prop_c[0]) / np.cos(t)
    tube_od = C['shaft']['tube_od_mm']
    bore = cyl(tube_od / 2 + .3, 300, 380)
    shell = shell.cut(cq.Workplane(obj=bore))
    lam = st['laminate']
    skin = lambda w: w.val().Volume() * 1e-9 * (lam['ply_kg_m3'] + lam['coating_kg_m2'] / (PLY / MM))    # ply plus glass, resin and paint per area
    a.add('hull shell', shell, NAVY, skin(shell) + lam['seams_kg'], group='hull')

    # deck with one long hatch opening; hatch cover sits on a coaming
    hx0, hx1, hw = st['hatch_x_mm'][0], st['hatch_x_mm'][1], st['hatch_w_mm']
    prof = [(p[0] * MM, p[1] * MM) for p in CUR[2][::8]]
    deck = cq.Workplane('XY', origin=(0, 0, L.DEPTH * MM)).polyline(prof + [(x, -y) for x, y in prof[::-1]][1:]).close().extrude(PLY)
    hatch_cut = cq.Workplane('XY').box(hx1 - hx0, hw, 60).translate(((hx0 + hx1) / 2, 0, L.DEPTH * MM))
    deck = deck.cut(hatch_cut)
    a.add('deck', deck, WHITE, skin(deck), group='hull')
    ch = st['coaming_mm']
    coam = (cq.Workplane('XY', origin=(0, 0, L.DEPTH * MM)).center((hx0 + hx1) / 2, 0).rect(hx1 - hx0 + 2 * PLY, hw + 2 * PLY)
            .rect(hx1 - hx0, hw).extrude(ch))
    a.add('hatch coaming', coam, WHITE, .35, group='hull')
    lid = (cq.Workplane('XY', origin=(0, 0, L.DEPTH * MM + ch + 2)).center((hx0 + hx1) / 2, 0)
           .rect(hx1 - hx0 + 40, hw + 40).extrude(PLY).edges('|Z').fillet(18))
    lip = (cq.Workplane('XY', origin=(0, 0, L.DEPTH * MM + ch - 14)).center((hx0 + hx1) / 2, 0).rect(hx1 - hx0 + 40, hw + 40)
           .rect(hx1 - hx0 + 28, hw + 28).extrude(16))
    a.add('hatch cover', lid.union(lip), GOLD, .75, group='lid')

    # frames and transom doubler
    cut = cq.Workplane(obj=cyl(tube_od / 2 + 3, 700, 60))
    fr = {}
    for i, f in enumerate(st['frames']):
        c = cut
        if f.get('open'):
            o = f['open']
            c = c.union(cq.Workplane('XY').box(60, o[0], o[1]).translate((f['x'] * MM, 0, o[2])))
        w, q = frame(f['x'], None, c)
        a.add(f['name'], w, WOOD, f['mass'], group='structure')
        fr[f['name']] = (q, f)
    q = sec_pts(.012, PLY + .5)
    tr = cq.Workplane('YZ', origin=(2, 0, 0)).polyline([tuple(p) for p in q]).close().extrude(st['transom_mm'])
    tr = tr.intersect(cq.Workplane('XY').box(80, st['transom_pad_w_mm'], 900))
    a.add('transom doubler', tr, WOOD, tr.val().Volume() * 1e-9 * 600, group='structure')
    fr['transom'] = (sec_pts(.002), None)
    for sgn, n in ((1, 'port'), (-1, 'stbd')):
        ey = st['engine_bed_y_mm']
        bx0, bx1 = st['engine_bed_x_mm']
        zk = 6
        bed = cq.Workplane('XZ', origin=(0, sgn * ey + 6, 0)).polyline(
            [(bx0, zk + ey * np.tan(L.BETA)), (bx1, zk + ey * np.tan(L.BETA)), (bx1, 44), (bx0, 44)]).close().extrude(12)
        a.add(f'engine bed {n}', bed, WOOD, .22, group='structure')

    # foam
    fo = st['side_foam']                                  # full-length side foam keeps the flooded boat level and stiff
    core = cq.Workplane(obj=hull_solid(PLY + 1))
    for sgn, n in ((1, 'port'), (-1, 'stbd')):
        x0, x1 = fo['x_mm']
        s = box_at((x1 - x0, 200, 220), ((x0 + x1) / 2, sgn * (fo['y_in_mm'] + 100), fo['z_bottom_mm'] + 110)).intersect(core)
        a.add(f'side flotation foam {n}', s, FOAM, density=fo['kg_m3'], group='foam')

    # adjustable transom tabs, 5 % beam chord, set on the bottom plane either side of the shaft
    tb = st['trim_tab']
    for sgn, n in ((1, 'port'), (-1, 'stbd')):
        tab = cq.Workplane('XY').box(tb['chord_mm'], tb['span_mm'], 2).translate((-tb['chord_mm'] / 2 - 1, 0, 0)).rotate((0, 0, 0), (0, 1, 0), -tb['angle_deg'])
        flange = cq.Workplane('XY').box(2, tb['span_mm'], 22).translate((-1, 0, 11))
        ym = tb['inner_mm'] + tb['span_mm'] / 2 * np.cos(L.BETA)
        a.add(f'trim tab {n}', tab.union(flange).rotate((0, 0, 0), (1, 0, 0), sgn * np.degrees(L.BETA)).translate((0, sgn * ym, ym * np.tan(L.BETA) + 1)),
              STEEL, tb['mass_kg'], group='drive')

    # running gear
    pr = D['propulsion']['prop']
    p = propeller(d=pr['d_mm'], pitch_ratio=pr['p_d'], ear=pr['ear'], z=pr['z'], bore=C['shaft']['dia_mm'] + .05, hub_d=pr['hub_d_mm'], hub_l=pr['hub_l_mm'],
                  camber=pr['camber'], t_scale=pr['t_scale'], pitch_root=pr['pitch_root'], pitch_tip=pr['pitch_tip'])
    a.add('propeller', p, GOLD, C['propeller']['mass_kg'], at=shaft_loc(0), group='drive')
    a.add('shaft', cyl(C['shaft']['dia_mm'] / 2, s_motor - m_len / 2 - 18 + 34, -34), STEEL, C['shaft']['mass_kg'], group='drive')
    a.add('stern tube', cyl(tube_od / 2, C['shaft']['tube_len_mm'], C['shaft']['tube_start_mm'], C['shaft']['tube_id_mm'] / 2), STEEL, C['shaft']['tube_mass_kg'], group='drive')
    hr = pr['hub_d_mm'] / 2                                # tail cone doubles as the nut; keeps the hub wake closed
    cone = cq.Workplane('XY').polyline([(0, 0), (0, hr), (-10, hr - 1.5), (-24, hr * .45), (-28, 0)]).close().revolve(360, (0, 0, 0), (1, 0, 0))
    cone = cone.cut(cq.Workplane('YZ').circle(C['shaft']['dia_mm'] / 2 + .05).extrude(-16))
    a.add('propeller nut cone', cone.val().moved(shaft_loc(-pr['hub_l_mm'] * .62 - .2)), STEEL, .02, group='drive')
    # V-strut: two foil legs from the bearing barrel through slots to pads inside the bottom
    ss = C['strut']
    sb, cant = ss['from_prop_mm'], np.radians(ss['cant_deg'])
    bx, _, bz = along(sb)
    yf = -bz * np.tan(cant) / (1 - np.tan(L.BETA) * np.tan(cant))
    zf = yf * np.tan(L.BETA)
    leg_len = np.hypot(yf, zf - bz)
    strut = cq.Workplane(obj=cyl(ss['barrel_od_mm'] / 2, ss['barrel_len_mm'], sb - ss['barrel_len_mm'] / 2))
    for sg in (1, -1):
        leg = (cq.Workplane('XY').polyline([tuple(q) for q in foil(ss['chord_mm'], ss['thick_mm']) - [ss['chord_mm'] / 2, 0]]).close().extrude(leg_len + PLY + 2)
               .rotate((0, 0, 0), (1, 0, 0), -sg * ss['cant_deg']).translate((bx, 0, bz)))
        pad = cq.Workplane('XY').box(48, 34, 4).edges('|Z').fillet(6).translate((0, 0, PLY + 2.4)).rotate((0, 0, 0), (1, 0, 0), sg * np.degrees(L.BETA)).translate((bx, sg * yf, zf))
        strut = strut.union(leg).union(pad)
    strut = strut.cut(cq.Workplane(obj=cyl(C['shaft']['dia_mm'] / 2 + .05, 120, sb - 60)))
    a.add('shaft strut', strut, STEEL, ss['mass_kg'], group='drive')
    fl = st['strut_floor']                                 # plywood web across the V that carries the strut legs
    q = [p for p in sec_pts(bx / MM, PLY + .6)]
    web = cq.Workplane('YZ', origin=(bx - fl['thick_mm'] / 2, 0, 0)).polyline([tuple(p) for p in q]).close().extrude(fl['thick_mm'])
    web = web.intersect(cq.Workplane('XY').box(60, fl['width_mm'], 2 * fl['top_mm']).translate((bx, 0, 0)))
    a.add('strut floor', web, WOOD, fl['mass_kg'], group='structure')
    fr['strut floor'] = (np.array([[-fl['width_mm'] / 2, fl['width_mm'] / 2 * np.tan(L.BETA) + 5], [0, 5], [fl['width_mm'] / 2, fl['width_mm'] / 2 * np.tan(L.BETA) + 5],
                                   [fl['width_mm'] / 2, fl['top_mm']], [-fl['width_mm'] / 2, fl['top_mm']]]), None)
    a.add('motor', cyl(m_dia / 2, m_len, s_motor - m_len / 2), BLACK, C['motor']['mass_kg'], group='drive')
    a.add('coupling', cyl(15, 40, s_motor - m_len / 2 - 38), RED, C['coupling']['mass_kg'], group='drive')
    face = s_motor - m_len / 2 - 5
    hw2, hh = st['engine_bed_y_mm'] + 14, m_dia / 2 + 2                       # plate chamfered to clear the V-bottom
    mount = cq.Workplane('YZ').polyline([(-hw2, hh), (hw2, hh), (hw2, -6), (m_dia / 2 - 14, -hh + 4), (-m_dia / 2 + 14, -hh + 4), (-hw2, -6)]).close().extrude(6).cut(
        cq.Workplane('YZ').circle(18).extrude(30, both=True))
    a.add('motor mount plate', mount.val().moved(shaft_loc(face)), STEEL, C['motor_mount']['mass_kg'], group='drive')
    a.add('thrust bearing block', cq.Workplane('YZ').rect(44, 36).circle(C['shaft']['dia_mm'] / 2 + 6).extrude(22).val().moved(
        shaft_loc(face - 80)), STEEL, C['thrust_bearing']['mass_kg'], group='drive')

    # rudder on a transom bracket
    r = D['propulsion']['rudder']
    rx, ry, rz = Y['rudder']
    blade = cq.Workplane('XY', origin=(rx + r['chord_mm'] * r['balance'], ry, rz)).polyline(
        [(-q[0], q[1]) for q in foil(r['chord_mm'], r['thick_mm'])]).close().extrude(-r['span_mm'])
    stock = cq.Workplane('XY', origin=(rx, ry, rz - 30)).circle(r['stock_mm'] / 2).extrude(30 + r['stock_len_mm'])
    a.add('rudder', blade.union(stock), STEEL, C['rudder']['mass_kg'], group='steering')
    brk = (cq.Workplane('XY').box(abs(rx) + 14, 46, 70).translate(((rx - 14) / 2 + 0, ry, rz + 60)).edges('|X').fillet(8)
           .cut(cq.Workplane('XY', origin=(rx, ry, rz)).circle(r['stock_mm'] / 2 + .2).extrude(200)))
    a.add('rudder bracket', brk, STEEL, C['rudder_bracket']['mass_kg'], group='steering')
    a.add('rudder servo', box_at((40, 20, 40), Y['servo']), BLACK, C['servo']['mass_kg'], group='steering')
    a.add('tiller arm', box_at((18, 60, 5), (rx, ry + 18, rz + r['stock_len_mm'] - 6)).cut(cq.Workplane('XY', origin=(rx, ry, rz)).circle(r['stock_mm'] / 2 + .1).extrude(200)), RED, .04, group='steering')

    # energy, electronics, payload
    b = C['battery']
    for i, pos in enumerate(Y['battery']):
        a.add(f'battery 6S pack {i + 1}', box_at((b['l_mm'], b['w_mm'], b['h_mm']), pos, 5), (.10, .35, .62), b['mass_kg'], group='electrical')
    tray = cq.Workplane('XY')
    pl = C['payload_block']
    for i, pos in enumerate(Y['payload']):
        a.add(f'payload block {i + 1} (15 lb)', box_at((pl['l_mm'], pl['w_mm'], pl['h_mm']), pos, 4), GREEN, pl['mass_kg'], group='payload')
        a.add(f'payload tray {i + 1}', box_at((pl['l_mm'] + 14, pl['w_mm'] + 14, 14), np.array(pos) - [0, 0, pl['h_mm'] / 2 + 1]).cut(
            box_at((pl['l_mm'] + 1, pl['w_mm'] + 1, 14), np.array(pos) - [0, 0, pl['h_mm'] / 2 - 5])), BLACK, .12, group='payload')
    for key, col in (('esc', BLACK), ('power_box', (.30, .33, .37))):
        c = C[key]
        a.add(key.replace('_', ' '), box_at((c['l_mm'], c['w_mm'], c['h_mm']), Y[key], 6), col, c['mass_kg'], group='electrical')
    dz = L.DEPTH * MM + PLY
    sx, sy = Y['estop']
    a.add('emergency stop button', cq.Workplane('XY', origin=(sx, sy, dz)).circle(30).extrude(22).faces('>Z').workplane().circle(20).extrude(22),
          RED, C['estop']['mass_kg'], group='safety')
    sx, sy = Y['disconnect']
    a.add('main disconnect switch', cq.Workplane('XY', origin=(sx, sy, dz)).rect(68, 68).extrude(24).faces('>Z').workplane().rect(52, 16).extrude(18),
          RED, C['disconnect']['mass_kg'], group='safety')
    sx, sy = Y['mast']
    mast = cq.Workplane('XY', origin=(sx, sy, dz)).circle(26).extrude(6).faces('>Z').workplane().circle(8).extrude(210)
    gps = cq.Workplane('XY', origin=(sx, sy, dz + 216)).circle(34).extrude(16).edges('>Z').fillet(6)
    a.add('GNSS and compass mast', mast.union(gps), WHITE, C['mast']['mass_kg'], group='electrical')
    a.add('kill link antenna', cq.Workplane('XY', origin=(sx - 70, sy + 60, dz)).circle(5).extrude(180), BLACK, .04, group='safety')
    a.add('status light', cq.Workplane('XY', origin=(sx - 70, sy - 60, dz)).circle(16).extrude(70), (.2, .85, .35), .10, group='safety')
    ex, ez = Y['bow_eye']
    eye = cq.Workplane('XZ', origin=(ex, 5, ez)).circle(35).circle(27).extrude(10)
    a.add('bow tow eye (2 in)', eye, STEEL, .15, group='safety')
    a.add('wiring and fasteners', cq.Workplane('XY').box(1, 1, 1).translate(tuple(Y['wiring_cg'])), BLACK, C['wiring']['mass_kg'], group='')
    return a, fr, p


def cut_files(fr):
    """Panels nested on plywood sheets plus frames, as DXF at 1:1 mm."""
    P = L.panels()
    loops = {}
    for n in ('bottom', 'side'):
        p = P[n]
        loops[n] = np.r_[p['fa'], p['fb'][::-1]] * MM
    lay = {'CUT': [], 'ENGRAVE': [], 'DRILL': []}
    y = 15.0
    ext = []
    for n, count in (('bottom', 2), ('side', 2)):
        q = loops[n] - loops[n].min(0)
        w = q[:, 1].max()
        for i in range(count):
            r = q * [1, 1 if i == 0 else -1] + [15, y + (0 if i == 0 else w)]
            lay['CUT'].append(('poly', r, True))
            lay['ENGRAVE'].append(('text', (300, y + w / 2), f'{n.upper()} {"PORT" if i else "STBD"}  transom <- -> bow', 18))
            for x in (0.25, 0.50, 0.75, 1.0, 1.25, 1.5):         # station ticks on both edges
                pass
            y += w + 14
        ext.append(w)
    # stitch holes: 2 mm, 8 mm in from every joined edge, 150 mm pitch
    from shapely.geometry import Polygon
    for it in list(lay['CUT']):
        ring = Polygon(it[1]).buffer(-8).exterior
        for s in np.arange(40, ring.length, 150):
            c = ring.interpolate(s)
            lay['DRILL'].append(('circle', (c.x, c.y), 1.0))
    dxf_polylines(OUT / 'dxf/panels_4x8_sheet.dxf', {'CUT': lay['CUT'] + [('poly', [(0, 0), (2440, 0), (2440, 1220), (0, 1220)], True)],
                                                      'ENGRAVE': lay['ENGRAVE'], 'DRILL': lay['DRILL']})
    used = y
    k = {'CUT': [], 'ENGRAVE': []}
    x0 = 20
    for n, (q, f) in fr.items():
        r = q - q.min(0)
        k['CUT'].append(('poly', r + [x0, 20], True))
        k['ENGRAVE'].append(('text', (x0 + 40, 20 + r[:, 1].max() * .8), n.upper(), 12))
        if f and f.get('open'):
            o = f['open']
            c = np.array([0, o[2]]) - q.min(0) + [x0, 20]
            k['CUT'].append(('poly', [c + [-o[0] / 2, -o[1] / 2], c + [o[0] / 2, -o[1] / 2], c + [o[0] / 2, o[1] / 2], c + [-o[0] / 2, o[1] / 2]], True))
        x0 += r[:, 0].max() + 20
    dxf_polylines(OUT / 'dxf/frames_and_transom.dxf', k)
    st = D['structure']
    prof = np.array([(p[0] * MM, p[1] * MM) for p in CUR[2][::8]])
    deck = np.r_[prof, prof[::-1] * [1, -1]] + [0, 300]
    hx0, hx1, hw = *st['hatch_x_mm'], st['hatch_w_mm']
    rect = lambda x0, x1, w, yc: [(x0, yc - w / 2), (x1, yc - w / 2), (x1, yc + w / 2), (x0, yc + w / 2)]
    dxf_polylines(OUT / 'dxf/deck_and_hatch.dxf', {'CUT': [('poly', deck, True), ('poly', rect(hx0, hx1, hw, 300), True),
                                                            ('poly', rect(0, hx1 - hx0 + 40, hw + 40, 800), True)]})
    return used


WOODEN = ('hull shell', 'deck', 'hatch coaming', 'hatch cover', 'frame A', 'frame B', 'collision bulkhead', 'transom doubler', 'engine bed stbd', 'engine bed port')


def main():
    a, fr, prop = build()
    a.export(OUT)
    used = cut_files(fr)
    (OUT / 'print').mkdir(exist_ok=True)
    cq.exporters.export(prop, str(OUT / 'print/propeller.stl'), tolerance=.03, angularTolerance=.12)
    for n in ('rudder bracket', 'motor mount plate', 'shaft strut'):
        s = next(p['shape'] for p in a.parts if p['name'] == n)
        cq.exporters.export(cq.Workplane(obj=s), str(OUT / 'print' / (n.replace(' ', '_') + '.step')))
    rows, tot, cg = a.mass_table()
    from navarch import sections as S, RHO_BRACKISH
    fl = S.float_at(L.stations(), tot, cg[0], cg[2], RHO_BRACKISH)
    dry = [r for r in rows if not r[0].startswith('payload block')]
    foam = sum(p['shape'].Volume() for p in a.parts if 'foam' in p['name']) * 1e-9
    zd = (L.DEPTH + D['structure']['coaming_mm'] / 1000)
    xf = D['structure']['hatch_x_mm'][0] / 1000
    free = zd - (fl['z0'] - xf * np.tan(np.radians(fl['trim'])))
    # flooded: only solids displace water. Ply 550 kg/m3 skin counted as its own volume
    ply_vol = sum(r[1] for r in rows if r[0] in WOODEN) / 700
    flooded = (foam + ply_vol + .0045) * RHO_BRACKISH - (tot - D['structure']['flooded_support_from_dense_parts_kg'])
    rep = dict(all_up_kg=round(tot, 2), without_payload_kg=round(sum(r[1] for r in dry), 2), lcg_m=round(cg[0], 3), tcg_m=round(cg[1], 4),
               vcg_m=round(cg[2], 3), bbox_mm={k: [round(q) for q in w] for k, w in a.bbox().items()},
               static_draft_transom_m=round(fl['z0'], 3), static_trim_deg=round(fl['trim'], 2), downflood_height_m=round(free, 3), flooded_reserve_kg=round(flooded, 1),
               foam_volume_l=round(foam * 1000, 1), panel_sheet_used_mm=round(used), masses={r[0]: r[1] for r in rows})
    rep['interference'] = interference(a, {frozenset(x) for x in D['structure'].get('allowed_overlap', [])})
    (OUT / 'summary.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: w for k, w in rep.items() if k != 'masses'}, indent=1))


if __name__ == '__main__':
    main()
