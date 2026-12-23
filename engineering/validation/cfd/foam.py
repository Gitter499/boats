"""OpenFOAM 12 (openfoam.org) case builder, runner and monitor for fixed-attitude free-surface RANS (incompressibleVoF, transient).

A case is a dict (see cases.py). All lengths in metres, world axes from geom.py. Half domain y >= 0 with symmetry at y = 0:
for the monohulls that is the centreplane, for the catamaran it is the plane midway between the demihulls.
"""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import time
import numpy as np
import geom

HERE = Path(__file__).resolve().parent
WORK = Path(os.environ.get('CFD_WORK', '/tmp/cfd_runs'))
OF = os.environ.get('CFD_OPENFOAM', '/opt/openfoam12/etc/bashrc')


def _env():
    """Environment after sourcing the OpenFOAM settings file."""
    r = subprocess.run(['bash', '-c', f'source {OF} >/dev/null 2>&1; env -0'], capture_output=True, env={**os.environ, 'FOAM_SIGFPE': 'false'})
    e = dict(x.split('=', 1) for x in r.stdout.decode().split('\0') if '=' in x)
    if 'WM_PROJECT_DIR' not in e:
        raise SystemExit(f'OpenFOAM 12 not found ({OF}); run setup.sh')
    e.update(OMP_NUM_THREADS='1', OMPI_ALLOW_RUN_AS_ROOT='1', OMPI_ALLOW_RUN_AS_ROOT_CONFIRM='1', OMPI_MCA_rmaps_base_oversubscribe='1',
             OMPI_MCA_hwloc_base_binding_policy='none', OMPI_MCA_btl_vader_single_copy_mechanism='none')
    return e


ENV = _env()
G = 9.80665


def sh(cmd, cwd, log, np_=1, check=True):
    c = ['nice', '-n', '10'] + (['mpirun', '-np', str(np_)] if np_ > 1 else []) + cmd + (['-parallel'] if np_ > 1 else [])
    t = time.time()
    with open(Path(cwd) / log, 'w') as f:
        r = subprocess.run(c, cwd=cwd, env=ENV, stdout=f, stderr=subprocess.STDOUT)
    if check and r.returncode:
        raise RuntimeError(f'{" ".join(c)} failed in {cwd}: see {log}')
    return time.time() - t


# end and maxDt are in flow-through times length / speed. Schemes, outer loops and maxDt follow the planingHullW3 tutorial.
# Its Courant limit of 5 and p_rgh relTol 0 were relaxed (15, 0.05 / 0.001) for speed; 'fridsma_slr6_co5' checks the effect.
# tight=True: settle with these limits, then switch the same run to the tutorial limits (TIGHT) and settle again.
SOLVER = dict(end=8, maxCo=15, maxAlphaCo=15, maxDt=.005, nOuter=3, nCorr=1, pRel=.05, pFinal=.001, min_tu=3, tight=False)
TIGHT = dict(maxCo=5, maxAlphaCo=5, pRel=0, pFinal=0)


# ------------------------------------------------------------------ mesh

def z_stack(bands, z_bot, z_top, d_far, growth=1.22):
    """bands: list of (z0, z1, dz) contiguous, uniform. Returns vertices, cell counts and expansions from bottom to top."""
    z, n, e = [bands[0][0]], [], []
    for a, b, d in bands:
        k = max(1, round((b - a) / d))
        z.append(b), n.append(k), e.append(1.0)
    for sgn, end, d0 in ((1, z_top, bands[-1][2]), (-1, z_bot, bands[0][2])):
        start = z[-1] if sgn > 0 else z[0]
        L = abs(end - start)
        k = int(np.ceil(np.log(1 + L * (growth - 1) / d0) / np.log(growth)))
        last = d0 * growth ** (k - 1)
        if last > d_far:                                   # cap: geometric up to d_far, then uniform
            k1 = int(np.ceil(np.log(d_far / d0) / np.log(growth))) + 1
            L1 = d0 * (growth ** k1 - 1) / (growth - 1)
            rest = L - L1
            if rest > .5 * d_far:
                mid = start + sgn * L1
                k2 = max(1, round(rest / d_far))
                seg = [(mid, k1, growth ** (k1 - 1)), (end, k2, 1.0)]
            else:
                seg = [(end, k1, growth ** (k1 - 1))]
        else:
            seg = [(end, k, last / d0)]
        for zz, kk, rr in seg:
            if sgn > 0:
                z.append(zz), n.append(kk), e.append(rr)
            else:
                z.insert(0, zz), n.insert(0, kk), e.insert(0, 1 / rr)
    return z, n, e


def block_mesh(c, m):
    x0, x1, y1, zb, zt = m['domain']
    d = m['dx'] * 2 ** len(m['boxes'])
    nx, ny = max(1, round((x1 - x0) / d)), max(1, round(y1 / d))
    x1, y1 = x0 + nx * d, ny * d
    y0 = 0
    if m.get('full'):                                      # both sides, with a grid plane on the centreplane
        y0, ny = -y1, 2 * ny
    z, nz, ez = z_stack(m['zbands'], zb, zt, d)
    v = '\n'.join(f'({a} {b} {q:.6g})' for q in z for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
    q = lambda i: [4 * i + j for j in range(8)]
    blk = '\n'.join(f'hex ({" ".join(map(str, q(i)))}) ({nx} {ny} {nz[i]}) simpleGrading (1 1 {ez[i]:.6g})' for i in range(len(nz)))
    face = lambda a, b, cc, dd: '\n'.join('(%d %d %d %d)' % (q(i)[a], q(i)[b], q(i)[cc], q(i)[dd]) for i in range(len(nz)))
    t = 4 * len(nz)
    return f'''FoamFile {{ version 2.0; format ascii; class dictionary; object blockMeshDict; }}
scale 1;
vertices (
{v}
);
blocks (
{blk}
);
edges ();
boundary
(
atmosphere {{ type patch; faces (({t} {t + 1} {t + 2} {t + 3})); }}
inlet {{ type patch; faces ({face(1, 2, 6, 5)}); }}
outlet {{ type patch; faces ({face(0, 4, 7, 3)}); }}
bottom {{ type symmetryPlane; faces ((0 3 2 1)); }}
{'side2' if m.get('full') else 'midPlane'} {{ type symmetryPlane; faces ({face(0, 1, 5, 4)}); }}
side {{ type symmetryPlane; faces ({face(3, 7, 6, 2)}); }}
);
mergePatchPairs ();
''', (nx, ny, sum(nz), d)


def topo(box):
    a, b, y0, y1, z0, z1 = (*box, -999, 999)[:6]
    return f'''FoamFile {{ version 2.0; format ascii; class dictionary; object topoSetDict; }}
actions ( {{ name c0; type cellSet; action new; source boxToCell; box ({a} {y0} {z0}) ({b} {y1} {z1}); }} );
'''


def write_case(c, m, d, np_=3):
    """Write a complete case directory from templates."""
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(HERE / 'templates', d)
    surf = c['surface']()
    if m.get('split_bottom'):                              # the part of the bottom that is planing gets its own patch and finer faces
        t = surf.pop('bottom')
        w = t[:, :, 0].mean(axis=1) < m['split_bottom']
        surf = {'bottom': t[w], 'fore': t[~w], **surf}
        surf = {k: v for k, v in surf.items() if len(v)}
    if m.get('full'):
        both = lambda b: (*b[:2], -b[3], *b[3:])
        m = {**m, 'boxes': [both(b) for b in m['boxes']], 'regions': [(both(b), q) for b, q in m.get('regions', [])]}
    flat = surf                                            # hull coordinates, same triangle order
    surf = geom.place(surf, c['trim'], c['draft'], c.get('heel', 0), c.get('yaw', 0), c['cg'])
    (d / 'constant/geometry').mkdir(parents=True)
    wet = {k: v for k, v in surf.items() if k in ('bottom', 'fore', 'transom', 'strake', 'tab', 'tabback')} if 'bottom' in surf else surf
    if m.get('dry_tip'):                                   # dry bow tip ahead of this x (hull coordinates): own patch without wall layers
        tip = {k: flat[k][:, :, 0].mean(axis=1) > m['dry_tip'] for k in ('fore', 'side')}
        surf = {**{k: v[~tip[k]] if k in tip else v for k, v in surf.items()}, 'tip': np.concatenate([surf[k][w] for k, w in tip.items()])}
    geom.write_stl(surf, d / 'constant/geometry/hull.stl')
    geom.write_stl(wet, d / 'constant/geometry/wet.stl')            # chine, keel and transom edges get the finer feature level
    if m.get('edge'):                                      # not a wall: only marks where cells get refined around the lower transom edge
        e = m['edge']
        k, y = np.tan(np.radians(e['beta'])), e['half']
        quad = lambda a, b, p, q: np.array([[a, b, p], [a, p, q]], float)
        strip = np.concatenate([quad((0, 0, 0), (e['bottom'], 0, 0), (e['bottom'], y, y * k), (0, y, y * k)),
                                quad((0, 0, 0), (0, y, y * k), (0, y, y * k + e['transom']), (0, 0, e['transom']))])
        if 'tabs' in m:
            import tabs
            strip = np.concatenate([strip, tabs.strip(m['tabs'])])
        geom.write_stl(geom.place({'strip': strip}, c['trim'], c['draft'], c.get('heel', 0), c.get('yaw', 0), c['cg']), d / 'constant/geometry/strip.stl')
    if m.get('bands'):                                     # not a wall either: finer cells along the strake lines, strake or not
        import strakes
        geom.write_stl(geom.place({'bands': strakes.bands(m['bands'].get('shape', 'v2'), bool(m.get('full')))}, c['trim'], c['draft'], c.get('heel', 0), c.get('yaw', 0), c['cg']), d / 'constant/geometry/bands.stl')
    regions = list(surf)
    v = c['speed']
    k = 1.5 * (.01 * v) ** 2
    nut = 2 * c['nu']
    cg = geom.body_to_world(c['cg'], c['trim'], c['draft'])
    forces = []
    for name, p in [('all', '"hull.*"')] + [(r, f'"hull_{r}"') for r in regions]:
        forces.append(f'forces_{name} {{ type forces; libs ("libforces.so"); patches ({p}); log false; '
                      f'writeControl timeStep; writeInterval 1; CofR ({cg[0]:.8g} 0 {cg[1]:.8g}); }}')
    wetted = [f'wet_{r} {{ type surfaceFieldValue; libs ("libfieldFunctionObjects.so"); fields (alpha.water); operation areaIntegrate; '
              f'select patch; patch hull_{r}; writeFields false; log false; writeControl timeStep; writeInterval 20; }}' for r in regions]
    s = {**SOLVER, **m['solver']}
    lay = m.get('layers')
    geo, reg = [], []
    for i, (b, lev) in enumerate(m.get('regions', [])):
        geo.append(f'rb{i} {{ type searchableBox; min ({b[0]} {b[2]} {b[4]}); max ({b[1]} {b[3]} {b[5]}); }}')
        reg.append(f'rb{i} {{ mode inside; levels ((1e15 {lev})); }}')
    if m.get('edge'):
        geo.append('strip { type triSurfaceMesh; file "strip.stl"; }')
        reg.append(f"strip {{ mode distance; levels (({m['edge'].get('near', .003)} {m['edge']['level']})); }}")
    if m.get('bands'):
        geo.append('bands { type triSurfaceMesh; file "bands.stl"; }')
        reg.append(f"bands {{ mode distance; levels (({m['bands']['distance']} {m['bands']['level']})); }}")
    if m.get('dist'):
        reg.append('hull { mode distance; levels (' + ' '.join(f'({a} {b})' for a, b in m['dist']) + '); }')
    x0, x1, y1, zb, zt = m['domain']
    tu = c['length'] / v                                   # flow-through time
    sub = dict(END=f"{s['end'] * tu:.6g}", DT=f"{2e-5 * tu:.4g}", WINT=f"{s['end'] * tu / 2:.6g}", MAXCO=s['maxCo'], MAXACO=s['maxAlphaCo'],
               MAXDT=f"{s['maxDt'] * tu:.4g}", FORCES='\n'.join(forces), WETTED='\n'.join(wetted),
               DIVU=s.get('divU', 'Gauss cellCoBlended 2 linearUpwind grad(U) 5 upwind'), PTOL=s.get('pTol', 5e-8), PREL=s['pRel'], PFIN=s['pFinal'],
               NOUTER=s.get('nOuter', 3), NCORR=s.get('nCorr', 1), NP=np_, LAYERS_ON='true' if lay else 'false',
               GEOBOXES='\n    '.join(geo), REGIONS=' '.join(reg), FEAT0=m['feat'][0], FEAT1=m['feat'][1], SLMIN=m['surf'][0], SLMAX=m['surf'][1],
               SREG=' '.join(f'{r} {{ level ({a} {b}); }}' for r, (a, b) in m.get('surf_region', {}).items() if r in regions),
               LOC=f'{x0 + .37 * m["dx"]:.6g} {.43 * m["dx"]:.6g} {zb + .1234:.6g}',
               LAYERS=' '.join(f'"hull_{r}" {{ nSurfaceLayers {n}; }}' for r, n in (lay['n'].items() if lay else [])),
               LANGLE=lay.get('angle', 60) if lay else 60, LRATIO=lay['ratio'] if lay else 1.3, LFIRST=lay['first'] if lay else 1e-3, LMIN=(lay['first'] * .3) if lay else 1e-4,
               NU=c['nu'], RHO=c['rho'], SIGMA=s.get('sigma', 0), V=v, K=f'{k:.6g}', OMEGA=f'{k / nut:.6g}', NUT=f'{nut:.4g}')
    for f in d.rglob('*'):
        if f.is_file() and 'geometry' not in str(f):
            t = f.read_text()
            t = re.sub(r'@([A-Z_0-9]+)@', lambda q: str(sub[q.group(1)]), t)
            f.write_text(t)
    bm, info = block_mesh(c, m)
    (d / 'system/blockMeshDict').write_text(bm)
    for i, b in enumerate(m['boxes']):
        (d / f'system/topoSetDict.{i}').write_text(topo(b))
    meta = {k: v for k, v in c.items() if k not in ('surface',)}
    meta.update(mesh={k: v for k, v in m.items()}, base=info, cg_world=list(cg), full=bool(m.get('full')), regions=regions, np=np_)
    (d / 'case.json').write_text(json.dumps(meta, indent=1, default=float))
    return d


def build_mesh(d, np_=3):
    t0 = time.time()
    sh(['surfaceFeatures'], d, 'log.feat')
    sh(['blockMesh'], d, 'log.block')
    for i in range(len(list(d.glob('system/topoSetDict.*')))):
        sh(['topoSet', '-dict', f'system/topoSetDict.{i}'], d, f'log.topo{i}')
        sh(['refineMesh', '-dict', 'system/refineMeshDict', '-overwrite'], d, f'log.refine{i}')
    for z in d.glob('constant/polyMesh/sets'):
        shutil.rmtree(z)
    for z in ('cellLevel', 'pointLevel', 'level0Edge', 'refinementHistory'):
        (d / 'constant/polyMesh' / z).unlink(missing_ok=True)
    shutil.rmtree(d / '0', ignore_errors=True)
    sh(['decomposePar', '-force'], d, 'log.decomp')
    sh(['snappyHexMesh', '-overwrite'], d, 'log.snappy', np_)
    sh(['checkMesh', '-constant'], d, 'log.check', np_, check=False)
    sh(['renumberMesh', '-overwrite', '-noFields'], d, 'log.renum', np_, check=False)
    for p in d.glob('processor*'):
        shutil.rmtree(p / '0', ignore_errors=True)
        shutil.copytree(d / '0.orig', p / '0')
    sh(['setFields'], d, 'log.setf', np_)
    txt = (d / 'log.check').read_text()
    cells = int(re.search(r'\n\s+cells:\s+(\d+)', txt).group(1))
    lay = re.findall(r'^hull_(\w+)\s+(\d+)\s+([\d.]+)\s+(\S+)\s+(\S+)\s*$', (d / 'log.snappy').read_text(), re.M)
    return dict(cells=cells, seconds=time.time() - t0, layers={r: (n, t, p) for r, _, n, t, p in lay},
                max_nonortho=float((re.search(r'non-orthogonality Max: ([\d.]+)', txt) or [0, 0])[1]),
                mesh_ok='Mesh OK' in txt)


# ------------------------------------------------------------------ forces and monitoring

def finite(o):
    """Plain JSON types; NaN and infinity become None."""
    if isinstance(o, dict):
        return {str(k): finite(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)):
        return [finite(v) for v in o]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (float, np.floating)):
        return float(o) if np.isfinite(o) else None
    return int(o) if isinstance(o, np.integer) else o


def read_forces(d, name='all'):
    """Array [t, Fp(3), Fv(3), Mpy, Mvy], doubled for the mirrored half, then [Mpx, Mvx, Mpz, Mvz]. Restarts are concatenated."""
    rows = {}
    n = 1 if json.loads((d / 'case.json').read_text()).get('full') else 2
    for f in sorted(d.glob(f'postProcessing/forces_{name}/*/forces.dat'), key=lambda p: float(p.parent.name)):
        for line in open(f):
            if line[0] == '#':
                continue
            q = np.array(line.replace('(', ' ').replace(')', ' ').split(), float)
            if len(q) == 13:                               # t, pressure force, viscous force, pressure moment, viscous moment
                rows[q[0]] = np.r_[q[0], n * q[1:7], n * q[8], n * q[11], q[[7, 10, 9, 12]]]
    return np.array([rows[k] for k in sorted(rows)])


def components(f):
    """time, drag (aft +), lift (up +), moment about the CG (bow up +), pressure drag, friction drag."""
    return f[:, 0], -(f[:, 1] + f[:, 4]), f[:, 3] + f[:, 6], -(f[:, 7] + f[:, 8]), -f[:, 1], -f[:, 4]


def body_loads(c, f):
    """time, then X, Y, Z, K, M, N about the reference point in body axes with the usual signs: x forward, y to starboard, z down;
    K + starboard down, M + bow up, N + bow to starboard. Full-width runs only."""
    R = geom.rotation(c['trim'], c.get('heel', 0), c.get('yaw', 0))
    F = (f[:, 1:4] + f[:, 4:7]) @ R                        # world to body: transposed rotation applied to rows
    M = np.c_[f[:, 9] + f[:, 10], f[:, 7] + f[:, 8], f[:, 11] + f[:, 12]] @ R
    s = [1, -1, -1]
    return np.c_[f[:, 0], F * s, M * s]


def tmean(t, q, a, b):
    """Time average of q between a and b (steps are not uniform)."""
    w = (t >= a) & (t <= b)
    return np.trapezoid(q[w], t[w]) / (t[w][-1] - t[w][0]) if w.sum() > 2 else np.nan


def summary(d, name='all', window=1.0):
    """Average over the last `window` flow-through times, and the change from the window before it."""
    c = json.loads((d / 'case.json').read_text())
    tu = c['length'] / c['speed'] * window
    t, *q = components(read_forces(d, name))
    e = t[-1]
    out = dict(time=e, flow_throughs=e / tu * window, n=len(t))
    for k, y in zip(('drag', 'lift', 'mom', 'drag_p', 'drag_v'), q):
        m, m1 = tmean(t, y, e - tu, e), tmean(t, y, e - 2 * tu, e - tu)
        w = t >= e - tu
        out.update({k: m, k + '_drift': m - m1, k + '_sd': y[w].std()})
    if c.get('full'):
        b = body_loads(c, read_forces(d, name))
        for i, k in enumerate('XYZKMN'):
            m, m1 = tmean(t, b[:, i + 1], e - tu, e), tmean(t, b[:, i + 1], e - 2 * tu, e - tu)
            out.update({k: m, k + '_drift': m - m1, k + '_sd': b[t >= e - tu, i + 1].std()})
    return {k: float(v) for k, v in out.items()}


def _tighten(d):
    """Switch a running case to the tutorial limits; the solver re-reads both files."""
    f = d / 'system/controlDict'
    s = re.sub(r'(?m)^maxCo\s+\S+;', f"maxCo {TIGHT['maxCo']};", f.read_text())
    s = re.sub(r'(?m)^endTime\s+(\S+);', lambda m: f'endTime {2 * float(m.group(1)):.6g};', s)      # room for the second stage
    f.write_text(re.sub(r'(?m)^maxAlphaCo\s+\S+;', f"maxAlphaCo {TIGHT['maxAlphaCo']};", s))
    f = d / 'system/fvSolution'
    s = re.sub(r'(p_rgh\s+\{[^}]*relTol )\S+;', rf"\g<1>{TIGHT['pRel']};", f.read_text())
    f.write_text(re.sub(r'(p_rghFinal\s+\{[^}]*relTol )\S+;', rf"\g<1>{TIGHT['pFinal']};", s))


def solve(d, np_, tol=.004, min_tu=3.0, poll=20, wall=None, tight=False):
    """Run the solver; stop it once drag, lift and moment averaged over one flow-through time change by less than tol
    between three consecutive half-overlapping windows, or at endTime / the wall-clock limit [s]."""
    c = json.loads((d / 'case.json').read_text())
    tu = c['length'] / c['speed']
    log = open(d / 'log.solver', 'a')
    t0 = time.time()
    p = subprocess.Popen(['nice', '-n', '10', 'mpirun', '-np', str(np_), 'foamRun', '-parallel'], cwd=d, env=ENV, stdout=log, stderr=subprocess.STDOUT)
    why, w, start, stage1 = 'endTime', 1.0, 0.0, None      # w: averaging window in flow-through times
    while p.poll() is None:
        time.sleep(poll)
        try:
            f = read_forces(d)
            t, D, L, M, *_ = components(f)
            roll = body_loads(c, f)[:, 4] if c.get('full') else None
        except Exception:
            continue
        ok = False
        if t[-1] > start + min_tu * tu:
            m = lambda q, k: tmean(t, q, t[-1] - (1 + k / 2) * w * tu, t[-1] - k / 2 * w * tu)
            lref = min(c.get('weight') or 1e30, max(abs(m(L, 0)), 1e-9))
            ok = all(abs(m(D, i) - m(D, i + 1)) < tol * abs(m(D, 0)) and abs(m(L, i) - m(L, i + 1)) < tol * lref
                     and abs(m(M, i) - m(M, i + 1)) < tol * lref * c['length'] * .25 for i in range(3))
            if roll is not None:                           # roll moment settles to 0.06 % of weight x beam
                ok = ok and all(abs(m(roll, i) - m(roll, i + 1)) < 6e-4 * c['weight'] * c['beam'] for i in range(3))
        if ok and tight and stage1 is None:
            stage1 = dict(time=t[-1], drag=m(D, 0), lift=m(L, 0), mom=m(M, 0))
            _tighten(d)
            w, start, min_tu, ok = .6, t[-1], 1.6, False    # 2.5 windows = 1.5 flow-throughs, all after the switch
        if ok or (wall and time.time() - t0 > wall):
            why = 'wall-limit' if not ok else 'converged'
            s = (d / 'system/controlDict').read_text()
            (d / 'system/controlDict').write_text(re.sub(r'stopAt\s+\w+;', 'stopAt writeNow;', s))
            p.wait()
            (d / 'system/controlDict').write_text(s)
            break
    if p.returncode:
        why = f'crashed ({p.returncode})'
    if tight and stage1 is None and not p.returncode:
        why += ', second stage not reached'
    return dict(stop=why, seconds=time.time() - t0, returncode=p.returncode, stage1=stage1)
