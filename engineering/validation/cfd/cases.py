"""Case definitions. Boat data come from design.yaml and lines.py; mesh recipes are per flow type and scale with one
refinement factor r (r = 1 is the working grid)."""
import json
import sys
from functools import lru_cache, partial
from pathlib import Path
import numpy as np
import geom

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from navarch import G, NU, RHO_FRESH, RHO_BRACKISH, savitsky as sv      # noqa: E402

KT_FT = .514444 / np.sqrt(.3048)        # speed-length ratio [kn/ft^0.5] to m/s per sqrt(m)


# ------------------------------------------------------------------ mesh recipes

def mesh_planing(L, B, draft, r=1.0, keel_wet=1.2, speed=10.):
    """L length, B chine beam, draft of the transom keel. Planing bottom gets faces of about B/72 (r = 1) before layers.
    All snappy refinement stays inside the innermost column box, because hexRef8 cannot split cells next to a 2-D refined face."""
    dx = r * B / 9                                      # column size next to the hull = snappy level 0
    dz = dx / 2
    zb = np.ceil((draft + .12 * B) / dz) * dz
    zt = np.ceil(.16 * B / dz) * dz
    x1 = min(keel_wet + .5 * B, L)
    return dict(dx=dx, domain=(-2.5 * L, 2.0 * L, 1.5 * L, -1.25 * L, .6 * L), zbands=[(-zb, 0, dz), (0, zt, dz)],
                boxes=[(-1.6 * L, 1.45 * L, -1, 1.0 * L), (-1.0 * L, 1.28 * L, -1, 2.4 * B), (-1.25 * B, L + .45 * B, -1, 1.15 * B)],
                surf=(1, 1), feat=(2, 3), surf_region={'bottom': (3, 3), 'fore': (2, 2), 'transom': (2, 2), 'side': (1, 2), 'deck': (0, 0)},
                regions=[((-.8 * B, x1 + .1 * B, -1, .85 * B, -draft - .08 * B, .14 * B), 1),
                         ((-.5 * B, x1, -1, .60 * B, -draft - .03 * B, .06 * B), 2)],
                dist=[(.03 * B, 2)], split_bottom=x1,
                layers=dict(n={'bottom': 3, 'fore': 3, 'side': 2, 'transom': 2}, first=.0012 * B / .45 * r, ratio=1.3),
                solver=dict(end=7))


def mesh_displacement(L, T, half_width, y_out, r=1.0):
    """Displacement and semi-displacement hulls. y_out: outer side of the hull; half_width: local half-beam."""
    dx = r * L / 70
    dz = dx / 3
    db = np.ceil(1.25 * T / dz) * dz
    band = np.ceil(.016 * L / dz) * dz
    return dict(dx=dx, domain=(-2.6 * L, 2.1 * L, 1.7 * L, -1.3 * L, .6 * L),
                zbands=[(-db, -band, dz), (-band, band, dz / 2), (band, 2 * band, dz)],
                boxes=[(-1.5 * L, 1.5 * L, -1, 1.0 * L), (-.85 * L, 1.25 * L, -1, .5 * L), (-.22 * L, 1.12 * L, -1, y_out + .10 * L)],
                surf=(1, 1), feat=(1, 1), surf_region={'deck': (0, 0)}, regions=[], dist=[(.006 * L, 1)],
                layers=dict(n={'side': 3, 'transom': 0}, first=.0010 * L / 1.52 * r, ratio=1.35),
                solver=dict(end=14, min_tu=7))            # start-up waves, see startup.py


# ------------------------------------------------------------------ cases

def wigley(fn=.316, r=1.0):
    """Ship Research Institute 4 m model (Kajitani et al. 1983). nu from the ITTC-57 value implied by the published table."""
    L = 4.0
    return dict(name=f'wigley_fn{fn:g}'.replace('.', ''), surface=geom.wigley, speed=fn * np.sqrt(G * L), trim=0.0, draft=L / 16,
                rho=999.1, nu=1.139e-6, cg=(L / 2, L / 16), length=L, weight=None), mesh_displacement(L, L / 16, L / 20, L / 20, r)


def fridsma(slr=6, r=1.0, full=False, trim=None, draft=None, dtrim=0.0, dz=0.0, edge=0):
    """Fridsma (1969) model, beta = 20 deg, L/b = 5, C_delta = 0.608, LCG 0.655 L from the bow, VCG 0.294 b.
    Measured trim [deg], CG rise / L and R/W read from the figure reproduced in O'Shea et al. (2012), arXiv 1410.1918 fig. 8."""
    exp = {4: (5.8, .0215, .156), 5: (5.1, .0272, .171), 6: (4.38, .0300, .212)}[slr]
    b, L, rho = .2286, 1.143, 1000.
    vol = .608 * b ** 3
    cg = (.345 * L, .294 * b)
    s = geom.prism()
    t0, d0 = geom.float_level(s, vol, *cg, trim0=2.3, draft0=.06)
    zcg0 = geom.body_to_world(cg, t0, d0)[1]
    tr = exp[0] + dtrim if trim is None else trim
    if draft is None:
        draft = -(zcg0 + exp[1] * L - geom.body_to_world(cg, tr, 0)[1]) - dz
    v = slr * KT_FT * np.sqrt(L)
    c = dict(name=f'fridsma_slr{slr}', surface=geom.prism, speed=v, trim=tr, draft=draft, rho=rho, nu=NU, cg=cg, length=L, weight=vol * rho * G,
             static=(float(t0), float(d0)), exp=dict(trim=exp[0], rise=exp[1], r_w=exp[2]))
    m = mesh_planing(L, b, draft, r, keel_wet=draft / np.sin(np.radians(tr)), speed=v)
    if edge:                                                # as in pep(), scaled with the beam (0.2286 / 0.42)
        q = b / .42
        m['edge'] = dict(level=3 + edge, bottom=.08 * q, transom=.03 * q, near=.003 * q, half=b / 2, beta=20.)
    if full:
        c['beam'], m['full'] = b, True
        # Layers that end on the pointed stem left a sliver cell there (wall skewness 4.8, 66 deg non-orthogonal) and the air in it blew up at
        # step 8. No layers on the last 0.35 b of the bow, which is dry; same surface level as the fore bottom.
        m['dry_tip'] = L - .35 * b
        m['surf_region']['tip'] = (2, 2)
    return c, m


def mass_props(boat):
    """Mass and centre of gravity of the current CAD roll-up."""
    s = json.loads((geom.REPO / boat / 'cad/out/summary.json').read_text())
    return dict(mass=s.get('all_up_kg', s.get('mass_kg')), lcg=s['lcg_m'], vcg=s['vcg_m'])


def attitude(q, trim, zcg):
    """Draft of the transom keel for a trim and a CG height above the undisturbed water."""
    return float(geom.body_to_world(q['cg'], trim, 0)[1] - zcg)


def cg_height(q, trim, draft):
    return float(geom.body_to_world(q['cg'], trim, draft)[1])


def pep_data():
    D, F = geom.design('pep'), mass_props('pep')
    h, p = D['hull'], D['propulsion']
    prop, eps = np.array(D['layout']['propeller'])[[0, 2]] / 1000, np.radians(p['shaft_angle_deg'])
    cg = (F['lcg'], F['vcg'])
    arm = (cg[1] - (prop[1] + (cg[0] - prop[0]) * np.tan(eps))) * np.cos(eps)      # CG above shaft line: thrust is bow-up
    return dict(mass=F['mass'], L=h['loa'], B=h['chine_beam'], beta=h['deadrise_deg'], cg=cg, eps=float(np.degrees(eps)), arm=float(arm))


def pep_savitsky(speed, q=None, bare=False):
    """The project's empirical prediction. bare: hull only (no appendages, air, roughness or spray factor), same thrust line."""
    q = q or pep_data()
    k = dict(air_area=0, appendage_area=0, spray_factor=1.0, dcf=0.0) if bare else {}
    return sv.equilibrium(sv.PlaningHull(mass=q['mass'], beam=q['B'], deadrise=q['beta'], lcg=q['cg'][0], vcg=q['cg'][1],
                                         shaft_angle=q['eps'], shaft_arm=q['arm'], **k), speed)


def pep(speed=10., r=1.0, trim=None, draft=None, dtrim=0.0, dz=0.0, edge=0):
    """dtrim [deg] at constant CG height; dz [m] raises the CG."""
    q = pep_data()
    if trim is None:
        e = pep_savitsky(speed, q)
        draft = e['keel_wetted'] * np.sin(np.radians(e['tau']))
        z = cg_height(q, e['tau'], draft) + dz
        trim = e['tau'] + dtrim
        draft = attitude(q, trim, z)
    kw = draft / np.sin(np.radians(max(trim, .5)))
    c = dict(name=f'pep_v{speed:g}', surface=geom.pep, speed=speed, trim=trim, draft=draft, rho=RHO_BRACKISH, nu=NU, cg=q['cg'],
             length=q['L'], weight=q['mass'] * G, eps=q['eps'], arm=q['arm'], thrust='shaft')
    m = mesh_planing(q['L'], q['B'], draft, r, keel_wet=min(kw, .8 * q['L']), speed=speed)
    if edge:                                                # extra levels on the last 80 mm of bottom and the lowest 30 mm of transom
        m['edge'] = dict(level=3 + edge, bottom=.08, transom=.03, half=q['B'] / 2, beta=q['beta'])
    return c, m


def pep_roll(speed=10., heel=0.0, yaw=0.0, r=1.0, trim=None, draft=None, shape=None):
    """Full-width race boat held at its upright running trim and CG height, heeled about the CG (starboard down +) and yawed (bow to starboard +)."""
    if trim is None:
        trim, draft = ROLL_ATTITUDE[speed]
    c, m = pep(speed, r, trim, draft) if not shape else pep_strakes(shape, speed, trim, draft, 0, r)      # shape: strakes.py
    c.update(heel=heel, yaw=yaw, beam=pep_data()['B'])
    m['full'] = True
    return c, m


# trim [deg] and draft of the transom keel [m], frozen so that all roll runs share one attitude per speed
ROLL_ATTITUDE = {6.0: (5.07, 0.1228), 8.0: (3.84, 0.0937), 10.0: (2.96, 0.0761)}


def naca(heel=15., yaw=0.0, r=1.0):
    """Savitsky, Prowse and Lueders (1958), NACA TN 4187, table I(f): 20 deg prism, trim 6 deg, speed coefficient 14, load coefficient 12.25.
    Held at the draft measured for that load. Moments about the keel, 3 beams forward of the transom. The model was 9 beams long; the dry front is cut."""
    b, Cv, rho = .0508, 14.0, 1000.
    v = Cv * np.sqrt(G * b)
    draft = NACA_15['d_b'] * b
    c = dict(name='naca', surface=partial(geom.prism, 6.5 * b, b, 20., .5 * b), speed=v, trim=6.0, draft=draft, heel=heel, yaw=yaw, rho=rho, nu=NU, cg=(3 * b, 0.0),
             length=6.5 * b, beam=b, weight=12.25 * rho * G * b ** 3, exp=NACA_15)
    m = mesh_planing(6.5 * b, b, draft, r, keel_wet=draft / np.sin(np.radians(6.)), speed=v)
    m['layers']['first'] *= 1.6                             # small model: keeps the wall cells in the range of the wall functions
    m['full'] = True
    return c, m


# Mean of the four runs at roll +15, +15, -15, -15 deg, sign turned to +15; body axes, divided by 0.5 rho V^2 b^2 (b^3 for moments): side
# force, yaw moment at the transom, roll moment about the keel. Body-axis values were recomputed from the wind-axis columns, because the
# printed body-axis roll moment of the first run (0) contradicts them (-0.0174). err: 95 % precision of the mean, from the stated one of a reading.
NACA_15 = dict(d_b=.4875, lift_wind=.125, Lk=4.425, L_down=4.1375, L_up=2.85, Y=-.0129, N1=-.0586, K=-.0139,
               K_runs=[-.0174, -.0166, -.0156, -.0062], Y_runs=[-.0159, -.0156, -.0110, -.0090], N1_runs=[-.0631, -.0502, -.0674, -.0538],
               err=dict(Y=.0022, K=.0045, N1=.0079))


SHAPES = dict(cat='roboboat', demi='robo_demi', catlift='robo_lift')


@lru_cache(maxsize=None)
def robo_data(shape='cat'):
    D, F = geom.design('roboboat'), mass_props('roboboat')
    h = D['hull']
    drop = D['layout']['thruster_drop'] / 1000
    s = geom.BUILD['robo_demi' if shape == 'demi' else SHAPES[shape]]()
    vol = F['mass'] / RHO_FRESH / 2
    cg = (F['lcg'], F['vcg'])
    trim, T = geom.float_level(s, vol, *cg, trim0=0, draft0=.06)
    if shape == 'catlift':                                  # same mass and same static trim as the baseline; CG moved to suit
        trim = robo_data('cat')['trim0']
        from scipy.optimize import brentq
        T = brentq(lambda t: geom.hydrostatics(s, trim, t)['volume'] - vol, .02, .18)
        xb = geom.hydrostatics(s, trim, T)['xb']
        cg = (float(brentq(lambda x: geom.body_to_world((x, cg[1]), trim, T)[0] - xb, 0, h['loa'])), cg[1])
    return dict(mass=F['mass'], L=h['loa'], B=h['demihull_beam'], sep=h['separation'], cg=cg, trim0=float(trim), T=float(T), arm=cg[1] + drop,
                surf=s, vol=vol)


def roboboat(speed=2., r=1.0, trim=None, draft=None, shape='cat', shift=0.0):
    """shift: moves the grid along x by this part of a cell, same cell sizes (one folded face at the stem stopped demi_v2_a0). shape: cat (as designed), catlift (stern rocker lifted clear of the water), demi (one hull alone, half the weight)."""
    q = robo_data(shape)
    trim, draft = (q['trim0'], q['T']) if trim is None else (trim, draft)
    single = shape == 'demi'
    c = dict(name=f'{shape}_v{speed:g}', surface=geom.BUILD[SHAPES[shape]], speed=speed, trim=trim, draft=draft, rho=RHO_FRESH, nu=NU,
             cg=q['cg'], length=q['L'], weight=q['mass'] * G / (2 if single else 1), arm=q['arm'], eps=0.0, thrust='shaft', single=single)
    y = q['B'] / 2 if single else (q['sep'] + q['B']) / 2
    m = mesh_displacement(q['L'], q['T'], q['B'] / 2, y, r)
    x0, x1, *rest = m['domain']
    m['domain'] = (x0 + shift * m['dx'], x1 + shift * m['dx'], *rest)
    return c, m


def pep_strakes(shape='v0', speed=10., trim=3.0, draft=.075, edge=1, r=1.0):
    """Race boat with bottom strakes (strakes.py), fixed attitude, half width. Every shape gets the same finer bands along both strake lines."""
    import strakes
    c, m = pep(speed, r, trim, draft, edge=edge)
    c['surface'] = partial(strakes.hull, shape)
    m['bands'] = dict(level=4, distance=.007)
    m['surf_region']['strake'] = (4, 4)
    m['layers']['n']['strake'] = 2
    return c, m


def pep_tabs(angle=2., speed=10., trim=3.12841, draft=.07486, r=1.0):
    """Race boat with trim tabs (tabs.py) at the attitude of pep_v10_eq_edge1, the run without them. Same edge recipe, continued around the tabs."""
    import tabs
    c, m = pep(speed, r, trim, draft, edge=1)
    c['surface'] = partial(tabs.hull, angle)
    m['tabs'] = angle
    m['surf_region'].update(tab=(4, 4), tabback=(4, 4))
    m['layers']['n'].update(tab=3, tabback=2)              # like the bottom and the transom
    return c, m


def pep_roll_strakes(shape='v0', heel=5., speed=10., r=1.0, yaw=0.0, cg=(.718, .126), mass=38.1):
    """roll_v10_h5 with or without the strakes of `shape` v1; default CG and mass are those of that run (38.1 kg design). Both variants get the
    same finer cells along the v1 strake lines: the plain recipe has two cells across a strake, too few to shape it."""
    import strakes
    c, m = pep_roll(speed, heel, yaw, r=r)
    c.update(surface=partial(strakes.hull, shape), cg=tuple(cg), weight=mass * G)
    m['bands'] = dict(level=4, distance=.007, shape='v1')
    m['surf_region']['strake'] = (4, 4)
    m['layers']['n']['strake'] = 2
    return c, m


FAMILY = dict(wigley=wigley, fridsma=fridsma, pep=pep, roboboat=roboboat, roll=pep_roll, naca=naca, strakes=pep_strakes, rollstrakes=pep_roll_strakes, tabs=pep_tabs)


# ------------------------------------------------------------------ named production cases

R2 = 2 ** .5


def registry():
    """name -> (block, family, kwargs, needs), in order of priority. Blocks are independent of each other, so each can run on
    its own machine. Cases with 'needs' are placed at the equilibrium computed from those runs."""
    C = {}
    P = C.__setitem__
    # verification first: if these fail, nothing below them is worth running
    P('fridsma_slr6', ('pep-verify', 'fridsma', dict(slr=6), None))
    P('fridsma_slr4', ('pep-verify', 'fridsma', dict(slr=4), None))
    for s in (6, 4):                                        # free attitude: the same method as for the race boat, against the tank
        n = f'fridsma_slr{s}'
        P(n + '_a1', ('pep-verify', 'fridsma', dict(slr=s, dtrim=-.6), None))
        P(n + '_a2', ('pep-verify', 'fridsma', dict(slr=s, dz=.005), None))
        P(n + '_eq', ('pep-verify', 'fridsma', dict(slr=s), [n, n + '_a1', n + '_a2']))
    P('wigley_fn0316', ('roboboat-verify', 'wigley', dict(fn=.316), None))
    for v, b in ((4., 'pep-hump'), (3., 'pep-hump'), (10., 'pep-cruise'), (5., 'pep-mid'), (6., 'pep-mid')):
        n = f'pep_v{v:g}'
        P(n + '_a0', (b, 'pep', dict(speed=v), None))
        P(n + '_a1', (b, 'pep', dict(speed=v, dtrim=1.0), None))
        P(n + '_a2', (b, 'pep', dict(speed=v, dz=-.008), None))
        P(n + '_eq', (b, 'pep', dict(speed=v), [n + s for s in ('_a0', '_a1', '_a2')]))
    for sh in ('cat', 'catlift', 'demi'):
        for v in (2., 1.5, 2.5):
            n = f'{sh}_v{v:g}'
            b = {'cat': 'roboboat-cat', 'catlift': 'roboboat-lift', 'demi': 'roboboat-demi'}[sh]
            P(n + '_a0', (b, 'roboboat', dict(speed=v, shape=sh), None))
            P(n + '_eq', (b, 'roboboat', dict(speed=v, shape=sh), [n + '_a0']))
    for g, r in (('_c', R2), ('_f', 1 / R2)):
        P('fridsma_slr6' + g, ('pep-grid', 'fridsma', dict(slr=6, r=r), None))
        P('pep_v10_a0' + g, ('pep-grid', 'pep', dict(speed=10., r=r), None))
    for g, r in (('_c', 1.3), ('_f', 1 / 1.3)):             # longer runs, so a smaller step between grids
        P('wigley_fn0316' + g, ('roboboat-grid', 'wigley', dict(fn=.316, r=r), None))
        P('cat_v2_a0' + g, ('roboboat-grid', 'roboboat', dict(speed=2., r=r), None))
    # full-width runs with heel: roll stiffness at speed
    P('fridsma_slr6_full', ('roll-verify', 'fridsma', dict(slr=6, full=True), None))
    P('naca_h15', ('roll-verify', 'naca', dict(heel=15.), None))
    P('naca_h15_c', ('naca-check', 'naca', dict(heel=15., r=1.25), None))       # does the staircase pattern on the lowered side bias the roll moment
    P('naca_h15_co5', ('naca-check', 'naca', dict(heel=15., _solver=dict(maxCo=5, maxAlphaCo=5, pRel=0, pFinal=0)), None))
    for v, h in ((10., 5.), (10., 0.), (10., 10.), (8., 5.), (6., 5.)):
        P(f'roll_v{v:g}_h{h:g}', ('roll-pep', 'roll', dict(speed=v, heel=h), None))
    for g, r in (('_c', 1.25), ('_f', .8)):
        P('roll_v10_h5' + g, ('roll-grid', 'roll', dict(speed=10., heel=5., r=r), None))
    P('roll_v10_h5_co5', ('roll-check', 'roll', dict(speed=10., heel=5., _solver=dict(maxCo=5, maxAlphaCo=5, pRel=0, pFinal=0)), None))    # does the water stay on the lowered side wall
    P('roll_v10_h0_y3', ('roll-yaw', 'roll', dict(speed=10., yaw=3.), None))
    P('roll_v10_h0_y6', ('roll-yaw', 'roll', dict(speed=10., yaw=6.), None))                # is the roll moment of the yaw linear
    P('roll_v10_h10_y3', ('roll-yaw', 'roll', dict(speed=10., heel=10., yaw=3.), None))      # does the roll moment of the yaw survive heel
    for s in ('v1', 'v0'):                                  # does a pair of strakes change the roll stiffness?
        P(f'roll_v10_h5_strake_{s}', ('roll-strakes', 'rollstrakes', dict(shape=s), None))
        P(f'roll_v10_h0_y3_strake_{s}', ('roll-strakes', 'rollstrakes', dict(shape=s, heel=0., yaw=3., cg=(.721, .125), mass=41.77), None))      # as roll_v10_h0_y3
    P('fridsma_slr6_co5', ('pep-verify', 'fridsma', dict(slr=6, _solver=dict(maxCo=5, maxAlphaCo=5, pRel=0, pFinal=0)), None))
    P('wigley_fn0316_co5', ('roboboat-verify', 'wigley', dict(fn=.316, _solver=dict(maxCo=5, maxAlphaCo=5, pRel=0, pFinal=0)), None))
    # does the false suction ahead of the transom come from the cell size at its lower edge? Same attitude as the grid study
    # (edge=2 loses half of the wall layers on the bottom, so it is not in the list)
    P('pep_v10_a0_edge1', ('pep-edge', 'pep', dict(speed=10., trim=2.9597543549117877, draft=.07613513123656007, edge=1), None))
    P('fridsma_slr6_edge1', ('pep-edge', 'fridsma', dict(slr=6, edge=1), None))
    # balance at 41.77 kg, CG 0.721 / 0.125 m: slopes of pep_v10_a0, _a1, _a2, level from pep_v10_a0_edge1 (equilibrium.solve)
    P('pep_v10_eq_edge1', ('pep-edge', 'pep', dict(speed=10., trim=3.12841, draft=.07486, edge=1), None))
    # trim tabs at that attitude; the run at 0 deg separates the bend from the longer bottom
    for d in (2., 0., 4.):
        P(f'pep_v10_tabs{d:g}', ('pep-tabs', 'tabs', dict(angle=d), None))
    for s in ('v0', 'v1', 'v2'):                            # spray strakes: none, one pair, two pairs
        P(f'pep_v10_strake_{s}', ('pep-strakes', 'strakes', dict(shape=s), None))
    return C
