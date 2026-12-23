"""Dimensioned drawing sheets (PDF plus PNG preview) from cadquery shapes or 2-D outlines. Used by both boats.

    import sys; sys.path.insert(0, 'shared/cad')
    from drawing import Sheet

    s = Sheet('Motor plate', boat='Monongahela', number='M-08', material='6061-T6, 6 mm', qty=1, size='B',
              rev_paths=['pep/design.yaml', 'pep/cad'])
    f = s.view(solid, 'right', at=(120, 150), scale=1, title='Front')     # hidden lines are dashed
    f.dim((0, -80, 40), (0, 80, 40), offset=12)                          # ends in model coordinates [mm]; the text is the true length
    f.dim((0, 0), (30, 0), offset=-10, along='h', text='30 ±0.1')         # 2-D points are (right, up) in the view
    f.dia((0, 0, 0), 36, angle=45, text='Ø36 H8')
    f.leader((0, 25, 0), 'M5, 4 places', dx=20, dy=15)
    s.view(solid, 'front', at=(280, 150), scale=1, title='Section A-A', cut=('y', 0))
    s.outline([pts1, pts2], at=(120, 60), scale=.5)                      # closed 2-D loops, same dimension calls
    s.notes(['Break all edges 0.5.'], at=(12, 60))
    s.table([['x', 'y'], [0, 1.5]], at=(300, 120), widths=[20, 20])
    s.save('out/motor_plate')                                            # writes .pdf and .png

Sheet positions are mm from the bottom left corner. `at` is where the middle of the view lands. A PDF printed at "actual size" is to scale.
size: 'A' letter, 'B' tabloid (default), 'C', 'D', 'A4', 'A3', 'A2', 'A1', or (width, height) in mm for a plotter roll.
scale: 1 full size, 0.5 half size. Leave it out to fit the view into `fit=(w, h)`.

Named views, all third-angle, for a boat with x forward, y to port, z up:
    top     from above      right = +x  up = +y        bottom  from below     right = +x  up = -y
    front   from -y (stbd)  right = +x  up = +z        back    from +y (port) right = -x  up = +z
    right   from +x (bow)   right = +y  up = +z        left    from -x (aft)  right = -y  up = +z
    iso     pictorial
Any other direction: pass (view_from, right) as two 3-vectors.

Dates and revisions come from the last git commit that touched `rev_paths`, so a rerun without design changes gives the same sheet. A '+' after the revision
means those files have changes that are not committed.
"""
import datetime
import subprocess
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.patches import Polygon as MplPolygon, PathPatch   # noqa: E402
from matplotlib.path import Path as MplPath           # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SIZES = {'A': (279.4, 215.9), 'B': (431.8, 279.4), 'C': (558.8, 431.8), 'D': (863.6, 558.8), 'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594)}
VIEWS = {'top': ((0, 0, 1), (1, 0, 0)), 'bottom': ((0, 0, -1), (1, 0, 0)), 'front': ((0, -1, 0), (1, 0, 0)), 'back': ((0, 1, 0), (-1, 0, 0)),
         'right': ((1, 0, 0), (0, 1, 0)), 'left': ((-1, 0, 0), (0, -1, 0)), 'iso': ((-1, -1.2, .9), (1.2, -1, 0))}
THICK, THIN, INK, DIM = .5, .22, '#111111', '#1f3f7a'
PT = 72 / 25.4                                        # points per mm
plt.rcParams.update({'font.family': 'DejaVu Sans', 'pdf.fonttype': 42, 'hatch.linewidth': .35})


def git_rev(paths=()):
    """(short hash with '+' if dirty, ISO date) of the last commit touching paths, or of HEAD."""
    run = lambda *a: subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    p = ['--', *map(str, paths)] if paths else []
    r = run('log', '-1', '--format=%h %cs', *p).split()
    if not r:
        return 'none', datetime.date.today().isoformat()
    return r[0] + ('+' if run('status', '--porcelain', '-uno', *p) else ''), r[1]


def _shape(s):
    import cadquery as cq
    if isinstance(s, cq.Workplane):
        v = s.vals()
        return v[0] if len(v) == 1 else cq.Compound.makeCompound(v)
    if isinstance(s, (list, tuple)):
        return cq.Compound.makeCompound([_shape(q) for q in s])
    return s


def _basis(view):
    d, r = (np.array(q, float) for q in (VIEWS[view] if isinstance(view, str) else view))
    d /= np.linalg.norm(d)
    r = r - d * (r @ d)
    r /= np.linalg.norm(r)
    return d, r, np.cross(d, r)


def project(shape, view='top', tol=.05):
    """Hidden-line removal. Returns (visible, hidden, smooth): lists of (n,2) polylines in view coordinates [mm]."""
    from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    from OCP.BRepLib import BRepLib
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopoDS import TopoDS
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    d, r, _ = _basis(view)
    h = HLRBRep_Algo()
    h.Add(_shape(shape).wrapped)
    h.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*map(float, d)), gp_Dir(*map(float, r)))))
    h.Update()
    h.Hide()
    t = HLRBRep_HLRToShape(h)

    def lines(*comps):
        out = []
        for c in comps:
            if c is None or c.IsNull():
                continue
            BRepLib.BuildCurves3d_s(c)
            e = TopExp_Explorer(c, TopAbs_EDGE)
            while e.More():
                q = GCPnts_QuasiUniformDeflection(BRepAdaptor_Curve(TopoDS.Edge_s(e.Current())), tol)
                if q.IsDone():
                    out.append(np.array([(q.Value(i).X(), q.Value(i).Y()) for i in range(1, q.NbPoints() + 1)]))
                e.Next()
        return out
    return lines(t.VCompound(), t.OutLineVCompound()), lines(t.HCompound(), t.OutLineHCompound()), lines(t.Rg1LineVCompound())


class View:
    """One view on a sheet. Made by Sheet.view or Sheet.outline; add dimensions to it."""

    def __init__(self, sheet, basis, scale, offset, box):
        self.s, self.basis, self.scale, self.off, self.box = sheet, basis, scale, np.array(offset, float), box

    def flat(self, p):
        """Model point (3-D, or 2-D already in the view) to view coordinates [mm]."""
        p = np.array(p, float)
        return p if len(p) == 2 else np.array([p @ self.basis[1], p @ self.basis[2]])

    def at(self, p):
        """Model point to sheet position [mm]."""
        return self.flat(p) * self.scale + self.off

    def dim(self, a, b, offset=8, along=None, text=None, shift=0, size=2.6):
        """Dimension from a to b. offset [sheet mm] to the left of the direction a->b (negative: right). along: 'h' or 'v' for a horizontal or vertical
        measure, else aligned. text: replaces the length, or a format with {} for it, e.g. '{} ±0.1'. shift moves the text along the line."""
        A, B, fa, fb = self.at(a), self.at(b), self.flat(a), self.flat(b)
        u = {'h': np.array([1., 0]), 'v': np.array([0, 1.])}.get(along)
        if u is None:
            u = (B - A) / np.linalg.norm(B - A)
        if (B - A) @ u < 0:
            u = -u
        n = np.array([-u[1], u[0]])
        val = abs((fb - fa) @ u)
        lab = f'{val:.1f}'.rstrip('0').rstrip('.')
        lab = lab if text is None else text.replace('{}', lab)
        lev = (A @ n if offset * (A - B) @ n >= 0 else B @ n) + offset     # clear of the outer end
        P, Q = (q + n * (lev - q @ n) for q in (A, B))
        sg = np.sign(offset) or 1
        for q, e in ((A, P), (B, Q)):
            if np.linalg.norm(e - q) > 1.5:
                self.s.line([q + n * sg * 1, e + n * sg * 1.5], THIN, DIM)
        L = np.linalg.norm(Q - P)
        tw = self.s.text_width(lab, size)
        inside = L > 9
        if inside:
            self.s.arrow(Q, P); self.s.arrow(P, Q)
        else:
            self.s.arrow(P - u * 6, P); self.s.arrow(Q + u * 6, Q); self.s.line([P, Q], THIN, DIM)
        ang = np.degrees(np.arctan2(u[1], u[0]))
        ang = ang - 180 if ang > 90.1 else ang + 180 if ang <= -89.9 else ang
        t = np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang))])
        up = np.array([-t[1], t[0]])
        c = (P + Q) / 2 + t * shift + up * 1.0
        if tw + 2 > L and not shift:                                       # does not fit between the arrows: put it past the far end
            end = Q if t @ u > 0 else P
            c = end + t * ((7 if not inside else 1.5) + tw / 2) + up * 1.0
            self.s.line([end, end + t * ((7 if not inside else 1.5) + tw)], THIN, DIM)
        self.s.text(c, lab, size, DIM, ha='center', va='bottom', rot=ang)
        return self

    def dia(self, c, d, angle=45, text=None, out=8, size=2.6):
        """Diameter: a leader from the circle at `angle` degrees."""
        t = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
        p = self.at(c) + t * d / 2 * self.scale
        return self._lead(p, p + t * out, text or f'Ø{d:g}', size)

    def radius(self, c, r, angle=45, text=None, out=8, size=2.6):
        return self.dia(c, 2 * r, angle, text or f'R{r:g}', out, size)

    def leader(self, p, text, dx=12, dy=10, size=2.6):
        """Arrow to point p, text at (dx, dy) sheet mm from it. Text may hold line breaks."""
        q = self.at(p)
        return self._lead(q, q + [dx, dy], text, size)

    def _lead(self, p, e, text, size):
        s = 1 if e[0] >= p[0] else -1
        self.s.arrow(e, p)
        self.s.line([e, e + [3 * s, 0]], THIN, DIM)
        self.s.text(e + [4 * s, 0], text, size, DIM, ha='left' if s > 0 else 'right', va='center')
        return self

    def center(self, p, r=5):
        """Centre mark, r in model mm."""
        q, k = self.at(p), r * self.scale + 1.5
        for t in ((1, 0), (0, 1)):
            t = np.array(t) * k
            self.s.line([q - t, q + t], THIN, INK, dash=(8, 2, 2, 2))
        return self

    def centerline(self, a, b, over=4):
        A, B = self.at(a), self.at(b)
        t = (B - A) / np.linalg.norm(B - A) * over
        self.s.line([A - t, B + t], THIN, INK, dash=(12, 2, 2, 2))
        return self

    def line(self, pts, width=THIN, color=INK, dash=None):
        """Extra polyline in model coordinates."""
        self.s.line([self.at(p) for p in pts], width, color, dash)
        return self

    def label(self, p, text, size=2.6, color=INK, dx=0, dy=0, **k):
        self.s.text(self.at(p) + [dx, dy], text, size, color, **{'ha': 'center', 'va': 'center', **k})
        return self


class Sheet:
    def __init__(self, title, boat='', number='', material='', qty=1, scale_note=None, size='B', rev_paths=(), team='', frame=True, tolerance='±0.5 unless noted'):
        self.w, self.h = SIZES[size] if isinstance(size, str) else size
        self.fig = plt.figure(figsize=(self.w / 25.4, self.h / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set(xlim=(0, self.w), ylim=(0, self.h))
        self.ax.axis('off')
        self.meta = dict(title=title, boat=boat, number=number, material=material, qty=qty, team=team, tol=tolerance)
        self.rev, self.date = git_rev(rev_paths)
        self.scales, self.scale_note, self.framed = [], scale_note, frame
        self._mpl = None

    # ---- primitives, sheet mm
    def line(self, pts, width=THICK, color=INK, dash=None):
        p = np.array(pts, float)
        ln, = self.ax.plot(p[:, 0], p[:, 1], color=color, lw=width * PT, solid_capstyle='round', solid_joinstyle='round')
        if dash:
            ln.set_dashes([q / max(width, .05) * .22 for q in dash])
        return ln

    def arrow(self, tail, tip, color=DIM, size=2.4):
        a, b = np.array(tail, float), np.array(tip, float)
        t = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        n = np.array([-t[1], t[0]])
        self.line([a, b - t * size * .8], THIN, color)
        self.ax.add_patch(MplPolygon([b, b - t * size + n * size * .17, b - t * size - n * size * .17], closed=True, fc=color, ec='none'))

    def text(self, p, s, size=2.6, color=INK, ha='left', va='baseline', rot=0, bold=False, box=False):
        """size is the capital height in mm."""
        return self.ax.text(p[0], p[1], s, fontsize=size / .73 * PT, color=color, ha=ha, va=va, rotation=rot, rotation_mode='anchor', weight='bold' if bold else 'normal',
                            linespacing=1.35, bbox=dict(fc='white', ec='none', pad=.6) if box else None)

    def text_width(self, s, size):
        from matplotlib.textpath import TextPath
        return max(TextPath((0, 0), q or ' ', size=size / .73).get_extents().width for q in s.split('\n'))

    # ---- content
    def _place(self, pts, at, scale, fit):
        p = np.concatenate(pts)
        lo, hi = p.min(0), p.max(0)
        if scale is None:
            k = min(np.array(fit or (self.w * .4, self.h * .4)) / np.maximum(hi - lo, 1e-6))
            scale = next((q for q in (10, 5, 4, 3, 2, 1.5, 1, .75, .5, .4, .25, .2, .15, .125, .1, .075, .05, .025, .02, .01) if q <= k), k)
        self.scales.append(scale)
        return scale, np.array(at, float) - (lo + hi) / 2 * scale, (lo, hi)

    def _title(self, v, title):
        if title:
            lo, hi = v.box
            y = lo[1] * v.scale + v.off[1]
            v.title = self.text(((lo[0] + hi[0]) / 2 * v.scale + v.off[0], y - v.title_gap), title + f'   ({self._sc(v.scale)})', 3, INK, ha='center', va='top', bold=True)

    @staticmethod
    def _sc(k): return f'{k:g}:1' if k >= 1 else f'1:{1 / k:.3g}'

    def view(self, shape, view='top', at=(100, 100), scale=None, fit=None, title=None, hidden=True, smooth=False, cut=None, title_gap=14, color=INK, width=THICK):
        """Projected view of a cadquery shape. cut=(axis, value) removes the half nearest the viewer and hatches the cut faces."""
        import cadquery as cq
        s, b = _shape(shape), _basis(view)
        hatch = []
        if cut:
            i = 'xyz'.index(cut[0])
            bb = s.BoundingBox()
            lo, hi = np.array([bb.xmin, bb.ymin, bb.zmin]) - 5, np.array([bb.xmax, bb.ymax, bb.zmax]) + 5
            if b[0][i] > 0: hi[i] = cut[1]
            else: lo[i] = cut[1]
            s = s.intersect(cq.Solid.makeBox(*map(float, hi - lo), cq.Vector(*map(float, lo))))
            for f in s.Faces():
                n = f.normalAt()
                if abs(abs(n.toTuple()[i]) - 1) < 1e-4 and abs(f.Center().toTuple()[i] - cut[1]) < 1e-3:
                    ring = lambda w: np.array([(q.toTuple() @ b[1], q.toTuple() @ b[2]) for q in _walk(w)])
                    hatch.append([ring(f.outerWire()), *map(ring, f.innerWires())])
        vis, hid, smo = project(s, view)
        k, off, box = self._place(vis or hid, at, scale, fit)
        v = View(self, b, k, off, box)
        v.title_gap = title_gap
        for rings in hatch:
            self._fill([r * k + off for r in rings], hatch='/////')
        if hidden:
            for q in hid: self.line(q * k + off, THIN, '#777777', dash=(4, 2))
        if smooth:
            for q in smo: self.line(q * k + off, THIN * .7, '#999999')
        for q in vis: self.line(q * k + off, width, color)
        self._title(v, title)
        return v

    def outline(self, loops, at=(100, 100), scale=None, fit=None, title=None, closed=True, title_gap=14, fill=None, color=INK, width=THICK):
        """2-D loops, each (n,2) in mm. Returns a View for dimensions."""
        loops = [np.array(q, float) for q in loops]
        k, off, box = self._place(loops, at, scale, fit)
        v = View(self, (np.array([0, 0, 1.]), np.array([1., 0, 0]), np.array([0, 1., 0])), k, off, box)
        v.title_gap = title_gap
        if fill:
            self._fill([q * k + off for q in loops], fc=fill)
        for q in loops:
            self.line((np.r_[q, q[:1]] if closed else q) * k + off, width, color)
        self._title(v, title)
        return v

    def _fill(self, rings, hatch=None, fc='none'):
        vs, cs = [], []
        for r in rings:
            vs += [*r, r[0]]
            cs += [MplPath.MOVETO] + [MplPath.LINETO] * (len(r) - 1) + [MplPath.CLOSEPOLY]
        self.ax.add_patch(PathPatch(MplPath(vs, cs), fc=fc, ec='#8a8a8a' if hatch else 'none', hatch=hatch, lw=0))

    def notes(self, lines, at=(12, 60), size=2.6, title='Notes', width=None, number=True):
        """Numbered notes, first line at `at`, running down. width [mm] wraps the text. Returns the y below the last line."""
        x, y = at
        step = size * 1.75
        if title:
            self.text((x, y), title, size * 1.15, bold=True)
            y -= step * 1.15
        for i, q in enumerate(lines, 1):
            pre = f'{i}. ' if number else ''
            for j, r in enumerate(self._wrap(q, size, width - 5 if width else None)):
                if j == 0 and pre:
                    self.text((x, y), pre, size)
                self.text((x + (5 if pre else 0), y), r, size)
                y -= step
        return y

    def _wrap(self, s, size, width):
        out = []
        for para in s.split('\n'):
            cur = ''
            for w in para.split(' '):
                t = (cur + ' ' + w).strip()
                if width and cur and self.text_width(t, size) > width:
                    out.append(cur); cur = w
                else:
                    cur = t
            out.append(cur)
        return out

    def table(self, rows, at, widths, size=2.3, row=None, title=None, align='center'):
        """Table with its top left corner at `at`. First row is the heading. align: 'center', 'left' or a list per column. Returns the y of its bottom edge."""
        x, y = at
        row = row or size * 2
        if title:
            self.text((x, y + 1.5), title, size * 1.2, bold=True)
        al = [align] * len(widths) if isinstance(align, str) else align
        xs = x + np.r_[0, np.cumsum(widths)]
        for i, r in enumerate(rows):
            for j, c in enumerate(r):
                p = (xs[j] + 1.2, 'left') if al[j] == 'left' and i else ((xs[j] + xs[j + 1]) / 2, 'center')
                self.text((p[0], y - (i + .5) * row), str(c), size, ha=p[1], va='center_baseline', bold=i == 0)
        for i in range(len(rows) + 1):
            self.line([(x, y - i * row), (xs[-1], y - i * row)], THIN if i != 1 else THIN * 1.8)
        for q in xs:
            self.line([(q, y), (q, y - len(rows) * row)], THIN)
        return y - len(rows) * row

    def _frame(self):
        m, W, H = 6, 176, 30
        self.line([(m, m), (self.w - m, m), (self.w - m, self.h - m), (m, self.h - m), (m, m)], .5)
        x0, y0 = self.w - m - W, m
        self.line([(x0, y0), (x0, y0 + H), (x0 + W, y0 + H)], .5)
        for y in (10, 20): self.line([(x0, y0 + y), (x0 + W, y0 + y)], THIN)
        sc = self.scale_note or ', '.join(dict.fromkeys(self._sc(k) for k in self.scales)) or '-'
        d = self.meta
        cells = [(20, [(0, 116, 'PART', d['title']), (116, 60, 'BOAT', d['boat'])]),
                 (10, [(0, 116, 'MATERIAL', d['material']), (116, 20, 'QTY', d['qty']), (136, 40, 'SCALE', sc)]),
                 (0, [(0, 30, 'DRAWING', d['number']), (30, 20, 'UNITS', 'mm'), (50, 66, 'TOLERANCE', d['tol']), (116, 28, 'DATE', self.date), (144, 32, 'REVISION', self.rev)])]
        for y, row in cells:
            for x, w, k, t in row:
                self.line([(x0 + x, y0 + y), (x0 + x, y0 + y + 10)], THIN)
                self.text((x0 + x + 1.2, y0 + y + 7.4), k, 1.5, '#666666')
                t = str(t)
                z = min(3.4 if k in ('PART', 'BOAT') else 2.7, 2.7 * (w - 3) / max(self.text_width(t, 2.7), 1e-6))
                self.text((x0 + x + 1.5, y0 + y + 2.2), t, z, bold=k in ('PART', 'BOAT', 'DRAWING'))

    def save(self, path, dpi=130, png=True):
        """Write path.pdf and path.png. Returns the PDF path."""
        if self.framed:
            self._frame()
        p = Path(path)
        p = p.with_suffix('') if p.suffix in ('.pdf', '.png') else p
        p.parent.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(f'{p}.pdf', metadata={'CreationDate': None, 'Title': f"{self.meta['number']} {self.meta['title']}".strip()})
        if png:
            self.fig.savefig(f'{p}.png', dpi=dpi)
            from PIL import Image
            Image.open(f'{p}.png').convert('RGB').quantize(48).save(f'{p}.png', optimize=True)
        plt.close(self.fig)
        return Path(f'{p}.pdf')


def _walk(w, tol=.1):
    """Ordered points round a wire."""
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    from OCP.TopAbs import TopAbs_REVERSED
    e, out = BRepTools_WireExplorer(w.wrapped), []

    class P(np.ndarray):
        def toTuple(self): return np.asarray(self)
    while e.More():
        q = GCPnts_QuasiUniformDeflection(BRepAdaptor_Curve(e.Current()), tol)
        pts = [(q.Value(i).X(), q.Value(i).Y(), q.Value(i).Z()) for i in range(1, q.NbPoints() + 1)]
        if e.Current().Orientation() == TopAbs_REVERSED:
            pts = pts[::-1]
        out += [np.array(p).view(P) for p in pts[:-1]]
        e.Next()
    return out


if __name__ == '__main__':                            # self-test: a plate with a bore
    import cadquery as cq
    a = cq.Workplane('XY').box(80, 50, 10).faces('>Z').workplane().hole(20).faces('>Z').workplane().rect(60, 30, forConstruction=True).vertices().hole(5)
    s = Sheet('Test plate', boat='Test', number='T-01', material='6061-T6, 10 mm', qty=2)
    t = s.view(a, 'top', at=(110, 180), scale=1.5, title='Top')
    t.dim((-40, 25, 0), (40, 25, 0), 10).dim((-40, -25, 0), (-40, 25, 0), 10).dia((0, 0, 0), 20, 80, 'Ø20 H8', 9).center((0, 0, 0), 12)
    t.dim((30, -15, 0), (40, -15, 0), -24, 'h')
    s.view(a, 'front', at=(110, 90), scale=1.5, title='Section A-A', cut=('y', 0)).dim((40, 0, -5), (40, 0, 5), -8)
    s.view(a, 'iso', at=(320, 180), scale=1.5, hidden=False)
    s.notes(['Break all edges 0.5 mm.', 'This is a long note that has to be wrapped because it does not fit on one line of the sheet at this size.'], at=(12, 50), width=120)
    s.table([['x', 'y'], [0, 1.5], [10, 2.5]], at=(300, 90), widths=[20, 20], title='Table')
    import tempfile
    print(s.save(Path(tempfile.gettempdir()) / 'drawing_test'))
