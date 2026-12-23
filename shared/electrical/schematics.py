"""Schematics of the kill board and both boats. Values, gauges, colours and lengths are read from the netlists; the script stops if a
wire or part of the netlist is missing from the drawings."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

INK, GREY = '#191919', '#666666'
ISOL = '#fdeccc'                                                     # parts that carry both supplies
COL = {'red': '#ec4647', 'yellow': '#f2a600', 'black': '#191919', 'orange': '#f47230', 'pink': '#ee7fac', 'white': '#8c8c8c', 'blue': '#257de0'}
plt.rcParams.update({'svg.fonttype': 'none', 'font.family': 'DejaVu Sans'})


class Sheet:
    """Boxes with named pins, joined by the wires of a netlist."""

    def __init__(self, d, ax, title, w, h):
        self.d, self.ax, self.pin, self.drawn, self.boxes = d, ax, {}, set(), set()
        self.w = {x['id']: x for x in d['wires']}
        ax.set(xlim=(0, w), ylim=(-.6, h), aspect='equal')
        ax.axis('off')
        ax.text(0, h, title, fontsize=12.5, color=INK, va='top', weight='bold')

    def box(self, ref, x, y, w, h, left='', right='', top='', bottom='', text=None, tint='#f3f6fb'):
        """x, y = lower left. Pins are given per side, in order (top to bottom, left to right)."""
        self.boxes.add(ref)
        self.ax.add_patch(Rectangle((x, y), w, h, fc=tint, ec=INK, lw=1, zorder=3))
        label = text or self.d['parts'][ref]['desc']
        room = max(8, int(w * 8.6))
        lines, cur = [], ''
        for word in f'{ref}: {label}'.split():
            if len(cur) + len(word) > room and cur:
                lines, cur = lines + [cur], word
            else:
                cur = f'{cur} {word}'.strip()
        self.ax.text(x + w / 2, y + h / 2, '\n'.join(lines + [cur]), ha='center', va='center', fontsize=7.3, color=INK, zorder=5, linespacing=1.15)
        for side, names in (('l', left), ('r', right), ('t', top), ('b', bottom)):
            names = names.split()                                  # '_' leaves a gap
            for i, n in enumerate(names):
                if n == '_':
                    continue
                f = (i + .5) / len(names)
                p = {'l': (x, y + h * (1 - f)), 'r': (x + w, y + h * (1 - f)), 't': (x + w * f, y + h), 'b': (x + w * f, y)}[side]
                self.pin[f'{ref}.{n}'] = (p, side)
                dx, dy, ha, va = {'l': (.07, 0, 'left', 'center'), 'r': (-.07, 0, 'right', 'center'), 't': (0, -.07, 'center', 'top'), 'b': (0, .07, 'center', 'bottom')}[side]
                self.ax.text(p[0] + dx, p[1] + dy, n, fontsize=5.8, color=GREY, ha=ha, va=va, zorder=5)
                self.ax.plot(*p, 'o', ms=2.6, c=INK, zorder=6)

    def wire(self, ids, *via, at=None, note=''):
        """ids: 'P1' or several ids drawn as one line ('L1 L2 L3'). via: ('x', v) or ('y', v) moves between the end pins."""
        ids = ids.split()
        if len(ids) > 1:                                           # parallel conductors of one cable: one label in the middle
            for i in ids[1:]:
                a, b = (self.pin[self.w[i][e]][0] for e in ('from', 'to'))
                self.ax.plot([a[0], b[0]], [a[1], b[1]], c=COL[self.w[i]['colour']], lw=2, zorder=2)
        w = self.w[ids[0]]
        a, b = self.pin[w['from']][0], self.pin[w['to']][0]
        pts, cur = [a], a
        for ax_, v in via:
            cur = (v, cur[1]) if ax_ == 'x' else (cur[0], v)
            pts.append(cur)
        last_vertical = self.pin[w['to']][1] in 'tb'
        if cur[0] != b[0] and cur[1] != b[1]:
            pts.append((b[0], cur[1]) if last_vertical else (cur[0], b[1]))
        pts.append(b)
        c = COL[w['colour']]
        lw = {4: 3.4, 8: 3, 12: 2.4, 14: 2, 16: 1.7}.get(w['awg'], 1.2)
        self.ax.plot(*zip(*pts), c=c, lw=lw, solid_joinstyle='round', zorder=2)
        segs = sorted(((abs(p[0] - q[0]) + abs(p[1] - q[1]), i) for i, (p, q) in enumerate(zip(pts, pts[1:]))), reverse=True)
        k = segs[0][1] if at is None else at
        p, q = pts[k], pts[k + 1]
        name = ids[0] if len(ids) == 1 else f'{ids[0]} to {ids[-1]}'
        lab = f"{name}  {w['awg']} AWG" + (f"  {w['length_m']:g} m" if w['length_m'] > .3 else '') + (f'  {note}' if note else '')
        vert = p[0] == q[0]
        self.ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, lab, fontsize=5.8, color=INK, ha='center', va='center', rotation=90 if vert else 0, zorder=4,
                     bbox=dict(fc='white', ec='none', pad=.6))
        self.drawn |= set(ids)

    def note(self, x, y, s, **k):
        self.ax.text(x, y, s, fontsize=7.5, color=GREY, va='top', **k)


def finish(fig, sheets, d, path):
    drawn, boxes = set().union(*(s.drawn for s in sheets)), set().union(*(s.boxes for s in sheets))
    miss = {w['id'] for w in d['wires']} - drawn, set(d['parts']) - boxes
    if any(miss):
        raise SystemExit(f'{path.name}: not drawn: wires {sorted(miss[0])}, parts {sorted(miss[1])}')
    for ext in ('svg', 'pdf'):
        fig.savefig(path.with_suffix('.' + ext))
    fig.savefig(path.with_suffix('.png'), dpi=120)
    plt.close(fig)


def legend(ax, d, y=0.0):
    x = .2
    for c, txt in d['colours'].items():
        ax.plot([x, x + .55], [y, y], c=COL[c], lw=3, solid_capstyle='butt')
        ax.text(x + .65, y, f'{c}: {txt}', fontsize=6.6, color=INK, va='center')
        x += 1.1 + .105 * len(f'{c}: {txt}')


def kill_board(path):
    """Component-level circuit, one block per function. Nets with the same name are joined."""
    import schemdraw
    import schemdraw.elements as elm
    import yaml
    from pathlib import Path
    parts = yaml.safe_load((Path(__file__).parent / 'kill_board.yaml').read_text())['parts']
    seen = set()

    def lab(ref):
        seen.add(ref)
        return f"{ref}\n{parts[ref]['value'].split(' (')[0].replace('hold resistor', 'hold R').replace(' film, 5 %', '').replace('1N4742A ', '')}"
    schemdraw.config(fontsize=8.5, lw=1.2, unit=2.2)
    dr = schemdraw.Drawing(show=False)
    dr.config(fontsize=8.5, lw=1.2, unit=2.2)
    R, D, Z, C = elm.Resistor, elm.Diode, elm.Zener, elm.Capacitor

    def net(at, name, side='left'):
        dr.add(elm.Dot(open=True).at(at).label(name, loc=side, color='#257de0', fontsize=8.5))

    def gnd(at): dr.add(elm.Ground().at(at))

    def head(x, y, t, sub=''):
        dr.add(elm.Label().at((x, y)).label(t, fontsize=11, halign='left', color='#191919'))
        if sub:
            dr.add(elm.Label().at((x, y - .5)).label(sub, fontsize=8, halign='left', color='#666666'))
    # 1 supply
    head(0, 13.2, '1  Supply')
    net((0, 11), 'J1.1  12 V in')
    dr.add(elm.Line().at((0, 11)).to((1, 11)))
    dr.add(Z().at((1, 8.8)).to((1, 11)).label(lab('D2'), loc='bottom', ofst=.1)); gnd((1, 8.8))
    dr.add(elm.Schottky().at((1, 11)).to((3.6, 11)).label(lab('D1')))
    dr.add(elm.Line().at((3.6, 11)).to((8, 11))); net((4.2, 11), 'VP', 'top')
    dr.add(elm.Capacitor2().at((3.9, 11)).to((3.9, 8.8)).label(lab('C1'), loc='bottom')); gnd((3.9, 8.8))
    dr.add(elm.Ic(pins=[elm.IcPin('IN', side='left', slot='1/1', lblsize=8), elm.IcPin('OUT', side='right', slot='1/1', lblsize=8), elm.IcPin('GND', side='bottom', slot='1/1', lblsize=8)], size=(1.9, 1.2))
           .theta(0).anchor('IN').at((8, 11)).label('U1 buck\nmodule', loc='top'))
    seen.add('U1')
    gnd((9.45, 9.9)); dr.add(elm.Line().at((10.9, 11)).to((12.4, 11))); net((12.4, 11), '5V', 'right')
    dr.add(C().at((11.6, 11)).to((11.6, 8.8)).label(lab('C10'), loc='bottom')); gnd((11.6, 8.8))
    # 2 stop loop
    head(16, 13.2, '2  Stop loop: one series path from 12 V to ground', 'button, coil, two transistors. Any one of them open = contactor open')
    net((16, 11), 'VP')
    dr.add(elm.Line().at((16, 11)).to((16.8, 11)))
    dr.add(elm.Button(nc=True).at((16.8, 11)).to((18.6, 11)).label('red button NC1\n(J2.1, J2.2)', ofst=.25)); seen.add('J2')
    dr.add(elm.Line().at((18.6, 11)).to((20, 11))); net((19.3, 11), 'COILP', 'bottom')
    dr.add(R().at((20, 11)).to((22.4, 11)).label(lab('R5')))
    dr.add(elm.Line().at((22.4, 11)).to((25.6, 11)))
    dr.add(elm.Inductor2(loops=3).at((23.2, 11)).to((23.2, 8.2)).label('contactor\ncoil (J3)', loc='top', ofst=.1)); seen.add('J3')
    dr.add(Z().at((25.6, 11)).to((25.6, 9.6)).label(lab('Z1'), loc='bottom'))
    dr.add(D().at((25.6, 8.2)).to((25.6, 9.6)).label(lab('D3'), loc='top'))
    dr.add(elm.Line().at((25.6, 8.2)).to((23.2, 8.2)))
    dr.add(elm.NFet().anchor('drain').at((23.2, 8.2)).theta(0).label(lab('Q2'), loc='left'))
    q2 = dr.elements[-1]
    dr.add(elm.Line().at(q2.source).to((23.2, 5.6)))
    dr.add(elm.NFet().anchor('drain').at((23.2, 5.6)).theta(0).label(lab('Q1'), loc='left'))
    q1 = dr.elements[-1]
    gnd(q1.source)
    for q, g in ((q2, 'GA'), (q1, 'GB')):
        dr.add(elm.Line().at(q.gate).to((q.gate[0] - 1.0 if q.gate[0] < 23 else q.gate[0] + 1.0, q.gate[1])))
        net((q.gate[0] - 1.0 if q.gate[0] < 23 else q.gate[0] + 1.0, q.gate[1]), g, 'left' if q.gate[0] < 23 else 'right')

    # 3 pumps
    def pump(x, y, title, sub, rb, qd, rc, io, sq, pumps):
        head(x, y + 4.6, title, sub)
        net((x, y), io)
        dr.add(R().at((x, y)).to((x + 2.2, y)).label(lab(rb)))
        dr.add(elm.BjtNpn(circle=False).theta(0).anchor('base').at((x + 2.2, y)).label(lab(qd), loc='right', ofst=.1))
        q = dr.elements[-1]
        gnd(q.emitter)
        top = (q.collector[0], y + 1.6)
        dr.add(elm.Line().at(q.collector).to(top))
        dr.add(R().at((top[0], y + 3.6)).to(top).label(lab(rc), loc='top')); net((top[0], y + 3.6), 'VP', 'right')
        dr.add(elm.Line().at(top).to((x + 5.2, y + 1.6))); net((top[0], y + 1.6), sq, 'left')
        for k, (c, d1, d2, cg, rg, zg, sw, g) in enumerate(pumps):
            yy = y + 1.6 - 3.7 * k
            if k:
                dr.add(elm.Line().at((x + 5.2, y + 1.6)).to((x + 5.2, yy)))
            dr.add(C().at((x + 5.2, yy)).to((x + 7, yy)).label(lab(c)))
            dr.add(D().at((x + 7, yy - 2)).to((x + 7, yy)).label(lab(d1), loc='bottom')); gnd((x + 7, yy - 2))
            dr.add(D().at((x + 7, yy)).to((x + 9.2, yy)).label(lab(d2)))
            xx = x + 9.6
            dr.add(elm.Line().at((x + 9.2, yy)).to((xx, yy)))
            for el, ref in ((C, cg), (R, rg), (Z, zg), (elm.Button, sw)):
                if ref:
                    if el is Z:
                        dr.add(Z().at((xx, yy - 2)).to((xx, yy)).label(lab(ref), loc='bottom'))
                    else:
                        dr.add(el().at((xx, yy)).to((xx, yy - 2)).label(lab(ref), loc='bottom'))
                    gnd((xx, yy - 2))
                    dr.add(elm.Line().at((xx, yy)).to((xx + 2.1, yy)))
                    xx += 2.1
            net((xx, yy), g, 'right')
    pump(0, 1.2, '3  Square wave to gate voltage, one copy per transistor', 'gate voltage exists only while the program keeps toggling the pin (GPIO 47, 2 kHz)',
         'R8', 'Q3', 'R9', 'COIL_IO', 'SQ', [('C2', 'D4', 'D5', 'C3', 'R6', 'Z2', 'SW1', 'GA'), ('C4', 'D6', 'D7', 'C5', 'R7', 'Z3', 'SW2', 'GB')])
    pump(21, -1.6, '4  Precharge relay, fed after the red button', 'GPIO 48', 'R10', 'Q5', 'R11', 'PRE_IO', 'SQ2', [('C6', 'D8', 'D9', 'C7', 'R12', None, None, 'GP')])
    dr.add(elm.NFet().theta(0).anchor('drain').at((37.6, 1.4)).label(lab('Q4'), loc='left'))
    q4 = dr.elements[-1]
    dr.add(elm.Line().at(q4.gate).to((39.2, q4.gate[1]))); net((39.2, q4.gate[1]), 'GP', 'right'); gnd(q4.source)
    dr.add(elm.Inductor2(loops=2).at((37.6, 4)).to((37.6, 1.4)).label(lab('K2') + '\ncoil', loc='bottom')); net((37.6, 4), 'COILP', 'top')
    dr.add(elm.Line().at((37.6, 4)).to((36, 4)))
    dr.add(D().at((36, 1.4)).to((36, 4)).label(lab('D10'), loc='top')); dr.add(elm.Line().at((36, 1.4)).to((37.6, 1.4)))
    dr.add(elm.Switch().at((41, 3)).to((43, 3)).label('K2 contact\nJ4.1, J4.2, 50 V')); seen.add('J4')
    # 5 sensing
    head(0, -7.2, '5  Sensing')
    def divider(x, top, r1, r2, c, node):
        net((x, -8.6), top, 'top')
        dr.add(R().at((x, -8.6)).to((x, -10.6)).label(lab(r1), loc='bottom'))
        dr.add(R().at((x, -10.6)).to((x, -12.6)).label(lab(r2), loc='bottom')); gnd((x, -12.6))
        dr.add(elm.Line().at((x, -10.6)).to((x + 2.1, -10.6)))
        dr.add(C().at((x + 1.8, -10.6)).to((x + 1.8, -12.6)).label(lab(c), loc='bottom')); gnd((x + 1.8, -12.6))
        net((x + 2.1, -10.6), node, 'top')
    divider(.6, 'COILP', 'R1', 'R2', 'C8', 'ES  GPIO 4')
    divider(5.2, 'J10.1  bus sense', 'R3', 'R4', 'C9', 'BS  GPIO 5'); seen.add('J10')
    net((9.4, -8.6), 'J8.1  autopilot', 'top'); dr.add(R().at((9.4, -8.6)).to((9.4, -10.6)).label(lab('R16'), loc='bottom')); net((9.4, -10.6), 'AP_IO  GPIO 7', 'bottom'); seen.add('J8')
    net((12.4, -8.6), 'RST_IO  GPIO 6', 'top'); dr.add(elm.Button().at((12.4, -8.6)).to((12.4, -10.6)).label('arm / reset\n(J9)', loc='bottom')); gnd((12.4, -10.6)); seen.add('J9')
    # 6 throttle gate
    head(17, -7.2, '6  Throttle gate: second, independent way to stop', 'signals reach the speed controllers only if the receiver allows it AND button contact NC2 is closed')
    net((17, -10.8), 'OK_IO  GPIO 41', 'top')
    dr.add(R().at((17, -10.8)).to((19.2, -10.8)).label(lab('R15')))
    dr.add(elm.Button(nc=True).at((19.2, -10.8)).to((21.2, -10.8)).label('red button NC2\n(J2.3, J2.4)', loc='bottom', ofst=.2))
    dr.add(R().at((21.2, -10.8)).to((23.4, -10.8)).label(lab('R13')))
    dr.add(R().at((23.4, -10.8)).to((23.4, -13)).label(lab('R18'), loc='top')); gnd((23.4, -13))
    dr.add(elm.BjtNpn(circle=False).theta(0).anchor('base').at((24.4, -10.8)).label(lab('Q6'), loc='right', ofst=.1)); q6 = dr.elements[-1]
    dr.add(elm.Line().at((23.4, -10.8)).to((24.4, -10.8))); gnd(q6.emitter)
    dr.add(R().at((q6.collector[0], -8.6)).to(q6.collector).label(lab('R14'), loc='bottom')); net((q6.collector[0], -8.6), '5V', 'right')
    dr.add(elm.Line().at(q6.collector).to((26.4, q6.collector[1]))); net((26.4, q6.collector[1]), 'OEN, low = pass', 'right')
    dr.add(R().at((17, -13)).to((19.2, -13)).label(lab('R17'), loc='bottom')); dr.add(elm.Line().at((17, -10.8)).to((17, -13))); net((19.2, -13), 'J11.1  power-on signal', 'right'); seen.add('J11')
    dr.add(elm.Ic(pins=[elm.IcPin('A1..A4', side='left', slot='2/2', anchorname='sig_in', lblsize=8), elm.IcPin('OE1, OE2', side='left', slot='1/2', anchorname='enable', lblsize=8), elm.IcPin('Y1..Y4', side='right', slot='2/2', anchorname='sig_out', lblsize=8)], size=(3.2, 2)).theta(0).at((35, -12)).label('U3 74HCT541, 5 V', loc='top')); seen.add('U3')
    u3 = dr.elements[-1]
    a, e, y = u3.absanchors['sig_in'], u3.absanchors['enable'], u3.absanchors['sig_out']
    dr.add(elm.Line().at(a).to((32.6, a[1]))); net((32.6, a[1]), 'J5.1 to 4', 'left'); net((e[0], e[1]), 'OEN', 'left')
    dr.add(R().at((33.4, a[1])).to((33.4, a[1] - 2.8)).label('RN1\n4 x 10k', loc='top')); gnd((33.4, a[1] - 2.8))
    dr.add(elm.Line().at(y).to((40.4, y[1]))); net((40.4, y[1]), 'J6.1 to 4', 'right')
    dr.add(R().at((39, y[1])).to((39, y[1] - 2.2)).label('RN2\n4 x 10k', loc='bottom')); gnd((39, y[1] - 2.2))
    seen.update(('RN1', 'RN2', 'J5', 'J6', 'J1'))
    # 7 lamps and processor
    dr.add(elm.Label().at((30.5, 13.2)).label('7  Processor and lamps', fontsize=11, halign='left', color='#191919'))
    dr.add(elm.Label().at((30.5, 11.9)).label(
        'U2 Heltec WiFi LoRa 32 V3, pins as in firmware/estop/include/board.h:\n47 COIL_IO   48 PRE_IO   4 ES   5 BS   6 RST_IO   7 AP_IO   41 OK_IO\n'
        'U4 ULN2803A switches the lamp returns: 38 red, 39 amber, 40 green, 42 buzzer\nJ7: 1 = VP, 2 = red, 3 = amber, 4 = green, 5 = buzzer', fontsize=8.5, halign='left', valign='top', color='#191919'))
    seen.update(('U2', 'U4', 'J7'))
    miss = set(parts) - seen
    if miss:
        raise SystemExit(f'kill board schematic lacks {sorted(miss)}')
    for ext in ('svg', 'pdf'):
        dr.save(str(path.with_suffix('.' + ext)))
    dr.save(str(path.with_suffix('.png')), dpi=95)


def pep(d, path):
    fig, axes = plt.subplots(3, 1, figsize=(17, 27.4), layout='constrained', height_ratios=[10.9, 8.5, 8.0])
    # ---- everything on the 50 V side
    s = a = Sheet(d, axes[0], 'PEP boat, sheet 1: the 50 V side, battery to motor. Everything yellow is dead when the contactor is open', 22.8, 14)
    s.box('B1', .5, 10.4, 2.2, 1.2, top='+', bottom='-')
    s.box('B2', .5, 5.4, 2.2, 1.2, top='+', bottom='-')
    s.box('F1', .7, 7.9, 1.8, 1.1, top='2', bottom='1')
    s.box('S1', 4.6, 11.8, 2, 1.1, left='1', right='2', text='main disconnect on deck, 275 A rotary, 60 V')
    s.box('K1', 9.2, 11.7, 2.2, 1.3, left='A1', right='A2', tint=ISOL)
    s.box('ESC', 17.2, 10.8, 2.2, 2.066, left='+ -', right='U V W')
    s.box('M1', 21.2, 10.8, 1.4, 2.066, left='U V W')
    s.box('SH1', 4.6, 4.3, 2, .9, left='B', right='L', bottom='sB sL')
    s.box('F2', 7.8, 9.4, 1.7, .9, top='1', bottom='2')
    s.box('RD1', 7.9, 6.2, 1.5, 1.1, top='1', bottom='2', text='3.3 kohm 2 W')
    s.box('KB', 10.3, 8.8, 1.5, 1.0, left='PC1', right='PC2', text='relay K2 on the kill board', tint=ISOL)
    s.box('RPC', 12.9, 8.8, 1.1, 1.0, left='1', top='2', text=d['parts']['RPC']['desc'].removeprefix('precharge resistor '))
    s.box('RBL', 14.1, 8.4, 1.2, 1.0, top='1', bottom='2', text='1.5 kohm 5 W')
    s.box('TV1', 15.5, 8.4, 1.2, 1.0, top='K', bottom='A', text='5KP58A')
    s.box('RS1', 18.0, 8.4, 1.2, 1.0, top='1', bottom='2', text='4.7 kohm 1 W')
    s.box('RS2', 3.3, 6.4, 1.0, .7, left='2', right='1', text='10 kohm')
    s.box('INA', .6, .5, 2.2, 2.7, top='VBUS', right='IN+ IN- SDA SCL VCC G')
    s.box('IS1', 6.9, .5, 2.4, 1.8, left='SDA2 SCL2 V2 G2', text='I2C isolator, pack side', tint=ISOL)
    s.box('ISO', 12.0, .5, 3.4, 2.0, top='HP BUSP', left='V5 GP', text='isolator board, pack side: supply, bus level, battery present', tint=ISOL)
    s.wire('P1'); s.wire('P2')
    s.wire('P3', ('y', 12.35)); s.wire('P4')
    s.wire('P5')
    s.wire('P6', ('y', 4.75)); s.wire('P7', ('x', 17.0), at=0)
    s.wire('P8 P9 P10')
    s.wire('H1', ('x', 8.65), at=1)
    s.wire('C1', ('y', 9.1), ('x', 10.0), at=1)
    s.wire('C2')
    for k, y, x in (('C3', 11.4, 12.0), ('C4', 11.1, 12.3), ('C6', 10.8, 12.6), ('C8', 10.5, 12.9)):
        s.wire(k, ('y', y), ('x', x), at=1)
    s.wire('C5', ('y', 4.75), at=0); s.wire('C7', ('y', 4.75), at=0)
    s.wire('C10'); s.wire('C11', ('y', 3.6), at=1); s.wire('C9', ('y', 3.2), at=0); s.wire('C12', ('x', 10.6), at=1)
    s.wire('N17', ('x', 7.4), ('y', 6.75), at=2); s.wire('N18', ('x', 3.05), ('y', 3.8), at=1)
    s.wire('N15', at=0); s.wire('N14', at=0)
    s.wire('N21'); s.wire('N22')
    s.wire('N23', ('x', 10.1), ('y', .15), ('x', 6.4), at=2); s.wire('N25', ('x', 9.7), ('y', -.25), ('x', 6.0), at=2)
    s.wire('N24', ('x', 5.2), at=0); s.wire('N26', ('x', 4.6), at=0)
    s.note(3.2, 10.1, 'F1 sits between the packs, on the lower\npack: a short anywhere after it blows it.\n\nOpen order: STOP, then the rotary switch.\nThe switch is an isolator, not a load break.')
    s.note(19.5, 7.6, 'VESC settings: battery regen 0 A,\nbrake current 0 A, PPM timeout 250 ms,\ntimeout brake current 0 A, 80 A battery limit.')
    s.note(16.4, 2.6, 'Shaded parts carry both supplies, with insulation between:\ncontactor, precharge relay, isolator board, I2C isolator.\nNo wire joins the 50 V side and the 12 V side.')
    # ---- kill chain
    s = b = Sheet(d, axes[1], 'PEP boat, sheet 2: kill chain, operator panel, throttle (12 V side, left of the shaded parts)', 24.4, 11.6)
    s.box('KB', 8.2, 3.2, 3.6, 7.0, left='BTN_A BTN_B EN_A EN_B RST RST_G LV+ RED AMB GRN BUZ', right='COIL+ COIL- BUS OUT1 SG_OUT OK OK_G IN1 SG_IN AP AP_G',
          bottom='V12 GND', text='kill board (own schematic). Radio receiver, two series transistors, precharge relay, throttle gate')
    s.box('SB1', 1.2, 7.6545, 2.2, 2.5455, right='1a 1b 2a 2b')
    s.box('SB2', 1.2, 6.3, 2.2, 1.0, right='1 2')
    s.box('LT', 1.2, 3.2, 2.2, 2.4, right='V R A G B')
    s.box('ISO', 15.2, 3.2, 3.2, 5.7273, left='BUS THR THR_G _ _ _ _ APO G12', right='E5V EPPM EPG _ _ _ _ API SRV', top='LV', tint=ISOL,
          text='isolator board (own schematic). Throttle pulses, bus level, permission only while main battery and servo supply are there')
    s.box('K1', 21.5, 9.5, 2.4, 1.1, left='X1 X2', right='A2', tint=ISOL)
    s.box('ESC', 21.5, 7.0182, 2.4, 1.9091, left='5V PPM PG')
    s.box('FC', 15.2, .3, 3.2, 1.9, left='S10 S3 SG', right='S9')
    s.box('U2', 21.5, 3.1, 2.4, .85, left='OUT+')
    s.box('F3', 6.3, 2.0, 1.2, .6, right='2', text='3 A')
    s.box('NB', 10.2, 1.2, 1.4, .7, top='1', text='12 V minus')
    for w in 'S1a S1b S2a S2b'.split():
        s.wire(w)
    s.wire('S5', ('x', 4.6), at=2); s.wire('S6', ('x', 5.0), at=2)
    for i, w in enumerate('L1 L2 L3 L4 L5'.split()):
        s.wire(w, ('x', 5.4 + .3 * i), at=2)
    s.wire('S3', ('x', 20.6), at=0); s.wire('S4', ('x', 20.9), at=0)
    s.wire('C13'); s.wire('C14', ('x', 7.9), ('y', 10.8), at=2)
    s.wire('G3'); s.wire('G4'); s.wire('G12'); s.wire('G13'); s.wire('G14')
    s.wire('G9', ('x', 13.7), at=2); s.wire('G8', ('x', 12.1), at=1)
    s.wire('G1', ('x', 13.3), at=2); s.wire('G2', ('x', 12.9), at=1); s.wire('G5', ('x', 19.6), at=1); s.wire('G6', ('x', 12.5), at=1)
    s.wire('G15'); s.wire('G16'); s.wire('G11')
    s.wire('H8', ('x', 9.1), at=0); s.wire('H9')
    s.note(20.0, 2.5, 'S9: 1500/1550 us = permission, 1950/2000 us =\npermission and AUTO (green lamp). The width must\nkeep alternating. Bad navigation data: 1000 us.')
    # ---- supplies and data
    s = c = Sheet(d, axes[2], 'PEP boat, sheet 3: the 12 V side. Own battery and switch: stays alive after a kill and with the main disconnect off', 25, 11.4)
    s.box('B3', .2, 8.2, 1.8, 1.1, right='+', bottom='-')
    s.box('F7', 3.2, 8.4, 1.1, .7, left='1', right='2', text='15 A')
    s.box('S2', 5.8, 8.3, 1.3, .9, left='1', right='2', text='12 V switch on deck')
    for f, y, t in (('F3', 9.4, '3 A'), ('F4', 8.4, '3 A'), ('F5', 7.4, '7.5 A'), ('F6', 6.4, '5 A')):
        s.box(f, 9.0, y, 1.1, .7, left='1', right='2', text=t)
    s.box('NB', .6, 4.4, 1.5, .8, right='1', text='12 V minus')
    s.box('BP', 11.0, 4.525, 1.5, 1.1, left='+ -')
    s.box('U2', 10.6, 1.0, 1.7, 1.4, left='IN+ IN-', right='OUT+ OUT-')
    s.box('SV', 14.4, .8, 1.6, 1.8, left='S + -')
    s.box('FC', 13.4, 4.8, 2.6, 5.4, left='VBAT GND S1', right='3V3 SDA SCL G5 5V TX3 RX3 TX6 RX6')
    s.box('IS2', 17.9, 7.8, 1.9, 2.4, left='V1 SDA1 SCL1 G1', right='V2 SDA2 SCL2 G2', text='line buffer')
    s.box('IS1', 17.9, .6, 1.9, 2.4, left='V1 SDA1 SCL1 G1', text='I2C isolator', tint=ISOL)
    s.box('GPS', 22.6, 6.0, 2.2, 3.6, left='SDA SCL 5V G TX RX')
    s.box('RX', 22.6, 3.0, 2.2, 2.4, left='5V G RX TX')
    s.wire('H2'); s.wire('H3'); s.wire('H4', ('x', 8.5), at=0)
    for w in ('H5', 'H6', 'H7'):
        s.wire(w, ('x', 8.75), at=1)
    s.wire('H18', ('y', 6.2), ('x', 2.6), at=0)
    s.wire('H10', ('x', 12.2), at=0); s.wire('H11', ('x', 2.9), ('y', 10.6), ('x', 12.8), at=2)
    s.wire('H12', ('x', 10.35), at=1); s.wire('H13', ('x', 2.9), at=2)
    s.wire('H14', ('x', 10.65), at=1); s.wire('H15')
    s.wire('H16', ('x', 14.1), at=0); s.wire('H17', ('x', 14.1), at=0)
    s.wire('G7', ('x', 13.0), at=1)
    s.wire('N27'); s.wire('N5'); s.wire('N6'); s.wire('N28')
    s.wire('N29', ('x', 17.7), ('y', 10.5), ('x', 20.1), at=2); s.wire('N30', ('x', 17.7), ('y', 7.65), ('x', 20.1), at=2)
    s.wire('N13', ('x', 17.45), at=1); s.wire('N11', ('x', 17.2), at=1); s.wire('N12', ('x', 16.95), at=1); s.wire('N20', ('x', 16.2), at=1)
    s.wire('N31'); s.wire('N32')
    s.wire('N1', ('x', 21.7), at=0); s.wire('N2', ('x', 16.7), ('y', 7.2), ('x', 22.1), at=2)
    s.wire('N4', ('x', 21.4), at=0); s.wire('N3', ('x', 21.1), at=0)
    s.wire('N7', ('x', 20.7), at=1); s.wire('N8', ('x', 16.45), at=2); s.wire('N10', ('x', 20.4), at=0); s.wire('N9', ('x', 20.1), at=0)
    legend(axes[2], d, -.35)
    finish(fig, (a, b, c), d, path)


def isolator(path):
    """Component-level circuit of the PEP isolator board. Values from isolator.yaml."""
    import schemdraw
    import schemdraw.elements as elm
    import yaml
    from pathlib import Path
    parts = yaml.safe_load((Path(__file__).parents[2] / 'pep/electrical/isolator.yaml').read_text())['parts']
    seen = set()
    schemdraw.config(fontsize=8.5, lw=1.2, unit=2.2)
    dr = schemdraw.Drawing(show=False)
    dr.config(fontsize=8.5, lw=1.2, unit=2.2)

    def lab(r):
        seen.add(r)
        return f"{r}\n{parts[r]['value'].replace('1N', '1N')}"

    def net(at, name, side):
        dr.add(elm.Dot(open=True).at(at).label(name, loc=side, color='#257de0', fontsize=8.5))

    def two(el, a, b, ref, loc='top'):
        dr.add(el().at(a).to(b).label(lab(ref), loc=loc))

    def opto(ref, x, y):
        """LED at x, transistor at x + 2. Returns anode, cathode, collector, emitter."""
        seen.add(ref)
        dr.add(elm.LED().at((x, y + 1)).to((x, y - 1)))
        q = dr.add(elm.BjtNpn(circle=False).theta(0).anchor('center').at((x + 1.9, y)))
        dr.add(elm.Label().at((x + 1.0, y + 1.35)).label(f'{ref}  EL817C', fontsize=8.5, color='#191919'))
        for p, yy in ((q.collector, y + 1), (q.emitter, y - 1)):
            dr.add(elm.Line().at(p).to((p[0], yy)))
        return (x, y + 1), (x, y - 1), (q.collector[0], y + 1), (q.emitter[0], y - 1)

    def head(x, y, t, sub):
        dr.add(elm.Label().at((x, y)).label(t, fontsize=11, halign='left', color='#191919'))
        dr.add(elm.Label().at((x, y - .5)).label(sub, fontsize=8, halign='left', color='#666666'))
    L = lambda a, b: dr.add(elm.Line().at(a).to(b))
    # 1 throttle
    head(0, 8.6, '1  Throttle: 12 V side to motor controller', 'no light, no pulses, no thrust')
    a, k, c, e = opto('OC1', 3.4, 6)
    two(elm.Resistor, (0.6, 7), a, 'R1'); net((0.6, 7), 'THR', 'left')
    L(k, (0.6, 5)); net((0.6, 5), 'THR_G', 'left')
    L(c, (8.6, 7)); net((8.6, 7), 'E5V, from the controller', 'right')
    L(e, (8.6, 5)); net((8.6, 5), 'EPPM', 'right')
    two(elm.Resistor, (7.4, 5), (7.4, 3), 'R2', 'bottom'); L((7.4, 3), (8.6, 3)); net((8.6, 3), 'EPG', 'right')
    # 2, 3 bus level
    head(0, .6, '2, 3  Switched bus to kill board, two levels', 'one transistor: live, over about 10 V. Both: precharged, over about 31 V')
    net((-.6, -1), 'BUSP', 'left'); L((-.6, -1), (.4, -1))
    a, k, c, e = opto('OC2', 5.6, -2)
    two(elm.Zener, (3.6, -1), (.4, -1), 'Z2'); L((3.6, -1), a)
    a3, k3, c3, e3 = opto('OC3', 5.6, -5.4)
    L((.4, -1), (.4, -4.4)); two(elm.Zener, (2.6, -4.4), (.4, -4.4), 'Z3'); two(elm.Resistor, (2.6, -4.4), a3, 'R3')
    L(k, (4.6, -3)); L((4.6, -3), (4.6, -6.4)); L(k3, (-.6, -6.4)); net((-.6, -6.4), 'GP', 'left')
    L(c, (11.6, -1)); net((11.6, -1), 'LV, 12 V from the kill board', 'right')
    L(c3, (9.0, -4.4)); L((9.0, -4.4), (9.0, -1))
    two(elm.Resistor, e, (11.2, -3), 'R4'); two(elm.Resistor, e3, (11.2, -6.4), 'R5'); L((11.2, -6.4), (11.2, -3)); L((11.2, -3), (11.6, -3)); net((11.6, -3), 'BUS', 'right')
    # 4, 5 permission
    head(18, 8.6, '4, 5  Permission: only with main battery and servo supply', "the autopilot's pulses pass both transistors")
    a, k, c, e = opto('OC4', 23.6, 6)
    L((18.6, 7), a); net((18.6, 7), 'HP, main battery through 3.3 kohm', 'top')
    L(k, (18.6, 5)); net((18.6, 5), 'V5, battery monitor supply', 'top')
    two(elm.Zener, (20.2, 3), (20.2, 5), 'Z4', 'bottom'); two(elm.Capacitor, (22.4, 5), (22.4, 3), 'C1', 'bottom')
    L((22.4, 3), (18.6, 3)); net((18.6, 3), 'GP', 'left')
    L(c, (28.6, 7)); net((28.6, 7), 'API, autopilot S9', 'right')
    a5, k5, c5, e5 = opto('OC5', 23.6, 0)
    L(e, (26.8, 5)); L((26.8, 5), (26.8, 1)); L((26.8, 1), c5)
    two(elm.Resistor, (18.6, 1), (20.8, 1), 'R6'); net((18.6, 1), 'SRV, 8.4 V', 'left')
    two(elm.Zener, a5, (20.8, 1), 'Z5', 'bottom')
    L(k5, (18.6, -1)); net((18.6, -1), 'G12', 'left')
    L(e5, (28.6, -1)); net((28.6, -1), 'APO, to the kill board', 'right')
    two(elm.Resistor, (27.4, -1), (27.4, -3), 'R7', 'bottom'); L((27.4, -3), (18.6, -3)); net((18.6, -3), 'G12', 'left')
    miss = set(parts) - seen
    if miss:
        raise SystemExit(f'isolator schematic lacks {sorted(miss)}')
    for ext in ('svg', 'pdf'):
        dr.save(str(path.with_suffix('.' + ext)))
    dr.save(str(path.with_suffix('.png')), dpi=95)


def roboboat(d, path):
    fig, axes = plt.subplots(3, 1, figsize=(17, 26.4), layout='constrained', height_ratios=[10.6, 10.4, 10.4])
    s = a = Sheet(d, axes[0], 'RoboBoat, sheet 1: propulsion power. Everything yellow is dead when the contactor is open', 22, 10.6)
    s.box('B1', .4, 7.6, 1.9, 1.2, right='+ -')
    s.box('B2', .4, 5.4, 1.9, 1.2, right='+ -')
    s.box('F1', 3.4, 8.0, 1.3, 1.0, left='1', right='2')
    s.box('F2', 3.4, 5.8, 1.3, 1.0, left='1', right='2')
    s.box('SH1', 3.4, 2.5, 1.2, .9, left='B', right='L')
    s.box('NB', 5.4, 2.5, 1.2, .9, left='S', right='T', text='negative bus')
    s.box('DS', 7.9, 3.9, 1.0, .75, top='S', right='T', text='M6 stud')
    s.box('K1', 6.2, 5.7, 1.9, 1.2, left='A1', right='A2')
    for i, (f, e, t, q) in enumerate((('FB1', 'E1', 'T1', 'forward port'), ('FB2', 'E2', 'T2', 'forward starboard'), ('FB3', 'E3', 'T3', 'aft port'), ('FB4', 'E4', 'T4', 'aft starboard'))):
        y = 8.6 - 1.75 * i
        s.box(f, 10.0, y, 1.3, .8, left='1', right='2', text='20 A')
        s.box(e, 15.2, y - .5, 2.2, 1.2, left='+ -', right='U V W', text=f'45 A controller, {q}')
        s.box(t, 19.6, y - .5, 1.9, 1.2, left='U V W', text=f'U5 thruster, {q}')
        s.wire(f'M{i + 1}U M{i + 1}V M{i + 1}W')
        s.wire(f'T{i + 1}a')
        s.wire(f'T{i + 1}b', ('x', 12.0 + .35 * i), at=2)
    s.box('FB5', 10.0, 1.9, 1.3, .8, left='1', right='2', text='10 A')
    s.box('FB6', 6.4, 8.6, 1.4, .8, left='1', text='15 A, computers: sheet 3')
    s.box('FK', 6.4, 7.4, 1.4, .8, left='1', right='2', text='5 A, kill board')
    s.box('RPC', 7.95, 1.2, 1.1, .8, top='2', left='1', text=d['parts']['RPC']['desc'].removeprefix('precharge resistor '))
    s.box('KB', 4.9, 1.0, 1.7, 1.1, top='PC1', right='PC2', text='relay K2 on the kill board')
    s.box('RBL', 11.9, .3, 1.1, .9, left='1', right='2', text='470 ohm')
    s.box('TV1', 13.6, .3, 1.1, .9, right='K', left='A', text='5KP18A')
    s.wire('P14'); s.wire('P15', ('x', 8.4), at=1)
    s.wire('P1'); s.wire('P2')
    s.wire('P3', ('x', 5.0), at=1); s.wire('P4')
    s.wire('P5', ('x', 2.7), at=1); s.wire('P6', ('x', 3.0), at=1)
    s.wire('P7', ('x', 8.6), at=1); s.wire('P8', ('x', 9.7), at=1); s.wire('P9', ('x', 9.0), at=1); s.wire('P10', ('x', 9.7), at=1); s.wire('P11', ('x', 9.7), at=1)
    s.wire('P12', ('x', 5.7), at=1); s.wire('P13', ('x', 5.95), at=1)
    s.wire('C1', ('x', 8.25), ('y', 5.2), at=2); s.wire('C2', ('x', 7.8), at=0); s.wire('C3', ('y', 3.6), ('x', 9.1), at=0)
    s.wire('C4', ('x', 11.6), ('y', 1.75), ('x', 9.25), at=1); s.wire('C5', ('x', 13.2), ('y', 2.95), at=1)
    s.wire('C6', ('x', 15.0), ('y', .1), ('x', 9.45), at=2); s.wire('C7', ('x', 13.45), ('y', 2.95), at=1)
    s.note(15.4, 2.3, 'The main contactor closes only after K2 has filled the\ncontroller capacitors (1 s, above 10 V).\n\nTo isolate the boat, pull both pack plugs.')
    # ---- kill chain
    s = b = Sheet(d, axes[1], 'RoboBoat, sheet 2: kill chain, light tower, throttle gate, water delivery', 22, 10.4)
    s.box('KB', 8.0, 1.3, 3.6, 8.2, left='BTN_A BTN_B EN_A EN_B RST RST_G LV+ RED AMB GRN BUZ', right='COIL+ COIL- BUS OUT4 OUT1 OUT3 OUT2 SG_OUT OK_G OK IN1 IN2 IN3 IN4 SG_IN AP AP_G',
          bottom='V12 GND', text='kill board (own schematic). Radio receiver, two series transistors, precharge relay, throttle gate')
    s.box('SB1', 1.0, 6.5182, 2.2, 2.9818, right='1a 1b 2a 2b')
    s.box('SB2', 1.0, 5.2, 2.2, 1.0, right='1 2')
    s.box('LT', 1.0, 1.6, 2.2, 2.9, right='V R A G B')
    s.box('K1', 16.2, 9.0, 2.0, .9, left='X1 X2')
    s.box('DS', 19.0, 9.35, 1.3, .6, bottom='T', text='M6 stud')
    s.box('RS1', 19.0, 8.33, 1.3, .7, top='1', left='2', text='10 kohm')
    for i, e in enumerate(('E1', 'E2', 'E3', 'E4')):
        s.box(e, 16.2, 7.75 - .85 * i, 2.0, .7, left='S SG', text='controller')
    s.box('FC', 16.2, .7, 2.0, 3.6, left='S1 S2 S3 S4 SG S8', right='S7 S5 S6', text='autopilot')
    s.box('PI', 16.2, 4.4, 2.0, .7, left='GK GS', text='computer')
    s.box('FK', 6.6, .2, .9, .6, right='2', text='5 A')
    s.box('NB', 12.2, .2, 1.4, .6, left='T', text='negative bus')
    for w in 'S1a S1b S2a S2b'.split():
        s.wire(w)
    s.wire('S5', ('x', 4.4), at=2); s.wire('S6', ('x', 4.8), at=2)
    for i, w in enumerate('L1 L2 L3 L4 L5'.split()):
        s.wire(w, ('x', 5.2 + .3 * i), at=2)
    s.wire('S3', ('x', 15.7), at=0); s.wire('S4', ('x', 15.45), at=0)
    s.wire('C8'); s.wire('C9', ('x', 15.2), at=0)
    for i, x in ((1, 14.9), (2, 14.6), (3, 14.3), (4, 14.0)):
        s.wire(f'G{i}b', ('x', x), at=2); s.wire(f'G{i}c', ('x', x - .95), at=2)
    s.wire('G17', ('x', 11.9), at=1); s.wire('G16', ('x', 12.2), at=2); s.wire('G22', ('x', 12.05), at=2)
    for g, x in (('G2', 12.5), ('G4', 12.8), ('G3', 13.1), ('G1', 13.4), ('G9', 13.7), ('G14', 14.0), ('G15', 14.5)):
        s.wire(g, ('x', x), at=2 if g == 'G15' else 0)
    s.wire('K1a', ('x', 8.9), at=0); s.wire('K1b', ('x', 10.7), at=0)
    s.box('FB5', 18.9, 7.0, .9, .6, right='2', text='10 A')
    s.box('PSW', 20.2, 5.2, 1.6, 1.4, top='IN+ IN-', bottom='OUT+ OUT-', left='S SG', text='pump switch')
    s.note(18.5, 4.35, 'Pump and nozzle\nsupply: sheet 3')
    s.wire('G18', ('x', 18.6), at=1); s.wire('A1', at=0)
    # ---- supplies and data
    s = c = Sheet(d, axes[2], 'RoboBoat, sheet 3: actuators (yellow, die with the kill), computers and data (stay alive)', 22, 10.4)
    s.box('NB', .3, 7.6, 1.3, .7, right='T', text='negative bus')
    s.box('SH1', .3, 6.4, 1.3, .9, right='sL sB')
    s.box('PSW', 3.6, 8.2, 1.7, 1.5, left='SG IN+ IN-', right='OUT+ OUT-')
    s.box('PMP', 7.0, 8.7, 1.6, 1.0, left='+ -')
    s.box('U3', 3.6, 6.4, 1.7, 1.2, left='IN+ IN-', right='OUT+ OUT-')
    s.box('SV1', 7.0, 6.9, 1.6, 1.4, left='S + -')
    s.box('SV2', 7.0, 5.0, 1.6, 1.4, left='S + -', text='OPTION, not fitted: ball gate')
    s.box('FB6', .3, 3.9, 1.3, .7, right='2', text='15 A')
    s.box('D1', 3.6, 3.2, 1.7, 1.4, left='A N', right='K')
    s.pin['D1.N2'] = ((5.3, 3.4), 'r')
    s.box('U1', 7.0, 3.3, 1.7, 1.1, left='IN+ IN-', right='OUT+ OUT-')
    s.box('U2', 7.0, 1.7, 1.7, 1.1, left='IN+ IN-', right='OUT+ OUT-')
    s.box('PI', 11.0, .7, 2.0, 3.7, left='5V G ETH', right='USBC USBA TXD RXD')
    s.box('RTR', 7.0, .2, 1.7, 1.1, right='5V G ETH')
    s.box('FC', 11.0, 5.0, 2.0, 5.0, left='SG S5 S6 VBAT GND 3V3', right='5V G5 TX3 RX3 SDA SCL TX6 RX6 TX1 RX1')
    s.box('GPS', 18.6, 7.8, 2.0, 2.1, left='5V G RX TX SDA SCL')
    s.box('RX', 18.6, 5.7, 2.0, 1.7, left='5V G RX TX')
    s.box('CAM', 18.6, 4.5, 2.0, .7, left='USB')
    s.box('AUD', 15.8, 2.2, 2.0, 1.2, left='USB', right='H1 H2')
    s.box('HY1', 19.8, 3.1, 1.6, .6, left='C')
    s.box('HY2', 19.8, 2.0, 1.6, .6, left='C')
    s.box('INA', 15.8, .3, 2.0, 1.5, left='SDA SCL VCC', right='VBUS IN+ IN- G')
    s.box('RS2', 19.0, 1.35, .9, .5, left='2', right='1', text='10 kohm')
    s.box('K1', 20.9, 1.25, 1.1, .7, left='A1', text='contactor')
    s.wire('A2', ('x', 3.2), at=1); s.wire('A4', ('x', 2.9), at=1); s.wire('A3', ('x', 2.2), at=1)
    s.wire('A5'); s.wire('A6')
    s.wire('A7', ('x', 5.8), at=1); s.wire('A8', ('x', 6.1), at=1)
    s.wire('A9', ('x', 6.4), at=1); s.wire('A10', ('x', 6.65), at=1)
    s.wire('H1'); s.wire('H2', ('x', 2.2), at=1)
    s.wire('H3'); s.wire('H5', ('x', 5.9), at=1)
    keep = s.pin['D1.N']
    s.pin['D1.N'] = s.pin['D1.N2']
    s.wire('H4', ('x', 6.3), at=1); s.wire('H6', ('x', 6.55), at=1); s.wire('H8', ('x', 5.6), ('y', 4.75), ('x', 10.6), at=2)
    s.pin['D1.N'] = keep
    s.wire('H7', ('x', 5.75), ('y', 4.6), ('x', 10.3), at=2)
    s.wire('H9', ('x', 9.8), at=0); s.wire('H9b', ('x', 9.8), at=0); s.wire('H10', ('x', 9.5), at=0); s.wire('H10b', ('x', 9.5), at=0); s.wire('H11', ('x', 9.2), at=1); s.wire('H12', ('x', 9.5), at=1)
    s.wire('D3c', ('x', 10.4), at=1)
    s.wire('G19', ('x', 10.6), ('y', 9.95), ('x', 3.3), at=2)
    s.wire('G20', ('x', 9.6), ('y', 8.45), ('x', 6.8), at=1); s.wire('G21', ('x', 9.9), ('y', 6.65), ('x', 6.8), at=1)
    s.wire('N1', ('x', 17.9), at=0); s.wire('N2', ('x', 17.65), at=0); s.wire('N4', ('x', 17.4), at=0); s.wire('N3', ('x', 17.15), at=0)
    s.wire('N5', ('x', 16.9), at=0); s.wire('N6', ('x', 16.65), at=0)
    s.wire('N7', ('x', 18.15), at=1); s.wire('N8', ('x', 18.35), at=1); s.wire('N10', ('x', 16.4), at=0); s.wire('N9', ('x', 16.15), at=0)
    s.wire('N19', ('x', 13.7), at=1); s.wire('N20', ('x', 13.4), at=1)
    s.wire('D1c', ('x', 14.4), at=2); s.wire('D2c', ('x', 14.7), at=2); s.wire('D4c', ('x', 18.1), at=0); s.wire('D5c', ('x', 18.1), at=0)
    s.wire('N11', ('x', 15.3), at=1); s.wire('N12', ('x', 15.0), at=1)
    s.wire('N13', ('x', 10.75), ('y', .15), ('x', 15.4), at=2)
    s.wire('N17'); s.wire('N18')
    s.wire('N15', ('x', 1.9), ('y', 5.9), ('x', 2.0), ('y', .02), ('x', 18.6), at=4); s.wire('N14', ('x', 1.75), ('y', 5.6), ('x', 1.8), ('y', -.17), ('x', 18.35), at=4)
    s.wire('N16', ('x', 18.1), at=1)
    legend(axes[2], d, -.35)
    finish(fig, (a, b, c), d, path)
