"""Shared plumbing for the propulsion track: design files, physical constants, results format, chart style."""
import hashlib, json, os, sys
from pathlib import Path
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('NUMBA_NUM_THREADS', '1')
import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'engineering'))
from navarch import G, NU, P_ATM, P_VAP, RHO_AIR, RHO_BRACKISH, RHO_FRESH, M_PER_MILE   # noqa: E402

PEP = yaml.safe_load((ROOT / 'pep/design.yaml').read_text())
RB = yaml.safe_load((ROOT / 'roboboat/design.yaml').read_text())
PARTS = yaml.safe_load((HERE / 'data/parts.yaml').read_text()) if (HERE / 'data/parts.yaml').exists() else {}
OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
FIGS = HERE / 'figs'; FIGS.mkdir(exist_ok=True)
RHO = RHO_BRACKISH


def design_hash():
    h = hashlib.sha256()
    for f in ('pep/design.yaml', 'roboboat/design.yaml'):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:12]


def check(id, boat, claim, method, value, unit, criterion, margin, ok, closed_by):
    return dict(id=id, boat=boat, claim=claim, method=method, value=_r(value), unit=unit, criterion=criterion,
                margin=_r(margin), **{'pass': bool(ok)}, closed_by_test=closed_by)


def verif(case, ref, computed, expected, tol_pct):
    e = 100 * (computed / expected - 1)
    return dict(case=case, reference=ref, computed=_r(computed), expected=_r(expected), error_pct=round(float(e), 2),
                **{'pass': bool(abs(e) <= tol_pct)}, tolerance_pct=tol_pct)


def _r(x):
    if x is None or isinstance(x, (str, bool)): return x
    x = float(x)
    return None if not np.isfinite(x) else float(f'{x:.4g}')


def save(name, **kw):
    """Each stage writes out/<name>.json; run.py merges them into results.json."""
    (OUT / f'{name}.json').write_text(json.dumps(kw, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else float(o)))


def load(name): return json.loads((OUT / f'{name}.json').read_text())


def hull_model(app_n=None, mass=None):
    """Savitsky hull for design.yaml as it stands now. app_n: appendage drag at 10 m/s, N (default: gear.py for design.yaml)."""
    from navarch import savitsky as sv
    import gear
    if app_n is None: app_n = sum(gear.drag_parts(gear.as_designed(), 10.0)[0].values())
    H = PEP['hull']; cd = app_n / (.5 * RHO * 100 * .045)
    return sv.PlaningHull(mass=mass or PEP['mass_kg']['all_up'], beam=H['chine_beam'], deadrise=H['deadrise_deg'], lcg=PEP['lcg_from_transom'], vcg=PEP['vcg_above_keel'],
                          shaft_angle=PEP['propulsion']['shaft_angle_deg'], shaft_arm=.075, rho=RHO, appendage_area=.045, appendage_cd=cd, air_area=.17)


_DT = {}


def drag_table(basis=None, app_n=None):
    """Hull drag against speed. 'table' = pep/design.yaml; 'savitsky' = recomputed for the hull in design.yaml above 5 m/s; 'max' = the larger."""
    if '_basis' not in _DT: _DT['_basis'] = yaml.safe_load((HERE / 'data/settings.yaml').read_text())['drag_basis']
    basis = basis or _DT['_basis']; k = (basis, app_n)
    if k not in _DT:
        t = np.array(PEP['hydro']['resistance'], float); v = np.unique(np.r_[t[:, 0], np.arange(0, 14.1, .5)]); y = np.interp(v, t[:, 0], t[:, 1])
        y = np.where(v > t[-1, 0], t[-1, 1] * (v / t[-1, 0]) ** 1.55, y)                      # beyond the table
        if basis != 'table':
            from navarch import savitsky as sv
            h = hull_model(app_n)
            for i in np.where(v >= 5)[0]:
                r = sv.equilibrium(h, v[i])
                if r: y[i] = max(y[i], r['drag']) if basis == 'max' else r['drag']
        _DT[k] = (v, y)
    v_, y_ = _DT[k]
    return lambda x: np.interp(x, v_, y_)


# chart style: palette from the dataviz skill reference (validated order)
C = dict(blue='#257de0', orange='#f47230', aqua='#00b894', yellow='#f2a600', magenta='#ee7fac', green='#008a17',
         violet='#6a4ce2', red='#ec4647', ink='#191919', ink2='#666666', grid='#e6e6e6')
SER = [C[k] for k in ('blue', 'orange', 'aqua', 'yellow', 'magenta', 'green', 'violet', 'red')]


def plt():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as p
    p.rcParams.update({'figure.facecolor': 'white', 'axes.facecolor': 'white', 'axes.edgecolor': C['grid'], 'axes.labelcolor': C['ink2'],
                       'axes.titlecolor': C['ink'], 'axes.titlesize': 10.5, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left',
                       'axes.labelsize': 9, 'xtick.color': C['ink2'], 'ytick.color': C['ink2'], 'xtick.labelsize': 8.5, 'ytick.labelsize': 8.5,
                       'axes.grid': True, 'grid.color': C['grid'], 'grid.linewidth': .8, 'axes.spines.top': False, 'axes.spines.right': False,
                       'lines.linewidth': 2, 'lines.solid_capstyle': 'round', 'legend.frameon': False, 'legend.fontsize': 8.5,
                       'font.family': 'DejaVu Sans', 'axes.prop_cycle': matplotlib.cycler(color=SER), 'figure.dpi': 130})
    return p


def refline(ax, y, text, x=None, axis='y'):
    f = ax.axhline if axis == 'y' else ax.axvline
    f(y, color=C['ink2'], lw=1.5, dashes=(6, 4), zorder=1)
    if axis == 'y':
        ax.annotate(text, (1, y), xycoords=('axes fraction', 'data'), ha='right', va='bottom', fontsize=8, color=C['ink2'], xytext=(0, 2), textcoords='offset points')
    else:
        ax.annotate(text, (y, 1), xycoords=('data', 'axes fraction'), ha='left', va='top', fontsize=8, color=C['ink2'], xytext=(3, -2), textcoords='offset points')
