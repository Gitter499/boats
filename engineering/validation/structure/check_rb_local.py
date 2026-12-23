"""RoboBoat local strength: foam hull segment with deck hardpoint and thruster mount (unit loads, reused by the frame check), printed pylon, log strike."""
import numpy as np
import cadquery as cq
from lib.common import *
from lib import materials as M
from lib.ccx import Deck, step_mesh, tri_load, tri_geom, mises, principal

P = Part('40_rb_local')
D, L = rb()
S, Y, Cm = D['structure'], D['layout'], D['components']
DZ = L.DEPTH * 1000
FOAM = dict(E=8.0, G=4.5, tau=.157, fc=.173, ft=.20)                            # 25 psi board from the bill of materials
SK = M.glass(406)                                                              # two layers of 6 oz
SKIN = dict(E=14000., nu=.3, t=SK[1], ft=110.)                                 # quasi-isotropic average of 0/90 cloth; hand lay-up strength
drop = Y['thruster_drop']
M_BOAT = 25.56                                                                  # kg with every printed part, mass_table() of roboboat/drawings/assembly.full(), 23 December
flat_at = lambda x: 2 * 1000 * (float(L.half_breadth(x)) - min(L.RB, float(L.half_breadth(x)) * .92, (L.DEPTH - float(L.keel(x))) * .6))
flat = {x: flat_at(x / 1000) for x in Y['thruster_x']}
pyl = dict(l=78., w=56., t=6., bx=29., by=18.)                                 # pylon base plate and screw places, RB-08 and pylon.py


INS = any('bottom hardpoint' in q for pr in S['allowed_overlap'] for q in pr)       # the drawing has plywood in the hull bottom under each pylon


def block(insert, top_w=110., x_sec=None, h=26., hr=9.):
    """Hull segment around one deck hardpoint and one pylon base. insert: (length, width, thickness) of a bottom hardpoint, or None."""
    import gmsh
    gmsh.initialize(['gmsh', '-nt', '1']); gmsh.option.setNumber('General.Terminal', 0)
    o = gmsh.model.occ
    sec = L.section(.6 * L.LOA if x_sec is None else x_sec) * 1000
    lift = sec[:, 1].min()
    sec[:, 1] -= lift                                                          # keel rocker removed: local z from the local keel
    dz = DZ - lift
    pts = [o.addPoint(-170, *q) for q in sec]
    ln = [o.addLine(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]
    face = o.addPlaneSurface([o.addCurveLoop(ln)])
    body = [e for e in o.extrude([(2, face)], 340, 0, 0) if e[0] == 3]
    top = o.addBox(-45 if top_w < 130 else -70, -top_w / 2, dz - 12, 90 if top_w < 130 else 140, top_w, 12)
    tools = [(3, top)] if top_w < 130 else o.intersect([(3, top)], o.copy(body))[0]
    ins = insert or (pyl['l'], 56., 12.)
    tools.append((3, o.addBox(-ins[0] / 2, -ins[1] / 2, 0, ins[0], ins[1], ins[2])))
    out, mp = o.fragment(body, tools)
    o.synchronize()
    vt, vb = [q[1] for q in mp[1]], [q[1] for q in mp[2]]
    vf = [q[1] for q in out if q[0] == 3 and q[1] not in vt + vb]
    ext = [s for _, s in gmsh.model.getEntities(2) if len(gmsh.model.getAdjacencies(2, s)[0]) == 1]
    skin = [s for s in ext if abs(gmsh.model.occ.getCenterOfMass(2, s)[0]) < 169]
    fs = []
    for z0, z1, bx, by in ((dz - 30, dz + 1, 60 if top_w < 130 else 85, 80), (-1, ins[2] + 18, ins[0] / 2 + 15, ins[1] / 2 + 15)):
        f = gmsh.model.mesh.field.add('Box')
        for k, w in dict(VIn=hr, VOut=h, XMin=-bx, XMax=bx, YMin=-by, YMax=by, ZMin=z0, ZMax=z1, Thickness=30).items():
            gmsh.model.mesh.field.setNumber(f, k, w)
        fs.append(f)
    m = gmsh.model.mesh.field.add('Min'); gmsh.model.mesh.field.setNumbers(m, 'FieldsList', fs); gmsh.model.mesh.field.setAsBackgroundMesh(m)
    gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary', 0); gmsh.option.setNumber('Mesh.Algorithm3D', 10)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    tag, X, _ = gmsh.model.mesh.getNodes()
    X = X.reshape(-1, 3)
    idx = np.zeros(int(tag.max()) + 1, int); idx[tag.astype(int)] = np.arange(len(tag))

    def els(dim, ents, typ, nn):
        c = []
        for e in ents:
            et, _, en = gmsh.model.mesh.getElements(dim, e)
            if typ in et:
                c.append(idx[en[list(et).index(typ)].astype(int)].reshape(-1, nn))
        return np.vstack(c)
    tet = lambda v: els(3, v, 11, 10)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
    r = dz, X, tet(vf), tet(vt), tet(vb), els(2, skin, 9, 6)
    gmsh.finalize()
    return r


UNIT = {'Fx': (100., 0, 0, 0, 0, 0), 'Fz': (0, 0, 100., 0, 0, 0), 'Mx': (0, 0, 0, 1e4, 0, 0), 'My': (0, 0, 0, 0, 1e4, 0)}


def patch_force(X, nodes, w, c):
    """Spread a six-component load over nodes (least-squares weights)."""
    r = X[nodes] - c
    B = np.zeros((6, 3 * len(nodes)))
    for i in range(3):
        B[i, i::3] = 1
    B[3, 1::3], B[3, 2::3] = -r[:, 2], r[:, 1]
    B[4, 0::3], B[4, 2::3] = r[:, 2], -r[:, 0]
    B[5, 0::3], B[5, 1::3] = -r[:, 1], r[:, 0]
    f = np.zeros_like(X)
    f[nodes] = (B.T @ np.linalg.solve(B @ B.T, w)).reshape(-1, 3)
    return f, B


def solve(insert, where, tag, top_w=110., x_sec=None, only=None, **mesh):
    dz, X, cf, ct, cb, sk = block(insert, top_w, x_sec, **mesh)
    dk = Deck(f'rb_{tag}').nodes(X)
    e = dk.elements(cf, 'C3D10', 'EF'); e = dk.elements(ct, 'C3D10', 'ET', e); e = dk.elements(cb, 'C3D10', 'EB', e); dk.elements(sk, 'S6', 'ES', e)
    dk.iso('FOAM', FOAM['E'], .3).iso('PLY', 4500., .3).iso('SKIN', SKIN['E'], SKIN['nu'])
    dk.add('*SOLID SECTION, ELSET=EF, MATERIAL=FOAM\n*SOLID SECTION, ELSET=ET, MATERIAL=PLY\n*SOLID SECTION, ELSET=EB, MATERIAL=' + ('PLY' if insert else 'FOAM') + f'\n*SHELL SECTION, ELSET=ES, MATERIAL=SKIN\n{SKIN["t"]:.5g}')
    dk.nset('FIX', np.where(np.abs(np.abs(X[:, 0]) - 170) < .01)[0]).add('*BOUNDARY\nFIX,1,3')
    if where == 'deck':
        n = np.where((X[:, 2] > dz - .01) & (np.abs(X[:, 0]) < 28) & (np.abs(X[:, 1]) < 18))[0]; c0 = np.array([0, 0, dz])
    else:
        n = np.where((X[:, 2] < .01) & (np.abs(X[:, 0]) <= pyl['l'] / 2 + .1) & (np.abs(X[:, 1]) <= 28.1))[0]; c0 = np.zeros(3)
    if not hasattr(solve, 'first'):
        solve.first = 1
        print('foam block nodes', len(X))
    cases = {k: UNIT[k] for k in only} if only else UNIT if where == 'deck' else {k: UNIT[k] for k in ('Fx', 'My')}
    for k, w in cases.items():
        f, B = patch_force(X, n, np.array(w), c0)
        dk.add('*STEP\n*STATIC\n*CLOAD, OP=NEW\n' + dk.forces(f) + '*NODE FILE, OUTPUT=2D\nU\n*EL FILE, OUTPUT=2D\nS\n*END STEP')
    dk.run()
    Xo, res = dk.frd()
    out = {}
    top = [45, 55, 6] if top_w < 130 else [70, 400, 6]
    fn = np.unique(cf)
    p = X[fn]
    # stresses are read 4 mm or more away from the insert corners (point singularities in a linear model)
    ins = insert or (pyl['l'], 56., 12.)
    d_top = np.max(np.abs(p - [0, 0, dz - 6]) - top, 1)
    d_bot = np.max(np.abs(p - [0, 0, ins[2] / 2]) - [ins[0] / 2, ins[1] / 2, ins[2] / 2], 1)
    ok = (d_top > 4) & (np.abs(p[:, 0]) < 150) & ((d_bot > 4) | (insert is None))
    for i, (k, w) in enumerate(cases.items()):
        U = res['DISP'][i][:len(X)]
        st = res['STRESS'][i]
        # corner strains -> foam stress from displacements (avoids averaging foam with ply and glass at shared nodes)
        q = X[cf[:, :4]]
        J = np.stack([q[:, j] - q[:, 0] for j in (1, 2, 3)], 1)
        gr = np.linalg.solve(J, np.stack([U[cf[:, j]] - U[cf[:, 0]] for j in (1, 2, 3)], 1))
        ep = .5 * (gr + gr.transpose(0, 2, 1))
        lam = FOAM['E'] * .3 / 1.3 / .4
        sg = lam * np.trace(ep, axis1=1, axis2=2)[:, None, None] * np.eye(3) + FOAM['E'] / 1.3 * ep
        ce = X[cf[:, :4]].mean(1)
        ev = np.linalg.eigvalsh(sg)
        dt = np.max(np.abs(ce - [0, 0, dz - 6]) - top, 1) > 3
        db = np.max(np.abs(ce - [0, 0, ins[2] / 2]) - [ins[0] / 2, ins[1] / 2, ins[2] / 2], 1) > 3
        kk = dt & db & (np.abs(ce[:, 0]) < 150)
        u_f = np.maximum.reduce([(ev[:, 2] - ev[:, 0]) / 2 / FOAM['tau'], ev[:, 2] / FOAM['ft'], -ev[:, 0] / FOAM['fc']])
        # skin membrane stress from the triangle corners
        t3 = sk[:, :3]
        a, b_, c_ = X[t3[:, 0]], X[t3[:, 1]], X[t3[:, 2]]
        e1 = b_ - a; l1 = np.linalg.norm(e1, axis=1)[:, None]; e1 = e1 / l1
        nn = np.cross(e1, c_ - a); A2 = np.linalg.norm(nn, axis=1)[:, None]; nn = nn / A2; e2 = np.cross(nn, e1)
        xl = np.stack([np.zeros(len(a)), l1[:, 0], ((c_ - a) * e1).sum(1)], 1); yl = np.stack([np.zeros(len(a)), np.zeros(len(a)), ((c_ - a) * e2).sum(1)], 1)
        D2 = xl[:, 1] * yl[:, 2]
        dNx = np.stack([-yl[:, 2], yl[:, 2], 0 * D2], 1) / D2[:, None]; dNy = np.stack([xl[:, 2] - xl[:, 1], -xl[:, 2], xl[:, 1]], 1) / D2[:, None]
        Ut = U[t3]
        ue, ve = (Ut * e1[:, None]).sum(2), (Ut * e2[:, None]).sum(2)
        ex, ey, gxy = (dNx * ue).sum(1), (dNy * ve).sum(1), (dNy * ue + dNx * ve).sum(1)
        c1 = SKIN['E'] / (1 - SKIN['nu'] ** 2)
        sx, sy, txy = c1 * (ex + SKIN['nu'] * ey), c1 * (ey + SKIN['nu'] * ex), SKIN['E'] / 2 / (1 + SKIN['nu']) * gxy
        s1 = np.abs((sx + sy) / 2) + np.hypot((sx - sy) / 2, txy)
        ks = np.abs(ce[:1, 0]).size and (np.abs(X[t3].mean(1)[:, 0]) < 150)
        f, B = patch_force(X, n, np.array(w), c0)
        rig = np.linalg.lstsq(B.T, U[n].ravel(), rcond=None)[0]
        j_ = 'Fx Fy Fz Mx My'.split().index(k)
        disp = rig[j_]
        g0 = np.quantile(u_f[kk], .9995)
        out.setdefault('_plot', {})[k] = (ce, u_f)
        out[k] = dict(foam=float(g0), skin=float(np.quantile(s1[ks], .999) / SKIN['ft']), stiff=float(w[j_] / disp))
        print(f"{tag:14s} {k}: foam use {out[k]['foam']:.3f} skin use {out[k]['skin']:.3f} stiffness {out[k]['stiff']:.3g}")

    return out


xf, xt = S['crossbeam_x_mm'][1] / 1000, Y['thruster_x'][1] / 1000              # forward stations are the narrow ones
R = dict(deck=solve(None, 'deck', 'deck', x_sec=xf), deck_full=solve(None, 'deck', 'deck_full', top_w=300., x_sec=xf),
         bottom_bare=solve(None, 'bottom', 'bottom_bare'), bottom_insert=solve((160., 62., 12.), 'bottom', 'bottom_ins', x_sec=xt))
fine = solve(None, 'deck', 'deck_fine', x_sec=xf, only=('Mx',), h=24., hr=6.5)
P.verify('Foam strength used at the hardpoint, 9 mm against 6.5 mm elements', 'finer mesh', R['deck']['Mx']['foam'], fine['Mx']['foam'], 20)
P.d['data']['unit'] = {k: {q: w for q, w in v.items() if q[0] != '_'} for k, v in R.items()}
P.d['data']['foam'], P.d['data']['skin'] = FOAM, SKIN
use = lambda r, F: max(sum(abs(f) / abs(UNIT[k][{'Fx': 0, 'Fz': 2, 'Mx': 3, 'My': 4}[k]]) * R[r][k][q] for k, f in F.items()) for q in ('foam', 'skin'))

# ---- pylon
Tf, Tr = D['propulsion']['thrust_fwd_n'], D['propulsion']['thrust_rev_n']
rd = Cm['thruster']['dia_mm'] / 2


PRT = ROOT / 'roboboat/drawings/printed/out'                                   # the files that are printed: RB-08, versions A and B are mirror images
PJ = json.loads((PRT / 'parts.json').read_text())
MATP = PJ['thruster_pylon_A']['material']
toe = np.radians(D['propulsion']['toe_deg'])
HAND = {'A': 1, 'B': -1}                                                        # thrust axis turned to port (A) or starboard (B), base square to the hull


def pylon(v, h_=6., hr=3.2):
    """100 N along the thrust axis, along the boat and across it, at the thruster axis; pylon held at its four M3 holes. Version A or B, straight from the STEP file."""
    st = RAW / f'pylon_{v}.step'                                                # the file lies base down on the print bed: turn it back on to the thruster axis
    cq.exporters.export(cq.importers.importStep(str(PRT / f'thruster_pylon_{v}.step')).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, drop)), str(st))
    ax = np.array([np.cos(toe), HAND[v] * np.sin(toe), 0])
    for k in (1, .95, .9, .85):                                                 # a slightly finer mesh when the mesher leaves a folded element
        try:
            x, c, tri = step_mesh(st, h_ * k, 'pylon', refine=[(0, 0, drop - 9, 30, hr * k)])
            assert abs(x[:, 2].max() - drop) < .05, 'part must have its origin on the thruster axis and its base at the drop height'
            dk = Deck('pylon').nodes(x)
            dk.elements(c, 'C3D10', 'E')
            dk.iso('PL', 1420., .38).add('*SOLID SECTION, ELSET=E, MATERIAL=PL')
            hole = np.min([np.hypot(x[:, 0] - q, x[:, 1] - w) for q in (-29, 29) for w in (-18, 18)], 0)
            dk.nset('FIX', np.where((hole < 5.5) & (x[:, 2] > drop - .01))[0]).add('*BOUNDARY\nFIX,1,3')
            sad = np.where(np.linalg.norm(np.cross(x, ax), axis=1) < rd + .5)[0]        # saddle that sits on the duct
            assert len(sad) > 40, 'saddle not found: is the strut turned the other way?'
            for w in ((*(100 * ax), 0, 0, 0), (100., 0, 0, 0, 0, 0), (0, 100., 0, 0, 0, 0)):
                f, _ = patch_force(x, sad, np.array(w), np.zeros(3))
                dk.add('*STEP\n*STATIC\n*CLOAD, OP=NEW\n' + dk.forces(f) + '*NODE FILE\nU\n*EL FILE\nS\n*END STEP')
            dk.run()
            break
        except RuntimeError as e:
            if 'jacobian' not in str(e): raise
    X, res = dk.frd()
    hole = np.min([np.hypot(X[:, 0] - q, X[:, 1] - w) for q in (-29, 29) for w in (-18, 18)], 0)
    far = (hole > 7) & (X[:, 2] > rd)
    out = {}
    for i, (n_, d_) in enumerate((('thrust', ax), ('along', np.array([1., 0, 0])), ('across', np.array([0, 1., 0])))):
        s_ = res['STRESS'][i]
        out[n_] = dict(s1=float(np.nanmax(np.abs(principal(s_))[far])), sz=float(np.nanmax(np.abs(s_[far, 2]))), u=float(np.nanmean(res['DISP'][i][sad] @ d_)))
    print('pylon', v, h_, len(x), out)
    return out, X, tri, res


pA, Xp, tri, res = pylon('A')
pF = pylon('A', 5., 2.5)[0]
pB = pylon('B')[0]
P.verify('Printed pylon A, peak stress under thrust, 3.2 mm against 2.5 mm elements', 'finer mesh', pA['thrust']['s1'], pF['thrust']['s1'], 20)
P.verify('Printed pylon B against its mirror image A, peak stress under thrust', 'pylon A, same mesh size', pB['thrust']['s1'], pA['thrust']['s1'], 15)
U_ = {n_: {q: max(p_[n_][q] for p_ in (pA, pF, pB)) for q in ('s1', 'sz', 'u')} for n_ in pA}      # the corner at the collar is sharp in the file, so the worst of the meshes is used
P.d['data']['pylon_unit'] = U_
Fr = Tr + Tf
brk = lambda u, m: 100 / max(u['s1'] / m['fy'], u['sz'] / m['fz'])               # N that breaks a sound print, no knock-down
fatg = lambda u, m, F: 2 * m['k'] * m['fat'] / (F / 100 * max(u['s1'], u['sz'] * m['fy'] / m['fz']))     # across the layers the fatigue strength falls like the strength
PT = 'pull test on one pylon to 120 N'
for nm, key, tag in (('PA6-CF wet', 'PA6-CF wet', ''), ('PA6-CF dry', 'PA6-CF dry', 'option: '), ('ASA', 'ASA', 'option: ')):
    m = M.PRINT[key]
    P.fos(f'{tag}pylon, forward to full reverse, {nm}', 'RoboBoat', f'thruster pylon as printed (RB-08, versions A and B) in {nm} holds a sudden full reversal', 'ccx C3D10 on the STEP files, thrust at the toe angle', Fr / 100 * U_['thrust']['s1'], m['k'] * brk(U_['thrust'], m) / Fr, 2.0, test=PT)
    P.fos(f'{tag}pylon fatigue, {nm}', 'RoboBoat', f'thruster pylon as printed (RB-08) in {nm} lives through a million thrust reversals', 'stress range against fatigue range, along and across the layers', Fr / 100 * U_['thrust']['s1'], fatg(U_['thrust'], m, Fr), 2.0, test='pull test after a season')

# ---- nylon screws: four M3 between pylon and pad. They part between two estimates: turning about the far screw row, or about the edge of the base
nylon = {'M3': 5.03, 'M4': 8.78, 'M5': 14.2}
fuse = {k: a * 60. * 2 * 2 * pyl['bx'] / drop for k, a in nylon.items()}
b_e = pyl['l'] / 2
fuse_hi = {k: a * 60. * 2 * ((b_e + pyl['bx']) + (b_e - pyl['bx']) ** 2 / (b_e + pyl['bx'])) / drop for k, a in nylon.items()}
wid = {k: a * 60. * 2 * 2 * pyl['by'] / drop for k, a in nylon.items()}
NS, NH = fuse['M3'], fuse_hi['M3']

# ---- log strike at 2 m/s, along the boat
b_ = R['bottom_insert']
m1 = 1 / (1 / (M_BOAT * 1.1) + (L.SEP / 2) ** 2 / D['hydro']['izz'])
mlog = 10.
mr = m1 * mlog / (m1 + mlog) / 1e3
lev = drop + max(float(L.keel(x / 1000)) * 1000 for x in Y['thruster_x'])      # thruster axis to the hull skin; the pads fill the gap under the rocker
strike = []
for n in ('PA6-CF wet', 'PA6-CF dry', 'ASA'):
    kp = 100 / U_['along']['u'] * M.PRINT[n]['E'] / 1420.
    kk = 1 / (1 / kp + lev ** 2 / b_['My']['stiff'] + 1 / b_['Fx']['stiff'])
    strike.append(dict(mat=n, k=float(kk), F=float(2000. * np.sqrt(kk * mr)), pylon_breaks_at=float(brk(U_['along'], M.PRINT[n]))))
S0 = strike[0]
Hs = {r: 1 / use(r, {'Fx': 1., 'My': float(lev)}) for r in ('bottom_bare', 'bottom_insert')}      # collision force at the thruster axis that uses the hull up
hb_ = Hs['bottom_insert' if INS else 'bottom_bare']
print('log strike', strike, 'hull holds', Hs, 'screws part at', NS, 'to', NH, 'sideways', wid['M3'])
DT, BT = 'drop-weight test on a spare pylon', 'pull one pylon to failure on a test block'
P.fos('log strike, 2 m/s, pylon', 'RoboBoat', 'thruster pylon stays on after hitting a 10 kg log at 2 m/s', 'energy balance with FEA stiffness', S0['F'], NS / S0['F'], 2.0, 'N', DT, 'elastic peak force against the nylon screws, wet PA6-CF')
P.fos('log strike, hull, nylon M3 screws', 'RoboBoat', 'hull bottom with its plywood hardpoint survives when a struck pylon comes off', 'hull segment FEA against the highest estimate of the screw strength', NH, hb_ / NH, 1.5, 'N', BT, f'screws part between {NS:.0f} and {NH:.0f} N; hull holds {hb_:.0f} N')
P.fos('log strike, pylon outlasts the nylon screws', 'RoboBoat', 'in a collision the nylon M3 screws part before the printed PA6-CF pylon does', 'pylon FEA against the highest estimate of the screw strength', NH, S0['pylon_breaks_at'] / NH, 1.0, 'N', BT, f"wet pylon breaks at {S0['pylon_breaks_at']:.0f} N")
P.fos('nylon M3 screws, full reversal', 'RoboBoat', 'nylon M3 screws hold a full thrust reversal', 'bolt group, lowest estimate, thrust along or across the boat', Fr, min(NS / (Fr * np.cos(toe)), 1 / (Fr * np.cos(toe) / NS + Fr * np.sin(toe) / wid['M3'])), 3.0, 'N', PT)
P.fos('option: ASA pylon outlasts the nylon screws', 'RoboBoat', 'the nylon screws part before an ASA pylon does', 'same', NH, strike[2]['pylon_breaks_at'] / NH, 1.0, 'N', BT)
P.fos('option: steel screws, hull in a log strike', 'RoboBoat', 'hull bottom survives when the pylon breaks instead of the screws', 'same', S0['pylon_breaks_at'], hb_ / S0['pylon_breaks_at'], 1.5, 'N', BT)
P.fos('option: no bottom hardpoint, hull in a log strike', 'RoboBoat', 'hull bottom without plywood survives when the nylon screws part', 'same', NH, Hs['bottom_bare'] / NH, 1.5, 'N', BT)
P.fos('thruster pull on the hull bottom, full reversal', 'RoboBoat', 'hull bottom holds the pylon in normal use', 'hull segment FEA', Fr, hb_ / Fr, 3.0, 'N', PT)
P.d['data'] |= dict(strike=strike, hull_holds=Hs, fuse=fuse, fuse_hi=fuse_hi)

# ---- pad under the pylon: 94 x 60 mm, square to the hull, glued to the glass, two no. 8 wood screws 13 mm either side of its middle, 12 mm of plywood to bite in (pylon_pad.py)
sig = lambda F: F * lev / (60. * 94 ** 2 / 6)                                   # glue line alone, linear pressure, tension edge
Wd = 108.25 * .60 ** 2 * 4.17 * 12.                                            # N: withdrawal of one no. 8 screw, Wood Handbook ch. 8 (from memory), plywood at 600 kg/m3
Ms = Wd * (60. + 34. ** 2 / 60.)                                               # screws alone, pad turning about its edge
P.fos('pylon pad glue line, full reversal', 'RoboBoat', 'RoboBoat pylon pad: glue line to the hull bottom alone holds a full thrust reversal', 'closed form, 0.5 MPa peel-limited plywood', sig(Fr), .5 / sig(Fr), 3.0, test=PT)
P.fos('pylon pad screws, struck pylon', 'RoboBoat', 'RoboBoat pylon pad: its two wood screws alone keep it on the hull when the nylon screws part in a collision', 'closed form, wood screw withdrawal', NH, Ms / (NH * lev), 1.5, 'N', BT, f'{Wd:.0f} N a screw; the glue comes on top')
base_y = 31 - pyl['by']                                                        # hardpoint 62 mm wide, base square to the hull
P.lim('pylon screws inside the 62 mm wide bottom hardpoint', 'RoboBoat', 'the four pylon screws stay two diameters (M3) inside the plywood edge', 'geometry, RB-08', base_y, 'mm', '>= 6 mm edge distance', base_y / 6 - 1, 'dry fit', 'base and pad square to the hull, only the strut is toed')
hb = 2000 * float(L.half_breadth(xf))
P.d['data'] |= dict(flat=flat, hull_width_at_hardpoint=hb)

# ball ramp: two single posts from the port rail, 5/8 x 0.058 in 6061 tube, no crossbar
import sys
sys.path.insert(0, str(ROOT / 'roboboat/cad'))
import build as CAD                                                            # noqa: E402
Yr, z2 = D['layout']['ball_ramp'], (CAD.DZ + CAD.E20 + 1) + 2 * CAD.E20 + 4
pth = CAD.ramp_path()
Lp = [float(np.hypot(D['structure']['rail_y_mm'] - Yr['lip'][1], np.interp(x_, pth[:, 0], pth[:, 1]) - 34 - z2)) for x_ in (1300., 1590.)]
do, di = 15.875, 15.875 - 2 * 1.473
It = np.pi / 64 * (do ** 4 - di ** 4)
mr = D['components']['ball_ramp']['mass_kg'] + 3 * .04
F_ = 3 * mr * G * .7                                                           # the tall post sits under the queue: 70 % of the load
s_ = F_ * Lp[0] / (It / (do / 2))
krp = 1 / (Lp[0] ** 3 / 3 / 69000 / It + Lp[0] ** 2 / 3e5)                      # with a printed foot of about 300 N m/rad (assumed)
fr_ = np.sqrt(krp * 1000 / (.7 * mr)) / 2 / np.pi
P.fos(('' if Yr['fitted'] else 'option: ') + 'ball ramp posts without a crossbar, 3 g sideways', 'RoboBoat', 'ball ramp stands on two single 5/8 in tubes without a crossbar', 'cantilever on the port rail, whole side load on the free end', s_, 240 / s_, 2.0, test='shake the loaded ramp by hand; 10 N sideways moves it under 5 mm',
      case=f'posts {Lp[0]:.0f} and {Lp[1]:.0f} mm, {F_:.0f} N; {10 / krp:.1f} mm for 10 N, sways at {fr_:.0f} Hz')
P.d['data']['ramp'] = dict(L=Lp, stress=s_, k=krp, f=fr_)

p = plt()
fig = p.figure(figsize=(12, 3.7))
M_pl = 50.
axs = []
for i, (r, c_, sc, (u_, v_), t) in enumerate((('deck', 'Mx', M_pl / 10, (1, 0), f'As drawn, {M_pl:.0f} N m roll'), ('deck_full', 'Mx', M_pl / 10, (1, 0), f'Full-width hardpoint, {M_pl:.0f} N m'),
                                              ('bottom_insert', 'My', NS * lev / 1e4, (0, 1), f'Bottom hardpoint, {NS:.0f} N strike'))):
    a = fig.add_axes([[.05, .22, .43][i], .14, [.15, .15, .22][i], .72]); axs.append(a)
    ce, uf = R[r]['_plot'][c_]
    k = np.abs(ce[:, v_]) < 12
    a.tripcolor(ce[k, u_], ce[k, 2], np.clip(uf[k] * sc, 0, 1), cmap=seqmap(), vmin=0, vmax=1, shading='flat')
    a.set_aspect('equal'); a.grid(False); a.set_xlabel('y [mm]' if u_ else 'x [mm]'); a.set_title(t, fontsize=9)
axs[0].set_ylabel('z [mm]')
cb = fig.colorbar(p.cm.ScalarMappable(cmap=seqmap(), norm=p.Normalize(0, 1)), cax=fig.add_axes([.67, .2, .01, .6])); cb.set_label('foam strength used'); cb.outline.set_visible(False)
ax = fig.add_axes([.74, .02, .22, .84], projection='3d')
vm = np.nan_to_num(mises(res['STRESS'][0])) * (Tr + Tf) / 100
fv = np.nanmean(vm[tri[:, :3]], 1)
pc = surf3d(ax, Xp, tri[:, :3], fv, np.nanquantile(fv, .995)); ax.view_init(-20, -50); ax.set_box_aspect(np.ptp(Xp, axis=0), zoom=1.1)
cb = fig.colorbar(pc, ax=ax, shrink=.6, pad=.04); cb.outline.set_visible(False); cb.set_label('von Mises [MPa]', fontsize=8)
ax.set_title('Pylon A as printed, full reversal', fontsize=9)
fig.savefig(FIGS / 'rb_local.png'); p.close(fig)
P.save()
