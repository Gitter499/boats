"""The boat as the manual builds it: roboboat/cad/build.py parts plus the printed parts and the changes in design-issues.md. Used for the pictures and the general
arrangement.   python roboboat/drawings/assembly.py   prints size, mass, overlaps; add the word ramp to check it with the optional ball ramp."""
import functools
import sys
from pathlib import Path
import numpy as np
import cadquery as cq
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import params as P                                     # noqa: E402
import build as B                                      # noqa: E402
import pylon, pylon_pad, esc_clip, case_corner, camera_housing as cam, mast_parts as mast, post_mounts as post, estop_box as es, cable_port as port   # noqa: E402,E401
import nozzle, pickup, hydrophone_pod as hydro, ball_ramp as br                                                                                     # noqa: E402,E401
from util import Assembly, interference               # noqa: E402

PLY, OKO, GLASS, GOLD, DK = (.80, .62, .40), (.72, .48, .28), (.82, .88, .84), (.95, .72, .12), (.32, .35, .39)
FOAM = (.96, .62, .72)
C, Y = P.C, P.Y
FITTED = Y['ball_ramp']['fitted']                       # the ball ramp is optional and not part of the boat


def val(s): return s.val() if isinstance(s, cq.Workplane) and len(s.vals()) == 1 else (cq.Compound.makeCompound(s.vals()) if isinstance(s, cq.Workplane) else s)


SIMPLE = False
B.hull = functools.lru_cache(None)(B.hull)              # the lofts are slow and used many times


def beam(length, tall):
    """20 x 20 or 20 x 40 (on edge) slotted bar along x, centred on y, z; starts at x = 0."""
    if SIMPLE:
        return cq.Workplane('YZ').rect(20, 40 if tall else 20).extrude(length)
    if not tall:
        return cq.Workplane(obj=val(B.ext(length, 'x', (0, 0, 0))))
    w = cq.Workplane('YZ').rect(20, 40).extrude(length)
    for z in (-10, 10):
        for s in (-1, 1):
            w = w.cut(cq.Workplane('XY').box(length, 5.2, 6.2).translate((length / 2, s * 7.5, z)))
    for s in (-1, 1):
        w = w.cut(cq.Workplane('XY').box(length, 6.2, 5.2).translate((length / 2, 0, s * 17.5)))
    return w


def hp_top(i, s):
    """Deck hardpoint: full hull width, cut to the hull outline."""
    x = P.XB[i]
    b = cq.Workplane('XY').box(P.HP_TOP['l'], 200, P.HP_TOP['t']).translate((x, s * P.HS, P.DZ - P.HP_TOP['t'] / 2))
    b = b.intersect(cq.Workplane(obj=B.hull(s * P.L.SEP / 2)))
    for dx in (-20, 20):
        for dy in (-10, 10):
            b = b.cut(cq.Workplane('XY', origin=(x + dx, s * P.HS + dy, P.DZ - 40)).circle(4).extrude(80))
    return b


def hp_bot(i, s):
    """Bottom hardpoint: parallel to the keel line at the thruster, outer face sanded to the hull."""
    h = P.HP_BOT
    x = P.TX[i]
    k = float(P.L.keel(x / 1000)) * 1000
    sl = float(np.degrees(np.arctan((float(P.L.keel(x / 1000 + .02)) - float(P.L.keel(x / 1000 - .02))) / .04)))
    b = cq.Workplane('XY').box(h['l'], h['w'], h['t'] + 6).translate((0, 0, (h['t'] + 6) / 2 - 6)).rotate((0, 0, 0), (0, 1, 0), -sl).translate((x, s * P.HS, k))
    return b.intersect(cq.Workplane(obj=B.hull(s * P.L.SEP / 2)))


def hand(i, s): return 1 if P.toe(i, s) > 0 else -1         # which pylon: +1 A, -1 B


def full_mount(i=1, s=1):
    """Hull segment with one hardpoint, pad, pylon and thruster, for the pylon sheet."""
    x = P.TX[i]
    h = cq.Workplane(obj=B.hull(s * P.L.SEP / 2)).intersect(cq.Workplane('XY').box(230, 400, 90).translate((x, s * P.HS, 45)))
    loc = cq.Location(cq.Vector(x, s * P.HS, -P.DROP), cq.Vector(0, 0, 1), P.toe(i, s))
    return cq.Compound.makeCompound([val(h), val(pylon_pad.pad(i, s)), val(pylon.pylon(hand(i, s))).moved(cq.Location(cq.Vector(x, s * P.HS, -P.DROP))), val(B.thruster()).moved(loc)])


def ramp_holes():
    """(x, y) of the four holes for the ball ramp posts, port rail only."""
    o = []
    for x in br.SUP:
        c, d = br.at(br.lug(x)[1]); px = c[0] + d[1] * (br.BALL / 2 + br.T + 6)
        o += [(px - 24, P.RAIL_Y), (px + 24, P.RAIL_Y)]
    return o


def plate_holes(ramp=FITTED):
    """(circles [(x, y, d)], slots [(x, y, length, width, angle)]) in the deck plate."""
    ci, sl = [], []
    x0, x1 = P.PLATE_X
    for s in (-1, 1):
        for x in (x0 + 8, 330, 480, 760, 960, 1130, 1340, x1 - 18):
            ci.append((x, s * P.RAIL_Y, 5.5))                                                # plate to rails
        bx, cx = Y['battery_box'][0], Y['case'][0]
        for x, w in ((bx - C['battery_box']['l_mm'] / 2 - 17, None), (bx + C['battery_box']['l_mm'] / 2 + 17, None), (cx - C['case']['l_mm'] / 2 - 17, None), (cx + C['case']['l_mm'] / 2 + 17, None)):
            sl.append((x, s * P.RAIL_Y, 24 if 600 < x < 1000 else 36, 5.5, 0))
        for h in (-24, 24):
            ci.append((mast.FOOT['side'][0] + h, s * P.RAIL_Y, 5.5))
        for h in (-34, 24):
            ci.append((mast.FOOT['brace'][0] + h, s * P.RAIL_Y, 5.5))
        ci.append((P.BAR_X, s * P.RAIL_Y, 5.5))                                              # cross bar, M5 through bar and plate into the rail
    for x in (Y['battery_box'][0] - C['battery_box']['l_mm'] / 2 - 14, Y['battery_box'][0] + C['battery_box']['l_mm'] / 2 + 14, Y['case'][0] - C['case']['l_mm'] / 2 - 10, Y['case'][0] + C['case']['l_mm'] / 2 + 14):
        sl.append((x, 0, 30, 5, 90))                                                         # 25 mm straps
    for sx in (-40.5, 40.5):
        ci.append((P.NOZZLE[0] - 10 + sx, P.NOZZLE[1], 5.5))
    ux, uy = P.PUMP
    for sx in (-35, 35):
        for sy in (-22, 22):
            ci.append((ux + sx, uy + sy, 5.5))                                               # pump feet: measure
    if ramp: ci += [(x, y, 5.5) for x, y in ramp_holes()]
    return ci, sl


def plate(ramp=FITTED):
    x0, x1 = P.PLATE_X
    p = cq.Workplane('XY').box(x1 - x0, P.PLATE_W, P.PLATE_T).edges('|Z').fillet(12).translate(((x0 + x1) / 2, 0, P.ZD - P.PLATE_T / 2))
    ci, sl = plate_holes(ramp)
    for x, y, d in ci:
        p = p.cut(cq.Workplane('XY', origin=(x, y, P.ZD - 10)).circle(d / 2).extrude(20))
    for x, y, l, w, a in sl:
        p = p.cut(cq.Workplane('XY').slot2D(l, w).extrude(20).rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, P.ZD - 10)))
    return p


def bracket(x, y, z, rx, ry, rz):
    """20-series corner bracket, legs along +x and +z before turning."""
    b = cq.Workplane('XZ').polyline([(0, 0), (20, 0), (20, 4), (4, 20), (0, 20)]).close().extrude(9, both=True)
    b = b.cut(cq.Workplane('XY').box(30, 12, 30).translate((19, 0, 19)))
    return b.rotate((0, 0, 0), (1, 0, 0), rx).rotate((0, 0, 0), (0, 1, 0), ry).rotate((0, 0, 0), (0, 0, 1), rz).translate((x, y, z))


def cased(c, at, lid_t, r, hinge, open_deg=0):
    """Case as a tub and a lid. hinge: 'x-' lid turns about the aft edge, 'y-' about the starboard edge."""
    l, w, h = c['l_mm'], c['w_mm'], c['h_mm']
    x, y = at[0], at[1]
    out = lambda hh, z: cq.Workplane('XY').box(l, w, hh).edges('|Z').fillet(r).translate((x, y, z + hh / 2))
    tub = out(h - lid_t, P.ZD).cut(cq.Workplane('XY').box(l - 14, w - 14, h).edges('|Z').fillet(max(r - 5, 2)).translate((x, y, P.ZD + 5 + h / 2)))
    lid = out(lid_t, P.ZD + h - lid_t).cut(cq.Workplane('XY').box(l - 14, w - 14, lid_t).edges('|Z').fillet(max(r - 5, 2)).translate((x, y, P.ZD + h - lid_t / 2 - 5)))
    if open_deg:
        z = P.ZD + h - lid_t
        lid = lid.rotate((x - l / 2, 0, z), (x - l / 2, 1, z), -open_deg) if hinge == 'x-' else lid.rotate((0, y - w / 2, z), (1, y - w / 2, z), open_deg)
    return tub, lid


def ports():
    """(name, layout, wall position, outward normal): where each cable port sits."""
    bb, cc = C['battery_box'], C['case']
    bx, cx = Y['battery_box'][0], Y['case'][0]
    zb, zc = P.ZD + 75, P.ZD + 75
    return [('power', (bx, -bb['w_mm'] / 2, zb), (0, -1, 0)), ('battery_signal', (bx, bb['w_mm'] / 2, zb), (0, 1, 0)), ('computer', (cx + cc['l_mm'] / 2, 20, zc), (1, 0, 0))]


def place_port(name, at, n):
    p = val(port.port(port.LAYOUT[name], name == 'computer')[0])
    if n[1]:
        p = p.rotate(cq.Vector(), cq.Vector(1, 0, 0), 90 if n[1] < 0 else -90)
        if n[1] > 0: p = p.rotate(cq.Vector(), cq.Vector(0, 1, 0), 180)
    else:
        p = p.rotate(cq.Vector(), cq.Vector(0, 1, 0), 90).rotate(cq.Vector(), cq.Vector(1, 0, 0), 90 * n[0])
    return p.translate(cq.Vector(*at))



def full(lids=(0, 0), simple=False, ramp=FITTED):
    """simple: plain bars and no small parts, for line drawings. ramp: with the optional ball ramp."""
    global SIMPLE
    SIMPLE = simple
    a = Assembly('allegheny_build')
    sd = ((1, 'port'), (-1, 'stbd'))
    skip = ('hull bracket', 'rail bracket', 'bar bracket', 'case corner', 'racquetball', 'bottom hard') if simple else ()
    A = lambda n, s, col, m=0, g='', **k: None if n.startswith(skip or ('?',)) else a.add(n, s, col, m, group=g, **k)
    pla = lambda sh, i: val(sh).Volume() * 1e-6 * 1.07 * i
    for s, n in sd:
        h = B.hull(s * P.L.SEP / 2)
        hp = [(f'deck hardpoint {n} {i + 1}', hp_top(i, s)) for i in (0, 1)] + [(f'bottom hardpoint {n} {i + 1}', hp_bot(i, s)) for i in (0, 1)]
        core = cq.Workplane(obj=h)
        for _, q in hp:
            core = core.cut(q)
        A(f'hull {n}', core, B.NAVY, h.Volume() * 1e-9 * P.S['foam_density'] + P.S['skin_kg_per_hull'], 'hull')
        for k, q in hp:
            A(k, q, PLY, val(q).Volume() * 1e-9 * 680, 'hull')
        for i, e in enumerate(('aft', 'fwd')):
            q = pylon_pad.pad(i, s)
            A(f'pad {e} {n}', q, GOLD, pla(q, 1), 'drive')
            loc = cq.Location(cq.Vector(P.TX[i], s * P.HS, -P.DROP), cq.Vector(0, 0, 1), P.toe(i, s))
            q = pylon.pylon(hand(i, s)); A(f'pylon {e} {n}', q.translate((P.TX[i], s * P.HS, -P.DROP)), DK, val(q).Volume() * 1.17e-6, 'drive')
            A(f'thruster {e} {n}', B.thruster(), B.BLACK, C['thruster']['mass_kg'], 'drive', at=loc)
    for i, x in enumerate(P.XB):
        A(f'crossbeam {i + 1}', beam(P.BEAM_L, True).rotate((0, 0, 0), (0, 0, 1), 90).translate((x, -P.BEAM_L / 2, P.BEAM_Z)), B.ALU, P.BEAM_L / 1000 * .793, 'frame')
        for s, n in sd:
            for dy in (-10, 10):
                for t in (-1, 1):
                    A(f'hull bracket {i + 1} {n} {dy} {t}', bracket(x + t * 10, s * P.HS + dy, P.DZ + 1, 0, 0, 0 if t > 0 else 180), DK, .012, 'frame')
            for t in (-1, 1):
                A(f'rail bracket {i + 1} {n} {t}', bracket(x, s * P.RAIL_Y + t * 10, P.DZ + 1 + P.BEAM_H, 0, 0, 90 * t), DK, .012, 'frame')
            for t in ((1, -1) if i == 1 else (1,)):                                                 # tow pull and dock hit: beam face to rail underside, both faces forward, front face aft
                A(f'rail bracket {i + 1} {n} {3 if t > 0 else 4}', bracket(x + 10 * t, s * P.RAIL_Y, P.DZ + 1 + P.BEAM_H, 0, 90, 0 if t > 0 else 180), DK, .012, 'frame')
            ub = cq.Workplane('XZ').moveTo(0, 29.5).lineTo(45, 29.5).threePointArc((74.5, 0), (45, -29.5)).lineTo(0, -29.5)
            t = 1 if i == 1 else -1
            path = cq.Workplane('XZ').moveTo(-24, 29.5).lineTo(16, 29.5).threePointArc((45.5, 0), (16, -29.5)).lineTo(-24, -29.5)
            u = cq.Workplane('YZ', origin=(-24, 0, 29.5)).circle(4).sweep(path).union(cq.Workplane('XY').box(4, 25, 84).translate((-14, 0, 0)))
            for z in (-29.5, 29.5):
                u = u.union(cq.Workplane('YZ', origin=(-23, 0, z)).polygon(6, 14.5).extrude(7))
            u = u if t > 0 else u.rotate((0, 0, 0), (0, 0, 1), 180)
            A(f'tow eye {i + 1} {n}', u.translate((x, s * P.TOW_Y, P.BEAM_Z)), B.ALU, .11, 'safety')
    rl = P.RAIL_X[1] - P.RAIL_X[0]
    for s, n in sd:
        A(f'rail {n}', beam(rl, False).translate((P.RAIL_X[0], s * P.RAIL_Y, P.RAIL_Z)), B.ALU, rl / 1000 * .454, 'frame')
    A('deck plate', plate(ramp), OKO, .95 * rl / 1340, 'frame')
    for i, x in enumerate(P.XB):
        for s, n in sd:
            at = (x, s * Y['esc'][i][1], P.DZ + 1 + P.BEAM_H)
            q = C['esc']
            A(f'speed controller {i + 1} {n}', cq.Workplane('XY').box(q['l_mm'], q['w_mm'], q['h_mm']).edges('|Z').fillet(3).translate((at[0], at[1], at[2] + 1 + q['h_mm'] / 2)), B.BLACK, q['mass_kg'], 'electrical')
            A(f'controller clip {i + 1} {n}', esc_clip.clip().translate(at), GOLD, .018, 'electrical')
    cut = {n: cq.Workplane(obj=place_port(n, at, d)).combine() for n, at, d in ports()}
    tub, lid = cased(C['case'], Y['case'], 45, 18, 'y-', lids[1])
    tub = tub.cut(cut['computer'])
    A('computer case', tub, B.WHITE, C['case']['mass_kg'] * .85, 'electrical'); A('computer case lid', lid, B.WHITE, C['case']['mass_kg'] * .15, 'electrical')
    tub, lid = cased(C['battery_box'], Y['battery_box'], 40, 8, 'x-', lids[0])
    tub = tub.cut(cut['power']).cut(cut['battery_signal'])
    A('battery box', tub, (.86, .9, .97), C['battery_box']['mass_kg'] * .9, 'electrical'); A('battery box lid', lid, (.86, .9, .97), C['battery_box']['mass_kg'] * .1, 'electrical')
    for k, r, box, nm in (('case', 18, C['case'], 'computer'), ('battery_box', 8, C['battery_box'], 'battery')):
        x, y = Y[k][0], Y[k][1]
        co = case_corner.corner(r, box['w_mm'] / 2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = co
                if sx < 0: q = q.mirror('YZ')
                if sy < 0: q = q.mirror('XZ')
                A(f'case corner {nm} {sx} {sy}', q.translate((x + sx * box['l_mm'] / 2, y + sy * box['w_mm'] / 2, P.ZD)), GOLD, .034, 'electrical')
    for n, at, d in ports():
        A(f'cable port {n}', place_port(n, at, d), DK, .025, 'electrical')
    # cross bar, posts, button
    for s, n in sd:
        for t in (-1, 1): A(f'bar bracket {n} {t}', bracket(P.BAR_X + 10 * t, s * P.BAR_BR_Y, P.ZD, 0, 0, 0 if t > 0 else 180), DK, .012, 'frame')
    A('cross bar', beam(P.BAR_L, False).rotate((0, 0, 0), (0, 0, 1), 90).translate((P.BAR_X, -P.BAR_L / 2, P.ZD + 10)), B.ALU, P.BAR_L / 1000 * .454, 'frame')
    A('post socket gnss', post.socket(0), DK, .017, 'sensors'); A('post socket light', post.socket(P.LIGHT[1]), DK, .017, 'safety')
    t = lambda y, z1: cq.Workplane('XY', origin=(P.BAR_X, y, post.ZB + 4)).circle(8).circle(6.3).extrude(z1 - post.ZB - 4)
    A('GNSS post', t(0, P.GNSS_Z - 1), B.ALU, .085, 'sensors'); A('light post', t(P.LIGHT[1], post.LIGHT_Z - 1), B.ALU, .05, 'safety')
    A('post tie', post.tie(), DK, .021, 'sensors')
    A('kill link antenna', cq.Workplane('XY', origin=(P.BAR_X, P.LIGHT[1] + 34, post.TIE_Z + 2)).circle(4.5).extrude(170), B.BLACK, .02, 'safety')
    A('GNSS housing', post.gnss_base(), B.WHITE, C['gnss']['mass_kg'], 'sensors'); A('GNSS lid', post.gnss_lid(), B.WHITE, .02, 'sensors')
    A('light adapter', post.light_adapter(), DK, .016, 'safety')
    z = post.LIGHT_Z + 5
    for i, col in enumerate(((.2, .8, .35), (.95, .65, .1), (.85, .1, .12))):
        A(f'light tower {i + 1}', cq.Workplane('XY', origin=(P.BAR_X, P.LIGHT[1], z + 22 * i)).circle(18).extrude(21.5), col, C['light']['mass_kg'] / 3, 'safety')
    A('stop button box', es.body(), (.95, .8, .1), .097, 'safety'); A('stop button box lid', es.lid(), (.95, .8, .1), .023, 'safety')
    A('stop button', cq.Workplane('XY', origin=(es.X, es.YC, es.ZB + es.H + 3)).circle(12).extrude(10).faces('>Z').workplane().circle(20).extrude(16), B.RED, .075, 'safety')
    # camera
    A('camera mast head', mast.head(), DK, .089, 'sensors')
    for s, n in sd:
        for k in ('side', 'brace'):
            A(f'mast foot {k} {n}', mast.foot(k, s), DK, .019, 'sensors'); q, ln = mast.tube(k, s); A(f'mast leg {k} {n}', q, B.ALU, ln * 1e-3 * .195, 'sensors')
    lens = np.array([mast.CX + 24, 0, P.CAM[2] + 5])
    tilt = lambda q: cq.Workplane(obj=val(q)).rotate((0, 0, 0), (0, 1, 0), mast.TILT).translate(tuple(lens))
    A('camera wedge', mast.wedge().translate((mast.CX, 0, mast.ZT)), DK, .006, 'sensors')
    A('camera housing', tilt(cam.body()), B.BLACK, .042 + C['camera']['mass_kg'] * .4, 'sensors'); A('camera bezel', tilt(cam.bezel()), (.2, .22, .25), .01, 'sensors')
    A('camera window', tilt(cq.Workplane('XY').box(3, 49, 45).translate((1.6, 0, 0))), (.6, .8, .95), .009, 'sensors', alpha=.5)
    A('camera hood', tilt(cam.hood().translate((0, 0, 0))), B.BLACK, .011, 'sensors')
    # payload
    np_ = lambda q: q.translate((*P.NOZZLE, P.ZD))
    A('nozzle base', np_(nozzle.base()), B.BLUE, .04, 'payload'); A('nozzle yoke', np_(nozzle.yoke()), B.BLUE, .012, 'payload'); A('water nozzle', np_(nozzle.nozzle()), B.BLUE, .03, 'payload')
    A('nozzle servo', np_(cq.Workplane('XY').box(40, 20, 40).translate((-10, 0, nozzle.H0 - 28 + 20)).union(cq.Workplane('XY').box(54, 20, 2.5).translate((-10, 0, nozzle.H0 + 1.3)))), B.BLACK, .06, 'payload')
    ux, uy = P.PUMP
    A('water pump', cq.Workplane('YZ', origin=(ux - 60, uy, P.ZD + 38)).circle(30).extrude(120).union(cq.Workplane('XY').box(90, 62, 8).translate((ux, uy, P.ZD + 4))), B.BLACK, C['pump']['mass_kg'], 'payload')
    A('pump pickup', pickup.pickup().translate((P.PICKUP_X, -P.HS + float(P.L.half_breadth(P.PICKUP_X / 1000)) * 1000 + 1, 0)), B.BLUE, .041, 'payload')
    A('hydrophone pod', hydro.pod().translate((P.HYDRO_X, -P.HS, -.5)), DK, .086, 'payload')
    if ramp:
        for q in br.parts():
            n = q['name'].replace('_', ' ')
            if 'trough' in n: A(n, q['shape'], GOLD, q['shape'].Volume() * 1e-6 * 1.07 * .8, 'ball ramp')
        A('ball ramp gate', br.rocker_at(), B.RED, .025, 'ball ramp')
        A('ball ramp servo', br.local(cq.Workplane('XY').box(40, 41, 20).translate((br.PIV[0] + 10, br.RIB + 4 + 18, br.PIV[1])), br.GATE_S), B.BLACK, .06, 'ball ramp')
        for k, x in zip(('aft', 'fwd'), br.SUP):
            t, hd, ft, ln = br.support(x)
            A(f'ball ramp post {k}', t, B.ALU, ln * 1e-3 * .195, 'ball ramp'); A(f'ball ramp head {k}', hd, DK, .02, 'ball ramp'); A(f'ball ramp foot {k}', ft, DK, .018, 'ball ramp')
        for i, (x, z) in enumerate(br.balls()):
            A(f'racquetball {i + 1}', cq.Workplane('XY').sphere(28.4).translate((x, br.YR, z)), (.1, .3, .9), .04, 'ball ramp')
    a.add('wiring and fasteners', cq.Workplane('XY').box(1, 1, 1).translate((800, 0, 280)), B.BLACK, C['wiring']['mass_kg'] + C['tow_harness']['mass_kg'], group='')
    return a


def in_view(a, margin=0.):
    """Parts that show in the camera picture: any mesh point inside the full picture angle, seen from the lens."""
    c = P.D['camera']
    eye = np.array([mast.CX + 24 - 2, 0, P.CAM[2] + 5]); t = np.radians(-c['pitch_deg'])
    th = np.tan(np.radians(c['hfov_deg'] / 2 + margin)); tv = np.tan(np.arctan(np.tan(np.radians(c['hfov_deg'] / 2)) * c['height'] / c['width']) + np.radians(margin))
    out = []
    for p in a.parts:
        if p['name'].startswith(('camera', 'mast', 'wiring')): continue
        v = np.array([q.toTuple() for q in p['shape'].tessellate(1.0)[0]]) - eye
        f, u = v[:, 0] * np.cos(t) - v[:, 2] * np.sin(t), v[:, 0] * np.sin(t) + v[:, 2] * np.cos(t)
        k = (f > 1) & (np.abs(v[:, 1]) < f * th) & (np.abs(u) < f * tv)
        if k.any(): out.append((p['name'], int(k.sum())))
    return out


def lid_check(step=5, ramp=FITTED):
    """Smallest gap between each case lid and everything near it, through the whole swing [mm]."""
    near = [p for p in full(ramp=ramp).parts if p['name'].startswith(('ball ramp', 'camera', 'mast', 'GNSS', 'light', 'post', 'stop', 'kill', 'water', 'controller', 'speed'))]
    out = {}
    for k, lt, r, hinge in (('case', 45, 18, 'y-'), ('battery_box', 40, 8, 'x-')):
        g = (1e9, '', 0)
        for a in range(0, 101, step):
            l = val(cased(C[k], Y[k], lt, r, hinge, a)[1]); lb = l.BoundingBox()
            for p in near:
                b = p['shape'].BoundingBox()
                if max(b.xmin - lb.xmax, lb.xmin - b.xmax, b.ymin - lb.ymax, lb.ymin - b.ymax, b.zmin - lb.zmax, lb.zmin - b.zmax) > 30: continue
                g = min(g, (round(l.distance(p['shape']), 1), p['name'], a))
        out[k] = g
    return out


if __name__ == '__main__':
    ramp = FITTED or 'ramp' in sys.argv[1:]
    a = full(ramp=ramp)
    rows, tot, cg = a.mass_table()
    b = a.bbox()
    print('mass %.2f kg, CG x %.0f y %.0f z %.0f mm' % (tot, *(cg * 1000)), '| size', [round(b[k][1] - b[k][0]) for k in 'xyz'], 'top', round(b['z'][1]))
    g = {}
    for p in a.parts: g[p['group']] = g.get(p['group'], 0) + (p['mass'] or 0)
    print({k: round(v, 2) for k, v in g.items()})
    print('in the camera picture:', in_view(a) or 'nothing', '| within 1 degree of it:', in_view(a, 1.) or 'nothing')
    print('lids, smallest gap (mm, part, degrees open):', lid_check(ramp=ramp))
    for q in interference(a): print('overlap', q)
