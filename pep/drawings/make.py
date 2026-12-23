"""Every drawing of the PEP boat, from pep/design.yaml and the CAD.

    python -W ignore pep/drawings/make.py              # all sheets, about a minute
    python -W ignore pep/drawings/make.py M-05 H-01    # some sheets
Writes pep/drawings/<number>-<name>.pdf and .png, full-size plots in full_size/, cut files in dxf/ and index.md."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import parts as P                                     # noqa: E402
from drawing import Sheet as _Sheet, THIN, THICK, INK           # noqa: E402
from util import dxf_polylines                        # noqa: E402


class Sheet(_Sheet):
    def notes(self, lines, at=(12, 60), size=2.6, title='Notes', width=None, number=True):
        """As in the helper, with room for two-digit numbers."""
        if not number or len(lines) < 10: return super().notes(lines, at, size, title, width, number)
        y = super().notes(lines[:9], at, size, title, width)
        for i, q in enumerate(lines[9:], 10):
            self.text((at[0] - 1.6, y), f'{i}.', size)
            y = super().notes([q], (at[0] + 5, y), size, None, width - 5 if width else None, False)
        return y

D, C, Y, ST, F, L = P.D, P.C, P.Y, P.ST, P.F, P.L
PLY, DEPTH = P.PLY, P.DEPTH
REV = ['pep/design.yaml', 'pep/cad/build.py', 'pep/cad/lines.py', 'shared/cad/propeller.py']
LOA = L.LOA * 1000
CUR = [q * 1000 for q in L.curves(401)]
AT = lambda q, x, j: float(np.interp(x, q[:, 0], q[:, j]))
RED = '#b3261e'
MAX = {}


def sheet(num, title, material, qty=1, size='B', **k):
    return Sheet(title, boat=D['name'], number=num, material=material, qty=qty, size=size, rev_paths=REV, **k)


def save(s, num, name): return s.save(HERE / f'{num}-{name}')


# ------------------------------------------------------------------ general arrangement
LOW = {k: v['above_waterline_m'] for k, v in json.loads((HERE.parents[1] / 'pep/cad/out/summary.json').read_text())['openings'].items() if 'push' in k or 'outlet' in k}


def ga():
    s = sheet('GA-01', 'General arrangement', 'okoume plywood, glass and epoxy; see part drawings', size='C', tolerance='±5 on layout')
    shapes = P.built()
    from drawing import project
    keel, chine, sheer = CUR
    k = .2
    skip = ('hull', 'deck', 'hatch', 'coaming', 'side flot', 'sheer', 'foredeck', 'frame', 'collision', 'transom', 'inspection', 'cooling hoses', 'bilge hose')
    inner = [n for n in shapes if not n.startswith(skip)]
    # profile
    v = s.outline([np.c_[keel[:, 0], keel[:, 2]], np.c_[sheer[:, 0], sheer[:, 2]]], at=(270, 335), scale=k, closed=False)
    v.line([(0, 0), (0, DEPTH)], THICK).line([(sheer[-1, 0], DEPTH), (keel[-1, 0], keel[-1, 2])], THICK)
    v.line(np.c_[chine[:, 0], chine[:, 2]], THIN * 1.4)
    hx0, hx1 = ST['hatch_x_mm']
    v.line([(hx0, 304), (hx0, 334), (hx1, 334), (hx1, 304)], THIN)
    v.line([(0, 304), (LOA, 304)], THIN)
    col = '#5a6b7b'
    for n in inner:
        for q in project(shapes[n], 'front', .4)[0]: s.line(q * k + v.off, THIN, col)
    for f in ST['frames']:
        x = f['x'] * 1000
        v.line([(x, AT(keel, x, 2)), (x, DEPTH)], THIN, '#8a5a1a', dash=(6, 2))
    fo = ST['side_foam']
    v.line([(fo['x_mm'][0], 100), (fo['x_mm'][1], 100), (fo['x_mm'][1], 298), (fo['x_mm'][0], 298), (fo['x_mm'][0], 100)], THIN * .8, '#c0607a', dash=(2, 2))
    import json
    summ = json.loads((P.ROOT / 'pep/cad/out/summary.json').read_text())
    zw, tr = summ['static_draft_transom_m'] * 1000, np.tan(np.radians(summ['static_trim_deg']))
    wl = lambda x: zw - x * tr
    v.line([(-180, wl(-180)), (2330, wl(2330))], THIN * 1.3, '#1f7ab8', dash=(10, 3))
    v.label((2330, wl(2330)), f'waterline at rest, full load', color='#1f7ab8', dx=-2, dy=-4, ha='right')
    cg = (summ['lcg_m'] * 1000, summ['vcg_m'] * 1000)

    def cgmark(w, p):
        q = w.at(p)
        import matplotlib.patches as mp
        s.ax.add_patch(mp.Circle(q, 2.6, fc='white', ec=RED, lw=1.1, zorder=5))
        for t in (0, 180): s.ax.add_patch(mp.Wedge(q, 2.6, t, t + 90, fc=RED, zorder=6))
    cgmark(v, cg)
    v.leader(cg, f'Target centre of gravity\n{cg[0]:.0f} forward of transom, {cg[1]:.0f} above keel', dx=-36, dy=57)
    v.dim((0, 0), (LOA, 0), -36, 'h', text='{} overall')
    v.dim((0, 0), (P.Y['motor'][0], 0), -27, 'h')
    v.dim((0, 0), (cg[0], 0), -18.5, 'h', text='CG {}')
    v.dim((LOA, DEPTH), (LOA, 0), 14, 'v')
    names = {'frame A': 'A', 'frame B': 'B', 'collision bulkhead': 'C'}
    for f in ST['frames']:
        x = f['x'] * 1000
        v.label((x, 334 if x < hx1 else 304), f"{names[f['name']]}\n{x:.0f}", dy=6, dx=-7 if x > hx1 else 0, color='#8a5a1a')
    v.leader(tuple(P.along(330)[[0, 2]]), 'shaft line 10°, propeller Ø130', dx=44, dy=-3)
    s.text((55, 402), 'Side, starboard side taken away', 3.2, bold=True)
    s.text((55, 397), f'Frames A, B and bulkhead C with distance from the transom. Scale 1:5.', 2.4)
    # plan
    w = s.outline([np.c_[sheer[:, 0], sheer[:, 1]], np.c_[sheer[:, 0], -sheer[:, 1]]], at=(270, 205), scale=k, closed=False)
    w.line([(0, -sheer[0, 1]), (0, sheer[0, 1])], THICK)
    for sg in (1, -1): w.line(np.c_[chine[:, 0], sg * chine[:, 1]], THIN, '#777777', dash=(5, 2))
    hw = ST['hatch_w_mm'] / 2
    w.line([(hx0, -hw), (hx1, -hw), (hx1, hw), (hx0, hw), (hx0, -hw)], THIN * 1.6)
    for n in inner:
        for q in project(shapes[n], 'top', .4)[0]: s.line(q * k + w.off, THIN, col)
    for f in ST['frames']:
        x = f['x'] * 1000
        w.line([(x, -AT(sheer, x, 1)), (x, AT(sheer, x, 1))], THIN, '#8a5a1a', dash=(6, 2))
    for sg in (1, -1): w.line([(fo['x_mm'][0], sg * fo['y_in_mm']), (fo['x_mm'][1], sg * fo['y_in_mm'])], THIN * .8, '#c0607a', dash=(2, 2))
    w.centerline((-170, 0), (LOA + 40, 0))
    cgmark(w, (cg[0], summ['tcg_m'] * 1000))
    w.dim((0, -275), (0, 275), 30, 'v', text='{} at the deck')
    w.dim((hx0, -hw), (hx1, -hw), -30, 'h', text='{} hatch opening')
    w.dim((0, -275), (hx0, -hw), -13.0 + 0, 'h')
    w.dim((hx1, -hw), (hx1, hw), -8, 'v')
    lab = [((Y['payload'][1][0], Y['payload'][1][1]), '1'), ((Y['payload'][0][0], Y['payload'][0][1]), '1'), ((Y['battery'][0][0], Y['battery'][0][1]), '2'), ((Y['esc'][0], Y['esc'][1]), '3'), ((Y['motor'][0], 0), '4'), ((1030, 90), '5'),
           ((Y['estop'][0], 0), '6'), ((Y['disconnect'][0], 130), '7'), ((Y['mast'][0], 0), '8'), ((1700, -100), '9'), ((Y['servo'][0], 60), '10'), ((1180, 215), '11'), ((655, 40), '12'), ((Y['bilge_pump'][0], 0), '13'), ((Y['bow_eye'][0], 0), '14')]
    import matplotlib.patches as mp
    for p, t in lab:
        q = w.at(p)
        s.ax.add_patch(mp.Circle(q, 3, fc='white', ec=INK, lw=.8, zorder=7))
        s.text(q, t, 2.4, ha='center', va='center_baseline', bold=True).set_zorder(8)
    s.text((55, 262), 'Plan, deck and hatch cover taken away', 3.2, bold=True)
    s.text((w.at((LOA, 0))[0] + 3, w.at((0, 0))[1] + 10), 'port', 2.4); s.text((w.at((LOA, 0))[0] + 3, w.at((0, 0))[1] - 12), 'starboard', 2.4)
    # section at the motor
    x = Y['motor'][0]
    o = np.array([[0, 0], [210, 76.4], [275, 300], [-275, 300], [-210, 76.4]])
    c = s.outline([o], at=(118, 82), scale=.25, title='Section at the motor, looking forward')
    q = P._sec(x / 1000, 300, inset=PLY); c.line(np.r_[q, q[:1]], THIN)
    for sg in (1, -1):
        c.line([(sg * fo['y_in_mm'], 298), (sg * fo['y_in_mm'], 100), (sg * 214, 100)], THIN, '#c0607a', dash=(2, 2))
        c.line([(sg * 169, 304), (sg * 169, 330)], THIN * 2)
        c.line([(sg * q, z) for q, z in ((60, 28), (72, 32), (72, F['bed_top']), (60, F['bed_top']), (60, 28))], THIN)
    for n in ('motor', 'battery 6S pack 1', 'battery 6S pack 2', 'esc'):
        for q in project(shapes[n], 'left', .4)[0]: s.line(q * .25 + c.off, THIN * 1.4, col)
    c.dim((-275, 300), (275, 300), 14, 'h').dim((-210, 76.4), (210, 76.4), -26, 'h', text='{} at the chine').dim((275, 0), (275, 300), -20, 'v')
    c.leader((120, 43.7), '20° bottom', dx=34, dy=-5)
    c.label((-222, 220), 'foam', 2.2, dx=0); c.label((222, 220), 'foam', 2.2)
    s.text((c.at((-240, 0))[0] - 12, c.at((0, 0))[1] + 30), 'port', 2.4)
    s.text((c.at((232, 0))[0] + 10, c.at((0, 0))[1] + 30), 'stbd', 2.4, ha='right')
    m = D['mass_kg']
    s.table([['No', 'Item', 'x', 'kg'], ['1', 'Payload blocks, 15 lb each', Y['payload'][0][0], f"{2 * C['payload_block']['mass_kg']:.1f}"], ['2', 'Battery packs, 6S, in series', Y['battery'][0][0], f"{2 * C['battery']['mass_kg']:.2f}"],
             ['3', 'Motor controller', Y['esc'][0], C['esc']['mass_kg']], ['4', 'Motor on its plate', Y['motor'][0], f"{C['motor']['mass_kg'] + C['motor_mount']['mass_kg']:.2f}"], ['5', 'Case with 12 V battery, autopilot', Y['power_box'][0], C['power_box']['mass_kg']],
             ['6', 'Red stop button', Y['estop'][0], C['estop']['mass_kg']], ['7', 'Main disconnect, 12 V switch', Y['disconnect'][0], f"{C['disconnect']['mass_kg'] + C['switch_12v']['mass_kg']:.2f}"], ['8', 'GNSS mast', Y['mast'][0], C['mast']['mass_kg']], ['9', 'Kill antenna, status light', '1650', '0.14'],
             ['10', 'Rudder servo', Y['servo'][0], C['servo']['mass_kg']], ['11', 'Side foam, both sides', '20-1600', f"{summ['mass_groups']['foam']:.2f}"], ['12', 'Thrust block', '655', C['thrust_bearing']['mass_kg']], ['13', 'Bilge pump', Y['bilge_pump'][0], C['bilge_pump']['mass_kg']], ['14', 'Tow tube, strop, ring, block', Y['bow_eye'][0], f"{P.mass('bow cross tube', 'tow strop', 'tow ring', 'bow block'):.2f}"]], at=(212, 132), widths=[9, 56, 18, 14], align=['center', 'left', 'center', 'center'], row=4.2)
    s.notes([f"All up {summ['all_up_kg']:.1f} kg with payload, limit {D['mass_kg']['limit']:.1f}, {summ['without_payload_kg']:.1f} kg without. These are CAD figures: weigh every part.",
             f"Centre of gravity {cg[0]:.0f} from the transom, allowed 710 to 728, aim for 715 to 726, {cg[1]:.0f} above the keel, {-summ['tcg_m'] * 1000:.0f} to starboard, allowed 3 to 11, aim for 6, never to port. Lean at the dock: 1 to 3.5° to starboard.", f"MARKED DOWNFLOODING POINT: aft edge of the hatch, {summ['downflood_height_m'] * 1000:.0f} above the water at rest. The rule needs 76.",
             f"Three lower holes, {min(LOW.values()) * 1000:.0f} to {max(LOW.values()) * 1000:.0f} above the water, count as closed: the push rod has a clamped bellows; the cooling and bilge hoses are closed pipes that rise to deck height near the centreline before they go down inside, with a 3 mm vent hole at the top. Even open, all three are above 76.",
             'Not drawn: hoses, wires, straps, hatch cover. The model in pep/cad has all but the wires.', 'The 12 V battery is inside the power case and is not connected to the 50 V packs.'], at=(322, 130), width=205)
    return save(s, 'GA-01', 'general-arrangement')


# ------------------------------------------------------------------ hull panels
SEAM = dict(bottom=('keel', 'chine'), side=('chine', 'sheer'))
JOINT = dict(bottom=1150, side=1450)


def h01():
    s = sheet('H-01', 'Hull panels: offsets and lofting', f'okoume plywood {PLY:g} mm, BS 1088', '2 bottom + 2 side', size='C', tolerance='±1 on the edges', scale_note='1:5')
    pn = P.panels()
    y0 = {'bottom': 382, 'side': 306}
    for n, p in pn.items():
        lo, hi = p['loop'].min(0), p['loop'].max(0)
        v = s.outline([p['loop']], at=(270, y0[n]), scale=.2)
        s.text((v.at((0, 0))[0], v.at((0, hi[1]))[1] + 9), f"{n.capitalize()} panel, outside face, {'starboard' if n == 'bottom' else 'port'} (cut one more mirrored)", 3.2, bold=True)
        for x in range(0, 2300, 100):
            a, b = P.edge_y(p['a'], x), P.edge_y(p['b'], x)
            if a is None and b is None: continue
            a, b = (a if a is not None else p['a'][-1, 1]), (b if b is not None else p['b'][-1, 1])
            v.line([(x, 0), (x, b)], THIN * .5, '#7d8fa3')
            v.label((x, b), str(x), 1.9, '#50627a', dy=2.4)
        v.line([(0, 0), (hi[0], 0)], THIN, '#50627a', dash=(8, 2, 2, 2))
        v.dim((0, 0), (hi[0], 0), -9, 'h').dim((0, 0), (0, p['b'][0, 1]), 8, 'v').dim((hi[0], 0), (hi[0], p['a'][-1, 1]), -8, 'v')
        for x in ([JOINT[n]]):
            v.line([(x, 0), (x, P.edge_y(p['b'], x))], THIN * 1.5, RED, dash=(5, 2))
            v.label((x, 0), f'joint at {x}, only if needed', 2.1, RED, dy=-3)
        e = SEAM[n]
        v.label((700, 0), f'{e[0]} edge', 2.3, dy=3.2); v.label((700, P.edge_y(p['b'], 700)), f'{e[1]} edge', 2.3, dy=-3.5)
        v.label((35, 110), 'transom', 2.1, rot=90); v.label((hi[0] - 60, p['a'][-1, 1] + 4), 'bow', 2.1, dy=2)
    rows = [['x', 'keel edge', 'chine edge', 'chine edge', 'sheer edge']]
    f = lambda q: '-' if q is None else f'{abs(q):.1f}'
    for x in range(0, 2300, 100):
        rows.append([x, f(P.edge_y(pn['bottom']['a'], x)), f(P.edge_y(pn['bottom']['b'], x)), f(P.edge_y(pn['side']['a'], x)), f(P.edge_y(pn['side']['b'], x))])
    ends = [['end ' + n + ', ' + e, *(f'{q:.1f}' for q in (pn[n]['a'] if i == 0 else pn[n]['b'])[-1])] for n in SEAM for i, e in enumerate(SEAM[n])]
    s.text((20, 262), 'Offsets, up from the base line', 3.2, bold=True)
    s.text((37 + 28, 256.5), 'Bottom panel', 2.3, ha='center', bold=True); s.text((37 + 84, 256.5), 'Side panel', 2.3, ha='center', bold=True)
    s.table(rows, at=(20, 254), widths=[17, 28, 28, 28, 28], row=5)
    s.table([['Bow corners', 'x', 'up']] + ends, at=(20, 124), widths=[60, 30, 30], row=5, align=['left', 'center', 'center'])
    q = s.notes(['Work on the full 8 ft sheet. All four panels fit on one sheet 1220 x 2440, see H-03. No joint is needed then.',
                 'Draw the base line with a chalk line or a straightedge 2.4 m long. Check it with a tight string: no more than 0.5 off.',
                 'Mark x every 100 along the base line from one end. Square a line up at each mark.',
                 'Measure the two offsets up each line. Mark the two bow corners from the small table.',
                 'Drive a 20 mm nail at each mark. Bend a straight batten (pine 8 x 20, 2.5 m long, no knots) round the nails. Look along it: it must curve smoothly. A nail that makes a bump is a wrong mark. Measure it again; do not force it.',
                 'Draw along the batten. Cut 1 mm outside the line with a jigsaw (fine blade, good face down) or a track saw. Plane to the line.',
                 'Clamp the two bottoms together, good faces touching, and plane them as a pair. Same for the sides. This gives a true mirror pair.',
                 'Check: both edges of a pair within 0.5 of each other all along. Diagonals of the two panels of a pair within 1.'], at=(172, 256), width=180, title='Lofting from the offsets')
    s.notes(['Or plot full_size/H-01-bottom.pdf and H-01-side.pdf on a 36 in roll plotter at 100 %. Turn off "fit to page".', 'Measure the printed 2000 check line. Reject the plot if it is off by more than 1.',
             'Tape the paper to the ply, prick through with a push pin every 50, then use the batten as above.'], at=(172, q - 5), width=180, title='Plotting at 1:1')
    # joint details
    s.text((372, 256), 'If a panel has to be joined (short sheets, or cut on a laser)', 3, bold=True)
    j = s.outline([[(0, 0), (150, 0), (150, 4), (0, 4)], [(150.6, 0), (300, 0), (300, 4), (150.6, 4)], [(110, 4.4), (190, 4.4), (190, 8.4), (110, 8.4)]], at=(452, 238), scale=.5)
    j.dim((110, 8.4), (190, 8.4), 6, 'h', text='strap {}').leader((40, 0), 'outside, glassed over', dx=4, dy=-8).leader((270, 4), '4 mm ply', dx=4, dy=9)
    s.text((372, 218), 'Butt strap: easiest. Same ply inside, face grain along the boat, glued with\nthickened epoxy. Stop it 25 short of the panel edges.', 2.4, va='top')
    j = s.outline([[(0, 0), (166, 0), (134, 4), (0, 4)], [(166.8, .2), (300, .2), (300, 4.2), (134.8, 4.2)]], at=(452, 192), scale=.5)
    j.dim((134, 4), (166, 0), 9, 'h', text='{} (8 x thickness)')
    s.text((372, 182), 'Scarf: smoother and lighter, needs practice. Plane or sand both tapers at\nonce with the two sheets stepped by 32. Glue flat under plastic sheet.', 2.4, va='top')
    s.notes(['Keep joints off frames A (170) and B (930), and out of x 400 to 1000, where slams load the bottom most.', 'Never put the bottom and side joints at the same place.', 'Do a test joint and bend it over a 0.8 m radius. It must not open.',
             'Tightest bend in the hull: about 0.9 m radius, bottom panel near the bow.'], at=(372, 164), width=170, title='Joint rules')
    s.notes(['The lines are the outside of the hull. Bevel the keel edges to about 70° so the V closes. The chine needs only a light bevel.', 'Face grain runs along the boat.', 'H-02 has the frame marks and the stitch holes. Put both on before cutting.'], at=(172, 118), width=180, title='Also')
    return save(s, 'H-01', 'hull-panels')


def h02_data():
    pn = P.panels()
    out = {}
    for n, p in pn.items():
        out[n] = (P.inset_holes(p['a'], p['sa'], 1), P.inset_holes(p['b'], p['sb'], -1))
    return pn, out


def h02():
    s = sheet('H-02', 'Hull panels: frame marks and stitch holes', f'okoume plywood {PLY:g} mm', '2 + 2', size='C', tolerance='±1', scale_note='1:5')
    pn, holes = h02_data()
    st = [(f['name'], f['x'] * 1000) for f in ST['frames']]
    y0 = {'bottom': 378, 'side': 305}
    tab = [['Line', 'x in boat', 'keel edge', 'chine edge', 'chine edge', 'sheer edge']]
    lines = {}
    for n, p in pn.items():
        v = s.outline([p['loop']], at=(270, y0[n]), scale=.2)
        s.text((v.at((0, 0))[0], v.at((0, 235))[1] + 7), f'{n.capitalize()} panel. Frame lines go on the inside face, holes Ø2', 3.2, bold=True)
        for e in holes[n][:1 if n == 'side' else 2]:
            for q in e: s.line([v.at(q) - [.6, 0], v.at(q) + [.6, 0]], THIN * 2, RED); s.line([v.at(q) - [0, .6], v.at(q) + [0, .6]], THIN * 2, RED)
        for k in np.linspace(30, p['b'][0, 1] - 30, 3):
            q = np.array([8, k]); s.line([v.at(q) - [.6, 0], v.at(q) + [.6, 0]], THIN * 2, RED); s.line([v.at(q) - [0, .6], v.at(q) + [0, .6]], THIN * 2, RED)
        for nm, x in st:
            q = P.station_line(p, x); lines[n, nm] = q
            v.line(q, THIN * 1.8, '#8a5a1a')
            v.label(q[-1], f'{nm} {x:.0f}', 2.2, '#8a5a1a', dy=3)
        v.dim((0, 0), (holes[n][0][0][0], 0), -8, 'h'); v.dim((holes[n][0][3][0], 0), (holes[n][0][4][0], 0), -8, 'h')
        v.label((1000, 0), f'{len(holes[n][0])} holes along the {SEAM[n][0]} edge, {len(holes[n][1])} along the {SEAM[n][1]} edge' if n == 'bottom' else f'{len(holes[n][0])} holes along the chine edge. Sheer edge: none, the deck is glued', 2.3, dy=-6)
    # strut slot and shaft slot on the bottom
    g = P.strut_geom()
    b0 = pn['bottom']
    v = None
    s.text((20, 262), 'Frame marks, x along the base line of each panel', 3.2, bold=True)
    for nm, x in st:
        a, b = lines['bottom', nm], lines['side', nm]
        tab.append([nm, f'{x:.0f}', f'{a[0][0]:.1f}', f'{a[-1][0]:.1f}', f'{b[0][0]:.1f}', f'{b[-1][0]:.1f}'])
    for x in (500, 700, 900, 1100, 1300, 1500, 1800):
        a, b = P.station_line(pn['bottom'], x), P.station_line(pn['side'], x)
        tab.append(['check', x, f'{a[0][0]:.1f}', f'{a[-1][0]:.1f}', f'{b[0][0]:.1f}', f'{b[-1][0]:.1f}'])
    s.table(tab, at=(20, 258), widths=[38, 22, 24, 24, 24, 24], row=5)
    
    hx = lambda q: ', '.join(f'({a:.0f};{b:.0f})' for a, b in q)
    yb = s.notes(['Bottom, keel edge: ' + hx(holes['bottom'][0]), 'Bottom, chine edge: ' + hx(holes['bottom'][1]), 'Side, chine edge: ' + hx(holes['side'][0]), 'Transom edge of both panels: 8 in from the end, 30 up, middle, 30 down.'],
                 at=(20, 192), width=250, size=2.2, title='Stitch holes (x; up) on H-01 axes')
    s.notes(['Holes are 8 from the edge, first at 50, then every 100 along the seam. The bottom and the side match hole for hole at the chine.',
             'Clamp a pair together and drill both at once with a 2 mm bit over scrap wood.', 'Draw the frame lines on the INSIDE faces, with a 2H pencil. The bottom frame lines are straight across aft of x 1000 and curve forward.',
             'Where two hole marks fall on a frame, shift them 20 forward on both panels.', 'The same holes and frame lines are in dxf/H-02-panels.dxf and in pep/cad/out/dxf/panels_4x8_sheet.dxf.'],
            at=(300, 262), width=225)
    x0, x1 = (round(g['b'][0] + sg * (C['strut']['chord_mm'] + 1) / 2) for sg in (-1, 1))
    yy = [q / np.cos(L.BETA) for q in (C['strut']['tang_y_mm'] - C['strut']['slot_w_mm'] / 2, C['strut']['tang_y_mm'] + C['strut']['slot_w_mm'] / 2)]
    s.table([['Slot', 'from transom', 'from keel edge, along the panel'], ['strut leg, port and stbd', f'{x0} to {x1}', f'{yy[0]:.0f} to {yy[1]:.0f}, sides UPRIGHT in the boat, not square to the panel'],
             ['stern tube, across the keel', '407 to 524', f'0 to {9:.0f}, open out with a round file on the shaft line']], at=(300, 175), widths=[50, 40, 110], row=5.5, title='Slots cut after the hull is glassed (transfer from inside, see manual)', align='left')
    return save(s, 'H-02', 'frame-marks-and-stitch-holes')


def nest():
    """Two sheets of 4 mm ply. Returns {sheet: [(name, loops)]} in sheet mm."""
    pn = P.panels()
    s1, y = [], 12.0
    for n in ('bottom', 'side'):
        q = pn[n]['loop'] - pn[n]['loop'].min(0)
        w = q[:, 1].max()
        for i, sd in enumerate(('stbd', 'port') if n == 'bottom' else ('port', 'stbd')):
            r = q if i == 0 else q * [1, -1] + [0, w]
            s1.append((f'{n} {sd}', [r + [15, y]])); y += w + 8
    y += 4
    mv = lambda q, x, z: np.array(q) - np.array(q).min(0) + [x, z]
    web = P.strut_web_outline(); tw = P.thrust_web_outline()
    x = 15
    pad = P.pad_outline()
    for i in range(3): s1.append((f'strut web {i + 1}/3', [mv(web, x, y)])); x += 308
    for i in range(3):
        q = [tw[0], tw[1]]; lo = tw[0].min(0)
        s1.append((f'thrust web {i + 1}/3', [a - lo + [x, y] for a in q])); x += 418
    x = 15; y2 = y + 100
    mw = P.section_outline(sum(ST['motor_web']['x_mm']) / 2000, ST['motor_web']['top_mm'], ST['motor_web']['width_mm'] / 2)
    b = P.engine_bed(1).val().BoundingBox()
    rect = lambda x, y, l, w: np.array([(x, y), (x + l, y), (x + l, y + w), (x, y + w)], float)
    for i in range(6): s1.append((f'bed {i // 3 + 1}, {i % 3 + 1}/3', [rect(x, y2, round(b.xmax - b.xmin) + 2, 58)])); x += round(b.xmax - b.xmin) + 10
    s2 = []
    sh = CUR[2][::8]
    hx0, hx1 = ST['hatch_x_mm']; hw = ST['hatch_w_mm'] / 2
    deck = np.r_[sh[:, :2], sh[::-1, :2] * [1, -1]]
    s2.append(('deck', [deck + [15, 287], rect(11 + hx0, 283 - hw, hx1 - hx0 + 8, 2 * hw + 8)]))
    y = 575
    s2.append(('hatch cover', [rect(15, y, hx1 - hx0 + 44, 2 * hw + 44)]))
    x = 1130
    for f in ST['frames'][:2]:
        o, h = P.frame_outline(f); lo = o.min(0)
        s2.append((f['name'], [o - lo + [x, y], *[q - lo + [x, y] for q in h]])); x += 550
    x, y = 1130, 882
    f = ST['frames'][2]; o, _ = P.frame_outline(f); s2.append((f['name'], [mv(o, x, y)])); x += 450
    s2.append(('transom', [mv(P.transom_outline(), x, y)]))
    for i in range(3): s2.append((f'pad {i + 1}/3', [mv(pad, 15 + i * 208, 953) * [1, 1] if False else mv(pad[:, ::-1], 15 + i * 304, 960)]))
    L0 = hx1 - hx0 + 8
    for i in range(2): s1.append(('coaming side', [rect(15 + i * (L0 + 8), 1180, L0, ST['coaming_mm'])]))
    s2.append(('coaming end', [rect(15 + hx0 + 10, 287 - hw + 10, 2 * hw, ST['coaming_mm'])])); s2.append(('coaming end', [rect(15 + hx0 + 350, 287 - hw + 10, 2 * hw, ST['coaming_mm'])]))
    for i in range(3): s2.append((f'motor web {i + 1}/3', [mv(mw, 15 + hx0 + 10, 287 - hw + 45 + i * 94)]))
    for i in range(4): s2.append((f'bearer blank {i + 1}', [rect(15 + hx0 + 430, 287 - hw + 45 + i * 70, 305, 64)]))
    for i in range(2): s2.append((f'foredeck doubler', [rect(15 + hx0 + 745, 287 - hw + 45 + i * 140, 300, 134)]))
    for i in range(6): s1.append((f'bearer blank {i + 5}', [rect(15 + i * 311 + (442 if i > 3 else 0), y2 + (62 if i < 4 else 20), 305, 50 if i < 4 else 64)]))
    s1.append(('servo shelf, 6 pieces', [rect(1425, y2 + 2, 270, 110)]))
    for i in range(3): s2.append((f'bearer blank {i + 11}', [rect(935, 960 + i * 70, 185, 64)]))
    # hatch skirt, strips 23 wide, put where there is room
    from shapely.geometry import Polygon, box
    used = [Polygon(q[0], q[1:] if n == 'deck' else []) for n, q in s2]
    need = [ST['hatch_cover']['skirt_mm'], [(552, 'long'), (552, 'long'), (552, 'long'), (552, 'long'), (366, 'end'), (366, 'end')]]
    for l, n in need[1]:
        spot = next((b for yy in range(4, 1195, 3) for xx in range(4, 2436, 12) for w_, h_ in ((l, need[0]), (need[0], l)) for b in [box(xx, yy, xx + w_, yy + h_)] if xx + w_ < 2437 and yy + h_ < 1217 and not any(u.distance(b) < 3 for u in used)), None)
        assert spot is not None, 'no room for the hatch skirt'
        used.append(spot); a_, b_, c_, d_ = spot.bounds; s2.append((f'skirt, {n}', [rect(a_, b_, c_ - a_, d_ - b_)]))
    return {'Sheet 1': s1, 'Sheet 2': s2}


def h03():
    s = sheet('H-03', 'Cutting plan for two plywood sheets', f'okoume plywood {PLY:g} mm, 1220 x 2440', '2 sheets', tolerance='-', size='C', scale_note='1:7.5')
    from shapely.geometry import Polygon, box
    N = nest()
    for i, (nm, items) in enumerate(N.items()):
        v = s.outline([[(0, 0), (2440, 0), (2440, 1220), (0, 1220)]], at=(185, 315 - i * 185), scale=1 / 7.5)
        s.text((v.at((0, 0))[0], v.at((0, 1220))[1] + 3), f'{nm}. Face grain runs left to right', 3.2, bold=True)
        used, clash = [], []
        for n, loops in items:
            for q in loops: v.line(np.r_[q, q[:1]], THIN * 1.6)
            p = Polygon(loops[0], loops[1:] if n in ('deck',) else [])
            if not box(0, 0, 2440, 1220).contains(p): clash.append(n + ' off the sheet')
            clash += [f'{n} on {m}' for m, r in used if r.intersection(p).area > 1]
            used.append((n, p))
            c = loops[0]
            m = (c.min(0) + c.max(0)) / 2
            if n == 'deck': m = np.array([1720, 287])
            if n.startswith('frame'): m = np.array([m[0], c.min(0)[1] + 60])
            small = min(c.max(0) - c.min(0)) < 60
            if n.startswith('skirt') and loops[0][:, 1].max() - loops[0][:, 1].min() > 100: v.label(m, n, 1.5, rot=90)
            else: v.label(m + ([0, 30] if n.startswith('strut web') else [100, 25] if n.startswith('thrust') else [0, 0]), n, 1.7 if small or n.startswith('bearer') else 1.9 if 'web' in n else 2.3)
        if clash: print('H-03', nm, clash)
        dxf_polylines(HERE / 'dxf' / f'H-03-{nm.lower().replace(" ", "-")}.dxf', {'CUT': [('poly', q, True) for n, lo in items for q in lo], 'ENGRAVE': [('text', tuple(lo[0].mean(0)), n, 14) for n, lo in items]})
    s.notes(['Cut the hull panels first. Leave the rest until the hull is stitched: the frames may need fitting.', 'Parts marked 1/3, 2/3, 3/3 are glued up three thick to make 12 mm. Glue them oversize by 3 and trim after.',
             'The transom pad layers lie with their face grain up and down, the other layers with it across. Turn the middle layer 90° if there is room.', 'Hatch cover: 1104 x 374. The deck cut-out is too small for it.',
             'Strut knees: 12 mm birch, not from these sheets. Bearer layers, motor web and doubler come out of the deck cut-out. Cut the V of each bearer to fit in the boat.', 'The supplier may rip sheets to 406 wide for shipping. The deck (550), frames and transom then need a join on the centreline.',
             'Laser: only parts that fit the bed. Test the glue line on scrap: some WBP glues char. Use the exhaust. Sand the burnt edge before gluing.', 'dxf/ has the same layout at full size in mm.'], at=(365, 390), width=180)
    s.table([['Part', 'Pieces', 'Drawing'], ['bottom, side', '2 + 2', 'H-01, H-02'], ['deck, hatch cover, coaming', '1 + 1 + 4', 'H-04'], ['frame A, frame B, bulkhead', '1 each', 'F-01 to F-03'], ['transom, pad', '1 + 3 layers', 'F-04'], ['strut, thrust and motor web, beds', '3 + 3 + 3 + 6 layers', 'F-05'],
             ['foredeck doubler', '2 halves', 'H-04'], ['bearers, servo shelf', '13 blanks, 6', 'T-01'], ['hatch skirt, 23 wide', '4 x 552 + 2 x 366', 'H-04']], at=(365, 300), widths=[70, 50, 40], row=6, align='left')
    s.table([['Bearers, 3 layers each', 'Layers', 'Cut from'], ['payload, 4 off, 87 and 100 x 41', '12', '4 blanks 305 x 50'], ['power case, 2 off, 292 x 61', '6', '6 blanks 305 x 64'], ['battery tray, 2 off, 60 x 34', '6', '2 blanks 185 x 64'], ['controller plate, 2 off, 52 x 28', '6', '1 blank 185 x 64']], at=(365, 246), widths=[70, 25, 65], row=6, align='left')
    s.table([['Softwood, not ply', 'Size', 'Length'], ['sheer strips', '12 x 14', '2 x 2.09 m'], ['hatch ledge', '12 x 12', '2.9 m'], ['cover stiffeners', '12 x 18', '3 x 0.32 m']], at=(365, 206), widths=[70, 40, 50], row=6, align='left')
    return save(s, 'H-03', 'cutting-plan')


def h04():
    s = sheet('H-04', 'Deck, coaming and hatch cover', f'okoume plywood {PLY:g} mm', '1 set', size='C', tolerance='±1')
    sh = CUR[2][::8]; hx0, hx1 = ST['hatch_x_mm']; w = ST['hatch_w_mm']; hw = w / 2
    v = s.outline([np.r_[sh[:, :2], sh[::-1, :2] * [1, -1]], P.rounded(hx1 - hx0 + 8, w + 8, 12, ((hx0 + hx1) / 2, 0))], at=(270, 335), scale=.2, title='Deck, from above', title_gap=25)
    v.centerline((0, 0), (LOA, 0))
    v.dim((0, 275), (LOA, 0), 22, 'h').dim((0, -275), (0, 275), 10, 'v').dim((0, -275), (hx0 - 4, -hw - 4), -10, 'h').dim((hx0 - 4, -hw - 4), (hx1 + 4, -hw - 4), -28.5, 'h').dim((hx1 + 4, -hw - 4), (hx1 + 4, hw + 4), -8, 'v')
    ps = [(Y['estop'], 'red button Ø22', 11), (Y['disconnect'], 'disconnect, as the maker\'s template', 20), (Y['switch_12v'], '12 V switch, as the maker\'s template', 6), (Y['mast'], 'mast, 4 x M4', 8), ((1650, 60), 'antenna', 6), ((1650, -60), 'status light', 8), ((1840, 0), 'inspection plate, 114 opening', 57)]
    off = [(-4, -62), (6, 34), (-24, 46), (40, 33), (24, 37), (18, -46), (38, 21)]
    for (p, t, r), o in zip(ps, off):
        q = np.linspace(0, 2 * np.pi, 40); v.line(np.c_[p[0] + r * np.cos(q), p[1] + r * np.sin(q)], THIN * 1.4)
        v.leader(p, f'{t}\nx {p[0]}, y {p[1]}', dx=o[0], dy=o[1], size=2.2)
    ox, oy_ = Y['operator_panel']; hp = C['operator_panel']['holes_yd_mm']
    for y_, d_ in hp.values(): v.line([(ox + d_ / 2 * np.cos(a), oy_ + y_ + d_ / 2 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24)], THIN * 1.4)
    v.leader((ox, oy_ - 40), f'reset button, 3 lamps, buzzer\nx {ox}, see the table', dx=14, dy=-58, size=2.2)
    v.line([(1620, -219), (1620, 219)], THIN, '#8a5a1a', dash=(4, 2))
    for sg in (1, -1): v.line([(x, sg * min(P.side_y(x, 282, 4.4) - 12.5, 150)) for x in np.linspace(1624, 2080, 20)], THIN, '#8a5a1a', dash=(4, 2))
    v.leader((1990, -75), 'doubler under the deck', dx=10, dy=-16, size=2.2)
    rows = [['x', 'half width']] + [[f'{x}', f'{AT(CUR[2], x, 1):.1f}'] for x in [0, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800, 1900, 2000, 2050, 2100, 2150]]
    s.table(rows, at=(20, 248), widths=[18, 26], row=5, title='Deck edge')
    s.table([['On deck at x ' + str(ox), 'y', 'hole Ø', 'in the wire list'], *[[n, f'{y_:+d}', d_, 'SB2' if 'button' in n else 'LT, pin ' + {'red lamp': 'R', 'amber lamp': 'A', 'green lamp': 'G', 'buzzer': 'B'}[n]] for n, (y_, d_) in hp.items()]], at=(320, 98), widths=[34, 14, 16, 30], row=5, title='Operator panel, one row across the deck')
    # section through the coaming
    z0 = 0
    sec = [[(-70, 0), (0, 0), (0, 4), (-70, 4)], [(0, 0), (4, 0), (4, 28), (0, 28)], [(4, 16), (16, 16), (16, 28), (4, 28)], [(-60, 32.8), (22, 32.8), (22, 36.8), (-60, 36.8)], [(18, 10), (22, 10), (22, 32.8), (18, 32.8)], [(5, 28), (14.5, 28), (14.5, 32.8), (5, 32.8)]]
    sec = [[(q[0] if q[0] >= 0 else q[0], q[1]) for q in w_] for w_ in sec]
    sec[0] = [(4, 0), (70, 0), (70, 4), (4, 4)]; sec[3] = [(-60, 32.8), (22, 32.8), (22, 36.8), (-60, 36.8)]
    sec = [np.array(q, float) for q in sec]
    sec += [np.array(q, float) for q in ([(22, 8), (27, 8), (27, 32), (22, 32)], [(24, 4), (42, 4), (42, 5.2), (28.2, 5.2), (28.2, 13), (27, 13), (27, 5.2), (24, 5.2)])]
    c = s.outline(sec, at=(175, 205), scale=1.5, title='Section through the hatch edge')
    c._f = s._fill([sec[5] * 1.5 + c.off], fc='#222222')
    c.dim((0, 0), (0, 28), 8, 'v').dim((4, 16), (16, 16), -5, 'h')
    c.leader((10, 30.4), 'seal strip 9.5 x 4.8,\nstuck to the ledge', dx=34, dy=16).leader((10, 16), 'ledge 12 x 12 softwood', dx=-20, dy=-16).leader((-40, 34.8), 'cover, 4 mm ply', dx=-8, dy=12).leader((62, 4), 'deck', dx=4, dy=12)
    c.leader((27, 26), 'skirt 4 x 23,\nlatch body on it', dx=22, dy=-2).leader((38, 5), 'catch, on 2 studs\nthrough the deck', dx=16, dy=-16).label((-35, 12), 'hatch opening', 2.4)
    # cover
    k = s.outline([P.rounded(hx1 - hx0 + 44, w + 44, 18)], at=(405, 205), scale=.2, title='Hatch cover, from above', title_gap=16)
    k.dim((-552, -187), (552, -187), -8, 'h').dim((-552, -187), (-552, 187), 8, 'v')
    for x in [q - (hx0 + hx1) / 2 for q in ST['latches']['x_mm']]:
        for y in (-1, 1): k.line([(x - 15, y * 187), (x - 15, y * 198), (x + 15, y * 198), (x + 15, y * 187)], THIN * 1.6)
    k.dim((-420, 187), (-140, 187), 10, 'h').leader((420, 187), 'latch, 8 off', dx=12, dy=14)
    for x in (-277, 0, 277): k.line([(x, -160), (x, 160)], THIN, '#8a5a1a', dash=(4, 2))
    k.label((139, 0), 'three stiffeners 12 x 18 under', 1.9)
    s.notes(['Cut the deck opening 1068 x 338. The coaming stands in it and leaves 1060 x 330 clear.', 'Seal strip pressed from 4.8 to about 3 by the latches. One joint only, at the aft edge, cut at 45° and glued.',
             'Doubler: 4 mm ply glued under the foredeck between the sheer strips, x 1624 to 2080, with the same 114 hole.', 'Deck glues to a 12 x 14 pine strip inside each side, x 17 to 2080. Its forward end tapers with the bow.', 'Edges of the cut-out: two coats of epoxy before the coaming goes on.', 'The deck overhangs the hull by 3 all round until it is glued, then trim flush.',
             'Latches: body on the skirt with two M3 x 10 countersunk from inside, nyloc outside. Catch bent to an L, on two M3 x 16 countersunk screws pushed up through the deck from below, heads bedded in epoxy BEFORE the deck goes on: the foam hides them later. Middle of each catch 200 from the centreline, at the x of the latch. Slot the catch foot 5 long and measure the real latch first.',
             'Leak test: a hose on the closed hatch for 5 minutes. No drops inside.'], at=(80, 125), width=210)
    s.notes([f"Cover with skirt, stiffeners and seal: {P.mass('hatch cover', 'hatch cover stiffeners', 'hatch seal'):.2f} kg by volume, latches {P.mass('hatch latches'):.2f}. Weigh it.", 'If heavy: cut the cover from 3 mm ply and keep the stiffeners. That saves about 0.28 kg high up.'], at=(320, 125), width=200, title='Weight')
    return save(s, 'H-04', 'deck-and-hatch')


def strake_mould():
    """Mould strips for the strakes, rolled out flat: along the outer edge, up = depth. Two pieces a side; each turned so that it lies level."""
    x0, x1 = ST['strakes']['x_mm']
    x = np.arange(x0, x1 - 29, 10.)                   # the last 30 mm are too low for a strip: shaped by hand
    q = np.array([P.strake_section(a) for a in x])
    u = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(q[:, 1, 0])))]
    out, k = [], int(np.argmin(abs(x - 1400)))
    for i, j in ((0, k + 1), (k, len(x))):
        hull, low = np.c_[u[i:j], -q[i:j, 1, 1]], np.c_[u[i:j], -q[i:j, 2, 1]]          # boat upside down: the hull is below, the strake stands up
        a = -np.arctan2(*(hull[-1] - hull[0])[::-1]); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        r = np.r_[hull, low[::-1]] @ R.T
        out.append(r - r.min(0))
    return out


def h05():
    k = ST['strakes']; (x0, x1), W = k['x_mm'], k['width_mm']
    s = sheet('H-05', 'Spray strakes, later upgrade', 'epoxy with milled glass and silica, cast on the hull', '2, mirror pair', size='C', tolerance='±1', scale_note='see views')
    keel, chine, _ = CUR
    X = np.arange(800, 2001, 20.); ych = lambda x: AT(chine, x, 1)
    v = s.outline([np.r_[np.c_[X, [ych(x) for x in X]], np.c_[X[::-1], [-ych(x) for x in X[::-1]]]]], at=(265, 330), scale=.36, title='Bottom, seen from below, x 800 to 2000. Bow to the right, starboard on top', title_gap=9)
    v.centerline((790, 0), (2010, 0))
    xs = np.r_[np.arange(x0, x1, 20.), x1]
    for sg in (1, -1):
        q = np.array([P.strake_section(x)[:2, 0] for x in xs])
        v.line(np.r_[np.c_[xs, sg * q[:, 1]], np.c_[xs[::-1], sg * q[::-1, 0]], [[xs[0], sg * q[0, 1]]]], THIN * 2, RED)
    st = [1020, 1200, 1400, 1600, 1700, 1800]
    for x in st:
        v.line([(x, -ych(x)), (x, ych(x))], THIN * .7, '#50627a', dash=(3, 2)); v.label((x, -ych(x)), f'x {x}', 2.1, dy=-4)
    v.leader((1020, 105), 'square end, NEVER further aft', dx=-18, dy=46).leader((1700, 85), 'narrows to nothing', dx=16, dy=36).leader((900, 60), 'bottom stays smooth', dx=14, dy=-40)
    sl = lambda x: np.hypot(1, (AT(chine, x, 2) - AT(keel, x, 2)) / ych(x))
    rows = [['x', 'A', 'B', 'C', 'width', 'depth']]
    for x in st:
        i, o, t = P.strake_section(x); rows.append([f'{x}', f'{o[0]:.1f}', f'{o[0] * sl(x):.1f}', f'{(ych(x) - o[0]) * sl(x):.1f}', f'{o[0] - i[0]:.1f}' if x < x1 else '0', f'{o[1] - t[1]:.1f}' if x < x1 else '0'])
    s.table(rows, at=(20, 224), widths=[24, 26, 26, 26, 24, 24], row=6, title='Where the outer edge goes, both sides the same')
    s.notes(['A: from the centreline, level.', 'B: from the keel, along the bottom.', 'C: from the chine, along the bottom. Mark with this one.', 'Width is level across the boat. Depth is at the outer edge.'], at=(180, 224), width=95, title='The columns', number=False)
    for x, at in ((1200, (355, 180)), (1600, (470, 180))):
        i, o, t = P.strake_section(x); m = (o[1] - i[1]) / (o[0] - i[0])
        sk = np.array([(i[0] - 6, i[1] - 6 * m), (o[0] + 6, o[1] + 6 * m), (o[0] + 6, o[1] + 6 * m + 4), (i[0] - 6, i[1] - 6 * m + 4)])
        c = s.outline([sk, np.array([i, o, t])], at=at, scale=5, title=f'Section at x {x}, port, looking aft', title_gap=16)
        c._f = s._fill([np.array([i, o, t]) * 5 + c.off], fc='#e8c9a0')
        c.dim(tuple(i), tuple(t), -8, 'h', text='{} level').dim(tuple(t), tuple(o), -14, 'v')
        if x == 1200: c.leader(tuple(t), 'SHARP, radius\nunder 0.5', dx=4, dy=-15).leader((i[0] - 3, i[1] - 3 * m + 2), 'bottom, glassed', dx=10, dy=34)
    f = [np.array([(x0 - 60, 0), (x0 + 90, 0), (x0 + 90, 4), (x0 - 60, 4)]), np.array([(x0, -4.4), (x0 + 90, -4.4), (x0 + 90, 0), (x0, 0)])]
    e = s.outline(f, at=(410, 82), scale=1, title='Aft end, from the side', title_gap=12)
    pcs = strake_mould()
    for n, (r, at) in enumerate(zip(pcs, ((120, 72), (120, 40)))):
        g = s.outline([r], at=at, scale=.45, title=f'Mould strip {"aft" if n == 0 else "forward"}, 2 off, 3 mm acrylic, rolled out', title_gap=7)
        g.dim((0, r[:, 1].max()), (r[:, 0].max(), r[:, 1].max()), 5, 'h')
    dxf_polylines(HERE / 'dxf/H-05-strake-mould.dxf', {'CUT': [('poly', r + [0, 30. * m + 60 * n], True) for n, r in enumerate(pcs) for m in (0, 1)]})
    e.leader((x0, -4), 'cut square, sharp', dx=-16, dy=-8).leader((x0 - 40, 0), 'smooth to the transom', dx=-10, dy=16)
    kg = 2 * P.strake(1).val().Volume() * 1e-9 * k['kg_m3']
    s.notes(['NOT ON THE FIRST BOAT. Recommended first upgrade after the trials with the plain bottom: engineering/validation/cfd/STRAKES.md. Hull panels, frames and all cut files stay as they are.',
             'One strake each side. Underside LEVEL across the boat, outside face UPRIGHT. That is why the depth grows forward, where the bottom is steeper.', f'Nothing aft of x {x0}: water must leave the strake there and not touch it again. Keep the bottom behind it smooth.',
             'Mark the outer edge with C, check with B. The mould strips (dxf/H-05-strake-mould.dxf) are cut to the depth: hull edge down, level edge up, boat upside down.', 'Simulated from x 1020 to 1400. The part ahead of that is drawn to follow the chine and fade out; it is dry at 10 m/s.', f'Both together about {kg * 1000:.0f} g, calculated with {k["kg_m3"]} kg/m3. How to make them: build manual, step 15a.',
             'The forward cradle and any trailer pad between x 1020 and 1800 need a notch 20 wide and 10 deep for each strake.'], at=(20, 172), width=270)
    s.table([['Check', 'Limit'], ['left and right, each station', '1 apart'], ['underside, a level across it', 'level within 0.3 over the 12'], ['edge radius, feel and look', 'under 0.5, no chips'], ['line seen from the bow', 'smooth, no wave over 1']], at=(20, 122), widths=[70, 80], row=6, align='left')
    return save(s, 'H-05', 'strakes-option')


# ------------------------------------------------------------------ frames
def frame_sheet(num, nm, extra, title=None):
    f = next(q for q in ST['frames'] if q['name'] == nm)
    o, holes = P.frame_outline(f)
    s = sheet(num, title or f'{nm[0].upper() + nm[1:]}, x = {f["x"] * 1000:.0f}', f'okoume plywood {PLY:g} mm', 1, tolerance='±1, fit to the hull')
    v = s.outline([o, *holes], at=(150, 170), scale=.4, title='Seen from aft (port on the left)', title_gap=20) if False else s.outline([o * [-1, 1], *[h * [-1, 1] for h in holes]], at=(150, 170), scale=.4, title='Seen from aft, port on the left', title_gap=20)
    v.centerline((0, o[:, 1].min()), (0, DEPTH))
    x0, x1, z0 = o[:, 0].min(), o[:, 0].max(), o[:, 1].min()
    ch = o[1]; xt = np.abs(o[o[:, 1] > DEPTH - 1][:, 0]).max(); zn = o[2][1]
    v.dim((-xt, DEPTH), (xt, DEPTH), 18, 'h').dim((-ch[0], ch[1]), (ch[0], ch[1]), -40 * 1.0 if False else -(ch[1] - z0) * .4 - 9, 'h')
    v.dim((x1, z0), (xt, DEPTH), -16, 'v')
    v.dim((x0, z0), (-ch[0], ch[1]), 10, 'v') if False else v.dim((-xt, DEPTH), (-ch[0], ch[1]), -22, 'v')
    if f.get('open'):
        w, h, zc = f['open']
        v.dim((-w / 2, zc + h / 2), (w / 2, zc + h / 2), -9, 'h').dim((w / 2, zc - h / 2), (w / 2, zc + h / 2), -8, 'v').dim((-w / 2, zc + h / 2), (-w / 2, DEPTH), 7, 'v').radius((-w / 2 + 25, zc - h / 2 + 25), 25, 225, 'R25', 8)
    s.table([['Point', 'across', 'up from keel'], ['keel', '0', f'{o[0][1]:.1f}'], ['chine', f'±{ch[0]:.1f}', f'{ch[1]:.1f}'], ['notch, outside', f'±{x1:.1f}', f'{zn:.1f}'], ['notch, inside', f'±{xt:.1f}', f'{zn:.1f}'], ['deck', f'±{xt:.1f}', f'{DEPTH:.1f}']], at=(300, 245), widths=[28, 36, 36], row=6, title='Corners')
    s.notes(['Outline is the inside of the hull with a 0.6 gap for glue.', 'The top edge touches the deck. The two notches take the 12 x 14 sheer strips.', *extra], at=(300, 196), width=120)
    s.notes([f"Weigh it: {P.mass(nm):.2f} kg with two coats of epoxy, before the fillets.", 'Full size: full_size/' + num + '-*.pdf and dxf/' + num + '.dxf.'], at=(14, 52), width=200, title='Check')
    dxf_polylines(HERE / 'dxf' / f'{num}.dxf', {'CUT': [('poly', o, True)] + [('poly', h, True) for h in holes], 'ENGRAVE': [('text', (-60, DEPTH - 25), nm.upper(), 10)]})
    full(num, nm, [o, *holes])
    return save(s, num, nm.replace(' ', '-'))


def full(num, name, loops, roll=False):
    """Full-size plot with a check line."""
    q = np.concatenate(loops); lo, hi = q.min(0), q.max(0)
    w, h = hi - lo
    s = Sheet(name, size=(float(w + 60), float(h + 75)), rev_paths=REV, frame=False)
    v = s.outline(loops, at=((w + 60) / 2, h / 2 + 55), scale=1, width=.35)
    n = 2000 if w > 2100 else 200 if w > 210 else 100
    s.line([(30, 24), (30 + n, 24)], .3)
    for x in (30, 30 + n): s.line([(x, 20), (x, 28)], .3)
    s.text((34, 27), f'{D["name"]}  {num}  {name}   full size, print at 100 %   this line is {n} mm long   rev {s.rev}  {s.date}', 3.2)
    return s, v


def f01(): return frame_sheet('F-01', 'frame A', ['The side foam is cut to butt against both faces. No slots.', 'The opening is the way in to the strut bolts and the servo. Sand its edge round, R2.', 'The two strut knees glue to its aft face, y 45 to 57 each side, up to z 76.', 'Water must pass: cut a 15 x 10 limber hole at the keel after fitting, and seal it.'])
def f02(): return frame_sheet('F-02', 'frame B', ['The power case sits 6 forward of this frame. Keep fillets on the front face under 5 above z 60.', 'The 80 mm fan screws to a strip across the aft face, middle at z 145, and blows aft.', 'Wires to the case pass through the opening, not through new holes.', 'Limber hole 15 x 10 at the keel.'])
def f03(): return frame_sheet('F-03', 'collision bulkhead', ['No opening. This wall keeps the bow dry: the fillet must be continuous on both sides.', 'The bottom panels are slightly round here, up to 2.2. Scribe the lower edge to the hull.', 'One cable gland for mast, antenna and light at y 0, z 250. Fit the gland before the deck.'])


def f04():
    s = sheet('F-04', 'Transom and rudder pad', f"okoume plywood, {PLY:g} mm and 3 x {PLY:g} mm", '1 + 1', tolerance='±1')
    o, pad = P.transom_outline(), P.pad_outline()
    (ck, zk), (cd, _) = o[1], o[2]
    v = s.outline([o * [-1, 1]], at=(135, 175), scale=.4, title='Transom, seen from aft, port on the left', title_gap=22)
    v.line(np.r_[pad, pad[:1]] * [-1, 1], THIN, '#8a5a1a', dash=(5, 2)); v.centerline((0, 0), (0, 300))
    v.dim((-cd, 300), (cd, 300), 10, 'h').dim((cd, o[0][1]), (cd, 300), -12, 'v').dim((-ck, zk), (ck, zk), -42, 'h')
    v.dim((-60, 300), (60, 300), -8, 'h', text='pad {}')
    for y, z in F['brk_bolts']:
        for sg in (1, -1): v.center((sg * y, z), 4)
    v.leader((15, 123), '4 x Ø6.5, y ±15,\nz 37 and 123', dx=32, dy=10)
    pr, zr = C['servo']['tiller_r_mm'], C['servo']['pushrod_z_mm']
    v.center((-pr, zr), 8).leader((-pr, zr), f'push rod Ø14, z {zr:.0f},\ny +{pr} (port), bellows', dx=26, dy=-14)
    oy, oz = Y['cooling_outlet'][1:]
    v.center((-oy, oz), 6).leader((-oy, oz), f'cooling outlet Ø8,\ny +{oy} (port), z {oz}', dx=6, dy=-40)
    p = s.outline([pad * [-1, 1]], at=(335, 185), scale=.4, title='Pad, inside', title_gap=14)
    p.dim((-60, 300), (60, 300), 8, 'h').dim((100, pad[0][1]), (100, 300), -22, 'v').dim((100, pad[0][1]), (100, 170), -10, 'v').dim((-100, 41), (100, 41), -26, 'h')
    s.table([['Point', 'across', 'up from keel'], ['keel', '0', f'{o[0][1]:.1f}'], ['chine', f'±{o[1][0]:.1f}', f'{o[1][1]:.1f}'], ['deck', f'±{o[2][0]:.1f}', '300']], at=(300, 92), widths=[28, 36, 36], row=6, title='Corners of the transom')
    s.notes(['The transom fits between the panels, inside their aft ends. Trim the panels flush with it.', 'Glue the pad to the transom flat on the bench before stitching. Weight on it, plastic under it.', 'ON THE BENCH, before the transom goes in: clamp the bracket in place as the template and drill 6.5; take it off, open to 9.5, fill; next day drill 6.5 through the bracket again. Then bond the tapped backing plate on with the bracket and four WAXED M6 x 30 screws holding it. Screws out when hard.',
             'Drill every hole through the transom 3 oversize, fill with thickened epoxy, then drill again. No screw may touch bare wood.', 'The static waterline is at z 115. Lower bolts, tab screws and slots are under water.', 'The upper corners take the ends of the sheer strips: butt them against the transom.'], at=(14, 58), width=225)
    dxf_polylines(HERE / 'dxf/F-04.dxf', {'CUT': [('poly', o, True), ('poly', pad + [420, 0], True)]})
    full('F-04', 'transom', [o])[0].save(HERE / 'full_size/F-04-transom', png=False)
    return save(s, 'F-04', 'transom-and-pad')


def f05():
    s = sheet('F-05', 'Webs, strut knees, engine beds', '12 mm: three layers of 4 mm okoume, epoxy glued; knees 12 mm birch', '3 + 2 + 2', size='C', tolerance='±1')
    w = P.strut_web_outline() * [-1, 1]; g = P.strut_geom()
    x0, x1 = F['strut_web_x']; mw = P.section_outline(sum(ST['motor_web']['x_mm']) / 2000, ST['motor_web']['top_mm'], ST['motor_web']['width_mm'] / 2)
    v = s.outline([w], at=(140, 362), scale=.7, title=f'Strut web, x {x0} to {x1}, seen from aft', title_gap=18)
    v.dim((-150, 85), (150, 85), 8, 'h').dim((150, w[:, 1].min()), (150, 85), -10, 'v').centerline((0, 5), (0, 85))
    ys, sw = C['strut']['tang_y_mm'], C['strut']['slot_w_mm']; z0, z1 = C['strut']['bolt_z_mm']
    v.dim((-ys, 85), (ys, 85), 20, 'h', text='{} slot middles')
    v.leader((-ys, 40), f'slot {sw} wide, UPRIGHT,\nopen at the bottom,\nto z {C["strut"]["tang_top_mm"] + 2}', dx=-24, dy=-20)
    dr, fl = P.strut_web_drain(), ST['strut_filler']; v.line(np.r_[dr, dr[:1]], THIN * 1.6)
    v.leader((0, dr[:, 1].mean()), f"drain Ø{fl['drain_mm']}, z {dr[:, 1].mean():.0f}", dx=4, dy=20)
    kn = ST['strut_knee']; (kx0, kx1), (ky0, ky1) = kn['x_mm'], kn['y_mm']
    for sg in (1, -1): v.line([(sg * ky0, P.inner_z(ky0)), (sg * ky0, kn['top_mm']), (sg * ky1, kn['top_mm']), (sg * ky1, P.inner_z(ky1))], THIN, '#8a5a1a', dash=(4, 2))
    v.leader((ky0, 60), 'knee in front', dx=-8, dy=-34)
    tw, th = P.thrust_web_outline()
    t = s.outline([tw, th], at=(140, 268), scale=.55, title='Thrust web, square to the shaft', title_gap=18)
    t.dim((-205, tw[:, 1].max()), (205, tw[:, 1].max()), 8, 'h').dim((205, tw[0][1]), (205, tw[:, 1].max()), -10, 'v').dim((205, 0), (205, tw[:, 1].max()), -20, 'v', text='{}').dia((0, 0), 28, 60, 'Ø28, clears spacer and collar', 16)
    for y in (-17, 17):
        for z in (-13, 13): t.center((y, z), 3)
    zl = tw[:, 1].min(); t.line([(-7.5, zl + 1), (-7.5, zl + 11), (7.5, zl + 11), (7.5, zl + 1)], THIN * 1.4).leader((7.5, zl + 8), 'limber hole 15 x 10', dx=30, dy=-6)
    t.leader((-17, 13), '4 x M5 for the block', dx=-26, dy=14)
    sg = P.engine_bed(1)
    bb = sg.val().BoundingBox()
    b = s.view(sg, 'front', at=(140, 178), scale=.6, title='Engine bed, side', title_gap=16, hidden=False)
    hi = ST['engine_bed_high_mm']
    b.dim((bb.xmin, 60, hi['top']), (bb.xmax, 60, hi['top']), 12, 'h').dim((bb.xmin, 60, hi['top']), (hi['x_to'], 60, hi['top']), 5, 'h').dim((bb.xmax, 60, 28), (bb.xmax, 60, F['bed_top']), -8, 'v')
    e = s.view(sg, 'left', at=(245, 178), scale=1, title='End', title_gap=16, hidden=False)
    e.dim((0, 72, hi['top']), (0, 60, hi['top']), 6, 'h').dim((0, 72, bb.zmin), (0, 72, hi['top']), 12, 'v')
    m = s.outline([mw], at=(140, 95), scale=.55, title='Motor web, upright', title_gap=16)
    m.dim((-205, mw[:, 1].max()), (205, mw[:, 1].max()), 8, 'h').dim((205, mw[0][1]), (205, mw[:, 1].max()), -10, 'v')
    zl = mw[:, 1].min(); m.line([(-7.5, zl + 1), (-7.5, zl + 11), (7.5, zl + 11), (7.5, zl + 1)], THIN * 1.4).leader((7.5, zl + 8), 'limber hole 15 x 10', dx=30, dy=-6)
    kw = P.strut_knee(1); kb = kw.val().BoundingBox()
    q = s.view(kw, 'front', at=(370, 178), scale=1, title='Strut knee, 2 off, mirror pair, 12 mm BIRCH ply', title_gap=18)
    q.dim((kx0, 45, kn['top_mm']), (kx1, 45, kn['top_mm']), 14, 'h').dim((kx0, 45, kn['top_mm']), (P.strut_geom()['b'][0] + P.BOLT_DX, 45, kn['top_mm']), 6, 'h').dim((kx1, 45, kb.zmin), (kx1, 45, kn['top_mm']), -10, 'v')
    q.leader((P.strut_geom()['b'][0] + P.BOLT_DX, 45, z0), f'2 x Ø5.3, z {z0} and {z1}', dx=22, dy=6).leader(((kx0 + kx1) / 2 + 20, 45, kb.zmin + 8), 'limber hole 15 x 10', dx=14, dy=-14)
    # assembly side view on the shaft line
    zz = lambda s_: P.along(s_)
    s.table([['Part', 'x from transom', 'across', 'top at z'], ['strut web', f'{x0} to {x1}', '±150', '85'], ['strut knees', f'{kx0} to {kx1}, to frame A', f'{ky0:.0f} to {ky1:.0f} each side', f"{kn['top_mm']}"], ['thrust web, on the shaft line', f'{zz(P.WEB_S)[0]:.0f} to {zz(P.WEB_S + 12)[0]:.0f}', '±205', '95'], ['engine beds', f'{bb.xmin:.0f} to {bb.xmax:.0f}', '60 to 72', f"{hi['top']} aft of x {hi['x_to']}, then {F['bed_top']}"], ['motor web', f"{ST['motor_web']['x_mm'][0]} to {ST['motor_web']['x_mm'][1]}", '±205', f"{ST['motor_web']['top_mm']}"]],
            at=(290, 395), widths=[64, 46, 34, 62], row=6, align=['left', 'center', 'center', 'center'], title='Where they go')
    s.notes(['Strut web: the upright tangs of the strut stand in its slots and show 22 in front of it. They bolt to the knees.', 'Thrust web: it leans aft at the top by 10°, so it is square to the shaft. The bearing block pushes against its aft face.',
             'Engine beds: aft ends cut to the 10° lean of the thrust web. Glue both ends to the webs, no gap. They are 82 high aft because the upper slots of the motor plate angles are at z 70.', 'HOLD POINT: tape BOTH faces of the thrust web to the bottom with 75 mm glass, wet on wet over the fillet. Without it the joint has a factor of 1.4 to 2.2, needs 3.', 'Fit both webs dry on the inside glass. Coat, bed in thickened epoxy. Fillets radius 15: thrust web both sides, strut web forward side only (note 8). Round the upright corners at the web ends to R5. Carry fillet and tape 25 past both ends of every web, up the side if the chine is nearer.',
             'Set the thrust web on a straight 3/8 in bar pushed through the strut and the tube hole. It must touch the block all round: feeler 0.2 does not go in.', 'KNEES: birch ply, face grain fore and aft, inboard faces of the tangs. Glue them to strut web, bottom and frame A with the WAXED strut bolted to them as the jig. HOLD POINT: glass tape 75 wide, 35 on the wood and 35 on the bottom, on both faces of each knee. Birch only, not okoume.', 'STRUT WEB: tape 50 or wider on the FORWARD face. Behind it no tape: fill the gap to the transom and its pad with thickened epoxy, 20 deep over the full 300 width, about 75 g. Lay the bead first, lower the web into it, top up from above. HOLD POINT: look with a mirror, no gap. The drain hole stays within 10 of the centreline. Plug it with a waxed rod while you fill, pull it when hard, and seal the edge of the hole with epoxy, two coats.',
             'The rudder backing plate is on the transom before the strut web goes in. Only 2 is left between them, and 8 between web and transom pad.', 'Both beds level with each other within 0.5 over their length.',
             'Motor web: stops the motor rocking. Cut the 15 x 10 limber holes in the motor web and the thrust web BEFORE gluing, coat them three times and keep the fillet out of them. Without them water stays between the webs.'], at=(290, 343), width=250)
    full('F-05', 'strut web', [w, dr])[0].save(HERE / 'full_size/F-05-strut-web', png=False)
    full('F-05', 'motor web', [mw])[0].save(HERE / 'full_size/F-05-motor-web', png=False)
    full('F-05', 'thrust web', [tw, th])[0].save(HERE / 'full_size/F-05-thrust-web', png=False)
    dxf_polylines(HERE / 'dxf/F-05.dxf', {'CUT': [('poly', w, True), ('poly', dr, True), ('poly', tw + [420, 0], True), ('poly', th + [420, 0], True), ('poly', mw + [840, 0], True)]})
    return save(s, 'F-05', 'webs-and-beds')


# ------------------------------------------------------------------ drive line
def m01():
    s = sheet('M-01', 'Shaft line, section on the centreline', 'assembly', 1, size='C', tolerance='see table')
    k = .55
    v = s.outline([[(-48, -65), (870, -65), (870, 60), (-48, 60)]], at=(279, 325), scale=k, width=0, color='none')
    bx = lambda a, b, r, r0=0, c=INK, h=None: [v.line([(a, z0), (b, z0), (b, z1), (a, z1), (a, z0)], THIN * 1.7, c) for z0, z1 in (((r0, r), (-r, -r0)) if r0 else ((-r, r),))]
    v.centerline((-60, 0), (880, 0), 2)
    bx(P.SHAFT_AFT, P.SHAFT_FWD, 5)
    v.line([(P.HUB_AFT, 12), (P.HUB_AFT - 10, 10.5), (P.HUB_AFT - 24, 5.4), (P.HUB_AFT - 28, 0), (P.HUB_AFT - 24, -5.4), (P.HUB_AFT - 10, -10.5), (P.HUB_AFT, -12)], THIN * 1.7)
    bx(P.HUB_AFT, P.HUB_FWD, 12, 5)
    v.line([(-3, 12), (-9, 64), (3, 64), (9, 12)], THIN * 1.7); v.line([(-3, -12), (-9, -64), (3, -64), (9, -12)], THIN * 1.7)
    ss = C['strut']
    b0, b1 = ss['barrel_s_mm']; bx(b0, b1, 12.7, 6.35); bx(b0, b0 + 17.8, 6.35, 5, RED); bx(b0 - 1.2, b0, 8.7, 5, RED); bx(P.HUB_FWD, P.HUB_FWD + C['hub_sleeve']['len_mm'], 7, 5)
    v.line([(25, 12), (34, 62)], THIN * 1.4); v.line([(59, 12), (68, 62)], THIN * 1.4)
    t0 = C['shaft']['tube_start_mm']
    bx(t0, P.TUBE_END, 8, 6); bx(P.TUBE_END - 10, P.TUBE_END + 12, 13, 8); bx(P.TUBE_END + 4.5, P.TUBE_END + 11.5, 10, 5)
    # hull skin: keel at z = 0 and 4
    import math
    hz = lambda z: [(x_ * math.cos(P._t) + (z + 80) * math.sin(P._t), -x_ * math.sin(P._t) + (z + 80) * math.cos(P._t)) for x_ in (0, 860)]
    for z in (0, 4): v.line(hz(z), THIN * 1.4, '#8a5a1a')
    a = hz(0)[0]; tr = [(-(0) + 0 * 1, 0)]
    v.line([(z_ * math.sin(P._t) + 80 * math.sin(P._t), (z_ + 80) * math.cos(P._t)) for z_ in (0, 0)], THIN)
    cl, od = P.TB['collar_mm'][0], P.TB['spacer_od_mm'] / 2
    bx(P.COLLAR_AFT, P.COLLAR_AFT + cl, 9.5, 5); bx(F['block_s'], P.WEB_S, 18, 5); bx(P.COLLAR_FWD, P.COLLAR_FWD + cl, 9.5, 5)
    bx(F['block_s'] - P.TB['spacer_aft_mm'], F['block_s'], od, 5, RED); bx(F['block_s'] + 2 * P.BRG_W, P.COLLAR_FWD, od, 5, RED)
    bx(P.WEB_S, P.WEB_S + 12, 34, 14, '#8a5a1a')
    h_ = F['hub_len']
    bx(P.COUP_AFT, P.COUP_AFT + h_, 15, 5); bx(P.COUP_FWD - h_, P.COUP_FWD, 15, 6); bx(P.COUP_AFT + h_, P.COUP_FWD - h_, 13.5)
    bx(P.PLATE_S, P.PLATE_S + 6, 42, 18); bx(P.MOT_AFT, P.MOT_AFT + C['motor']['len_mm'], 40)
    B = [((-40, 3), 1, 26), ((0, 40), 2, 14), ((9.7, 0), 3, 52), ((50, 9), 4, 52), ((300, 5), 5, 40), ((t0 + 60, 7), 6, 38), ((P.TUBE_END + 8, 10), 7, 34), ((P.COLLAR_AFT + 4, 9), 8, 44), ((F['block_s'] + 11, 14), 9, 40), ((P.WEB_S + 9, 28), 10, 30), ((P.COLLAR_FWD + 5, 9), 8, 44), ((P.COUP_AFT + 17, 13), 11, 32), ((P.PLATE_S + 3, 36), 12, 34), ((830, 30), 13, 18)]
    import matplotlib.patches as mp
    for p, n, h in B:
        q = v.at(p); e = np.array([q[0], v.at((0, 0))[1] + h + 6]) if n != 2 else q + [-14, 20]
        s.arrow(e, q); s.ax.add_patch(mp.Circle(e + [0, 3], 3, fc='white', ec=INK, lw=.8, zorder=7)); s.text(e + [0, 3], str(n), 2.4, ha='center', va='center_baseline', bold=True).set_zorder(8)
    lev = v.at((0, 0))[1]
    marks = [(P.SHAFT_AFT, 'shaft end'), (0, 'propeller'), (P.PIN_S, 'pin'), (b0, ''), (b1, ''), (t0, 'tube'), (P.TUBE_END, 'tube'), (F['block_s'], 'block'), (P.WEB_S, 'web'), (P.COUP_AFT, 'coupling'), (P.SHAFT_FWD, 'shaft end'), (P.MOT_AFT, 'motor face')]
    v.dim((P.SHAFT_AFT, -5), (P.SHAFT_FWD, -5), -74, 'h', text='shaft {}')
    v.dim((0, -12), (b0, -12), -48, 'h').dim((b0, -12), (b1, -12), -40, 'h').dim((b1, -12), (t0, -8), -48, 'h', text='{}').dim((t0, -8), (P.TUBE_END, -8), -40, 'h').dim((P.TUBE_END, -8), (F['block_s'], -18), -40, 'h').dim((F['block_s'], -18), (P.WEB_S, -18), -48, 'h').dim((P.COUP_AFT, -15), (P.COUP_FWD, -15), -52, 'h', text='{}')
    v.dim((P.SHAFT_FWD, -15), (P.MOT_AFT, -15), -76, 'h')
    s.text((30, 408), 'Drawn along the shaft. In the boat this line climbs 10° forward and passes the propeller centre at x 0, z -80.', 2.6)
    s.text((v.at((190, 0))[0], lev + 45), 'under the hull', 2.6, '#8a5a1a'); s.text((v.at((590, 0))[0], lev + 60), 'inside the hull', 2.6, '#8a5a1a')
    s.table([['No', 'Part', 'Drawing or size'], ['1', 'tail cone, 3/8-24, 1/16 in split pin', 'M-06'], ['2', 'propeller', 'M-06'], ['3', 'shear pin, brass, Ø3 x 19; loose sleeve', 'M-05, M-02'], ['4', 'V-strut, ONE bush RFI-0608-12, aft end', 'M-02'], ['5', 'shaft 3/8 in (9.525), 17-4PH', 'M-05'], ['6', 'hull tube 5/8 in, a bush in each end', 'M-03'],
             ['7', 'seal housing, seal 9.5 x 20 x 7', 'M-03'], ['8', 'collar 3/8 in, two; two spacer sleeves', 'buy, M-03'], ['9', 'thrust block, two SR6-2RS bearings', 'M-03'], ['10', 'thrust web', 'F-05'], ['11', 'jaw coupling D30-L35, 3/8 in and 12 mm', 'buy'], ['12', 'motor plate with cooling tube', 'M-04'], ['13', 'motor 80 x 107, shaft 12', 'buy']],
            at=(20, 222), widths=[10, 72, 52], row=5.4, align=['center', 'left', 'left'])
    s.table([['Check', 'Limit'], ['shaft run-out on V-blocks', '0.1 total'], ['shaft turns by hand, all bushes in', 'no tight spot, under 0.1 Nm'], ['offset at the coupling, dial gauge on the hub', '0.2 total reading 0.4'], ['tilt at the coupling, feeler round the gap', '0.25 across the 30 mm hub'],
             ['gap at the spider, shaft pushed forward', '1.0 ±0.3'], ['end play', '0.1 to 0.2'], ['blade to strut barrel, shaft pushed forward', '4 or more'], ['propeller tip to hull', '14 or more']], at=(168, 222), widths=[92, 56], row=6, align='left', title='Pass or fail')
    s.notes(['Order of assembly: strut, tube and housing glued on a straight 3/8 in bar; seal; bushes; shaft pushed in from aft; inside, thread on: collar, short spacer, cover, block, long spacer, collar; coupling hub; motor on its plate; propeller; rudder last.',
             'Positions along the shaft are from the propeller centre. They assume a coupling 35 long with 11 of bore in each hub. Measure the real parts before you cut the shaft.', 'Thrust path: propeller, pin, shaft, aft collar, short spacer, bearing inner rings, balls, outer rings, block, web, hull.', 'The bearings are sealed: no grease needed. The seal keeps water out of the hull, not the bearings: keep them dry.',
             'NEVER RUN THE BUSHES DRY. On the stand, feed water to the strut bush and into the aft end of the hull tube the whole time.', 'Only one bush in the strut. A second one there puts a shaft bending mode on the blade rate at 10 m/s.', 'Speed limit 4,380 rpm, about 11 m/s. Set it in the controller.', f'The {C["hub_sleeve"]["len_mm"]} sleeve between hub and strut bush keeps the blades off the barrel when the pin breaks.'], at=(330, 222), width=205)
    return save(s, 'M-01', 'shaft-line')


def m02():
    s = sheet('M-02', 'V-strut', 'legs 316 flat 1/4 x 1-1/2 in; barrel 304 tube 1 x 1/4 in; TIG welded', 1, size='C', tolerance='±0.3')
    w, g, ss = P.strut(), P.strut_geom(), C['strut']
    b, yt, zt, (z0, z1) = g['b'], ss['tang_y_mm'], ss['tang_top_mm'], ss['bolt_z_mm']
    a, p0, arc, e = P.leg_path()
    wet, bend, up = np.linalg.norm(p0 - a), np.linalg.norm(np.diff(arc, axis=0), axis=1).sum(), np.linalg.norm(e - arc[-1])
    v = s.view(w, 'left', at=(130, 300), scale=1, title='Seen from aft', title_gap=8)
    v.dim((0, yt, zt), (0, -yt, zt), 12, 'h', text='{} ±0.5, tang middles').centerline((0, 0, b[2] - 20), (0, 0, zt))
    v.line([(-105, 105 * P.TANB), (0, 0), (105, 105 * P.TANB)], THIN * 1.4, '#8a5a1a', dash=(5, 2))
    v.leader((0, -95, 95 * P.TANB), 'outside of\nthe hull', dx=-6, dy=20)
    v.dim((0, 0, b[2]), (0, yt, g['bend'][1]), 28, 'v', text='{} to the bend').dim((0, yt, g['bend'][1]), (0, yt, zt), 28, 'v')
    v.leader((0, 30, b[2] + 30 / np.tan(g['c'])), f"cant {np.degrees(g['c']):.0f}°", dx=-26, dy=-4)
    v.leader((0, -yt - 1, g['bend'][1]), f"ONE cold bend {np.degrees(g['c']):.0f}°, inside\nradius {ss['bend_r_mm']}, no weld here", dx=16, dy=-24)
    f = s.view(w, 'front', at=(300, 300), scale=1, title='Side, starboard', title_gap=8)
    f.dim((b[0] - 17, -yt, zt), (b[0] + 17, -yt, zt), 8, 'h', text='{} leg').dim((b[0] + P.BOLT_DX, -yt, z0), (b[0] + P.BOLT_DX, -yt, z1), -30, 'v').dim((b[0] + P.BOLT_DX, -yt, z1), (b[0] + 17, -yt, zt), -30, 'v', text='{}')
    f.dim((b[0] - 17, -yt, zt), (b[0] + P.BOLT_DX, -yt, zt), 17, 'h').leader((b[0] + P.BOLT_DX, z0), '2 x Ø5.3 a leg', dx=-52, dy=6)
    f.leader((b[0], b[2]), 'barrel along the shaft,\n10° nose up', dx=28, dy=-8).leader((b[0] + 12, -30), 'round edge forward', dx=22, dy=6)
    # barrel in its own axes
    L_ = ss['barrel_len_mm']; brl = P.cyl(P.BUY['barrel_od'], L_, 0, 12.7)
    r = s.view(brl, 'front', at=(430, 340), scale=1.5, title='Barrel, section', cut=('y', 0), title_gap=20)
    r.dim((0, 0, -12.7), (L_, 0, -12.7), -8, 'h').dim((L_, 0, -12.7), (L_, 0, 12.7), -14, 'v', text='Ø25.4').dim((0, 0, -6.35), (0, 0, 6.35), 10, 'v', text='Ø12.7 H7')
    from util import foil
    q = foil(ss['chord_mm'], ss['thick_mm'])
    l = s.outline([q], at=(430, 275), scale=2, title='Leg section, only below the bend', title_gap=16)
    l.dim((0, 0), (34, 0), 12, 'h').dim((10.2, -3), (10.2, 3), 40, 'v').label((4, 0), '', 2)
    kn = ST['strut_knee']
    t = s.outline([[(b[0] - 17, g['bend'][1]), (b[0] + 17, g['bend'][1]), (b[0] + 17, zt), (b[0] - 17, zt)], [(kn['x_mm'][0], 25), (kn['x_mm'][1], 25), (kn['x_mm'][1], kn['top_mm']), (kn['x_mm'][0], kn['top_mm'])], [(24, 25), (36, 25), (36, 85), (24, 85)], [(168, 25), (172, 25), (172, 95), (168, 95)]], at=(110, 150), scale=1, title='Foot in the boat, side', title_gap=18)
    for z in (z0, z1): t.center((b[0] + P.BOLT_DX, z), 5)
    t.leader((110, 60), 'knee, 12 mm birch ply, on the\ninboard face of the tang (F-05)', dx=-10, dy=34).leader((26, 83), 'strut web', dx=-4, dy=3).leader((170, 90), 'frame A', dx=-8, dy=10)
    m_ = P.mass('shaft strut')
    s.notes([f'Goes in from below, straight up. The two UPRIGHT tangs slide through upright slots 35 x {ss["slot_w_mm"]} in the bottom and in the strut web. The build checks this path: nothing touches. The strut drawn before (tangs sloped 35°) could not go in: throw it away.',
             f'Each leg is ONE bar with one cold bend. Cut {wet + bend + up + 12:.0f} long: {wet:.0f} straight from the barrel middle, {bend:.0f} in the bend, {up:.0f} up, 12 to trim. Bend first, then grind the foil shape and cope the end to the barrel. Inside radius {ss["bend_r_mm"]} is 1.5 x thickness. Never weld or heat the bend. Dye check it.',
             f'The bend lies {ss["bend_below_skin_mm"]} below the skin, so only straight tang passes the slot.', 'Foot: two M5 x 30 A4 bolts a tang, through tang and knee, washers 15 on the wood, nyloc nuts. No angles and no T-nuts any more: the strut web alone broke (factor 0.43, needs 2). With knees: 2.3 for the wood under the bolts (needs 2), 3.3 in their taped joints (needs 3), 3.7 for the strut web in its epoxy filler (F-05).',
             'Fill the 7 wide slot in the bottom round each tang SOLID with thickened epoxy, after alignment. The strength needs it. Wax the tangs first, or the strut never comes out again.', 'Press in ONE flanged bush RFI-0608-12, 3/8 in bore, 19 long, from the aft end, flange aft. File two grooves 1.5 wide along its bore for water. Leave the rest of the barrel empty. Never spin it dry.', f'The legs sit {ss["from_prop_mm"] - ss["barrel_s_mm"][0]} from the aft end of the barrel to their middle. Aft end of the barrel at {ss["barrel_s_mm"][0]} from the propeller centre.', f'Loose sleeve: acetal, 14 outside, 9.6 bore, {C["hub_sleeve"]["len_mm"]} long, on the shaft between hub and bush. End play about 1. Shaft to bush, wet: 0.05 to 0.15.',
             'TIG both legs to the barrel in a jig, on a 1/2 in bar through the bore. It needs a skilled welder: agree this with the shop. Ream the bore to 12.7 after welding. Pickle or polish the weld.',
             f'Other version, no welding: legs and barrel milled in one piece from 6061-T6 plate, same outline, same bolts. {m_ * 2.7 / 7.93:.2f} kg instead of {m_:.2f}. Its strength is not checked with this shape.'], at=(215, 196), width=175)
    s.table([['Check', 'Limit'], ['barrel axis to legs', '10° ±0.3'], ['tangs upright and parallel', '0.5 over their height'], ['tangs apart, middle to middle', f'{2 * yt} ±0.5'], ['legs even, left to right', '0.5'], ['bore', '12.700 to 12.718'], ['mass, stainless', f'{m_:.2f} kg']], at=(405, 190), widths=[75, 50], row=6, align='left')
    return save(s, 'M-02', 'strut')


def m03():
    s = sheet('M-03', 'Stern tube, seal housing, thrust block', 'tube 304, 5/8 in x 0.065; housing and block 6061 bar 1 x 3 in', '1 each', size='C', tolerance='±0.1')
    c = C['shaft']
    t = P.tube().translate((-c['tube_start_mm'], 0, 0))
    v = s.view(t, 'front', at=(130, 375), scale=1, title='Stern tube, section', cut=('y', 0))
    v.dim((0, 0, 8), (150, 0, 8), 8, 'h').dim((150, 0, -8), (150, 0, 8), -10, 'v', text='Ø15.9').dim((0, 0, -6), (0, 0, 6), 10, 'v', text='Ø12.7')
    h = P.seal_housing().translate((-(P.TUBE_END - 10), 0, 0))
    w = s.view(h, 'front', at=(300, 370), scale=2, title='Seal housing, section', cut=('y', 0), title_gap=20)
    w.dim((0, 0, 13), (22, 0, 13), 8, 'h').dim((0, 0, -8), (0, 0, 8), 12, 'v', text='Ø16.0').dim((22, 0, -10), (22, 0, 10), -10, 'v', text='Ø20 H8').dim((22, 0, -13), (22, 0, 13), -20, 'v', text='Ø26').dim((14.5, 0, -13), (22, 0, -13), -8, 'h').dim((0, 0, -13), (10, 0, -13), -8, 'h')
    b = P.thrust_block().translate((-F['block_s'], 0, 0))
    f = s.view(b, 'left', at=(100, 250), scale=2, title='Thrust block, from aft', title_gap=20)
    f.dim((0, 22, 18), (0, -22, 18), 16, 'h').dim((0, 17, 18), (0, -17, 18), 8, 'h').dim((0, -22, -18), (0, -22, 18), -16, 'v').dim((0, -22, -13), (0, -22, 13), -8, 'v').dia((0, 0, 0), 22.2, 180, 'Ø22.225 H7,\n14.3 deep', 38).leader((0, 17, 13), '4 x Ø5.3', dx=-14, dy=24)
    g = s.view(b, 'front', at=(215, 250), scale=2, title='Section', cut=('y', 0), title_gap=20)
    g.dim((0, 0, 18), (14.3, 0, 18), 8, 'h').dim((0, 0, 18), (22, 0, 18), 16, 'h').dim((22, 0, -10), (22, 0, 10), -10, 'v', text='Ø20')
    r = s.outline([P.rounded(44, 36, 2), [(10 * np.cos(q), 10 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 60)]], at=(300, 250), scale=1.5, title='Cover, 2 mm', title_gap=20)
    r.dia((0, 0), 20, 120, 'Ø20', 26)
    for x in (-17, 17):
        for y in (-13, 13): r.center((x, y), 2.7)
    s.notes(['Tube: glue it in the keel slot with thickened epoxy, on the alignment bar. Fillet inside and out. Only the housing end is inside the dry hull.', 'Cut the 6 in tube to 150. Ream both ends to 12.7 for 25.', 'Push an RFI-0608-12 bush into each end of the tube, flush. Cut the flange off the forward one. Water gets in from aft and keeps them cool.',
             'Housing: slide it over the inner end of the tube and glue. Seal lip and spring face AFT, toward the water. Pack the gap behind the seal with marine grease.', 'The space around the housing: at least 4 to the hull skin.',
             'Block: bore from the aft side in one setting. The Ø20 step carries the thrust on the outer ring. It must not touch the inner ring.', 'Bearings: two SR6-2RS, 9.525 x 22.225 x 7.14, side by side. Push fit. The cover holds the outer rings: leave 0.05 to 0.1 between cover and block, set with shim. Radial bearings carry this thrust, but check them for roughness every month.',
             'Four M5 x 45 A4 through cover, block and thrust web, washers 15 and nyloc nuts in front.', f'Two spacer sleeves, 6061, {P.TB["spacer_od_mm"]} outside, 9.6 bore, faced square: aft {P.TB["spacer_aft_mm"]} long, forward {P.COLLAR_FWD - F["block_s"] - 2 * P.BRG_W:.1f} long. They touch the inner rings only and bring both collars clear of block and web, where a hex key reaches them.', f'Collars: aft at s {P.COLLAR_AFT:.1f}, forward at s {P.COLLAR_FWD:.0f}, {P.COLLAR_FWD - P.WEB_S - 12:.0f} in front of the web. Grind a 0.5 deep flat under each set screw or it will slip. End play 0.1 to 0.2, feeler between sleeve and collar.'], at=(350, 345), width=190)
    s.table([['Check', 'Limit'], ['block bore', '22.225 to 22.246'], ['bore square to the front face', '0.05'], ['seal bore', '20.000 to 20.033'], ['pull test: 520 N (2 x full thrust) on the shaft, forward', 'web and block move under 0.3']], at=(20, 175), widths=[95, 60], row=6, align='left')
    s.notes(['Check the size of the real seal and bearings before boring.', 'Block, bearings, cover and collars together: ' + f"{C['thrust_bearing']['mass_kg']:.2f} kg."], at=(200, 175), width=140, title='Also')
    return save(s, 'M-03', 'tube-seal-thrust-block')


def m04():
    s = sheet('M-04', 'Motor plate, cooling tube, angles', '6061-T6, 6 or 6.35 mm; copper tube 1/4 in (6.35)', '1 + 1 + 2', size='C', tolerance='±0.2')
    p = P.motor_plate(0)
    v = s.view(p, 'left', at=(145, 310), scale=1.4, title='Back of the plate (aft face)', title_gap=24)
    h, r = F['plate_half'], 42
    v.dim((0, h, r), (0, -h, r), 26, 'h').dim((0, 48, r), (0, -48, r), 16, 'h').dim((0, 18, 0), (0, -18, 0), .01, 'h', text='Ø36')
    zmin = -36
    v.dim((0, -h, zmin), (0, -h, r), -30, 'v').dim((0, -h, 0), (0, -h, r), -20, 'v', text='{} shaft line').dim((0, -h, 4), (0, -h, 30), -11, 'v').dim((0, 26, zmin), (0, -26, zmin), -10, 'h')
    q = 25 * np.sqrt(.5)
    v.leader((0, -q, -q), 'motor screws: MEASURE THE MOTOR.\nShown: 4 on a 50 circle (guess)', dx=24, dy=-36).leader((0, 48, 30), '4 x M5 tapped\nthrough', dx=-24, dy=26)
    v.leader((0, 36, 0), 'groove 6.4 wide,\n3.2 deep, on R36', dx=-42, dy=-30)
    a = P.plate_angle(1).translate((-P.PLATE_S, 0, 0))
    m = s.view([P.motor_plate(0), P.cooling_tube(0), a, P.plate_angle(-1).translate((-P.PLATE_S, 0, 0))], 'iso', at=(320, 330), scale=1, hidden=False, title='Assembly, from aft', title_gap=10)
    ang = cq.Workplane('XY').box(50, 6, 45, centered=False).union(cq.Workplane('XY').box(6, 20, 45, centered=False).translate((44, 0, 0)))
    for z in (12, 33):
        ang = ang.cut(cq.Workplane('XZ', origin=(20, 20, z)).slot2D(16, 6.6).extrude(40))
    ang = ang.cut(cq.Workplane('YZ', origin=(40, 0, 0)).pushPoints([(12, 14), (12, 40)]).circle(3.2).extrude(20))
    f = s.view(ang, 'front', at=(430, 370), scale=1, title='Angle, bed side', title_gap=18, hidden=True)
    f.dim((0, 0, 45), (50, 0, 45), 8, 'h').dim((0, 0, 0), (0, 0, 45), 16, 'v').dim((0, 0, 12), (0, 0, 33), 8, 'v').leader((20, 0, 33), '2 slots\n6.6 x 16', dx=34, dy=-24)
    e = s.view(ang, 'right', at=(510, 370), scale=1, title='Plate side', title_gap=18, hidden=True)
    e.dim((50, 0, 45), (50, 20, 45), 8, 'h').dim((50, 20, 14), (50, 20, 40), -8, 'v').leader((50, 12, 14), '2 x Ø6.4', dx=8, dy=-24)
    s.notes(['Measure the motor first: bolt circle, thread, screw depth, register and shaft length. The seller gives none of these. Nothing on this sheet is final until then (design issue B15).',
             'The hole passes the 30 mm coupling with 3 all round. The motor screws must fall outside Ø43 and inside Ø60, clear of hole and groove.', 'The plate is 112 wide: 35 clear of the battery packs. File all edges round.',
             'Angles: from 50 x 50 x 6 stock, one flange cut to 20. They sit behind the plate, on the inner faces of the beds. Bed bolts: 2 x M6 x 35 a side with 18 washers, through the bed at z 49 and 70. The slots and the 1.5 clearance let you move the motor ±5 along, ±1 up and down. Shim between angle and bed for sideways.',
             'Cooling tube: anneal, bend round a 67 former to a 270° loop. Open at the bottom, both ends point aft, 20 long. Bed it in the groove with thermally conductive epoxy. Length in the plate about 170.',
             'Air first: blow through the tube at 1 bar under water. No bubbles. Then bond it.', 'Loop: scoop, plate, controller plate, outlet. 6 mm silicone hose, a clamp on each end. No joint above the batteries or the controller.', 'Flow at 5 m/s: to be measured. The controller plate is the second 6 mm plate, 110 x 65, straight groove.'], at=(20, 215), width=300)
    s.table([['Check', 'Limit'], ['plate flat', '0.1'], ['motor face to plate', 'feeler 0.05 does not go in'], ['motor screws enter the motor by', '6 to 8, never touching the winding'], ['tap test afloat, first mode', 'below 53 Hz or above 80 Hz'], ['mass, plate, angles and tube', f'{C["motor_mount"]["mass_kg"]:.2f} kg']],
            at=(345, 215), widths=[80, 80], row=6, align='left')
    s.text((345, 172), 'Shaft rate at 10 m/s is about 66 Hz. The limits are 20 % away from it.', 2.5)
    return save(s, 'M-04', 'motor-plate-and-cooling')


def m05():
    s = sheet('M-05', 'Propeller shaft', '17-4PH stainless, H900 or H1025, 3/8 in (9.525) round', 1, size='C', tolerance='±0.2', scale_note='see views')
    w = P.shaft().translate((-P.SHAFT_AFT, 0, 0))
    LEN = P.SHAFT_FWD - P.SHAFT_AFT
    v = s.view(w, 'front', at=(279, 380), scale=.6, title='Whole shaft', title_gap=20, hidden=False)
    v.dim((0, 0, 5), (LEN, 0, 5), 10, 'h')
    v.leader((12, 0, 5), 'aft end, detail A', dx=14, dy=24) if False else None
    cutA = w.intersect(cq.Workplane('XY').box(70, 40, 40).translate((30, 0, 0)))
    a = s.view(cutA, 'front', at=(130, 295), scale=2.5, title='Aft end', title_gap=30, hidden=True)
    p = P.PIN_S - P.SHAFT_AFT
    a.dim((0, 0, 5), (16, 0, 5), 10, 'h', text='3/8-24 UNF, {}').dim((0, 0, 5), (p, 0, 5), 20, 'h', text='{} ±0.1').dim((0, 0, -5), (5, 0, -5), -10, 'h')
    a.line([(1, 4.1), (16, 4.1)], THIN).line([(1, -4.1), (16, -4.1)], THIN).line([(16, 5), (16, -5)], THIN)
    a.dim((65, 0, -5), (65, 0, 5), -8, 'v', text='Ø9.525')
    a.leader((5, 0, -2), 'Ø1.8 through,\nsplit pin 1/16 in', dx=-14, dy=-22).leader((p, 0, -2), 'Ø3.1 through,\nshear pin', dx=14, dy=-24)
    cutB = w.intersect(cq.Workplane('XY').box(60, 40, 40).translate((LEN - 30, 0, 0)))
    b = s.view(cutB, 'front', at=(390, 295), scale=2.5, title='Forward end', title_gap=30, hidden=True)
    b.dim((LEN - 16, 0, 5), (LEN - 4, 0, 5), 20, 'h', text='{} flat, 0.5 deep').dim((LEN - 4, 0, 5), (LEN, 0, 5), 10, 'h')
    ca, cf = (q_ - P.SHAFT_AFT for q_ in (P.COLLAR_AFT + F['collar'][0] / 2, P.COLLAR_FWD + F['collar'][0] / 2))
    v.dim((0, 0, -5), (ca, 0, -5), -9, 'h', text='{} flat').dim((0, 0, -5), (cf, 0, -5), -17, 'h', text='{} flat')
    s.notes(['Run-out at the propeller must stay under 0.1. The strength study depends on it.', 'Rod in condition A is soft and weak: have it aged to H900 or H1025 (about 480 or 550 °C), or buy the ground rod. Age before the last straightening check.', 'Mark the length to the real coupling: the shaft ends flush with the inner face of the aft coupling hub. The length here assumes 11 of bore.',
             'The metal is hard (about 40 HRC). Cut with an abrasive wheel. Turn the thread on the lathe with a carbide insert; a hand die will not cut it.', 'Drill both cross holes with cobalt or carbide drills, short, slow, with cutting oil. Use a drill jig (printed, with a steel bush) so the hole is on the centre within 0.1.',
             'Break the edges of the cross holes with a small stone. A sharp edge starts a crack.', 'Two more flats, 8 long and 0.5 deep, under the collar screws. Mark them with the collars in place.', 'Polish out every scratch where the shaft bends: 30 each side of the strut.', 'Rinse after brackish water.'], at=(20, 215), width=250)
    s.table([['Check', 'Limit'], ['run-out on V-blocks, five places', '0.1 total'], ['diameter at the bushes and bearings', '9.500 to 9.525'], ['pin hole off centre', '0.1'], ['mass', f'{w.val().Volume() * 7.8e-6:.2f} kg']], at=(290, 215), widths=[85, 75], row=6, align='left')
    s.notes(['Brass, 3.0 mm, 19 long. Breaks at an estimated 13.8 to 15.8 Nm. The largest running torque is 6.9 Nm.', 'Before use, break three on the bench: clamp the shaft, put a torque wrench on the hub. Pass: all three between 13.8 and 15 Nm. Over 15: turn the pins to 2.9 mm. To be measured.', 'Never fit a steel pin or a screw in its place. Carry ten and a 2.5 mm punch.'], at=(290, 168), width=240, title='Shear pin')
    return save(s, 'M-05', 'shaft')


def m06():
    s = sheet('M-06', 'Propeller and tail cone', '6061-T6511 round, 5-1/4 in, 2 in long', '1 + 1 spare', size='C', tolerance='±0.1; blades ±0.15')
    p = P.propeller()
    bb = p.val().BoundingBox()
    R = max(np.hypot(*q.toTuple()[1:]) for q in p.val().tessellate(.05, .1)[0]) if True else 65
    v = s.view(p, 'left', at=(100, 340), scale=1, title='From aft', title_gap=14, hidden=False)
    q = np.linspace(0, 2 * np.pi, 100); v.line([(R * np.cos(t), R * np.sin(t)) for t in q], THIN, '#777777', dash=(8, 2, 2, 2))
    v.leader((R * np.cos(2.2), R * np.sin(2.2)), f'Ø{2 * R:.0f} over\nthe tips', dx=-12, dy=12)
    v.label((-30, 60), '', 2)
    f = s.view(p, 'front', at=(232, 340), scale=1, title='Side, forward to the right', title_gap=18, hidden=False)
    f.dim((bb.xmin, 0, -bb.zmax), (bb.xmax, 0, -bb.zmax), -8, 'h', text='{} over the blades')
    f.dim((P.HUB_AFT, 0, 12), (P.HUB_FWD, 0, 12), 60, 'h', text='hub {}')
    hub = P.cyl(PR['hub_d_mm'], PR['hub_l_mm'], P.HUB_AFT, P.SD).cut(cq.Workplane('YZ', origin=(P.HUB_FWD - F['slot_depth'], 0, 0)).slot2D(F['slot_l'], F['slot_w'], 90).extrude(9))
    h = s.view(hub, 'front', at=(355, 365), scale=2, title='Hub section, blades left out', cut=('y', 0), title_gap=22)
    a, b = P.HUB_AFT, P.HUB_FWD
    h.dim((a, 0, -12), (b, 0, -12), -9, 'h', text='32').dim((a, 0, -5), (a, 0, 5), 9, 'v', text='Ø9.525 H7').dim((a, 0, -12), (a, 0, 12), 18, 'v', text='Ø24').dim((b - 4, 0, 12), (b, 0, 12), 8, 'h', text='{} +0.1')
    e = s.view(hub, 'right', at=(480, 365), scale=2, title='Front face', title_gap=22, hidden=False)
    e.dim((b, -1.55, 10), (b, 1.55, 10), 14, 'h', text='{} +0.05 slot').dim((b, 0, -10), (b, 0, 10), -32, 'v', text='{} long')
    c = P.cone().translate((-P.HUB_AFT, 0, 0))
    n = s.view(c, 'front', at=(80, 218), scale=2, title='Tail cone, section', cut=('y', 0), title_gap=16)
    n.dim((-28, 0, -12), (0, 0, -12), -8, 'h').dim((-16, 0, 12), (0, 0, 12), 8, 'h', text='{} deep').dim((0, 0, -12), (0, 0, 12), -24, 'v', text='Ø24').leader((-6, 0, 4), '3/8-24', dx=30, dy=28)
    pc = P.SHAFT_AFT + 5 - P.HUB_AFT
    n.leader((pc, 0, 9), 'Ø1.8\nthrough', dx=-20, dy=8)
    # set-ups
    s.table([['Set-up', 'Hold', 'Machine', 'Zero'], ['0, lathe', '3-jaw, soft jaws', 'face one side, drill 9.2, ream 9.525 H7 through, in one setting', 'bore and that face'],
             ['1, front face up', 'fixture plate: stud in the bore, clamp on the rim', 'hub face, pin slot, front (suction) sides of the blades to just past the blade edges. Do not cut through at the rim', 'bore, faced side down'],
             ['2, aft face up', 'stud in the bore, 3 mm key in the pin slot, blades bedded in wax', 'aft hub face, aft (pressure) sides, then cut the waste free with light cuts', 'bore; slot for the angle; hub 32.00 thick']], at=(150, 226), widths=[30, 106, 172, 66], row=6.2, align='left', title='Milling on a 3-axis mill, two set-ups', size=2.2)
    s.notes(['Cut the STEP model (full_size/M-06-propeller.step), not this picture. No undercuts: every point can be reached from one of the two sides.', 'Tools: 8 mm end mill to rough, 6 mm ball to finish, 4 mm ball at the blade roots, 3 mm end mill for the slot. Scallop 0.02 or less.', 'Match the two sides at the blade edges within 0.1. Edge radius 0.3 to 0.5. Leave no knife edge: it cuts hands and chips.',
             'RIGHT-HANDED: seen from aft it turns clockwise to go forward, and the front edge of the top blade is on the starboard side. Throw away any propeller file made before 23 December: it was the mirror image. The build checks the hand from the shape.', 'Fill the blades between set-ups with wax or hot glue if they ring. The blades are only 1.6 thick at the tips.',
             'Sand to 320 grit. Clear anodise if the shop can. No paint on the blades.', 'Tail cone: right-hand thread, hand tight with a tommy bar in the pin hole, then a new 1/16 in stainless split pin every time.'], at=(20, 158), width=250)
    y = s.table([['Check', 'Limit'], ['bore', '9.525 to 9.540'], ['tip circle, blade to blade', '0.2'], ['blade thickness at 0.7 R, blade to blade', '0.1'], ['pitch at 0.7 R, height gauge on a 60° arc', '1 % between blades'], ['run-out of the hub on a mandrel', '0.03'],
                 ['static balance on a level mandrel', '5 g mm: 0.1 g at the 50 radius'], ['mass, 6061', f'{p.val().Volume() * 2.7e-6 * 1000:.0f} g, ']], at=(290, 175), widths=[90, 75], row=5.8, align='left')
    s.notes(['Balance: roll the propeller on a straight 3/8 in rod across two level knife edges. The heavy blade stops at the bottom. Sand the aft face of that blade near the tip. Repeat until it stops anywhere.',
             f'Order the bar 2 in long (50.8). The blades are {bb.xlen:.1f} long: face to {bb.xlen + 2:.0f} first. The rim is only 1.7 outside the tips (B3).'], at=(290, y - 8), width=245, title='Balance and stock')
    (HERE / 'full_size').mkdir(exist_ok=True)
    return save(s, 'M-06', 'propeller')


PR = P.PR


def m08():
    s = sheet('M-08', 'Rudder blade and stock', 'blade 6061-T6 bar, 3/4 in; stock 17-4PH, aged to H1025, Ø12', '1 + 1', size='C', tolerance='±0.2')
    b, k = P.rudder_blade(), P.rudder_stock()
    r, (rx, _, rz) = D['propulsion']['rudder'], Y['rudder']
    v = s.view([b], 'front', at=(100, 260), scale=1, title='Blade, starboard side', title_gap=22)
    le = rx + r['chord_mm'] * r['balance']; te = le - r['chord_mm']
    v.dim((te, 0, rz - 160), (le, 0, rz - 160), -10, 'h').dim((te, 0, rz - 160), (te, 0, rz), 12, 'v').dim((rx, 0, rz), (le + 0, 0, rz), 8, 'h', text='{}')
    v.centerline((rx, 0, rz + 8), (rx, 0, rz - 40)).dim((le, 0, rz), (le, 0, rz - 30), 10, 'v', text='{} boss').label((te + 6, rz - 100), 'aft', 2.4, dx=3)
    c = s.view([b], 'top', at=(100, 385), scale=1.5, title='From above', title_gap=8, hidden=False)
    c.leader((rx, 6, rz), 'Ø12.1 bore, 28 deep, boss Ø18', dx=20, dy=6)
    t = s.view(k, 'front', at=(235, 262), scale=1, title='Stock', title_gap=20)
    z0 = rz - 28; z1 = rz + F['stock_above']
    t.dim((rx - 6, 0, z0), (rx - 6, 0, z1), 20, 'v').dim((rx - 6, 0, rz), (rx - 6, 0, z1), 11, 'v').dim((rx + 6, 0, z1 - 14), (rx + 6, 0, z1), -9, 'v', text='{} flat').dim((rx - 6, 0, z0), (rx + 6, 0, z0), -8, 'h', text='Ø12 h9').leader((rx, 0, rz - 19), 'Ø4.3 through,\n19 below the\nblade top', dx=16, dy=14)
    m = s.outline([P.foil(r['chord_mm'], r['thick_mm'])], at=(425, 385), scale=2, title='Blade section below the boss', title_gap=14)
    m.dim((0, 0), (55, 0), 14, 'h').dim((16.5, -4), (16.5, 4), 38, 'v', text='{}')
    rows = [['from front edge', 'half thickness']] + [[f'{x:.1f}', f'{np.interp(x, P.foil(55, 8)[:24, 0], P.foil(55, 8)[:24, 1]):.2f}'] for x in (1, 2.5, 5, 10, 16.5, 25, 35, 45, 52, 55)]
    s.table(rows, at=(330, 340), widths=[36, 36], row=5.4, title='Section')
    s.notes(['Joint: 28 of stock in the boss, glued, and ONE M4 cross bolt 19 below the blade top. Do not add a second bolt higher up: its hole would take 60 % of the stock where it bends most.', 'Mill the blade from 3/4 x 3 in bar, 60 x 170.',
             f'Stock {F["stock_above"]} above the blade: the push rod then crosses the transom 0.14 m above the water at rest.', 'Tiller arm: 37.5 from the stock to the ball joint, clamped on the flat. Servo horn 25. The servo turns 45 degrees for 30 of rudder.', 'Roughen both, degrease with acetone, glue the stock with retaining compound or epoxy, then one M4 x 25 A4 screw with a nyloc nut, head filed smooth.',
             'Spacer between the lower bush and the blade: printed tube 12.3 x 18 x 24 long. It stops the rudder being pushed up.', 'STOCK CONDITION: the bar on the parts list is sold in condition A, which is too soft. Have it aged to H1025 (552 °C, 4 h, air cool) BEFORE drilling and ask for a hardness check: 35 HRC or more. 316 bends: factor 0.47.', 'Round front edge forward. Trailing edge 1.8 thick.'], at=(330, 265), width=205)
    s.table([['Check', 'Limit'], ['stock straight', '0.1 over 200'], ['blade in line with the tiller flat', '0.5°'], ['side pull at the middle of the blade', '980 N (2 x the load at 10 m/s): springs back within 0.5'], ['rudder torque at the stock', 'servo 4.4 Nm at 8.4 V times 1.5 = 6.6 Nm. Measure with a spring scale'], ['mass', f'{b.val().Volume() * 2.7e-6 + k.val().Volume() * 7.8e-6:.2f} kg']], at=(20, 118), widths=[85, 115], row=6, align='left')
    return save(s, 'M-08', 'rudder')


def m09():
    s = sheet('M-09', 'Rudder bracket and backing plate', '6061-T6 bar 2 x 4 in, 110 long; backing 6 mm 6061', '1 + 1', size='C', tolerance='±0.2')
    b = P.bracket(); rx = Y['rudder'][0]; z0, z1 = F['brk_z']
    v = s.view(b, 'front', at=(100, 325), scale=1.3, title='Side, starboard', title_gap=13)
    v.dim((rx - 13, 0, z1), (0, 0, z1), 20, 'h').dim((rx, 0, z1 - 10), (0, 0, z1), 32 - 20, 'h', text='{} to the stock').dim((0, 0, z0), (0, 0, z1), -10, 'v').dim((rx - 13, 0, 45), (rx - 13, 0, 55), 9, 'v').dim((rx - 13, 0, 55), (rx - 13, 0, 105), 9, 'v').dim((-8, 0, z0), (0, 0, z0), -8, 'h')
    f = s.view(b, 'left', at=(235, 325), scale=1.3, title='From aft', title_gap=20)
    f.dim((0, 23, z1), (0, -23, z1), 16, 'h').dim((0, 15, z1), (0, -15, z1), 8, 'h').dim((0, -23, 37), (0, -23, 123), -9, 'v').leader((0, 15, 37), '4 x Ø6.6', dx=-14, dy=-18)
    t = s.view(b, 'top', at=(100, 205), scale=1.3, title='From above', title_gap=20)
    t.dia((rx, 0, 0), 14, -60, 'Ø14 H7, both lugs', 26).dim((rx, -13, 0), (rx, 13, 0), 30, 'v', text='26')
    k = P.backing_plate()
    q = s.view(k, 'left', at=(345, 325), scale=1, title='Backing plate, inside the boat', title_gap=20)
    q.dim((0, 35, 135), (0, -35, 135), 8, 'h').dim((0, -35, 25), (0, -35, 135), -10, 'v').leader((0, 15, 123), '4 x M6 tapped', dx=-22, dy=22).dim((0, -15, 25), (0, 15, 25), -8 - 0, 'h') if False else q.dim((0, 35, 135), (0, -35, 135), 8, 'h').dim((0, -35, 25), (0, -35, 135), -10, 'v').leader((0, 15, 123), '4 x M6 tapped', dx=-22, dy=22)
    s.view(b, 'iso', at=(475, 330), scale=1.1, hidden=False, title='Bracket', title_gap=8)
    s.notes(['Mill the side profile first, web and lugs from both sides. Then turn it up on end: bore Ø14 through both lugs in one go, so the stock runs free.', 'Bolts sit outside the lugs, 30 x 86 apart, so a socket fits on the heads.',
             'Backing plate: tapped M6, 6 thick. A nut cannot be reached later.', 'ORDER, all on the bench: 1 clamp the bracket to transom and pad, drill four 6.5 holes through it as the template, take it off, open them to 9.5. 2 fill them with thickened epoxy. 3 next day, bracket as template again, drill 6.5. 4 bond the tapped plate on inside with four WAXED M6 x 30 screws pulling it up against the bracket. 5 next day screws out: all four must turn by hand.', 'Four M6 x 30 A4 screws from outside. The stack is 31 with the plate; 35 or 45 long hits the strut web. In use: 1 mm nylon washers, bedding sealant on every shank, anti-seize in the thread. Torque 6 Nm.',
             'Two flanged polymer bushes 12 x 14 x 12, cut to 11, flanges down. Stainless in bare aluminium seizes.', 'The bracket axis must be upright in the boat: transom square to the keel line within 0.5°.'], at=(190, 228), width=175)
    s.table([['Check', 'Limit'], ['stock turns in both bushes', 'freely, side play 0.2 or less'], ['bore square to the base plate', 'parallel to the transom, 0.2 over 100'], ['mass', f'{b.val().Volume() * 2.7e-6:.2f} kg'], ['backing plate mass', f'{k.val().Volume() * 2.7e-6:.2f} kg']], at=(385, 228), widths=[72, 82], row=6, align='left')
    return save(s, 'M-09', 'rudder-bracket')


def m10():
    tb = ST['trim_tab']
    s = sheet('M-10', 'Trim tabs and shims', '5052 or 316 sheet, 2 mm; shims printed ASA', '2 tabs, 2 shims', tolerance='±0.3')
    t = P.trim_tab()
    f = s.view(t, 'left', at=(110, 215), scale=1, title='From aft', title_gap=16, hidden=False)
    h = tb['span_mm'] / 2
    f.dim((0, h, 24), (0, -h, 24), 14, 'h').dim((0, 50, 24), (0, 0, 24), 6, 'h').dim((0, 0, 24), (0, -50, 24), 6, 'h').dim((0, -h, 0), (0, -h, 24), -8, 'v').leader((0, 50, 14), '3 x Ø4.5', dx=-8, dy=-20)
    e = s.view(t, 'front', at=(235, 215), scale=2, title='End, bend radius 2', title_gap=16)
    e.dim((-tb['chord_mm'], 0, 0), (0, 0, 0), -8, 'h').dim((0, 0, 0), (0, 0, 24), -8, 'v').dim((0, 0, 14), (0, 0, 24), -18, 'v')
    w = s.outline([np.array([(0, 0), (0, 24), (-.5 - 24 * np.tan(np.radians(2)), 24), (-.5, 0)])], at=(330, 215), scale=2, title='Shim, 2°: the standard one', title_gap=16)
    w.dim((0, 0), (0, 24), -10, 'v').leader((-1.2, 23), 'thick edge UP', dx=-14, dy=6).label((9, 12), 'transom', 2.2)
    s.table([['Angle', 'thin edge, bottom', 'thick edge, top']] + [[f'{a}°', '0.5', f'{.5 + 24 * np.tan(np.radians(a)):.2f}'] for a in (2,)], at=(20, 150), widths=[20, 38, 42], row=6, title='Shim, 24 high, 126 long')
    ym = tb['inner_mm']
    s.notes([f"One each side. Inner edge {ym} from the centreline, bottom face level with the outside of the hull bottom. Hold a straightedge along the bottom: the tab may be 0.5 above, never below at 0°.", 'Thick edge UP: the top of the flange then stands further aft, so the aft edge of the tab goes down. That pushes the stern up and the bow down. The other way round the tab bends up and makes porpoising worse.', 'Check with a straightedge along the bottom: at 2° the aft edge of the tab is 0.7 below its front edge.', 'ONLY the 2° shims. 1° fails in the motion study, and at 3° the bow can dig in with waves from behind. Any other angle only after a trim log on the water AND a new calculation.',
             'The 2° shims are for the boat WITH PAYLOAD. Without the payload or the same weight in its place: never faster than 6 m/s, the bow digs in.', 'Screws: three M4 x 25 A4 with a sealed washer into the transom. The outer screw lies outside the 200 wide pad: put a 40 x 25 x 6 ply block inside there before the deck goes on.', 'Print two 2° shims and two spares. Print no other angle.'], at=(135, 150), width=270)
    return save(s, 'M-10', 'trim-tabs')


def m11():
    e = C['bow_eye']
    s = sheet('M-11', 'Tow point: cross tube, strop and ring', '304 tube 5/8 x 0.065 in; 12 mm birch ply; 8 mm Dyneema; 316 ring', '1 set', tolerance='±1')
    keel, chine, sheer = CUR
    i, j = keel[:, 0] >= 1950, sheer[:, 0] >= 1950
    o, t, n = P.B.bow_frame()
    c = o + n * e['tube_up_mm']
    x, z = c
    v = s.outline([np.c_[keel[i, 0], keel[i, 2]], np.c_[sheer[j, 0], sheer[j, 2]]], at=(125, 204), scale=.7, closed=False, title='Bow, section on the centreline', title_gap=24)
    v.line([(LOA, DEPTH), (keel[-1, 0], keel[-1, 2])], THICK)
    q = lambda a, b: tuple(o + t * a + n * b)
    L_, W_, H_ = e['block_mm']
    A_ = e['block_ahead_mm']
    v.line([q(A_ - L_, 5), q(A_, 5), q(A_, H_), q(A_ - L_, H_), q(A_ - L_, 5)], THIN * 2, '#8a5a1a')
    v.dim(q(A_ - L_, H_), q(A_, H_), 14).dim(q(0, H_), q(A_, H_), 6)
    a = np.linspace(0, 2 * np.pi, 60)
    circ = lambda c_, r_, w=THIN * 2: v.line([(c_[0] + r_ * np.cos(b), c_[1] + r_ * np.sin(b)) for b in a], w)
    circ(c, e['tube_od_mm'] / 2); circ(c, e['tube_id_mm'] / 2)
    d = np.array([.8, -.6]); p = c + d * 62; ri, w = e['ring_mm']
    m = p + d * (ri / 2 - e['rope_mm'] / 2 - 1)
    for sg in (4, -4): v.line([tuple(c + np.array([.6, .8]) * sg), tuple(p + np.array([.6, .8]) * sg)], THIN * 2, '#1f7ab8')
    circ(m, ri / 2); circ(m, ri / 2 + w)
    v.dim((x, z), (LOA, DEPTH), -74, 'h', text='{}').dim((x, 0 + AT(keel, x, 2)), (x, z), 62, 'v')
    v.leader(q(A_ - 14, H_ - 6), 'block, 50 high,\nV to fit', dx=26, dy=26).leader(tuple(m + np.array([.8, -.6]) * (ri / 2 + w)), f'316 ring, {ri} inside, {w} wire', dx=8, dy=-10).leader(tuple(c + d * 40), 'strop, 8 mm', dx=26, dy=16)
    tb = P.built()['bow cross tube'].BoundingBox()
    # section across the boat at the tube
    zk, yc, zc = AT(keel, x, 2), AT(chine, x, 1), AT(chine, x, 2)
    k = s.outline([[(-AT(sheer, x, 1), 300), (-yc, zc), (0, zk), (yc, zc), (AT(sheer, x, 1), 300)]], at=(300, 204), scale=.9, closed=False, title=f'Section at x {x:.0f}', title_gap=14)
    for r_ in (e['tube_od_mm'] / 2, e['tube_id_mm'] / 2):
        for sg in (1, -1): k.line([(tb.ymin, z + sg * r_), (tb.ymax, z + sg * r_)], THIN * 1.8)
    k.dim((tb.ymin, z), (tb.ymax, z), 40, 'h', text='{} over the skin')
    s.notes(['The pull goes from ring to rope to tube to skin and block. Nothing bends a bolt. The 3/8 in U-bolt drawn before fails: factor 1.21 straight ahead and 0.87 at 30° to the side, needs 3.', f'Tube centre at x {x:.0f}, z {z:.0f}, square to the centreline. Fit it before the deck.', 'Block: 12 mm BIRCH plywood glued up with the sheets upright, running fore and aft. Not okoume (factor 2.0, needs 3) and not solid hardwood (it splits). x 2022 to 2110.', 'Glue it in the V with thickened epoxy, 15 fillet all round, then glass cloth over it onto both bottom panels. Drill 16 through skin, block and skin in one go with a long bit.',
             'Glue the tube in with thickened epoxy. Two layers of 75 tape round each end on the outside, wet on wet. File the ends flush and round the inside edge to R3: a sharp edge cuts the rope.', 'Cut the glass and paint back from the bore. The tube is open to the water and closed to the inside: no leak path.', 'Strop: 1.35 m of rope, spliced into a loop 750 round, through the tube and the ring, 290 buried at each end. A shorter loop has no room for the splice. The ring then reaches 330 ahead of the tube: hold it against the stem with a rubber band when nobody tows. It is drawn gathered up here.',
             'Pull test, once, before the first tow: 1250 N (the full 3 g snatch load) for one minute, STRAIGHT AHEAD, hull held at the rudder bracket. Setup and stop limits: build manual, step 10. The pull 30° to the side is calculated only (factor 6.2 at 3 g), not tested.', 'The rule asks for a loop of 2 in for a 0.5 in line, on the centreline.'], at=(20, 94), width=226)
    return save(s, 'M-11', 'tow-point')


def m07():
    s = sheet('M-07', 'Water scoop, outlet and hose run', '1/4 in copper tube; 6 mm silicone hose', '1 set', size='C', tolerance='±2', scale_note='1:4')
    keel, chine, sheer = CUR
    v = s.outline([[(0, 0), (1000, 0)], [(0, 300), (1000, 300)]], at=(165, 330), scale=.25, closed=False, title='Side', title_gap=28)
    v.line([(0, 0), (0, 300)], THICK).line([(170, 5), (170, 300)], THIN, '#8a5a1a', dash=(6, 2)).line([(930, 5), (930, 300)], THIN, '#8a5a1a', dash=(6, 2))
    s0, s1 = P.along(-34), P.along(P.SHAFT_FWD)
    v.line([(s0[0], s0[2]), (s1[0], s1[2])], THIN * 2, '#777777')
    v.line([(748, 14), (868, 35), (850, 112), (736, 92), (748, 14)], THIN * 1.4, '#777777'); v.label((803, 62), 'motor', 2.2)
    v.line([(716, 69), (820, 69), (820, 97), (716, 97), (716, 69)], THIN * 1.4, '#777777')
    sx, sy = Y['scoop']; oz = Y['cooling_outlet'][2]
    pth = [(sx, sy * -P.TANB - 14), (sx, 128), (600, 134), (655, 120), (700, 104), (712, 50), (722, 24)]
    pt2 = [(722, 24), (710, 50), (700, 104), (704, 68), (712, 66)]
    pt3 = [(712, 66), (704, 72), (704, 150), (420, 190), (250, 230), (208, 292), (192, 292), (186, 262), (150, 260), (40, oz), (-16, oz)]
    v.line([(315, 125), (315, 160), (212, 215), (201, 280), (225, 256), (300, Y['bilge_outlet'][2])], .8, '#3a8f5a').leader((300, Y['bilge_outlet'][2]), 'bilge outlet,\nstarboard side', dx=30, dy=12)
    v.leader((200, 292), 'high loops, Ø3 vent hole\nat the top of each', dx=8, dy=36)
    for q in (pth, pt2, pt3): v.line(q, .8, '#1f7ab8')
    zw = 115
    v.line([(-60, zw), (1000, zw - 17)], THIN, '#1f7ab8', dash=(10, 3)); v.label((550, zw - 10), 'waterline at rest', 2.2, '#1f7ab8', dy=-3)
    v.leader((sx, 5), '1 scoop', dx=6, dy=-20).leader((735, 55), '2 motor plate', dx=30, dy=-24).leader((790, 90), '3 controller plate', dx=14, dy=62).leader((-8, oz), '4 outlet', dx=6, dy=34)
    d = s.outline([[(-60, 0), (60, 0), (60, 4), (-60, 4)], [(-3, -10), (3, -16), (3, 40), (-3, 40)], [(-20, 4), (20, 4), (20, 7), (-20, 7)]], at=(400, 330), scale=1.2, title='Scoop, section along the boat', title_gap=14)
    d.dim((3, -16), (3, 0), -14, 'v').leader((3, -13), 'open face forward,\ncut at 45°', dx=26, dy=-8).leader((-10, 7), 'washer plate 40 x 40 x 3', dx=-30, dy=16).leader((0, 40), 'hose', dx=14, dy=4)
    s.notes(['Route as in the model (pep/cad). Move it to suit, but keep the heights.', f'Scoop: x {sx}, y {sy} (starboard, clear of shaft and strut), just aft of frame A. Ahead of the scoop the bottom must be smooth for 300. Cut the mouth at 45°, 5 bore, standing 10 to 16 below the skin.',
             'The hose climbs above the waterline before it reaches the motor. Aft of the motor it climbs again to a HIGH LOOP: middle of the hose at z 292, y 16, x 200, then down to the outlet at z 262, 0.14 m above the water at rest.', 'Bilge hose the same: high loop at z 280, y -34, x 200, then out through the STARBOARD side.', 'Vent: one 3 mm hole in the top of each loop, on the upper side. It lets air in, so the hose cannot siphon the lake into the boat. A few drops come out: point it at the deck.', 'Because of the loops the two hoses count as closed pipes, even heeled. The marked downflooding point stays the hatch edge.', 'If the loop is open to the hull anywhere below z 191, that opening is the new flooding point. The rule needs 76 above the water.', 'A hose that comes off floods the boat: two clamps on every end below the waterline, and a shut-off clip at the scoop in the kit.',
             'Flow test: hold a hose at the scoop. Water must come out aft within 5 s. Flow at 5 and 10 m/s: to be measured with a cup and a watch.', 'You must see the outlet jet from shore. No jet, no speed.', 'Fan 80 mm: on frame B at z 145, blowing aft over the motor.', 'Bilge pump: at the keel, x 300. Skin fitting starboard, x 300, z 264, 0.14 m above the water.', 'Drain: tip the bow up after every run. Blow it out if it can freeze.'], at=(20, 240), width=300)
    return save(s, 'M-07', 'cooling-water')


def t01():
    s = sheet('T-01', 'Trays, bearers and servo shelf', 'payload trays printed ASA or PETG; the rest 4 and 12 mm ply', 'see table', size='C', tolerance='±0.5')
    pl, b, cb = C['payload_block'], C['battery'], C['power_box']
    t, kt = P.payload_tray(), C['payload_tray']
    v = s.view(t, 'top', at=(100, 355), scale=.5, title='Payload tray, 2 off', title_gap=16, hidden=False)
    L1, W1 = pl['l_mm'] + 2 * kt['wall_mm'] + 2, pl['w_mm'] + 2 * kt['wall_mm'] + 2
    v.dim((-L1 / 2, W1 / 2, 0), (L1 / 2, W1 / 2, 0), 7, 'h').dim((-L1 / 2, -W1 / 2, 0), (-L1 / 2, W1 / 2, 0), 7, 'v').label((0, 0), 'hole 100 x 60', 2.2).leader((95, -21), '4 x Ø4.4, countersunk,\n21 from the middle line', dx=-22, dy=-28)
    c = s.view(t, 'left', at=(225, 355), scale=1, title='Section', cut=('x', 100), title_gap=20, hidden=False)
    c.dim((0, -W1 / 2, 0), (0, -W1 / 2, kt['h_mm']), -8, 'v').leader((0, 10, 1.5), f"floor {kt['base_mm']}", dx=-10, dy=-9)
    u = s.view(P.battery_tray(), 'top', at=(100, 270), scale=.5, title='Battery tray, 1 off, 24 high', title_gap=16, hidden=False)
    L2, W2 = b['l_mm'] + 10, b['w_mm'] + 10
    u.dim((-L2 / 2, W2 / 2, 0), (L2 / 2, W2 / 2, 0), 7, 'h').dim((-L2 / 2, -W2 / 2, 0), (-L2 / 2, W2 / 2, 0), 7, 'v')
    sh = P.steering()['servo shelf'][0]
    bb = sh.val().BoundingBox()
    q = s.view(sh, 'front', at=(225, 268), scale=.6, title='Servo shelf, side', title_gap=14, hidden=False)
    q.dim((bb.xmin, 0, bb.zmax), (bb.xmax, 0, bb.zmax), 8, 'h').dim((bb.xmin, 0, bb.zmin), (bb.xmin, 0, bb.zmax), 8, 'v')
    # sections, seen from aft
    z = lambda y, x=0: P.inner_z(y, x)
    prof = [[(-254.6, 230), (-210, 76.4), (0, 0), (210, 76.4), (254.6, 230)]]
    bs = ST['bearers']
    def sec(at, title, xs, boxes):
        w = s.outline(prof, at=at, scale=.24, closed=False, title=title, title_gap=12)
        for x, y0, y1, top in bs:
            if x in xs:
                k = [y0] + ([0] if y0 < 0 < y1 else []) + [y1]
                for _, ys_, zs_, *_, xs_ in ST['straps']['loops']:
                    if x in xs_ and y0 < ys_ < y1: w.line([(-ys_ - 14, zs_ - 2), (-ys_ + 14, zs_ - 2), (-ys_ + 14, zs_ + 2), (-ys_ - 14, zs_ + 2), (-ys_ - 14, zs_ - 2)], THIN * 1.2, RED)
                w.line([(-y, z(y, x)) for y in k] + [(-y1, top), (-y0, top), (-y0, z(y0, x))], THIN * 1.8, '#8a5a1a')
        for (y, zc), (bw, bh), nm in boxes:
            w.line([(-y - bw / 2, zc - bh / 2), (-y + bw / 2, zc - bh / 2), (-y + bw / 2, zc + bh / 2), (-y - bw / 2, zc + bh / 2), (-y - bw / 2, zc - bh / 2)], THIN * 1.6)
            w.label((-y, zc), nm, 1.7, dy=-1)
    sec((358, 360), 'At the payload', [570], [(p[1:], (pl['w_mm'], pl['h_mm']), '15 lb') for p in Y['payload']])
    sec((484, 360), 'At the motor', [755, 735], [(p[1:], (b['w_mm'], b['h_mm']), 'pack') for p in Y['battery']] + [(Y['esc'][1:], (C['esc']['w_mm'], C['esc']['h_mm']), 'controller')])
    sec((420, 265), 'At the power case', [990], [(Y['power_box'][1:], (cb['w_mm'], cb['h_mm']), 'power case')])
    nm = lambda x, y: 'payload' if x < 600 else 'power case' if x > 900 else 'battery tray' if y < 0 else 'controller plate'
    rows, seen = [['Under', 'middle at x', 'from y to y', 'top at z']], []
    for x, y0, y1, top in bs: rows.append([nm(x, y0) + (', port' if x < 600 and y0 > 0 else ', stbd' if x < 600 else ''), f'{x}', f'{y0} to {y1}', f'{top:g}'])
    s.table(rows, at=(20, 222), widths=[48, 28, 36, 24], row=5.2, align=['left', 'center', 'center', 'center'], title='Bearers, 12 mm ply, lower edge cut to the V')
    N = lambda m: f'{3 * 9.81 * m:.0f} N'
    lp = ST['straps']['loops']
    s.table([['Strap', 'slot middle y', 'z', 'cut length', 'load, 3 g']] + [[n, f'{y:+d}', f'{zs}', f'{2 * (x1 - x0 + top - zs) + 200:.0f}', N({'pay': pl['mass_kg'], 'pac': 2 * b['mass_kg'], 'cas': cb['mass_kg'] / 2}[n[:3]])] for n, y, zs, x0, x1, top, _ in lp], at=(20, 150), widths=[36, 34, 18, 30, 26], row=5.4, align='left', title='Straps and their slots, 28 wide x 4 high, in both bearers of each pair')
    s.table([['Inserts, M4', 'x', 'y'], ['payload trays, 8', '410 and 570', 'port 27, 69; stbd -51, -93'], ['battery tray, 4', '755 and 860', '-143 and -98'], ['controller plate, 4', '735 and 800', '104 and 144']], at=(20, 106), widths=[44, 38, 56], row=5.4, align='left', title='Tapped inserts in the tops of the bearers')
    s.notes(['Cut the strap slots in the bearers BEFORE gluing them in: drill 4 at both ends, saw between, round the edges R1, coat with epoxy. Fillets at the payload bearers: radius 5 under the slots, so they stay open.', 'ONE STRAP SPEC EVERYWHERE: 25 mm webbing with a cam buckle, rated break 900 N or more, five loops. No hooks: cut them off. No hook-and-loop tape. Each runs fore and aft through the slots of both bearers and over the item. Buckle on top; at the packs keep it away from the leads and tape over the metal. Melt the ends.',
             'Glue the bearers in before the side foam and the deck, fillet both sides. The four PAYLOAD bearers also get glass tape 75 wide on both faces. Cut the tape away round the strap slots: the starboard slots start only 5.6 above the skin. Over the top edge above each payload strap slot: THREE layers of 6 oz glass, 60 long, 5 down both faces (1.1 without, 2.4 with, at a 9 g wave shock). Between the payload bearers, x 410 to 570: keel fillet 30 wide, made after the hull tube is in. The other bearers need no tape. SERVO SHELF: 12 mm ply with one web under it, glued to the transom pad. HOLD POINT: glass tape 75 wide, half on the wood, half on the transom, on both faces of the shelf and both faces of its web. Fillets alone have a factor of 1.0 when the servo pushes on a stuck rudder; with tape 3.9.', 'Inserts: brass, M4, 6 outside, 6 to 10 long. Drill 6.5 in the middle of the 12 thickness, fill with thickened epoxy, push the insert in flush on a waxed screw.',
             'Trays: four M4 x 12 A4 countersunk each, no thread locker. NOT glued: the payload trays must come off to reach the shaft seal at x 580. Controller plate: screw it down first, then put the controller on it.', 'PAYLOAD FURTHER FORWARD, only to correct the balance (manual step 23): up to 45. Same tray, but its four holes sit further aft in it by the shift and the window 30 further aft. Same inserts, slots and straps.', 'The blocks must come out dockside in under 30 s: one buckle a block, then lift by the handle (T-02).',
             'The two packs lie flat, one on the other, with a 2 mm foam spacer. No metal within 25. Both lift straight out through the hatch.',
             f"Print with 4 walls, 40 % infill, 0.2 layers, flat on the bed. The payload tray is {L1:.0f} long: check the printer bed, or print it in two halves with a 20 lap. {P.mass('payload tray 1'):.2f} kg each in the weight list.",
             'Flip test, before the electronics: turn the empty hull over with dummy weights strapped in, shake it, hold it for a minute. Nothing moves more than 5.'], at=(190, 215), width=345)
    return save(s, 'T-01', 'trays-and-bearers')


def t02():
    s = sheet('T-02', 'Payload block', 'A36 hot-rolled flat bar 1-1/2 x 4 in, 9 in long', 2, size='B', tolerance='±1')
    pl = C['payload_block']; l, w, h = pl['l_mm'], pl['w_mm'], pl['h_mm']
    bk = cq.Workplane('XY').box(l, w, h).edges('|Z').chamfer(1).cut(cq.Workplane('XY', origin=(0, 0, h / 2 - 16)).pushPoints([(0, 38), (0, -38)]).circle(2.5).extrude(20))
    v = s.view(bk, 'top', at=(130, 205), scale=.7, title='From above', title_gap=16, hidden=False)
    v.dim((-l / 2, w / 2, 0), (l / 2, w / 2, 0), 10, 'h').dim((-l / 2, -w / 2, 0), (-l / 2, w / 2, 0), 10, 'v').dim((0, -38, 0), (0, 38, 0), -92, 'v').leader((0, 38, 0), '2 x M6, 16 deep', dx=20, dy=22)
    sw = ST['straps']['width_mm'] / 2
    for sg in (1, -1): v.line([(-l / 2 - 8, sg * sw), (l / 2 + 8, sg * sw)], THIN, RED, dash=(4, 2))
    v.label((-72, 0), 'strap, on the middle line', 2.2, RED)
    v.line([(-12, -46), (12, -46), (12, 46), (-12, 46), (-12, -46)], THIN * 1.4, '#1f7ab8'); v.leader((12, -30), 'handle, 25 webbing,\nlies flat under the strap', dx=34, dy=-24)
    v.label((72, 32), '15.3 LB  6.95 KG', 2.6); v.label((72, 22), 'stamped, 6 high', 2)
    e = s.view(bk, 'right', at=(330, 205), scale=.7, title='End', title_gap=16, hidden=False)
    e.dim((0, -w / 2, -h / 2), (0, -w / 2, h / 2), 12, 'v').line([(-38, h / 2), (-30, h / 2 + 34), (30, h / 2 + 34), (38, h / 2)], .8, '#1f7ab8').label((0, h / 2 + 38), 'handle pulled up', 2.2, dy=3)
    s.notes([f'Two blocks. By volume {pl['mass_kg']:.2f} kg = {pl['mass_kg'] * 2.20462:.1f} lb each. The rule asks for 15 lb (6.80 kg) or more each: 0.15 kg in hand.', 'Saw 9 in, take the burrs off with a 1 mm bevel, no more: the holes and bevels cost about 0.02 kg.',
             'Weigh each block on a checked scale. Stamp the weight you READ on the top, in lb and kg. Under 6.85 kg: make a new one.', 'Prime and paint, bright colour. Leave the stamp readable.', 'Handle: 200 of 25 mm webbing, folded ends with a washer and an M6 x 16 A4 screw each. Hold it and shake: it must carry 200 N.',
             'In the boat: long side fore and aft, middle at x 475, y +48 (port) and -72 (starboard), in its printed tray. The 12 offset is on purpose: the weight leans against the propeller torque (T-01). The two blocks lie side by side, 18 apart, one strap each.', 'The model lifts each block straight up through the hatch: nothing in the way once the strap is open.'], at=(20, 128), width=235)
    s.table([['Check', 'Limit'], ['length, width, height', '229, 102, 38 ±1'], ['weight, each', '6.85 to 7.05 kg'], ['drops into the tray', 'by its own weight'], ['out of the boat, both', 'under 30 s']], at=(275, 125), widths=[60, 60], row=6, align='left')
    return save(s, 'T-02', 'payload-block')


def m12():
    s = sheet('M-12', 'GNSS and compass mast', '6061-T6 tube 5/8 x 0.058 in; base and head printed ASA', '1 set', size='B', tolerance='±0.5')
    d = 15.9
    ring = lambda ro, ri, z0, z1: [[(-ro, z0), (-ri, z0), (-ri, z1), (-ro, z1)], [(ri, z0), (ro, z0), (ro, z1), (ri, z1)]]
    parts_ = ring(d / 2, d / 2 - 1.47, 4, 216) + [[(-26, 0), (-8.1, 0), (-8.1, 30), (-13, 30), (-14, 6), (-26, 6)], [(26, 0), (8.1, 0), (8.1, 30), (13, 30), (14, 6), (26, 6)]] + ring(60, 7, -4, 0) + ring(60, 7, -8, -4.2)
    parts_ += [[(-34, 212), (-12, 212), (-12, 200), (-8.1, 200), (-8.1, 216), (8.1, 216), (8.1, 200), (12, 200), (12, 212), (34, 212), (34, 218), (-34, 218)], [(-34, 218.4), (34, 218.4), (34, 226), (28, 232), (-28, 232), (-34, 226)]]
    v = s.outline(parts_, at=(105, 165), scale=.75, title='Section on the centreline', title_gap=26)
    v.dim((-34, 0), (-34, 232), 16, 'v').dim((-34, 232), (34, 232), 8, 'h').dim((26, 0), (26, 30), -12, 'v').dim((-26, 0), (26, 0), -14, 'h')
    v.leader((8, 120), 'tube 212 long', dx=22, dy=8).leader((30, 224), 'lid, two M3', dx=16, dy=-4).leader((40, -6), 'foredeck doubler', dx=10, dy=-14).leader((0, 60), 'cable inside', dx=30, dy=4)
    a = np.linspace(0, 2 * np.pi, 60); c = lambda r_, x=0, y=0: [(x + r_ * np.cos(q), y + r_ * np.sin(q)) for q in a]
    k = s.outline([c(26), c(8.1), *[c(2.2, 20 * np.cos(q), 20 * np.sin(q)) for q in np.radians([45, 135, 225, 315])]], at=(225, 215), scale=1, title='Base, and holes in the deck', title_gap=14)
    k.dia((0, 0), 40, 20, '4 x Ø4.4 on Ø40', 22).leader((0, -7), 'Ø14 in the deck\nfor the cable', dx=26, dy=-22)
    s.notes([f'Middle at x {Y["mast"][0]}, y 0 on the foredeck. The deck is doubled there. Holes in the deck: 3 oversize, filled, drilled again.', 'Glue the tube into base and head with thickened epoxy. Four M4 x 25 A4 through deck and doubler, washers and nyloc nuts, reached through the 4 in inspection plate.',
             'Bed the base on neutral-cure silicone. Pull the cable through a PG7 gland or a silicone plug in the deck hole. The bow must stay closed.', 'Arrow on the module points FORWARD, within 2°. Level within 2°. Screw pattern of the module: measure it, then drill the head.', 'Keep steel screws, magnets and the 50 V wires 300 away. Calibrate the compass with everything on board.',
             f'The whole mast is planned at {C["mast"]["mass_kg"]:.2f} kg with module and cable.', 'Side push of 30 N at the top: moves under 3 and comes back.'], at=(190, 150), width=215)
    s.table([['Part', 'From'], ['tube 5/8 in, 212 long', 'rm_tube_16mm, or pm_mast_tube'], ['module', 'gps_hglrc_m100_5883'], ['cable', '4-core, 24 AWG, shielded'], ['gland PG7', 'gland_nylon_kit']], at=(318, 235), widths=[42, 60], row=6, align='left')
    return save(s, 'M-12', 'gnss-mast')


SHEETS = {'GA-01': ga, 'H-01': h01, 'H-02': h02, 'H-03': h03, 'H-04': h04, 'H-05': h05, 'F-01': f01, 'F-02': f02, 'F-03': f03, 'F-04': f04, 'F-05': f05, 'M-01': m01, 'M-02': m02, 'M-03': m03, 'M-04': m04, 'M-05': m05,
          'M-06': m06, 'M-07': m07, 'M-08': m08, 'M-09': m09, 'M-10': m10, 'M-11': m11, 'M-12': m12, 'T-01': t01, 'T-02': t02, 'FULL': None}


def full_size():
    pn, holes = h02_data()
    layers = {'CUT': [], 'ENGRAVE': [], 'DRILL': []}
    y = 0
    for n, p in pn.items():
        s, v = full('H-01', f'{n} panel', [p['loop']])
        th = np.linspace(0, 2 * np.pi, 13)
        for e in holes[n][:1 if n == 'side' else 2]:
            for q in e: v.line(q + np.c_[np.cos(th), np.sin(th)], .2)
        for x in range(0, 2300, 100):
            for e in (p['a'], p['b']):
                z = P.edge_y(e, x)
                if z is not None: v.line([(x, z - 4), (x, z + 4)], .15)
        for f in ST['frames']:
            q = P.station_line(p, f['x'] * 1000); v.line(q, .25, '#8a5a1a'); v.label(q[12], f['name'], 5, '#8a5a1a', dx=4, ha='left')
        s.save(HERE / f'full_size/H-01-{n}', png=False)
        o = np.array([0, y]); y += 300
        layers['CUT'].append(('poly', p['loop'] + o, True)); layers['DRILL'] += [('circle', tuple(q + o), 1.0) for e in holes[n][:1 if n == 'side' else 2] for q in e]
        layers['ENGRAVE'] += [('poly', P.station_line(p, f['x'] * 1000) + o, False) for f in ST['frames']] + [('text', (600, y - 200), f'{n} panel, cut one more mirrored', 16)]
    dxf_polylines(HERE / 'dxf/H-02-panels.dxf', layers)
    for num, f in zip(('F-01', 'F-02', 'F-03'), ST['frames']):
        o, h = P.frame_outline(f)
        full(num, f['name'], [o, *h])[0].save(HERE / f"full_size/{num}-{f['name'].replace(' ', '-')}", png=False)
    for n, w in (('M-02-strut', P.strut()), ('M-03-thrust-block', P.thrust_block()), ('M-04-motor-plate', P.motor_plate(0)), ('M-06-propeller', P.propeller()), ('M-06-tail-cone', P.cone()), ('M-08-rudder-blade', P.rudder_blade()), ('M-09-rudder-bracket', P.bracket())):
        cq.exporters.export(w, str(HERE / f'full_size/{n}.step'))


SHEETS['FULL'] = full_size


def run(k):
    import warnings
    warnings.simplefilter('ignore')
    SHEETS[k]()
    return k


def index():
    t = []
    for f in sorted(HERE.glob('*-*.pdf')):
        num = '-'.join(f.stem.split('-')[:2])
        t.append(f"| {num} | [{f.stem.split('-', 2)[2].replace('-', ' ')}]({f.name}) | [preview]({f.stem}.png) |")
    order = {k: i for i, k in enumerate(SHEETS)}
    t.sort(key=lambda r: order.get(r.split('|')[1].strip(), 99))
    (HERE / 'index.md').write_text('# Monongahela: drawings\n\nMade by `python -W ignore pep/drawings/make.py`. Print at 100 %: B sheets on 11 x 17 in, C sheets on 17 x 22 in.\n'
                                   'The sheets show the model in `pep/cad/build.py`. Sizes come from `pep/design.yaml`.\n'
                                   '**Do not cut yet:** the motor plate (M-04, measure the motor first) and the shaft length (M-05, measure the coupling first). The strength study cleared the other parts on 23 December. See [design issues](../docs/design-issues.md).\n\n'
                                   '| No | Drawing | |\n|---|---|---|\n' + '\n'.join(t) + '\n\n`full_size/`: 1:1 plots with a check line, and STEP files for the mill. `dxf/`: cut files in mm.\n')


if __name__ == '__main__':
    ks = sys.argv[1:] or list(SHEETS)
    (HERE / 'full_size').mkdir(exist_ok=True); (HERE / 'dxf').mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        fs = {k: ex.submit(run, k) for k in ks}
        for k, f in fs.items():
            try: print('ok', f.result())
            except Exception as e:
                import traceback
                print('FAILED', k, ''.join(traceback.format_exception(e.__cause__ or e))[-900:])
    index()
