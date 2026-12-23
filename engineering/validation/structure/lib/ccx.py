"""CalculiX driver: writes decks, runs ccx on one core, parses .dat and .frd."""
import re
import numpy as np
from .common import RAW, sh


def fmt(ids, per=12):
    ids = [str(int(i)) for i in ids]
    return '\n'.join(','.join(ids[i:i + per]) + ',' for i in range(0, len(ids), per)) + '\n'


class Deck:
    def __init__(self, name):
        self.name, self.dir = name, RAW / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self.s = [f'*HEADING\n{name}\n']

    def nodes(self, xyz):
        self.s.append('*NODE, NSET=NALL\n' + ''.join(f'{i + 1},{p[0]:.7g},{p[1]:.7g},{p[2]:.7g}\n' for i, p in enumerate(xyz)))
        return self

    def elements(self, conn, typ, eset, start=1):
        out = [f'*ELEMENT, TYPE={typ}, ELSET={eset}\n']
        for i, c in enumerate(conn):
            l = [i + start] + [int(q) + 1 for q in c]
            out.append(','.join(map(str, l[:16])) + (',\n' + ','.join(map(str, l[16:])) if len(l) > 16 else '') + '\n')
        self.s.append(''.join(out))
        return start + len(conn)

    def add(self, txt):
        self.s.append(txt if txt.endswith('\n') else txt + '\n')
        return self

    def nset(self, name, ids0): return self.add(f'*NSET, NSET={name}\n' + fmt(np.asarray(ids0) + 1))
    def elset(self, name, ids1): return self.add(f'*ELSET, ELSET={name}\n' + fmt(ids1))
    def iso(self, name, E, nu, rho=0): return self.add(f'*MATERIAL, NAME={name}\n*ELASTIC\n{E},{nu}\n' + (f'*DENSITY\n{rho}\n' if rho else ''))

    def ortho(self, name, m, rho=0):
        """Orthotropic by engineering constants; the third direction repeats direction 2."""
        return self.add(f"*MATERIAL, NAME={name}\n*ELASTIC, TYPE=ENGINEERING CONSTANTS\n{m['E1']:.6g},{m['E2']:.6g},{m['E2']:.6g},{m['nu12']},{m['nu12']},.3,{m['G12']:.6g},{m['G13']:.6g},\n{m['G23']:.6g},293.\n"
                        + (f'*DENSITY\n{rho or m["rho"]:.6g}\n'))

    def forces(self, f6, start=0):
        """*CLOAD lines from a (n,3) or (n,6) nodal array."""
        f = np.asarray(f6)
        o = []
        for i, j in zip(*np.nonzero(np.abs(f) > 1e-12)):
            o.append(f'{i + 1 + start},{j + 1},{f[i, j]:.6g}\n')
        return ''.join(o)

    def run(self, timeout=900):
        (self.dir / f'{self.name}.inp').write_text(''.join(self.s))
        for e in ('frd', 'dat'):
            (self.dir / f'{self.name}.{e}').unlink(missing_ok=True)
        r = sh(['ccx', self.name], cwd=self.dir, timeout=timeout)
        self.log = r.stdout + r.stderr
        if 'Job finished' not in self.log or '*ERROR' in self.log:
            raise RuntimeError(f'ccx failed for {self.name}: ' + self.log[-1500:])
        return self

    def frd(self):
        """{'DISP': [array per step], 'STRESS': ...} as (max node id + 1, ncomp) arrays indexed by node number - 1; also node coords and elements."""
        res, cur, xyz = {}, None, {}
        with open(self.dir / f'{self.name}.frd') as f:
            mode = None
            for l in f:
                k = l[:5]
                if k == '    2':
                    mode = 'n'
                elif k == '    3':
                    mode = 'e'
                elif l[:4] == ' -4 ':
                    cur = l[5:13].strip()
                    res.setdefault(cur, []).append({})
                    mode = 'r'
                elif l[:3] == ' -3':
                    mode = None
                elif l[:3] == ' -1' and mode == 'n':
                    xyz[int(l[3:13])] = [float(l[13 + 12 * i:25 + 12 * i]) for i in range(3)]
                elif l[:3] == ' -1' and mode == 'r':
                    s = l[13:].rstrip('\n')
                    res[cur][-1][int(l[3:13])] = [float(s[12 * i:12 * i + 12]) for i in range(len(s) // 12)]
        n = max(xyz) if xyz else 0
        X = np.full((n, 3), np.nan)
        for i, p in xyz.items():
            X[i - 1] = p
        out = {}
        for k, steps in res.items():
            out[k] = []
            for d in steps:
                m = len(next(iter(d.values())))
                a = np.full((n, m), np.nan)
                for i, w in d.items():
                    a[i - 1, :len(w)] = w
                out[k].append(a)
        return X, out

    def freqs(self):
        t = (self.dir / f'{self.name}.dat').read_text()
        b = t.split('E I G E N V A L U E   O U T P U T')[1].split('P A R T I C I P A T I O N')[0]
        return np.array([float(m.group(4)) for m in re.finditer(r'^\s+(\d+)\s+(\S+E\S+)\s+(\S+E\S+)\s+(\S+E\S+)\s+(\S+E\S+)', b, re.M)])


def mises(s): return np.sqrt(.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2) + 3 * (s[:, 3] ** 2 + s[:, 4] ** 2 + s[:, 5] ** 2))


def principal(s):
    m = np.zeros((len(s), 3, 3))
    m[:, 0, 0], m[:, 1, 1], m[:, 2, 2] = s[:, 0], s[:, 1], s[:, 2]
    m[:, 0, 1] = m[:, 1, 0] = s[:, 3]
    m[:, 1, 2] = m[:, 2, 1] = s[:, 4]
    m[:, 0, 2] = m[:, 2, 0] = s[:, 5]
    m = np.nan_to_num(m)
    return np.linalg.eigvalsh(m)


def step_mesh(step, h, name, refine=None, order=2, algo=10, glue=False):
    """Tetrahedral mesh (C3D10) of a STEP file, or of a list of (dim, tag) builders. Returns xyz, conn (ccx order), surface triangles."""
    import gmsh
    gmsh.initialize(['gmsh', '-nt', '1'])
    gmsh.option.setNumber('General.Terminal', 0)
    gmsh.model.add(name)
    for q in ([step] if not isinstance(step, (list, tuple)) else step):
        gmsh.model.occ.importShapes(str(q))
    if glue:                                                                   # several bodies that share their touching faces
        v = gmsh.model.occ.getEntities(3)
        gmsh.model.occ.fragment(v[:1], v[1:])
    gmsh.model.occ.synchronize()
    gmsh.option.setNumber('Mesh.MeshSizeMax', h)
    gmsh.option.setNumber('Mesh.MeshSizeMin', h / 6)
    gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 10)
    gmsh.option.setNumber('Mesh.Algorithm3D', algo if algo else 1)
    if refine:                                                                 # list of (x, y, z, radius, size)
        fs = []
        for x, y, z, r, s in refine:
            f = gmsh.model.mesh.field.add('Ball')
            for k, w in (('XCenter', x), ('YCenter', y), ('ZCenter', z), ('Radius', r), ('VIn', s), ('VOut', h), ('Thickness', r)):
                gmsh.model.mesh.field.setNumber(f, k, w)
            fs.append(f)
        m = gmsh.model.mesh.field.add('Min')
        gmsh.model.mesh.field.setNumbers(m, 'FieldsList', fs)
        gmsh.model.mesh.field.setAsBackgroundMesh(m)
    gmsh.model.mesh.generate(3)
    gmsh.model.mesh.setOrder(order)
    if order == 2:
        try:
            gmsh.model.mesh.optimize('HighOrder')
        except Exception:
            pass
    tag, xyz, _ = gmsh.model.mesh.getNodes()
    xyz = xyz.reshape(-1, 3)
    idx = np.zeros(int(tag.max()) + 1, int)
    idx[tag.astype(int)] = np.arange(len(tag))
    et, _, en = gmsh.model.mesh.getElements(3)
    k = {2: 11, 1: 4}[order]
    c = idx[en[list(et).index(k)].astype(int)].reshape(-1, 10 if order == 2 else 4)
    if order == 2:
        c = c[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]                              # gmsh -> CalculiX node order
    st, _, sn = gmsh.model.mesh.getElements(2)
    k2 = {2: 9, 1: 2}[order]
    tri = idx[sn[list(st).index(k2)].astype(int)].reshape(-1, 6 if order == 2 else 3)
    gmsh.finalize()
    used = np.unique(c)
    m = np.full(len(xyz), -1)
    m[used] = np.arange(len(used))
    return xyz[used], m[c], m[tri]


def tri_load(xyz, tri, traction):
    """Consistent nodal forces of a traction field on 6-node triangles. traction: (ntri,3) force per area."""
    f = np.zeros_like(xyz)
    p = xyz[tri[:, :3]]
    A = .5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    if tri.shape[1] == 6:                                                      # mid-side nodes carry a third each
        for k in (3, 4, 5):
            np.add.at(f, tri[:, k], traction * (A / 3)[:, None])
    else:
        for k in range(3):
            np.add.at(f, tri[:, k], traction * (A / 3)[:, None])
    return f


def tri_geom(xyz, tri):
    p = xyz[tri[:, :3]]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    A = .5 * np.linalg.norm(n, axis=1)
    return p.mean(1), n / np.maximum(2 * A, 1e-12)[:, None], A
