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
flat_at = lambda x: 2 * 1000 * (float(L.half_breadth(x)) - min(L.RB, float(L.half_breadth(x)) * .92, (L.DEPTH - float(L.keel(x))) * .6))
flat = {x: flat_at(x / 1000) for x in Y['thruster_x']}
pyl = dict(l=78., w=56., t=6., bx=29., by=18.)                                 # pylon base plate from roboboat/cad/build.py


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
h = drop - rd + 6


def pylon(tb, collar):
    """Unit-load FEA of the printed pylon: base plate thickness tb, optional collar (extra radius, height) where the strut meets the base."""
    base = cq.Workplane('XY').box(pyl['l'], pyl['w'], tb).edges('|Z').fillet(10).translate((0, 0, drop - tb / 2))
    p_ = base.union(cq.Workplane('XY').ellipse(24, 8).extrude(max(h, 4)).translate((0, 0, rd - 4)))
    if collar:
        e, hh = collar
        p_ = p_.union(cq.Workplane('XY', origin=(0, 0, drop - tb - hh)).ellipse(24, 8).workplane(offset=hh).ellipse(24 + e, 8 + e).loft())
    for x in (-29, 29):
        for y in (-18, 18):
            p_ = p_.cut(cq.Workplane('XY', origin=(x, y, drop - 40)).circle(2.7).extrude(60)).cut(cq.Workplane('XY', origin=(x, y, drop - tb - 20)).circle(5.5).extrude(20))
    st = RAW / 'pylon.step'
    cq.exporters.export(p_, str(st))
    x, c, tri = step_mesh(st, 6., 'pylon', refine=[(0, 0, drop - tb - 1, 24, 3.2)])
    dk = Deck('pylon').nodes(x)
    dk.elements(c, 'C3D10', 'E')
    dk.iso('PL', 1420., .38).add('*SOLID SECTION, ELSET=E, MATERIAL=PL')
    hol = np.zeros(len(x), bool)
    for q in (-29, 29):
        for w in (-18, 18):
            hol |= np.hypot(x[:, 0] - q, x[:, 1] - w) < 5.5
    dk.nset('FIX', np.where(hol & (x[:, 2] > drop - .01))[0]).add('*BOUNDARY\nFIX,1,3')
    bot = np.where(x[:, 2] < rd - 4 + 2.5)[0]
    for w in ((100., 0, 0, 0, 0, 0), (0, 100., 0, 0, 0, 0)):
        f, _ = patch_force(x, bot, np.array(w), np.array([0, 0, 0.]))
        dk.add('*STEP\n*STATIC\n*CLOAD, OP=NEW\n' + dk.forces(f) + '*NODE FILE\nU\n*EL FILE\nS\n*END STEP')
    dk.run()
    X, res = dk.frd()
    far = (~(np.min([np.hypot(X[:, 0] - q, X[:, 1] - w) for q in (-29, 29) for w in (-18, 18)], 0) < 7)) & (X[:, 2] > rd)
    pu = []
    for i in range(2):
        s_ = res['STRESS'][i]
        pu.append(dict(s1=float(np.nanmax(principal(s_).max(1)[far])), sz=float(np.nanmax(s_[far, 2])), u=float(np.nanmean(np.abs(res['DISP'][i][bot, i])))))
    # equilibrium of the solution: moment carried through the base joint against force x lever
    return pu, X, tri, res


pu, X, tri, res = pylon(6., None)
pu2, X2, tri2, res2 = pylon(8., (7., 7.))
print('pylon with 8 mm base and collar', pu2)
print('pylon per 100 N', pu)
P.d['data']['pylon_unit'], P.d['data']['pylon_unit_fixed'] = pu, pu2
fu = Tf * 1.0
pf = lambda F, u, m: 1 / (F / 100 * max(u[0]['s1'] / m['fy'], u[0]['sz'] / m['fz']) / m['k'])
for nm, u_, tg in (('PETG', pu, ''), ('ASA', pu, ''), ('PA6-CF wet', pu, ''), ('PA6-CF wet', pu2, ', recommended 8 mm base with collar')):
    m = M.PRINT[nm]
    nm += tg
    f = pf(Tr + Tf, u_, m)
    P.fos(f'pylon, forward to full reverse, {nm}', 'RoboBoat', 'printed pylon holds a sudden reversal', 'ccx C3D10', (Tr + Tf) / 100 * u_[0]['sz'], f, 2.0, test='pull test on one pylon to 120 N')
    rng = (Tr + Tf) / 100 * u_[0]['s1']
    P.fos(f'pylon fatigue, {nm}', 'RoboBoat', 'pylon lives through 1e6 thrust reversals', 'stress range against fatigue range', rng, 2 * m['fat'] * m['k'] / rng, 2.0, test='pull test after a season')

# ---- log strike at 2 m/s
b_ = R['bottom_insert']
m1 = 1 / (1 / (D['mass_kg'] * 1.1) + (L.SEP / 2) ** 2 / D['hydro']['izz'])
mlog = 10.
mr = m1 * mlog / (m1 + mlog) / 1e3
k_p = {n: 100 / pu[0]['u'] * M.PRINT[n]['E'] / 1420. for n in ('ASA', 'PA6-CF wet')}
strike = []
for n, kp in k_p.items():
    kk = 1 / (1 / kp + drop ** 2 / b_['My']['stiff'] + 1 / b_['Fx']['stiff'])
    F = 2000. * np.sqrt(kk * mr)
    strike.append(dict(mat=n, k=float(kk), F=float(F), pylon_breaks_at=float(100 / max(pu[0]['s1'] / M.PRINT[n]['fy'], pu[0]['sz'] / M.PRINT[n]['fz']))))
brk2 = float(100 / max(pu2[0]['s1'] / M.PRINT['PA6-CF wet']['fy'], pu2[0]['sz'] / M.PRINT['PA6-CF wet']['fz']))
P.d['data']['pylon_fixed_breaks_at'] = brk2
Fel = strike[0]['F']
Hs = {r: 1 / use(r, {'Fx': 1., 'My': float(drop)}) for r in ('bottom_bare', 'bottom_insert')}      # collision force at the thruster axis that uses the hull up
print('log strike', strike, 'hull holds', Hs)
P.fos('log strike, 2 m/s, pylon', 'RoboBoat', 'pylon survives a 10 kg log at 2 m/s', 'energy balance with FEA stiffness', Fel, strike[0]['pylon_breaks_at'] / Fel, 2.0, 'N', 'drop-weight test on a spare pylon', 'elastic peak force; ASA')
P.fos('log strike, hull as drawn', 'RoboBoat', 'hull bottom survives when the pylon is what breaks', 'hull segment FEA', strike[0]['pylon_breaks_at'], Hs['bottom_bare'] / strike[0]['pylon_breaks_at'], 1.5, 'N', 'pull one pylon to failure on a test block', 'bolts straight into foam; load is the unknocked ASA breaking load')
nylon = {'M3': 5.03, 'M4': 8.78, 'M5': 14.2}
fuse = {k: a * 60. * 2 * 2 * pyl['bx'] / drop for k, a in nylon.items()}
P.d['data'] |= dict(strike=strike, hull_holds=Hs, fuse=fuse)
print('nylon screw fuse', fuse, 'strengthened pylon breaks at', brk2)
pick = max((k for k in fuse if Hs['bottom_insert'] / fuse[k] >= 1.5), key=lambda k: fuse[k], default='M3')
P.fos(f'recommended: nylon {pick} screws + 160 x 62 x 12 mm bottom hardpoint', 'RoboBoat', 'screws part before the hull is damaged', 'hull segment FEA against screw strength', fuse[pick], Hs['bottom_insert'] / fuse[pick], 1.5, 'N', 'pull one pylon to failure on a test block', 'nylon 60 MPa')
P.fos(f'recommended: nylon {pick} screws, full reversal', 'RoboBoat', 'screws hold normal thrust', 'bolt group', Tf + Tr, fuse[pick] / (Tf + Tr), 3.0, 'N', 'pull test at 120 N')
P.fos('thruster pull on the bare foam bottom, full reversal', 'RoboBoat', 'hull bottom holds the pylon in normal use', 'hull segment FEA', Tf + Tr, Hs['bottom_bare'] / (Tf + Tr), 3.0, 'N', 'pull test at 120 N')
P.fos('recommended: PA6-CF pylon outlasts the screws', 'RoboBoat', 'the nylon screws are the fuse, not the pylon', 'pylon FEA against screw strength', fuse[pick], brk2 / fuse[pick], 1.0, 'N', 'pull one pylon to failure on a test block', f'pylon breaks at about {brk2:.0f} N')
P.fos('recommended: hull with bottom hardpoint if the pylon breaks instead', 'RoboBoat', 'hull bottom survives when the pylon is what breaks', 'hull segment FEA', brk2, Hs['bottom_insert'] / brk2, 1.5, 'N', 'pull one pylon to failure on a test block')
ang = np.radians(D['propulsion']['toe_deg'])
wid = 2 * (pyl['by'] * np.cos(ang) + pyl['bx'] * np.sin(ang)) + 5.4
bw = pyl['l'] * np.sin(ang) + pyl['w'] * np.cos(ang)
for x, w in flat.items():
    P.lim(f'pylon base on the flat of the bottom, x = {x} mm', 'RoboBoat', 'pylon base sits on the flat between the bilge radii', 'geometry', bw, 'mm', f'<= {w:.0f} mm flat width', w / bw - 1, 'dry fit', f'base is toed {np.degrees(ang):.0f} deg; bolt holes span {wid:.0f} mm')
hb = 2000 * float(L.half_breadth(xf))
P.d['data'] |= dict(flat=flat, hull_width_at_hardpoint=hb)

p = plt()
fig = p.figure(figsize=(12, 3.7))
M_pl = 50.
axs = []
for i, (r, c_, sc, (u_, v_), t) in enumerate((('deck', 'Mx', M_pl / 10, (1, 0), f'As drawn, {M_pl:.0f} N m roll'), ('deck_full', 'Mx', M_pl / 10, (1, 0), f'Full-width hardpoint, {M_pl:.0f} N m'),
                                              ('bottom_insert', 'My', fuse[pick] * drop / 1e4, (0, 1), f'Bottom hardpoint, {fuse[pick]:.0f} N strike'))):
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
pc = surf3d(ax, X * [1, 1, 1], tri[:, :3], fv, np.nanquantile(fv, .995)); ax.view_init(-20, -50); ax.set_box_aspect(np.ptp(X, axis=0), zoom=1.1)
cb = fig.colorbar(pc, ax=ax, shrink=.6, pad=.04); cb.outline.set_visible(False); cb.set_label('von Mises [MPa]', fontsize=8)
ax.set_title('Pylon, full reversal', fontsize=9)
fig.savefig(FIGS / 'rb_local.png'); p.close(fig)
P.save()
