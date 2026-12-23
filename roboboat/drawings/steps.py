"""Pictures for the build manual.   python roboboat/drawings/steps.py [name ...]   -> roboboat/docs/img/step_*.png   (about a minute)"""
import sys
from pathlib import Path
import numpy as np
import cadquery as cq
import yaml
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import params as P                                     # noqa: E402
import assembly as A                                   # noqa: E402
import make as M                                       # noqa: E402
import pictures as V                                   # noqa: E402
import ball_ramp as br                                 # noqa: E402

IMG = P.ROOT / 'roboboat/docs/img'
FOAM, FOAM2, PLY, GLASS, WIRE, TIM = (.95, .60, .70), (.90, .50, .62), A.PLY, (.80, .88, .86), (.85, .1, .12), (.86, .72, .50)
C, Y = P.C, P.Y
box = lambda x, y, z, at: cq.Workplane('XY').box(x, y, z).translate(at)
W = lambda s: cq.Workplane(obj=A.val(s))


def pl(name, shape, color, alpha=1):
    return dict(name=name, shape=shape, color=color, alpha=alpha)


def slab(pts, t, plane, off):
    """Extrude a 2-D outline: plane 'XZ' (side view, thickness along y) or 'XY'."""
    w = cq.Workplane(plane).polyline([tuple(map(float, q)) for q in pts]).close()
    return w.extrude(-t if plane == 'XZ' else t).translate((0, off, 0) if plane == 'XZ' else (0, 0, off))


def tube(pts, d):
    p = [cq.Vector(*map(float, q)) for q in pts]
    out = None
    for a, b in zip(p[:-1], p[1:]):
        s = cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, (b - a).Length, a, b - a)).union(cq.Workplane('XY').sphere(d / 2).translate(b.toTuple()))
        out = s if out is None else out.union(s)
    return out


PROF = np.r_[np.array([(x * 1000, float(P.L.keel(x)) * 1000) for x in np.linspace(0, P.L.LOA, 60)]), [[P.LOA, P.DZ], [0, P.DZ]]]
PLAN = np.array([(x * 1000, float(P.L.half_breadth(x)) * 1000) for x in np.linspace(0, P.L.LOA, 60)])
PLAN = np.r_[PLAN, PLAN[::-1] * [1, -1]]


def s_profile():
    o = []
    for k in range(3):
        o.append(pl(f'plank {k + 1}', slab(PROF, 50.4, 'XZ', -76.2 + 50.8 * k), FOAM if k % 2 else FOAM2))
    waste = box(P.LOA, 152, 200, (P.LOA / 2, 0, 100)).cut(slab(PROF, 170, 'XZ', -85))
    o.append(pl('waste', waste.translate((0, 0, -28)), FOAM, .35))
    for s in (-1, 1): o.append(pl(f'template {s}', slab(PROF, 5, 'XZ', 78 if s > 0 else -83), PLY))
    zx = lambda x: float(P.L.keel(x / 1000)) * 1000
    o.append(pl('hot wire', tube([(1480, -190, zx(1480) - 2), (1480, 190, zx(1480) - 2)], 5), WIRE))
    for s in (-1, 1): o.append(pl(f'bow {s}', tube([(1480, s * 190, zx(1480) - 2), (1480, s * 190, -150)], 14), A.B.GREY))
    o.append(pl('bow bar', tube([(1480, -190, -150), (1480, 190, -150)], 14), A.B.GREY))
    return o, dict(az=-62, el=16, dist=1.45), [('three dry planks, deck edges up and level', (500, 0, 200)), ('profile template on both sides', (900, -83, 120)), ('hot wire', (1480, -150, 16)), ('waste: keep it', (150, -76, -10))], {}


def s_plan():
    blk = slab(PROF, 152.4, 'XZ', -76.2)
    waste = box(P.LOA, 152, 199, (P.LOA / 2, 0, 100)).cut(slab(PROF, 170, 'XZ', -85))
    o = [pl('glued block', blk, FOAM), pl('offcut taped back', waste, FOAM2),
         pl('plan template top', slab(PLAN, 5, 'XY', 201), PLY), pl('plan template bottom', slab(PLAN, 5, 'XY', -6), PLY)]
    o.append(pl('hot wire', tube([(1250, -71, -110), (1250, -71, 310)], 5), WIRE))
    return o, dict(az=-60, el=28, dist=1.5), [('glued block', (300, -76, 90)), ('first offcut taped back on', (60, -70, 14)), ('plan template, top and bottom', (800, 0, 206)), ('hot wire, upright', (1250, -71, 280)), ('saw and sand the last 150 mm', (1700, 0, 206))], {}


def core(s=1):
    c = W(A.B.hull(s * P.L.SEP / 2))
    for i in (0, 1): c = c.cut(A.hp_top(i, s)).cut(A.hp_bot(i, s)).cut(box(140, 200, 12, (P.XB[i], s * P.HS, P.DZ - 5.9)))
    return c


def s_hard():
    o = [pl('core', core(), FOAM)]
    for i in (0, 1):
        o.append(pl(f'top {i}', A.hp_top(i, 1).translate((0, 0, 90)), PLY)); o.append(pl(f'bot {i}', A.hp_bot(i, 1).translate((0, 0, -90)), PLY))
        for dx in (-20, 20):
            for dy in (-10, 10): o.append(pl(f'nut {i}{dx}{dy}', cq.Workplane('XY', origin=(P.XB[i] + dx, P.HS + dy, P.DZ + 58)).circle(9).extrude(1.6).union(cq.Workplane('XY', origin=(P.XB[i] + dx, P.HS + dy, P.DZ + 58)).circle(3.9).extrude(9)), A.B.ALU))
    return o, dict(az=-60, el=20, dist=1.4), [('deck hardpoint', (P.XB[1], P.HS, 290)), ('tee nuts from below', (P.XB[0] + 20, P.HS - 10, 262)), ('pocket 12.5 mm deep', (P.XB[0], P.HS - 60, 194)), ('bottom hardpoint', (P.TX[1], P.HS - 20, -70)), ('shaped foam core', (900, P.HS - 76, 100))], {}


def flip(sh):
    return W(sh).rotate((0, 0, 0), (1, 0, 0), 180)


def s_glass():
    h = W(A.B.hull(0)); o = [pl('hull', flip(h), FOAM)]
    xs = np.linspace(0, P.L.LOA, 24)
    def cloth(t, z0):
        secs = []
        for x in xs:
            q = P.L.section(x, 0, n=6) * 1000; b = float(P.L.half_breadth(x)) * 1000
            q = np.array([(y * (1 + t / max(b, 8)), z - t) if z < 190 else (y * (1 + t / max(b, 8)), z0) for y, z in q])
            secs.append([(x * 1000, *p) for p in q])
        return A.B.loft_sections(secs)
    c1, c2 = W(cloth(2, 212)), W(cloth(5, 225))
    c2 = c2.intersect(box(900, 900, 900, (1330, 0, 0)))
    o += [pl('first layer', flip(c1.cut(h)), GLASS), pl('second layer', flip(c2.cut(c1)), (.62, .80, .84))]
    for x in (620, 1100): o.append(pl(f'stand {x}', box(60, 110, 140, (x, 0, -290)), TIM))
    return o, dict(az=-58, el=26, dist=1.4), [('6 oz cloth, layer 1', (400, 0, 0)), ('layer 2, on the wet first layer', (1200, 0, 5)), ('cloth hangs 25 mm below the deck edge', (700, -78, -210)), ('stand, narrower than the deck', (1100, -55, -280))], {}


def full(cache={}):
    k = 'a'
    if k not in cache: cache[k] = {p['name']: p for p in A.full().parts}
    return cache[k]


def pick(*pre, hide=()):
    return [dict(p) for n, p in full().items() if n.startswith(pre) and not n.startswith(tuple(hide) or ('?',)) and n != 'wiring and fasteners']


def s_pads():
    o = [pl('hull segment', W(A.B.hull(P.L.SEP / 2)).intersect(box(330, 400, 220, (P.TX[1] - 20, P.HS, 105))), A.B.NAVY)]
    for n, d in (('pad fwd port', -30), ('pylon fwd port', -75), ('thruster fwd port', -110)):
        q = dict(full()[n]); q['shape'] = q['shape'].translate(cq.Vector(0, 0, d)); o.append(q)
    x, y = P.TX[1], P.HS
    return o, dict(az=-50, el=-14, dist=2.1), [('painted hull, hardpoint inside', (x - 120, y - 58, 90)), ('pad: glued and screwed to the hull', (x - 20, y - 40, -18)), ('pylon: 4 nylon M3 into the pad', (x, y - 30, -80)), ('thruster: 4 stainless M4 from above', (x, y - 40, -175))], {}


def cradle():
    o = []
    for i, x in enumerate(P.CRADLE_X):
        o.append(pl(f'sill {i}', box(89, 860, 38, (x, 0, -151)), TIM))
        for s in (-1, 1):
            o.append(pl(f'bunk {i}{s}', box(89, 158, 58, (x, s * P.HS, -49)), TIM)); o.append(pl(f'pad {i}{s}', box(89, 152, 20, (x, s * P.HS, -10)), A.B.GREY))
            for t in (-1, 1): o.append(pl(f'post {i}{s}{t}', box(89, 38, 172, (x, s * P.HS + t * 98, -46)), TIM))
    for s in (-1, 1): o.append(pl(f'tie {s}', box(P.CRADLE_X[1] - P.CRADLE_X[0], 89, 38, (sum(P.CRADLE_X) / 2, s * 90, -113)), TIM))
    return o


HULLS = ('hull port', 'hull stbd', 'deck hardpoint', 'pad')


def s_beams():
    return pick(*HULLS, 'crossbeam', 'hull bracket') + cradle(), dict(az=-55, el=30, dist=1.3), [('20 x 40 crossbeam on edge', (P.XB[1], 0, 240)), ('4 brackets, 4 M6 bolts per joint', (P.XB[0], -P.HS, 222)), ('hulls in the cradle', (P.CRADLE_X[0], -400, -100)), ('measure both diagonals', (P.XB[1], 365, 240))], {}


def s_frame():
    return pick(*HULLS, 'crossbeam', 'hull bracket', 'rail', 'bar bracket', 'deck plate', 'cross bar', 'tow eye') + cradle(), dict(az=-55, el=30, dist=1.3), \
        [('rail', (1645, -170, 255)), ('deck plate', (900, 0, 266)), ('cross bar', (P.BAR_X, -60, 285)), ('tow U-bolt', (P.XB[1] + 40, -212, 221)), ('slots for the case blocks', (1086, -170, 266))], {}


def inside(k):
    b = yaml.safe_load((P.ROOT / 'roboboat/electrical/packaging.yaml').read_text())['boxes'][k]
    li, wi, hi = b['inside']
    o = [pl('tub', box(li + 14, wi + 14, hi * .55 + 6, (li / 2, -wi / 2, hi * .275 - 3)).cut(box(li, wi, hi, (li / 2, -wi / 2, hi / 2))), (.86, .9, .97)),
         pl('floor', box(li - 4, wi - 4, 6, (li / 2, -wi / 2, 3)), PLY)]
    col = [A.B.BLUE, A.B.GOLD, (.2, .6, .4), A.B.RED, A.B.GREY, (.5, .35, .6), (.85, .5, .2)]
    lab = []
    for j, (n, i) in enumerate(b['items'].items()):
        x, y, l, w, h = i['at']
        c = col[0] if n.startswith('B') and n[1:].isdigit() else col[1 + j % 6]
        o.append(pl(n, box(l, w, h, (x + l / 2, -y - w / 2, 6 + h / 2)), c, .3 if n == 'wall' else 1))
        if i['text']: lab.append((i['text'], (x + l / 2, -y - w / 2, 6 + h)))
    return o, lab


def s_battery():
    o, l = inside('battery_box')
    return o, dict(az=-105, el=48, dist=1.6), l, {}


def s_computer():
    o, l = inside('case')
    return o, dict(az=-105, el=48, dist=1.6), l, {}


def s_cases():
    a = A.full((105, 100))
    d = {p['name']: p for p in a.parts}
    keep = (*HULLS, 'crossbeam', 'rail', 'deck plate', 'cross bar', 'battery', 'computer', 'case corner', 'cable port', 'post', 'GNSS', 'light', 'stop', 'kill link')
    return [q for n, q in d.items() if n.startswith(keep)], dict(az=35, el=32, dist=1.42), \
        [('battery box, lid opens aft', (260, 100, 520)), ('computer case, lid opens to starboard', (860, -230, 620)), ('GNSS, compass, radio receiver', (P.BAR_X, 0, 765)), ('kill-link antenna', (P.BAR_X, 144, 700)), ('red button and reset', (P.BAR_X, 226, 385)), ('cable port', (1080, 20, 340))], {}


def s_mast():
    return pick('crossbeam', 'rail', 'deck plate', 'mast', 'camera', 'computer case', 'case corner computer'), dict(az=-38, el=20, dist=1.35), \
        [('camera housing and hood', (1240, 0, 715)), ('5 degree wedge', (1187, -15, 662)), ('side leg', (1187, -100, 465)), ('forward leg', (1310, -110, 440)), ('foot: 2 bolts into the rail', (1400, -170, 275))], {}


def lead(i, s):
    x, y = P.TX[i], s * P.HS
    b = float(P.L.half_breadth(x / 1000)) * 1000
    yi = y - s * (b + 8)
    return tube([(x, y - s * 30, -60), (x, y - s * 45, 2), (x, yi, 60), (x, yi, 206), (P.XB[i] + (30 if i else -30), yi + s * 4, 232), (P.XB[i] + (24 if i else -24), s * 236, 255)], 11)


def s_leads():
    o = pick(*HULLS, 'crossbeam', 'rail', 'thruster', 'pylon', 'speed controller', 'controller clip', 'hull bracket')
    for i in (0, 1):
        for s in (-1, 1): o.append(pl(f'lead {i}{s}', lead(i, s), A.B.BLUE))
    import pickup
    b = float(P.L.half_breadth(P.TX[1] / 1000)) * 1000
    for z in (95, 165):
        q = pickup.lead_clip().rotate((0, 0, 0), (1, 0, 0), 90)
        o.append(pl(f'clip {z}', q.translate((P.TX[1], P.HS - b, z)), A.DK))
    return o, dict(az=-28, el=16, dist=.62, target=[1430, 180, 120]), [('controller on the beam', (1400, 262, 268)), ('thruster lead', (P.TX[1], P.HS - b - 8, 120)), ('glued clip', (P.TX[1] + 12, P.HS - b - 8, 165)), ('pylon and pad', (1500, 285, -10)), ('drip loop below the controller', (1430, 236, 232))], {}


def s_payload():
    o = pick('deck plate', 'rail', 'crossbeam', 'nozzle', 'water', 'pump pickup', 'hull stbd', 'mast', 'camera')
    hb = P.HS - float(P.L.half_breadth(1.0)) * 1000
    o.append(pl('suction hose', tube([(1000, -hb + 16, 135), (1000, -hb + 18, 290), (1040, -150, 318), (1100, -120, 303)], 17), (.75, .85, .9)))
    o.append(pl('jet hose', tube([(1220, -120, 303), (1330, -95, 330), (1450, -100, 335), (1535, -100, 330)], 17), (.75, .85, .9)))
    return o, dict(az=-42, el=30, dist=1.0, target=[1250, -40, 330]), [('pump', (1160, -120, 332)), ('pick-up is on the inner side of this hull', (1000, -240, 200)), ('nozzle, pans 60 degrees', (1570, -100, 350))], {}


def s_ramp():
    out = []
    ramp = {p['name']: p for p in A.full(ramp=True).parts}
    pick = lambda *pre: [dict(p) for n, p in ramp.items() if n.startswith(pre)]
    for turn, dx in ((0, 0), (br.SWING, 330)):
        for q in pick('ball ramp trough 1', 'ball ramp trough 2', 'ball ramp servo') + ([p for p in pick('racquetball') if turn == 0 or p['name'][-1] != '1']):
            q['shape'] = q['shape'].translate(cq.Vector(dx * 1.45, 0, 0)); q['name'] += str(dx)
            if 'trough' in q['name']: q['alpha'] = .3
            out.append(q)
        out.append(pl(f'gate {turn}', br.rocker_at(turn).translate((dx * 1.45, 0, 0)), (.85, .1, .12)))
    c, d = br.at(br.GATE_S + 95)
    out.append(pl('rolling', cq.Workplane('XY').sphere(28.4).translate((c[0] + 330 * 1.45, br.YR, c[1])), (.1, .3, .9)))
    x, z = br.balls()[0]; k = 330 * 1.45
    return out, dict(az=-90, el=3, dist=1.5), [('HOLD: front finger down', (x + 32, br.YR, z + 20)), ('ball 1 waits', (x, br.YR, z)), ('RELEASE: rear finger down, holds ball 2', (x + k - 28, br.YR, z + 28)), ('ball 1 rolls to the lip', (c[0] + k, br.YR, c[1]))], {}


def s_joint():
    """One forward rail joint from below and ahead, with its four brackets."""
    x, y, z = P.XB[1], P.RAIL_Y, P.DZ + 1 + P.BEAM_H
    cut = box(150, 150, 150, (x, y, z - 5))
    o = []
    for q in pick('crossbeam 2', 'rail port', 'rail bracket 2 port'):
        if 'bracket' not in q['name']: q['shape'], q['alpha'] = A.val(W(q['shape']).intersect(cut)), .35
        else: q['color'] = A.GOLD
        o.append(q)
    return o, dict(az=-52, el=-24, dist=1.5), [('1, 2: on the beam, one each side of the rail', (x, y - 16, z + 12)), ('3: under the rail, front face of the beam', (x + 18, y, z - 12)),
        ('4: under the rail, rear face. Forward joints only', (x - 18, y - 6, z - 12)), ('rail', (x + 60, y, z + 10)), ('beam 20 x 40', (x, y - 60, z - 25))], {}


def s_tow():
    o = pick(*HULLS, 'crossbeam', 'rail', 'deck plate', 'tow eye')
    ring = (2150, 0, 250)
    for s in (-1, 1): o.append(pl(f'leg {s}', tube([(P.XB[1] + 42, s * P.TOW_Y, P.BEAM_Z), (1800, s * 120, 246), ring], 10), (.95, .75, .1)))
    o.append(pl('ring', cq.Workplane('XY').circle(26).circle(18).extrude(8).translate((2170, 0, 246)), A.B.ALU))
    return o, dict(az=-50, el=28, dist=1.25), [('two equal legs of floating rope', (1780, -125, 250)), ('one ring on the centre line', (2170, 0, 254)), ('U-bolt round the crossbeam', (P.XB[1] + 42, -P.TOW_Y, 221)), ('aft pair for handling and retrieval', (P.XB[0] - 42, -P.TOW_Y, 221))], {}


def s_done():
    return pick(''), dict(az=-38, el=17, dist=1.5), [], dict(water=P.WL)


STEPS = dict(profile=s_profile, plan=s_plan, hardpoints=s_hard, glass=s_glass, pads=s_pads, beams=s_beams, frame=s_frame, battery_box=s_battery, computer_case=s_computer,
             cases=s_cases, mast=s_mast, leads=s_leads, payload=s_payload, tow=s_tow, afloat=s_done)
OPTIONAL = dict(ball_ramp=s_ramp)                        # not part of the boat
DETAIL = dict(rail_joint=s_joint)

if __name__ == '__main__':
    jobs = []
    for i, (n, f) in enumerate([*STEPS.items(), *OPTIONAL.items(), *DETAIL.items()], 1):
        if len(sys.argv) > 1 and n not in sys.argv[1:]: continue
        parts, view, lab, extra = f()
        jobs.append(dict(manifest=V.export(parts, 'step_' + n), out=str(IMG / (f'optional_{n}.png' if n in OPTIONAL else f'detail_{n}.png' if n in DETAIL else f'step_{i:02d}_{n}.png')), width=1400, height=800, view=view, labels=[dict(text=t, at=list(map(float, a))) for t, a in lab], **extra))
    V.render(jobs)
    print(len(jobs), 'pictures')
