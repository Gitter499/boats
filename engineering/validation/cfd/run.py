#!/usr/bin/env python
"""Free-surface RANS of both boats. One command per case regenerates the hull from cad/lines.py, meshes, solves and post-processes.

  python run.py --list                                   production matrix and which cases are done
  python run.py --case pep_v10_a0 --np 4                 run one named case; result in cases/<name>/case.json + PNGs
  python run.py --group pep --np 4                       run every missing case of one half (pep or roboboat), in order of priority
  python run.py --block pep-hump pep-verify --np 4       run every missing case of the named blocks (see --list), in order
  python run.py --case A B C --set tight=True --np 4     several cases; tight: finish each run at the tutorial's Courant limit of 5
  python run.py --collect                                results.json, figures and report.md from all case jsons
Options: --out DIR, --force, --mesh-only, --wall MINUTES, --keep (keep raw OpenFOAM data), --set key=value (override e.g. r=1.6 end=4)
Raw data go to $CFD_WORK (default /tmp/cfd_runs).
"""
import argparse
import ast
import json
import shutil
import sys
import time
import numpy as np
import geom
import foam
import cases

CASES = foam.HERE / 'cases'
SOLVER_KEYS = ('end', 'maxCo', 'maxAlphaCo', 'maxDt', 'nOuter', 'nCorr', 'pTol', 'pRel', 'pFinal', 'sigma', 'divU', 'min_tu', 'tight')


def load(name):
    p = CASES / name / 'case.json'
    return json.loads(p.read_text()) if p.exists() else None


def run_case(name, np_=4, out=None, force=False, mesh_only=False, wall=None, keep=False, over=None):
    group, fam, kw, needs = cases.registry()[name]
    over = {**kw.get('_solver', {}), **(over or {})}
    kw = {k: v for k, v in kw.items() if k != '_solver'}
    out = foam.Path(out) if out else CASES / name
    if (out / 'case.json').exists() and not (force or mesh_only):
        old = json.loads((out / 'case.json').read_text())
        limit = lambda s: foam.TIGHT['maxCo'] if s.get('tight') else s.get('maxCo', foam.SOLVER['maxCo'])
        if 'crash' not in old['solve']['stop']:
            if limit({**foam.SOLVER, **over}) >= limit(old['solver']):
                print(name, 'already done')
                return
            print(name, 'was done with looser time-step limits; running it again, old result kept as case_loose.json')
            shutil.copy(out / 'case.json', out / 'case_loose.json')
    kw, over = dict(kw), dict(over or {})
    if needs:
        import equilibrium
        kw.update(equilibrium.attitude_for(name, needs, load))
    kw.update({k: v for k, v in over.items() if k not in SOLVER_KEYS})
    c, m = cases.FAMILY[fam](**kw)
    m['solver'].update({k: v for k, v in over.items() if k in SOLVER_KEYS})
    c['name'] = name
    print(f"{name}: {c['speed']:.3f} m/s trim {c['trim']:.3f} deg draft {c['draft'] * 1000:.1f} mm", flush=True)
    d = foam.write_case(c, m, foam.WORK / name, np_)
    info = foam.build_mesh(d, np_)
    print('  mesh', info, flush=True)
    if m.get('full'):                                       # a mesh with a false wall at the transom is not worth solving
        import post
        foam.sh(['surfaceMeshTriangulate', '-patches', '("hull_.*")', 'hull_tri.obj'], d, 'log.tri', np_)
        w = post.stray_walls(d, json.loads((d / 'case.json').read_text()), d / 'hull_tri.obj')
        print(f'  false wall below the transom edge: {w * 1e6:.0f} mm2, limit {10 * c["length"] ** 2:.0f} mm2', flush=True)
        if w > 1e-5 * c['length'] ** 2:
            print('  MESH FAULT, case not solved:', name, flush=True)
            return
    if mesh_only:
        return
    sol = {**foam.SOLVER, **m['solver']}
    s = foam.solve(d, np_, wall=wall * 60 if wall else None, min_tu=sol['min_tu'], tight=sol['tight'])
    win = .7 if s.get('stage1') else 1.0                    # average only the part run with the final limits
    import post
    meta = json.loads((d / 'case.json').read_text())
    boat = 'pep' if fam in ('pep', 'roll', 'strakes', 'rollstrakes', 'tabs') else 'roboboat' if fam == 'roboboat' else None
    rec = dict(name=name, mass_props=cases.mass_props(boat) if boat else None, group=group, family=fam, args=kw, override=over, speed=c['speed'], trim=c['trim'], draft=c['draft'], cg=list(c['cg']),
               zcg=meta['cg_world'][1], rho=c['rho'], nu=c['nu'], length=c['length'], weight=c['weight'], eps=c.get('eps'), arm=c.get('arm'), full=meta['full'], heel=c.get('heel', 0), yaw=c.get('yaw', 0), beam=c.get('beam'), cg_world=meta['cg_world'],
               exp=c.get('exp'), froude=c['speed'] / np.sqrt(foam.G * c['length']), solver=sol, mesh=info, solve=s, ranks=np_,
               core_hours=np_ * (s['seconds'] + info['seconds']) / 3600, date=time.strftime('%F %T'),
               design_hash=geom.design_hash(boat) if boat else None, shape_hash=geom.shape_hash(fam, kw['angle'] if fam == 'tabs' else kw.get('shape')))
    try:
        rec['forces'] = foam.summary(d, window=win)
        rec['by_patch'] = {r: {k: foam.summary(d, name=r, window=win)[k] for k in ('drag_p', 'drag_v', 'lift')} for r in meta['regions']}
        rec['hull'] = {**post.hull_integrals(d, meta), **post.transom_lip(d, meta)}
        rec['stray_wall_m2'] = post.stray_walls(d, meta)
        if rec['hull'].get('transom_lip_points'):
            print(f"  note: deepest hull mesh point {rec['hull']['transom_lip_mm']:.1f} mm below the transom edge", flush=True)
        if (rec['stray_wall_m2'] or 0) > 1e-5 * c['length'] ** 2:
            rec['mesh_fault'] = 'walls below the transom edge that are not part of the hull'
            print('  UNUSABLE:', rec['mesh_fault'], f"{rec['stray_wall_m2'] * 1e6:.0f} mm2", flush=True)
        rec['residuals'] = post.residuals(d)
        f = foam.read_forces(d)
        if meta['full']:
            roll = foam.body_loads(meta, f)[:, 4]
        i = np.unique(np.linspace(0, len(f) - 1, 300).astype(int))
        t, D, L, M, Dp, Dv = foam.components(f)
        rec['history'] = dict(time=t[i].tolist(), drag=D[i].round(4).tolist(), lift=L[i].round(4).tolist(), mom=M[i].round(4).tolist(),
                              drag_p=Dp[i].round(4).tolist(), drag_v=Dv[i].round(4).tolist())
        if meta['full']:
            rec['history']['roll'] = roll[i].round(5).tolist()
        rec['figures'] = 2                                 # absent: history.png had a wrong time axis, --collect redraws it
    except Exception as e:
        rec['error'] = repr(e)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'case.json').write_text(json.dumps(foam.finite(rec), indent=1))
    for fn, p in ((lambda q: post.fig_history(rec, rec['history'], q), 'history.png'), (lambda q: post.fig_flow(d, meta, q), 'flow.png')):
        try:
            fn(out / p)
        except Exception as e:
            print('  figure failed:', p, repr(e))
    if not keep:                                            # keep logs, drop fields and mesh
        for p in list(d.glob('processor*')) + [d / 'constant/polyMesh']:
            shutil.rmtree(p, ignore_errors=True)
    f = rec.get('forces') or {}
    print(f"  {s['stop']} after {f.get('flow_throughs', 0):.1f} flow-throughs, {f.get('n')} steps, {s['seconds'] / 60:.1f} min: drag {f.get('drag', np.nan):.3f} N "
          f"(pressure {f.get('drag_p', np.nan):.3f}, friction {f.get('drag_v', np.nan):.3f}), lift {f.get('lift', np.nan):.2f} N, "
          f"moment {f.get('mom', np.nan):.3f} N m", flush=True)


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--case', nargs='+', default=[])
    a.add_argument('--group', choices=['pep', 'roboboat'])
    a.add_argument('--block', nargs='+', default=[], choices=sorted({v[0] for v in cases.registry().values()}))
    a.add_argument('--np', type=int, default=4)
    a.add_argument('--out')
    a.add_argument('--wall', type=float)
    a.add_argument('--set', nargs='*', default=[])
    for k in ('collect', 'list', 'force', 'mesh-only', 'keep'):
        a.add_argument('--' + k, action='store_true')
    a = a.parse_args()
    over = {}
    for q in a.set:
        k, v = q.split('=', 1)
        over[k] = ast.literal_eval(v)
    if a.list:
        for n, (g, *_rest) in cases.registry().items():
            r = load(n)
            print(f"{n:20s} {g:16s} " + ('-' if r is None else f"{r['solve']['stop']:11s} {r['mesh']['cells']:8d} cells {r['core_hours']:6.1f} core-h  "
                  f"drag {(r.get('forces') or {}).get('drag', float('nan')):8.3f} N"))
    if a.out and len(a.case) != 1:
        raise SystemExit('--out needs exactly one --case')
    if len(a.case) == 1:
        run_case(a.case[0], a.np, a.out, a.force, a.mesh_only, a.wall, a.keep, over)
    if a.group or a.block or len(a.case) > 1:
        for n, (g, *_rest) in cases.registry().items():
            if n in a.case or g in a.block or (a.group and g.startswith(a.group)):
                try:
                    run_case(n, a.np, None, a.force, a.mesh_only, a.wall, a.keep, over)
                except Exception as e:                      # one failed case must not stop the queue
                    print(n, 'FAILED', repr(e), flush=True)
    if a.collect:
        import collect
        collect.main()
    if len(sys.argv) == 1:
        print(__doc__)
