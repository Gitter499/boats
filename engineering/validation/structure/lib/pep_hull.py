"""Shell finite-element model of the PEP hull, generated from pep/design.yaml and pep/cad/lines.py."""
import numpy as np
from .common import G
from .fem_shell import Shell
from . import materials as M

BASE = dict(ply=None, deck_ply=None, inner=0, outer=200, side_inner=0, side_outer=200, deck_outer=200, tape=300, tape_w=25., frame_ply=None, frame_glass=0, stringers=(), frames=None,
            grain=0, side_foam=0, transom_pad=None, bow_pad=None, deck_hole=None, bed_low=None, knees=None, floor=None, inner_to=None, bed_x=None, bed_t=12., bed_top=44.)


def thrust_web_x(D):
    """Middle of the thrust web at shaft height; it stands square to the shaft against the front of the thrust block."""
    tb, t = D['components']['thrust_bearing'], np.radians(D['propulsion']['shaft_angle_deg'])
    return float(D['layout']['propeller'][0] + (tb['block_s_mm'] + tb['block_mm'][0] + D['structure']['thrust_web']['thick_mm'] / 2) * np.cos(t))


def options(D, **kw):
    """Structural option set. Defaults follow design.yaml: ply_mm, 6 oz glass outside and inside the bottom, 4 oz outside elsewhere, taped seams."""
    s = D['structure']
    o = {**BASE, 'ply': s['ply_mm'], 'deck_ply': s['ply_mm'], 'frame_ply': s['ply_mm'], 'frames': [dict(x=f['x'] * 1000, open=f.get('open'), name=f['name']) for f in s['frames']],
         'bed_x': list(s['engine_bed_x_mm']), 'transom': s['transom_mm']}
    l = s.get('laminate', {})
    for a, b in (('glass_out_gsm', 'outer'), ('glass_in_gsm', 'inner'), ('side_glass_in_gsm', 'side_inner'), ('side_glass_out_gsm', 'side_outer'), ('tape_gsm', 'tape')):
        if a in l:
            o[b] = l[a]
    if 'glass_in_gsm' not in l:
        o['inner'] = 200                                                        # iteration 5 laminate note: cloth inside the bottom, 6 oz planned
    if 'transom_pad_w_mm' in s:                                                 # ply transom with a pad behind the rudder bracket
        o['transom'], o['transom_pad'] = s['ply_mm'], (s['transom_pad_w_mm'] / 2, s['transom_mm'] + s['ply_mm'], *((s['transom_pad_step']['z_mm'], s['transom_pad_step']['w_mm'] / 2) if 'transom_pad_step' in s else ()))
        o['side_outer'] = o['deck_outer'] = l.get('side_glass_out_gsm', 136)     # laminate note of the same iteration: 4 oz outside on sides and deck
    q = s.get('foredeck_doubler')
    o['bow_pad'] = (q['x_mm'][0], s['ply_mm'] + q['thick_mm']) if q else None
    q = s.get('inspection_plate')
    o['deck_hole'] = (q['x_mm'], q['opening_mm'] / 2) if q else None
    # webs across the V: under the strut, behind the thrust block, in front of the motor: (x of the middle, half width, top, thickness)
    q, t, w = s['strut_floor'], s['thrust_web'], s['motor_web']
    xt = thrust_web_x(D)
    o['floor'] = [(sum(q['x_mm']) / 2, q['width_mm'] / 2, q['top_mm'], q['thick_mm']), (xt, t['width_mm'] / 2, t['top_mm'], t['thick_mm']), (sum(w['x_mm']) / 2, w['width_mm'] / 2, w['top_mm'], w['x_mm'][1] - w['x_mm'][0])]
    # beds whose ends touch a web are joined to it; a gap stays a gap
    b0, b1 = s['engine_bed_x_mm']
    o['bed_x'] = [xt if abs(b0 - xt) <= 12 else b0, o['floor'][2][0] if abs(o['floor'][2][0] - b1) <= 10 else b1]
    hi = s.get('engine_bed_high_mm')
    o['bed_top'] = float(hi['top'] if hi else s['engine_bed_top_mm'])           # aft part, under the motor plate angles
    o['bed_low'] = (hi['x_to'], float(s['engine_bed_top_mm'])) if hi else None   # lower from here forward
    for f in s.get('stringers', []) or []:
        o['stringers'] = tuple(o['stringers']) + (tuple(f),)
    o.update(kw)
    return o


def ring_mesh(pts, hole, h):
    """Quad-dominant mesh of a planar polygon whose edges are kept as single elements. Returns points (first len(pts) are pts), quads."""
    import gmsh
    gmsh.initialize(['gmsh', '-nt', '1'])
    g = gmsh.model.geo
    gmsh.option.setNumber('General.Terminal', 0)
    pt = [g.addPoint(p[0], p[1], 0, h) for p in pts]
    ln = [g.addLine(pt[i], pt[(i + 1) % len(pt)]) for i in range(len(pt))]
    loops = [g.addCurveLoop(ln)]
    if hole:
        w, hh, zc = hole
        q = [g.addPoint(y, z, 0, h) for y, z in ((-w / 2, zc - hh / 2), (w / 2, zc - hh / 2), (w / 2, zc + hh / 2), (-w / 2, zc + hh / 2))]
        hl = [g.addLine(q[i], q[(i + 1) % 4]) for i in range(4)]
        loops.append(g.addCurveLoop(hl))
    s = g.addPlaneSurface(loops)
    g.synchronize()
    for l in ln:
        gmsh.model.mesh.setTransfiniteCurve(l, 2)
    if hole:
        for l, n in zip(hl, (w, hh, w, hh)):
            gmsh.model.mesh.setTransfiniteCurve(l, 2 * max(1, int(round(n / h / 2))) + 1)
    gmsh.option.setNumber('Mesh.Algorithm', 8)
    gmsh.option.setNumber('Mesh.RecombinationAlgorithm', 1)
    gmsh.model.mesh.setRecombine(2, s)
    gmsh.model.mesh.generate(2)
    tag, x, _ = gmsh.model.mesh.getNodes()
    x = x.reshape(-1, 3)[:, :2]
    id_ = np.zeros(int(tag.max()) + 1, int); id_[tag.astype(int)] = np.arange(len(tag))
    et, _, en = gmsh.model.mesh.getElements(2)
    Q = []
    for t, e in zip(et, en):
        e = id_[e.astype(int)]
        Q.append(e.reshape(-1, 4) if t == 3 else np.c_[e.reshape(-1, 3), e.reshape(-1, 3)[:, 2]])
    gmsh.finalize()
    Q = np.vstack(Q)
    # reorder so that polygon points come first
    d = np.linalg.norm(x[:, None] - np.asarray(pts)[None], axis=2)
    first = d.argmin(0)
    rest = np.setdiff1d(np.arange(len(x)), first)
    o = np.r_[first, rest]
    inv = np.zeros(len(x), int); inv[o] = np.arange(len(x))
    return x[o], inv[Q]


class Hull:
    def __init__(self, D, L, opt=None, h=26., hb=11.):
        self.D, self.o, st = D, opt or options(D), D['structure']
        o = self.o
        kc, cc, sc = [q * 1000 for q in L.curves(401)]
        at = lambda q, j, x: np.interp(x, q[:, 0], q[:, j])
        loa, dep = L.LOA * 1000, L.DEPTH * 1000
        hx0, hx1 = st['hatch_x_mm']
        hw = st['hatch_w_mm'] / 2
        floors = [] if not o['floor'] else [o['floor']] if np.isscalar(o['floor'][0]) else list(o['floor'])
        keys = [0, hx0, hx1, *o['bed_x'], loa - 40] + ([o['bed_low'][0]] if o['bed_low'] else []) + ([o['bow_pad'][0]] if o['bow_pad'] else []) + [f[0] for f in floors] + (list(o['knees'][1:3]) if o['knees'] else []) + ([o['inner_to']] if o['inner_to'] else []) + [f['x'] for f in o['frames']] + [s[1] for s in o['stringers']] + [s[2] for s in o['stringers']]
        keys = sorted(set(round(k, 3) for k in keys))
        xs = np.unique(np.concatenate([np.linspace(a, b, max(1, int(round((b - a) / h))) + 1) for a, b in zip(keys[:-1], keys[1:])]).round(4))
        self.xs, nx = xs, len(xs)
        yc0 = L.BC / 2 * 1000
        ey, tw = st['engine_bed_y_mm'], o['tape_w']
        fk = sorted(set([0, tw / yc0, ey / yc0, 1 - tw / yc0, 1] + [s[0] / yc0 for s in o['stringers']] + ([o['knees'][0] / yc0] if o['knees'] else [])))
        fb = [0.]
        for a, b in zip(fk[:-1], fk[1:]):
            fb += list(np.linspace(a, b, max(1, int(round((b - a) * yc0 / hb))) + 1)[1:])
        fb = np.array(fb)
        side_len = np.hypot(dep - at(cc, 2, 500), at(sc, 1, 500) - yc0)
        fs = np.r_[0, tw / side_len, np.linspace(tw / side_len, 1 - tw / side_len, int(round((side_len - 2 * tw) / h)) + 1)[1:], 1]
        nd1, nd2 = max(2, int(round((L.BS * 500 - hw) / h))), max(3, int(round(hw / h)))
        X, gid = [], {}

        def node(key, p):
            if key not in gid:
                gid[key] = len(X); X.append(p)
            return gid[key]
        grid = {}
        for i, x in enumerate(xs):
            zk, yc, zc, ys = at(kc, 2, x), at(cc, 1, x), at(cc, 2, x), at(sc, 1, x)
            yh = min(hw, .6 * ys)
            for sg in (1, -1):
                bot = [node(('b', i, j, sg if j else 0), (x, sg * f * yc, zk + f * (zc - zk))) for j, f in enumerate(fb)]
                sd = [bot[-1]] + [node(('s', i, j, sg), (x, sg * (yc + f * (ys - yc)), zc + f * (dep - zc))) for j, f in enumerate(fs[1:], 1)]
                dk = [sd[-1]] + [node(('d', i, j, sg), (x, sg * (ys + (yh - ys) * j / nd1), dep)) for j in range(1, nd1 + 1)]
                dk += [node(('d', i, nd1 + j, sg if j < nd2 else 0), (x, sg * yh * (1 - j / nd2), dep)) for j in range(1, nd2 + 1)]
                grid[i, sg] = (bot, sd, dk)
        el, grp = [], []
        names = []
        self.names = names

        def add(q, name, md):
            if name not in names:
                names.append(name)
            el.append(q); grp.append((names.index(name), md))
        ihx = lambda i: hx0 - 1e-6 <= xs[i] and xs[i + 1] <= hx1 + 1e-6
        for i in range(nx - 1):
            for sg in (1, -1):
                a, b = grid[i, sg], grid[i + 1, sg]
                for k, nm in ((0, 'bottom'), (1, 'side'), (2, 'deck')):
                    for j in range(len(a[k]) - 1):
                        if k == 2 and j >= nd1 and ihx(i):
                            continue
                        if k == 2 and o['deck_hole'] and np.hypot(np.mean([X[a[k][j]][0], X[b[k][j]][0]]) - o['deck_hole'][0], np.mean([X[a[k][j]][1], X[a[k][j + 1]][1]])) < o['deck_hole'][1]:
                            continue                                            # opening of the inspection plate
                        q = [a[k][j], b[k][j], b[k][j + 1], a[k][j + 1]]
                        q = q if sg > 0 else [q[0], q[3], q[2], q[1]]
                        f = (fb, fs, None)[k]
                        t = k < 2 and (f[j] * (yc0 if k == 0 else side_len) < tw - .1 or (1 - f[j + 1]) * (yc0 if k == 0 else side_len) < tw - .1)
                        add(q, nm + (' fwd' if k == 0 and o['inner_to'] and xs[i] >= o['inner_to'] - 1 else '') + ('_tape' if t else ' bow' if k == 2 and o['bow_pad'] and xs[i] >= o['bow_pad'][0] - 1 else ''), (1, 0, 0))
        # hatch coaming
        ii = [i for i in range(nx) if hx0 - 1e-6 <= xs[i] <= hx1 + 1e-6]
        ch = st['coaming_mm']
        path = [grid[i, 1][2][nd1] for i in ii] + grid[ii[-1], 1][2][nd1 + 1:] + grid[ii[-1], -1][2][nd1:-1][::-1] + [grid[i, -1][2][nd1] for i in ii[::-1]][1:] \
            + grid[ii[0], -1][2][nd1 + 1:] + grid[ii[0], 1][2][nd1 + 1:-1][::-1]
        top = [node(('c', n), (X[n][0], X[n][1], X[n][2] + ch)) for n in path]
        for a in range(len(path)):
            b = (a + 1) % len(path)
            add([path[a], path[b], top[b], top[a]], 'coaming', (1, 0, 0))
        # frames, bulkheads, transom, stem closure
        fr = [dict(x=0, open=None, name='transom')] + o['frames'] + [dict(x=xs[-1], open=None, name='stem')]
        for f in fr:
            i = int(np.argmin(np.abs(xs - f['x'])))
            r = grid[i, 1][0] + grid[i, 1][1][1:] + grid[i, 1][2][1:]
            l = grid[i, -1][0][1:] + grid[i, -1][1][1:] + grid[i, -1][2][1:-1]
            ring = r + l[::-1]
            pts = np.array([[X[n][1], X[n][2]] for n in ring])
            hole = f.get('open')
            if f['name'] == 'stem':
                c = node(('stem', 0), (xs[-1], 0, pts[:, 1].mean()))
                for a in range(len(ring)):
                    add([ring[a], ring[(a + 1) % len(ring)], c, c], 'stem', (0, 1, 0))
                self.stem = ring + [c]
                continue
            p, q = ring_mesh(pts, hole, h)
            ids = ring + [node((f['name'], k), (xs[i], p[k][0], p[k][1])) for k in range(len(ring), len(p))]
            for e in q:
                pad = f['name'] == 'transom' and o['transom_pad'] and abs(np.mean([X[ids[v]][1] for v in e])) < (o['transom_pad'][3] if len(o['transom_pad']) > 2 and np.mean([X[ids[v]][2] for v in e]) > o['transom_pad'][2] else o['transom_pad'][0])
                add([ids[v] for v in e], 'transom pad' if pad else f['name'], (0, 1, 0))
        # engine beds and stringers: vertical plates standing on a bottom mesh line
        self.bed_z = lambda x: o['bed_low'][1] if o['bed_low'] and x > o['bed_low'][0] + 1 else o['bed_top']

        def rail(y, x0, x1, top, name, height=None):
            j = int(np.argmin(np.abs(fb * yc0 - y)))
            idx = [i for i in range(nx) if x0 - 1e-6 <= xs[i] <= x1 + 1e-6]
            for sg in (1, -1):
                rows = [[grid[i, sg][0][j] for i in idx]]
                for k in (1, 2):
                    rows.append([node((name, sg, i, k), (X[n][0], X[n][1], X[n][2] + ((top(X[n][0]) - X[n][2]) if height is None else height) * k / 2)) for i, n in zip(idx, rows[0])])
                for k in range(2):
                    for a in range(len(idx) - 1):
                        add([rows[k][a], rows[k][a + 1], rows[k + 1][a + 1], rows[k + 1][a]], name, (1, 0, 0))
        rail(ey, *o['bed_x'], self.bed_z, 'engine bed')
        for n, s in enumerate(o['stringers']):                                  # (y, x0, x1, height, thickness)
            rail(s[0], s[1], s[2], None, f'stringer {n + 1}', s[3])
        jb = int(np.argmin(np.abs(fb * yc0 - ey)))
        kn = o['knees']                                                         # fore-and-aft knees beside the strut tangs: (y, x0, x1, height, ply mm), glued to the strut web at x0
        if kn:
            rail(kn[0], kn[1], kn[2], None, 'knee', kn[3]); jk = int(np.argmin(np.abs(fb * yc0 - kn[0])))
        for fi, (fx, fw, ftop, _, *notch) in enumerate(floors):                 # transverse webs on the bottom (x, half width, top z, ply mm[, half width of a U-notch in the middle])
            i = int(np.argmin(np.abs(xs - fx)))
            bed = o['bed_x'][0] - 1e-6 <= xs[i] <= o['bed_x'][1] + 1e-6         # glued to the engine beds where they cross or meet: shared nodes over the height of the bed
            zb = X[grid[i, 1][0][jb]][2]
            fr_ = min((self.bed_z(xs[i]) - zb) / (ftop - zb), .9) if bed else 2 / 3
            if kn and abs(xs[i] - kn[1]) < 1e-3:
                fr_ = min(kn[3] / (ftop - X[grid[i, 1][0][jk]][2]), .9)
            lv = (fr_ / 2, fr_, 1.)
            r, l = ([grid[i, s][0][j] for j in range(len(fb)) if fb[j] * yc0 <= fw + 1] for s in (1, -1))
            row = [l[::-1] + r[1:]]
            own = {grid[i, sg][0][jb]: ('engine bed', sg) for sg in (1, -1)} if bed else {grid[i, sg][0][jk]: ('knee', sg) for sg in (1, -1)} if kn and abs(xs[i] - kn[1]) < 1e-3 else {}
            for k in (1, 2, 3):
                row.append([node((*own[n], i, k), None) if n in own and k < 3 else node((f'floor{fi}', n, k), (X[n][0], X[n][1], X[n][2] + (ftop - X[n][2]) * lv[k - 1])) for n in row[0]])
            for k in range(3):
                for a in range(len(row[0]) - 1):
                    if notch and k and abs(X[row[0][a]][1] + X[row[0][a + 1]][1]) / 2 < notch[0]:
                        continue
                    add([row[k][a], row[k][a + 1], row[k + 1][a + 1], row[k + 1][a]], f'floor{fi}', (0, 1, 0))
        self.X, self.q = np.array(X, float), np.array(el)
        self.g = np.array([g[0] for g in grp])
        self.sh = Shell(self.X, self.q, np.array([g[1] for g in grp], float))
        self.lam = {}
        for n in names:
            self.lam[n] = self._lam(n)
            self.sh.set_laminate(*self.lam[n].abd(), idx=np.where(self.g == names.index(n))[0])
        self.fb, self.yc0, self.grid, self.nd1 = fb, yc0, grid, nd1

    def _lam(self, n):
        o, L = self.o, M.laminate
        if n.startswith('bottom'):
            l = L(o['ply'], 0 if 'fwd' in n else o['inner'], o['outer'], grain=o['grain'])     # inside cloth stops at inner_to
        elif n.startswith('side'):
            l = L(o.get('side_ply') or o['ply'], o['side_inner'], o['side_outer'], foam=0 if n.endswith('_tape') else o['side_foam'])
        elif n == 'deck':
            return L(o['deck_ply'], 0, o['deck_outer'])
        elif n == 'deck bow':                                                   # breasthook: (from x mm, total ply mm)
            return L(o['bow_pad'][1], 0, o['deck_outer'])
        elif n.startswith('floor'):
            fs = [o['floor']] if np.isscalar(o['floor'][0]) else o['floor']
            return L(fs[int(n[5:])][3])
        elif n == 'coaming':
            return L(4)
        elif n == 'transom':
            return L(o['transom'], 0, 200)
        elif n == 'transom pad':                                                # (half width mm, total thickness mm)
            return L(o['transom_pad'][1], 0, 200)
        elif n == 'stem':
            return L(18)
        elif n == 'engine bed':
            return L(o['bed_t'])
        elif n == 'knee':
            return L(o['knees'][4])
        elif n.startswith('stringer'):
            return L(o['stringers'][int(n.split()[1]) - 1][4], 0, 0)
        else:
            return L(o['frame_ply'], o['frame_glass'], o['frame_glass'])
        if n.endswith('_tape') and o['tape']:
            from .laminate import Laminate
            m, t, _ = M.glass(o['tape'])
            l = Laminate(l.layers + [(m, t, 0)], n)
        return l

    # ---- masses and loads
    def mass(self):
        """Structural mass by group [kg], taken from the mesh (no paint, fillets or screws)."""
        return {n: float((self.sh.area * self.sh.rt)[self.g == i].sum() * 1000) for i, n in enumerate(self.names)}

    def near(self, group, x, y=None, z=None):
        """Nodes of a group inside a box; x, y, z are (lo, hi) or None."""
        ids = np.unique(self.q[np.isin(self.g, [i for i, n in enumerate(self.names) if n.startswith(group)])])
        for k, w in enumerate((x, y, z)):
            if w is not None:
                ids = ids[(self.X[ids, k] >= w[0] - 1e-6) & (self.X[ids, k] <= w[1] + 1e-6)]
        return ids

    def spread(self, f, ids, point, F, Mo=(0, 0, 0)):
        """Statically equivalent nodal forces (RBE3 style) for a force and moment at a point."""
        ids = np.asarray(ids)
        r = self.X[ids] - np.asarray(point, float)
        n = len(ids)
        W = np.zeros((6, 3 * n))
        for k in range(3):
            W[k, k::3] = 1
        W[3, 1::3], W[3, 2::3] = -r[:, 2], r[:, 1]
        W[4, 0::3], W[4, 2::3] = r[:, 2], -r[:, 0]
        W[5, 0::3], W[5, 1::3] = -r[:, 1], r[:, 0]
        w = W.T @ np.linalg.lstsq(W @ W.T, np.r_[F, Mo], rcond=1e-9)[0]
        np.add.at(f, (ids[:, None] * 6 + np.arange(3)).ravel(), w)

    def equipment(self):
        """[(name, mass kg, position mm, node ids)] for everything that is not hull shell."""
        D = self.D
        C, Y = D['components'], D['layout']
        dep = D['hull']['depth'] * 1000
        out = []
        foot = lambda x, y, l, w, g='bottom': self.near(g, (x - l / 2 - 14, x + l / 2 + 14), (y - w / 2 - 14, y + w / 2 + 14))
        for i, (x, y, z) in enumerate(Y['payload']):
            b = C['payload_block']
            out.append((f'payload {i + 1}', b['mass_kg'] + .12, (x, y, z), foot(x, y, b['l_mm'], b['w_mm'])))
        for i, (x, y, z) in enumerate(Y['battery']):
            b = C['battery']
            out.append((f'battery {i + 1}', b['mass_kg'], (x, y, z), foot(x, y, b['l_mm'], b['w_mm'])))
        for k in [q for q in ('esc', 'power_box', 'avionics_box', 'battery_12v') if q in Y and q in C]:
            x, y, z = Y[k]
            out.append((k, C[k]['mass_kg'], (x, y, z), foot(x, y, C[k]['l_mm'], C[k]['w_mm'])))
        bed = self.near('engine bed', (-1, 1e5), None, (self.o['bed_top'] - .1, 1e5))
        mz = Y['propeller'][2] + (Y['motor'][0] - Y['propeller'][0]) * np.tan(np.radians(D['propulsion']['shaft_angle_deg']))
        out.append(('motor and thrust block', C['motor']['mass_kg'] + C['motor_mount']['mass_kg'] + C['thrust_bearing']['mass_kg'] + C['coupling']['mass_kg'] + .2, (Y['motor'][0], 0, mz), bed))
        tr = self.near('transom', (-1, 1), (-60, 60), (20, 200))
        out.append(('rudder and bracket', C['rudder']['mass_kg'] + C['rudder_bracket']['mass_kg'] + C['servo']['mass_kg'], (Y['rudder'][0], 0, 40), tr))
        out.append(('tube, strut, prop', C['shaft']['tube_mass_kg'] + C['strut']['mass_kg'] + .2, (200, 0, -20), self.near('bottom', (0, 420), (-30, 30))))
        for k, m in (('estop', C['estop']['mass_kg']), ('disconnect', C['disconnect']['mass_kg']), ('mast', C['mast']['mass_kg'])):
            x, y = Y[k]
            d = self.near('deck', (x - 60, x + 60), (y - 60, y + 60))
            out.append((k, m, (x, y, dep + 20), d))
        hx = D['structure']['hatch_x_mm']
        out.append(('hatch cover', .75, (sum(hx) / 2, 0, dep + 30), self.near('coaming', (-1, 1e5), None, (dep + 1, 1e5))))
        out.append(('wiring', C['wiring']['mass_kg'], tuple(Y['wiring_cg']), self.near('bottom', (300, 1100), None)))
        have = sum(e[1] for e in out) + sum(self.mass().values())
        rest = D['mass_kg']['all_up'] - have                                    # margin, foam, fillets, paint: smeared over the shell
        self.smear = max(rest, 0) / 1000 / self.sh.area.sum()
        return out

    def relief(self, f, eq):
        """Add inertia loads that balance f. Returns (f_total, linear acceleration g, angular)."""
        nodal = np.zeros(len(self.X))
        am = self.sh.area * (self.sh.rt + self.smear) / 4
        for k in range(4):
            np.add.at(nodal, self.q[:, k], am)
        pts = np.vstack([self.X] + [np.array(e[2])[None] for e in eq])
        ms = np.r_[nodal, [e[1] / 1000 for e in eq]]
        cg = (ms[:, None] * pts).sum(0) / ms.sum()
        r = pts - cg
        I = np.einsum('i,ijk->jk', ms, np.einsum('ij,ij->i', r, r)[:, None, None] * np.eye(3) - np.einsum('ij,ik->ijk', r, r))
        F = f.reshape(-1, 6)
        tot = F[:, :3].sum(0)
        mo = (np.cross(self.X - cg, F[:, :3]) + F[:, 3:]).sum(0)
        a, al = tot / ms.sum(), np.linalg.solve(I, mo)
        acc = a + np.cross(al, r)
        g = f.copy()
        n = len(self.X)
        for k in range(3):
            g[k::6] -= nodal * acc[:n, k]
        for j, e in enumerate(eq):
            self.spread(g, e[3], e[2], -e[1] / 1000 * acc[n + j])
        self.cg, self.mtot = cg, ms.sum() * 1000
        return g, a / 9810., al

    def solve_free(self, f):
        """Solve with six statically determinate supports; reactions are zero because f is balanced."""
        i0 = self.grid[1, 1][0][-1]; i1 = self.grid[1, -1][0][-1]; i2 = self.grid[len(self.xs) - 3, 1][0][0]
        fix = np.array([6 * i0, 6 * i0 + 1, 6 * i0 + 2, 6 * i1, 6 * i1 + 2, 6 * i2 + 2])
        if not hasattr(self.sh, 'K'):
            self.sh.assemble()
        return self.sh.solve(f, fix)

    def evaluate(self, u, skip=()):
        """{group: (max utilisation, material, element)} with nodal averaging inside each group and bay."""
        E, Q = self.sh.strains(u)
        if not hasattr(self.sh, '_rec'):
            self.sh.recovery(self.g * 2 + (self.sh.c[:, 1] > 0))
        E = self.sh.recovered(E)
        res, field = {}, np.zeros(len(self.q))
        for i, n in enumerate(self.names):
            m = np.where(self.g == i)[0]
            ut = self.lam[n].utilisation(E[m])
            crack = ut.pop('crack', None)
            best = max(ut, key=lambda k: ut[k].max())
            allu = np.max([ut[k] for k in ut], 0)
            tau = self.lam[n].shear_util(Q[m].mean(1), M.ROLLING_BIRCH if n == 'knee' else M.ROLLING)
            if getattr(self, 'no_shear', None) is not None and not self.no_shear[m].all():
                tau = np.where(self.no_shear[m], 0, tau)
            field[m] = allu.mean(1)
            j = np.unravel_index(ut[best].argmax(), ut[best].shape)
            res[n] = dict(u=float(ut[best].max()), mat=best, el=int(m[j[0]]), at=self.sh.c[m[j[0]]], shear=float(tau.max()), crack=float(crack.max()) if crack is not None else 0,
                          by={k: float(v.max()) for k, v in ut.items()})
        self.E, self.Qs = E, Q
        return res, field

    def clear_shear(self):
        """Largest rolling-shear use of the bottom after evaluate(), without the elements that touch an inside web or bed: they lie under its fillets and tape, and at the blunt end of a web linear shear has no limit.
        Also returns the value with them."""
        pl = np.unique(self.q[np.array([n.startswith(('floor', 'engine', 'knee', 'stringer')) for n in self.names])[self.g]])
        out = np.zeros(2)
        for i, n in enumerate(self.names):
            if n.startswith('bottom'):
                m = np.where(self.g == i)[0]
                tau = self.lam[n].shear_util(self.Qs[m].mean(1), M.ROLLING)
                free = ~np.isin(self.q[m], pl).any(1)
                out = np.maximum(out, [tau[free].max() if free.any() else 0, tau.max()])
        return out

    def bay(self, x0, x1):
        """Bottom elements between two stations."""
        b = np.array([self.names[g].startswith('bottom') for g in self.g])
        return np.where(b & (self.sh.c[:, 0] > x0) & (self.sh.c[:, 0] < x1))[0]

    def panel_deflection(self, u, x0, x1):
        """Largest normal deflection of the bottom panel relative to the straight line keel-chine at the same station [mm]."""
        w = 0
        for i, x in enumerate(self.xs):
            if x0 <= x <= x1:
                for sg in (1, -1):
                    b = self.grid[i, sg][0]
                    U = u.reshape(-1, 6)[b][:, :3]
                    s = np.linspace(0, 1, 2)
                    lin = U[0] + self.fb[:, None] * (U[-1] - U[0])
                    t = self.X[b[-1]] - self.X[b[0]]
                    n = np.cross([1, 0, 0], t / np.linalg.norm(t))
                    w = max(w, np.abs((U - lin) @ n).max())
        return w
