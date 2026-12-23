"""Buildability numbers quoted in roboboat/docs/design-issues.md.   python roboboat/drawings/checks.py   (a few seconds)
Reads design.yaml, the harness and the structure results. Nothing here is a test result."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'roboboat/cad'), str(ROOT / 'engineering'), str(ROOT / 'engineering/validation/structure')]
import lines as L                                       # noqa: E402
from navarch import sections as SS, RHO_FRESH as RHO    # noqa: E402

D = L.D
Y, S, C = D['layout'], D['structure'], D['components']
SUM = json.loads((ROOT / 'roboboat/cad/out/summary.json').read_text())


def hull_at(x_mm):
    x = x_mm / 1000
    b, k = float(L.half_breadth(x)), float(L.keel(x))
    r = min(L.RB, b * .92, (L.DEPTH - k) * .6)
    slope = np.degrees(np.arctan((float(L.keel(x + .02)) - float(L.keel(x - .02))) / .04))
    return dict(width=2000 * b, keel=1000 * k, flat=2000 * (b - r), slope=float(slope))


def trim(dx_mm, m=None):
    return SS.float_at(L.stations(), m or SUM['mass_kg'], SUM['lcg_m'] + dx_mm / 1000, SUM['vcg_m'], RHO)['trim']


def lugs():
    n = defaultdict(list)
    for r in csv.DictReader(open(ROOT / 'roboboat/electrical/out/harness.csv')):
        for a, e in (('from', 'end_from'), ('to', 'end_to')):
            if 'lug' in r[e]:
                n[r[a]].append(r['id'])
    return {k: v for k, v in n.items() if len(v) > 2}


def wire_by_gauge():
    n = defaultdict(float)
    for r in csv.DictReader(open(ROOT / 'roboboat/electrical/out/harness.csv')):
        n[int(r['awg'])] += float(r['length_m'])
    return {k: round(n[k], 1) for k in sorted(n)}


def crossings():
    """Wires that pass through a wall of each case, with their gauges."""
    net = yaml.safe_load(open(ROOT / 'roboboat/electrical/netlist.yaml'))
    where = {k: v.get('where') for k, v in net['parts'].items()}
    n = {b: defaultdict(int) for b in ('battery_box', 'case')}
    for r in csv.DictReader(open(ROOT / 'roboboat/electrical/out/harness.csv')):
        a, b = where[r['from'].split('.')[0]], where[r['to'].split('.')[0]]
        for q in n:
            if (a == q) != (b == q):
                n[q][int(r['awg'])] += 1
    return {k: dict(total=sum(v.values()), by_awg=dict(sorted(v.items()))) for k, v in n.items()}


def mast_modes():
    """First bending mode of the camera mast on rigid rails, feet clamped: two legs, two forward braces, braces with pinned-like soft feet."""
    from lib.fem_beam import Beam, tube, rect
    import scipy.linalg as la
    cx, _, cz = Y['camera']
    zr, ry = 265., float(S['rail_y_mm'])
    out = {}
    for name, foot, soft in (('two legs', None, False), ('two legs, soft feet', None, True), ('plus two legs forward to x = 1400', 1400., False),
                             ('plus two legs forward, all feet soft', 1400., True)):
        b = Beam(); t = tube(69000., 26000., 2.7e-9, 16., 12.6); st = rect(2e5, 7.7e4, 1e-15, 40, 40)
        hd = b.node(cx, 0, cz)
        for s in (-1, 1):
            top = b.node(cx, s * 30, cz - 17); b.line(top, hd, 1, st)
            for fx in [cx] + ([foot] if foot else []):
                f = b.node(fx, s * ry, zr); b.line(f, top, 10, t)
                kr = 2e5 if soft else 1e8                       # N mm/rad: printed socket guess against rigid
                b.spring(f, None, [1e6] * 3 + [kr] * 3)
        b.mass(hd, 3.0e-4, (.3, .3, .3)); b.build()
        w = la.eigh(b.K, b.M, eigvals_only=True, subset_by_index=[0, 0])
        out[name] = round(float(np.sqrt(w[0]) / 2 / np.pi), 1)
    return out


def main():
    print('hull under each part:')
    for n, x in (('aft thruster', Y['thruster_x'][0]), ('aft crossbeam', S['crossbeam_x_mm'][0]), ('forward crossbeam', S['crossbeam_x_mm'][1]),
                 ('forward thruster', Y['thruster_x'][1]), ('bow eye', 1768)):
        h = hull_at(x)
        print(f"  {n:18s} x {x:5.0f}  width {h['width']:6.1f}  bottom {h['keel']:6.1f} mm above datum  flat {h['flat']:5.1f}  slope {h['slope']:5.1f} deg")
    bx, b = Y['battery_box'][0], C['battery_box']
    print('battery box spans x', bx - b['l_mm'] / 2, 'to', bx + b['l_mm'] / 2, '| rails start', S['rail_x_mm'][0], '| deck plate starts', S['rail_x_mm'][0] + 30)
    print('trim now (minus = bow down) %.2f deg; per 10 mm of whole-boat CG %.3f deg' % (trim(0), trim(-10) - trim(0)))
    lo, hi = -120., 20.
    for _ in range(9):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if trim(mid) > 0 else (lo, mid)
    need = (lo + hi) / 2
    print(f'level trim needs the CG at {SUM["lcg_m"] * 1000 + need:.0f} mm ({need:.0f}); battery box alone would have to move {need * SUM["mass_kg"] / b["mass_kg"]:.0f} mm')
    a, z = trim(0), trim(-40 * b['mass_kg'] / SUM['mass_kg'])
    print(f'battery box 40 mm aft: trim {a:.2f} -> {z:.2f} deg')
    g = SUM['size_m']
    print('size', g, 'limits', D['limits']['length_m'], D['limits']['width_m'], D['limits']['height_m'], '| margin mm',
          [round(1000 * (q - w)) for q, w in ((D['limits']['length_m'], g['x']), (D['limits']['width_m'], g['y']), (D['limits']['height_m'], g['z']))])
    print('terminals with more than two lugs:', {k: len(v) for k, v in lugs().items()})
    print('wire needed, m by AWG:', wire_by_gauge())
    print('wires through case walls:', crossings())
    print('camera mast first mode, Hz:', mast_modes())


if __name__ == '__main__':
    main()
