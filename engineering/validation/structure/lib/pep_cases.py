"""Load cases on the PEP hull model, shared by the check and the optimiser."""
import numpy as np
from .common import G
from . import loads as Lo, slam_panel as SP


def design_pressures(D, L, lam, sens=False):
    """Bottom pressures [kPa] on the longest bay: rule value and direct time-domain equivalent, at design and at corner conditions."""
    g = Lo.pep_geom(D, L)
    fr = [0] + sorted(f['x'] for f in D['structure']['frames'])
    bay = max(zip(fr[:-1], fr[1:]), key=lambda q: q[1] - q[0])
    b = L.BC / 2 / np.cos(L.BETA)
    a = bay[1] - bay[0]
    out = dict(geom=g, bay=bay, width=b)
    for k, v, h, cap in (('design', D['race']['v_cruise'], .12, 6.0), ('corner', 1.2 * D['race']['v_cruise'], .15, 7.0)):
        i = Lo.iso_bottom(g, v, a, b, sum(bay) / 2, ncap=cap)
        vn = Lo.impact_velocity(v, h)
        r = SP.respond(lam, g, vn, a * 1000, b * 1000)
        out[k] = dict(v=v, h=h, vn=vn, iso=i, direct=r, sb10=3.3 * Lo.savitsky_brown(g, v, h), p=max(i['p'], r['p_eq']))
    return out


def panel_case(H, p_kpa, x0, x1, group='bottom'):
    """Uniform pressure on one bay with every frame, bulkhead and transom held: the plating has no help from inertia relief."""
    el = H.bay(x0, x1) if group == 'bottom' else np.where(np.array([H.names[g].startswith(group) for g in H.g]) & (H.sh.c[:, 0] > x0) & (H.sh.c[:, 0] < x1))[0]
    f = H.sh.pressure(p_kpa / 1000, el)
    held = [i for i, n in enumerate(H.names) if n in ('transom', 'transom pad', 'stem') or n in [q['name'] for q in H.o['frames']]]
    n = np.unique(H.q[np.isin(H.g, held)])
    if not hasattr(H.sh, 'K'):
        H.sh.assemble()
    u = H.sh.solve(f, (n[:, None] * 6 + np.arange(3)).ravel())
    H.no_shear = np.isin(H.q, n).any(1)                                         # plate shear in elements that touch a held frame line is a mesh artefact
    r = H.evaluate(u)
    H.no_shear = None
    return u, *r, H.panel_deflection(u, x0, x1)


def global_cases(H, D, L, pd, v_max=12.0):
    """Whole-boat cases balanced by inertia relief. Returns {name: (f, required FoS, note)}."""
    m, dep = D['mass_kg']['all_up'], L.DEPTH * 1000
    fr = [0] + sorted(f['x'] * 1000 for f in D['structure']['frames'])
    n = H.sh.nn * 6
    C = {}
    bx = lambda a, b: H.sh.pressure(pd / 1000, H.bay(a, b))
    i = int(np.argmax(np.diff(fr)))
    C['slam amidships'] = (bx(fr[i], fr[i + 1]), 2.0, f'{pd:.1f} kPa on the bay {fr[i]:.0f}-{fr[i + 1]:.0f} mm')
    C['slam forward'] = (bx(fr[-2], fr[-1]), 2.0, f'{pd:.1f} kPa on the bay {fr[-2]:.0f}-{fr[-1]:.0f} mm')
    ex, ez = D['layout']['bow_eye']
    xe = H.X[H.stem].mean(0)[0]
    stem = np.unique(np.r_[H.stem, H.near('side', (xe - 75, 1e5)), H.near('deck', (xe - 75, 1e5))])
    F = 3 * m * G
    for nm, d in (('ahead', (1, 0, 0)), ('30 deg up', (.866, 0, .5)), ('30 deg to the side', (.866, .5, 0))):
        f = np.zeros(n); H.spread(f, stem, (ex, 0, ez), F * np.array(d))
        C[f'tow 3 g {nm}'] = (f, 3.0, f'{F:.0f} N at the bow eye')
    f = np.zeros(n)
    tr = H.near('transom', (-1, 1), (-120, 120), (dep - 40, dep + 1))
    bw = np.r_[H.near('side', (fr[-1] - 40, fr[-1] + 40), None, (dep - 45, dep + 1))]
    lcg = D['lcg_from_transom'] * 1000
    W = 2 * m * G
    xb = H.X[bw].mean(0)
    H.spread(f, bw, xb, (0, 0, W * lcg / xb[0])); H.spread(f, tr, (0, 0, dep), (0, 0, W * (1 - lcg / xb[0])))
    C['two-person lift, 2 g, payload in'] = (f, 3.0, f'{W:.0f} N shared by the transom top and the sheer at the bulkhead')
    r = D['propulsion']['rudder']
    Fr, cl = Lo.rudder_force(r, v_max)
    rx, ry, rz = D['layout']['rudder']
    pad = H.near('transom', (-1, 1), (-30, 30), (rz + 15, rz + 105))
    f = np.zeros(n); H.spread(f, pad, (rx, ry, rz - r['span_mm'] / 2), (-.2 * Fr, Fr, 0))
    C[f'rudder hard over at {v_max:.0f} m/s'] = (f, 2.0, f'{Fr:.0f} N side force, CL {cl:.2f}')
    bed = H.near('engine bed', (-1, 1e5), None, (H.o['bed_top'] - .1, 1e5))
    t = np.radians(D['propulsion']['shaft_angle_deg'])
    T = D['propulsion']['thrust_max_n']
    pc = np.array(D['layout']['propeller'], float)
    xm = D['layout']['motor'][0]
    pm = pc + (xm - pc[0]) * np.array([1, 0, np.tan(t)])
    f = np.zeros(n); H.spread(f, bed, pm, T * np.array([np.cos(t), 0, np.sin(t)]), 30e3 * np.array([np.cos(t), 0, np.sin(t)]))
    C['full thrust with propeller jam torque'] = (f, 2.0, f'{T} N and 30 N m on the engine beds')
    f = np.zeros(n); H.spread(f, stem, (xe, 0, dep / 2 + 60), (-5 * m * G, 0, 0))
    C['5 g head-on collision'] = (f, 2.0, f'{5 * m * G:.0f} N on the stem')
    f = np.zeros(n)
    cr = H.near('side', (-1, 60), (0, 1e3), (-1, L.ZC * 1000 + 30))
    H.spread(f, cr, H.X[cr].mean(0), (0, 0, 2 * m * G))
    C['dropped on one transom corner, 2 g'] = (f, 2.0, f'{2 * m * G:.0f} N at the chine corner')
    return C


def run_global(H, D, L, pd, v_max=12.0):
    eq = H.equipment()
    H.sh.assemble()
    out = {}
    for k, (f, req, note) in global_cases(H, D, L, pd, v_max).items():
        ft, a, al = H.relief(f, eq)
        u = H.solve_free(ft)
        res, fld = H.evaluate(u)
        w = max(res, key=lambda q: res[q]['u'])
        out[k] = dict(res=res, field=fld, u=u, req=req, note=note, g=float(np.linalg.norm(a)), worst=w, fos=1 / max(res[w]['u'], 1e-9), mat=res[w]['mat'], at=res[w]['at'],
                      shear=max(q['shear'] for q in res.values()))
    return out
