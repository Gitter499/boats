"""Shared plumbing: paths, live design loader, result records, figure style. Units everywhere in this track: N, mm, MPa, tonne, s."""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
import numpy as np
import yaml

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
RAW = Path(os.environ.get('FEA_RAW', '/tmp/claude-0/s/025081690439/scratchpad/fea'))
if not RAW.parent.exists():
    RAW = Path('/tmp/boats_fea')
FIGS, PARTS = HERE / 'figs', HERE / 'parts'
for _p in (RAW, FIGS, PARTS):
    _p.mkdir(parents=True, exist_ok=True)
G = 9.81
sys.path[:0] = [str(ROOT / 'engineering'), str(ROOT / 'shared/cad')]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def pep():
    """(design dict, lines module) read fresh from the repository."""
    return yaml.safe_load((ROOT / 'pep/design.yaml').read_text()), _load('pep_lines', ROOT / 'pep/cad/lines.py')


def rb():
    return yaml.safe_load((ROOT / 'roboboat/design.yaml').read_text()), _load('rb_lines', ROOT / 'roboboat/cad/lines.py')


def design_hash():
    h = hashlib.sha256()
    for f in ('pep/design.yaml', 'roboboat/design.yaml', 'pep/cad/lines.py', 'roboboat/cad/lines.py', 'shared/cad/propeller.py'):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:12]


def _py(o):
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


class Part:
    """One script's results. FoS checks carry the required factor written down before the run."""

    def __init__(self, name):
        self.name, self.d = name, dict(name=name, checks=[], verification=[], recommendations=[], limits=[], data={})

    def fos(self, id, boat, claim, method, stress, fos, req, unit='MPa', test='', case=''):
        ok = bool(fos >= req)
        self.d['checks'].append(dict(id=id, boat=boat, claim=claim, method=method, value=round(float(stress), 3), unit=unit,
                                     criterion=f'FoS >= {req}', fos=round(float(fos), 2), margin=round(float(fos / req - 1), 3), **{'pass': ok},
                                     closed_by_test=test, case=case))
        print(f'{"PASS" if ok else "FAIL"} {id:34s} {stress:10.3g} {unit:6s} FoS {fos:6.2f} (need {req})')
        return ok

    def lim(self, id, boat, claim, method, value, unit, criterion, margin, test='', case=''):
        ok = bool(margin >= 0)
        self.d['checks'].append(dict(id=id, boat=boat, claim=claim, method=method, value=round(float(value), 4), unit=unit, criterion=criterion,
                                     fos=None, margin=round(float(margin), 3), **{'pass': ok}, closed_by_test=test, case=case))
        print(f'{"PASS" if ok else "FAIL"} {id:34s} {value:10.3g} {unit:6s} [{criterion}] margin {margin:+.2f}')
        return ok

    def verify(self, case, reference, computed, expected, tol_pct):
        e = 100 * (computed / expected - 1)
        self.d['verification'].append(dict(case=case, reference=reference, computed=round(float(computed), 6), expected=round(float(expected), 6),
                                           error_pct=round(float(e), 2), **{'pass': bool(abs(e) <= tol_pct)}))
        print(f'{"ok  " if abs(e) <= tol_pct else "BAD "} {case:58s} {computed:12.5g} vs {expected:12.5g}  {e:+.2f}%')

    def rec(self, s): self.d['recommendations'].append(s)
    def note(self, s): self.d['limits'].append(s)

    def save(self):
        (PARTS / f'{self.name}.json').write_text(json.dumps(self.d, indent=1, default=_py))


# ---- figures: reference palette of the dataviz skill, light surface
C = dict(blue='#257de0', orange='#f47230', aqua='#00b894', yellow='#f2a600', ink='#191919', ink2='#666666', grid='#e6e6e6', good='#0aac23', bad='#dc3c3d')
SEQ = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e']


def seqmap():
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list('blue', SEQ)


def plt():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as p
    p.rcParams.update({'font.size': 9, 'axes.edgecolor': C['ink2'], 'axes.labelcolor': C['ink'], 'text.color': C['ink'], 'xtick.color': C['ink2'],
                       'ytick.color': C['ink2'], 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': C['grid'],
                       'grid.linewidth': .6, 'axes.axisbelow': True, 'lines.linewidth': 2, 'figure.dpi': 130, 'savefig.bbox': 'tight',
                       'axes.titlesize': 10, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left', 'legend.frameon': False})
    return p


def surf3d(ax, xyz, faces, val=None, vmax=None, cmap=None, edge=False, alpha=1.0, color='#dddddd'):
    """Shell or solid surface coloured by one scalar per face."""
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    pc = Poly3DCollection([xyz[f] for f in faces], linewidths=.12 if edge else 0, edgecolors='#8a8a8a' if edge else 'none', alpha=alpha)
    if val is None:
        pc.set_facecolor(color)
    else:
        pc.set_array(np.asarray(val, float))
        pc.set_cmap(cmap or seqmap())
        pc.set_clim(0, vmax or np.nanmax(val))
    ax.add_collection3d(pc)
    if val is not None and not edge:
        pc.set_edgecolor('face')
    lo, hi = xyz.min(0), xyz.max(0)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(np.maximum(hi - lo, 1e-3))
    ax.grid(False)
    ax.set_axis_off()
    return pc


def sh(cmd, cwd=None, timeout=600):
    r = subprocess.run((['nice', '-n', '5'] if os.nice(0) < 5 else []) + cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env={**os.environ, 'OMP_NUM_THREADS': '1'})
    return r
