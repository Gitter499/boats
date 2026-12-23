"""Shared inputs for the seakeeping and flooding tracks: designs, mass properties from the CAD assembly, results format.

Nothing here copies a dimension. Mass properties and part meshes come from `<boat>/cad/build.py:build()` (read only, nothing is
exported) and are cached under $BOATS_SK_CACHE, keyed by the content of design.yaml + cad/*.py.
"""
import atexit
import functools
import hashlib
import importlib.util
import json
import os
import pickle
import shutil
import sys
import tempfile
from pathlib import Path
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'engineering'))
from navarch import G, RHO_BRACKISH, RHO_FRESH, RHO_AIR, NU   # noqa: E402

CACHE = Path(os.environ.get('BOATS_SK_CACHE', Path(tempfile.gettempdir()) / 'boats_seakeeping'))
CACHE.mkdir(parents=True, exist_ok=True)
RHO = dict(pep=RHO_BRACKISH, roboboat=RHO_FRESH)


@functools.cache
def _frozen(boat):
    """Copy of design.yaml and lines.py taken once per process, so an edit in mid-run cannot mix two designs."""
    d = Path(tempfile.mkdtemp(prefix='boats_')) / boat
    atexit.register(shutil.rmtree, d.parent, ignore_errors=True)
    (d / 'cad').mkdir(parents=True)
    for f in ('design.yaml', 'cad/lines.py'): shutil.copy(ROOT / boat / f, d / f)
    design_hash(boat), assembly(boat)
    return d


def design(boat): return yaml.safe_load((_frozen(boat) / 'design.yaml').read_text())


@functools.cache
def design_hash(boat):
    h = hashlib.sha256()
    for f in ('design.yaml', 'cad/lines.py', 'cad/build.py'):
        h.update((ROOT / boat / f).read_bytes())
    return h.hexdigest()[:12]


def _load(path, name):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def lines(boat): return _load(_frozen(boat) / 'cad/lines.py', f'lines_{boat}')


@functools.cache
def assembly(boat):
    """List of parts: name, group, mass [kg], com [m], inertia about com [kg m2], volume [m3], verts, faces [m]."""
    f = CACHE / f'asm_{boat}_{design_hash(boat)}.pkl'
    if f.exists():
        return pickle.loads(f.read_bytes())
    import cadquery as cq
    for k in ('lines', 'util', 'propeller'):
        sys.modules.pop(k, None)
    sys.path[:0] = [str(ROOT / 'shared/cad'), str(ROOT / boat / 'cad')]
    a = _load(ROOT / boat / 'cad/build.py', f'build_{boat}').build()[0]
    out = []
    for p in a.parts:
        s, m = p['shape'], p['mass'] or 0.0
        vol = s.Volume() * 1e-9
        v, t = s.tessellate(.8, .4)
        try:
            i = np.array(cq.Shape.matrixOfInertia(s)) * 1e-15 * (m / vol if vol > 1e-9 else 0)
        except Exception:
            i = np.zeros((3, 3))
        out.append(dict(name=p['name'], group=p['group'], mass=m, com=np.array(p['com']) / 1e3, inertia=i, volume=vol,
                        verts=np.array([q.toTuple() for q in v]) / 1e3, faces=np.array(t, int)))
    f.write_bytes(pickle.dumps(out))
    for k in ('lines', 'util', 'propeller'):
        sys.modules.pop(k, None)
    return out


def mass_props(parts, keep=lambda n: True, move=None):
    """Mass, CG and inertia tensor about the CG. move: {name prefix: dxyz} shifts parts, e.g. a payload that slid."""
    ps = [p for p in parts if p['mass'] and keep(p['name'])]
    m = np.array([p['mass'] for p in ps])
    c = np.array([p['com'] + sum((np.array(d) for k, d in (move or {}).items() if p['name'].startswith(k)), np.zeros(3)) for p in ps])
    cg = (m[:, None] * c).sum(0) / m.sum()
    inertia = np.zeros((3, 3))
    for p, mi, r in zip(ps, m, c - cg):
        inertia += p['inertia'] + mi * (r @ r * np.eye(3) - np.outer(r, r))
    return dict(mass=float(m.sum()), cg=cg, inertia=inertia)


def no_payload(n): return not n.startswith('payload block')


def silhouette(parts, zwl, axis=1, res=.004):
    """Projected area above the waterline [m2], height of its centroid above the water and its other coordinate, from the CAD meshes
    (overlaps counted once). axis 1 = seen from the side, 0 = from ahead."""
    from PIL import Image, ImageDraw
    o = 0 if axis == 1 else 1
    im = Image.new('1', (int(4.0 / res), int(1.6 / res)))
    d = ImageDraw.Draw(im)
    for p in parts:
        if p['volume'] <= 0: continue
        for t in p['verts'][p['faces']]:
            d.polygon([((q[o] + 1.0) / res, (q[2] + .4) / res) for q in t], fill=1)
    a = np.asarray(im, bool)
    z = (np.arange(a.shape[0]) + .5) * res - .4 - zwl
    x = (np.arange(a.shape[1]) + .5) * res - 1.0
    a = a[z > 0]
    n = max(a.sum(), 1)
    return a.sum() * res ** 2, float((a.sum(1) * z[z > 0]).sum() / n), float((a.sum(0) * x).sum() / n)


class Results:
    def __init__(self, track, boats):
        self.d = dict(track=track, design_hash='+'.join(f'{b}:{design_hash(b)}' for b in boats), checks=[], verification=[],
                      recommendations=[], limits=[])

    def verify(self, case, reference, computed, expected, tol_pct, unit=''):
        err = 100 * (computed - expected) / expected if expected else float('nan')
        self.d['verification'].append(dict(case=case, reference=reference, computed=round(float(computed), 5), expected=round(float(expected), 5),
                                           unit=unit, error_pct=round(float(err), 2), tolerance_pct=tol_pct, **{'pass': bool(abs(err) <= tol_pct)}))

    def check(self, id, boat, claim, method, value, unit, criterion, margin, ok, test):
        r = lambda x: round(float(x), 4) if isinstance(x, (int, float, np.floating, np.integer)) else x
        self.d['checks'].append(dict(id=id, boat=boat, claim=claim, method=method, value=r(value), unit=unit, criterion=criterion,
                                     margin=r(margin), **{'pass': bool(ok)}, closed_by_test=test))

    def save(self, folder, data=None):
        if data is not None:
            self.d['data'] = data
        t = json.dumps(self.d, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
        t = json.loads(t, parse_constant=lambda _: None)                  # inf (never happened) and nan become null: strict JSON has neither
        Path(folder, 'results.json').write_text(json.dumps(t, indent=1, allow_nan=False))
        return self.d
