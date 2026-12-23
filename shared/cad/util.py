"""CadQuery helpers shared by both boats. All CAD is in millimetres."""
import json
from pathlib import Path
import numpy as np
import cadquery as cq
import ezdxf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
from OCP.TopoDS import TopoDS
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer


def v(p): return cq.Vector(float(p[0]), float(p[1]), float(p[2]))


def spline_edge(pts):
    return cq.Edge.makeSpline([v(p) for p in pts])


def poly_face(pts):
    return cq.Face.makeFromWires(cq.Wire.makePolygon([v(p) for p in pts], close=True))


def sew(faces, tol=0.05):
    s = BRepBuilderAPI_Sewing(tol)
    for f in faces:
        s.Add(f.wrapped)
    s.Perform()
    ex = TopExp_Explorer(s.SewedShape(), TopAbs_SHELL)
    solid = BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(ex.Current())).Solid()
    r = cq.Solid(solid)
    return r if r.Volume() > 0 else cq.Solid(solid.Reversed())


def loft_sections(sections):
    """Ruled loft through closed polygons with equal vertex counts."""
    wires = [cq.Wire.makePolygon([v(p) for p in s], close=True) for s in sections]
    return cq.Solid.makeLoft(wires, True)


def foil(chord, thickness, camber=0.0, n=24):
    """Closed 2-D section (x 0..chord, y), NACA 4-digit thickness with a parabolic mean line, blunt-ish trailing edge."""
    b = np.linspace(0, np.pi, n)
    x = (1 - np.cos(b)) / 2
    t = thickness / chord
    yt = 5 * t * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1015 * x ** 4) + .10 * t * x
    yc = 4 * camber / chord * x * (1 - x)
    up, lo = np.c_[x, yc + yt], np.c_[x, yc - yt]
    return np.r_[up, lo[-1:0:-1]] * chord


def dxf_polylines(path, layers):
    """layers: {layer: [(points Nx2, closed)]} in mm. CUT is red, ENGRAVE is blue."""
    d = ezdxf.new('R2010', setup=True)
    d.units = ezdxf.units.MM
    m = d.modelspace()
    col = {'CUT': 1, 'ENGRAVE': 5, 'DRILL': 3}
    for name, items in layers.items():
        d.layers.add(name, color=col.get(name, 7))
        for it in items:
            if it[0] == 'circle':
                m.add_circle(it[1], it[2], dxfattribs={'layer': name})
            elif it[0] == 'text':
                m.add_text(it[2], height=it[3] if len(it) > 3 else 12, dxfattribs={'layer': name}).set_placement(it[1])
            else:
                m.add_lwpolyline([tuple(map(float, p)) for p in it[1]], close=it[2], dxfattribs={'layer': name})
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    d.saveas(path)


class Assembly:
    """Collects parts with colour, mass and position; exports STEP, STL and a viewer manifest."""

    def __init__(self, name):
        self.name, self.parts = name, []

    def add(self, name, shape, color, mass=None, at=None, alpha=1.0, group='', density=None, com=None):
        s = shape.val() if isinstance(shape, cq.Workplane) else shape
        if isinstance(shape, cq.Workplane) and len(shape.vals()) > 1:
            s = cq.Compound.makeCompound(shape.vals())
        if at is not None:
            s = s.moved(at if isinstance(at, cq.Location) else cq.Location(cq.Vector(*at)))
        if density is not None:
            mass = s.Volume() * 1e-9 * density
        c = com if com is not None else s.Center().toTuple()
        self.parts.append(dict(name=name, shape=s, color=color, alpha=alpha, mass=mass, com=c, group=group))
        return s

    def mass_table(self):
        rows = [(p['name'], p['mass'], *[x / 1000 for x in p['com']]) for p in self.parts if p['mass']]
        m = np.array([r[1:] for r in rows], float)
        tot = m[:, 0].sum()
        return rows, tot, (m[:, 0:1] * m[:, 1:]).sum(0) / tot

    def bbox(self):
        b = cq.Compound.makeCompound([p['shape'] for p in self.parts]).BoundingBox()
        return dict(x=(b.xmin, b.xmax), y=(b.ymin, b.ymax), z=(b.zmin, b.zmax))

    def export(self, out: Path, stl=True):
        out.mkdir(parents=True, exist_ok=True)
        a = cq.Assembly(name=self.name)
        for p in self.parts:
            a.add(p['shape'], name=p['name'], color=cq.Color(*p['color'], p['alpha']))
        a.export(str(out / f'{self.name}.step'))
        man = []
        if stl:
            (out / 'view').mkdir(exist_ok=True)
            for p in self.parts:
                fn = p['name'].replace(' ', '_').replace('/', '-') + '.stl'
                p['shape'].exportStl(str(out / 'view' / fn), 0.6, 0.35)
                man.append(dict(name=p['name'], file=fn, color=p['color'], alpha=p['alpha'], group=p['group'], mass=p['mass']))
            (out / 'view' / 'manifest.json').write_text(json.dumps(man, indent=1))


def interference(a, allow=()):
    """Pairs of parts that overlap by more than 0.5 cm3. Wiring placeholder is ignored."""
    out = []
    ps = [p for p in a.parts if p['name'] != 'wiring and fasteners']
    bb = [p['shape'].BoundingBox() for p in ps]
    for i in range(len(ps)):
        for j in range(i + 1, len(ps)):
            A, B = bb[i], bb[j]
            if A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin or A.zmax < B.zmin or B.zmax < A.zmin:
                continue
            vol = ps[i]['shape'].intersect(ps[j]['shape']).Volume() / 1000
            if vol > .5 and frozenset((ps[i]['name'], ps[j]['name'])) not in allow:
                out.append((ps[i]['name'], ps[j]['name'], round(vol, 1)))
    return out
