"""Kill board: perfboard router, independent layout-versus-netlist check, drawings.   python kill_board.py"""
import heapq
import math
import re
from itertools import combinations
from pathlib import Path

import yaml

HERE = Path(__file__).parent
OUT = HERE / 'out'


def _line(n, dx=0, dy=0): return {str(i + 1): (i * dx, i * dy) for i in range(n)}


def _dip(n, w=3):
    h = n // 2                                                     # pin 1 near left, counter-clockwise seen from above
    return {str(i + 1): (i, 0) if i < h else (n - 1 - i, -w) for i in range(n)}


# pin -> (dx, dy) in holes; body = x0, y0, x1, y1 in holes
FP = {
    'TB1': (_line(1), (-.9, -.9, .9, 1.4)), 'TB2': (_line(2, 2), (-1, -.9, 3, 1.4)), 'TB4': (_line(4, 2), (-1, -.9, 7, 1.4)), 'TB5': (_line(5, 2), (-1, -.9, 9, 1.4)),
    'TB5V': (_line(5, 0, 2), (-.9, -1, 1.4, 9)), 'TBW': (_line(2, 3), (-1, -.9, 4, 1.4)),
    **{f'AX{n}': (_line(2, n), (.7, -.4, n - .7, .4)) for n in (3, 4, 5, 6)},
    'C1': (_line(2, 1), (-.4, -.5, 1.4, .5)), 'C2': (_line(2, 2), (-.4, -.6, 2.4, .6)), 'CP2': (_line(2, 2), (-1.5, -2.5, 3.5, 2.5)),
    'TO92': (_line(3, 1), (-.4, -.9, 2.4, .4)), 'TO220': (_line(3, 1), (-1, -1.2, 3, .6)), 'SW2': (_line(2, 2), (-.3, -1, 2.3, 1)),
    'DIP20': (_dip(20), (-.4, -2.7, 9.4, -.3)), 'DIP18': (_dip(18), (-.4, -2.7, 8.4, -.3)), 'SIP5': (_line(5, 1), (-.4, -.5, 4.4, .5)), 'SIP5V': (_line(5, 0, 1), (-.5, -.4, .5, 4.4)),
    'BUCK': ({'1': (0, 0), '2': (0, 6), '3': (8, 0), '4': (8, 6)}, (-.4, -.4, 8.4, 6.4)),
    'SRD': ({'COM': (0, 0), 'C1': (1, -2), 'C2': (1, 2), 'NO': (6, -2), 'NC': (6, 2)}, (-.6, -3, 7, 3)),
    'HELTEC': ({**{f'J3.{i + 1}': (i, 0) for i in range(18)}, **{f'J2.{i + 1}': (i, 9) for i in range(18)}}, (-1.1, -.6, 18.7, 9.6))}


def load():
    b = yaml.safe_load((HERE / 'kill_board.yaml').read_text())
    pads, holes = {}, {}                                           # (part, pin) -> hole; hole -> net (None = unused pin)
    for ref, p in b['parts'].items():
        geo, _ = FP[p['fp']]
        for pin, (dx, dy) in geo.items():
            if p.get('vert'):
                dx, dy = dy, dx
            h = (p['at'][0] + dx * p.get('dir', 1), p['at'][1] + dy * p.get('dirv', 1))
            if h in holes:
                raise ValueError(f'{ref}.{pin} shares hole {h}')
            pads[ref, pin] = h
            holes[h] = {str(k): v for k, v in p['pins'].items()}.get(pin)
        unknown = {str(k) for k in p['pins']} - set(geo)
        if unknown:
            raise ValueError(f'{ref}: no pin {unknown}')
    return b, pads, holes


def route(b, holes, rounds=40):
    """Bare wire on the solder side by negotiated congestion (PathFinder). What cannot be routed becomes an insulated jumper.
    Returns (segments {net: set of frozenset(hole, hole)}, jumpers [(net, hole, hole)])."""
    W, H = b['board']['cols'], b['board']['rows']
    hv = set(b['board']['high_voltage_nets'])
    nets = {}
    for h, n in holes.items():
        if n:
            nets.setdefault(n, []).append(h)
    near = lambda h, r=1: [(h[0] + i, h[1] + j) for i in range(-r, r + 1) for j in range(-r, r + 1)]
    keep = {}                                                      # holes next to 50 V pads are closed to other nets
    for h, n in holes.items():
        if n in hv:
            for c in near(h):
                keep.setdefault(c, set()).add(n)
    step = {(x, y): [(p, q) for p, q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if 1 <= p <= W and 1 <= q <= H]
            for x in range(1, W + 1) for y in range(1, H + 1)}
    order = sorted(nets, key=lambda n: (n not in hv, sum(math.dist(nets[n][0], h) for h in nets[n])))
    hist, used, paths = {}, {}, {}

    def grow(net, press):
        """Join all pads of the net, nearest first."""
        tree, segs, todo = {nets[net][0]}, set(), set(nets[net][1:])
        free = {h for h in step if holes.get(h, net) == net and not keep.get(h, {net}) - {net}}
        free -= {c for m in hv - {net} if m in paths for h in {h for s in paths[m] for h in s} for c in near(h)}
        if net in hv:                                              # 50 V wire keeps one empty hole from every other pad
            free -= {c for h, n in holes.items() if n != net and n for c in near(h)} - set(nets[net])
        while todo:
            dist = {h: 0.0 for h in tree}
            prev, heap, hit = {}, [(0.0, h) for h in tree], None
            heapq.heapify(heap)
            while heap:
                d, u = heapq.heappop(heap)
                if d > dist[u]:
                    continue
                if u in todo:
                    hit = u
                    break
                for v in step[u]:
                    if v not in free:
                        continue
                    clash = len(used.get(v, ()))                   # our own claim was removed before this call
                    c = d + (1 + hist.get(v, 0)) * (1 + press * clash)
                    if c < dist.get(v, 1e18):
                        dist[v], prev[v] = c, u
                        heapq.heappush(heap, (c, v))
            if hit is None:
                break
            todo.discard(hit)
            while hit in prev and hit not in tree:
                segs.add(frozenset((hit, prev[hit])))
                tree.add(hit)
                hit = prev[hit]
        return segs

    def claim(net, segs, on):
        for h in {h for s in segs for h in s} | set(nets[net]):
            (used.setdefault(h, set()).add if on else used.setdefault(h, set()).discard)(net)

    clash = []
    for k in range(rounds):
        busy = {n for h in clash for n in used[h]} - (hv if k else set())   # after the first round only nets in conflict move
        for net in [n for n in order if not k or n in busy]:
            if net in paths:
                claim(net, paths[net], False)
            paths[net] = grow(net, 0.5 * 1.35 ** k)
            claim(net, paths[net], True)
        clash = [h for h, n in used.items() if len(n) > 1]
        for h in clash:
            hist[h] = hist.get(h, 0) + 1
        if not clash:
            break
    owner = {}                                                     # leftovers: the first net keeps the hole, others lose the segment
    for net in order:
        for s in sorted(paths[net], key=lambda s: sorted(s)):
            if any(owner.get(h, net) != net for h in s):
                paths[net].discard(s)
            else:
                owner.update({h: net for h in s})
    jumpers = []
    for net, pads in nets.items():
        while True:
            isl = islands(pads, paths[net], [j for j in jumpers if j[0] == net])
            if len(isl) == 1:
                break
            a, c = min(((p, q) for p in isl[0] for o in isl[1:] for q in o if p in holes and q in holes), key=lambda e: math.dist(*e))
            jumpers.append((net, a, c))
        live = set().union(*islands(pads, paths[net], [j for j in jumpers if j[0] == net]))
        segs = {s for s in paths[net] if set(s) <= live}
        ends = set(pads) | {h for j in jumpers if j[0] == net for h in j[1:]}
        while True:                                                # remove stubs that lead nowhere
            deg = {}
            for s in segs:
                for h in s:
                    deg[h] = deg.get(h, 0) + 1
            stub = {s for s in segs if any(deg[h] == 1 and h not in ends for h in s)}
            if not stub:
                break
            segs -= stub
        paths[net] = segs
    return paths, jumpers


def islands(pads, segs, jumpers):
    adj = {}
    for a, c in [tuple(s) for s in segs] + [(j[1], j[2]) for j in jumpers]:
        adj.setdefault(a, set()).add(c)
        adj.setdefault(c, set()).add(a)
    left, out = set(pads), []
    while left:
        seen, todo = set(), [min(left)]
        while todo:
            h = todo.pop()
            if h not in seen:
                seen.add(h)
                todo += adj.get(h, ())
        left -= seen
        out.append(seen)
    return out


def lvs(b, pads, paths, jumpers):
    """Rebuild the netlist from copper alone (no net names) and compare it with the YAML. Returns a list of errors."""
    copper = [tuple(s) for segs in paths.values() for s in segs] + [(p, q) for _, p, q in jumpers]
    root = {}

    def find(h):
        root.setdefault(h, h)
        while root[h] != h:
            root[h] = root[root[h]]
            h = root[h]
        return h
    for p, q in copper:
        root[find(p)] = find(q)
    want, got = {}, {}
    for (ref, pin), h in pads.items():
        net = {str(k): v for k, v in b['parts'][ref]['pins'].items()}.get(pin, f'nc:{ref}.{pin}')
        want.setdefault(net, set()).add((ref, pin))
        got.setdefault(find(h), set()).add((ref, pin))
    a, c = {frozenset(s) for s in want.values()}, {frozenset(s) for s in got.values()}
    err = [f'open or short: board joins {sorted(s)}' for s in c - a]
    for (n1, s1), (n2, s2) in combinations([(n, {h for s in segs for h in s}) for n, segs in paths.items()], 2):
        if s1 & s2:
            err.append(f'{n1} and {n2} share {s1 & s2}')
    hv = b['board']['high_voltage_nets']
    metal = {}
    for (ref, pin), h in pads.items():
        metal.setdefault({str(k): v for k, v in b['parts'][ref]['pins'].items()}.get(pin), set()).add(h)
    for n, segs in paths.items():
        metal.setdefault(n, set()).update(h for s in segs for h in s)
    for n in hv:
        for m, hs in metal.items():
            if m and m != n:
                d = min(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for p in metal[n] for q in hs)
                if d < 2:
                    err.append(f'50 V net {n} is {d} hole(s) from {m}')
    return err


def firmware_pins(b):
    """Compare the netlist's processor pins with firmware/estop/include/board.h. Returns {signal: (gpio in firmware, gpio on board)}."""
    gpio = {**{f'J3.{i}': g for i, g in enumerate([None, None, None, 37, 46, 45, 42, 41, 40, 39, 38, 1, 2, 3, 4, 5, 6, 7], 1)},
            **{f'J2.{i}': g for i, g in enumerate([None, None, None, None, 44, 43, None, 0, 36, 35, 34, 33, 47, 48, 26, 21, 20, 19], 1)}}
    net = {'COIL': 'COIL_IO', 'PRECHARGE': 'PRE_IO', 'ESTOP_SENSE': 'ES', 'BUS_SENSE': 'BS', 'RESET': 'RST_IO', 'AUTOPILOT': 'AP_IO', 'LAMP_RED': 'LR_IO',
           'LAMP_AMBER': 'LA_IO', 'LAMP_GREEN': 'LG_IO', 'POWER_OUT': 'OK_IO', 'BUZZER': 'BZ_IO'}
    text = (HERE.parents[1] / 'firmware/estop/include/board.h').read_text()
    fw = {k: int(v) for k, v in re.findall(r'\b([A-Z_0-9]+) = (\d+)[,;]', text)}
    at = {v: gpio[k] for k, v in b['parts']['U2']['pins'].items()}
    return {k: (fw.get(k), at[n]) for k, n in net.items()}


def draw(b, pads, paths, jumpers, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Rectangle
    W, H = b['board']['cols'], b['board']['rows']
    fig, axes = plt.subplots(2, 1, figsize=(13, 17.2), layout='constrained')
    for ax, side in zip(axes, ('Component side', 'Solder side, mirrored as you see it when the board is turned over')):
        flip = side.startswith('Solder')
        X = (lambda x: W + 1 - x) if flip else (lambda x: x)
        ax.set(xlim=(-.5, W + 1.5), ylim=(H + 1, -.5), aspect='equal')
        ax.set_title(side, loc='left', fontsize=13, color='#191919')
        ax.add_patch(Rectangle((0, 0), W + 1, H + 1, fill=False, ec='#666666', lw=1.2))
        ax.scatter([x for x in range(1, W + 1) for _ in range(H)], [y for _ in range(W) for y in range(1, H + 1)], s=1.5, c='#cccccc', zorder=1)
        ax.set_xticks([1, *range(5, W + 1, 5)], [str(int(X(t))) if flip else str(t) for t in [1, *range(5, W + 1, 5)]])
        ax.set_yticks([1, *range(5, H + 1, 5)])
        ax.tick_params(length=0, labelsize=8, colors='#666666')
        ax.spines[:].set_visible(False)
        for ref, p in b['parts'].items():
            x0, y0, x1, y1 = FP[p['fp']][1]
            if p.get('vert'):
                x0, y0, x1, y1 = y0, x0, y1, x1
            if p.get('dir', 1) < 0:
                x0, x1 = -x1, -x0
            if p.get('dirv', 1) < 0:
                y0, y1 = -y1, -y0
            ox, oy = p['at']
            if not flip:
                ax.add_patch(Rectangle((ox + x0, oy + y0), x1 - x0, y1 - y0, fc='#eef3fa', ec='#257de0', lw=.9, zorder=2))
                if 'cathode' in p:                                  # band at the cathode end
                    cx, cy = pads[ref, str(p['cathode'])]
                    mx, my = ox + (x0 + x1) / 2, oy + (y0 + y1) / 2
                    ax.plot([mx + .72 * (cx - mx) * .8] * 2, [oy + y0, oy + y1], c='#191919', lw=2.2, zorder=3)
                small = max(x1 - x0, y1 - y0) < 3
                lift = {'TB': .95, 'TO': -1.25, 'C1': -.95, 'C2': 0, 'SI': -.95, 'CP': -1.6}.get(p['fp'][:2], 0)
                sidestep = {'TB5V': .75, 'SIP5V': -.95}.get(p['fp'], 0)
                ax.text(ox + (sidestep or (x0 + x1) / 2), oy + (y0 + y1) / 2 if sidestep or not lift else oy + lift, ref, ha='center', va='center', fontsize=6.5 if small else 7.5, color='#191919', zorder=6,
                        rotation=90 if p.get('vert') else 0)
        for (ref, pin), (x, y) in pads.items():
            live = {str(k): v for k, v in b['parts'][ref]['pins'].items()}.get(pin)
            ax.add_patch(Circle((X(x), y), .3, fc='#191919' if live else '#ffffff', ec='#191919', lw=.8, zorder=5))
            if pin == '1' and not flip:
                ax.add_patch(Rectangle((x - .4, y - .4), .8, .8, fill=False, ec='#191919', lw=.8, zorder=5))
        if flip:
            for net, segs in paths.items():
                c = '#ec4647' if net in b['board']['high_voltage_nets'] else '#666666' if net == 'GND' else '#257de0'
                for s in segs:
                    (xa, ya), (xb, yb) = s
                    ax.plot([X(xa), X(xb)], [ya, yb], c=c, lw=3, solid_capstyle='round', zorder=3)
            for net, p, q in jumpers:
                ax.plot([X(p[0]), X(q[0])], [p[1], q[1]], c='#f47230', lw=1.6, ls=(0, (5, 2)), zorder=4)
            for lab, c, ls in (('ground', '#666666', '-'), ('signal and 12 V, bare tinned wire', '#257de0', '-'), ('up to 50 V', '#ec4647', '-'),
                               ('insulated jumper', '#f47230', '--')):
                ax.plot([], [], c=c, lw=3 if ls == '-' else 1.6, ls=ls, label=lab)
            ax.legend(loc='upper center', bbox_to_anchor=(.5, -.03), ncol=4, frameon=False, fontsize=10, labelcolor='#191919')
    for ext in ('svg', 'pdf'):
        fig.savefig(out / f'kill_board_layout.{ext}')
    fig.savefig(out / 'kill_board_layout.png', dpi=110)
    plt.close(fig)


def build():
    """Route, check and draw. Returns a summary dict."""
    OUT.mkdir(exist_ok=True)
    b, pads, holes = load()
    paths, jumpers = route(b, holes)
    errors = lvs(b, pads, paths, jumpers)
    pins = firmware_pins(b)
    draw(b, pads, paths, jumpers, OUT)
    rows = [f'{n},{p[0]},{p[1]},{q[0]},{q[1]}' for n, p, q in jumpers]
    (OUT / 'kill_board_jumpers.csv').write_text('net,x1,y1,x2,y2\n' + '\n'.join(rows) + '\n')
    return dict(parts=len(b['parts']), nets=len({n for n in holes.values() if n}), pads=len(pads), wire_segments=sum(map(len, paths.values())),
                jumpers=len(jumpers), lvs_errors=errors, pin_mismatch=[k for k, (f, g) in pins.items() if f != g],
                cost_usd=round(sum(p['usd'] for r, p in b['parts'].items() if r != 'U2'), 2))


if __name__ == '__main__':
    import json
    print(json.dumps(build(), indent=1))
