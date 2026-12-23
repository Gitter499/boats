"""Flooding and large-angle stability of both boats. `python run.py` rewrites results.json and figs/ from pep/ and roboboat/design.yaml."""
import json
import warnings
from pathlib import Path
import numpy as np
from flood import *
from common import Results

warnings.filterwarnings('ignore')
HERE = Path(__file__).resolve().parent
R = Results('flooding', ('pep', 'roboboat'))
data = {}
fin = lambda x: None if x is None or not np.isfinite(x) else round(float(x), 4)


def vanishing(q):
    i = np.where((q[1:-1, 1] > 0) & (q[2:, 1] <= 0) & (q[1:-1, 0] > 5))[0]
    if not len(i): return 180.0 if q[-2, 1] > 0 else 0.0
    j = i[0] + 1
    return float(np.interp(0, [-q[j, 1], -q[j + 1, 1]], [q[j, 0], q[j + 1, 0]]))


def crossing(q, col):
    """Heel where column col first drops below zero."""
    i = np.where((q[:-1, col] > 0) & (q[1:, col] <= 0))[0]
    return float(np.interp(0, [-q[i[0], col], -q[i[0] + 1, col]], [q[i[0], 0], q[i[0] + 1, 0]])) if len(i) else 180.0


# ---------------------------------------------------------------- verification
l, b, d, kg = 2.0, .6, .4, .15
box = H.Body([H.box(l, b, d)])
T = .12
V = l * b * T
for f in (5, 10, 20):
    t = np.tan(np.radians(f))
    expect = np.sin(np.radians(f)) * (T / 2 + b * b / (12 * T) * (1 + t * t / 2) - kg)
    R.verify(f'box barge GZ at {f} deg', 'wall-sided formula', box.levers(f, 0, V, (0, 0, kg))[0], expect, .5, 'm')
R.verify('box barge GZ at 90 deg', 'closed form D/2 - KG', box.levers(90, 0, V, (0, 0, kg))[0], d / 2 - kg, .5, 'm')
dx = .02
tr = box.trim_eq(0, V, (dx, 0, kg))
R.verify('box barge trim, G 20 mm forward', 'tan t = -dx / GM_L (wall sided)', tr, -np.degrees(np.arctan(dx / (T / 2 + l * l / (12 * T) - kg))), 1.0, 'deg')
R.verify('meshed PEP parts, total volume', 'CAD kernel volumes', Pep(41).solids(boxes=True).vol * 1e3, 1e3 * sum(p['volume'] for p in assembly('pep') if not p['name'].startswith('wiring')), 2.0, 'L')

# ---------------------------------------------------------------- PEP intact
P = Pep(61)
conv = [Pep(n).curve(P.props(), [30.])[0, 1] for n in (31, 61, 121)]
data['gz30_convergence'] = dict(stations=[31, 61, 121], gz=conv)
heels = np.arange(0, 181, 5.)
cases = dict(full=P.props(), empty=P.props(False), aft=P.props(move={'payload block': (-.15, 0, 0)}), forward=P.props(move={'payload block': (.15, 0, 0)}))
off = P.props(); off['cg'] = np.array([off['cg'][0], .02 + abs(off['cg'][1]), off['cg'][2]]); cases['offset'] = off      # added to the drawn offset, mirrored so the boat heels to the scanned side
one = mass_props(P.parts, lambda n: not n.startswith('payload block 1')); one['cg'] = np.abs(one['cg']); cases['one block'] = one
curves = {}
for k, m in cases.items():
    m = dict(m); 
    if k not in ('offset', 'one block'): m['cg'] = m['cg'] * [1, 0, 1]
    curves[k] = q = P.curve(m, heels)
    cg = m['cg'] * [1, 0, 1]
    v = m['mass'] / P.rho
    t0 = P.intact.trim_eq(0, v, cg, .5)
    gm = P.intact.levers(1, t0, v, cg)[0] / np.sin(np.radians(1))
    f = lambda h: P.intact.levers(h, P.intact.trim_eq(h, v, m['cg'], t0), v, m['cg'])[0]
    eq = brentq(f, 0, 40, xtol=.01) if m['cg'][1] > 1e-4 else 0.0
    data[k] = dict(mass=m['mass'], cg=m['cg'], gm=gm, trim=t0, heel=eq, gz_max=np.nanmax(q[:, 1]), gz_max_at=q[np.nanargmax(q[:, 1]), 0], vanishing=vanishing(q),
                   deck_edge_angle=crossing(q, 5), hatch_edge_angle=crossing(q, 4), downflood_height=np.interp(eq, q[:, 0], q[:, 4]), gz_180=q[-2, 1])
F, E = data['full'], data['empty']
c = R.check
c('F1', 'pep', 'Rights itself through the heel angles met in turns, payload on', 'free-trimming mesh hydrostatics', F['vanishing'], 'deg', '>= 90', F['vanishing'] - 90, F['vanishing'] >= 90, 'pull-down test at the dock')
c('F2', 'pep', 'Same without payload', 'free-trimming mesh hydrostatics', E['vanishing'], 'deg', '>= 90', E['vanishing'] - 90, E['vanishing'] >= 90, 'pull-down test at the dock')
lo = min(data[k]['downflood_height'] for k in cases)
c('F3', 'pep', 'Waterline to downflood point (hatch edge), worst loading', 'mesh hydrostatics', lo, 'm', '>= 0.0762 (rule)', lo - .0762, lo >= .0762, 'tape measure, loaded, afloat')
lo = min(data[k]['hatch_edge_angle'] for k in cases)
c('F4', 'pep', 'Heel at which the hatch edge goes under, worst loading', 'mesh hydrostatics', lo, 'deg', '>= 60', lo - 60, lo >= 60, 'pull-down test at the dock')
c('F5', 'pep', 'Static heel with the CG 20 mm off centre (5 kg moved 0.14 m)', 'mesh hydrostatics', data['offset']['heel'], 'deg', '<= 10', 10 - data['offset']['heel'], data['offset']['heel'] <= 10, 'inclining test')
inv = F['gz_180'] < 0
c('F6', 'pep', 'Rights itself from upside down', 'sign of GZ near 180 deg', F['gz_180'], 'm', '> 0', F['gz_180'], not inv, 'flip test')

# wind
t_ = np.radians(F['trim'])
zwl = float((P.intact.levers(0, F['trim'], F['mass'] / P.rho, F['cg'] * [1, 0, 1])[2] - F['cg'][0] * np.sin(t_)) / np.cos(t_))       # waterline above the keel at the CG
A, h, _ = silhouette(P.parts, zwl)
q = curves['full']
data['wind'] = dict(area=A, height=h, heel_10=wind_heel(q, F['mass'], A, h + zwl / 2, 10.), heel_15=wind_heel(q, F['mass'], A, h + zwl / 2, 15.),
                    capsize_steady=limit_wind(q, F['mass'], A, h + zwl / 2), capsize_gust=limit_wind(q, F['mass'], A, h + zwl / 2, gust=True))
c('F7', 'pep', 'Sudden beam gust that would capsize the boat at rest', 'energy balance on the GZ curve, Cd 1.2, CAD side area', data['wind']['capsize_gust'], 'm/s', '>= 20', data['wind']['capsize_gust'] - 20, data['wind']['capsize_gust'] >= 20, '')

# loose water
lw = {}
for L_ in (1, 2, 5, 10, 20):
    w = loose_water(P, dict(cases['full'], cg=cases['full']['cg'] * [1, 0, 1]), L_, (2, 10, 20, 30, 45))
    lw[L_] = dict(gm=w[0, 1] / np.sin(np.radians(2)), gz=w[:, 1], trim=w[:, 2])
data['loose_water'] = lw
gm5 = lw[5]['gm']
c('F8', 'pep', 'Still upright with 5 L of loose water in the bilge (GM)', 'moving free surface inside the hull mesh', gm5, 'm', '>= 0.05', gm5 - .05, gm5 >= .05, 'pour 5 L in, inclining test')

# ---------------------------------------------------------------- PEP flooded
def flooded(foam, mp, boxes=False, guesses=(0., 50.)):
    b = P.solids(foam, boxes)
    extra = 0.0 if foam is None else (vol(foam) - sum(p['volume'] for p in P.parts if p['group'] == 'foam')) * 30
    m, cg = mp['mass'] + extra, mp['cg'] * [1, 0, 1]
    out = dict(buoyancy_l=b.vol * 1e3, ratio=b.vol * P.rho / m, foam_l=1e3 * (vol(foam) if foam is not None else sum(p['volume'] for p in P.parts if p['group'] == 'foam')), states=[])
    if out['ratio'] < 1.01: return out
    for g in guesses:
        t = b.trim_eq(0, m / P.rho, cg, g)
        if t is None or any(abs(t - s['trim']) < 1 for s in out['states']): continue
        lv = b.levers(3, t, m / P.rho, cg)
        z = (np.array([[0, 0, P.L.DEPTH], [P.L.LOA, 0, P.L.DEPTH]]) @ H.rot(0, t).T)[:, 2] - lv[2]
        out['states'].append(dict(trim=t, gm=lv[0] / np.sin(np.radians(3)), deck_stern=z[0], deck_bow=z[1]))
    return out


sf = P.D['structure']['side_foam']
x0, x1, y0, z0 = (*[q / 1e3 for q in sf['x_mm']], sf['y_in_mm'] / 1e3, sf['z_bottom_mm'] / 1e3)
side = lambda a=x0, b=x1, z=z0: foam_prism(P.L, a, b, y0, 1., z, P.L.DEPTH)
bow = lambda b: foam_prism(P.L, x1 + .025, b, 0., 1., 0., P.L.DEPTH)
data['flooded'] = {'as drawn': flooded(None, cases['full']), 'as drawn, empty': flooded(None, cases['empty']), 'as drawn, payload 150 mm aft': flooded(None, cases['aft']), 'as drawn, payload 150 mm forward': flooded(None, cases['forward'])}
data['foam_options'] = {k: flooded(f, cases['full']) for k, f in {
    'bow block and small side blocks (iteration 3)': bow(2.12) + foam_prism(P.L, .31, 1.19, .2055, .2505, .15, .28), 'side foam only from 200 mm above the keel': side(z=.20),
    'side foam, front half only': side(a=.8), 'side foam plus bow block': side() + bow(2.12)}.items()}
fl = data['flooded']['as drawn']
c('F9', 'pep', 'Buoyancy over weight with every compartment flooded, payload on', 'CAD solids: foam, ply, metal, packs; box interiors flooded', fl['ratio'], '-', '>= 1.25', fl['ratio'] - 1.25, fl['ratio'] >= 1.25, 'swamp test in the pool')
w = max(abs(s['trim']) for s in fl['states']) if fl['states'] else 90
c('F10', 'pep', 'Trim when swamped with payload', 'equilibrium of the CAD solids', w, 'deg', '<= 10', 10 - w, w <= 10, 'swamp test in the pool')
g = min((s['gm'] for s in fl['states']), default=0)
c('F10b', 'pep', 'Stable upright when swamped (GM)', 'equilibrium of the CAD solids', g, 'm', '>= 0.05', g - .05, g >= .05, 'swamp test in the pool')

# towing the swamped boat home: bluff-body drag of the flooded box against the tow eye rating
st = fl['states'][0]
im = P.L.DEPTH - np.mean([st['deck_stern'], st['deck_bow']])
data['tow_flooded'] = {vt: .5 * P.rho * .9 * P.L.BS * im * vt ** 2 for vt in (.5, 1.0, 1.5, 2.0)}

# ---------------------------------------------------------------- RoboBoat
B = Robo(31)
m, cg = B.mp['mass'], B.mp['cg'] * [1, 0, 1]
v = m / B.rho
rb = {}
rq = {}
for nm, body in (('intact', B.body()), ('intact, boxes flooded', B.body(boxes=False))):
    q = rq[nm] = body.gz_curve(v, cg, heels)
    t0 = body.trim_eq(0, v, cg, 0.)
    rb[nm] = dict(gm=body.levers(1, t0, v, cg)[0] / np.sin(np.radians(1)), trim=t0, sink=body.levers(0, t0, v, cg)[2], gz_max=np.nanmax(q[:, 1]), gz_max_at=q[np.nanargmax(q[:, 1]), 0], vanishing=vanishing(q))
I = rb['intact']
zw = I['sink'] - cg[0] * np.tan(np.radians(I['trim']))
A, h, _ = silhouette(B.parts, zw)
Af, hf, _ = silhouette(B.parts, zw, 0)
rb['wind'] = dict(area=A, height=h, area_front=Af, heel_10=wind_heel(rq['intact'], m, A, h + zw / 2, 10.), capsize_steady=limit_wind(rq['intact'], m, A, h + zw / 2),
                  capsize_gust=limit_wind(rq['intact'], m, A, h + zw / 2, gust=True))
c('F11', 'roboboat', 'Range of positive righting arm', 'free-trimming mesh hydrostatics', I['vanishing'], 'deg', '>= 60', I['vanishing'] - 60, I['vanishing'] >= 60, 'pull-down test')
c('F12', 'roboboat', 'Sudden beam gust that would capsize the boat', 'energy balance on the GZ curve, Cd 1.2, CAD side area', rb['wind']['capsize_gust'], 'm/s', '>= 25', rb['wind']['capsize_gust'] - 25, rb['wind']['capsize_gust'] >= 25, '')
rb['damage'] = {}
deck = np.array([[x, s * (B.L.SEP / 2 + .1), B.L.DEPTH] for x in (0, B.L.LOA) for s in (-1, 1)]) if hasattr(B.L, 'DEPTH') else None
for loss in (.1, .25, .5, .75, 1.0):
    body = B.body(port=1 - loss)
    st = []
    for a in ((0, 0),):
        try: st = body.equilibria(v, cg, [a])
        except Exception: st = []
    if st:
        he, tr = H.heel_trim(st[0][3])
        box_z = min(((vv @ st[0][3].T)[:, 2] - st[0][1]).min() for vv, f in B.boxes)
        rb['damage'][loss] = dict(heel=he, trim=tr, lowest_box_above_water=box_z)
    else: rb['damage'][loss] = None
for nm, (a, b_) in dict(bow_third=(2 / 3 * B.L.LOA, B.L.LOA), stern_third=(0, B.L.LOA / 3)).items():
    body = H.Body(B.cut('port', a, b_) + [B.stbd] + B.boxes)
    st = body.equilibria(v, cg, [(0, 0)])
    he, tr = H.heel_trim(st[0][3])
    rb['damage'][nm] = dict(heel=he, trim=tr, lowest_box_above_water=min(((vv @ st[0][3].T)[:, 2] - st[0][1]).min() for vv, f in B.boxes))
data['roboboat'] = rb
data['roboboat']['reserve'] = 2 * (B.body(boxes=False).vol / 2) / v
c('F13', 'roboboat', 'Foam-core hull buoyancy over weight, both hulls cracked and soaked', 'solid foam volume', data['roboboat']['reserve'], '-', '>= 1.25', data['roboboat']['reserve'] - 1.25, data['roboboat']['reserve'] >= 1.25, 'swamp test')
w = rb['damage'][.5]['lowest_box_above_water']
c('F14', 'roboboat', 'Electronics stay above water with half of one hull gone', 'equilibrium of the damaged hulls', w, 'm', '>= 0.02', w - .02, w >= .02, 'load one hull with an equal weight')

data['curves'] = {k: q[:, :6] for k, q in curves.items()}
data['curves_robo'] = rq
if __name__ == '__main__':
    import flood_figures
    import flood_report
    R.save(HERE, data)
    cad = [(p['verts'], p['faces']) for p in P.parts if p['group'] == 'foam']
    flood_figures.draw(P, data, curves, rq, (bow(2.12) + foam_prism(P.L, .31, 1.19, .2055, .2505, .15, .28), cad))
    flood_report.write(R, data)
    R.save(HERE, data)
    for k in ('checks', 'verification'):
        for r in R.d[k]: print({a: r[a] for a in r if a in ('id', 'claim', 'case', 'value', 'computed', 'expected', 'criterion', 'margin', 'pass')})
    print(json.dumps({k: data[k] for k in ('full', 'empty', 'offset', 'one block', 'aft', 'forward', 'wind', 'loose_water', 'flooded', 'foam_options', 'roboboat', 'gz30_convergence')}, indent=0, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))[:9000])
