"""Do both boats still work with student-built errors? Monte Carlo over weight, balance, alignment, drag and thrust.

python engineering/validation/tolerance/run.py [n]     reads both design.yaml files and cad/out/summary.json; writes results.json, report.md, figs/
Fast models only (Savitsky/Celano, section hydrostatics, thruster allocation). Motor, battery and heat spread are in ../propulsion (s7_montecarlo).
Spreads are one standard deviation and are judgement, not measurement. Criterion set beforehand: 90 % of builds meet each target.
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import yaml

HERE, ROOT = Path(__file__).parent, Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'engineering'), str(ROOT / 'shared/cad')]
from navarch import RHO_BRACKISH, RHO_FRESH, G, savitsky as sv, sections, stationkeeping as sk

BLUE, ORANGE, INK, INK2 = '#257de0', '#f47230', '#1b2330', '#5b6675'
RNG = np.random.default_rng(7)


def load(boat):
    spec = importlib.util.spec_from_file_location(f'{boat}_lines', ROOT / boat / 'cad/lines.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m, yaml.safe_load((ROOT / boat / 'design.yaml').read_text()), json.loads((ROOT / boat / 'cad/out/summary.json').read_text())


def floats(L, mass, lcg, vcg, rho, n):
    """Trim, GM and keel draft for many builds, from exact solutions at the nominal point and at +-2 spreads of each input (quadratic, no cross terms)."""
    st, h = L.stations(31), np.radians(3)
    par = [np.asarray(q, float)[:n] for q in (mass, lcg, vcg)]
    mid = [q.mean() for q in par]
    step = [2 * q.std() for q in par]

    def solve(m, x, z):
        f = sections.float_at(st, m, x, z, rho)
        return np.array([f['trim'], sections.float_at(st, m, x, z, rho, 3)['gz'] / np.sin(h), f['z0'] - st[-1][0] / 2 * np.tan(np.radians(f['trim']))])
    f0 = solve(*mid)
    y = np.repeat(f0[None], n, 0)
    for j in range(3):
        a, b = (solve(*[mid[i] + (sg * step[j] if i == j else 0) for i in range(3)]) for sg in (1, -1))
        u = ((par[j] - mid[j]) / step[j])[:, None]
        y += u * (a - b) / 2 + u ** 2 * ((a + b) / 2 - f0)
    test = [par[i][0] for i in range(3)]
    return y, float(np.abs(solve(*test) - y[0])[0])               # and the error of the fit in trim for one random build


def pct(x): return [float(q) for q in np.percentile(x, (5, 50, 95))]


# ------------------------------------------------------------------ PEP
TAB_TRIM, TAB_DRAG = -0.13, 1.65          # deg and N per degree of transom tab at 10 m/s, from the dynamics track


def pep(n):
    L, D, S = load('pep')
    v = D['race']['v_cruise']
    app = 25.0 / (.5 * 1010 * 100 * .045)                      # running gear 25 N at 10 m/s (propulsion track)
    X = dict(mass=RNG.normal(1, .03, n) * S['all_up_kg'], lcg=S['lcg_m'] + RNG.normal(0, .012, n), lcg_set=S['lcg_m'] + RNG.normal(0, .005, n), vcg=S['vcg_m'] + RNG.normal(0, .010, n),
             beam=D['hull']['chine_beam'] + RNG.normal(0, .003, n), deadrise=D['hull']['deadrise_deg'] + RNG.normal(0, .5, n),
             shaft=D['propulsion']['shaft_angle_deg'] + RNG.normal(0, .5, n), rough=np.exp(RNG.normal(np.log(4e-4), .4, n)), limit=RNG.normal(0, .3, n))

    def run(i, lcg, tab):
        h = sv.PlaningHull(X['mass'][i], X['beam'][i], X['deadrise'][i], lcg, X['vcg'][i], X['shaft'][i], .075, 1010., X['rough'][i], air_area=.17, appendage_area=.045, appendage_cd=app)
        r = sv.equilibrium(h, v)
        if r is None: return np.nan, np.nan
        return r['porpoising_margin'] - TAB_TRIM * tab, r['drag'] + TAB_DRAG * tab
    built = np.array([run(i, X['lcg'][i], 0) for i in range(n)])
    bal = np.array([run(i, X['lcg_set'][i], 0) for i in range(n)])
    # what the crew does on the water: raise the tabs a degree at a time until the boat rides steadily
    tabs = np.clip(np.ceil((.25 - (bal[:, 0] + X['limit'])) / -TAB_TRIM), 0, 4)
    tuned = np.c_[bal[:, 0] + X['limit'] - TAB_TRIM * tabs, bal[:, 1] + TAB_DRAG * tabs]
    # float: trim and heel at rest
    fl, err = floats(L, X['mass'], X['lcg'], X['vcg'], RHO_BRACKISH, n)
    gz, tcg = fl[:, 1], S['tcg_m'] + RNG.normal(0, .004, n)
    return X, dict(built=built, balanced=bal, tuned=tuned, tabs=tabs, trim=fl[:, 0], gm=gz, heel=np.degrees(np.arctan(tcg / gz)), fit=err)


# ------------------------------------------------------------------ RoboBoat
WINDS = (6.0, 8.0, 10.0)


def robo(n):
    L, D, S = load('roboboat')
    P, W = D['propulsion'], D['windage']
    m, x, z = S['mass_kg'] * RNG.normal(1.03, .04, n), S['lcg_m'] + RNG.normal(0, .012, n), S['vcg_m'] + RNG.normal(0, .012, n)      # builds come out heavy
    fl, err = floats(L, m, x, z, RHO_FRESH, n)
    out = dict(trim=fl[:, 0], heel=np.degrees(np.arctan((S['tcg_m'] + RNG.normal(0, .006, n)) / fl[:, 1])), draft=fl[:, 2], hold={w: [] for w in WINDS}, fwd=[], yaw=[], hold3={w: [] for w in WINDS})
    for i in range(n):
        toe = P['toe_deg'] + RNG.normal(0, 2.0)
        B = sk.allocation_matrix(P['half_l'] + RNG.normal(0, .01), P['half_b'], toe)
        B = B * RNG.normal(.92, .05, 4)                         # each thruster: weed, sag, vendor optimism (mean 8 % down)
        X_dir = lambda d, b=B: sk.max_force(b, d, P['thrust_fwd_n'], P['thrust_rev_n'])
        side, fwd = X_dir((0, 1, 0)), X_dir((1, 0, 0))
        out['fwd'].append(fwd); out['yaw'].append(X_dir((0, 0, 1)))
        B3 = B.copy(); B3[:, 0] = 0                              # one thruster dead
        s3 = X_dir((0, 1, 0), B3)
        cd = RNG.normal(1.1, .12) * RNG.normal(1, .07)
        for w in WINDS:
            need = sk.wind_force(w, W['side_area'], cd)
            out['hold'][w].append(side / need); out['hold3'][w].append(s3 / need)
    return {k: ({w: np.array(x) for w, x in q.items()} if isinstance(q, dict) else np.array(q)) for k, q in out.items()}


def main(n=1200):
    X, p = pep(n)
    r = robo(max(400, n // 2))
    chk = []

    def add(i, boat, claim, ok, criterion, test, need=.90, note=''):
        q = float(np.mean(ok))
        chk.append(dict(id=i, boat=boat, claim=claim, method=f'Monte Carlo, {len(ok)} builds' + note, value=q, unit='share of builds', criterion=f'>= {need:.2f}: {criterion}', margin=q / need - 1, **{'pass': bool(q >= need)}, closed_by_test=test))
    add('tol-porpoise-as-built', 'pep', 'Rides below the published porpoising limit at 10 m/s, straight from the shop, not balanced', p['built'][:, 0] > 0, 'margin above 0 deg', 'Run-up in 1 m/s steps with the tabs flat')
    add('tol-porpoise-balanced', 'pep', 'Same after weighing and moving the payload until the centre of gravity is within 5 mm', p['balanced'][:, 0] > 0, 'margin above 0 deg', 'Two-scale weighing, then the run-up')
    add('tol-porpoise-tabs', 'pep', 'Rides 0.25 deg below the limit once the crew sets the tabs (0 to 4 deg), including 0.3 deg uncertainty in the limit itself', p['tuned'][:, 0] >= .25, 'margin at least 0.25 deg', 'Run-up, tabs raised 1 deg at a time')
    add('tol-pep-drag', 'pep', 'Drag at 10 m/s stays under the 156 N the motor was sized with (136 N + 15 %)', p['tuned'][:, 1] < 156, 'below 156 N', 'Tow test with a luggage scale; logged power')
    add('tol-pep-trim', 'pep', 'Static trim at rest between 0 and 3 deg bow up', (p['trim'] > 0) & (p['trim'] < 3), '0 to 3 deg', 'Float test')
    add('tol-pep-gm', 'pep', 'Static metacentric height above 0.16 m (minimum from the turning study)', p['gm'] > .16, 'above 0.16 m', 'Inclining test')
    add('tol-rb-trim', 'roboboat', 'Trim within 1.5 deg of level', np.abs(r['trim']) < 1.5, 'within 1.5 deg', 'Float test')
    add('tol-rb-heel', 'roboboat', 'Heel within 1 deg of level', np.abs(r['heel']) < 1, 'within 1 deg', 'Float test')
    for w in WINDS[1:]:
        add(f'tol-rb-hold-{w:.0f}', 'roboboat', f'Holds station beam-on in {w:.0f} m/s of wind with 1.3 times the thrust needed', r['hold'][w] > 1.3, 'thrust ratio above 1.3', 'Station keeping in wind; bollard pull sideways')
    add('tol-rb-hold3', 'roboboat', 'Still holds beam-on in 6 m/s with one thruster dead', r['hold3'][6.0] > 1.0, 'thrust ratio above 1', 'Station keeping with one thruster unplugged')
    names = dict(mass='weight', lcg='centre of gravity, fore-aft', vcg='centre of gravity, height', beam='chine beam', deadrise='deadrise', shaft='shaft angle', rough='bottom roughness')
    ok = np.isfinite(p['built'][:, 0])
    from scipy.stats import spearmanr
    sens = {k: [float(spearmanr(X[k][ok], p['built'][ok, j])[0]) for j in (0, 1)] for k in names}
    # convergence of the least certain share
    y = (p['built'][:, 0] > 0).astype(float)
    conv = [float(y[:k].mean()) for k in np.linspace(n / 6, n, 6).astype(int)]
    style = dict(color=INK, fontsize=10, loc='left')
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.9), layout='constrained')
    for q, lab, col in ((p['built'][:, 0], 'as built', ORANGE), (p['tuned'][:, 0], 'balanced, tabs set', BLUE)):
        ax[0].hist(q[np.isfinite(q)], np.linspace(-1.2, 2, 41), color=col, alpha=.75, label=lab)
    ax[0].axvline(0, color=INK2, lw=1); ax[0].annotate('porpoising limit', (0, ax[0].get_ylim()[1] * .97), xytext=(-4, 0), textcoords='offset points', ha='right', va='top', fontsize=8, color=INK2)
    ax[0].set_title('PEP: trim margin at 10 m/s', **style); ax[0].set_xlabel('degrees below the limit'); ax[0].legend(frameon=False, fontsize=8, loc='upper right')
    k = sorted(names, key=lambda a: abs(sens[a][0])); yy = np.arange(len(k))
    ax[1].barh(yy, [sens[a][0] for a in k], .6, color=BLUE); ax[1].set_yticks(yy, [names[a] for a in k]); ax[1].axvline(0, color=INK2, lw=1); ax[1].set_xlim(-1, 1)
    ax[1].set_title('PEP: what moves the margin (rank correlation)', **style)
    for w, col in zip(WINDS[1:], (BLUE, ORANGE)):
        ax[2].hist(r['hold'][w], np.linspace(.8, 4.5, 41), color=col, alpha=.75, label=f'{w:.0f} m/s wind')
    ax[2].axvline(1.3, color=INK2, lw=1); ax[2].annotate('needed: 1.3', (1.3, ax[2].get_ylim()[1] * .97), xytext=(-4, 0), textcoords='offset points', ha='right', va='top', fontsize=8, color=INK2)
    ax[2].set_title('RoboBoat: sideways thrust over wind load', **style); ax[2].set_xlabel('ratio'); ax[2].legend(frameon=False, fontsize=8)
    for a in ax:
        a.spines[['top', 'right']].set_visible(False); a.spines[['left', 'bottom']].set_color('#c9d0d8'); a.tick_params(colors=INK2, labelsize=8); a.grid(axis='x', color='#e8ebef', lw=.8); a.set_axisbelow(True)
    fig.savefig(HERE / 'figs/tolerance.png', dpi=130); plt.close(fig)
    stats = dict(pep_margin_built=pct(p['built'][ok, 0]), pep_margin_tuned=pct(p['tuned'][np.isfinite(p['tuned'][:, 0]), 0]), pep_tab_deg=pct(p['tabs'][np.isfinite(p['tabs'])]), pep_drag=pct(p['tuned'][np.isfinite(p['tuned'][:, 1]), 1]),
                 pep_trim=pct(p['trim']), pep_gm=pct(p['gm']), pep_heel=pct(p['heel']), rb_trim=pct(r['trim']), rb_heel=pct(r['heel']), rb_draft=pct(r['draft']), rb_forward_n=pct(r['fwd']), rb_hold8=pct(r['hold'][8.0]), rb_hold10=pct(r['hold'][10.0]), rb_hold6_three=pct(r['hold3'][6.0]))
    dh = hashlib.sha256(b''.join((ROOT / b / 'design.yaml').read_bytes() for b in ('pep', 'roboboat'))).hexdigest()[:12]
    (HERE / 'results.json').write_text(json.dumps(dict(track='tolerance', design_hash=dh, checks=chk, verification=[dict(case='Share as built with sample size n/6 to n', reference='sampling convergence', computed=conv[-2], expected=conv[-1], error_pct=100 * abs(conv[-2] - conv[-1]), **{'pass': abs(conv[-2] - conv[-1]) < .02})],
        recommendations=['Weigh the PEP boat on two scales and set the centre of gravity to within 5 mm before every event.', 'Set the transom tabs on the water: start flat, add 1 deg whenever the bow starts to nod.'],
        limits=['Spreads are judgement, not measurement.', 'Porpoising limits are empirical curves for prismatic hulls; the time-domain model in ../seakeeping is the better guide and is run for the nominal boat only.'], stats=stats, sensitivity=sens), indent=1))
    lines = ['# Tolerance study', '', f'{n} PEP and {len(r["fwd"])} RoboBoat builds with random errors in weight, balance, alignment, roughness and thrust. Spreads are judgement.', '', '| Result | Boat | Claim | Share of builds | Needed |', '|---|---|---|---:|---:|']
    lines += [f"| {'pass' if c['pass'] else '**FAIL**'} | {c['boat']} | {c['claim']} | {100 * c['value']:.0f} % | {c['criterion'].split(':')[0][3:]} |" for c in chk]
    lines += ['', '![](figs/tolerance.png)', '', '| Quantity | 5 % | median | 95 % |', '|---|---:|---:|---:|'] + [f'| {k} | {a:.2f} | {b:.2f} | {c:.2f} |' for k, (a, b, c) in stats.items()]
    (HERE / 'report.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1200)
