"""Electrical data and rules shared by both boats: wire and fuse tables, wire heating, netlist loading and rule checks.

Everything downstream (harness table, schematics, simulations) reads the two netlist.yaml files through this module.
"""
import csv
import math
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
RHO20, ALPHA = 1.7241e-8, 0.00393                 # copper, ohm m and 1/K

# Silicone-insulated fine-strand wire: copper area mm2 (strands x pi/4 x 0.08^2), outside diameter mm. Vendor strand counts.
AWG = {4: (22.1, 9.5), 6: (13.3, 8.0), 8: (8.29, 6.3), 10: (5.28, 5.5), 12: (3.42, 4.5), 14: (2.01, 3.5), 16: (1.27, 3.0),
       18: (0.754, 2.3), 20: (0.503, 1.8), 22: (0.302, 1.7), 24: (0.201, 1.6), 26: (0.151, 1.5), 28: (0.081, 1.2)}

# Fuse data. JJN and MRBF points were read by eye from the average-melting curves (about 5 % in current). `slow` turns the
# average melting I2t into a worst total-clearing I2t. For MRBF it comes from the published envelope; for the others the data
# sheets give no dc clearing I2t, so the value is an ASSUMPTION and the checks also report the margin that is left.
FUSES = {
    'JJN': {  # Eaton Bussmann technical data 1025, class T, 160 V dc, 20 kA dc. Littelfuse JLLN is the 125 V dc equivalent
        'url': 'https://cdn.eicom.ru/media/PDF/593846.pdf', 'vdc': 125, 'interrupt': {125: 20000},
        60: [(300, 91), (92, 111), (21.6, 139), (10, 159), (3.3, 194), (1, 218), (0.1, 245), (0.042, 262), (0.02, 303), (0.01, 404)],
        100: [(300, 146), (108, 166), (21.6, 202), (10, 223), (1.83, 313), (1, 338), (0.1, 397), (0.036, 444), (0.019, 504), (0.01, 628)],
        'r_mohm': {60: 1.1, 80: 0.85, 100: 0.65}, 'slow': 2.0},            # resistance: ASSUMPTION, 5 W class at rated current
    'MRBF': {  # Cooper Bussmann drawing MRBF-XXX-SALES sheet 2, percent-of-rating curves
        'url': 'https://www.delcity.net/documents/navico-group/delcity/documents/technical-documents/engineering-drawings/MRBF-XXX-SALES.pdf',
        'vdc': 58, 'interrupt': {14: 10000, 32: 5000, 58: 2000},
        40: [(90, 54), (2.2, 80), (0.095, 140), (0.028, 240)],             # the 60 A percent curve applied to 40 A
        60: [(90, 81), (2.2, 120), (0.095, 210), (0.028, 360)],
        80: [(90, 108), (1.3, 160), (0.1, 280), (0.04, 480)],
        'r_mohm': {40: 2.5, 60: 1.5, 80: 1.06}, 'slow': 7.1},                       # envelope 0.2 s against typical 0.028 s at 600 %
    'MIDI70': {  # Littelfuse 4998 series. Only the 175 A melting I2t was found, so clearing cannot be checked
        'url': 'https://littelfuse.com/products/fuses/automotive-passenger-car/high-current-fuses/midi-70v/4998125mnh.aspx',
        'vdc': 70, 'interrupt': {70: 2500}},
    'ATO': {  # Littelfuse 257 series, 32 V dc, 1000 A at 32 V. Typical melting I2t and cold resistance are tabulated
        'url': 'https://www.farnell.com/datasheets/237771.pdf', 'vdc': 32, 'interrupt': {32: 1000},
        'i2t': {2: 1.4, 3: 7.4, 5: 26, 7.5: 60, 10: 115, 15: 340, 20: 520, 25: 1080, 30: 1510, 40: 3310},
        'r_mohm': {2: 50, 3: 31, 5: 18, 7.5: 11, 10: 7.7, 15: 4.8, 20: 3.3, 25: 2.5, 30: 1.9, 40: 1.4}, 'slow': 2.0},
    'gPV': {  # 10x38 mm, 1000 V dc, IEC 60269-6. Littelfuse 828, data sheet of June 2025. Other makes melt faster
        'url': 'https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/cartridge-fuses/10x38mm-fuses/828/0828010-p',
        'vdc': 1000, 'interrupt': {1000: 10000}, 'i2t': {5: 39, 10: 243, 15: 190, 20: 536}, 'r_mohm': {5: 40.5, 10: 14.9, 15: 7.65, 20: 4.9}, 'slow': 2.0}}


def fuse_melt_points(series, rating):
    """[(seconds, amps)] average melting curve. JJN 80 A is interpolated between the 60 A and 100 A curves."""
    f = FUSES[series]
    if rating in f and isinstance(f[rating], list):
        return f[rating]
    if series == 'JJN':                            # 80 A: between the 60 A and 100 A curves at equal time
        w, grid = (rating - 60) / 40, [300, 100, 20, 10, 3, 1, 0.1, 0.04, 0.02, 0.01]

        def at(r, t):
            p = sorted(f[r])
            return np.interp(math.log(t), [math.log(x) for x, _ in p], [math.log(a) for _, a in p])
        return [(t, math.exp((1 - w) * at(60, t) + w * at(100, t))) for t in grid]
    i2t = f['i2t'][rating]                         # blade fuses: adiabatic end plus the SAE J1284 maximum points
    return [(600, 1.35 * rating), (5, 2.0 * rating), (0.5, 3.5 * rating), (0.01, max(math.sqrt(i2t / 0.01), 3.6 * rating))]


def fuse_i2t(series, rating, worst=False):
    """Adiabatic (short-time) I2t in A2 s: average melting, or a worst-case total clearing value."""
    f = FUSES[series]
    base = f['i2t'][rating] if 'i2t' in f else (lambda p: p[0] * p[1] ** 2)(fuse_melt_points(series, rating)[-1])
    return base * (f['slow'] if worst else 1)


def fuse_time(series, rating, amps, worst=False):
    """Seconds to melt (average) or to clear (worst case) at a constant current; inf below the last curve point."""
    pts = sorted(fuse_melt_points(series, rating), key=lambda p: p[1])
    t, i = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    k = FUSES[series]['slow'] if worst else 1
    if amps < i[0]:
        return math.inf
    if amps >= i[-1]:
        return fuse_i2t(series, rating, worst) / amps ** 2
    return float(np.exp(np.interp(math.log(amps), np.log(i), np.log(t)))) * k


def wire_r(awg, t_c=20):
    """Ohm per metre."""
    return RHO20 * (1 + ALPHA * (t_c - 20)) / (AWG[awg][0] * 1e-6)


def film_cylinder(d, ts, ta, eps=0.9):
    """Natural convection (Churchill-Chu, horizontal cylinder) plus radiation, W/m2K."""
    dt = max(abs(ts - ta), 0.01)
    tf = (ts + ta) / 2 + 273.15
    k, nu, pr = 0.0243 + 7e-5 * (tf - 273.15), 1.33e-5 + 9e-8 * (tf - 273.15), 0.71
    ra = 9.81 / tf * dt * d ** 3 / nu ** 2 * pr
    n = (0.60 + 0.387 * ra ** (1 / 6) / (1 + (0.559 / pr) ** (9 / 16)) ** (8 / 27)) ** 2
    a, b = ts + 273.15, ta + 273.15
    return n * k / d + eps * 5.67e-8 * (a * a + b * b) * (a + b)


def wire_temp(awg, amps, ambient, bundle=1, od_mm=None, area_mm2=None, k_ins=0.2):
    """Steady conductor temperature, C, of one wire in still air. bundle > 1 shares the heat-loss perimeter of a round bundle."""
    area, od = area_mm2 or AWG[awg][0], (od_mm or AWG[awg][1]) * 1e-3
    dc = math.sqrt(4 * area / math.pi / 0.7) * 1e-3 if area_mm2 is None else math.sqrt(4 * area / math.pi) * 1.08e-3
    n = max(bundle, 1)
    share = min(1.0, 1.15 / math.sqrt(n)) if n > 1 else 1.0        # perimeter of the bundle divided by n wires
    t = ambient + 5.0
    for _ in range(200):
        q = amps ** 2 * RHO20 * (1 + ALPHA * (t - 20)) / (area * 1e-6)                       # W/m
        ts = t - q * math.log(od / dc) / (2 * math.pi * k_ins)
        h = film_cylinder(od, max(ts, ambient + 0.01), ambient)
        new = ambient + q / (h * math.pi * od * share) + (t - ts)
        if new > 1500:
            return 1500.0
        if abs(new - t) < 0.01:
            break
        t += 0.5 * (new - t)
    return t


def wire_ampacity(awg, t_max, ambient, **kw):
    lo, hi = 0.1, 600.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if wire_temp(awg, mid, ambient, **kw) < t_max else (lo, mid)
    return lo


def adiabatic_k(ti, tf):
    """IEC 60364-5-54 annex A factor for copper, A s^0.5 / mm2."""
    return 226 * math.sqrt(math.log((234.5 + tf) / (234.5 + ti)))


def wire_i2t(awg, ti, tf):
    """I2t (A2 s) that takes the copper from ti to tf with no heat loss."""
    return (adiabatic_k(ti, tf) * AWG[awg][0]) ** 2


def wire_t_after(awg, i2t, ti):
    return (234.5 + ti) * math.exp(i2t / (226 * AWG[awg][0]) ** 2) - 234.5


def wire_damage_time(awg, amps, t_damage, ambient):
    """Seconds for the conductor to reach t_damage at a constant current (one-node wire with heat loss)."""
    area, od = AWG[awg]
    cap = area * 1e-6 * 3.45e6 + math.pi / 4 * ((od * 1e-3) ** 2 - area * 1e-6 / 0.7 * 4 / math.pi) * 1.5e6 * 0.5
    t, clock = ambient, 0.0
    if wire_temp(awg, amps, ambient) < t_damage:
        return math.inf
    dt = max(1e-6, wire_i2t(awg, ambient, t_damage) / amps ** 2 / 400)
    while t < t_damage:
        q = amps ** 2 * RHO20 * (1 + ALPHA * (t - 20)) / (area * 1e-6)
        loss = film_cylinder(od * 1e-3, t, ambient) * math.pi * od * 1e-3 * (t - ambient) if clock > 0.5 else 0
        t += (q - loss) * dt / (cap if clock > 0.5 else area * 1e-6 * 3.45e6)
        clock += dt
        if clock > 1e4:
            return math.inf
    return clock


# ------------------------------------------------------------------------------------------------ netlist

def positions(boat, d):
    """Part positions in mm from design.yaml `layout`, plus the netlist's own `positions`."""
    des = yaml.safe_load((ROOT / boat / 'design.yaml').read_text())
    top = 1000 * des['hull'].get('depth', 0.2)
    pos = {}
    for k, v in des['layout'].items():
        if isinstance(v, list) and isinstance(v[0], list):
            for n, p in enumerate(v):
                pos[k if n == 0 else f'{k}_{n + 1}'] = p
        elif isinstance(v, list) and len(v) >= 2:
            pos[k] = v if len(v) == 3 else [v[0], v[1], top]       # deck fittings are given as x, y only
    pay = des.get('payload', {})
    if 'nozzle_y' in pay:                                          # payload gives metres from mid-length
        pos['nozzle'] = [des['hull']['loa'] * 500 + 1000 * pay['nozzle_x'], 1000 * pay['nozzle_y'], 1000 * pay['nozzle_z']]
    return {**pos, **d.get('positions', {})}


def load(boat, **over):
    """boat = 'pep' or 'roboboat'. `over` replaces entries of `system`, e.g. p_cont_w=2200. Resolves lengths and currents."""
    d = yaml.safe_load((ROOT / boat / 'electrical' / 'netlist.yaml').read_text())
    d['boat'], s = boat, d['system']
    s.update(over)
    s['v_max'], s['v_low'] = s['cells'] * s['v_cell_max'], s['cells'] * s['v_cell_min']
    cur = s['currents']
    cur['esc'] = [s['p_cont_w'] / s['v_low'], s['p_peak_w'] / s['v_low']]
    cur['main'] = [a + b for a, b in zip(cur['esc'], cur.get('house', cur.get('aux')))]
    pos = positions(boat, d)
    for w in d['wires']:
        for k, v in d['wire_defaults'].items():
            w.setdefault(k, v)
        i = w.pop('i')
        w['i_cont'], w['i_peak'] = cur[i] if isinstance(i, str) else i
        w['fuses'] = w['fuse'].split('+') if w.get('fuse') else []
        if 'via' in w:                                             # square routing, 15 % slack, 0.15 m to dress both ends
            run = sum(sum(abs(a - b) for a, b in zip(pos[p], pos[q])) for p, q in zip(w['via'], w['via'][1:]))
            w['len'] = math.ceil(20 * (1.15e-3 * run + 0.15)) / 20
        w['length_m'] = w.pop('len')
    d['loads'] = [[s.get(f'{x}_w', x) if isinstance(x, str) and x.startswith('p_') else x for x in row] for row in d['loads']]
    return d


def pin_split(p):
    part, pin = p.split('.', 1)
    return part, pin


def nets(d):
    """Union-find over wires and closed two-terminal joints: {net name: set of pins}."""
    find, join = _union()
    for w in d['wires']:
        join(w['from'], w['to'])
    groups = {}
    for p in {w[e] for w in d['wires'] for e in ('from', 'to')}:
        groups.setdefault(find(p), set()).add(p)
    name = {}
    for w in d['wires']:
        name.setdefault(find(w['from']), set()).add(w['net'])
    return {tuple(sorted(name[g])): pins for g, pins in groups.items()}


SPLIT = {'SRD': (('C1', 'C2'), ('COM', 'NO', 'NC')), 'OPTO': (('A', 'K'), ('C', 'E'))}      # board parts with an insulating gap: relay coil | contacts, LED | transistor


def board_groups(path):
    """Terminals of a circuit board that conduct to each other, found from its component list. Every component joins all its nets except the SPLIT ones."""
    b = yaml.safe_load((ROOT / path).read_text())
    find, join = _union()
    for ref, p in b['parts'].items():
        pins = {str(k): v for k, v in p['pins'].items()}
        for grp in SPLIT.get(p.get('fp'), (tuple(pins),)):
            on = [pins[q] for q in grp if q in pins]
            for n in on[1:]:
                join(on[0], n)
    groups = {}
    for name, at in b['terminals'].items():
        ref, _, pin = at.partition('.')
        net = {str(k): v for k, v in b['parts'][ref]['pins'].items()}[pin] if pin else at
        groups.setdefault(find(net), []).append(name)
    return list(groups.values())


def _union():
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def join(a, b):
        parent[find(a)] = find(b)
    return find, join


def bridges(d):
    """Parts and wires that join the sides listed in system.separate_sides. A part conducts between ALL its pins unless it lists the pins on each side
    of its insulation (`isolates`) or the board file they follow from (`board`). Returns the shortest joining path, or [] if there is none."""
    a, b = d['system']['separate_sides'].values()
    adj = {}
    for w in d['wires']:
        adj.setdefault(w['from'], []).append((w['to'], w['id']))
        adj.setdefault(w['to'], []).append((w['from'], w['id']))
    for p, v in d['parts'].items():
        for g in board_groups(v['board']) if 'board' in v else v.get('isolates', [v['pins']]):
            for x in g:
                adj.setdefault(f'{p}.{x}', []).extend((f'{p}.{y}', p) for y in g if y != x)
    back, todo = {x: None for x in a}, list(a)
    for n in todo:
        for m, via in adj.get(n, ()):
            if m not in back:
                back[m] = (n, via)
                todo.append(m)
            if m in b:
                path = []
                while back[m]:
                    m, via = back[m]
                    path.append(via)
                return path[::-1]
    return []


def erc(d):
    """Electrical rule check. Returns a list of (rule, ok, detail)."""
    out, parts, wires = [], d['parts'], d['wires']
    v_max = d['system']['v_max']

    ids = [w['id'] for w in wires]
    out.append(('unique wire ids', len(ids) == len(set(ids)), f'{len(ids)} wires'))
    bad = [w['id'] for w in wires for e in ('from', 'to') if pin_split(w[e])[0] not in parts or
           pin_split(w[e])[1] not in map(str, parts[pin_split(w[e])[0]]['pins'])]
    out.append(('every wire end is a real pin', not bad, ', '.join(bad) or 'all ends resolve'))
    mixed = [' / '.join(n) for n in nets(d) if len(n) > 1]
    out.append(('one net name per joined copper', not mixed, '; '.join(mixed) or 'no accidental joins'))
    used = {w[e] for w in wires for e in ('from', 'to')}
    loose = [f'{p}.{q}' for p, v in parts.items() for q in v['pins'] if f'{p}.{q}' not in used and q not in v.get('nc', [])]
    out.append(('every pin is wired or marked nc', not loose, ', '.join(loose) or 'none open'))

    weak = []
    for w in wires:
        if not w.get('fuse'):
            continue
        rating = sum(parts[f]['rating_a'] for f in w['fuses'])
        amp = wire_ampacity(w['awg'], w['t_rating'] - 20, d['system']['ambient_wire_c'], bundle=w['bundle'])
        if rating > amp:
            weak.append(f"{w['id']}: {rating} A fuse, wire good for {amp:.0f} A")
    out.append(('fuse rating below the ampacity of every wire it protects', not weak, '; '.join(weak) or 'all protected'))
    naked = [w['id'] for w in wires if not w.get('fuse') and not w.get('limited_by') and w['kind'] == 'power']
    out.append(('every power wire names its fuse or current limit', not naked, ', '.join(naked) or 'all named'))
    hot = [f"{p}: {v['vdc']} V" for p, v in parts.items() if v.get('vdc') and v['vdc'] < v.get('v_applied', v_max)]
    out.append(('voltage rating at least the highest applied voltage', not hot, ', '.join(hot) or 'all rated'))
    over = [f"{w['id']} {w['i_cont']:.0f} A on {w['fuse']}" for w in wires
            if w['fuses'] and w['i_cont'] > 0.8 * sum(parts[f]['rating_a'] for f in w['fuses'])]
    out.append(('continuous current at most 80 % of the fuse', not over, ', '.join(over) or 'all below'))
    if d['system'].get('separate_sides'):
        path = bridges(d)
        listed = [f'{p}.{q}' for p, v in parts.items() if 'board' in v or 'isolates' in v
                  for q in set(map(str, v['pins'])) ^ {str(x) for g in (board_groups(v['board']) if 'board' in v else v['isolates']) for x in g}]
        out.append(('no conductive path between ' + ' and '.join(d['system']['separate_sides']), not path and not listed,
                    ' > '.join(path) or ', '.join(listed) or 'only insulated parts between them: ' + ', '.join(p for p, v in parts.items() if spans(d, p))))
    else:
        out.append(('one common negative, no separate sides', True, 'RoboBoat has one supply'))
    return out


def spans(d, part):
    """True if a part has pins on both of the separate sides: it is one of the insulation barriers."""
    find, join = _union()
    for w in d['wires']:
        join(w['from'], w['to'])
    for p, v in d['parts'].items():
        for g in board_groups(v['board']) if 'board' in v else v.get('isolates', [v['pins']]):
            for x in g[1:]:
                join(f'{p}.{g[0]}', f'{p}.{x}')
    sides = [{find(x) for x in s} for s in d['system']['separate_sides'].values()]
    here = {find(f'{part}.{q}') for q in d['parts'][part]['pins']}
    return all(here & s for s in sides)


def upstream_only_through(d, source, load, barrier):
    """True if every copper path from source to load passes through `barrier`. Parts conduct between the pins in `through`."""
    adj = {}

    def link(a, b):
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    for w in d['wires']:
        link(w['from'], w['to'])
    for p, v in d['parts'].items():
        if p in barrier:
            continue
        for a, b in v.get('through', []):
            link(f'{p}.{a}', f'{p}.{b}')
    seen, todo = {source}, [source]
    while todo:
        for n in adj.get(todo.pop(), ()):
            if n not in seen:
                seen.add(n)
                todo.append(n)
    return load not in seen


def wire_table(d):
    """One row per wire: resistance, drop and temperature at continuous and peak current."""
    rows, amb = [], d['system']['ambient_wire_c']
    for w in d['wires']:
        tc = wire_temp(w['awg'], w['i_cont'], amb, bundle=w['bundle'])
        r = wire_r(w['awg'], tc) * w['length_m']
        rows.append({**{k: w.get(k, '') for k in ('id', 'net', 'from', 'to', 'awg', 'colour', 'length_m', 'end_from', 'end_to', 'fuse', 'limited_by', 'inline')},
                     'i_cont_a': round(w['i_cont'], 2), 'i_peak_a': round(w['i_peak'], 2), 'r_mohm': round(1e3 * r, 2),
                     'drop_cont_mv': round(1e3 * r * w['i_cont'], 1), 'drop_peak_mv': round(1e3 * r * w['i_peak'], 1),
                     'loss_cont_w': round(r * w['i_cont'] ** 2, 2), 't_cont_c': round(tc, 1), 't_rating_c': w['t_rating']})
    return rows


def write_csv(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
