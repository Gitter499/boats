"""Shaft line section of the report: parts from bom/sources/shaftline.yaml, results from out/gear.json, and the Budget Warrior cost with these parts."""
from common import *

# old line in bom/select.yaml -> what the shaft line uses instead
REPLACES = {'b2_prop_blank_6061': 'sl_prop_blank_round', 'b2_coupling_l075': 'sl_coupling_d30', 'b2_bearing_7200': 'sl_bearing_sr6, sl_collar_38, sl_bearing_block', 'b2_seal_10x20x7': 'sl_seal_95x20x7',
            'b2_sterntube': 'sl_hull_tube, sl_bush_rfi0608', 'b2_strut_stock': 'sl_strut_flat, sl_strut_barrel', 'rudder_plate': 'sl_rudder_bar', 'b2_rudder_stock_174': 'sl_rudder_stock'}
QTY = dict(b2_shaft_174ph_38=1, sl_prop_blank_round=1, sl_coupling_d30=1, sl_bearing_sr6=2, sl_collar_38=2, sl_bearing_block=1, sl_seal_95x20x7=1, sl_bush_rfi0608=1, sl_hull_tube=1,
           sl_strut_barrel=1, sl_strut_flat=1, sl_shear_pin=1, sl_rudder_bar=1, sl_rudder_stock=1, sl_bracket_bar=1)
USE = dict(sl_plate_14='plates, unless b2_cooling is meant to cover them', sl_shaft_174ph_38_speedy='second source for the shaft', sl_shaft_ground='only if the bar fails inspection')
CHEAP = {'sl_bearing_sr6': 'sl_bearing_r6_chrome', 'sl_seal_95x20x7': 'sl_seal_skf3621', 'b2_contactor_rincon': 'b2_contactor_altran'}      # acceptable, cheaper, not the adopted parts
BEST = '3/8 in shaft, one bush at the aft end of the barrel'


def structure():
    """The structure track's checks on the same shaft line, by id."""
    p = HERE.parent / 'structure/parts/21_pep_line.json'
    return {c['id']: c for c in json.loads(p.read_text())['checks']} if p.exists() else {}


def craft_cost():
    """Budget Warrior value of the PEP craft (no autonomy parts): the current selection, and the cheapest acceptable one."""
    parts = {q['id']: q for p in sorted((ROOT / 'bom/sources').glob('*.yaml')) for q in yaml.safe_load(p.read_text())}
    sel = yaml.safe_load((ROOT / 'bom/select.yaml').read_text()); pr = lambda i: parts[i]['price_usd']
    rows = [(s, r) for s in ('roboboat', 'pep', 'shared', 'spares', 'safety', 'test') for r in sel.get(s) or [] if r.get('craft', s == 'pep') and not r.get('autonomy_only')]
    cost = lambda r: r['qty'] * pr(r['id']) * r.get('craft_share', 1); now = sum(cost(r) for _, r in rows); have = {r['id'] for s, r in rows if s == 'pep'}
    old = [i for i in REPLACES if i in have]
    best = now - sum(cost(r) for s, r in rows if s == 'pep' and r['id'] in old) + sum(q * pr(i) for i, q in QTY.items() if i not in have)
    save_ = {k: QTY.get(k, 1) * (pr(k) - pr(v)) for k, v in CHEAP.items()}
    return dict(now=now, best=best, old=old, parts=parts, save=save_)


def section(G, SET):
    SL = SET['gear_choice']['shaftline']; c = craft_cost(); parts = c['parts']; V, T = G['variants'], G['torsion']; ph = lambda x: f'{100 * x:.0f} %'; b = V[BEST]; s10, s12 = G['speeds']; tn = {t['v']: t for t in G['turns']}; X = G['structure_inputs']; Q = structure(); q12, qt, qc, qk = (Q.get(k) for k in ('new shaft line: shaken on the mode, 12 m/s', 'new shaft line: shaken on the mode, turns', 'D30 coupling: torsion at cruise', 'D30 coupling: torsion in turns'))
    st, sh = PEP['components']['strut'], PEP['components']['shaft']; fwd = PEP['propulsion']['prop']['hub_l_mm'] * .38; barrel = st['from_prop_mm'] - st['barrel_len_mm'] / 2; FP = G['shaft_len'] + 25; tq = T[SL['coupling']['name']]; cap = SET['gear_choice']['rpm_cap']
    L = ['', '## Shaft line', '', 'This is the adopted design: 3/8 in 17-4PH shaft, one bush at the aft end of the strut barrel, 92A jaw coupling, two sealed R6 bearings, 5/8 in hull tube, 3 mm brass pin.', '',
         '### Allowed speed', '', f"- **10 m/s is cleared** with up to 0.1 mm run-out at the propeller. The nearest bending mode is {ph(min(s10['bend']))} away from shaft or blade rate, the propeller moves {s10['move_mm']:.2f} mm and the shaft sees {s10['stress']:.0f} MPa ({2 * s10['stress']:.0f} MPa with a notch factor of 2, against {SET['gear_choice']['shaft_fatigue_mpa']} allowed).",
         f"- **The limit is {cap:,} rpm, about {G['v_cap']:.1f} m/s.** Set it in the controller.",
         f"- **12 m/s is not cleared.** At {s12['rpm']:,.0f} rpm blade rate comes within {ph(min(s12['bend']))} of the second bending mode, against a goal of 20 %."
         + (f" The structure study, which adds the steady loads, finds a fatigue factor of {q12['fos']} there against 2." if q12 else '') + f" The shaft would still be below its first critical speed, which is {s12['first_critical']:.1f} times the shaft speed at 12 m/s.",
         f"- **Turns** sit near the first bending mode: {ph(b['turn'])} away at 6 m/s. Held exactly there, the shaft sees {b['stress']:.0f} MPa and the propeller moves {b['move_mm']:.2f} mm. Accepted, subject to the spin test." + (f" With the steady loads the structure study finds a fatigue factor of {qt['fos']} against 2." if qt else ''), '',
         f"These figures assume a blade-rate side force of {ph(SET['gear_choice']['side_force_share'])} of thrust and {ph(SET['gear_choice']['damping'])} damping. Neither is measured.", '']
    fl, block, tl = fwd - PEP['propulsion']['prop']['hub_l_mm'], SL['block_s'], SL['tube_len']; end = FP + 5 - 35 + 11
    L += ['### Dimensions for the drawings', '', 'Distances are along the shaft from the blade disc centre, forward positive. Sheet numbers are in `pep/drawings`.', '', '| Item | Dimension |', '|---|---|',
          f"| Shaft (M-05) | 9.525 mm (3/8 in) 17-4PH, {end + 34:.0f} mm long, from -34 to {end:.0f} mm if each coupling hub takes 11 mm; measure the coupling first |",
          '| Shaft lands at bushes, bearings and seal | 9.50 to 9.52 mm, 0.4 to 0.8 um Ra |', '| Shaft straightness | bow at most 0.65 mm over 36 in; run-out at the propeller at most 0.1 mm |',
          '| Shaft aft end | 3/8-24 UNF right-hand, 16 mm long; 2.2 mm cross hole 5 mm from the end |', '| Tail cone (M-06) | 6061, 24 mm outside, 28 mm long, 3/8-24 thread 16 mm deep, 2.2 mm cross hole; hand tight, then a new 2 mm stainless split pin |',
          f"| Propeller hub (M-06) | 24 mm outside, {PEP['propulsion']['prop']['hub_l_mm']} mm long, from {fl:.1f} to {fwd:.1f} mm; bore 9.525 H7 |",
          '| Pin slot in the forward hub face | closed at both ends, 3.1 mm wide, 20 mm long, 4.0 mm deep, centred, midway between two blade roots |', f"| Shaft cross hole for the pin | 3.1 mm, axis at {fwd - 2.5:.1f} mm, edges stoned |", '| Shear pin | C360 brass, 3.00 x 19 mm |',
          f"| Loose sleeve between hub and strut bush | acetal, 9.6 mm bore, 14 mm outside, 5.0 mm long; about {barrel - 1.6 - fwd - 5:.0f} mm end play |",
          f"| Strut barrel (M-02) | 25.4 mm outside, {st['barrel_len_mm']} mm long, from {barrel:.0f} to {barrel + st['barrel_len_mm']:.0f} mm; bore 12.70 H7 |",
          f"| Strut bush | **one** igus RFI-0608-12 (9.525 x 12.70 x 19.05 mm), at the aft end, flange aft, two 1.5 mm grooves along the bore; centre at {b['overhang']:.1f} mm. Rest of the barrel stays empty |",
          f"| Hull tube (M-03) | 304, 15.875 x 1.65 mm, {tl} mm long, from {sh['tube_start_mm']} to {sh['tube_start_mm'] + tl} mm; ends reamed 12.70 mm, 25 mm deep |", f"| Hull tube bushes | **two** RFI-0608-12, one flush in each end, centres at {sh['tube_start_mm'] + 9.5:.0f} and {sh['tube_start_mm'] + tl - 9.5:.0f} mm; cut the flange off the forward one |",
          '| Seal housing (M-03) | 26 mm outside, 22 mm long, 10 mm over the tube; seal TC 9.5 x 20 x 7 mm in a 20.00 H8 bore 7.5 mm deep, lip aft |',
          f"| Thrust block (M-03) | 6061, 44 x 36 x 22 mm, aft face at {block} mm; both bearings side by side in one 22.225 H7 bore, 14.3 mm deep from aft; 20 mm step bore; 2 mm cover; four M5 through cover, block and web |", '| Collars | 3/8 in set-screw, one against each inner ring, on 0.5 mm flats; 0.1 to 0.2 mm end play |',
          '| Coupling | 30 mm outside, 35 mm long, 12.00 and 9.525 mm bores, 92A spider, 1 mm axial gap |', '| Rudder blade (M-08) | from 3/4 in bar, 60 x 170 mm; 12 mm stock |', '',
          '**Three things in the drawings issued on 23 December do not match this design:**', '',
          f"1. M-01 and M-02 show two bushes in the strut barrel. That puts a bending mode at {V['3/8 in shaft, a bush at each end of the barrel']['f1'][1]:.0f} Hz, and blade rate at 10 m/s is {3 * s10['rpm'] / 60:.0f} Hz. Leave the forward one out.",
          f"2. M-01 and M-03 show one bush in the hull tube. That still clears 10 m/s by {ph(V['same, but only the aft bush in the hull tube']['design'])}, but up to the rpm limit the gap falls to {ph(V['same, but only the aft bush in the hull tube']['capped'])}. Fit the second one.",
          '3. The 5 mm sleeve is missing. When the pin breaks, thrust pushes the propeller forward, and the blade roots are only 2.6 mm from the barrel.', '']
    L += ['### Coupling: which stiffness is right', '', f"The structure study is right that the first coupling, taken as 600 N m/rad, is too stiff: it puts the torsional mode on blade rate in the turns. It then tested one softer value, 90, which works, and wrote \"90 or softer\". That limit is too strict at the top and has no lower end. Softer than {G['k_window'][0]} N m/rad puts the mode on shaft rate at 10 m/s. Values up to {G['k_window'][1]} still clear cruise and a 6 m/s turn. **Use {G['k_window'][0]} to {G['k_window'][1]} N m/rad.**", '',
          f"The two models agree. With the structure study's own inputs this chain gives {X['jaw600_10mm']:.0f} and {X['soft90_10mm']:.0f} Hz where that study has 114 and 85." + (f" Its later run of this exact set clears cruise by {qc['value']:.0f} % and turns by {qk['value']:.0f} %." if qc and qk else '') + f" What still differs is the turning speed: the bought coupling clears blade rate by {ph(tn[6.0]['gap'])} at 6 m/s but only {ph(tn[5.0]['gap'])} at 5 m/s. A full 20 % there needs at most {G['k_window5'][1]} N m/rad. This is accepted: even on the resonance the torque peaks at about {G['peak_nm']:.1f} Nm, below the coupling's {SL['coupling']['rated_nm']} Nm rating and the pin's {G['pin_nm'][0]:.1f} Nm.", '',
          '| Coupling | N m/rad at 10 m/s and in turns | Mode | Gap at 10 m/s | Gap at 6 m/s |', '|---|---:|---:|---:|---:|']
    L += [f"| {k} | {v['k'][0]:.0f}, {v['k'][1]:.0f} | {v['f'][1]:.0f} Hz | {ph(v['cruise'])} | {ph(v['turn'])} |" for k, v in T.items()]
    L += ['', 'The D30-L35 stiffness is taken from the KTR ROTEX 14 table for a 92A spider of the same 30 mm size, not from its seller. VXB does not state the spider hardness, so check it with a durometer. An 80A spider is rated only 4 Nm, and a 98A spider is too stiff.', '',
          '### Parts and prices', '', '| Part | Quantity | Unit price | Price seen | Link |', '|---|---|---:|---|---|']
    L += [f"| {parts[i]['name']} | {u} | ${parts[i]['price_usd']:.2f} | {parts[i]['price_source']} | [{parts[i]['vendor']}]({parts[i]['url']}) |" for i, u in [*QTY.items(), *USE.items()]]
    L += ['', '| Line it replaces in `bom/select.yaml` | New lines | State |', '|---|---|---|'] + [f"| {k} | {v} | {'still selected' if k in c['old'] else 'done'} |" for k, v in REPLACES.items()]
    sv = c['save']; stock = c['best'] - sv['sl_bearing_sr6'] - sv['sl_seal_95x20x7']; low = stock - sv['b2_contactor_rincon']
    L += ['', '| Budget Warrior craft value (limit $1,500, shipping not counted) | |', '|---|---:|', f"| Current `bom/select.yaml` | ${c['now']:,.0f} |", f"| Adopted set: plus the rudder stock at its real length and price, and the bracket bar that no line covers | ${c['best']:,.0f} |",
          f"| Chrome R6 bearings (-${sv['sl_bearing_sr6']:.2f}) and SKF 3621 seal (-${sv['sl_seal_95x20x7']:.2f}); seal carrier bore becomes 14.29 mm | ${stock:,.0f} |", f"| Also the Altran AREVS150-B contactor (-${sv['b2_contactor_rincon']:.2f}), out of stock until about 28 December | ${low:,.0f} |", '',
          f"{'**Parts in stock today do not meet the cap.** ' if stock > 1500 else ''}The cheapest acceptable selection is the last row, {'with' if low <= 1500 else 'and it is still over by'} ${abs(1500 - low):,.0f}{' to spare' if low <= 1500 else ''}. Any further saving has to come from outside the shaft line, or from a rudder bracket bolted up from 3/8 x 3 in bar (13 in, $15.89) instead of milled from the 2 x 4 in bar; that would need a new drawing and strength check."]
    L += ['', '### Notes', '', '**Shaft bar.** The $19.29 bar is not ground. The vendor page could not be opened, and the search result gives no condition, tolerance or run-out. Usual cold-finished limits are +/-0.0015 in on diameter and 1/16 in bow in 5 ft, so a 36 in bar can be bowed more than this design allows: check it on a flat plate and straighten or exchange it. '
          'A bar at the top of its tolerance does not enter the bearings, hence the polished lands. Bar in condition A must be aged first (H1025: 552 C for 4 h, air cool); Speedy Metals says not to use it unaged. Check for 35 HRC or more. No ground 10 mm rod under $40 was found.', '',
          '**Strut.** Leave it at 42 mm. At 36 mm the barrel would start 14 mm from the blade disc, but the blade roots reach 17 mm forward and would hit it. A second bush in the barrel clamps the span and puts a mode on blade rate.', '',
          f"**Bushes.** The surface speed is 2.0 m/s and the maker's dry limit is {SL['bush_dry_ms']} m/s, so they depend on water for cooling.", '',
          '| Shaft and bush | Overhang | First two modes | Gap at 10 m/s | Gap from 80 to 115 % of design rpm | Same up to the rpm limit | Gap at 6 m/s |', '|---|---:|---:|---:|---:|---:|---:|']
    L += [f"| {k} | {v['overhang']:.0f} mm | {v['f1'][1]:.0f}, {v['f2'][1]:.0f} Hz | {ph(v['design'])} | {ph(v['band'])} | {ph(v['capped'])} | {ph(v['turn'])} |" for k, v in V.items()]
    L += ['', f"**Thrust path.** Shaft, aft collar, inner ring, balls, outer ring, step in the block, plywood thrust web, hull. One bearing carries {SL['thrust_n']} N for {G['bearing_h']:,.0f} h; that load is {ph(SL['thrust_n'] / SL['bearing']['c0_n'])} of its static rating. The coupling carries no thrust.", '',
          f"**Shear pin.** It breaks at {G['pin_nm'][0]:.1f} to {G['pin_nm'][1]:.1f} Nm, twice the 6.9 Nm running limit. The top of that range is above the coupling's {SL['coupling']['max_nm']} Nm peak rating, so break three pins on the bench first; if they hold more than 15 Nm, turn them down to 2.9 mm. The hub thrust also bears on it. After it breaks, the hub spins on the shaft between the sleeve and the tail cone.", '']
    return L
