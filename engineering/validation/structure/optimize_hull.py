"""PEP bottom structure trade: skin, glass, stringers, frame count. Finds the lightest layout that meets every criterion."""
import copy
import numpy as np
from lib.common import *
from lib import materials as M, slam_panel as SP, loads as Lo
from lib.pep_hull import Hull, options
from lib.pep_cases import bow_pressure, design_pressures, panel_case, run_global

P = Part('11_pep_hull_options')
D, L = pep()
base = options(D)
fr0 = base['frames']
b = L.BC / 2 / np.cos(L.BETA) * 1000
g = Lo.pep_geom(D, L)
xa, xb, xc = [f['x'] for f in fr0]
ST = lambda t, h, y=.56: ((round(y * L.BC * 500), xa, xc, h, t),)
mid = lambda x, n: dict(x=x, open=[240, 130, 180], name=n)
extra = [fr0[0], mid((xa + xb) / 2, 'frame A2'), fr0[1], mid((xb + xc) / 2, 'frame B2'), fr0[2]]
bed = dict(bed_x=[base['bed_x'][0], xb])                                        # engine beds run on to frame B instead of stopping 40 mm short
one = dict(frames=fr0[1:], **bed)                                               # frame B and the bulkhead only
open_fr = [dict(fr0[0], open=[340, 160, 190]), dict(fr0[1], open=[340, 150, 190]), fr0[2]]
# weight taken out where the loads are small: sides, deck, transom outside the rudder pad; put back at the bow, where tow and collision arrive
light = dict(side_ply=3, deck_ply=3, side_outer=136, deck_outer=136, frames=open_fr, transom=4, transom_pad=(80, 12), bow_pad=(base['bow_pad'][0], 3 + D['structure']['foredeck_doubler']['thick_mm']), **bed)
lap = dict(inner_to=xb + 80)                                                    # inside cloth from the transom to 80 mm past frame B only
OPT = [
    ('A', 'as drawn: 4 mm, 6 oz out and in', {}),
    ('R', 'A without the foredeck doubler', dict(bow_pad=None)),
    ('B', 'A with 4 oz in', dict(inner=136)),
    ('C', 'A without inside cloth', dict(inner=0)),
    ('D', '5 mm bottom, 6 oz out only', dict(ply=5, side_ply=4, inner=0)),
    ('E', 'A + 12x25 stringer a side', dict(stringers=ST(12, 25))),
    ('F', 'A + two extra frames', dict(frames=extra)),
    ('G', 'A without frame A', dict(frames=fr0[1:])),
    ('H', 'A without frames A and B', dict(frames=fr0[2:])),
    ('J', 'light kit, 6 oz in', dict(**light)),
    ('K', 'light kit, 6 oz in, aft 2/3 only', dict(**light, **lap)),
    ('L', 'light kit, 4 oz in', dict(**{**light, 'inner': 136})),
    ('M', 'light kit, no inside cloth, grain across', dict(grain=90, **{**light, 'inner': 0})),
    ('N', 'light kit, 4 oz both, grain across', dict(grain=90, outer=136, **{**light, 'inner': 136})),
    ('P', 'light kit, 5 mm bottom', dict(ply=5, **light)),
    ('S', 'light kit with a 4 mm deck, 6 oz in', dict(**{**light, 'deck_ply': 4, 'bow_pad': base['bow_pad']})),
    ('T', 'light kit with a 4 mm deck, 4 oz in', dict(**{**light, 'deck_ply': 4, 'bow_pad': base['bow_pad'], 'inner': 136})),
    ('Q', 'light kit in 4 mm ply throughout', dict(**{**light, 'side_ply': 4, 'deck_ply': 4, 'bow_pad': base['bow_pad']})),
]
GRAIN_JOINT = ('M', 'N')                                                       # these need a glued joint across the bottom near x = 1.1 m
chine = L.curves(401)[1] * 1000
half = lambda x: float(np.interp(x, chine[:, 0], chine[:, 1])) / np.cos(L.BETA)


def assess(kw):
    o = options(D, **kw)
    H = Hull(D, L, o, h=32., hb=12.)
    lam = H.lam['bottom']
    fr = [0] + sorted(f['x'] for f in o['frames'])
    bays = [q for q in zip(fr[:-1], fr[1:]) if q[1] - q[0] > 300]
    f_ = 1e-3
    r = dict(mass=sum(H.mass().values()), bays=[])
    for bay in bays:
        a, bw = bay[1] - bay[0], half(bay[0] + .25 * (bay[1] - bay[0]))
        u, res, fld, w = panel_case(H, 1.0, *bay)                               # linear: scale from 1 kPa
        bt = max((n for n in res if n.startswith('bottom')), key=lambda n: res[n]['u'])
        cs = H.clear_shear()[0]
        q = dict(bay=bay, width=bw)
        lam = H.lam['bottom fwd' if 'bottom fwd' in H.lam and bay[0] >= xb else 'bottom']
        for k, v, h, cap in (('design', D['race']['v_cruise'], .12, 6.), ('corner', 1.2 * D['race']['v_cruise'], .15, 7.)):
            iso = Lo.iso_bottom(g, v, a * f_, bw * f_, sum(bay) / 2 * f_, ncap=cap)['p']
            vn = Lo.impact_velocity(v, h)
            full = max(iso, SP.respond(lam, g, vn, a, bw)['p_eq'])
            bow = bow_pressure(D, L, bay)[0] if bay == bays[-1] else 0.
            full = max(full, bow)
            p = full
            if o['stringers']:
                ys = o['stringers'][0][0] / np.cos(L.BETA)
                p = max(iso, bow, *(SP.respond(lam, g, vn, a, w_, y0=y_)['p_eq'] for y_, w_ in ((0, ys), (ys, bw - ys))))
            q[k] = dict(p=p, plate=1 / (res[bt]['u'] * p), shear=1 / (cs * p), defl=100 * w * full / bw / (1 if not o['stringers'] else .56),
                        stiff=min([1 / (res[n]['u'] * full) for n in res if n.startswith('stringer') or n in [z['name'] for z in o['frames']]] + [99]))
        r['bays'].append(q)
    # topsides at half the bottom pressure, deck at the ISO minimum of 5 kPa, on the longest bay
    bay = max(bays, key=lambda q: q[1] - q[0])
    for k, grp, p in (('side', 'side', .5 * r['bays'][0]['design']['p']), ('deck', 'deck', 5.)):
        u, res, fld, w = panel_case(H, p, *bay, group=grp)
        m = [n for n in res if n.startswith(grp)]
        e = np.unique(H.q[np.isin(H.g, [H.names.index(n) for n in m])])
        r[k] = dict(p=p, fos=1 / max(max(res[n]['u'], res[n]['shear']) for n in m), defl=float(np.abs(u.reshape(-1, 6)[e, :3]).max()))
    for k in ('design', 'corner'):
        r[k] = {q: (max if q in ('p', 'defl') else min)(b_[k][q] for b_ in r['bays']) for q in r['bays'][0][k]}
    r['fos'] = min(r['corner'][k] for k in ('plate', 'shear', 'stiff'))
    r['low'] = min([r['design'][k] for k in ('plate', 'shear', 'stiff')] + [r['side']['fos'], r['deck']['fos']])
    r['ok10'] = bool(r['low'] >= 2 and r['design']['defl'] <= 2)
    r['ok'] = bool(r['ok10'] and r['fos'] >= 2)
    r['shear_at'] = [0, 0, 0]
    return r


rows = []
print(f"{'':2s} {'layout':42s} {'mass':>6s} {'p10':>5s} {'plate':>6s} {'shear':>6s} {'stiff':>6s} {'defl%':>6s} {'side':>5s} {'deck':>5s} | {'p12':>5s} {'plate':>6s} {'shear':>6s} {'stiff':>6s}")
for id_, name, kw in OPT:
    r = assess(kw)
    r.update(id=id_, name=name)
    rows.append(r)
    d, c = r['design'], r['corner']
    print(f"{id_:2s} {name:42s} {r['mass']:6.2f} {d['p']:5.1f} {d['plate']:6.2f} {d['shear']:6.2f} {d['stiff']:6.2f} {d['defl']:6.2f} {r['side']['fos']:5.2f} {r['deck']['fos']:5.2f} | {c['p']:5.1f} {c['plate']:6.2f} {c['shear']:6.2f} {c['stiff']:6.2f}  {'PASS' if r['ok'] else ('10 m/s only' if r['ok10'] else 'fail')}", flush=True)
P.d['data']['options'] = rows

# ---- operating envelope: safety factor against speed and chop for the drawn hull and the lightest hull that meets the design case
good = sorted([r for r in rows if r['ok10']], key=lambda r: r['mass'])
nojoint = [r for r in good if r['id'] not in GRAIN_JOINT]                         # grain across needs a glued joint in the bottom
GC, light_ = {}, None
for r in nojoint:                                                               # lightest first: the panels pass, now the whole boat
    H = Hull(D, L, options(D, **next(q[2] for q in OPT if q[0] == r['id'])))
    gc = run_global(H, D, L, r['design']['p'])
    r['whole'] = {k: dict(fos=q['fos'], req=q['req'], worst=q['worst']) for k, q in gc.items()}
    r['ok_whole'] = all(q['fos'] >= q['req'] for q in gc.values())
    print('whole boat', r['id'], r['ok_whole'], {k: round(q['fos'], 2) for k, q in gc.items() if q['fos'] < 1.6 * q['req']}, flush=True)
    if r['ok_whole']:
        light_, HP, GP = r, H, gc
        break
pick = light_                                                                   # the lightest layout that meets every panel and whole-boat check
P.d['data']['lightest'] = light_['id']
P.d['data']['pick'] = pick['id']
sp, ch = np.array([6, 8, 10, 12.]), np.array([.05, .08, .12, .15, .2])
env = {}
for id_ in ('A', pick['id']):
    kw = next(o[2] for o in OPT if o[0] == id_)
    o = options(D, **kw)
    lam = M.laminate(o['ply'], 0 if o['inner_to'] else o['inner'], o['outer'], grain=o['grain'])
    r = next(q for q in rows if q['id'] == id_)
    fr = [0] + sorted(f['x'] for f in o['frames'])
    a = max(np.diff(fr))
    k = min(min(q['design']['plate'], q['design']['shear']) * q['design']['p'] for q in r['bays'])      # pressure at which the plating reaches nominal failure
    env[id_] = [[float(k / SP.respond(lam, g, Lo.impact_velocity(v, h), a, b)['p_eq']) for v in sp] for h in ch]
P.d['data']['envelope'] = dict(speed=sp, chop=ch, fos=env)
for i, e in env.items():
    print(i, np.round(e, 2).tolist())

# ---- whole-boat check of the picked layout
o, H, gc = options(D, **next(q[2] for q in OPT if q[0] == pick['id'])), HP, GP
P.d['data']['pick_mass_groups'] = H.mass()
P.d['data']['pick_options'] = {k: v for k, v in o.items()}
for k, r in gc.items():
    P.fos(f'recommended hull: {k}', 'PEP', f'layout {pick["id"]} survives {k}', 'whole-hull shell FEA with inertia relief', r['g'], r['fos'], r['req'], 'g', 'lift and tow tests with 2x load' if 'tow' in k or 'lift' in k else '', f"{r['note']}; worst in {r['worst']}")
for tag, pad in (('no foredeck doubler', None),):
    for k, r in run_global(Hull(D, L, options(D, bow_pad=pad)), D, L, rows[0]['design']['p']).items():
        if not ('tow' in k or 'collision' in k):
            continue
        P.fos(f'option: {tag}: {k}', 'PEP', f'hull survives {k}', 'whole-hull shell FEA with inertia relief', r['g'], r['fos'], r['req'], 'g', 'tow test with 2x load' if 'tow' in k else '', f"{r['note']}; worst in {r['worst']} ({r['mat']})")
d_ = pick['design']
P.fos('recommended hull: bottom plating, design slam', 'PEP', f"{pick['name']} at {pick['mass']:.2f} kg structure", 'shell FEA, frames held', d_['p'], d_['plate'], 2.0, 'kPa', 'pressure-bag test of one bay')
for q in pick['bays']:
    x_ = f"{q['bay'][0]:.0f}-{q['bay'][1]:.0f} mm"
    P.fos(f'recommended hull: bottom bay {x_}', 'PEP', 'bay survives the design slam', 'shell FEA, frames held', q['design']['p'], min(q['design']['plate'], q['design']['shear']), 2.0, 'kPa', 'pressure-bag test of one bay')
for q in rows[0]['bays']:
    x_ = f"{q['bay'][0]:.0f}-{q['bay'][1]:.0f} mm"
    P.fos(f'bottom bay {x_}, as drawn', 'PEP', 'bay survives the design slam', 'shell FEA, frames held', q['design']['p'], min(q['design']['plate'], q['design']['shear']), 2.0, 'kPa', 'pressure-bag test of one bay', f"deflection {q['design']['defl']:.2f} % of span")
for k in ('side', 'deck'):
    P.fos(f'recommended hull: {k} panel', 'PEP', f'{k} holds its panel pressure', 'shell FEA, frames held, bonded foam ignored', pick[k]['p'], pick[k]['fos'], 2.0, 'kPa', 'pressure-bag test')
pb, mb = bow_pressure(D, L, rows[0]['bays'][-1]['bay'])
P.d['data']['bow'] = dict(m_eff=mb, p=pb)
print(f'bow impact floor on the forward bay: {pb:.1f} kPa with {mb:.0f} kg effective')
P.fos('recommended hull: rolling shear, design slam', 'PEP', 'plywood core does not shear', 'shell FEA', d_['p'], d_['shear'], 2.0, 'kPa', 'short-beam shear coupon')
P.lim('recommended hull: deflection, design slam', 'PEP', 'panel stays stiff', 'shell FEA', d_['defl'], '% of span', '<= 2 % of span', 1 - d_['defl'] / 2, 'pressure-bag test')

p = plt()
fig, ax = p.subplots(1, 3, figsize=(12.8, 4.2), gridspec_kw=dict(width_ratios=[1.9, 1, 1], wspace=.35))
rs = sorted(rows, key=lambda r: r['mass'])[::-1]
for i, r in enumerate(rs):
    m = min(r['low'], 4.)
    ax[0].plot([0, m], [i, i], color=C['grid'], lw=1.2, zorder=1)
    ax[0].scatter([m], [i], s=52, color=C['blue'] if r['ok10'] else C['orange'], zorder=3)
    ax[0].text(4.05, i, f"{r['mass']:.2f} kg", va='center', fontsize=8, color=C['ink2'])
ax[0].set_yticks(range(len(rs)), [f"{r['id']}  {r['name']}" for r in rs], fontsize=8)
ax[0].axvline(2, color=C['ink'], lw=1, ls='--'); ax[0].text(2.03, len(rs) - .45, 'required', fontsize=8)
ax[0].set_xlim(0, 4.7); ax[0].grid(axis='y', visible=False)
ax[0].set_xlabel('lowest safety factor: 10 m/s in 0.12 m chop, sides, deck'); ax[0].set_title('Bottom layouts, heaviest at the bottom')
ax[0].scatter([], [], color=C['blue'], label='meets strength and stiffness'); ax[0].scatter([], [], color=C['orange'], label='misses one'); ax[0].legend(loc='upper center', bbox_to_anchor=(.45, -.16), ncol=2, fontsize=8)
for a, id_ in zip(ax[1:], ('A', pick['id'])):
    e = np.array(env[id_])
    im = a.imshow(np.clip(e, 0, 6), origin='lower', aspect='auto', cmap=seqmap().reversed(), vmin=0, vmax=6)
    a.set_xticks(range(len(sp)), [f'{v:.0f}' for v in sp]); a.set_yticks(range(len(ch)), [f'{h * 100:.0f}' for h in ch]); a.grid(False)
    a.set_xlabel('speed [m/s]'); a.set_ylabel('chop height [cm]')
    for i in range(len(ch)):
        for j in range(len(sp)):
            a.text(j, i, ('' if e[i, j] >= 2 else ('! ' if e[i, j] >= 1 else 'X ')) + f'{e[i, j]:.1f}', ha='center', va='center', fontsize=8, color='white' if e[i, j] < 3 else C['ink'])
    a.set_title(f"Layout {id_}: safety factor")
fig.text(.62, -.06, '! below 2.0     X breaks', fontsize=8, color=C['ink2'])
fig.savefig(FIGS / 'pep_hull_options.png'); p.close(fig)
P.save()
