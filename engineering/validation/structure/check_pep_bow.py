"""PEP bow tow point: rope strop through a tube glassed across the bow block. Solid FEA of the block cut to the inside of the hull, plus the U-bolt it replaces."""
import pickle
import sys
import numpy as np
import cadquery as cq
from lib.common import *
from lib import materials as M, strut as ST
from lib.pep_hull import Hull, options
from lib.ccx import Deck, step_mesh, tri_load, tri_geom, principal
from lib.fem_beam import Beam, tube
sys.path.insert(0, str(ROOT / 'pep/cad'))
import build as CAD                                                            # noqa: E402  hull shape from the drawing model

P = Part('22_pep_bow')
D, L = pep()
F = 3 * D['mass_kg']['all_up'] * G
E_ = D['components']['bow_eye']
SPEC = dict(length=E_['block_mm'][0], width=E_['block_mm'][1], height=E_['block_mm'][2], tube_n=E_['tube_up_mm'], edge=E_['block_ahead_mm'], tube_od=E_['tube_od_mm'])       # mm; along the keel, up from the outside of the keel, tube axis up, tube axis to the front face
HARD = dict(E=9000., nu=.35)
# Design strengths [MPa]. Plywood: offcuts glued face to face, sheets upright and fore-and-aft, so the pull lies in the plane of the veneers; panel shear 0.8 x 6 (PROTA okoume 4 to 8), rolling shear 1.0 as elsewhere,
# tension at 45 degrees to the grain taken as twice the panel shear, bearing 0.8 x 0.11 rho d^-0.3 (Eurocode 5, plywood). Solid wood: grain along the keel, 0.8 x Wood Handbook birch and oak for shear and bearing;
# across the grain the Eurocode 5 characteristic value, because one drying crack decides it.
# Birch plywood: Handbook of Finnish Plywood, table 3-7 (12 mm: panel shear 9.5, planar shear 2.22 MPa characteristic), times 0.8.
PLYB = {'okoume': dict(tension=9., shear=4.8, roll=1.0, bear=.8 * .11 * 440 * 15.9 ** -.3), 'birch': dict(tension=15., shear=7.6, roll=M.ROLLING_BIRCH, bear=.8 * .11 * 630 * 15.9 ** -.3)}
SOLID = dict(perp=.6, shear=10., bear=20.)
SPLIT = .62                                                                    # share of the pull on the busier end of the tube: the strop slides, friction 0.3 round a quarter turn
CASES = {'straight ahead': (1, 0, 0), '30 degrees up': (.866, 0, .5), '30 degrees to the side': (.866, .5, 0)}


def frame():
    o, t, n = CAD.bow_frame()
    return np.array([o[0], 0, o[1]]), np.array([t[0], 0, t[1]]), np.array([n[0], 0, n[1]])


def block(s, h=8., shell=False):
    """Unit answers of the block: hull faces held, pull on the half of the tube bore at one end, x, z, and sideways on the whole bore.
    shell: the block sits in a patch of the real 4 mm skin that reaches 70 mm past it, the tube runs through the skin, and the patch is held at its cut edge."""
    o, t, n = frame()
    a = np.degrees(np.arctan2(t[2], t[0]))
    skin = CAD.PLY + .8
    ln, hg = s['length'], s['height']
    body = cq.Workplane('XY').box(ln, s['width'], hg, centered=(False, True, False)).translate((s['edge'] - ln, 0, 0)).rotate((0, 0, 0), (0, 1, 0), -a).translate(tuple(o))
    body = body.intersect(cq.Workplane(obj=CAD.hull_solid(skin, 2170)))
    if shell:
        big = cq.Workplane('XY').box(ln + 140, 200, hg + 80, centered=(False, True, False)).translate((s['edge'] - ln - 70, 0, -20)).rotate((0, 0, 0), (0, 1, 0), -a).translate(tuple(o))
        rim = cq.Workplane(obj=CAD.hull_solid(0., 2182)).cut(cq.Workplane(obj=CAD.hull_solid(skin, 2182))).intersect(big)
        body = body.union(rim)
    c = o + n * s['tube_n']
    body = body.cut(cq.Workplane('XZ', origin=(c[0], 100, c[2])).circle(s['tube_od'] / 2).extrude(200))
    st = RAW / 'bowblock.step'; cq.exporters.export(body, str(st))
    x, c10, tri = step_mesh(st, h, 'bowblock', refine=[(c[0], 0, c[2], 24, 4.)])
    ce, nn, A = tri_geom(x, tri)
    rad = np.hypot(ce[:, 0] - c[0], ce[:, 2] - c[2])
    bore = rad < s['tube_od'] / 2 + .2
    pl = np.abs(nn @ t) > .98                                                  # flat front and back ends
    top = (nn @ n > .95)
    glue = ~bore & ~pl & ~top & (np.abs(nn[:, 1]) > .3)
    if shell:
        q = (ce - o); u_, w_ = q @ t, q @ n
        glue = ~bore & ((u_ < s['edge'] - ln - 68) | (u_ > s['edge'] + 68) | (w_ > hg + 58) | (ce[:, 0] > 2180))
    yb = np.abs(ce[bore][:, 1]).max()
    dk = Deck('bowblock').nodes(x)
    dk.elements(c10, 'C3D10', 'E'); dk.iso('WOOD', HARD['E'], HARD['nu']).add('*SOLID SECTION, ELSET=E, MATERIAL=WOOD')
    held = np.unique(tri[glue]); dk.nset('FIX', held).add('*BOUNDARY\nFIX,1,3')
    U = {}
    for k, d, w in (('x', (1., 0, 0), lambda y: np.clip(y / yb, 0, 1)), ('z', (0, 0, 1.), lambda y: np.clip(y / yb, 0, 1)), ('-z', (0, 0, -1.), lambda y: np.clip(y / yb, 0, 1)), ('y', (0, 1., 0), None)):
        tr = np.zeros((len(tri), 3))
        if w is None:
            tr[bore] = np.array(d) / A[bore].sum()
        else:
            p_ = np.clip(nn[bore] @ -np.array(d) * -1, 0, None) * w(ce[bore][:, 1])       # cosine pressure on the side the rope pulls towards, growing to the end
            tr[bore] = nn[bore] * p_[:, None]
            tr[bore] /= abs((tr[bore] * A[bore][:, None]).sum(0) @ d)
            U['peak_' + k] = float(np.linalg.norm(tr[bore], axis=1).max())
        f = tri_load(x, tri, tr)
        dk.add('*STEP\n*STATIC\n*CLOAD, OP=NEW\n' + dk.forces(f) + '*NODE FILE, OUTPUT=2D\nU,RF\n*EL FILE, OUTPUT=2D\nS\n*END STEP')
        U['f_' + k] = f.sum(0)
    dk.run()
    X, res = dk.frd()
    for i, k in enumerate(('x', 'z', '-z', 'y')):
        U[k] = dict(S=res['STRESS'][i][:len(x)], R=(res.get('FORC') or res.get('RF'))[i][:len(x), :3])
    # glued faces, port and starboard: area, axes
    G_ = {}
    for sg in (1, -1):
        m_ = glue & (np.sign(ce[:, 1]) == sg)
        nrm = (nn[m_] * A[m_][:, None]).sum(0); nrm /= np.linalg.norm(nrm)
        a1 = np.cross([0, 1., 0], nrm); a1 /= np.linalg.norm(a1); a2 = np.cross(nrm, a1)
        cen = (ce[m_] * A[m_][:, None]).sum(0) / A[m_].sum()
        G_[sg] = dict(A=A[m_].sum(), n=nrm, a=(a1, a2), c=cen, ids=np.unique(tri[m_]), q=ce[m_], w=A[m_])
    # stress away from the glued faces' sharp edges, bore included
    d_h = np.array([np.inf] * len(x)); from scipy.spatial import cKDTree
    d_h = cKDTree(x[held]).query(x)[0]
    ok = d_h > 5
    if shell:                                                                  # wood of the block only: 1 mm or more inside the skin line
        io, sy = np.array([CAD.inner_z(abs(p[1]), p[0]) for p in x]), np.array([CAD.side_y(p[0], p[2], skin) for p in x])
        ok = (x[:, 2] > io + 2) & (np.abs(x[:, 1]) < sy - 2) & (np.abs((x - o) @ t - s['edge'] + ln / 2) < ln / 2 - 1) & ((x - o) @ n < hg + 1)
    return dict(U=U, x=x, glue=G_, ok=ok, yb=yb, vol=float(body.val().Volume()), centre=c, n_nodes=len(x), bore=np.unique(tri[bore]))


def answer(b, d, mean=True):
    """Factors for a 3 g pull along d. The strop pulls on both ends of the tube, SPLIT on the port end; the starboard answer comes from mirror symmetry."""
    d = np.array(d, float) * F
    mir = np.array([1, -1, 1.]); x = b['x']
    from scipy.spatial import cKDTree
    if 'mir' not in b:
        b['mir'] = cKDTree(x).query(x * mir)[1]
    zk = 'z' if d[2] >= 0 else '-z'
    U = b['U']
    port = d[0] * U['x']['S'] + abs(d[2]) * U[zk]['S']; Rp = d[0] * U['x']['R'] + abs(d[2]) * U[zk]['R']
    sm = np.array([1, 1, 1, -1, -1, 1.])                                       # xx yy zz xy yz zx under y -> -y
    S = SPLIT * port + (1 - SPLIT) * port[b['mir']] * sm + d[1] * U['y']['S']
    R = SPLIT * Rp + (1 - SPLIT) * Rp[b['mir']] * mir + d[1] * U['y']['R']
    if 'near' not in b:                                                        # wood strengths come from coupons, so stresses are averaged over balls of 12 mm: nodes of the block within 6 mm
        ii = np.where(b['ok'])[0]; b['ii'] = ii
        b['near'] = cKDTree(x[ii]).query_ball_point(x[ii], 6.)
    S_ = S[b['ii']]
    if mean:
        S_ = np.array([S_[q].mean(0) for q in b['near']])
    T3 = S_[:, [0, 3, 5, 3, 1, 4, 5, 4, 2]].reshape(-1, 3, 3)
    _, t, n = frame(); Q_ = np.array([t, [0, 1., 0], n])                       # along the keel, across, up
    T3 = np.einsum('ij,kjl,ml->kim', Q_, T3, Q_)
    pr = lambda i, j: ((T3[:, i, i] + T3[:, j, j]) / 2, np.hypot((T3[:, i, i] - T3[:, j, j]) / 2, T3[:, i, j]))
    c_, r_ = pr(0, 2); ten, she = (c_ + r_).max(), r_.max()                    # in the plane of the sheets
    rl = np.hypot(T3[:, 0, 1], T3[:, 1, 2]); roll = rl.max(); at = (x[b['ii'][rl.argmax()]] - b['centre']) @ np.array([t, [0, 1., 0], n]).T; peel = np.clip(T3[:, 1, 1], 0, None).max()
    c_, r_ = pr(1, 2); perp, along = (c_ + r_).max(), np.hypot(T3[:, 0, 1], T3[:, 0, 2]).max()
    bear = np.hypot(d[0] * U['peak_x'], abs(d[2]) * U['peak_' + zk]) * SPLIT * np.pi / 4      # on the projected width, as the strengths are given
    glue = []
    for g in b['glue'].values():
        r_, rr = R[g['ids']], x[g['ids']] - g['c']
        N, Mo = r_.sum(0), np.cross(rr, r_).sum(0)
        q = g['q'] - g['c']; s1, s2 = q @ g['a'][0], q @ g['a'][1]
        I1, I2 = (s1 ** 2 * g['w']).sum(), (s2 ** 2 * g['w']).sum()
        Fn = N @ g['n']; m1, m2 = Mo @ g['a'][0], Mo @ g['a'][1]; mt = Mo @ g['n']
        sig = Fn / g['A'] + m1 * s2 / I2 - m2 * s1 / I1
        v = N - Fn * g['n']
        tau = np.hypot(v @ g['a'][0] / g['A'] - mt * s2 / (I1 + I2), v @ g['a'][1] / g['A'] + mt * s1 / (I1 + I2))
        glue.append(float((np.clip(sig, 0, None) / .5 + tau / 1.0).max()))
    held = np.unique(np.concatenate([g['ids'] for g in b['glue'].values()]))
    q = dict(tension=ten, shear=she, roll=roll, peel=peel, perp=perp, bearing=bear, solid=1 / max(perp / SOLID['perp'], along / SOLID['shear']), glue=1 / max(glue), force=np.linalg.norm(R[held].sum(0)) / np.linalg.norm(d))
    for k, w in PLYB.items():
        q[k] = 1 / max(ten / w['tension'], she / w['shear'], roll / w['roll'])
        q[k + ' bearing'] = w['bear'] / bear
    return dict(at=np.round(at).tolist()) | {k: float(v) for k, v in q.items()}


if __name__ == '__main__':
    out = []
    for s in (dict(SPEC), {**SPEC, 'edge': 25.}):
        b, w = block(s), block(s, shell=True)
        with open(RAW / f"bow_{s['length']:.0f}_{s['height']:.0f}_{s['edge']:.0f}.pkl", 'wb') as fh:
            pickle.dump((b, w), fh)
        r, rw, r0, rw0 = ({k: answer(q, d, mn) for k, d in CASES.items()} for q, mn in ((b, True), (w, True), (b, False), (w, False)))
        lo = {f'{a} {n}': min(v[a] for v in q.values()) for n, q in (('rigid', r), ('skin', rw), ('rigid, point', r0), ('skin, point', rw0)) for a in ('okoume', 'birch', 'solid')}
        lo |= dict(bearing=min(v['okoume bearing'] for v in r.values()), glue=min(v['glue'] for v in r.values()))
        ga = sum(g['A'] for g in b['glue'].values())
        out.append(dict(spec=s, block_in_rigid_hull=r, block_in_skin=rw, lowest=lo, glue_area=ga, tube_len=2 * w['yb'], mass=b['vol'] * 680e-9, nodes=[b['n_nodes'], w['n_nodes']]))
        print({k: s[k] for k in ('length', 'height', 'tube_n', 'edge')}, 'glue cm2', round(ga / 100, 1), 'tube', round(2 * w['yb']), 'mm', {k: round(v, 2) for k, v in lo.items()}, f"{out[-1]['mass']:.3f} kg", flush=True)
        for nm, q in (('rigid', r), ('skin', rw)):
            for k, v in q.items():
                print('     ', nm, k, {q: (round(w_, 2) if not isinstance(w_, list) else w_) for q, w_ in v.items()}, flush=True)
    P.d['data']['bow'] = out
    a, e25 = (q['lowest'] for q in out)
    sp_ = f"block {SPEC['length']:.0f} x {SPEC['height']:.0f} mm {SPEC['width']:.0f} mm wide in the V, tube {SPEC['edge']:.0f} mm behind its front face, {F:.0f} N"
    FM, TP, W = 'ccx C3D10 of block, tube hole and hull skin; worst of ahead, 30 degrees up and 30 degrees sideways', 'pull the tow ring to 1250 N once, straight ahead, hull held at the rudder bracket', 'stress averaged over 12 mm'
    g = lambda q, m_: min(q[m_ + ' rigid'], q[m_ + ' skin'])
    P.fos('bow tube: birch block, 3 g tow', 'PEP', 'birch plywood bow block round the tow tube holds a 3 g tow', FM + ', ' + W, 100 / g(a, 'birch'), g(a, 'birch'), 3.0, '% of strength', TP, sp_)
    P.fos('bow tube: tube bearing in the block', 'PEP', 'the tow tube does not crush the plywood of the bow block at 3 g', FM, 100 / a['bearing'], a['bearing'], 3.0, '% of strength', TP, sp_)
    P.fos('bow tube: glue between block and bottom panels', 'PEP', 'the bow block stays glued to both bottom panels in a 3 g tow', 'reactions from the solid FEA as an even and a bending share, 1.0 MPa shear, 0.5 MPa pull', 100 / a['glue'], a['glue'], 3.0, '% of strength', TP, sp_ + f", {out[0]['glue_area'] / 100:.0f} cm2 in all")
    P.fos('option: bow block from okoume offcuts, 3 g tow', 'PEP', 'bow block glued up from okoume plywood holds a 3 g tow', FM + ', ' + W, 100 / g(a, 'okoume'), g(a, 'okoume'), 3.0, '% of strength', TP)
    P.fos('option: bow block from solid hardwood, 3 g tow', 'PEP', 'bow block cut from solid hardwood holds a 3 g tow without splitting', FM + ', ' + W + ', 0.6 MPa across the grain (Eurocode 5)', 100 / g(a, 'solid'), g(a, 'solid'), 3.0, '% of strength', TP)
    P.fos('option: tow tube 25 mm from the front of the block, 3 g tow', 'PEP', 'tow tube only 25 mm behind the front face of the birch block holds a 3 g tow', FM + ', ' + W, 100 / g(e25, 'birch'), g(e25, 'birch'), 3.0, '% of strength', TP)
    # the 3/8 in U-bolt that was drawn first: 20 mm straight, then a half circle
    b, sec, rr, n_ = Beam(), tube(193e3, 74e3, 7.9e-9, 9.525), 30.16, []
    for q in [(-rr, 0.), (-rr, -20.)] + [(-rr * np.cos(w), -20 - rr * np.sin(w)) for w in np.linspace(0, np.pi, 25)[1:]] + [(rr, 0.)]:
        n_.append(b.node(q[0], 0, q[1]))
    for i, j in zip(n_[:-1], n_[1:]):
        b.line(i, j, 1, sec, up=(0, 1, 0))
    b.build()
    _, t, n = frame(); k = min(n_, key=lambda i: b.X[i][2]); lo = 9.
    for d in CASES.values():
        d = np.array(d, float) * F
        f = np.zeros(6 * len(b.X)); f[6 * k:6 * k + 3] = d @ t, d[1], d @ n
        q = b.forces(b.solve(f, np.r_[6 * n_[0] + np.arange(6), 6 * n_[-1] + np.arange(6)]))
        s_ = max(np.hypot(abs(w[j]) / (np.pi / 4 * 9.525 ** 2) + np.hypot(w[j + 4], w[j + 5]) * 32 / np.pi / 9.525 ** 3, np.sqrt(3) * abs(w[j + 3]) * 16 / np.pi / 9.525 ** 3) for w in q for j in (0, 6))
        lo = min(lo, 205 / s_)
    P.fos('option: 3/8 in U-bolt as bow eye, 3 g tow', 'PEP', '3/8 in 304 U-bolt standing 50 mm proud of the bow holds a 3 g tow without bending', 'beam FEA', 205 / lo, lo, 3.0, test=TP, case=f'{F:.0f} N')
    P.note('Bow block: the solid model shows about 1 MPa pulling the block off the skin at the edge of its glue line, where linear stress has no clear limit. Fillets and glass over the block, and the pull test, have to cover it.')
    # ================================================================== proof test of the tow point: hull held by the rudder bracket, straight pull
    FP = 1250.
    sp__, KN, o0 = ST.spec(D), ST.knees(D), options(D)
    H = Hull(D, L, options(D, knees=(KN['y'], o0['floor'][0][0], KN['x1'], KN['h'], KN['t'])), h=20., hb=12.)
    ST.slotted(H, sp__); ST.corner(H, D); ST.foot(H, D, sp__); H.sh.assemble()
    ex, ez = D['layout']['bow_eye']; be_ = D['components']['bow_eye']
    blk = H.near('bottom', (ex + be_['block_ahead_mm'] - be_['block_mm'][0] - 5, ex + be_['block_ahead_mm'] + 15))
    z0, z1 = D['layout']['rudder'][2] + 5, D['layout']['rudder'][2] + 115
    tr_ = H.near('transom', (-1, 1), (-37, 37), (z0 - 5, z1 + 7))
    dv = np.array([ex, 0, ez - (z0 + z1) / 2]); dv /= np.linalg.norm(dv)          # rope, ring and strap in one line
    f = np.zeros(H.sh.nn * 6); H.spread(f, blk, (ex, 0, ez), FP * dv); H.spread(f, tr_, (0, 0, (z0 + z1) / 2), -FP * dv)
    u = H.solve_free(H.relief(f, H.equipment())[0]); c_ = H.sh.c
    H.no_shear = (c_[:, 0] < 1) & (np.abs(c_[:, 1]) < 35) & (c_[:, 2] > z0) & (c_[:, 2] < z1)
    r_ = {n: q for n, q in H.evaluate(u)[0].items() if not n.startswith('slot')}   # the cut-out stands in for the tang slots, it is no material
    H.no_shear = None
    w_ = max(r_, key=lambda n: max(r_[n]['u'], r_[n]['shear'])); q_ = max(r_[w_]['u'], r_[w_]['shear'])
    U = u.reshape(-1, 6)
    P.d['data']['proof'] = dict(F=FP, block_move=float(U[blk, 0].mean() - U[H.near('bottom', (1600, 1640)), 0].mean()), bend=1 / max(q['u'] for q in r_.values()))
    print('proof', P.d['data']['proof'], w_)
    P.fos('tow proof test, 1250 N straight ahead, hull held by the rudder bracket', 'PEP', 'the hull holds a 1250 N pull on the tow ring while a strap on the rudder bracket holds it back', 'whole-hull shell FEA', FP, 1 / q_, 2.0, 'N', 'the proof test itself', f'worst in {w_}')
    P.save()
