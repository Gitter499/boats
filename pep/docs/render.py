"""Pictures for the build manual: pep/docs/img/*.png, each under 300 KB.

    python -W ignore pep/docs/render.py            # all, about a minute. Set up shared/render once: npm install && npm run build
    python -W ignore pep/docs/render.py 03 12      # some
Parts come from pep/drawings/parts.py (as they have to be made) and pep/cad/build.py (the rest)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'drawings'))
import parts as P                                     # noqa: E402

IMG = HERE / 'img'
TMP = Path(tempfile.gettempdir()) / 'pep_manual_stl'
D, Y, ST, F, C = P.D, P.Y, P.ST, P.F, P.C
WOOD, WOOD2, STEEL, ALU, GLASS, FOAM, NAVY, WHITE, GOLD, RED, BLACK, BLUE, GREEN, FILL, COPPER, PATCH = ((.82, .66, .44), (.70, .52, .32), (.62, .65, .69), (.78, .80, .83), (.45, .75, .70), (.95, .70, .78), (.05, .16, .36), (.93, .95, .97),
    (.93, .70, .13), (.82, .12, .12), (.13, .14, .16), (.12, .35, .65), (.13, .55, .33), (.95, .90, .70), (.80, .45, .20), (.55, .80, .45))
parts = {}


def tri_stl(path, tri):
    tri = np.asarray(tri, '<f4').reshape(-1, 3, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    rec = np.zeros(len(tri), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    rec['n'], rec['v'] = n, tri
    path.write_bytes(b'\0' * 80 + np.uint32(len(tri)).tobytes() + rec.tobytes())


def add(name, shape, color, alpha=1.0):
    fn = name.replace(' ', '_') + '.stl'
    if isinstance(shape, np.ndarray): tri_stl(TMP / fn, shape)
    else:
        s = P.B.cq.Compound.makeCompound(shape.vals()) if isinstance(shape, cq.Workplane) else shape
        s.exportStl(str(TMP / fn), .3, .25)
    parts[name] = dict(name=name, file=fn, color=color, alpha=alpha)


def skin(a, b, t, side):
    """Panel of thickness t between two matching curves."""
    u = np.linspace(0, 1, 5)[:, None, None]
    g = a[None] * (1 - u) + b[None] * u
    n = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0)); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
    lo, hi = g, g + n * t * side
    q = lambda A, B, C_, D_: [A, B, C_, A, C_, D_]
    out = []
    for i in range(g.shape[0] - 1):
        for j in range(g.shape[1] - 1):
            for h in (lo, hi): out += q(h[i, j], h[i + 1, j], h[i + 1, j + 1], h[i, j + 1])
    for j in range(g.shape[1] - 1):
        for i in (0, -1): out += q(lo[i, j], lo[i, j + 1], hi[i, j + 1], hi[i, j])
    for i in range(g.shape[0] - 1):
        for j in (0, -1): out += q(lo[i, j], lo[i + 1, j], hi[i + 1, j], hi[i, j])
    return np.array(out)


def tube(pts, r=4):
    w = cq.Workplane('XY')
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = cq.Vector(*map(float, a)), cq.Vector(*map(float, b)); d = b - a
        w = w.add(cq.Solid.makeCylinder(r, d.Length, a, d)).add(cq.Solid.makeSphere(r, a, cq.Vector(0, 0, 1), -90, 90, 360))
    return cq.Workplane(obj=cq.Compound.makeCompound(w.vals()))


def box(l, w, h, p): return cq.Workplane('XY').box(l, w, h).translate(tuple(p))


def scene():
    TMP.mkdir(exist_ok=True)
    pn = P.panels()
    mir = np.array([1, -1, 1])
    for n, sd in (('bottom', 1), ('side', 1)):
        a, b = pn[n]['pa'], pn[n]['pb']
        t = skin(a, b, 4, 1)
        c = t.reshape(-1, 3).mean(0)
        if n == 'bottom' and t[:, 2].min() < -.5 or n == 'side' and t[:, 1].max() > b[:, 1].max() + .5: t = skin(a, b, 4, -1)
        add(f'{n} port', t, WOOD); add(f'{n} stbd', t * mir, WOOD)
        for k in ('glass', 'paint'):
            s = skin(a, b, 1.2, 1)
            if n == 'bottom' and s[:, 2].min() > -.5 or n == 'side' and s[:, 1].max() < b[:, 1].max() + .5: s = skin(a, b, 1.2, -1)
            col = {'glass': GLASS if n == 'bottom' else PATCH, 'paint': NAVY}[k]
            add(f'{k} {n} port', s, col); add(f'{k} {n} stbd', s * mir, col)
        if n == 'bottom':                             # inside glass, a skin just above the panel
            up = np.array([0, 0, 5.2])
            add('inner glass port', skin(a + up, b + up, .6, 1), GLASS); add('inner glass stbd', skin(a + up, b + up, .6, 1) * mir, GLASS)
        fa, fb = (np.c_[pn[n][k], 0 * pn[n][k][:, 0]] for k in 'ab')
        for i, (sg, off) in enumerate(((1, 0), (-1, 1))):
            y0 = {'bottom': 0, 'side': 520}[n] + (off * 500 if n == 'bottom' else off * 500)
            z = np.array([1, sg, 1]); o = np.array([0, y0, 0])
            add(f'flat {n} {i}', skin(fa * z + o, fb * z + o, 4, 1), WOOD)
    # stitches
    wire = []
    for c, m in ((pn['bottom']['pa'], (1,)), (pn['bottom']['pb'], (1, -1))):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        for q in np.r_[50:s[-1] - 25:100]:
            p = np.array([np.interp(q, s, c[:, i]) for i in range(3)])
            for g in m: wire.append(cq.Workplane('XY').box(3, 26, 9).translate(tuple(p * [1, g, 1] + [0, 0, -1])))
    w = wire[0]
    add('stitches', cq.Workplane(obj=cq.Compound.makeCompound([q.val() for q in wire])), COPPER)
    # seams: fillets and tape
    for nm, h, col, inn in (('fillet', 9, FILL, 1), ('tape', 1, PATCH, 2)):
        k = pn['bottom']['pa'] + [0, 0, 4]; c = pn['bottom']['pb']
        i = pn['bottom']['pa'][:, 0] < 2000
        wd = 22 if nm == 'fillet' else 38
        up = {'fillet': 10, 'tape': 15}[nm]
        L_, R_ = k + [0, wd, up], k + [0, -wd, up]
        add(f'{nm} keel', skin(L_[i], R_[i], 2, 1), col)
        dy = {'fillet': (-22, 0), 'tape': (-36, 2)}[nm]
        lo = c + [0, dy[0] - 5, -dy[0] * 0 - (abs(dy[0]) * .36) + 7]; hi = c + [0, dy[1] - 1, abs(dy[0]) + 5]
        for g, sd in ((1, 'port'), (-1, 'stbd')): add(f'{nm} chine {sd}', skin(lo[i], hi[i], 2, 1) * [1, g, 1], col)
    B = P.built()
    cols = {'shaft': STEEL, 'propeller': GOLD, 'tail cone': GOLD, 'stern tube': STEEL, 'seal housing': ALU, 'thrust block': ALU, 'collar aft': BLACK, 'collar fwd': BLACK, 'coupling': RED, 'motor': BLACK, 'motor plate': ALU, 'cooling tube': COPPER,
            'strut': STEEL, 'strut angle port': ALU, 'strut angle stbd': ALU, 'rudder blade': ALU, 'rudder stock': STEEL, 'rudder bracket': ALU, 'rudder backing plate': ALU, 'plate angle port': ALU, 'plate angle stbd': ALU}
    for n, s in B.items(): add(n, s, cols.get(n, WOOD2))
    a, _, _ = P.B.build()
    for q in a.parts:
        n = q['name']
        if n not in parts and n not in ('hull shell', 'wiring and fasteners'): add(n.replace(' (15 lb)', ''), q['shape'], q['color'])
    # supports
    z = lambda i: Y['battery'][i][2] - 35
    br = [P.bearer(x, sg * 66, sg * 172, 68) for x in (390, 570) for sg in (1, -1)] + [P.bearer(x, -90, -138, z(0)) for x in (760, 870)] + [P.bearer(x, -140, -186, z(1)) for x in (760, 870)] + [P.bearer(x, 92, 156, 82) for x in (785, 850)]
    br += [P.bearer(x, sg * 4, sg * 146, 69) for x in (990, 1230) for sg in (1, -1)]
    add('bearers', cq.Workplane(obj=cq.Compound.makeCompound([b.val() for b in br])), WOOD2)
    sh = P.L.curves(401)[2] * 1000
    j = (sh[:, 0] > 20) & (sh[:, 0] < 2120)
    q = sh[j]
    for g, sd in ((1, 'port'), (-1, 'stbd')):
        t = skin(q - [0, 5, 18], q - [0, 5, 0], 12, 1)
        if t[:, 1].max() > q[:, 1].max(): t = skin(q - [0, 5, 18], q - [0, 5, 0], 12, -1)
        add(f'sheer strip {sd}', t * [1, g, 1], WOOD2)
    k = P.L.curves(401)[0] * 1000
    zk = lambda x: float(np.interp(x, k[:, 0], k[:, 2]))
    ang = np.degrees(np.arctan2(zk(2080) - zk(2070), 10))
    blk = cq.Workplane('XY').box(120, 60, 18).translate((0, 0, 14)).rotate((0, 0, 0), (0, 1, 0), -ang).translate((2075, 0, zk(2075)))
    add('stem block', blk, WOOD2)
    ub = [cq.Workplane('XY', origin=(sg * 30.2, 0, -20)).circle(4.76).extrude(62) for sg in (1, -1)]
    arc = cq.Workplane('XZ', origin=(0, 0, 0)).moveTo(-30.2, -20).threePointArc((0, -50.2), (30.2, -20))
    ub.append(cq.Workplane('XY', origin=(-30.2, 0, -20)).circle(4.76).sweep(arc))
    ub = cq.Workplane(obj=cq.Compound.makeCompound([u.val() for u in ub])).rotate((0, 0, 0), (0, 1, 0), -ang).translate((2075, 0, zk(2075)))
    add('U-bolt', ub, STEEL)
    add('alignment bar', P.cyl(P.SD, 900, -120).val().moved(P.loc(0)), RED)
    add('shear pin', cq.Workplane('XY', origin=(P.PIN_S, 0, -9.5)).circle(1.5).extrude(19).val().moved(P.loc(0)), GOLD)
    add('foredeck doubler', cq.Workplane('XY').box(400, 180, 4).translate((1825, 0, 297)), WOOD2)
    add('ledge', cq.Workplane('XY', origin=(760, 0, 316)).rect(1092, 362).rect(1068, 338).extrude(12), WOOD2)
    # cooling loop, push rod, wires
    add('hose in', tube([(300, -90, -14), (300, -90, 60), (330, -60, 130), (690, -30, 130), (728, -26, 45)]), BLUE)
    add('hose link', tube([(728, 26, 45), (715, 60, 150), (815, 110, 150), (815, 124, 124)]), BLUE)
    add('hose out', tube([(770, 124, 118), (740, 130, 205), (300, -130, 212), (0, -130, 200), (-14, -130, 199)]), (.35, .65, .85))
    add('push rod', tube([(-90, 48, 219), (70, 60, 226)], 2), STEEL)
    add('controller plate', box(110, 65, 6, (815, 124, 84)), ALU)
    wz = 280
    add('battery leads', tube([(815, -130, 140), (860, -150, 250), (930, -110, 230), (1330, -120, wz), (1440, 60, wz), (1450, 125, 296)], 5), RED)
    add('return to case', tube([(1450, 135, 296), (1330, 125, wz), (1290, 100, 230), (1200, 60, 215)], 5), (.95, .45, .2))
    add('motor leads', tube([(860, 124, 104), (900, 80, 110), (880, 20, 90), (868, 0, 75)], 5), BLUE)
    add('stop loop', tube([(1200, 0, 215), (1330, 0, wz), (1450, 0, 300)], 2.5), (.2, .5, .9))
    add('mast cable', tube([(1200, -30, 215), (1330, -40, 270), (1620, 0, 250), (1720, 0, 300)], 2.5), GREEN)
    add('servo cable', tube([(980, 90, 215), (900, 100, 240), (600, 160, 250), (90, 95, 250)], 2.5), GOLD)
    add('pump', cq.Workplane('XY', origin=(300, 0, 16)).circle(30).extrude(60), BLACK)
    add('pipe', cq.Workplane('XZ', origin=(718, 400, -14)).circle(14).extrude(800), RED)
    (TMP / 'manifest.json').write_text(json.dumps(list(parts.values())))


HULL = ['bottom port', 'bottom stbd', 'side port', 'side stbd', 'transom']
FR = ['frame A', 'frame B', 'collision bulkhead']
WEB = ['strut web', 'thrust web', 'engine bed port', 'engine bed stbd', 'bearers', 'rudder backing plate', 'transom pad']
FOAMS = ['side flotation foam port', 'side flotation foam stbd']
PAINT = ['paint bottom port', 'paint bottom stbd', 'paint side port', 'paint side stbd', 'transom', 'deck', 'hatch coaming']
LINE = ['shaft', 'stern tube', 'seal housing', 'collar aft', 'thrust block', 'collar fwd', 'coupling']
at = lambda s, dz=0: [float(q) for q in P.along(s) + [0, 0, dz]]
V = lambda az, el, dist=1.75, target=None, fov=28: dict(az=az, el=el, dist=dist, target=target, fov=fov)
lab = lambda **k: [dict(text=t.replace('_', ' '), at=list(map(float, p))) for t, p in k.items()]


def jobs():
    J = {}
    J['01-panels'] = dict(only=['flat *'], view=V(-90, 62, 1.35), labels=lab(bottom=(500, 110, 4), side=(500, 640, 4), transom_end=(0, 330, 4), bow_end=(2230, 640, 4)))
    J['02-stitched'] = dict(only=HULL + ['stitches'], view=V(-140, 32, 1.45), labels=lab(copper_stitch_every_100=(850, -210, 76), transom_with_pad_goes_in_first=(0, 60, 200), chine=(1150, 208, 78), keel=(60, 0, 3)))
    J['03-frames'] = dict(only=HULL + FR + ['stitches', 'transom pad'], view=V(-125, 42, 1.4), labels=lab(frame_A_x_170=(170, 120, 295), frame_B_x_930=(930, 120, 295), collision_bulkhead_x_1620=(1620, 60, 300), transom_pad=(12, 0, 300)))
    J['04-fillets'] = dict(only=HULL + ['fillet *', 'transom pad'], view=V(-125, 46, .75, [420, 0, 80]), labels=lab(keel_fillet=(700, 0, 12), chine_fillet=(800, 190, 84), transom_pad=(12, 0, 300)))
    J['05-inside-glass'] = dict(only=HULL + ['tape chine *', 'inner glass *', 'transom pad'], view=V(-118, 50, 1.25), labels=lab(glass_6_oz_on_the_bottom=(600, 80, 40), tape_75_wide_on_the_chine=(1250, 200, 110)))
    J['06-webs-and-bearers'] = dict(only=HULL + FR + WEB + ['inner glass *'], hide=['side stbd'], view=V(-100, 48, .95, [560, 0, 60]), labels=lab(strut_web=(30, -100, 85), backing_plate=(20, 0, 130), payload_bearers=(480, -120, 68), thrust_web=(690, -190, 90), engine_beds=(900, -66, 60), battery_bearers=(815, -150, 80), controller_bearers=(820, 125, 82), case_bearers=(1230, 100, 69)))
    J['07-bow'] = dict(only=HULL + ['collision bulkhead', 'stem block', 'U-bolt', 'sheer strip *', 'foredeck doubler'], hide=['side stbd', 'bottom stbd'], view=V(-70, 22, .52, [1900, 0, 200]), offsets={'foredeck doubler': [0, 0, 70]},
                       labels=lab(U_bolt=(2100, -5, 130), stem_block=(2060, -30, 200), sheer_strip=(1800, 170, 292), doubler_goes_on_the_deck=(1800, 60, 370), bulkhead=(1620, -80, 220)))
    J['08-foam'] = dict(only=HULL + FR + WEB + FOAMS + ['sheer strip *'], view=V(-125, 45, 1.35), labels=lab(foam_in_three_lengths_a_side=(550, 220, 300), top_level_with_the_frames=(1250, 210, 300)))
    J['09-deck'] = dict(only=HULL + FR + WEB + FOAMS + ['sheer strip *', 'deck', 'foredeck doubler'], offsets={'deck': [0, 0, 160], 'foredeck doubler': [0, 0, 156]}, view=V(-130, 34, 1.45), labels=lab(deck=(1450, -100, 464), glue_on_strip_foam_and_frames=(700, -262, 300)))
    J['10-outside-glass'] = dict(only=['glass *', 'transom', 'deck'], view=V(-128, -28, 1.4), labels=lab(bottom_6_oz=(900, -110, 38), sides_4_oz=(900, -240, 190), overlap_50_past_the_chine=(1300, -207, 80)))
    J['11-hatch'] = dict(only=PAINT + ['ledge', 'hatch cover'], offsets={'hatch cover': [0, 0, 170]}, view=V(-130, 32, 1.4), labels=lab(cover_with_skirt=(700, 0, 504), ledge_carries_the_seal=(400, -175, 330), coaming=(1294, 0, 328)))
    J['12-alignment'] = dict(only=HULL + ['strut', 'strut angle *', 'strut web', 'stern tube', 'seal housing', 'thrust web', 'thrust block', 'alignment bar', 'frame A'], ghost=HULL + ['frame A'], view=V(-108, 14, .72, [330, 0, -10]),
                             labels=lab(alignment_bar=at(300), strut=(41, -40, -30), strut_web=(30, 100, 85), hull_tube=at(480, 8), seal_housing=at(590, 13), thrust_block=at(675, 18), thrust_web=(690, -170, 90)))
    J['13-thrust'] = dict(only=LINE + ['thrust web'], view=V(-125, 28, .55, at(660, 10)), ghost=['thrust web'], offsets={'collar aft': [-45, 0, -8], 'stern tube': [-20, 0, -3.5], 'seal housing': [-20, 0, -3.5], 'coupling': [35, 0, 6]},
                          labels=lab(seal_housing=(np.array(at(590, 13)) - [20, 0, 3]), aft_collar_takes_the_thrust=(np.array(at(659, 9)) - [45, 0, 8]), block_with_two_bearings=at(675, 18), thrust_web=(675, 150, 85), coupling=(np.array(at(750, 15)) + [35, 0, 6])))
    J['14-motor'] = dict(only=['motor', 'motor plate', 'cooling tube', 'plate angle *', 'coupling', 'engine bed *', 'shaft', 'thrust web', 'thrust block', 'collar fwd', 'bottom port', 'bottom stbd'], ghost=['bottom port', 'bottom stbd'], view=V(-142, 34, .27, [760, 0, 50]),
                         labels=lab(motor=at(840, 40), plate_with_groove=at(764, 40), angle_slotted=(715, 57, 62), engine_bed=(890, -66, 60), coupling=at(745, 15), thrust_web=(672, 120, 95)))
    J['15-propeller'] = dict(only=['shaft', 'propeller', 'tail cone', 'shear pin', 'strut'], offsets={'propeller': [-60, 0, -10.6], 'tail cone': [-120, 0, -21.2]}, view=V(-120, 18, .42, at(-55)),
                             labels=lab(tail_cone_with_split_pin=(np.array(at(-35, 10)) - [120, 0, 21]), propeller=(np.array(at(0, 60)) - [60, 0, 11]), shear_pin_in_the_shaft=at(P.PIN_S, 9), strut_barrel=at(50, 12)))
    J['16-rudder'] = dict(only=['rudder blade', 'rudder stock', 'rudder bracket', 'transom', 'transom pad', 'rudder servo', 'push rod', 'tiller arm', 'propeller', 'tail cone', 'strut', 'rudder backing plate', 'trim tab *'], ghost=['transom', 'transom pad'],
                          offsets={'tiller arm': [0, 0, 75]}, view=V(-150, 16, 1.25, [-20, 0, 60]), labels=lab(rudder=(-95, 0, -60), bracket=(-60, -15, 115), tiller=(-90, 40, 221), push_rod_through_a_bellows=(0, 54, 222), servo=(70, 95, 245), trim_tab=(-15, -110, 42), tapped_backing_plate=(20, -30, 130)))
    J['17-cooling'] = dict(only=HULL + ['hose *', 'motor', 'motor plate', 'cooling tube', 'controller plate', 'esc', 'engine bed *', 'strut'], ghost=HULL, view=V(-120, 34, .8, [430, 0, 100]), labels=lab(scoop=(300, -90, -10), motor_plate=at(764, 42), controller_on_its_plate=(815, 124, 116), outlet_z_200=(-14, -130, 199), hose_above_the_waterline=(500, -50, 130)))
    J['18-wiring'] = dict(only=HULL + ['deck', 'battery *', 'esc', 'power box', 'motor', 'battery leads', 'return to case', 'motor leads', 'stop loop', 'mast cable', 'servo cable', 'emergency stop button', 'main disconnect switch', 'GNSS and compass mast', 'kill link antenna', 'status light', 'rudder servo'],
                          ghost=HULL + ['deck'], view=V(-112, 38, 1.15, [900, 0, 150]), labels=lab(battery_packs=(815, -140, 150), controller=(815, 130, 116), power_and_autopilot_case=(1110, -100, 216), red_button=(1450, 0, 348), disconnect=(1450, 130, 345), mast=(1720, 0, 520), servo=(70, 95, 250), twisted_pair_to_the_disconnect=(1330, 20, 282)))
    J['19-loaded'] = dict(only=HULL + ['deck', 'hatch coaming', 'battery 6S*', 'payload *', 'esc', 'power box', 'motor', 'motor plate', 'coupling', 'shaft', 'thrust block', 'thrust web', 'seal housing', 'stern tube', 'engine bed *', 'pump', 'frame *', 'bearers'], view=V(-90, 86, .78, [760, 0, 200]),
                          labels=lab(payload=(480, -118, 112), payload_=(480, 118, 112), packs=(815, -125, 140), controller=(815, 124, 116), case=(1110, 0, 216), pump=(300, 0, 76)))
    run = ['shaft', 'strut', 'propeller', 'tail cone', 'rudder blade', 'rudder stock', 'rudder bracket', 'trim tab *', 'emergency stop button', 'main disconnect switch', 'GNSS and compass mast', 'kill link antenna', 'status light', 'U-bolt', 'stern tube']
    J['20-finished'] = dict(only=PAINT + ['hatch cover'] + run, view=V(-40, 24, 1.25), water=110)
    J['21-balance'] = dict(only=PAINT + ['hatch cover', 'pipe'] + run, view=V(-90, 8, 1.6, [800, 0, 150]), labels=lab(pipe_718_from_the_transom=(718, -390, -14)))
    J['22-stern'] = dict(only=PAINT + run, view=V(-150, -12, .7, [150, 0, 30]), labels=lab(propeller=at(0, 60), strut=(41, -40, -30), trim_tab=(-12, -120, 45), hull_tube=at(445, -8), rudder=(-95, 0, -100)))
    return J


def diagrams():
    from drawing import Sheet, THIN
    kw = dict(frame=False)
    save = lambda s, n: (s.save(TMP / n, dpi=150), (TMP / f'{n}.png').replace(IMG / f'{n}.png'))
    # lofting
    s = Sheet('lofting', size=(230, 112), **kw)
    pn = P.panels()['bottom']; x0, x1 = 1300, 2239
    q = lambda e: np.array([(x, P.edge_y(e, x)) for x in range(1300, 2201, 100)] + [tuple(e[-1])])
    v = s.outline([q(pn['b']), q(pn['a'])], at=(112, 62), scale=.2, closed=False)
    v.line([(x0 - 20, 0), (x1 + 20, 0)], THIN)
    for x in range(1300, 2201, 100):
        for e in (pn['a'], pn['b']):
            y = P.edge_y(e, x); s.line([v.at((x, y)) - [1, 0], v.at((x, y)) + [1, 0]], .4, '#b3261e'); s.line([v.at((x, y)) - [0, 1], v.at((x, y)) + [0, 1]], .4, '#b3261e')
        v.line([(x, 0), (x, P.edge_y(pn['b'], x))], .12, '#7d8fa3'); v.label((x, 0), str(x), 2.2, dy=-4)
    for k in (3, 8): v.line(q(pn['b']) + [0, k + 2], .25, '#8a5a1a')
    v.dim((1700, 0), (1700, P.edge_y(pn['b'], 1700)), 5, 'v', text='chine {}').dim((1900, 0), (1900, P.edge_y(pn['a'], 1900)), 5, 'v', text='keel {}')
    v.leader((1600, P.edge_y(pn['b'], 1600) + 8), 'batten bent round the nails', dx=8, dy=12).leader((2000, P.edge_y(pn['b'], 2000)), 'nail at each mark', dx=16, dy=16).leader((1350, 0), 'base line, straight within 0.5', dx=14, dy=-14)
    s.text((8, 104), 'Bottom panel, front half. Mark both offsets at every 100, then join them with the batten', 3, bold=True)
    save(s, 'd1-lofting')
    # layers and fillet
    s = Sheet('layers', size=(240, 150), **kw)
    x = 14
    for t, rows in (('Bottom', ['6 oz glass, inside', '4 mm okoume', '6 oz glass, outside', 'paint']), ('Sides', ['2 coats of epoxy, inside', '4 mm okoume', '4 oz glass, outside', 'paint']), ('Deck', ['2 coats of epoxy, below', '4 mm okoume', '4 oz glass, on top', 'paint'])):
        s.text((x, 138), t, 3.2, bold=True); y = 132
        rows = rows if t != 'Deck' else rows
        for nm in rows:
            h = 13 if 'okoume' in nm else 5
            y -= h
            c = '#e2c99b' if 'okoume' in nm else '#9fc9c2' if 'glass' in nm else '#0d295c' if nm == 'paint' else '#f0e2a8'
            s._fill([np.array([(x, y), (x + 30, y), (x + 30, y + h), (x, y + h)])], fc=c); s.line([(x, y), (x + 30, y), (x + 30, y + h), (x, y + h), (x, y)], .2)
            s.text((x + 32, y + h / 2), nm, 2.3, va='center')
        x += 76
    c = s.outline([[(-60, 21.8), (0, 0), (60, 21.8), (60, 26), (0, 4.3), (-60, 26)]], at=(68, 50), scale=.85)
    a = np.linspace(-20, 20, 30)
    f = np.array([(k, 4.3 + abs(k) * .364) for k in a]); g = np.array([(k, 8.9 + k * k * .0085) for k in a[::-1]])
    s._fill([np.r_[f, g] * c.scale + c.off], fc='#c9a44c')
    c.dim((-15, 11), (15, 11), 12, 'h', text='30 wide').leader((-40, 19), 'panel', dx=6, dy=18)
    s.text((14, 20), 'Keel, inside. Tape 75 wide goes on\ntop while the fillet is still soft', 2.6, bold=True)
    c = s.outline([[(0, 0), (-60, -21.8), (-58, -26), (4, -4.4)], [(0, 0), (12.6, 43), (16.5, 42), (4, -4.4)]], at=(188, 55), scale=.85)
    a = np.linspace(0, 1, 20)
    P0_, P1, P2 = np.array([-19., -6.9]), np.array([0, 0]), np.array([5.8, 19.7])
    cur = np.array([(1 - t) ** 2 * P0_ + 2 * t * (1 - t) * (P1 + [-3.5, 3]) + t * t * P2 for t in a])
    s._fill([np.r_[cur, [P1]] * c.scale + c.off], fc='#c9a44c')
    c.leader((-6, 3), 'fillet radius 15:\na 30 mm disc must fit', dx=-22, dy=16).leader((12, 42), 'side', dx=8, dy=0)
    s.text((150, 14), 'Chine, inside, port side', 2.6, bold=True)
    save(s, 'd2-layers-and-fillets')
    # coupling check
    s = Sheet('align', size=(240, 130), **kw)
    v = s.outline([[(0, -5), (70, -5), (70, 5), (0, 5)], [(70, -15), (81, -15), (81, 15), (70, 15)], [(94, -15), (105, -15), (105, 15), (94, 15)], [(105, -40), (170, -40), (170, 40), (105, 40)]], at=(125, 58), scale=1)
    v.centerline((-8, 0), (178, 0))
    v.line([(76, 15), (76, 28)], .4); v.line([(76, 28), (40, 40)], .4)
    th = np.linspace(0, 2 * np.pi, 40); v.line(np.c_[32 + 9 * np.cos(th), 42 + 9 * np.sin(th)], .5); v.line([(32, 42), (37, 47)], .4, '#b3261e')
    v.line([(99.5, 15), (99.5, 24), (76, 24)], .4)
    v.leader((25, 36), 'dial gauge on an arm\nclamped to the shaft hub', dx=-8, dy=-15).leader((99.5, 15.2), 'tip runs on the motor hub.\nTurn both one full turn', dx=8, dy=38).leader((87.5, -15), 'gap: feeler at 4 places,\nequal within 0.25', dx=-30, dy=-18).leader((140, -20), 'motor', dx=34, dy=-6).leader((10, -5), 'shaft', dx=-6, dy=-12)
    s.text((8, 122), 'Alignment at the coupling. Spider out. Total reading 0.4 or less', 3, bold=True)
    save(s, 'd3-coupling-check')
    # bench chain
    s = Sheet('bench', size=(230, 100), **kw)
    def bx(x, y, w, h, t, c='white'):
        s._fill([np.array([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])], fc=c); s.line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], .35)
        s.text((x + w / 2, y + h / 2), t, 2.4, ha='center', va='center')
    bx(8, 46, 36, 18, 'bench supply\n12 V, limit 1 A', '#dfe9f3'); bx(62, 40, 42, 30, 'kill board', '#e4f0df'); bx(62, 80, 42, 11, 'red button', '#f6d9d6'); bx(8, 14, 36, 14, 'handheld\n(radio)', '#dfe9f3')
    bx(124, 60, 40, 14, 'contactor coil', '#f7ecd0'); bx(124, 36, 40, 14, 'throttle output J6', '#f7ecd0'); bx(182, 60, 40, 14, 'meter on the\nmain contacts'); bx(182, 36, 40, 14, 'meter or scope'); bx(62, 14, 42, 14, 'reset button, lamps')
    for p, q in (((44, 55), (62, 55)), ((104, 67), (124, 67)), ((104, 43), (124, 43)), ((164, 67), (182, 67)), ((164, 43), (182, 43)), ((83, 28), (83, 40)), ((83, 80), (83, 70)), ((40, 28), (62, 43))): s.arrow(p, q)
    s.text((112, 20), 'No packs, no motor, no controller connected.', 2.6, bold=True); s.text((112, 14), 'Coat the board only after every test passes.', 2.6)
    save(s, 'd4-kill-board-bench')


def main(keys):
    IMG.mkdir(exist_ok=True); TMP.mkdir(exist_ok=True)
    if not keys or any(k.startswith('d') for k in keys): diagrams()
    if keys and all(k.startswith('d') for k in keys): return
    scene()
    IMG.mkdir(exist_ok=True)
    J = [dict(j, out=str(TMP / f'{k}.png'), manifest=str(TMP / 'manifest.json'), width=1400, height=820) for k, j in jobs().items() if not keys or any(k.startswith(q) for q in keys)]
    n = 4
    ps = []
    for i in range(n):                                # four browsers side by side
        f = TMP / f'job{i}.json'; f.write_text(json.dumps(J[i::n]))
        if J[i::n]: ps.append(subprocess.Popen(['node', str(P.ROOT / 'shared/render/render.mjs'), str(f)], cwd=P.ROOT, stdout=subprocess.DEVNULL))
    if any(p.wait() for p in ps): raise SystemExit('render failed')
    from PIL import Image
    for j in J:
        o = IMG / Path(j['out']).name
        Image.open(j['out']).convert('RGB').quantize(128, dither=Image.Dither.NONE).save(o, optimize=True)
        print(o.name, o.stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main(sys.argv[1:])
