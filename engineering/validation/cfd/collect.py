"""Builds results.json, figures and report.md from cases/*/case.json. Missing runs are listed as missing, never filled in."""
import json
import numpy as np
import cases
import equilibrium
import foam
import geom
import post
from navarch import slender

HERE = foam.HERE
FIG = HERE / 'figs'
KAJITANI_CT = {.316: 5.22e-3}                              # Ct measured, SRI 4 m model; table 5 of arXiv 2610.14027 quoting Kajitani et al. (1983)


def runs():
    return {p.parent.name: json.loads(p.read_text()) for p in sorted((HERE / 'cases').glob('*/case.json'))}


def stray(r):
    """Planing mesh made before commit 20ed6f9: no layers on the transom, which left a false wall below its edge. Its lift and moment are wrong."""
    return bool(r) and r['family'] in ('fridsma', 'pep', 'roll', 'naca') and 'transom' not in (r['mesh'].get('layers') or {})


def good(r, any_mesh=False):
    """Usable: finite forces, no crash, no false wall below the transom edge, and drag and
    lift changed by less than 3 % between the last two averaging windows. Heeled runs: roll moment too, by less than 5 % or 0.1 % of weight x beam."""
    f = (r or {}).get('forces') or {}
    if not any_mesh and (stray(r) or ((r or {}).get('hull') or {}).get('transom_lip_points')):
        return False
    if (r or {}).get('full') and not abs(f.get('K_drift') or 0) < max(.05 * abs(f.get('K') or 0), .001 * r['weight'] * r['beam']):
        return False
    return equilibrium.usable(r) and all(f.get(k + '_drift') is not None and abs(f[k + '_drift']) < .03 * abs(f[k]) for k in ('drag', 'lift'))


def settings(r):
    """Solver limits that must be the same in runs that are compared with each other."""
    s = {**r['solver'], **(foam.TIGHT if r['solver'].get('tight') and r['solve'].get('stage1') else {})}
    return tuple(s.get(k) for k in ('maxCo', 'maxAlphaCo', 'pRel', 'pFinal', 'nOuter', 'maxDt'))


# hull surface at commit 5b4d226, for the first runs, which stored only the hash of design.yaml + lines.py
FIRST = {'2c2e4c951694': {None: 'b3f2fb835fd3'}, '9028f5d8bc1a': dict(cat='a7acce2122ac', catlift='68de97c47e1d', demi='69b6b14c519a')}


def hull(r):
    return r.get('shape_hash') or FIRST.get(r.get('design_hash'), {}).get(r['args'].get('shape', 'cat' if r['family'] == 'roboboat' else None))


def same(*r):
    return len({(settings(x), hull(x)) for x in r}) == 1


def now(boat, shape=None):
    """Mass, CG and thrust line of the current design, for re-solving the balance after the runs."""
    if boat == 'pep':
        q = cases.pep_data()
        return dict(weight=q['mass'] * foam.G, cg=q['cg'], arm=q['arm'], eps=q['eps'])
    q = cases.robo_data(shape)
    return dict(weight=q['mass'] * foam.G / (2 if shape == 'demi' else 1), cg=q['cg'], arm=q['arm'], eps=0.0)


def courant(R, base):
    """Effect of the relaxed time-step and pressure limits: same case with the tutorial limits. Accepted if all three agree within 3 %.
    The moment is near zero at the measured trim, so it is compared as the centre of pressure, measured from the transom."""
    a, b = R.get(base), R.get(base + '_co5')
    p = HERE / 'cases' / base / 'case_stray_walls.json'
    if a and b and stray(b) and not stray(a) and p.exists():                             # both runs on the old mesh still show the effect of the time step
        a = json.loads(p.read_text())
    if not (good(a, True) and good(b, True)) or stray(a) != stray(b):
        return None
    cop = lambda r: r['cg'][0] + r['forces']['mom'] / r['forces']['lift']
    out = {k: dict(relaxed=x, tutorial=y, change_pct=100 * (x / y - 1)) for k, x, y in (
        ('drag', a['forces']['drag'], b['forces']['drag']), ('lift', a['forces']['lift'], b['forces']['lift']), ('centre of pressure', cop(a), cop(b)))}
    return dict(out, moment=[a['forces']['mom'], b['forces']['mom']], accepted=all(abs(q['change_pct']) <= 3 for q in out.values()))


def gci(f3, f2, f1, h3, h2, h1):
    """Celik et al. (2008). f3 coarse, f1 fine; h representative cell sizes. Returns order, extrapolated value, GCI fine and medium [%]."""
    r21, r32 = h2 / h1, h3 / h2
    e21, e32 = f2 - f1, f3 - f2
    if e21 == 0 or e32 == 0:                               # no order can be observed: use the full spread of the three grids
        u = float(150 * (max(f1, f2, f3) - min(f1, f2, f3)) / abs(f2)) if f2 else None
        return dict(p=None, p_used=None, monotonic=False, extrapolated=None, gci_fine_pct=u, gci_medium_pct=u)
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
    if not all(good(R.get(k)) for k in n) or not same(*(R[k] for k in n)):
        return None
    q = [R[k] for k in n]
    h = [1 / r['mesh']['cells'] ** (1 / 3) for r in q]
    out = dict(cells=[r['mesh']['cells'] for r in q])
    for k in ('drag', 'lift', 'drag_p', 'drag_v'):
        v = [r['forces'][k] for r in q]
        out[k] = dict(values=v, **gci(*v, *h))
    return out


# Rudder blade and strut arms at 6, 8 and 10 m/s lower the roll stiffness of the bare hull [N m/rad]: ../seakeeping, Case.roll_stiffness, 23 Dec 2026.
APPENDAGES = {6.: 11.7, 8.: 15.4, 10.: 17.3}


def roll(R):
    """Heeled full-width runs. Returns verification rows, checks, result rows. Criteria were fixed before the first run finished."""
    ver, chk, rows = [], [], []
    add = lambda case, ref, v, x, ok, err=None: ver.append(dict(case=case, reference=ref, computed=v, expected=x, error_pct=100 * (v / x - 1) if err is None else None, difference=v - x, **{'pass': bool(ok)}))
    a, b = R.get('fridsma_slr6_full'), R.get('fridsma_slr6')
    if good(a) and good(b):
        for k in ('drag', 'lift'):
            x, y = a['forces'][k], b['forces'][k]
            add(f'Full-width against half-width Fridsma case, {k} [N]', 'half-width run, same grid recipe', x, y, abs(x / y - 1) < .02)
        k = a['forces']['K'] / (a['weight'] * a['beam'])
        add('Full-width Fridsma case without heel, roll moment / (weight x beam)', 'zero by symmetry, limit 0.002', k, 0., abs(k) < .002, err=.002)
    r = R.get('naca_h15')
    if good(r):
        f, x, q = r['forces'], r['exp'], .5 * r['rho'] * r['speed'] ** 2 * r['beam'] ** 2
        src = 'NACA TN 4187 (1958) table I(f), mean of 4 runs'
        add('Heeled prism 15 deg, lift coefficient at the measured draft', src, f['lift'] / q, x['lift_wind'], abs(f['lift'] / q / x['lift_wind'] - 1) < .10)
        for lab, v, k in (('side force', f['Y'] / q, 'Y'), ('yaw moment at the transom', (f['N'] / r['beam'] + 3 * f['Y']) / q, 'N1'), ('roll moment about the keel', f['K'] / q / r['beam'], 'K')):
            e = x['err'][k] + .10 * abs(x[k])                 # stated precision of the mean of 4 readings plus 10 % for the computation
            add(f'Heeled prism 15 deg, {lab} coefficient (allowed difference {e:.4f})', src, v, x[k], abs(v - x[k]) < e, err=e)
    p = HERE / 'roll_formulas.json'
    ref = json.loads(p.read_text())['pep'] if p.exists() else {}
    zero = R.get('roll_v10_h0')
    for n, r in R.items():
        if r['family'] != 'roll' or not good(r) or not (r['heel'] or r['yaw']):
            continue
        f, h, v = r['forces'], r.get('hull') or {}, r['speed']
        k0 = zero['forces']['K'] if good(zero) and same(zero, r) else 0.0               # moment of the unheeled mesh, should be near zero
        phi = np.radians(r['heel']) or np.nan             # yaw-only runs have loads but no stiffness
        st, dy = h.get('pressure_static', {}).get('K'), h.get('pressure_dynamic', {}).get('K')
        s = ref.get(f'{v:g}', {})
        rows.append(dict(run=n, speed=v, heel=r['heel'], yaw=r['yaw'], cells=r['mesh']['cells'], K=f['K'], K_unheeled=k0, K_sd=f['K_sd'], K_drift=f['K_drift'], Y=f['Y'], N=f['N'], lift=f['lift'],
                         stiffness=-(f['K'] - k0) / phi, static=None if st is None else -st / phi, dynamic=None if dy is None else -dy / phi, stiffness_at_weight=-(f['K'] - k0) / phi * r['weight'] / f['lift'],
                         with_appendages=-(f['K'] - k0) / phi - APPENDAGES[v] if v in APPENDAGES else None, dry_patch_share=h.get('dry_patch_share'),
                         strip=(s.get('strip', {}).get(f"heel {r['heel']:g}") or {}).get('stiffness'), strip_Y=(s.get('strip', {}).get(f"heel {r['heel']:g}") or {}).get('Y'), lewandowski=s.get('lewandowski', {}).get('total')))
    t = [R.get('roll_v10_h5' + s) for s in ('_c', '', '_f')]
    g = None
    if all(good(x) for x in t) and same(*t):
        g = dict(cells=[x['mesh']['cells'] for x in t], K=[x['forces']['K'] for x in t], **{'gci': gci(*[x['forces']['K'] for x in t], *[x['mesh']['cells'] ** (-1 / 3) for x in t])})
        u = g['gci']['gci_medium_pct']
        chk.append(dict(id='cfd-roll-grid', boat='pep', claim='Grid uncertainty of the roll moment at 10 m/s, 5 deg heel', method='three grids, Celik et al. GCI, bounded order', value=u, unit='%', criterion='<= 20 %', margin=20 - u,
                        **{'pass': u <= 20}, closed_by_test='-'))
    return ver, chk, rows, g


def main():
    FIG.mkdir(exist_ok=True)
    R = runs()
    reg = cases.registry()
    ver, chk, rec, lim, lines = [], [], [], [], []
    missing = [n for n in reg if n not in R]
    bad = [n for n in R if not good(R[n])]
    old = [n for n, x in R.items() if x['family'] in ('pep', 'roboboat') and hull(x) != geom.shape_hash(x['family'], x['args'].get('shape'))]
    G3 = {b: triplet(R, b) for b in ('wigley_fn0316', 'fridsma_slr6', 'pep_v10_a0', 'cat_v2_a0')}
    for n, x in R.items():                                  # figures from before the time axis was fixed
        if x.get('figures') != 2 and x.get('history'):
            post.fig_history(x, x['history'], HERE / 'cases' / n / 'history.png')
    CO = {b: q for b in ('fridsma_slr6', 'wigley_fn0316') if (q := courant(R, b))}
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
            cp = r['cg'][0] + f['mom'] / f['lift']
            ver.append(dict(case=f'Fridsma planing hull, V/sqrt(L) = {s}, centre of pressure from the transom [m], must sit at the CG',
                            reference='Fridsma 1969: model free to trim, towed through the CG', computed=cp, expected=r['cg'][0],
                            error_pct=100 * (cp / r['cg'][0] - 1), **{'pass': abs(cp / r['cg'][0] - 1) < .10}))
    for s in (6, 4):
        rr = [R.get(f'fridsma_slr{s}{k}') for k in ('', '_a1', '_a2', '_eq')]
        if all(good(x) for x in rr[:3]) and same(*rr[:3]):
            e = equilibrium.solve(rr[:3] + [x for x in rr[3:] if good(x) and same(x, rr[0])])
            x, L = rr[0]['exp'], rr[0]['length']
            for lab, v, y in (('trim [deg]', e['trim'], x['trim']), ('rise of the CG / length', x['rise'] + (e['zcg'] - rr[0]['zcg']) / L, x['rise']),
                              ('resistance / weight', e['drag'] / rr[0]['weight'], x['r_w'])):
                if e['converged']:
                    ver.append(dict(case=f'Fridsma planing hull, V/sqrt(L) = {s}, free attitude, {lab}', reference='Fridsma 1969, read from arXiv 1410.1918 fig. 8',
                                    computed=v, expected=y, error_pct=100 * (v / y - 1), **{'pass': abs(v / y - 1) < .10}))
    for b, co in CO.items():
        q = max((v for v in co.values() if isinstance(v, dict)), key=lambda v: abs(v['change_pct']))
        chk.append(dict(id='cfd-courant-' + b, boat='verification', claim=f'The relaxed time-step limits do not change the forces, {b}', value=abs(q['change_pct']), unit='%',
                        method='same case with Courant limit 15 against the tutorial limit of 5 (and tighter pressure solve)', criterion='<= 3 % on drag, lift, centre of pressure',
                        margin=3 - abs(q['change_pct']), **{'pass': co['accepted']}, closed_by_test='-'))

    # ---- race boat
    q = cases.pep_data()
    table = np.array(geom.design('pep')['hydro']['resistance'], float)
    pep = []
    for v in (3., 4., 5., 6., 10.):
        n = f'pep_v{v:g}'
        rr = [R.get(n + s) for s in ('_a0', '_a1', '_a2', '_eq')]
        if not all(good(x) for x in rr[:3]) or not same(*rr[:3]):
            continue
        rr = rr[:3] + [x for x in rr[3:] if good(x) and same(x, rr[0])]
        e = equilibrium.solve(rr, now('pep'))
        if not e['converged']:
            continue
        full, bare = cases.pep_savitsky(v, q), cases.pep_savitsky(v, q, bare=True)
        ex = full['appendage'] + full['air']
        pep.append(dict(v=v, confirmed=len(rr) == 4, **e, savitsky_bare=float(bare['drag']), savitsky_trim=float(bare['tau']), extras=float(ex),
                        total=e['drag'] + ex, savitsky_full=float(full['drag']), table=float(np.interp(v, table[:, 0], table[:, 1]))))
    for p in pep:
        u = unc('pep_v10_a0')
        chk.append(dict(id=f"cfd-pep-drag-{p['v']:g}", boat='pep', claim=f"The resistance table used for sizing covers the CFD drag at {p['v']:g} m/s",
                        method='free-surface RANS (OpenFOAM 12 incompressibleVoF) at equilibrium attitude + empirical appendage and air drag', value=p['total'], unit='N',
                        criterion=f"<= {p['table']:.0f} N (design.yaml hydro.resistance)", margin=p['table'] / p['total'] - 1,
                        uncertainty_pct=u, **{'pass': p['total'] <= p['table']}, closed_by_test='instrumented tow test'))

    # ---- RoboBoat
    rb = []
    for sh in ('cat', 'catlift', 'demi'):
        for v in (1.5, 2., 2.5):
            rr = [R.get(f'{sh}_v{v:g}{s}') for s in ('_a0', '_eq')]
            if not good(rr[0]):
                continue
            rr = rr[:1] + [x for x in rr[1:] if good(x) and same(x, rr[0])]
            e = equilibrium.solve(rr, now('roboboat', sh))
            if not e['converged']:
                continue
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
                                method='free-surface RANS (OpenFOAM 12 incompressibleVoF) near equilibrium attitude, bare hulls', value=x['drag'], unit='N', criterion=f"<= {x['table']:.1f} N",
                                margin=x['table'] / x['drag'] - 1, uncertainty_pct=unc('cat_v2_a0'), **{'pass': x['drag'] <= x['table']},
                                closed_by_test='bollard and tow test'))
    for b, g in G3.items():
        if g:
            boat = {'p': 'pep', 'c': 'roboboat'}.get(b[0], 'verification')
            u = g['drag']['gci_medium_pct']
            chk.append(dict(id='cfd-gci-' + b, boat=boat, claim=f'Grid uncertainty of drag, {b}', method='three grids, Celik et al. GCI, bounded order',
                            value=u, unit='%', criterion='<= 5 %', margin=5 - u, **{'pass': u <= 5}, closed_by_test='-'))

    rv, rc, rr_, rg = roll(R)
    ver, chk = ver + rv, chk + rc
    figures(pep, rb, G3)
    # ---- report
    T = lambda h, rows: ['| ' + ' | '.join(h) + ' |', '|' + '---|' * len(h)] + ['| ' + ' | '.join(str(c) for c in q) + ' |' for q in rows] + ['']
    n1 = lambda v, k=1: '-' if v is None or not np.isfinite(v) else f'{v:.{k}f}'
    lines += ['# CFD validation: calm-water resistance and attitude', '',
              f'Built by `run.py --collect` from {len(R)} runs; {len(missing)} of the {len(reg)} planned runs are missing, {len(bad)} finished runs are not usable.', '']
    if ver:
        lines += ['## Verification against published tank data', ''] + T(['Case', 'Computed', 'Published', 'Error', 'Within the limit'], [
            (v['case'], f"{v['computed']:.4g}", f"{v['expected']:.4g}", f"{v['error_pct']:+.1f} %" if v['error_pct'] is not None else f"{v['difference']:+.4f}", 'yes' if v['pass'] else 'no') for v in ver])
    for b, co in CO.items():
        lines += [f'## Effect of the relaxed solver limits: {b}', '', 'The working limits (Courant 15, looser pressure solve) differ from the tutorial the setup is based on (Courant 5). Same case, both ways:', ''] + T(
            ['Quantity', 'Courant 15', 'Courant 5', 'Change'], [(k, f"{v['relaxed']:.4g}", f"{v['tutorial']:.4g}", f"{v['change_pct']:+.1f} %") for k, v in co.items() if isinstance(v, dict)]) + [
            f"Accepted at 3 %: {'yes' if co['accepted'] else 'no'}.", '']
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
    if rr_:
        lines += ['## Race boat heeled at speed', '', 'Full-width runs held at the upright running trim and height of the centre of gravity. Moments about the centre of gravity in body axes. Stiffness is minus roll moment over heel, bare hull. '
                  'The static part is the buoyant pressure (- rho g z) on the wetted skin, the dynamic part the rest of the pressure; friction is in the total only.', ''] + T(
            ['Speed m/s', 'Heel deg', 'Yaw deg', 'Grid', 'Roll moment N m', 'Side force N', 'Yaw moment N m', 'Lift N', 'Stiffness N m/rad', 'static', 'dynamic', 'Strip model', 'Lewandowski', 'With rudder and strut'],
            [(f"{x['speed']:g}", f"{x['heel']:g}", f"{x['yaw']:g}", f"{x['cells']:,}", n1(x['K'], 2), n1(x['Y']), n1(x['N'], 2), n1(x['lift'], 0), n1(x['stiffness']), n1(x['static']), n1(x['dynamic']), n1(x['strip']),
              n1(x['lewandowski']), n1(x['with_appendages'])) for x in sorted(rr_, key=lambda q: (-q['speed'], q['heel'], q['cells']))])
        if rg:
            lines += [f"Grid uncertainty of the roll moment at 10 m/s and 5 deg: {rg['gci']['gci_medium_pct']:.0f} % (three grids: {', '.join(f'{k:.2f}' for k in rg['K'])} N m).", '']
    if any(G3.values()):
        lines += ['## Grid convergence of drag', ''] + T(['Case', 'Cells (coarse, medium, fine)', 'Drag N', 'Observed order', 'Uncertainty of the medium grid'], [
            (b, ', '.join(f'{c:,}' for c in g['cells']), ', '.join(f'{v:.2f}' for v in g['drag']['values']), n1(g['drag'].get('p')),
             f"{g['drag']['gci_medium_pct']:.1f} %") for b, g in G3.items() if g])
    lines += ['## Every run', ''] + T(['Run', 'Stop', 'Courant limit', 'Cells', 'Trim', 'Drag N', 'Lift N', 'Drift of drag', 'Dry patches in the wetted bottom', 'Wall below transom edge', 'y+ median'], [
        (n, x['solve']['stop'], settings(x)[0], f"{x['mesh']['cells']:,}", f"{x['trim']:.2f}", n1((x.get('forces') or {}).get('drag'), 2), n1((x.get('forces') or {}).get('lift'), 1),
         f"{100 * x['forces']['drag_drift'] / x['forces']['drag']:+.2f} %" if (x.get('forces') or {}).get('drag') and x['forces'].get('drag_drift') is not None else '-',
         f"{100 * x['hull']['dry_patch_share']:.1f} %" if (x.get('hull') or {}).get('dry_patch_share') is not None else 'see flow.png',
         '-' if x['family'] in ('wigley', 'roboboat') else 'yes, old mesh: do not use' if stray(x) else 'not checked' if (x.get('hull') or {}).get('transom_lip_points') is None else f"{x['hull']['transom_lip_mm']:.1f} mm" if x['hull']['transom_lip_points'] else 'none',
         f"{x['hull']['yplus_wet'][1]:.0f}" if (x.get('hull') or {}).get('yplus_wet') else '-') for n, x in R.items()])
    if old:
        lines += ['**These runs used a hull shape that is not the current one: ' + ', '.join(old) + '.**', '']
    if missing:
        lines += ['Not run yet: ' + ', '.join(missing) + '.', '']
    notes = HERE / 'notes.json'                            # hand-written conclusions, kept apart from the generated numbers
    if notes.exists():
        k = json.loads(notes.read_text())
        rec, lim = k.get('recommendations', []), k.get('limits', [])
        for h, z in (('Recommendations', rec), ('What this does not cover', lim)):
            lines += [f'## {h}', ''] + [f'- {i}' for i in z] + ['']
    (HERE / 'results.json').write_text(json.dumps(foam.finite(dict(
        track='cfd', design_hash=f"pep:{geom.design_hash('pep')} roboboat:{geom.design_hash('roboboat')}", checks=chk, verification=ver,
        recommendations=rec, limits=lim, race_boat=pep, race_boat_heeled=rr_, race_boat_heeled_grid=rg, roboboat=rb, grid_convergence=G3, courant_check=CO, missing_runs=missing, unusable_runs=bad, runs_with_another_hull=old)), indent=1, allow_nan=False))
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
