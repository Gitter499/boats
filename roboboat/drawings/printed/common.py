"""Shared by the printed-part scripts: fastener sizes, export and print checks. Each script runs alone:  python roboboat/drawings/printed/pylon.py"""
import json
import sys
from pathlib import Path
import cadquery as cq
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import params as P                                      # noqa: E402,F401

OUT = HERE / 'out'
CLR = {'M2': 2.4, 'M3': 3.4, 'M4': 4.5, 'M5': 5.5, 'M6': 6.6}      # clearance holes
INS = {'M3': (4.0, 6.5), 'M4': (5.6, 8.5), 'M5': (6.4, 10.0)}      # heat-set insert hole diameter, depth: check against the kit bought
RHO = {'ASA': 1.07, 'PETG': 1.27, 'PA6-CF': 1.17}


def box(x, y, z, at=(0, 0, 0), r=0):
    b = cq.Workplane('XY').box(x, y, z)
    return (b.edges('|Z').fillet(r) if r else b).translate(at)


def cyl(d, h, at=(0, 0, 0), axis='z'):
    pl = {'z': 'XY', 'x': 'YZ', 'y': 'XZ'}[axis]
    c = cq.Workplane(pl).circle(d / 2).extrude(h if axis != 'y' else -h)
    return c.translate(at)


def rod(p, q, d):
    p, q = np.array(p, float), np.array(q, float)
    v = q - p
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, float(np.linalg.norm(v)), cq.Vector(*p), cq.Vector(*v)))


def part(name, shape, qty, fasteners, material='ASA', infill=40, down=(0, 0, -1), note='', color=(.95, .72, .12), min_wall=2.4):
    """down: the direction that faces the print bed."""
    s = shape.val() if isinstance(shape, cq.Workplane) else shape
    if isinstance(shape, cq.Workplane) and len(shape.vals()) > 1:
        s = cq.Compound.makeCompound(shape.vals())
    return dict(name=name, shape=s, qty=qty, fasteners=fasteners, material=material, infill=infill, down=down, note=note, color=color, min_wall=min_wall)


def to_bed(p):
    """Turn the part so that `down` points at the bed, and put it on z = 0."""
    d = np.array(p['down'], float); d /= np.linalg.norm(d)
    s, z = p['shape'], np.array([0, 0, -1.])
    ax, c = np.cross(d, z), d @ z
    if np.linalg.norm(ax) > 1e-6:
        s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(*ax), float(np.degrees(np.arccos(np.clip(c, -1, 1)))))
    elif c < 0:
        s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    b = s.BoundingBox()
    return s.translate(cq.Vector(-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def first_hit(tri, fn, o, d):
    """Distance along each ray to the next triangle, and how square it is hit. Plain numpy, no extra packages."""
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    T, Cb = np.full(len(o), np.inf), np.zeros(len(o))
    for i in range(len(o)):
        h = np.cross(d[i], e2)
        a = np.einsum('ij,ij->i', e1, h)
        with np.errstate(divide='ignore', invalid='ignore'):
            f, q = 1 / a, o[i] - tri[:, 0]
            u = f * np.einsum('ij,ij->i', q, h)
            c = np.cross(q, e1)
            v, t = f * (c @ d[i]), f * np.einsum('ij,ij->i', e2, c)
        ok = (np.abs(a) > 1e-12) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-2)
        if ok.any():
            k = np.where(ok)[0][np.argmin(t[ok])]
            T[i], Cb[i] = t[k], abs(fn[k] @ d[i])
    return T, Cb


def check(p, stl):
    """Watertight, size on the bed, thinnest wall (rays through 700 surface points), unsupported overhang, mass."""
    import trimesh
    m = trimesh.load(stl)
    b = m.extents
    pts, fi = trimesh.sample.sample_surface(m, 700, seed=1)
    n = m.face_normals[fi]
    o = pts - n * 1e-3
    t, cosb = first_hit(m.triangles, m.face_normals, o, -n)
    t = t[cosb > .9]                                       # opposite faces nearly parallel: a real wall, not an edge
    nz, zc = m.face_normals[:, 2], m.triangles_center[:, 2]
    over = m.area_faces[(nz < -.75) & (zc > .3)].sum()
    vol = p['shape'].Volume() / 1000
    skin = min(1., .12 * m.area / 100 / max(vol, 1e-6))    # four 0.4 mm walls and shells are solid, the rest is infill
    g = vol * RHO[p['material']] * (skin + (1 - skin) * p['infill'] / 100)
    r = dict(qty=p['qty'], material=p['material'], infill_pct=p['infill'], mass_g=round(g), size_mm=[round(float(q), 1) for q in b], watertight=bool(m.is_watertight),
             thinnest_wall_mm=round(float(np.percentile(t, .5)), 1) if len(t) else None, overhang_cm2=round(float(over) / 100, 1), fasteners=p['fasteners'], note=p['note'])
    r['fits_bed'] = bool(sorted(b[:2])[0] <= P.BED[0] and sorted(b[:2])[1] <= P.BED[1] and b[2] <= P.BED[2])
    r['ok'] = r['watertight'] and r['fits_bed'] and (r['thinnest_wall_mm'] or 9) >= p['min_wall'] - .15
    return r


def export(parts, save=True):
    """Writes STEP and STL in print position, returns the checks. save: also update out/parts.json."""
    OUT.mkdir(exist_ok=True)
    rep = {}
    for p in parts:
        fn = p['name'].replace(' ', '_')
        s = to_bed(p)
        cq.exporters.export(cq.Workplane(obj=s), str(OUT / f'{fn}.step'))
        s.exportStl(str(OUT / f'{fn}.stl'), .08, .25)
        rep[p['name']] = r = check(p, OUT / f'{fn}.stl')
        print(('ok   ' if r['ok'] else 'CHECK'), p['name'], {k: r[k] for k in ('mass_g', 'size_mm', 'thinnest_wall_mm', 'overhang_cm2', 'watertight', 'fits_bed')})
    if save:
        write(rep)
    return rep


def write(rep, keep=True):
    f = OUT / 'parts.json'
    old = json.loads(f.read_text()) if keep and f.exists() else {}
    f.write_text(json.dumps(dict(sorted({**old, **rep}.items())), indent=1))
