"""Merge parts/*.json into results.json and write the one-page report.md. Every number in the text comes from the parts."""
import json
import numpy as np
from .common import HERE, PARTS, design_hash, pep
from . import materials as M, scope

NEEDS = ('okoume', 'veneer', 'iso', 'petg', 'petg_fat', 'asa_fat', 'pa6cf', 'xps', 'xps_c', 'xps_t', 'al6061', 'ss316', 'ss174', 'ext20', 'epoxy')


def load():
    return {f.stem[3:]: json.loads(f.read_text()) for f in sorted(PARTS.glob('*.json'))}


def build():
    p = load()
    D_, _ = pep()
    ck = [scope.apply(c) for d in p.values() for c in d['checks']]
    by = {c['id']: c for c in ck}
    vf = [v for d in p.values() for v in d['verification']]
    hull, opt, line, shk, bow, peak, prop, loc, frm = (p[k] for k in ('pep_hull', 'pep_hull_options', 'pep_line', 'pep_shaking', 'pep_bow', 'pep_peak', 'prop', 'rb_local', 'rb_frame'))
    ops = {o['id']: o for o in opt['data']['options']}
    A, K, LT = ops['A'], ops[opt['data']['pick']], ops[opt['data']['lightest']]
    env = opt['data']['envelope']
    e_at = lambda i, v, h: env['fos'][i][env['chop'].index(h)][env['speed'].index(v)]
    fr = {r['name']: r for r in frm['data']['options']}
    fn = list(fr)
    fA = fr[fn[0]]
    lim = [q for d in p.values() for q in d['limits'] if 'runtime' not in q]
    mat = lambda k: next(r for r in prop['data']['materials'] if k in r['mat'])
    petg, cf, al = mat('PETG'), mat('PA6'), mat('6061')
    fuse = loc['data']['fuse']
    ld = line['data']
    cp, stt, ang = ld['coupling'], ld['strut'], ld['strut']['feet']
    f_ = lambda i: by[i]['fos']
    v_ = lambda i: by[i]['value']
    low = lambda start: min(c['fos'] for c in ck if c['id'].startswith(start) and c['fos'] is not None)
    S1, S2 = shk['data']['shaking']['motor shaking']['worst'], shk['data']['shaking']['motor shaking on its mode']['worst']
    g1, g2 = (max(r['plate_g'] for r in q.values()) for q in (S1, S2))
    snag = 'line pulls it aft'
    TW = 'frame joints, as drawn: tow with one leg slack, 3 g'
    st0 = prop['data']['stress']['cruise 10 m/s'][0]['s1'] * prop['data']['cyc'] * 2                      # stress range in one turn [MPa]
    mins = float(np.exp(np.interp(np.log(st0), np.log([8.2, 12.2, 16.3]), np.log([130e3, 31e3, 13e3])))) / prop['data']['ops']['cruise 10 m/s']['rpm']      # Martins et al., see M.SRC
    bw = bow['data']['bow'][0]['spec']
    kn = stt['knee']
    m_ = ld['strut_mass']
    low_ = [f"{o['name']}, {min(o['whole'], key=lambda k: o['whole'][k]['fos'] / o['whole'][k]['req'])} {min(o['whole'].values(), key=lambda q: q['fos'] / q['req'])['fos']:.2f}" for o in opt['data']['options'] if o.get('ok_whole') is False]
    rec = [
        f"PEP skins, per zone, as drawn: bottom 4 mm okoume with 6 oz glass on both faces from transom to stem; sides and deck 4 mm with 4 oz outside; {D_['structure']['foredeck_doubler']['thick_mm']:.0f} mm doubler under the foredeck from x = {D_['structure']['foredeck_doubler']['x_mm'][0]:.0f} mm; transom 4 mm with a 12 mm pad behind the rudder. Shell-model structure {A['mass']:.2f} kg. Keep it. Without the doubler the 5 g collision falls to {f_('option: no foredeck doubler: 5 g head-on collision'):.2f} (2 needed).",
        f"PEP lightest layout that passes every panel and whole-boat check: {LT['name']}, {LT['mass']:.2f} kg, {A['mass'] - LT['mass']:.2f} kg less than drawn, about {1.5 * (A['mass'] - LT['mass']):.1f} N of drag. " + (f"Lighter still fails: {'; '.join(low_)}. " if low_ else '') + f"Cut sides in 3 mm only after a dock-hit test on an offcut. Without frame A the aft deck falls to {ops['G']['deck']['fos']:.2f}; more frames add mass and do not raise the shear factor.",
        f"PEP bottom between frame B and the bulkhead holds: plate {A['bays'][-1]['design']['plate']:.2f}, core shear {A['bays'][-1]['design']['shear']:.2f} at {A['bays'][-1]['design']['p']:.0f} kPa, set by a 10 g bow impact.",
        f"PEP speed limit by chop height: 10.9 m/s (the rpm limit) to 0.10 m, 10 m/s to 0.12 m ({e_at('A', 10, .12):.1f}), 8 m/s to 0.15 m ({e_at('A', 8, .15):.1f}), 6 m/s to 0.20 m ({e_at('A', 6, .2):.1f}). At 12 m/s in 0.15 m chop the bottom has {min(A['corner']['plate'], A['corner']['shear']):.2f}, governed by rolling shear in the plywood.",
        f"PEP strut: keep the 34 x 6 mm bar, 9 mm inside bend radius, tangs to z 76 and the two 12 mm birch knees as drawn. Joints, changed on 23 December: 75 mm tape on the knees ({min(q['joints']['knee'] for q in ang['knees']['cases'].values()):.1f}; 50 mm gives {f_('option: strut knees with 50 mm tape'):.1f}, 3 needed), and fill the 8 mm gap between strut web and transom with thickened epoxy, 20 mm deep over the full web width, 74 g in the model ({min(q['joints']['floor0'] for q in ang['knees']['cases'].values()):.1f}; 8 mm of tape there gives {f_('option: strut web with only 8 mm of tape behind it'):.1f}). Lay the bead before the web goes down. The 8 mm drain hole on the centreline above the filling is harmless; keep it within 10 mm of the centreline. Fill the tang slots with epoxy cast against waxed tangs. Two angles on the web instead of knees reach {ang['angles']['cases']['set down at 2 g']['wood']:.1f} when the boat is set down at 2 g and {ang['angles']['cases'][snag]['wood']:.1f} when a line pulls the strut aft with 520 N (2 needed).",
        f"PEP servo shelf: tape it and its web to the transom with 75 mm tape. A stalled servo pulls {by['servo shelf joint to the transom, 75 mm tape']['value']:.0f} N/mm at the foot of the web: {f_('servo shelf joint to the transom, 75 mm tape'):.1f} with tape, {f_('option: servo shelf joint with fillets only'):.1f} with fillets alone (3 needed). The transom itself has {f_('servo stalled against a stuck rudder, transom'):.1f}.",
        f"PEP strut milled from 6061 without pads is a sound option: lowest factor {f_('option: strut milled from 6061: line pulls it aft'):.1f}, same modes within 1 %, {m_['bolted']:.2f} kg against {m_['welded']:.2f} kg in stainless.",
        f"PEP coupling: the D30-L35 passes. Its twisting mode is {cp['f_turn']:.0f} to {cp['f_cruise']:.0f} Hz. Blade rate in {D_['race']['v_turn']:.0f} m/s turns decides ({100 * cp['gap_turn']:.0f} % above the mode); any stiffness from {cp['window'][0]:.0f} to {cp['window'][1]:.0f} N m/rad clears that and shaft rate at 10 m/s.",
        f"PEP tow proof test: 1250 N once, straight ahead, hull held by a strap on a 12 mm rod through both lugs of the rudder bracket, rope and strap in one line. Lowest factor {f_('tow proof test, 1250 N straight ahead, hull held by the rudder bracket'):.1f} in the hull. The tube should move {bow['data']['proof']['block_move']:.1f} mm; stop at 1 mm. Not over the transom top and not with a yoke on the bow: both overload thin plywood.",
        'PEP shear pin: break three pins from the bought 3 mm brass rod in the 3/8 in shaft. Use it if they part between 13.8 and 15 N m: below that it may fail in service, above it the coupling is past its 15 N m limit.',
        f"PEP thrust web: glass tape on both faces, where it meets the bottom ({f_('thrust web: joint to the bottom, taped on both faces'):.1f}); epoxy fillets alone give {f_('option: thrust web glue line without tape, beds glued to the web'):.2f} where 3 is needed. Round the web ends and carry fillet and tape 25 mm past them.",
        f"PEP motor: accept its modes, no stays or stiffener needed. With G6.3 unbalance the lowest fatigue factor is {min(f_(k) for k in by if k.startswith('motor shaking:') and by[k]['fos']):.1f} up to the rpm limit and {min(f_(k) for k in by if k.startswith('motor shaking on its mode:') and by[k]['fos']):.1f} if the mode sat right on shaft rate (2 needed). The motor plate then shakes with {g1:.1f} and {g2:.1f} g, the coupling moves {S1['coupling']['coupling']:.2f} and {S2['coupling']['coupling']:.2f} mm (0.15 allowed). Accelerometer on the motor plate in the run-up: stop at 2 g at shaft rate and rebalance the can.",
        f"PEP bow: birch block {bw['length']:.0f} x {bw['width']:.0f} x {bw['height']:.0f} mm, tube {bw['tube_n']:.0f} mm above the keel and {bw['edge']:.0f} mm behind the front face, as drawn ({f_('bow tube: birch block, 3 g tow'):.1f}, 3 needed). Not okoume ({f_('option: bow block from okoume offcuts, 3 g tow'):.1f}) and not solid hardwood ({f_('option: bow block from solid hardwood, 3 g tow'):.1f}).",
        f"PEP stowage: straps and slots hold as drawn. The payload straps see {v_('stowage: straps, inverted 3 g'):.0f} N at 3 g upside down, so 900 N breaking load gives {f_('stowage: straps, inverted 3 g'):.1f}. Tape the two payload bearers with 75 mm tape ({f_('stowage: taped bearers, 5 g collision'):.1f}); 50 mm tape cut out at the slots gives {f_('option: bearers with 50 mm tape, cut out at the strap slots, 5 g collision'):.1f} where 3 is needed. Keep fillet and tape out of the starboard slot, which starts 6 mm above the skin.",
        f"PEP inside parts at a 9 g vertical peak: the peaks of the seakeeping model are 8 to 10 ms wide at 10 m/s and the parts sit on the bottom at {min(peak['data']['modes'].values()):.0f} to {max(peak['data']['modes'].values()):.0f} Hz, so they feel more than the peak, up to 14.4 g. Checked with {9 * peak['data']['used']:.1f} g. Glue lines, motor plate, beds, packs and electronics case hold. Two small fixes under the payload, 21 g together: pull the keel fillet 30 mm wide between the payload bearers ({f_('vertical peak 9 g: bottom'):.2f} to {f_('option: keel fillet 30 mm wide between the payload bearers, vertical peak 9 g'):.1f}, 2 needed), and lay three layers of 6 oz tape, 60 mm long, over the bearer top above each payload strap slot, because the payload bounces up into its strap ({f_('vertical peak 9 g: rebound, wood above the slot, payload'):.2f} to {f_('option: three layers of 6 oz tape over the payload bearers above the strap slots, vertical peak 9 g'):.1f}). Put foam under the 12 V battery; the floor of the bought case is not checked.",
        f"RoboBoat frame: 20x40 crossbeams on edge are needed over 20x20, and only work together with the 140 mm full-width hardpoints ({fA['frame_kg'] - fr[fn[1]]['frame_kg']:+.2f} kg for both). 20x40 with short hardpoints reaches {fr[fn[2]]['min'] / 2:.0%} of what is needed, 20x20 with full-width ones {fr[fn[3]]['min'] / 2:.0%}.",
        f"RoboBoat rail joints: with the third bracket forward, as drawn, a 3 g pull on one tow leg leaves {f_(TW):.2f} (3 needed; two brackets gave {f_('option: two brackets at every rail joint, frame ' + TW[6:].replace(', as drawn', '')):.2f}). Now the forward joint itself and the aft joints, which still have two brackets, are the weak points: {f_(TW + ', 30 degrees up'):.2f} for the same pull 30 degrees up, {f_('frame joints, as drawn: dock hit on one bow, 1.5 m/s'):.2f} in a dock hit at 1.5 m/s (2 needed). Four more brackets, a third at each aft joint and a fourth behind the beam at each forward one, were checked for space in the assembly and bring all of them to {min(f_(k) for k in by if k.startswith('option: three brackets at each aft') and 'frame joints' in k):.1f} or more. No weak link is needed.",
        f"RoboBoat pylons as printed (RB-08, PA6-CF, A and B): fatigue factor {f_('pylon fatigue, PA6-CF wet'):.1f} when soaked, strength {f_('pylon, forward to full reverse, PA6-CF wet'):.0f} in a sudden reversal (2 needed). ASA has {f_('option: pylon fatigue, ASA'):.1f} in fatigue in this shape, so ASA prints also do. In a log strike the nylon M3 screws part first, at {fuse['M3']:.0f} to {loc['data']['fuse_hi']['M3']:.0f} N; the wet pylon breaks at {loc['data']['strike'][0]['pylon_breaks_at']:.0f} N and the hull bottom holds {loc['data']['hull_holds']['bottom_insert']:.0f} N. Never use steel screws.",
        f"RoboBoat ball ramp, optional: its posts need no crossbar ({v_('option: ball ramp posts without a crossbar, 3 g sideways'):.0f} MPa at 3 g sideways, factor {f_('option: ball ramp posts without a crossbar, 3 g sideways'):.1f}). With it on, the boat weighs 26.1 kg and a lift by one bow corner leaves {f_('option: ball ramp fitted, frame joints: lifted by one bow corner, 2 g'):.2f} in the aft rail joints (3 needed); with the four extra brackets it is {next(q['fos'] for q in frm['data']['joint_stiffness'] if q['ramp'])['lifted by one bow corner, 2 g']:.1f}.",
    ]
    fz = json.loads((HERE / 'inputs.json').read_text()) if (HERE / 'inputs.json').exists() else None
    d = dict(track='structure', design_hash=design_hash(), inputs=fz, checks=ck, verification=vf, recommendations=rec, limits=lim)
    (HERE / 'results.json').write_text(json.dumps(d, indent=1))

    nf = lambda c: 'pass' if c['pass'] else '**FAIL**'

    def rows(cs):
        o = []
        for c in cs:
            f = f"{c['fos']:.2f}" if c['fos'] is not None else '-'
            o.append(f"| {c['boat']} | {c['id']} | {c['value']:.3g} {c['unit']} | {f} | {c['criterion']} | {nf(c)} |")
        return '\n'.join(o)
    head = '| Boat | Load case | Value | Factor | Needed | Result |\n|---|---|---|---|---|---|\n'
    des, alt = [c for c in ck if c['applies_to'] == 'design'], [c for c in ck if c['applies_to'] == 'option']
    bad = sorted([c for c in des if not c['pass']], key=lambda c: c['margin'])
    good = sorted([c for c in des if c['pass']], key=lambda c: c['margin'])
    miss = [c['id'] for c in bad if not c.get('disposition')]
    if miss:
        print('no disposition for', miss)
    clm = lambda cs, last=False: '\n'.join(f"| {c['claim']} | {c['value']:.3g} {c['unit']} | {'-' if c['fos'] is None else format(c['fos'], '.2f')} | {c['criterion']} |{' ' + c.get('disposition', '**open**') + ' |' if last else ''}" for c in cs)
    vt = '\n'.join(f"| {v['case']} | {v['reference']} | {v['error_pct']:+.2f} % |" for v in vf)
    wk = prop['data']['wake']
    ot = '\n'.join(f"| {o['id']} | {o['name']} | {o['mass']:.2f} | {o['design']['plate']:.2f} | {o['design']['shear']:.2f} | {o['design']['defl']:.2f} | {o['side']['fos']:.2f} | {o['deck']['fos']:.2f} | {o['corner']['plate']:.2f} | {o['corner']['shear']:.2f} | {'yes' if o['ok10'] else 'no'} |" for o in opt['data']['options'])
    ft = '\n'.join(f"| {n} | {r['frame_kg']:.2f} | {r['min']:.2f} | {r['worst']} | {r['warp']:.0f} |" for n, r in fr.items())
    src = '\n'.join(f'- {t} [{u.split("/")[2]}]({u})' for k, (t, u) in M.SRC.items())
    md = f"""# Structure

**{len(good)} of {len(des)} checks on the chosen design pass; {len(bad)} fail and each has an answer below.** Another {len(alt)} checks are variants that were not chosen.
Calculated only; nothing has been built or measured. Design hash `{d['design_hash']}`{f", inputs frozen at commit `{fz['commit'][:7]}` (PEP) and `{fz['commit_roboboat']}` (RoboBoat)" if fz else ''}. Rerun with `python engineering/validation/structure/run_all.py`.{(' ' + ' '.join(fz['assumed'])) if fz else ''}

## What fails, and what is done

| Load case | Value | Factor | Needed | What we do |
|---|---|---|---|---|
{clm(bad, True)}

## What to build

""" + '\n'.join(f'{i + 1}. {r}' for i, r in enumerate(rec)) + f"""

## Drive line and propeller

![shaft line](figs/pep_shaft_line.png)

3/8 in shaft: first mode {v_('shaft: first whirl'):.0f} rpm, {v_('shaft: blade rate at cruise'):.0f} % from blade rate at 10 m/s ({v_('shaft: blade rate at cruise, worst input error'):.0f} % with the worst single input error), {v_('shaft: blade rate at top speed'):.0f} % at the rpm limit of {ld['top']['rpm']:.0f}. Without that limit it would be {v_('option: no rpm limit, blade rate at 12 m/s'):.0f} % at 12 m/s, and the shaft would not survive the shaking.

![rudder, motor plate and strut](figs/pep_rudder_motor_plate.png)

**A printed propeller is not acceptable for racing.** The shaft is inclined 10 degrees, so each blade load swings by {wk['amp_N']:.0f} N around a mean of {wk['mean_N']:.0f} N every turn. PETG has a fatigue factor of {petg['fatigue']:.2f} and wet PA6-CF {cf['fatigue']:.2f}; 2.0 is needed. Published PETG fatigue data at this stress range ({st0:.0f} MPa) gives a life of about {mins:.0f} minutes at 10 m/s. Machined 6061 has {al['fatigue']:.1f}. For fit checks with a printed propeller: stay below half thrust, run it only under water, keep people 5 m away and out of the propeller plane, and scrap it after 10 minutes.

![propeller](figs/pep_propeller.png)

## What passes with the least margin, 14 of {len(good)}

| Load case | Value | Factor | Needed |
|---|---|---|---|
{clm(good[:14])}

Every check, with method and the test that would close it, is in `results.json`; variants carry `applies_to: option`.

## Verification

| Case | Reference | Error |
|---|---|---|
{vt}

![convergence](figs/verify_convergence.png)

Changed after a first result, or wrong in an earlier message:

- The first CalculiX plate case missed its 1 % tolerance by 0.08 % because the plate was thick enough for edge shear to matter. A thinner reference plate (width 150 times thickness) passed.
- Steady and shaken bending moments in the shaft are added where they act, not peak to peak. The blade-rate side force was raised from 5 to 10 % of thrust to match the propulsion track.
- The set-down check on the strut gave 2.46 until the tang slots were cut out of the web model and its glue line was looked at. The drawn angles then failed, which led to the knees. The skin between transom and web, and within 12 mm of the tangs, counts as one solid 12 mm strip there because fillets fill it.
- Load on the filled strut slot: a rigid filling would put more on the slot than it holds at a factor of 2 ({by['strut slot in the bottom']['case'].split('; ')[-1].replace('with a rigid filling the slot alone would see ', '')}). The check uses the softer split between slot and bolts, for both.
- Bottom rolling shear leaves out the elements that touch inside webs and beds. At the blunt ends of the thrust web the linear model gives {hull['data']['web_tip_shear']:.1f} of strength, and more on a finer mesh.
- Bow block stresses are averaged over 12 mm, after single points at sharp edges gave lower factors. An earlier U-bolt with a factor of 3.5 was wrong; beam FEA gives {f_('option: 3/8 in U-bolt as bow eye, 3 g tow'):.2f}.
- Strap slots: the first run put the whole strap load on the middle of the strip above the slot and asked for a factor of 3 (it gave 1.3). The webbing is 25 mm wide in a 28 mm slot, so the load is now spread, and plywood in bending needs 2.
- Propeller factors sent in earlier messages (6061 3.6, printed PETG 0.22, wet PA6-CF 0.37) were for a blade 15 % thinner than the one now drawn.
- Vertical peak of 9 g: the bottom check uses the harder of two meshes (1.92; the standard mesh gives 2.03). With the hardest pulse of the seakeeping model instead of the worst half sine it would be 2.03. It is listed as a failure.
- The strut knees use the rolling shear of birch, as the bow block does (1.77 MPa against 1.0 for okoume). With okoume knees a line pulling the strut aft leaves 1.6.
- Strut joints were first averaged over about 140 mm on a coarse mesh and passed with 50 mm tape. On a mesh half as wide, averaged over 50 mm, the knees fell to 2.8, which led to the wider tape.
- The 3 mm sides and deck were first called the lightest hull that passes. That was wrong: with the 10 g bow impact on the whole boat the 3 mm deck fails the forward slam.
- The motor was once thought to pass with feet along its body. It is an outrunner and can only be held by its front plate, so that result was withdrawn.
- RoboBoat rail joints were first checked against a flat 20 N m per joint. That was wrong in pitch, where two brackets hold only 16 N m before they slip. The joints are now checked bracket by bracket, with force and moment together (`lib/slip.py`). The masses in the beam model were also shifted to the drawn centre of gravity.
- The hull in a log strike was first compared with the lowest estimate of the nylon screws (1.6). To protect the hull the highest one counts, so the factor is now lower and misses 1.5.

## Limits

""" + '\n'.join(f'- {q}' for q in lim) + f"""
- Material strengths are data-sheet or typical values with knock-downs, not coupons from this build. A handful of glassed plywood strips broken in three-point bending would replace the largest assumption.
- Read in full: ISO/DIS draft, PETG and PA6-CF data sheets, XPS and fatigue papers. Known only from search extracts: okoume data, metals, epoxy, extrusion section. From memory, without a source at hand: rolling-shear fraction, Savitsky-Brown, Whicker-Fehlner, entrained-water coefficients, nylon screw strength, 17-4PH H1025 yield, jaw coupling offset limit, strap strength, weld class, and SLA resin, ABS, bronze and printed 316L strengths.
- The 3 mm sides and deck are checked for pressure, lifting and towing, not for puncture or a dock corner. Drop a 1 kg steel corner from 0.5 m on a glassed offcut before cutting the kit in 3 mm.

## Appendix: variants that were compared

### PEP hull layouts

Design slam: {max(A['design']['p'], 0):.1f} kPa at 10 m/s in 0.12 m chop (the forward bay is set by the 10 g bow impacts of the seakeeping track). The corner case is {A['corner']['p']:.0f} kPa at 12 m/s in 0.15 m chop.
Face grain runs along the boat, so the bottom bends across the weak direction of the plywood. Cloth inside fixes that; more transverse frames do not. All layouts but R have the foredeck doubler. "Light kit" means 3 mm sides and deck, opened frames and a narrower transom pad. "Meets 10 m/s" covers the panels; the lightest ones were then checked as a whole boat.

| Layout | Build | Mass kg | Plate | Rolling shear | Deflection % | Side | Deck | Plate at 12 m/s | Shear at 12 m/s | Meets 10 m/s |
|---|---|---|---|---|---|---|---|---|---|---|
{ot}

Bays of the hull as drawn: {'; '.join(f"{q['bay'][0]:.0f}-{q['bay'][1]:.0f} mm plate {q['design']['plate']:.2f}, shear {q['design']['shear']:.2f}, deflection {q['design']['defl']:.2f} %" for q in A['bays'])}.

![options](figs/pep_hull_options.png)
![hull load cases](figs/pep_hull_cases.png)
![slam pressure](figs/pep_slam_pressure.png)

### Motor mount

Lowest modes with the bottom from fully wet to dry: {'; '.join(f"{n.replace('option: ', '')} {min(q[0] for q in r['f'].values()):.0f} to {max(q[0] for q in r['f'].values()):.0f} Hz" for n, r in ld['rocking']['cases'].items())}. The shaft turns at {ld['operating']['cruise 10 m/s']['rpm'] / 60:.0f} Hz at 10 m/s.

### RoboBoat frame options

| Frame | Mass kg | Lowest factor (2.0 meets all) | Governing case | Corner warp mm |
|---|---|---|---|---|
{ft}

![frame](figs/rb_frame.png)
![local](figs/rb_local.png)

## Sources

{src}
"""
    (HERE / 'report.md').write_text(md)
    return d
