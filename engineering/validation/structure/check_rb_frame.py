"""RoboBoat frame: 3-D beam model of extrusions, joints, hardpoints and hulls. Racking, one-corner lift, dock impact, thrust, tow, mast modes, extrusion trade."""
import numpy as np
from lib.common import *
from lib import materials as M, profiles as PR
from lib.fem_beam import Beam, tube, rect
from lib import slip as SL

P = Part('41_rb_frame')
D, L = rb()
S, Y, Cm = D['structure'], D['layout'], D['components']
RAMP = bool(Y['ball_ramp']['fitted'])
BUILT = {False: 25.56, True: 26.14}                                             # kg with every printed part, without and with the optional ball ramp: mass_table() of roboboat/drawings/assembly.full(), 23 December
CGX = {False: 796.3, True: 808.5}                                               # mm from the transom, same source
m_all = BUILT[RAMP]
W = m_all * G
DZ, sep = L.DEPTH * 1000, L.SEP * 500
sec20, sec40 = PR.section('2020'), None
J20 = sec20['J']
P.verify('T-slot 2020 pixel section: second moment of area', 'published 0.67 to 0.74 cm4 (two makers)', sec20['Ix'] / 1e4, .705, 12)
LOC = json.loads((PARTS / '40_rb_local.json').read_text())['data']['unit']   # stiffness and strength use per unit load, hull segment FEA
AL_X = dict(fy=145.)                                                           # 6063-T5 typical yield; the EXM listing does not name the alloy
K_JOINT = 1.0e6                                                                # N mm/rad per bracketed T-slot joint


EXTRA = {}                                                                      # set below: what the drawings weigh more than the component list, and where, so that mass and centre of gravity are right
P.verify('Rail joint, two brackets, yaw moment at first slip, elastic share-out', 'even pressure on both beam legs, closed form', SL.margin([0, 0, 0], [0, 0, 1.]) / 1e3, 2 * SL.MU * SL.PRE * np.mean([np.hypot(a, 20 + c) for a in (-SL.PAD, SL.PAD) for c in (-SL.PAD, SL.PAD)]) / 1e3, 10)
NEW = 'hardpoint_l_mm' in S                                                     # 20x40 beams, full-width hardpoints, tow U-bolts on the beams, four mast legs
TOW_Y = Y.get('tow_eye_y')


def sec(kind):
    if kind == '2020':
        return PR.beam_sec('2020', s=sec20)
    s = PR.beam_sec('2040', up='edge', s=dict(J=2 * J20, tmax=sec20['tmax']))
    return s


def model(cross='2020', rail='2020', hp='deck', xbeam=None, brace=False, mast='A', mast_d=(16., 12.), k_foam=1.0, brk=(2, 3), ramp=RAMP):
    """brk: corner brackets at each aft and each forward rail joint; RB-06 has 2 and 3."""
    b = Beam()
    b.loc = LOC[hp]
    xb = xbeam or S['crossbeam_x_mm']
    r0, r1 = S['rail_x_mm']
    ry, half = S['rail_y_mm'], S['crossbeam_len_mm'] / 2
    hc = 40. if cross == '2040' else 20.
    zc = DZ + 1 + hc / 2
    zr = zc + hc / 2 + 10
    sc, sr = sec(cross), sec(rail)
    stiff = rect(2e5, 7.7e4, 1e-15, 40, 40)
    g, tg, _ = M.glass(406)
    A_, per = L.B * 1000 * DZ, 2 * (L.B * 1000 + DZ)
    h_, b_ = DZ, L.B * 1000
    foam = S['foam_density'] * 1e-12
    hull = dict(E=g['E1'], G=g['G12'], rho=(foam * A_ + S['skin_kg_per_hull'] / 1e3 / (L.LOA * 1000)) / (per * tg), A=per * tg, Iy=tg * (b_ * h_ ** 2 / 2 + h_ ** 3 / 6), Iz=tg * (h_ * b_ ** 2 / 2 + b_ ** 3 / 6),
                J=4 * A_ ** 2 * tg / per, c=h_ / 2, ks=.5)
    N = dict(hull={}, cross=[], rail=[], joint=[], hard=[])
    ends = {}
    for s, side in ((1, 'port'), (-1, 'stbd')):
        xs = sorted({0., *xb, *[float(q) for q in Y['thruster_x']], L.LOA * 1000})
        ids = [b.node(x, s * sep, DZ / 2) for x in xs]
        for i, j in zip(ids[:-1], ids[1:]):
            ln = b.line(i, j, max(1, int((b.X[j][0] - b.X[i][0]) / 120)), hull, tag='hull')
        N['hull'][side] = dict(zip(xs, ids))
        for x in Y['thruster_x']:
            b.mass(N['hull'][side][float(x)], (Cm['thruster']['mass_kg'] + Cm['thruster_mount']['mass_kg']) / 1e3, (2., 2., 2.))
    cs = {}
    for x in xb:
        pts = sorted({-half, -sep, -ry, ry, sep, half, *((-TOW_Y, TOW_Y) if TOW_Y else ())})
        ids = [b.node(x, y, zc) for y in pts]
        for i, j in zip(ids[:-1], ids[1:]):
            b.line(i, j, max(1, int((b.X[j][1] - b.X[i][1]) / 40)), sc, tag='cross')
        cs[x] = dict(zip(pts, ids))
        for ex_, ey_ in Y.get('esc', []):                                       # speed controllers sit on the crossbeams near the hulls
            if abs(ex_ - x) < 60:
                for q in (-sep, sep):
                    b.mass(cs[x][q], Cm['esc']['mass_kg'] / 1e3)
        for s, side in ((1, 'port'), (-1, 'stbd')):
            top = b.node(x, s * sep, zc)
            b.line(N['hull'][side][x], top, 1, stiff, tag='link')
            kx, kz, krx, kry = (b.loc[q]['stiff'] * k_foam for q in ('Fx', 'Fz', 'Mx', 'My'))
            b.spring(cs[x][s * sep], top, [kx, kx, kz, krx, kry, 2 * krx])
            N['hard'].append((cs[x][s * sep], top, (kx, kz, krx, kry), f'{side} x={x:.0f}'))
    N['eye'] = {(q, x): cs[x][s * TOW_Y] for s, q in ((1, 'port'), (-1, 'stbd')) for x in xb} if TOW_Y else {}
    rl = {}
    eq = [(Y['case'][0], Cm['case']['mass_kg']), (Y['battery_box'][0], Cm['battery_box']['mass_kg']), (Y['pump'][0], Cm['pump']['mass_kg']), *([(Y['ball_ramp']['lip'][0] - 340, Cm['ball_ramp']['mass_kg'] + .12)] if ramp else []),
          (min(L.LOA * 500 + D['payload']['nozzle_x'] * 1000, r1), Cm['nozzle']['mass_kg']), (Y['gnss'][0], Cm['gnss']['mass_kg'] + Cm['light']['mass_kg'] + Cm['mast']['mass_kg'] / 3), (Y['estop'][0], Cm['estop']['mass_kg'])]
    for x in np.linspace(r0 + 30, r1 - 30, 7):
        eq.append((x, (.95 + Cm['wiring']['mass_kg'] + Cm['tow_harness']['mass_kg']) / 7))
    if ramp in EXTRA:
        eq.append((EXTRA[ramp][1], EXTRA[ramp][0]))
    for s in (-1, 1):
        xs = sorted({float(r0), float(r1), *map(float, xb), float(Y['camera'][0]), *[float(e[0]) for e in eq]})
        ids = [b.node(x, s * ry, zr) for x in xs]
        for i, j in zip(ids[:-1], ids[1:]):
            b.line(i, j, max(1, int((b.X[j][0] - b.X[i][0]) / 60)), sr, tag='rail')
        rl[s] = dict(zip(xs, ids))
        for x in xb:
            t = b.node(x, s * ry, zr)
            b.line(cs[x][s * ry], t, 1, stiff, tag='link')
            b3 = brk[int(x == max(xb))] if NEW else 2; kj = K_JOINT * b3 / 2
            b.spring(rl[s][float(x)], t, [2e4, 2e4, 2e4, kj, kj, kj])
            N['joint'].append((rl[s][float(x)], t, f'{"port" if s > 0 else "stbd"} x={x:.0f}', kj, b3))
        for x, m in eq:
            b.mass(rl[s][float(x)], m / 2e3)
    if brace:                                                                   # flat diagonals between the rails, bolted at the crossbeams
        fl = rect(69000., 26000., 2.7e-9, 20, 3)
        b.line(rl[-1][float(xb[0])], rl[1][float(xb[1])], 1, fl, tag='brace')
        b.line(rl[1][float(xb[0])], rl[-1][float(xb[1])], 1, fl, tag='brace')
    # camera mast
    cx, _, cz = Y['camera']
    tb = tube(69000., 26000., 2.7e-9, *mast_d)
    hd = b.node(cx, 0, cz)
    for s in (-1, 1):
        top = b.node(cx, s * 30, cz - 17)
        b.line(rl[s][float(cx)], top, 10, tb, tag='mast')
        b.line(top, hd, 1, stiff, tag='link')
        if mast == 'tripod':                                                    # third and fourth legs run aft along the rails
            foot = float(xb[1]) if NEW else min((x for x in rl[s] if x <= cx - 180), key=lambda x: abs(x - (cx - 250)))
            b.line(rl[s][foot], top, 10, tb, tag='mast')
    b.mass(hd, (Cm['camera']['mass_kg'] + .15) / 1e3, (.3, .3, .3))
    b.head, b.N_, b.zc, b.zr = hd, N, zc, zr
    b.W = (m_all + BUILT[ramp] - BUILT[RAMP]) * G
    b.build()
    # trim the total to the design mass with a uniform factor
    tot = b.M[np.ix_(range(0, len(b.M), 6), range(0, len(b.M), 6))].sum()
    b.mass_kg = tot * 1e3
    return b


def stress(b, u):
    F = b.forces(u)
    out = {}
    for e, f in zip(b.el, F):
        s, tag = e[2], e[4]
        if tag not in ('cross', 'rail', 'brace', 'mast'):
            continue
        for o in (0, 6):
            N_, Vy, Vz, T, My, Mz = f[o:o + 6]
            cz, cy = s['c'], s.get('cy', s['c'])
            if s.get('name') == '2040':
                cz, cy = 20., 10.
            sg = abs(N_) / s['A'] + abs(My) * cz / s['Iy'] + abs(Mz) * cy / s['Iz']
            ta = abs(T) * s.get('tmax', s['c']) / s['J']
            out[tag] = max(out.get(tag, 0), float(np.hypot(sg, np.sqrt(3) * ta)))
    jm = []
    for i, j, nm, kj, b3 in b.N_['joint']:                                      # load of the beam springs on the rail, against first slip of a bracket leg
        d = u[6 * i:6 * i + 6] - u[6 * j:6 * j + 6]
        F, M_ = 2e4 * d[:3], kj * d[3:]
        jm.append(dict(name=nm, fos=float(SL.margin(F, M_, b3)), F=F.tolist(), M=M_.tolist(), m=float(np.linalg.norm(M_))))
    jm = min(jm, key=lambda q: q['fos'])
    hp = []
    for i, j, k, nm in b.N_['hard']:
        d = u[6 * i:6 * i + 6] - u[6 * j:6 * j + 6]
        F = dict(Fx=float(np.hypot(d[0], d[1]) * k[0]), Fz=abs(d[2] * k[1]), Mx=abs(d[3] * k[2]), My=abs(d[4] * k[3]))
        un = dict(Fx=100., Fz=100., Mx=1e4, My=1e4)
        hp.append(dict(F, name=nm, use=max(sum(F[q] / un[q] * b.loc[q][w] for q in F) for w in ('foam', 'skin'))))
    return out, jm, hp


def apply(b, loads):
    f = np.zeros(6 * len(b.X))
    for n, q in loads:
        f[6 * n:6 * n + 6] += np.r_[q, [0] * (6 - len(q))]
    u, a = b.free_solve(f)
    return u, a


# ---- impact force against foam bows
def bow_crush(E, sc):
    """Crush the plan-form of one bow into a flat dock face until the energy is used up."""
    w, F, x = 0., 0., L.LOA
    while w < E:
        x -= .0005
        h = max(DZ - float(L.keel(x)) * 1000, 0) * .6
        F = sc * 2 * float(L.half_breadth(x)) * 1000 * h
        w += F * .5e-3
    return F, (L.LOA - x) * 1000


m_eff = 1 / (1 / (m_all * 1.1) + (L.SEP / 2) ** 2 / D['hydro']['izz'])
E_dock = .5 * m_eff * 1.5 ** 2
Fd, crush = bow_crush(E_dock, 2 * .173)                                         # 25 psi board, doubled for the glass skin
thr_f, thr_r = D['propulsion']['thrust_fwd_n'], D['propulsion']['thrust_rev_n']
toe = np.radians(D['propulsion']['toe_deg'])


TOW_ANG = np.radians(np.linspace(-45, 45, 13))                                  # pull direction off the bow in plan, + is outboard


def cases(b):
    W = b.W
    H = b.N_['hull']
    x0, x1 = 0., L.LOA * 1000
    xf_ = S['crossbeam_x_mm'][1]
    eye = {q: b.N_['eye'][q, xf_] if TOW_Y else H[q][x1] for q in H}            # tow points: U-bolts on the forward crossbeam, or the bows
    lift = [b.N_['eye'][q, x] if TOW_Y else H[q][float(x)] for q in H for x in S['crossbeam_x_mm']]
    xb0, xb1 = sorted(H['port'])[1:3] if False else S['crossbeam_x_mm']
    c = {}
    c['wave on two diagonal corners, 2 g'] = ([(H['port'][x1], [0, 0, W]), (H['stbd'][x0], [0, 0, W])], 2.0)
    c['lifted by one bow corner, 2 g'] = ([(H['port'][x1], [0, 0, 2 * W])], 3.0)
    c['crane lift by four points, 3 g'] = ([(n, [0, 0, .75 * W]) for n in lift], 3.0)
    c['dock hit on one bow, 1.5 m/s'] = ([(H['port'][x1], [-Fd, 0, 0])], 2.0)
    t = []
    for i, x in enumerate(Y['thruster_x']):
        for s, side in ((1, 'port'), (-1, 'stbd')):
            f = thr_r * 1.0 * (1 if s > 0 else -1)
            ang = (-s * toe if i == 1 else s * toe)
            z = -(Y['thruster_drop'] + DZ / 2)
            fx, fy = f * np.cos(ang), f * np.sin(ang)
            t.append((H[side][float(x)], [fx, fy, 0, -z * fy, z * fx, 0]))
    c['full spin, all thrusters'] = (t, 2.0)
    up = np.radians(30)
    c['tow by both legs, 3 g'] = ([[(eye[s], [1.5 * W * np.cos(a), 0, 1.5 * W * np.sin(a)]) for s in H] for a in (0., up)], 3.0)
    one = lambda e, dirs: ([[(eye['port'], [3 * W * np.cos(a) * np.cos(e), 3 * W * np.sin(a) * np.cos(e), 3 * W * np.sin(e)])] for a in dirs], 3.0)
    c['tow with one leg slack, 3 g'] = one(0., TOW_ANG)
    c['tow with one leg slack, 3 g, 30 degrees up'] = one(up, TOW_ANG)
    return c


def run(**kw):
    b = model(**kw)
    out = {}
    for k, (ld, req) in cases(b).items():
        if isinstance(ld[0], list):                                             # several directions: keep the worst of each quantity
            alt = [(q, *stress(b, apply(b, q)[0])) for q in ld]
            say = lambda q: np.round(np.degrees([np.arctan2(q[0][0][1][1], q[0][0][1][0]), np.arctan2(q[0][0][1][2], np.hypot(*q[0][0][1][:2]))])).tolist()
            print('     ', k, 'worst pull [deg in plan, deg up]: stress', say(max(alt, key=lambda q: max(q[1].values()))), 'joint', say(min(alt, key=lambda q: q[2]['fos'])))
            ld = max(alt, key=lambda q: max(q[1].values()))[0]
            u, a = apply(b, ld)
            s, jm, hp = stress(b, u)[0], min((q[2] for q in alt), key=lambda q: q['fos']), max((q[3] for q in alt), key=lambda h: max(w['use'] for w in h))
        else:
            u, a = apply(b, ld)
            s, jm, hp = stress(b, u)
        i = [b.N_['hull'][q][x] for q in ('port', 'stbd') for x in (0., L.LOA * 1000)]
        X = np.array([b.X[j] for j in i])
        U = np.array([u[6 * j:6 * j + 3] for j in i])
        A_ = np.c_[np.ones(4), X[:, :2]]
        warp = float(np.abs(U[:, 2] - A_ @ np.linalg.lstsq(A_, U[:, 2], rcond=None)[0]).max() * 4)      # height of one corner out of the plane of the other three
        out[k] = dict(stress=max(s.values()), parts=s, joint=jm, hard=hp, warp=warp, req=req, head=u[6 * b.head:6 * b.head + 6].tolist())
    f, _ = b.modes((), 12)
    out['modes'] = [float(q) for q in f[6:12]]                                # the first six are rigid-body
    out['mass'] = b.mass_kg
    return out, b




def weigh(b):
    """Mass [kg], centre of gravity x [mm] and yaw inertia about it [kg m2] of the beam model."""
    X = np.array(b.X); t, w = np.zeros(6 * len(X)), np.zeros(6 * len(X))
    t[1::6] = 1; w[0::6], w[1::6], w[5::6] = -X[:, 1], X[:, 0], 1
    m = t @ b.M @ t; x = t @ b.M @ w / m
    return m * 1e3, x, (w @ b.M @ w - m * x ** 2) * 1e-3


for q in (False, True):
    m0, x0_, _ = weigh(model(cross='2040', hp='deck_full', mast='tripod', ramp=q))
    dm = BUILT[q] - m0; EXTRA[q] = (dm, float((BUILT[q] * CGX[q] - m0 * x0_) / dm))
    m0, x0_, iz = weigh(model(cross='2040', hp='deck_full', mast='tripod', ramp=q))
    print(f'ramp {q}: {dm:.2f} kg added at x = {EXTRA[q][1]:.0f} mm; model now {m0:.2f} kg, cg {x0_:.0f} mm, yaw inertia {iz:.2f} kg m2 (design.yaml {D["hydro"]["izz"]})')
    assert .5 < dm < 3 and S['rail_x_mm'][0] <= EXTRA[q][1] <= S['rail_x_mm'][1] and abs(x0_ - CGX[q]) < 2
if NEW:
    _d = dict(cross='2040', hp='deck_full', mast='tripod')
    OPT = [('as drawn: 20x40, full-width hardpoints', _d), ('20x20, short hardpoints (iteration 5b)', dict(mast='tripod')), ('20x40, short hardpoints', dict(cross='2040', mast='tripod')),
           ('20x20, full-width hardpoints', dict(hp='deck_full', mast='tripod')), ('as drawn + flat X-brace', dict(_d, brace=True)), ('two brackets at every rail joint', dict(_d, brk=(2, 2))), ('three brackets at every rail joint', dict(_d, brk=(3, 3))), ('three brackets aft, four forward', dict(_d, brk=(3, 4))), ('as drawn, with the ball ramp fitted', dict(_d, ramp=True))]
else:
    OPT = [('as drawn: 20x20 crossbeams', dict()), ('20x20 + flat X-brace', dict(brace=True)), ('20x40 crossbeams on edge', dict(cross='2040')),
           ('20x20, full-width hardpoints', dict(hp='deck_full')), ('20x40, full-width hardpoints', dict(cross='2040', hp='deck_full')),
           ('20x40, full-width hardpoints, X-brace', dict(cross='2040', hp='deck_full', brace=True)), ('20x40, full-width hardpoints, tow weak link', dict(cross='2040', hp='deck_full', link=True))]
fm = lambda kw: 2 * S['crossbeam_len_mm'] / 1e3 * PR.SPEC[kw.get('cross', '2020')][0] / 1e3 + 2 * (S['rail_x_mm'][1] - S['rail_x_mm'][0]) / 1e3 * PR.SPEC[kw.get('rail', '2020')][0] / 1e3 + (.33 if kw.get('brace') else 0) + (4 * .075 if kw.get('hp') else 0)
rows, keep = [], {}
for nm, kw in OPT:
    o, b = run(**kw)
    keep[nm] = (o, b)
    cs = {k: v for k, v in o.items() if isinstance(v, dict)}
    fs = {k: min(AL_X['fy'] / v['stress'] * 2 / v['req'], v['joint']['fos'] * 2 / v['req'], 1 / max(h['use'] for h in v['hard']) * 2 / 3.0) for k, v in cs.items()}
    wk = min(fs, key=fs.get)
    rows.append(dict(name=nm, frame_kg=fm(kw), fos=fs, worst=wk, min=fs[wk], modes=o['modes'], warp=cs['wave on two diagonal corners, 2 g']['warp'], detail=cs))
    print(f"{nm:32s} {fm(kw):.2f} kg  worst {fs[wk]:.2f} in {wk}; corner warp {rows[-1]['warp']:.0f} mm; modes {np.round(o['modes'], 1)}")
    for k, v in cs.items():
        print(f"      {k:36s} stress {v['stress']:6.1f} joint {v['joint']['m'] / 1e3:5.1f} N m factor {v['joint']['fos']:.2f} at {v['joint']['name']}  hardpoint use {max(h['use'] for h in v['hard']):.2f} " + ' '.join(f"{k_}={max(h[k_] for h in v['hard']) / (1e3 if k_[0] == 'M' else 1):.0f}" for k_ in ('Fx', 'Fz', 'Mx', 'My')))


# ---- camera mast: steady vibration from thruster ripple
RIP = .10 * D['propulsion']['thrust_fwd_n']                                     # 10 % of full thrust, one thruster, any frequency
FPX = D['camera']['width'] / 2 / np.tan(np.radians(D['camera']['hfov_deg'] / 2))
TAU = 5e-3                                                                      # exposure [s]
f1_max = .75 * 350 * 14.8 / 60                                                  # loaded shaft rate of a 350 kv motor on 4S [Hz]
fq = np.linspace(4, 220, 700)


def blur(**kw):
    b = model(**kw)
    f, U = b.modes((), 60)
    f, U = f[6:], U[:, 6:]
    h = 6 * b.head
    m_h = b.M[h, h]
    share = m_h * (U[h:h + 3] ** 2).sum(0)
    mast = float(next((q for q, w in zip(f, share) if w > .25), f[np.argmax(share)]))
    worst = np.zeros(len(fq))
    for x in Y['thruster_x']:
        n = 6 * b.N_['hull']['port'][float(x)]
        for d in (0, 1):
            ld = U[n + d]
            if d == 0:
                ld = ld + U[n + 4] * -(Y['thruster_drop'] + DZ / 2)
            q = (U[h + 3:h + 6] * ld) @ (RIP / ((2 * np.pi) ** 2 * (f[:, None] ** 2 - fq ** 2 + 2j * .03 * f[:, None] * fq)))
            worst = np.maximum(worst, np.linalg.norm(np.abs(q), axis=0))
    return mast, worst * FPX * 2 * np.abs(np.sin(np.pi * np.minimum(fq, .5 / TAU) * TAU))


_legs = {k: v for k, v in OPT[0 if NEW else -1][1].items() if k != 'mast'}
MB = [('two legs', _legs), ('four legs', dict(_legs, mast='tripod')), ('four legs, 20/16 tube', dict(_legs, mast='tripod', mast_d=(20., 16.)))]
if NEW:
    MB = [MB[1], MB[0], MB[2]]
mb = []
for nm, kw in MB:
    f_, bl = blur(**kw)
    lo = fq <= f1_max
    mb.append(dict(name=nm, mast=f_, px=float(bl.max()), px_shaft=float(bl[lo].max()), curve=bl))
    print(f'mast {nm:36s} first mode {f_:.1f} Hz, worst blur {bl.max():.2f} px, up to shaft rate {bl[lo].max():.2f} px')
P.d['data']['mast'] = [{k: v for k, v in q.items() if k != 'curve'} for q in mb]

# ---- verdicts
JT = 'load one corner with 2x boat weight, look for slip marks at the brackets'
for tag, nm in (('as drawn', OPT[0][0]), ('option: 20x20 and short hardpoints' if NEW else 'option: 20x40 only', OPT[1 if NEW else 2][0]), *(() if NEW else (('recommended', OPT[-1][0]),))):
    r = next(q for q in rows if q['name'] == nm)
    for k, v in r['detail'].items():
        P.fos(f'frame, {tag}: {k}', 'RoboBoat', 'extrusions stay elastic', '3-D beam FEA with inertia relief', v['stress'], AL_X['fy'] / v['stress'], v['req'], test=JT)
        P.fos(f'frame joints, {tag}: {k}', 'RoboBoat', 'bracketed joints do not slip', '3-D beam FEA, then friction of each bracket leg (lib/slip.py)', v['joint']['m'] / 1e3, v['joint']['fos'], v['req'], 'N m', JT, f"{v['joint']['name']}: {np.round(v['joint']['F']).astype(int).tolist()} N, {np.round(np.array(v['joint']['M']) / 1e3, 1).tolist()} N m on the rail (x, y, z)")
        h_ = max(v['hard'], key=lambda h: h['use'])
        P.fos(f'hardpoint in foam, {tag}: {k}', 'RoboBoat', 'foam and skin around the hardpoint hold', 'hull segment FEA with frame loads', h_['use'], 1 / h_['use'], 3.0, 'use', 'pull one hardpoint on a test block to 3x', f"{h_['name']}: {h_['Fz']:.0f} N up, {h_['Fx']:.0f} N sideways, {h_['Mx'] / 1e3:.0f} and {h_['My'] / 1e3:.0f} N m")
if NEW:
    t1, t2, dk, li = 'tow with one leg slack, 3 g', 'tow with one leg slack, 3 g, 30 degrees up', 'dock hit on one bow, 1.5 m/s', 'lifted by one bow corner, 2 g'
    rq = {t1: 3., t2: 3., dk: 2., li: 3.}
    for nm, id_, ks in (('two brackets at every rail joint', 'option: two brackets at every rail joint', (t1, t2)), ('three brackets at every rail joint', 'option: third bracket at the aft rail joints too', (t1, t2, dk, li)), ('three brackets aft, four forward', 'option: three brackets at each aft rail joint, four at each forward one', (t1, t2, dk, li)),
                        ('as drawn, with the ball ramp fitted', 'option: ball ramp fitted', (t1, li))):
        for kk in ks:
            v = next(q for q in rows if q['name'] == nm)['detail'][kk]
            P.fos(f'{id_}, frame joints: {kk}', 'RoboBoat', 'bracketed joints do not slip', 'same', v['joint']['m'] / 1e3, v['joint']['fos'], rq[kk], 'N m', JT, v['joint']['name'])
            if kk == t2 and 'four' in id_:
                P.fos(f'{id_}, frame: {kk}', 'RoboBoat', 'extrusions stay elastic', 'same', v['stress'], AL_X['fy'] / v['stress'], 3.0, test=JT)
P.lim('racking stiffness, as drawn', 'RoboBoat', 'one bow corner stays near the plane of the other three on two diagonal waves at 2 g', '3-D beam FEA', rows[0]['warp'], 'mm', '<= 2 % of length', .02 * L.LOA * 1000 / rows[0]['warp'] - 1, 'weigh down one bow, measure')
if not NEW:
    P.lim('racking stiffness, recommended', 'RoboBoat', 'one bow corner stays near the plane of the other three on two diagonal waves at 2 g', '3-D beam FEA', rows[-1]['warp'], 'mm', '<= 2 % of length', .02 * L.LOA * 1000 / rows[-1]['warp'] - 1, 'weigh down one bow, measure')
for q, tag in ((mb[0], 'as drawn'), (mb[1], 'option: ' + MB[1][0])):
    P.lim(f'camera blur, {tag}', 'RoboBoat', 'thruster ripple does not smear the picture', 'modal sum, 3 % damping, 10 % thrust ripple, 5 ms exposure', q['px'], 'px', '<= 1 px', 1 / max(q['px'], 1e-6) - 1, 'film a checkerboard while sweeping one thruster', f"first mast mode {q['mast']:.0f} Hz, shaft rate up to {f1_max:.0f} Hz")

# ---- figure
p = plt()
fig = p.figure(figsize=(12.6, 4))
ax = fig.add_axes([.0, .05, .3, .85], projection='3d')
o, b = keep[OPT[0][0]]
u, _ = apply(b, cases(b)['wave on two diagonal corners, 2 g'][0])
X = np.array(b.X); U = u.reshape(-1, 6)[:, :3]
R_ = np.c_[np.ones(len(X)), X[:, :2]]
U = U - np.c_[0 * U[:, 0], 0 * U[:, 0], R_ @ np.linalg.lstsq(R_, U[:, 2], rcond=None)[0]]
sc = 120 / np.abs(U).max()
for e in b.el:
    c_ = {'cross': C['blue'], 'rail': C['blue'], 'hull': C['orange'], 'mast': C['ink2']}.get(e[4], C['ink2'])
    i, j = e[0], e[1]
    ax.plot(*X[[i, j]].T, color=C['grid'], lw=1)
    ax.plot(*(X + sc * U)[[i, j]].T, color=c_, lw=3 if e[4] == 'hull' else 1.8)
ax.set_axis_off(); ax.set_box_aspect(np.ptp(X, axis=0), zoom=1.35); ax.view_init(22, -60)
ax.set_title(f'Racking as drawn, exaggerated {sc:.0f}x\norange hulls, blue frame, grey undeformed', fontsize=9)
ax = fig.add_axes([.47, .17, .2, .7])
for i, r in enumerate(rows[::-1]):
    ax.plot([0, r['min']], [i, i], color=C['grid'], lw=1.2, zorder=1)
    ax.scatter([r['min']], [i], s=52, color=C['blue'] if r['min'] >= 2 else C['orange'], zorder=3)
    ax.text(r['min'] + .12, i, f"{r['min']:.1f}", va='center', fontsize=8)
ax.set_yticks(range(len(rows)), [f"{r['name']}, {r['frame_kg']:.1f} kg" for r in rows[::-1]], fontsize=8)
ax.axvline(2, color=C['ink'], ls='--', lw=1); ax.set_xlim(0, max(3.2, 1.25 * max(r['min'] for r in rows))); ax.grid(axis='y', visible=False)
ax.set_xlabel('lowest factor, scaled so 2.0 meets\nevery requirement', fontsize=8); ax.set_title('Frame options', fontsize=10)
ax = fig.add_axes([.74, .17, .25, .7])
for q, col in zip(mb[:2], (C['orange'], C['blue'])):
    ax.semilogy(fq, np.maximum(q['curve'], 1e-3), color=col, label=q['name'])
ax.axhline(1, color=C['ink'], ls='--', lw=1); ax.text(218, 1.1, '1 pixel', ha='right', fontsize=8)
ax.axvspan(0, f1_max, color='#f2f2f2', zorder=0); ax.text(f1_max / 2, 2.6e-3, 'shaft rate', ha='center', fontsize=8, color=C['ink2'])
ax.set_xlabel('ripple frequency [Hz]'); ax.set_ylabel('image blur [px]'); ax.set_title('Camera blur', fontsize=10); ax.legend(fontsize=8, loc='upper center', bbox_to_anchor=(.5, -.17))
fig.savefig(FIGS / 'rb_frame.png'); p.close(fig)
print('modelled mass', keep[OPT[0][0]][0]['mass'], 'design', m_all, 'dock', E_dock, Fd, crush)
P.d['data'] |= dict(options=rows, dock=dict(energy=E_dock, force=Fd, crush=crush))
# ---- the joint stiffness is a guess: the same loads with joints half and twice as stiff, as drawn and with four more brackets, and the ramp with four more brackets
sens, K0 = [], K_JOINT
for kf, o_ in [(q, dict(_d, brk=w)) for q in (.5, 1., 2.) for w in ((2, 3), (3, 4))] + [(1., dict(_d, brk=(3, 4), ramp=True))]:
    K_JOINT = K0 * kf
    det = run(**o_)[0]
    sens.append(dict(k=kf, brk=o_['brk'], ramp=bool(o_.get('ramp', RAMP)), fos={q: v['joint']['fos'] for q, v in det.items() if isinstance(v, dict) and 'joint' in v}))
    print('joint stiffness x', kf, o_['brk'], 'ramp', sens[-1]['ramp'], {q[:44]: round(v, 2) for q, v in sens[-1]['fos'].items()})
K_JOINT = K0
P.d['data']['joint_stiffness'] = sens
sf = lambda kf, w, q: next(v['fos'][q] for v in sens if v['k'] == kf and v['brk'] == w and not v['ramp'])
_q = ('lifted by one bow corner, 2 g', 'tow with one leg slack, 3 g', 'tow with one leg slack, 3 g, 30 degrees up', 'dock hit on one bow, 1.5 m/s')
P.note('T-slot joints: friction 0.15, 3.7 kN preload for an M5 at 4.5 N m, and a stiffness of 1 kN m/rad for two brackets are handbook-type assumptions. The slip factor goes with preload and friction one to one, so torque every bolt. '
       f'It also depends on the stiffness: with joints twice as stiff, the joints as drawn have {sf(2., (2, 3), _q[0]):.1f} in a lift by one bow corner and {min(sf(2., (2, 3), q) for q in _q[1:3]):.1f} in the one-leg tow (3 needed), and {sf(2., (2, 3), _q[3]):.1f} in a dock hit (2 needed). So the pass of the corner lift is not certain. '
       f'With the four extra brackets the same numbers are {sf(2., (3, 4), _q[0]):.1f}, {min(sf(2., (3, 4), q) for q in _q[1:3]):.1f} and {sf(2., (3, 4), _q[3]):.1f}. A loaded joint test closes it.')
P.save()
