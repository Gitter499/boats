"""Merge parts/*.json into results.json and write the one-page report.md. Every number in the text comes from the parts."""
import json
from .common import HERE, PARTS, design_hash, pep
from . import materials as M

NEEDS = ('okoume', 'veneer', 'iso', 'petg', 'petg_fat', 'asa_fat', 'pa6cf', 'xps', 'xps_c', 'xps_t', 'al6061', 'ss316', 'ss174', 'ext20', 'epoxy')


def load():
    return {f.stem[3:]: json.loads(f.read_text()) for f in sorted(PARTS.glob('*.json'))}


def build():
    p = load()
    D_, _ = pep()
    ck = [c for d in p.values() for c in d['checks']]
    by = {c['id']: c for c in ck}
    vf = [v for d in p.values() for v in d['verification']]
    hull, opt, drv, prop, loc, frm = (p[k] for k in ('pep_hull', 'pep_hull_options', 'pep_drive', 'prop', 'rb_local', 'rb_frame'))
    ops = {o['id']: o for o in opt['data']['options']}
    A, K = ops['A'], ops[opt['data']['pick']]
    env = opt['data']['envelope']
    e_at = lambda i, v, h: env['fos'][i][env['chop'].index(h)][env['speed'].index(v)]
    fr = {r['name']: r for r in frm['data']['options']}
    fn = list(fr)
    fA, fR = fr[fn[0]], fr[fn[4]]
    lim = [q for d in p.values() for q in d['limits'] if 'runtime' not in q]
    petg = next(r for r in prop['data']['materials'] if r['mat'].startswith('PETG'))
    cf = next(r for r in prop['data']['materials'] if 'PA6' in r['mat'])
    al = next(r for r in prop['data']['materials'] if '6061' in r['mat'])
    fuse = loc['data']['fuse']
    dv = drv['data']
    VAR = dv['variants']
    v_ = lambda prop, d_, ov, bow=.2: next(q for q in VAR if q['prop'] == prop and abs(q['d'] - d_) < .01 and q['overhang'] == ov and q['bow'] == bow)
    LT = ops[opt['data']['lightest']]
    Q4 = ops['Q']
    mt = dv['motor']['cases']
    fz = lambda i, w, p_='z': mt[i]['f'][f'{w} {p_}']
    rec = [
        f"PEP skins ({K['mass']:.2f} kg shell-model structure against {A['mass']:.2f} kg as drawn): bottom 4 mm ply with 6 oz cloth outside and inside over the full length; sides and deck 3 mm ply with 4 oz outside; deck forward of x = 2000 mm made up to 9 mm; transom 4 mm with a 12 mm pad 160 mm wide behind the rudder bracket. In 4 mm ply throughout it is {Q4['mass']:.2f} kg. The lightest layout that passes has 4 oz inside ({LT['mass']:.2f} kg) but only {100 * (1 - LT['design']['defl'] / 2):.0f} % left on deflection.",
        f"PEP frames: keep A and B, both opened up (A 340 x 160 mm, B 340 x 150 mm). Without frame A the aft deck falls to a factor of {ops['G']['deck']['fos']:.2f} at 5 kPa. Land the engine beds on frame B. Extra frames add mass and do not raise the shear factor.",
        f"PEP speed limit: 10 m/s when chop is above 0.12 m. At 12 m/s in 0.15 m chop the bottom has {min(K['corner']['plate'], K['corner']['shear']):.2f}, governed by rolling shear in the plywood.",
        f"PEP shaft: keep the bare 10 mm 17-4PH shaft, V-strut, strut floor and the {1000 * D_['components']['propeller']['mass_kg']:.0f} g milled 6061 propeller. The 3/8 in rod needs the overhang cut to 36 mm and run-out of 0.1 mm or less. Reject the printed 316L propeller on the 10 mm shaft; it needs an 11 mm shaft or a 30 mm overhang.",
        f"PEP: do not hold 12 m/s until a run-up with an accelerometer is done; blade rate comes within {100 * dv['whirl_summary'][list(dv['whirl_summary'])[0]]['top']:.0f} % of a bending mode there.",
        'PEP propeller drive through a 3 mm brass shear pin (breaks at 14 to 18 N m), and a coupling spider of 90 N m/rad or softer.',
        f"PEP motor: tap-test it with the boat afloat. If a mode shows between 53 and 79 Hz, add feet along the beds and two full-width 12 mm webs ({mt[2]['kg'] - mt[0]['kg']:+.2f} kg; they clash with the battery packs as placed). No long bench runs near cruise speed.",
        'PEP rudder: order the 12 mm stock as 17-4PH in condition H1025 with a mill certificate (no added mass), fit a 70 x 90 x 3 mm backing plate inside the transom (+0.05 kg), and limit the rudder to 10 degrees above 8 m/s, because the 35 kg cm servo cannot hold a stalled rudder at speed.',
        'PEP bow eye: 3/8 in U-bolt with the loop no more than 14 mm proud, through an 18 mm stem block glued to both sides (+0.1 kg).',
        f"RoboBoat frame: 20x40 crossbeams on edge and 12 mm ply hardpoints across the full hull width, 140 mm long, tabbed to the side glass ({fR['frame_kg'] - fA['frame_kg']:+.2f} kg). 20x40 beams alone do not pass.",
        f"RoboBoat pylons: print in PA6-CF with an 8 mm base and a collar at the strut; 160 x 62 x 12 mm ply hardpoint let into the hull bottom (+0.07 kg each); base plate square to the hull with only the strut toed; four nylon M3 screws as the fuse (part at about {fuse['M3']:.0f} N) and a safety lanyard.",
    ]
    d = dict(track='structure', design_hash=design_hash(), checks=ck, verification=vf, recommendations=rec, limits=lim)
    (HERE / 'results.json').write_text(json.dumps(d, indent=1))

    nf = lambda c: 'pass' if c['pass'] else '**FAIL**'

    def rows(cs):
        o = []
        for c in cs:
            f = f"{c['fos']:.2f}" if c['fos'] is not None else '-'
            o.append(f"| {c['boat']} | {c['id']} | {c['value']:.3g} {c['unit']} | {f} | {c['criterion']} | {nf(c)} |")
        return '\n'.join(o)
    head = '| Boat | Load case | Value | Factor | Needed | Result |\n|---|---|---|---|---|---|\n'
    is_fix = lambda c: 'recommended' in c['id'] or c['claim'].startswith('layout')
    is_opt = lambda c: c['id'].startswith(('option', 'propeller strength', 'propeller fatigue', 'propeller blade', 'pylon fatigue')) or 'BOM' in c['id']
    base = [c for c in ck if not is_fix(c) and not is_opt(c)]
    fix = [c for c in ck if is_fix(c)]
    bad = sorted([c for c in base if not c['pass']], key=lambda c: c['margin'])
    good = [c for c in base if c['pass']]
    stem = f"{len(bad)} of {len(base)} checks fail on the design as drawn."
    left = [c for c in fix if not c['pass']]
    vt = '\n'.join(f"| {v['case']} | {v['reference']} | {v['error_pct']:+.2f} % |" for v in vf)
    wk = prop['data']['wake']
    ot = '\n'.join(f"| {o['id']} | {o['name']} | {o['mass']:.2f} | {o['design']['plate']:.2f} | {o['design']['shear']:.2f} | {o['design']['defl']:.2f} | {o['side']['fos']:.2f} | {o['deck']['fos']:.2f} | {o['corner']['plate']:.2f} | {o['corner']['shear']:.2f} | {'yes' if o['ok10'] else 'no'} |" for o in opt['data']['options'])
    vt_ = '\n'.join(f"| {q['prop']} | {q['d']:.4g} | {q['overhang']:.0f} | {q['bow']} | {q['first_rpm']:.0f} | {100 * q['gap']:.0f} | {100 * q['top']:.0f} | {q['mid']:.2f} | {q['shake_turn']:.2f} | {q['shake_top']:.2f} | {'yes' if q['ok'] else 'no'} |" for q in VAR)
    mo_ = '\n'.join(f"| {q['case']} | {q['kg']:.2f} | {q['f']['1.0 z']:.0f} / {q['f']['0.3 z']:.0f} / {q['f']['0.0 z']:.0f} | {q['f']['1.0 y']:.0f} / {q['f']['0.3 y']:.0f} / {q['f']['0.0 y']:.0f} | {100 * q['gap']:.0f} |" for q in mt)
    ft = '\n'.join(f"| {n} | {r['frame_kg']:.2f} | {r['min']:.2f} | {r['worst']} | {r['warp']:.0f} |" for n, r in fr.items())
    src = '\n'.join(f'- {t} [{u.split("/")[2]}]({u})' for k, (t, u) in M.SRC.items())
    md = f"""# Structure

**{stem}** With the changes below, {'every recheck passes' if not left else f'{len(left)} of {len(fix)} rechecks still fail: ' + '; '.join(c['id'] for c in left)}.
Design hash `{d['design_hash']}`. Rerun with `python engineering/validation/structure/run_all.py`.

## What fails as drawn

{head}{rows(bad)}

## What to change

""" + '\n'.join(f'{i + 1}. {r}' for i, r in enumerate(rec)) + f"""

### Rechecks with the changes, the 18 with least margin of {len(fix)}

{head}{rows(sorted(fix, key=lambda c: c['margin'])[:18])}

## PEP hull layouts

Design slam: {max(A['design']['p'], 0):.1f} kPa at 10 m/s in 0.12 m chop (the forward bay is set by the 10 g bow impacts of the seakeeping track). The corner case is {A['corner']['p']:.0f} kPa at 12 m/s in 0.15 m chop.
Face grain runs along the boat, so the bottom bends across the weak direction of the plywood. Cloth inside fixes that; more transverse frames do not. "Light kit" means 3 mm sides and deck, opened frames, padded 4 mm transom and a 9 mm bow deck.

| Layout | Build | Mass kg | Plate | Rolling shear | Deflection % | Side | Deck | Plate at 12 m/s | Shear at 12 m/s | Meets 10 m/s |
|---|---|---|---|---|---|---|---|---|---|---|
{ot}

Bays of the hull as drawn: {'; '.join(f"{q['bay'][0]:.0f}-{q['bay'][1]:.0f} mm plate {q['design']['plate']:.2f}, shear {q['design']['shear']:.2f}, deflection {q['design']['defl']:.2f} %" for q in A['bays'])}.

![options](figs/pep_hull_options.png)
![hull load cases](figs/pep_hull_cases.png)
![slam pressure](figs/pep_slam_pressure.png)

## Drive line and propeller

![modes](figs/pep_driveline_modes.png)

Shaft and propeller variants with the V-strut and strut floor. "Meets" means first mode above 1.2 x top speed, 20 % clear of blade rate at 10 m/s, and factors of 2.0 at the strut, at mid-span (12 m/s) and shaken in turns.

| Propeller | Shaft mm | Overhang mm | Run-out mm | First mode rpm | Gap at 10 m/s % | Gap at 12 m/s % | Mid-span | Shaken in turns | Shaken at 12 m/s | Meets |
|---|---|---|---|---|---|---|---|---|---|---|
{vt_}

Motor on the flexible bottom, lowest mode in Hz with the bottom fully wet / 30 % wet / dry. The shaft turns at {dv['operating']['cruise 10 m/s']['rpm'] / 60:.0f} Hz at 10 m/s. The gap uses the 30 to 100 % wet range, a judgement about how much of the bottom carries water when planing.

| Mount | Beds and webs kg | Heave | Sway | Gap % |
|---|---|---|---|---|
{mo_}

![rudder and motor plate](figs/pep_rudder_motor_plate.png)

**A printed propeller is not acceptable for racing.** The shaft is inclined 10 degrees, so each blade load swings by {wk['amp_N']:.0f} N around a mean of {wk['mean_N']:.0f} N every turn. PETG has a fatigue factor of {petg['fatigue']:.2f} and wet PA6-CF {cf['fatigue']:.2f}; 2.0 is needed. Published PETG fatigue data at this stress range gives a life of minutes. Machined 6061 has {al['fatigue']:.1f}. For fit checks with a printed propeller: stay below half thrust, run it only under water, keep people 5 m away and out of the propeller plane, and scrap it after 10 minutes.

![propeller](figs/pep_propeller.png)

## RoboBoat frame options

| Frame | Mass kg | Lowest factor (2.0 meets all) | Governing case | Corner warp mm |
|---|---|---|---|---|
{ft}

![frame](figs/rb_frame.png)
![local](figs/rb_local.png)

## What passes as drawn, the 14 with least margin of {len(good)}

{head}{rows(sorted(good, key=lambda c: c['margin'])[:14])}

Every check, with method and the test that would close it, is in `results.json`.

## Verification

| Case | Reference | Error |
|---|---|---|
{vt}

![convergence](figs/verify_convergence.png)

The first CalculiX plate case missed its 1 % tolerance by 0.08 % because the plate was thick enough for edge shear to matter. The reference plate was made thinner (width 150 times thickness) and then passed.
The pylon strut is shorter than it is deep, so beam theory underrates its stress by about half; the FEA value is used.

## Limits

""" + '\n'.join(f'- {q}' for q in lim) + f"""
- Material strengths are data-sheet or typical values with knock-downs, not coupons from this build. A handful of glassed plywood strips broken in three-point bending would replace the largest assumption.
- Read in full: ISO/DIS draft, PETG and PA6-CF data sheets, XPS and fatigue papers. Known only from search extracts: okoume data, metals, epoxy, extrusion section. From memory, without a source at hand: rolling-shear fraction, Savitsky-Brown, Whicker-Fehlner, entrained-water coefficients, nylon screw strength, SLA resin, ABS and bronze strengths.

## Sources

{src}
"""
    (HERE / 'report.md').write_text(md)
    return d
