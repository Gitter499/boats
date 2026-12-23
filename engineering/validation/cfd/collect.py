"""Builds results.json, figures and report.md from cases/*/case.json. Missing runs are listed as missing, never filled in."""
import json
import numpy as np
import cases
import equilibrium
import foam
import geom
from navarch import slender

HERE = foam.HERE
FIG = HERE / 'figs'
KAJITANI_CT = {.316: 5.22e-3}                              # Ct measured, SRI 4 m model; table 5 of arXiv 2610.14027 quoting Kajitani et al. (1983)


def runs():
    return {p.parent.name: json.loads(p.read_text()) for p in sorted((HERE / 'cases').glob('*/case.json'))}


def good(r):
    """Usable: finite forces and small drift between the last two averaging windows."""
    f = (r or {}).get('forces')
    return bool(f) and np.isfinite(f['drag']) and 'crash' not in r['solve']['stop'] and abs(f['drag_drift']) < .03 * abs(f['drag'])


def gci(f3, f2, f1, h3, h2, h1):
    """Celik et al. (2008). f3 coarse, f1 fine; h representative cell sizes. Returns order, extrapolated value, GCI fine and medium [%]."""
    r21, r32 = h2 / h1, h3 / h2
    e21, e32 = f2 - f1, f3 - f2
    if e21 == 0 or e32 == 0:
        return dict(p=None, note='no change between grids')
    s = np.sign(e32 / e21)
    p = 1.5
    for _ in range(200):
        q = np.log((r21 ** p - s) / (r32 ** p - s)) if (r21 ** p - s) * (r32 ** p - s) > 0 else 0
        p = .5 * p + .5 * abs(np.log(abs(e32 / e21)) + q) / np.log(r21)
    pu = float(np.clip(p, .5, 2.0))                        # bounded order, so noise cannot fake a small uncertainty
    fx = (r21 ** pu * f1 - f2) / (r21 ** pu - 1)
    return dict(p=float(p), p_used=pu, monotonic=bool(s > 0), extrapolated=float(fx), gci_fine_pct=float(125 * abs(e21 / f1) / (r21 ** pu - 1)),
                gci_medium_pct=float(125 * abs(e21 / f2) * r21 ** pu / (r21 ** pu - 1)) if s > 0 else
                float(150 * abs(max(f1, f2, f3) - min(f1, f2, f3)) / abs(f2)))


def triplet(R, base):
    n = [base + s for s in ('_c', '', '_f')]
    if not all(good(R.get(k)) for k in n):
        return None
    q = [R[k] for k in n]
    h = [1 / r['mesh']['cells'] ** (1 / 3) for r in q]
    out = dict(cells=[r['mesh']['cells'] for r in q])
    for k in ('drag', 'lift', 'drag_p', 'drag_v'):
        v = [r['forces'][k] for r in q]
        out[k] = dict(values=v, **gci(*v, *h))
    return out


def main():
    FIG.mkdir(exist_ok=True)
    R = runs()
    reg = cases.registry()
    ver, chk, rec, lim, lines = [], [], [], [], []
    missing = [n for n in reg if n not in R]
    bad = [n for n in R if not good(R[n])]
    G3 = {b: triplet(R, b) for b in ('wigley_fn0316', 'fridsma_slr6', 'pep_v10_a0', 'cat_v2_a0')}
    unc = lambda b: (G3[b] or {}).get('drag', {}).get('gci_medium_pct')

    # ---- verification
    r = R.get('wigley_fn0316')
    if good(r):
        S = geom.hydrostatics(geom.wigley(), 0, r['draft'])['wetted']
        ct = r['forces']['drag'] / (.5 * r['rho'] * r['speed'] ** 2 * S)
        ref = KAJITANI_CT[.316]
        ver.append(dict(case='Wigley hull Fn 0.316, total resistance coefficient, fixed attitude', reference='Kajitani et al. 1983 (SRI 4 m model)',
                        computed=ct, expected=ref, error_pct=100 * (ct / ref - 1), **{'pass': abs(ct / ref - 1) < .10}))
    for s in (6, 4):
        r = R.get(f'fridsma_slr{s}')
        if good(r):
            f = r['forces']
            for lab, v, x in (('resistance / weight', f['drag'] / r['weight'], r['exp']['r_w']), ('lift / weight', f['lift'] / r['weight'], 1.0)):
                ver.append(dict(case=f'Fridsma planing hull, V/sqrt(L) = {s}, {lab}, held at the measured trim and rise',
                                reference='Fridsma 1969, read from arXiv 1410.1918 fig. 8', computed=v, expected=x, error_pct=100 * (v / x - 1),
                                **{'pass': abs(v / x - 1) < .10}))

    # ---- race boat
    q = cases.pep_data()
    table = np.array(geom.design('pep')['hydro']['resistance'], float)
    pep = []
    for v in (3., 4., 5., 6., 10.):
        n = f'pep_v{v:g}'
        rr = [R.get(n + s) for s in ('_a0', '_a1', '_a2', '_eq')]
        if not all(good(x) for x in rr[:3]):
            continue
        rr = [x for x in rr if good(x)]
        e = equilibrium.solve(rr)
        full, bare = cases.pep_savitsky(v, q), cases.pep_savitsky(v, q, bare=True)
        ex = full['appendage'] + full['air']
        pep.append(dict(v=v, confirmed=len(rr) == 4, **e, savitsky_bare=float(bare['drag']), savitsky_trim=float(bare['tau']), extras=float(ex),
                        total=e['drag'] + ex, savitsky_full=float(full['drag']), table=float(np.interp(v, table[:, 0], table[:, 1]))))
    for p in pep:
        u = unc('pep_v10_a0')
        chk.append(dict(id=f"cfd-pep-drag-{p['v']:g}", boat='pep', claim=f"The resistance table used for sizing covers the CFD drag at {p['v']:g} m/s",
                        method='interFoam RANS at equilibrium attitude + empirical appendage and air drag', value=p['total'], unit='N',
                        criterion=f"<= {p['table']:.0f} N (design.yaml hydro.resistance)", margin=p['table'] / p['total'] - 1,
                        uncertainty_pct=u, **{'pass': p['total'] <= p['table']}, closed_by_test='instrumented tow test'))

    # ---- RoboBoat
    rb = []
    for sh in ('cat', 'catlift', 'demi'):
        for v in (1.5, 2., 2.5):
            rr = [R.get(f'{sh}_v{v:g}{s}') for s in ('_a0', '_eq')]
            if not good(rr[0]):
                continue
            rr = [x for x in rr if good(x)]
            e = equilibrium.solve(rr)
            rb.append(dict(shape=sh, v=v, confirmed=len(rr) == 2, **e))
    D = lambda sh, v: next((x['drag'] for x in rb if x['shape'] == sh and x['v'] == v), None)
    if rb:
        qd = cases.robo_data('cat')
        L = geom.load_lines('roboboat')
        for x in rb:
            if x['shape'] == 'cat':
                off = L.offsets(qd['T'])
                t = slender.total(*off, x['v'], cases.RHO_FRESH, separation=qd['sep'])
                x['michell'] = float(t['total'])
                s = geom.design('roboboat')['hydro']['surge']
                x['table'] = s['lin'] * x['v'] + s['quad'] * x['v'] ** 2
                chk.append(dict(id=f"cfd-robo-drag-{x['v']:g}", boat='roboboat', claim=f"The simulator drag model covers the CFD drag at {x['v']:g} m/s",
                                method='interFoam RANS near equilibrium attitude, bare hulls', value=x['drag'], unit='N', criterion=f"<= {x['table']:.1f} N",
                                margin=x['table'] / x['drag'] - 1, uncertainty_pct=unc('cat_v2_a0'), **{'pass': x['drag'] <= x['table']},
                                closed_by_test='bollard and tow test'))
    for b, g in G3.items():
        if g:
            boat = {'p': 'pep', 'c': 'roboboat'}.get(b[0], 'verification')
            u = g['drag']['gci_medium_pct']
            chk.append(dict(id='cfd-gci-' + b, boat=boat, claim=f'Grid uncertainty of drag, {b}', method='three grids, Celik et al. GCI, bounded order',
                            value=u, unit='%', criterion='<= 5 %', margin=5 - u, **{'pass': u <= 5}, closed_by_test='-'))

    figures(pep, rb, G3)
    # ---- report
    T = lambda h, rows: ['| ' + ' | '.join(h) + ' |', '|' + '---|' * len(h)] + ['| ' + ' | '.join(str(c) for c in q) + ' |' for q in rows] + ['']
    n1 = lambda v, k=1: '-' if v is None else f'{v:.{k}f}'
    lines += ['# CFD validation: calm-water resistance and attitude', '',
              f'Built by `run.py --collect` from {len(R)} runs; {len(missing)} of the {len(reg)} planned runs are missing, {len(bad)} finished runs are not usable.', '']
    if ver:
        lines += ['## Verification against published tank data', ''] + T(['Case', 'Computed', 'Published', 'Error', 'Within 10 %'], [
            (v['case'], f"{v['computed']:.4g}", f"{v['expected']:.4g}", f"{v['error_pct']:+.1f} %", 'yes' if v['pass'] else 'no') for v in ver])
    if pep:
        lines += ['## Race boat', '', 'Bare hull at the attitude where lift, weight, thrust and moments balance.', ''] + T(
            ['Speed m/s', 'Trim deg', 'CFD hull drag N', 'Savitsky hull drag N', 'Savitsky trim deg', 'CFD + appendages + air N', 'Design table N', 'Confirmed by a run there'],
            [(p['v'], n1(p['trim'], 2), n1(p['drag']), n1(p['savitsky_bare']), n1(p['savitsky_trim'], 2), n1(p['total']), n1(p['table'], 0),
              'yes' if p['confirmed'] else 'no') for p in pep]) + ['![Race boat drag](figs/pep_drag.png)', '']
    if rb:
        lines += ['## RoboBoat', ''] + T(['Speed m/s', 'Catamaran N', 'Thin-ship estimate N', 'Interference factor', 'Stern lifted clear N', 'Change', 'Trim deg'], [
            (v, n1(D('cat', v), 2), n1(next((x.get('michell') for x in rb if x['shape'] == 'cat' and x['v'] == v), None), 2),
             n1(D('cat', v) / (2 * D('demi', v)) if D('cat', v) and D('demi', v) else None, 3), n1(D('catlift', v), 2),
             f"{100 * (D('catlift', v) / D('cat', v) - 1):+.1f} %" if D('catlift', v) and D('cat', v) else '-',
             n1(next((x['trim'] for x in rb if x['shape'] == 'cat' and x['v'] == v), None), 2)) for v in (1.5, 2., 2.5)]) + ['![RoboBoat drag](figs/robo_drag.png)', '']
    if any(G3.values()):
        lines += ['## Grid convergence of drag', ''] + T(['Case', 'Cells (coarse, medium, fine)', 'Drag N', 'Observed order', 'Uncertainty of the medium grid'], [
            (b, ', '.join(f'{c:,}' for c in g['cells']), ', '.join(f'{v:.2f}' for v in g['drag']['values']), n1(g['drag'].get('p')),
             f"{g['drag']['gci_medium_pct']:.1f} %") for b, g in G3.items() if g])
    lines += ['## Every run', ''] + T(['Run', 'Stop', 'Cells', 'Trim', 'Drag N', 'Lift N', 'Drift of drag', 'Air under bottom', 'y+ median'], [
        (n, x['solve']['stop'], f"{x['mesh']['cells']:,}", f"{x['trim']:.2f}", n1((x.get('forces') or {}).get('drag'), 2), n1((x.get('forces') or {}).get('lift'), 1),
         f"{100 * x['forces']['drag_drift'] / x['forces']['drag']:+.2f} %" if x.get('forces') else '-',
         f"{100 * (1 - x['hull']['alpha_mean_wet']):.0f} %" if x.get('hull') else '-',
         f"{x['hull']['yplus_wet'][1]:.0f}" if (x.get('hull') or {}).get('yplus_wet') else '-') for n, x in R.items()])
    if missing:
        lines += ['Not run yet: ' + ', '.join(missing) + '.', '']
    notes = HERE / 'notes.json'                            # hand-written conclusions, kept apart from the generated numbers
    if notes.exists():
        k = json.loads(notes.read_text())
        rec, lim = k.get('recommendations', []), k.get('limits', [])
        for h, z in (('Recommendations', rec), ('What this does not cover', lim)):
            lines += [f'## {h}', ''] + [f'- {i}' for i in z] + ['']
    clean = lambda o: json.loads(json.dumps(o, default=lambda v: v.item() if hasattr(v, 'item') else str(v)))
    (HERE / 'results.json').write_text(json.dumps(clean(dict(
        track='cfd', design_hash=f"pep:{geom.design_hash('pep')} roboboat:{geom.design_hash('roboboat')}", checks=chk, verification=ver,
        recommendations=rec, limits=lim, race_boat=pep, roboboat=rb, grid_convergence=G3, missing_runs=missing, unusable_runs=bad)), indent=1))
    (HERE / 'report.md').write_text('\n'.join(lines))
    print(f'{len(R)} runs, {len(missing)} missing, {len(bad)} unusable; wrote results.json, report.md, figs/')


def figures(pep, rb, G3):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from post import style, INK, INK2, BLUE, ORANGE, AQUA
    if pep:
        fig, ax = plt.subplots(2, 1, figsize=(6.4, 6), sharex=True, layout='constrained', height_ratios=[1.5, 1])
        v = [p['v'] for p in pep]
        q = cases.pep_data()
        vv = np.linspace(3, 12, 37)
        e = [cases.pep_savitsky(x, q, bare=True) for x in vv]
        ok = [(x, y) for x, y in zip(vv, e) if y]
        ax[0].plot([x for x, _ in ok], [y['drag'] for _, y in ok], color=ORANGE, lw=2, label='Savitsky, bare hull')
        ax[0].plot(v, [p['drag'] for p in pep], 'o-', color=BLUE, lw=2, ms=8, mec='white', mew=2, label='CFD, bare hull')
        ax[1].plot([x for x, _ in ok], [y['tau'] for _, y in ok], color=ORANGE, lw=2)
        ax[1].plot(v, [p['trim'] for p in pep], 'o-', color=BLUE, lw=2, ms=8, mec='white', mew=2)
        ax[0].set_ylabel('hull drag [N]', color=INK2), ax[1].set_ylabel('trim [deg]', color=INK2), ax[1].set_xlabel('speed [m/s]', color=INK2)
        ax[0].legend(frameon=False, fontsize=9), ax[0].set_ylim(0), ax[1].set_ylim(0)
        ax[0].set_title('Race boat, calm water', loc='left', fontsize=11, color=INK)
        [style(a) for a in ax]
        fig.savefig(FIG / 'pep_drag.png', dpi=140)
        plt.close(fig)
    if rb:
        fig, ax = plt.subplots(figsize=(6.4, 4), layout='constrained')
        for sh, c, lab, k in (('cat', BLUE, 'catamaran as designed', 1), ('catlift', ORANGE, 'stern lifted clear', 1), ('demi', AQUA, 'two hulls without interference', 2)):
            z = [(x['v'], k * x['drag']) for x in rb if x['shape'] == sh]
            if z:
                ax.plot(*zip(*z), 'o-', color=c, lw=2, ms=8, mec='white', mew=2, label=lab)
        z = [(x['v'], x['michell']) for x in rb if x.get('michell')]
        if z:
            ax.plot(*zip(*z), color=INK2, lw=1.5, ls='--', label='thin-ship estimate')
        ax.set_xlabel('speed [m/s]', color=INK2), ax.set_ylabel('hull drag [N]', color=INK2), ax.set_ylim(0), ax.legend(frameon=False, fontsize=9)
        ax.set_title('RoboBoat, calm water, CFD', loc='left', fontsize=11, color=INK)
        style(ax)
        fig.savefig(FIG / 'robo_drag.png', dpi=140)
        plt.close(fig)


if __name__ == '__main__':
    main()
