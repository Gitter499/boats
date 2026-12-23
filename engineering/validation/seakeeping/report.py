"""Writes report.md from the numbers of the run, so the text cannot drift from the design."""
import numpy as np
from common import HERE, design
import pep_crew as PC
import pep_limits as PL
import pep_offset as PO
import pep_study
import pep_tabs as PT
import pep_yaw as PY
import robo_study


CFD_FINE = (60., 47., 73.)                                            # hull roll stiffness on the fine grid and its band [N m/rad], ../cfd/ROLL.md


def table(R):
    o = ['| Check | Boat | Result | Criterion | Margin | |', '|---|---|---|---|---|---|']
    for c in R.d['checks']:
        o.append(f"| {c['id']} {c['claim']} | {c['boat']} | {c['value']:.3g} {c['unit'].strip('-')} | {c['criterion']} | {c['margin']:+.3g} | {'pass' if c['pass'] else '**FAIL**'} |")
    return '\n'.join(o)


def bench(R):
    """One row per group of benchmark cases."""
    g = {}
    for r in R.d['verification']:
        n = r['case'].split(',')[0]
        n = 'planing hull heeled 10 to 30 deg, lift' if n.startswith('planing hull heeled') else 'same, Lewandowski (1998) formula' if n == 'same' else n
        g.setdefault((n, r['reference']), []).append(r)
    o = ['| Benchmark | Reference | Cases | Within tolerance | Mean error | Worst error |', '|---|---|---|---|---|---|']
    for (c, ref), q in g.items():
        e = [r['error_pct'] for r in q]
        o.append(f"| {c} | {ref} | {len(q)} | {sum(r['pass'] for r in q)} (±{q[0]['tolerance_pct']} %) | {np.mean(e):+.0f} % | {max(e, key=abs):+.0f} % |")
    return '\n'.join(o)


def rudder_limits(p, lim=45.0):
    """Largest rudder angle whose peak roll stays under lim with 5 kg on the inside of the turn, and the radius it gives."""
    out = {}
    for rate in ('step', '60 deg/s'):
        for u in sorted({k[2] for k in p['rudder']}):
            ok = [r for r in sorted({k[3] for k in p['rudder']}) if max(p['rudder'][rate, s, u, r][0] for s in (1, -1)) <= lim]
            good = []
            for r in sorted({k[3] for k in p['rudder']}):               # stop at the first angle that fails
                if r not in ok: break
                good.append(r)
            r = good[-1] if good else 0
            out[rate, u] = (r, max(p['rudder'][rate, s, u, r][1] for s in (1, -1)) if r else np.inf)
    return out


deg_ = lambda x: 'capsize' if x >= 80 else f'{x:.0f}°'


def yaw_text(o):
    D_ = design('pep')
    c, r = o['compare'], o['runs']
    pr = c['prism']['6 deg, upright']
    b3 = c['W'] * c['own']['K'] / c['W'] / PY.SIN3
    kb = o['variants'][PY.WORST]['kb']
    f = lambda v: ' | '.join(f"{v[k]:.1f}" for k in ('K', 'Y', 'N', 'lift'))
    st = lambda v, u, kg, d=True, m='adopted': deg_(r[v, 'step', (u, kg, d, m)])
    U = PY.SPEEDS
    step = lambda nm, v, kg, d=True: f"| {nm} | {kg} kg | " + ' | '.join(st(v, u, kg, d) if (v, 'step', (u, kg, d, 'adopted')) in r else '' for u in (5., 6., 7., 8., 10., 11.)) + ' |'
    ch = lambda v, w, m='adopted', kgs=(0, 2), us=(10.,): PY.chops(o, v, w, us, kgs, m)
    show = lambda q: f"{PL.caps(q)} of {len(q)} capsize" if PL.caps(q) else f"{PL.worst(q):.0f}° ({np.mean([x['roll_max'] for x in q]):.0f}°)"
    g = lambda q: max(x['acg_max'] for x in q)
    tn = lambda v, R_, kg, sea: deg_(max(x[0] for x in r[v, 'turn', (R_, kg, sea, True)])) if (v, 'turn', (R_, kg, sea, True)) in r else ''
    ls = lambda v, re: r[v, 'lost', (re,)]
    B, W_ = PY.BEST, PY.WORST
    return f"""**Roll moment from drift: flow simulation against this model.** Same pose for all (bare hull, 10 m/s, trim 2.96°, no heel, 3° of yaw, loads about the CG in body axes; the reference points differ by less than 1 mm, worth {c['shift']:.2f} N·m):

| | Roll moment [N·m] | Side force [N] | Yaw moment [N·m] | Lift [N] | Roll moment / (lift x beam x drift) |
|---|---|---|---|---|---|
| Strip model | {f(c['strip'])} | {c['coef']['strip']:.2f} |
| Strip model + {PL.DRIFT:.2f}, used before | {c['strip']['K'] + c['add']:.1f} | | | | {c['coef']['strip'] + PL.DRIFT:.2f} |
| CFD (`../cfd/cases/roll_v10_h0_y3`, one grid) | {f(c['cfd'])} | {c['coef']['cfd']:.2f} |
| NACA TN 4187 prisms, no heel, 6° of trim, {pr['n']} runs | | | | | {pr['test']:.2f} ± {pr['err']:.2f} |

The difference is real, not a matter of the reference point. Tank and CFD agree for the upright hull; the {PL.DRIFT:.2f} used before was too small there, because it pooled upright and heeled runs. At 10 to 15° of heel the tank shows only {c['prism']['6 deg, heeled 10-15']['missing']:.2f} ± {c['prism']['6 deg, heeled 10-15']['err']:.2f} beyond the strips. The strips now get {c['drift']:.2f} x weight x beam x drift ({kb:.0f} N·m per rad) on top. **Best estimate:** this falls linearly to the tank value at 14° of heel. **Bracket:** it stays the same at every heel angle, which is worse than the tank shows. Both at the lowest roll stiffness.

**Rudder limit.** The earlier autopilot limit (30° x 6.5 / speed) does not hold in the bracket: with 2 kg off centre and the damper on, full rudder from 6 m/s gives {st(B, 6., 2, True, 'earlier')} at the best estimate and {st(W_, 6., 2, True, 'earlier')} in the bracket; without the damper {st(B, 6., 2, False, 'earlier')} and {st(W_, 6., 2, False, 'earlier')}. **New limit, also in MANUAL: 20° up to 7 m/s, then 140 / speed** (17.5° at 8, 14° at 10 m/s). Rudder that steers out of a roll may go to 30° x 6.5 / speed, blended in by 15° of roll, while the damper works. Peak roll after full rudder from straight running, held for 12 s, weight on the inside of the turn:

| Case | Off centre | 5 m/s | 6 | 7 | 8 | 10 | 11 |
|---|---|---|---|---|---|---|---|
""" + '\n'.join([step('best estimate', B, 2), step('best estimate', B, 5), step('bracket', W_, 2), step('bracket', W_, 5), step('bracket, design-basis stiffness', 'basis, constant', 2), step('bracket, moment another 29 % up (CFD grid uncertainty)', PY.EDGE, 2),
                     step('best estimate, **no damper**', B, 2, False), step('bracket, **no damper**', W_, 2, False)]) + f"""

![Full rudder](figs/pep_yaw.png)

A limit of the plain form k / speed would have to be k = 104, set by 5 m/s: up to 7 m/s the boat bears a fixed angle, not a falling one.

**Chop with the new limit**, 10 m/s, 0.10 m, 0 and 2 kg off centre, highest (mean) peak roll and highest acceleration at the CG:

| Rudder limit for the damper | Drift moment | Beam | Bow quarter |
|---|---|---|---|
""" + '\n'.join(f"| {n} | {t} | {show(ch(v, 'beam', m))}, {g(ch(v, 'beam', m)):.1f} g | {show(ch(v, 'bow quarter', m))}, {g(ch(v, 'bow quarter', m)):.1f} g |" for m, n in (('adopted', 'new'), ('same limit both ways', 'new, but 14° out of the roll as well')) for v, t in ((B, 'best estimate'), (W_, 'bracket'))) + f"""

**Race turn** at 6 m/s with the turn rate held by the autopilot; the course uses {D_['race']['turn_radius']:g} m. Peak roll in calm water / in 0.10 m chop from four sides:

| Drift moment | Off centre, inside | 17 m radius | 20 m radius |
|---|---|---|---|
""" + '\n'.join(f"| {t} | {kg} kg | {tn(v, 17., kg, False)} / {tn(v, 17., kg, True) or 'not run'} | {tn(v, 20., kg, False)} / {tn(v, 20., kg, True) or 'not run'} |" for v, t in ((B, 'best estimate'), (W_, 'bracket')) for kg in (0, 2, 5)) + f"""

**Damper lost** at 10 m/s in 0.10 m beam chop, 12 runs each: with the set point at 6 m/s after 1.5 s the highest peak is {deg_(max(x['peak'] for x in ls(B, 1.5)))} at the best estimate and {deg_(max(x['peak'] for x in ls(W_, 1.5)))} in the bracket; without a reaction {deg_(max(x['peak'] for x in ls(B, None)))} and {deg_(max(x['peak'] for x in ls(W_, None)))}. Pilot's rule without the damper: 6 m/s or less. Full rudder then peaks at {deg_(PY.peak(o, B, (3., 4., 5., 6.), 2, False))} (bracket {deg_(PY.peak(o, W_, (3., 4., 5., 6.), 2, False))}) with 2 kg off centre."""


def tabs_text(o):
    r, L_ = o['runs'], o['loads']
    w = lambda q: max(v[3] for v in q['calm'])
    def row(st, a):
        q = [r[st, a, x] for x in (PT.AFT if a == 3 else PT.LCGS)]
        m, e = r[st, a, .721], r.get((st, a, 'no payload'))
        dive = lambda k: f"**{k['dives']} of {k['n']} dive**" if k['dives'] else f"{k['pitch_min']:.1f}°, {-100 * k['deck']:.0f} cm"
        light = f"{e['calm'][2][1]:.1f}° | {dive(e['chop']['astern', 8.])} | {dive(e['chop']['astern', 10.])}" if e else 'not run | |'
        return (f"| {a:g}° | {st} | {L_[st, a]['lift']:.0f} N, {L_[st, a]['mom']:.0f} N·m | " + ' / '.join(f'{w(z):+.2f}' for z in q) + f" | {' / '.join(f'{m['calm'][i][1]:.1f}°' for i in (0, 2, 4))} | {m['calm'][2][2]:.0f} | {dive(m['chop']['astern', 10.])} | {light} |")
    return '\n'.join(row(st, a) for a in (1., 2., 3.) for st in ('formula', 'CFD, bend only', 'CFD, whole tab'))


def tabs_answer(o):
    r = o['runs']
    w = lambda st, a: max(v[3] for x in PT.LCGS for v in r[st, a, x]['calm'])
    dr = lambda st, a: r[st, a, .721]['calm'][2][2]
    S_ = ('formula', 'CFD, bend only', 'CFD, whole tab')
    dives = sum(k['dives'] for st in S_ for x in PT.LCGS for k in r[st, 2., x]['chop'].values())
    e = lambda a, u: r['CFD, whole tab', a, 'no payload']['chop']['astern', u]
    a_ = lambda d, h, u: o['astern']['CFD, whole tab', d, h, u]
    depth = lambda k: f"{abs(100 * k['deck']):.0f} cm {'under' if k['deck'] > 0 else 'above'} water"
    return (f"**{'2° stays' if dives == 0 and max(w(s_, 2.) for s_ in S_) <= PT.GROWTH else '2° does not hold'}, for the loaded boat.** At 2° every strength damps porpoising (slowest {max(w(s_, 2.) for s_ in S_):+.2f} per second against -0.20) and {'no run' if not dives else f'{dives} runs'} in chop from ahead or astern ends in a nose-dive. "
            f"At 1° the formula strength leaves {w('formula', 1.):+.2f} per second at the aft end of the window, so 1° is only safe if the CFD strength is right; it would then save {dr('CFD, whole tab', 2.) - dr('CFD, whole tab', 1.):.0f} N at 10 m/s. If the CFD is right, 2° costs {dr('CFD, whole tab', 2.) - dr('formula', 2.):.0f} N more drag than planned. "
            f"**Without the payload 2° is wrong:** with the whole CFD strength the boat runs at {r['CFD, whole tab', 2., 'no payload']['calm'][2][1]:.1f}° of trim at 10 m/s, and in 0.10 m chop from behind {e(2., 10.)['dives']} of {e(2., 10.)['n']} runs dive at 10 m/s, {e(2., 8.)['dives']} at 8 and {e(2., 6.)['dives']} at 6 m/s. At 0° (plate only) it is {e(0., 10.)['dives']} at 10 m/s. The nose-dives are strip-model results in heave and pitch only: a warning, not a measured limit. "
            f"**3° only after a trim log.** No run dives in 0.10 m chop from behind at 8 and 10 m/s, but in 0.15 m chop {a_(3., .15, 10.)['dives']} of {a_(3., .15, 10.)['n']} dive at 10 m/s and {a_(3., .15, 8.)['dives']} at 8 m/s (loaded, whole CFD strength). At 2° it is {a_(2., .15, 10.)['dives']} of {a_(2., .15, 10.)['n']}, with the deck edge {depth(a_(2., .15, 10.))} at 10 m/s and {depth(a_(2., .15, 8.))} at 8 m/s, so the crew table is lower there. If the boat bounces, slow down first; if the CG is too far aft, move weight forward: 3 mm of payload move the CG by 1 mm. "
            "A speed run with a trim log at 1° and 2° shows which strength is right: at 10 m/s the loaded boat should trim " + f"{r['formula', 2., .721]['calm'][2][1]:.1f}° (formula) or {r['CFD, whole tab', 2., .721]['calm'][2][1]:.1f}° (CFD) at 2°.")


def write(R, d):
    p, r, v = d['pep'], d['robo'], d['verify']
    D, B = design('pep'), design('roboboat')
    c = p['calm']
    g = lambda k: c[k][c[k][:, 0] >= 8][:, 3].max()
    at = lambda k, u, j: float(np.interp(u, c[k][:, 0], c[k][:, j]))
    M = lambda L, k: max(x[k] for x in L)
    m = lambda L, k: float(np.mean([x[k] for x in L]))
    ch, ce = p['chop']['full', .10, 10.], p['chop']['empty', .10, 10.]
    rl = rudder_limits(p)
    vt, rd = p['pick']
    bt, bv, bi = (p['race'][k, vt, rd] for k in ('wet', 'ventilated', '5 kg inside'))
    near = [k[1] for k, x in p['race'].items() if k[0] == 'wet' and k[2] == rd and x['time'] < bt['time'] + .25]
    big = max(r_ for _, _, r_ in p['race'])
    L = d['limits']
    ks = L['stiffness']
    pr = v['prism']
    est = pr['strip'][0] * ks['strip_hull'] - ks['appendages']
    es = pr['strip'][1] * ks['strip_hull']
    T = pr['rolled'][np.argsort(pr['rolled'][:, 0])[1:]]
    noout = (T[:, 0] * T[:, 1] / T[:, 3] ** 2).sum() / (T[:, 1] ** 2 / T[:, 3] ** 2).sum()
    O = d['offset']
    CR, YW, TB = d['crew'], d['yaw'], d['tabs']
    NEW, HARD = PY.rows(YW, PY.BEST, CR, TB), PY.rows(YW, PY.WORST, CR, TB)
    TX = sorted({k[0] for k in CR['tabs']})
    def crew(k, hs, n):
        u, ro, g_, why = PC.cell(NEW, k, hs, n)
        return f'stay in ({why})' if np.isnan(u) else f'**{u:.0f}** ({ro:.0f}°, {g_:.1f} g)' + (f', then {why}' if why else '')
    drop = [f'{100 * hs:.0f} cm {n} {a:.0f} to {b:.0f} m/s' if b == b else f'{100 * hs:.0f} cm {n}: stay in' for hs, _ in PC.SEA for n in PC.HEAD for a, b in [(PC.cell(NEW, 1, hs, n)[0], PC.cell(HARD, 1, hs, n)[0])] if a == a and not b >= a]
    gq = max(x['acg_max'] for x in PY.chops(YW, PY.BEST, 'bow quarter', (10.,)))
    lost_ = {(v, re): YW['runs'][v, 'lost', (re,)] for v in (PY.BEST, PY.WORST) for re in (1.5, None)}
    cq = O['cfd']
    dock = max(PO.row(q, s, 1)[1] for q in O['rows'].values() for s in ('low', 'best'))
    ov = lambda q: f"{PL.caps(q)} of {len(q)} capsize" if PL.caps(q) else f"none capsizes, highest peak {PL.worst(q):.0f}°"
    vw = PL.verdict(L)
    good = vw <= PL.ROLL
    B8 = {(s, k): L['beam'][s, k, .10] for s in ('low', 'best', 'high') for k in (0, 1)}
    fix = {k: q for k, q in L['options'].items() if k != 'as drawn'}
    okl = {k: q for k, q in fix.items() if max(PL.worst(q['low']), PL.worst(q['best'])) <= PL.ROLL}
    cheap = min(okl, key=lambda k: okl[k]['drag']) if okl else None
    fl = lambda s, a: L['failure'][s, a]
    t45 = [x['t45'] for s in ('low', 'best') for x in fl(s, None)]
    of = L['offset']
    win = p['window']
    aft = min((x for x in win if all(q['growth'] <= -.2 for y, q in win.items() if y >= x)), default=np.nan)
    angle = D['structure']['trim_tab']['angle_deg']
    lim = lambda s, k, u, n: (lambda h: f"{100 * h:.3g}" if h else 'none')(L['limits'][s, k, u, n])
    tr = L['turn']
    bl = p['blade']
    nt = int(round(D['race']['distance_miles'] * 1609.344 / D['race']['mark_spacing_m'])) - 1
    hy = robo_study.coefficients(r, B)
    cam, vf = robo_study.camera(r, B)
    sweep = sorted((x[1], x[3], x[4]) for x in p['gm_sweep'])
    gm_ok = min((x[0] for x in sweep if all(y[1] <= 45 and not y[2] for y in sweep if y[0] >= x[0])), default=np.nan)
    gm_cap = max((x[0] for x in sweep if x[2]), default=np.nan)
    bad = [x for x in R.d['checks'] if not x['pass']]
    FULL = {'S6b': 'highest vertical acceleration at the CG in 0.10 m chop on the bow quarter, 10 m/s', 'S16b': 'same at the design-basis stiffness',
            'S18b': 'peak roll at 10 m/s across 0.10 m chop with the roll damper and 5 kg off centre', 'B1b': 'bracket, full rudder at 5-11 m/s with 5 kg offset, damper on', 'B7': 'bracket, full rudder with 2 kg offset and the CFD moment raised by its grid uncertainty'}
    trim_dx = np.tan(np.radians(-r['geo']['trim'])) * r['K'][4, 4] / (r['mp']['mass'] * 9.81)
    R.d['recommendations'] = [
        f"PEP: build the roll damper: rudder = heading loop - {PL.GAIN:.2f} s x roll rate, faded in from 1 to 4 m/s (4 to 7 m/s in the robustness runs), total lag up to 0.25 s. {'It holds for lag, servo speed, ventilation, drift moment, empty and heavy boat (highest peak ' + format(vw, '.0f') + ' deg), so no passive change to the hull is needed; 3 kg or more off centre to port, and 12 m/s, use up the whole margin.' if good else 'It does NOT hold in every robustness run, so a passive fix is needed as well.'}",
        f"PEP: if the damper is lost, set 6 m/s within 1.5 s, by script in autonomous modes and by the pilot in MANUAL. With the earlier rudder limit and without a reaction {sum(x['capsize'] for x in fl('low', None))} of 12 runs reach 80 deg or more at the lowest stiffness and {sum(x['capsize'] for x in fl('best', None))} at the design basis; the first passes 45 deg after {min(t45):.1f} s.",
        "PEP: check the sign of the damper on the stand: starboard side going down must move the rudder to port. The wrong sign drives the roll.",
        f"PEP: dock check: at rest the boat must lean 0 to {abs(O['rows'][.011]['rest']):.1f} deg to STARBOARD, never to port (CG 0 to 11 mm to starboard). In that range peak roll stays under {np.ceil(dock):.0f} deg at 10 m/s across 0.10 m chop with the damper on; 2 kg equivalent to port already gives {of[2, 'low']['peak']:.0f} deg.",
        "PEP: roll guard: 30 deg for 0.15 s on roll minus the bank of the turn, response 6 m/s, not zero thrust. Subtract the bank: a 20 m race turn alone already leans close to 28 deg.",
        (f"PEP: fallback if the damper fails on the water: {cheap}, {okl[cheap]['drag']:+.1f} N of drag at 10 m/s." if cheap else 'PEP: leave the hull shape alone. No passive change tested (beam to 0.48 m, deadrise to 15 deg, CG 25 mm lower, skegs) brings every run under 45 deg.'),
        f"PEP: crew table: 0.10 m waves on the bow quarter {PC.cell(NEW, 1, .10, 'bow quarter')[0]:.0f} m/s, 0.15 m {PC.cell(NEW, 1, .15, 'bow quarter')[0]:.0f} m/s; 0.15 m from behind {PC.cell(NEW, 1, .15, 'following')[0]:.0f} m/s. Everything else to 10 m/s with the damper on.",
        "PEP: rudder limit in every mode, MANUAL included: 20 deg up to 7 m/s, then 140 / speed (17.5 deg at 8, 14 deg at 10 m/s). Rudder that steers out of a roll may reach 30 deg x 6.5 / speed while the damper works.",
        f"PEP: race turns at {vt:.0f} m/s with 20 m radius, as in the course now; that rolls the boat {max(x[0] for x in YW['runs'][PY.WORST, 'turn', (17., 2, False, True)]) - max(x[0] for x in YW['runs'][PY.WORST, 'turn', (20., 2, False, True)]):.0f} deg less than 17 m in calm water in the bracket case.",
        f"PEP: mounts, trays and battery straps: the highest vertical acceleration at the CG in sixteen 30 s runs with 0.10 m chop on the bow quarter is {gq:.1f} g at 10 m/s with the roll moment from drift ({M(p['quarter'][10.], 'acg_max'):.1f} g in six runs without it). It is not a limit, longer exposure gives more, so keep to the crew table and the structure study's safety factor. Head seas give only {max(M(ch, 'acg_max'), M(ce, 'acg_max')):.0f} g.",
        f"PEP: keep static GM at or above {max(gm_ok, .16):.3f} m loaded; the drawn boat has {p['gm']['full']:.3f} m. Calculated capsizes begin at {gm_cap:.2f} m with 5 kg on the inside.",
        f"PEP: tabs stay at {angle:g} deg with the payload on board. Without it set them to 0 deg, or stay at 6 m/s or less with waves from behind.",
        f"PEP: keep the trim tabs at {angle:g} deg at {p['mp']['full']['mass']:.1f} kg. At 0 deg the growth rate is {g('tab 0'):+.2f} per second (porpoising), at {angle:g} deg {g('full'):+.2f}, for {at('full', 10, 2) - at('tab 0', 10, 2):.1f} N of drag at 10 m/s.",
        f"PEP: keep LCG between {aft:.3f} and 0.728 m at {p['mp']['full']['mass']:.1f} kg with the tabs at 2 deg; growth {win[aft]['growth']:+.2f} per second at the aft end, {win[.728]['growth']:+.2f} at the forward end. Never further aft: move weight forward (3 mm of payload move the CG by 1 mm) rather than bend the tabs to 3 deg, which can end in a nose-dive in 0.15 m following seas if the tabs are as strong as the flow simulation says.",
        f"RoboBoat: move {trim_dx * 1e3:.0f} mm of LCG aft to float level (it trims {r['geo']['trim']:.2f} deg by the bow, which puts the bow deck in the waves first).",
        f"RoboBoat: expose at {np.floor(100 / max(v['blur_px'] for k, v in cam.items() if k[0] == 8.)) / 10:.1f} ms or shorter (2 px of blur at 8 m/s wind; the camera driver is set to 2 ms) and time-stamp images against the IMU to better than 30 ms.",
        'RoboBoat: fire the water jet on a pitch-corrected aim or average over several wave periods; uncorrected it misses by the target size above 6 m/s wind.',
        f"RoboBoat simulator hydro block: {hy}"]
    R.d['limits'] = ['The planing model has no tank data beyond 30 deg heel, so capsize thresholds are estimates.', f"Roll stiffness at speed: the tank tests behind the correction ran at trim 6-18 deg and Cv 7-17.5, ours is {ks['trim']:.1f} deg and Cv {10 / np.sqrt(9.81 * .42):.1f}.", 'The strip model gives about half of the roll moment from drift that tank and CFD show for the upright hull; it is added as a term and bracketed. The CFD value is one run on one grid at one yaw angle.', 'The autopilot ends rudder beyond the plain limit after 0.6 s; the model does not.',
                     'Rudder ventilation is a switch at 15 deg flow angle, bracketed by never ventilating; propeller racing out of the water is not modelled.', 'The 30 deg limit for the race turn was set after the first results, from the range of the tank data.', 'Long-crested seas; shallow water, wakes of other boats and wind gusts are not included.', 'Wave heights come from fetch and wind formulas, not measurements at either site.']
    t = f"""# Seakeeping

Design `{R.d['design_hash']}`. PEP loading: {p['mp']['full']['mass']:.1f} kg, LCG {p['mp']['full']['cg'][0]:.3f} m, {1e3 * p['mp']['full']['cg'][1]:.0f} mm to starboard. The roll study (stiffness, damper, passive fixes, turning corrections, operating limits) was run at {L['load']['mass']:.1f} kg, {L['load']['cg'][0]:.3f} m and {1e3 * L['load']['cg'][1]:.0f} mm, before the loading and the rudder limit were final; with the inertia of that day the stored runs repeat to 0.1° on the present hull, and with the present inertia to 1°.

{len(R.d['checks']) - len(bad)} of {len(R.d['checks'])} checks pass. {'Failing: ' + '; '.join(f"{x['id']} ({FULL.get(x['id'], x['claim'][0].lower() + x['claim'][1:])}: {x['value']:.3g} {x['unit'].strip('-')} against {x['criterion']})" for x in bad) + '.' if bad else ''}

## PEP boat

**Speed limits for the crew.** Highest speed [m/s], 5 to 10 tested in steps of 1, up to which every run (4 to 6 runs of 30 s per speed, on the bow quarter 6 more with 2 kg off centre at the speeds that decide) stays under 45° of roll and {PC.LOAD:.0f} g, the load case of the mounts. Lowest roll stiffness, roll moment from drift at the best estimate, new rudder limit, {NEW['load']['mass']:.1f} kg. In brackets: peak roll and peak vertical acceleration at that speed; "then ..." names what fails 1 m/s faster. In following seas the bow must stay above water with the tab strength of the flow simulation.

| Significant wave height | Roll damper | """ + ' | '.join(n.capitalize() for n in PC.HEAD) + """ |
|---|---|---|---|---|---|
""" + '\n'.join(f"| {100 * hs:.0f} cm | {'on' if k else '**off**'} | " + ' | '.join(crew(k, hs, n) for n in PC.HEAD) + ' |' for hs, _ in PC.SEA for k in (1, 0)) + f"""

{'With the drift moment of the bracket the table drops here: ' + '; '.join(drop) + '.' if drop else 'The drift moment of the bracket changes no allowed speed.'} Wave height is the mean of the highest third; single waves reach nearly twice that. Without a working damper the standing rule is 6 m/s; the rows "off" show where that leaves a margin and where it does not, and are never set higher than the rows "on". On the bow quarter single slams decide, and they scatter from run to run. Stern quarter: see the operating limits further down. Not tested: shallow water and boat wakes.

{yaw_text(YW)}

**Porpoising.** Loaded boat: {p['mp']['full']['mass']:.1f} kg, LCG {p['mp']['full']['cg'][0]:.3f} m, tabs at {angle:g}°. With payload the fastest-growing motion between 8 and 12 m/s has a rate of {g('full'):.2f} per second (negative means it dies out), and {g('lcg -20'):.2f} with the CG 20 mm further aft, and {g('tab 0'):+.2f} with the tabs at 0°. The trim is {np.nanmin(c['full'][2:, 8]):.2f}° below the lower of two published limits. Without payload it is far from porpoising but runs flat ({at('empty', 10, 1):.1f}° at 10 m/s).

**Window for the centre of gravity** at {p['mp']['full']['mass']:.1f} kg with the tabs at 2°, 8 to 12 m/s:

| LCG [m] | Fastest growth [1/s] | Trim at 10 m/s | Drag at 10 m/s [N] | Freeboard left at the deck edge, 0.10 m head chop [cm] | Lowest trim there |
|---|---|---|---|---|---|
""" + '\n'.join(f"| {x:.3f} | {q['growth']:+.2f} at {q['at']:g} m/s | {q['trim10']:.1f}° | {q['drag10']:.0f} | {-100 * q['deck']:.0f} | {q['pitch_min']:.1f}° |" for x, q in win.items()) + f"""

The aft end is set by porpoising: {aft:.3f} m is the furthest aft position tested that still meets -0.20 per second. {'The bow stays clear over the whole range, so 0.728 m is a limit of what was planned, not of stability; further forward only costs drag.' if min(-q['deck'] for q in win.values()) > .05 else 'The forward end is set by the deck edge in chop.'} The window is {aft:.3f} to 0.728 m{'' if win[.70]['growth'] <= -.2 else '; 0.700 m, given earlier for 41.5 kg, does not meet the criterion at this weight'}. With the tab strength of the formula more tab angle moves the aft end back; growth rate [1/s] by LCG, and drag at 10 m/s with the CG as drawn:

| Tabs | """ + ' | '.join(f'{x:.3f} m' for x in TX) + ' | Drag [N] |\n|---|' + '---|' * len(TX) + '---|\n' + '\n'.join(f"| {deg}° | " + ' | '.join(f"{CR['tabs'][x, deg][0]:+.2f}" for x in TX) + f" | {CR['tabs'][.721, deg][1]:.0f} |" for deg in (2, 3, 4)) + f"""

**Trim tabs: 1°, 2° or 3°?** At one attitude and on one grid the flow simulation gives the bent tabs about twice the lift of the Savitsky-Brown formula. Bending from 0 to 2° adds {PT.BEND['lift']:.0f} N and {PT.BEND['mom']:.0f} N·m; against the hull without tabs, the hull this model has, the whole tab adds {TB['loads']['CFD, whole tab', 2.]['lift']:.0f} N and {TB['loads']['CFD, whole tab', 2.]['mom']:.0f} N·m, because the flat plate already lifts.

| Tabs | Strength | Loads at 10 m/s | Fastest growth 8-12 m/s, LCG 0.710 / 0.721 / 0.728 m (at 3°: 0.700 / 0.710 / 0.721) [1/s] | Trim at 8 / 10 / 12 m/s | Drag at 10 m/s [N] | Astern chop 0.10 m, 10 m/s: lowest pitch, freeboard | Without payload: trim at 10 m/s | same, astern chop at 8 m/s | at 10 m/s |
|---|---|---|---|---|---|---|---|---|---|
{tabs_text(TB)}

{tabs_answer(TB)}

![Porpoising](figs/pep_porpoising.png)

**Chop.** At 10 m/s in 0.10 m waves the CG sees {m(ch, 'acg_rms'):.2f} g rms and up to {max(M(ch, 'acg_max'), M(ce, 'acg_max')):.1f} g; the bow sees {m(ch, 'bow_tenth'):.0f} g (highest tenth) and single peaks up to {max(M(ch, 'bow_max'), M(ce, 'bow_max')):.0f} g. The deck edge keeps {-100 * M(ch, 'deck'):.0f} cm of freeboard, and {-100 * M(p['chop']['full', .15, 10.], 'deck'):.0f} cm in 0.15 m waves.

![Chop](figs/pep_chop.png)

**Turning.** Propeller torque heels the boat {abs(p['heel']['as designed', 10.][0]):.1f}° at 10 m/s, and up to {max(abs(x[0]) for x in p['heel'].values()):.0f}° with 5 kg on the wrong side. Without the extra roll moment from drift and without the damper, the largest rudder angle that keeps peak roll in that condition under 45° is as follows; the limit above is lower at every speed up to 8 m/s and is the one to use:

| Speed [m/s] | Rudder, full servo speed | Radius [m] | Rudder, 60°/s command | Radius [m] |
|---|---|---|---|---|
""" + '\n'.join(f"| {u:.0f} | {rl['step', u][0]:.0f}° | {rl['step', u][1]:.0f} | {rl['60 deg/s', u][0]:.0f}° | {rl['60 deg/s', u][1]:.0f} |" for u in sorted({k[1] for k in rl})) + f"""

![Rudder limit](figs/pep_rudder_limit.png)

![Stability needed](figs/pep_gm.png)

**Rudder.** The wetted blade is {1e3 * bl['chord']:.0f} x {1e3 * bl['wet']:.0f} mm with a lift slope of {bl['slope']:.2f} per rad (vortex lattice with the water surface at the root; Whicker-Fehlner gives {bl['wf']:.2f} without the surface). Steady radius at 6.2 m/s [m]:

| | 15° | 22.5° | 25.5° | 30° |
|---|---|---|---|---|
""" + '\n'.join(f"| {nm} | " + ' | '.join(f"{p['circle'][nm, x]['radius']:.1f}" for x in (15., 22.5, 25.5, 30.)) + ' |' for nm in ('race, wet', 'race, ventilated', 'no race, wet', 'no race, ventilated')) + f"""

**Race turn.** Chosen before the autopilot was tuned (it now flies {D['race']['turn_radius']:g} m at 6 m/s, which is gentler, and the new rudder limit no longer allows this one): start the turn at {vt:.0f} m/s with {rd:.1f}° rudder. Radius {bt['radius']:.0f} m, {bt['time']:.1f} s per end, peak roll {bt['roll']:.0f}° ({bi['roll']:.0f}° with 5 kg inside), {bt['lateral_g']:.2f} g sideways. Turn speeds from {min(near):.0f} to {max(near):.0f} m/s are within 0.25 s of it. Seven ends and the two outer half legs take {nt * bt['time'] + D['race']['mark_spacing_m'] / 10:.0f} s, without the standing start.

![Race turn](figs/pep_race_turn.png)

**Roll across waves.** This is the weak point of the boat. The hull's roll moment at speed is small, and strut and rudder take {ks['appendages']:.0f} N·m/rad of it away. Against tank data for a heeled 20° prism the measured moment is {pr['strip'][0]:.2f} ± {pr['strip'][1]:.2f} times the strip model and {pr['lewandowski'][0]:.2f} ± {pr['lewandowski'][1]:.2f} times Lewandowski's formula. For our hull that means {pr['strip'][0] * ks['strip_hull']:.0f} ± {es:.0f} N·m/rad, or {est:.0f} ± {es:.0f} net. The scatter is large, and one point lies far off; without it the first ratio is {noout:.2f}. The design basis stays on the low side of that band.

**CFD value:** {PO.CFD_HULL:.0f} N·m/rad for the bare hull at 5° heel on the working grid ({PO.CFD_COARSE:.0f} on the coarse and {CFD_FINE[0]:.0f} on the fine one, `../cfd/ROLL.md`), so {PO.CFD_HULL - ks['appendages']:.0f} net. At that stiffness {ov(cq[0])} without the damper and {ov(cq[1])} with it. The value is not firm: the fine-grid band is {CFD_FINE[1]:.0f} to {CFD_FINE[2]:.0f}, the grids do not show the same flow, and the attitude is that of a 38.1 kg boat. The bottom of the band, {CFD_FINE[1] - ks['appendages']:.0f} net, is where the design basis already sits, so the basis and the damper stay.

Three cases are carried:

| Roll stiffness at 10 m/s | N·m/rad | 0.10 m beam chop, plain autopilot | with roll damper |
|---|---|---|---|
| Lowest: strip model | {ks['strip']:.0f} | {ov(B8['low', 0])} | {ov(B8['low', 1])} |
| Design basis: low side of the tank data | {ks['best']:.0f} | {ov(B8['best', 0])} | {ov(B8['best', 1])} |
| Highest: Lewandowski | {ks['lewandowski']:.0f} | {ov(B8['high', 0])} | {ov(B8['high', 1])} |

![Heeled prism](figs/prism_roll.png)

The capsizes come from coupling, not resonance: a heeled hull yaws and slips, and the slip loads strut and rudder below the CG so that they add to the heel. With sway and yaw locked the same waves never roll the boat past 20°.

![Beam chop](figs/pep_beam_chop.png)

**Roll damper.** Rudder against roll rate, {PL.GAIN:.2f} rad per rad/s, faded in from 4 to 7 m/s here (the autopilot script does it from 1 to 4 m/s, which damps more), costs no drag. {'It passes the robustness runs' if good else 'It fails some robustness runs'} (highest peak {vw:.0f}°): lag to 0.25 s, rudder at 240°/s, ventilating blade, no payload, 2 kg heavier, twelve wave seeds. Outside those it has no margin: weight off centre to port reaches {of[3, 'low']['peak']:.0f}° at 3 kg (12 runs) and {PL.worst(L['damper']['5 kg off centre']):.1f}° at 5 kg (8 runs, S18b), both over the limit, and 12 m/s reaches {PL.worst(L['damper']['12 m/s']):.0f}°. With the sign reversed at a quarter of the gain, {ov(L['wrong sign'])}.

![Damper robustness](figs/pep_damper.png)

**Weight off centre**, damper on, 10 m/s across 0.10 m chop (12 runs of 30 s; 8 at 5 kg) and in the race turn:

| Off centre [kg equivalent] | Lean at rest | Stiffness | Highest peak | Typical peak | Race turn peak |
|---|---|---|---|---|---|
""" + '\n'.join(f"| {k} | {L['heel'].get(k, 0):.1f}° | {'lowest' if s == 'low' else 'design basis'} | {'capsize' if q['peak'] >= 180 else format(q['peak'], '.0f') + '°'} | {q['typical']:.0f}° | {q['turn']:.0f}° |" for (k, s), q in of.items()) + f"""

1 kg equivalent moves the CG by 4 mm, here to port, the side the propeller torque already pushes down.

**CG to starboard against the propeller torque** ({abs(O['torque']):.1f} N·m at 10 m/s, in all runs). Damper on, 0.10 m beam chop, 8 runs per case:

| CG to starboard [mm] | Lean at rest | Lean at 10 m/s | Race turn, port / starboard | Highest (mean) peak, lowest stiffness | design basis |
|---|---|---|---|---|---|
""" + '\n'.join(f"| {1e3 * y:.0f} | {abs(q['rest']):.1f}° stbd | {abs(q['straight 10']):.1f}° {'port' if q['straight 10'] > 0 else 'stbd'} | {q['turn port']:.0f}° / {q['turn starboard']:.0f}° | " + ' | '.join(f"{w_[1]:.0f}° ({w_[2]:.0f}°)" for w_ in (PO.row(q, s, 1) for s in ('low', 'best'))) + ' |' for y, q in O['rows'].items()) + f"""

No offset lowers the peak clearly; the differences between the means are smaller than the scatter between wave seeds. 6 mm is the best of the four and costs nothing if the payload blocks can move, but it does not replace the damper.

**Dock check:** the boat at rest must lean 0 to {abs(O['rows'][.011]['rest']):.1f}° to starboard, never to port. The manual asks for at least 1°, as reading margin.

**Roll guard.** Trips when roll, less the bank that belongs to the turn, stays beyond 30° for 0.15 s. Lowest stiffness, same chop, 8 runs each:

| Case | Response | Runs that trip it | Result |
|---|---|---|---|
""" + '\n'.join(f"| {k} | {'speed set to 6 m/s' if sl else 'zero thrust'} | {sum(x['trip'] for x in q)} | {sum(x['peak'] >= 180 for x in q)} capsize, highest peak {max(x['peak'] for x in q):.0f}° |" for (k, sl), q in d['guard'].items()) + f"""

Slowing to 6 m/s is the better response: without thrust the rudder loses the propeller race and the boat lies across the waves with little damping. The supervisor script does this after a trip and when the damper is lost (PKS_V_ROLL 6.0). The scripts do not limit the speed in MANUAL, so there the pilot has to slow down.

If the damper stops at 10 m/s in 0.10 m beam chop (12 runs each, lowest and design-basis stiffness):

| Reaction | Stiffness | Runs past 80° | First passes 30° after | First passes 45° after |
|---|---|---|---|---|
""" + '\n'.join(f"| {'none' if a is None else f'speed set to 6 m/s after {a} s'} | {'lowest' if s == 'low' else 'design basis'} | {sum(x['capsize'] for x in fl(s, a))} | {' | '.join('never' if np.isinf(m_) else f'{m_:.1f} s' for m_ in (min(x['t30'] for x in fl(s, a)), min(x['t45'] for x in fl(s, a))))} |" for a in (None, 1.5) for s in ('low', 'best')) + f"""

**Passive fixes** without the damper, 10 m/s across 0.10 m chop:

| Change | Lowest stiffness | Design basis | Drag [N] | Growth 8-12 m/s [1/s] |
|---|---|---|---|---|
""" + '\n'.join(f"| {k} | {ov(q['low'])} | {ov(q['best'])} | {q['drag']:+.1f} | {q['growth']:+.2f} |" for k, q in L['options'].items()) + f"""

**Operating limits.** Largest significant wave height [cm] of those tested (5, 7.5, 10, 15) in which every run stays under 45° of roll and 5 g:

| Control | Stiffness | Speed [m/s] | Ahead | Bow quarter | Beam | Stern quarter | Astern |
|---|---|---|---|---|---|---|---|
""" + '\n'.join(f"| {'roll damper' if k else 'plain autopilot'} | {'lowest' if s == 'low' else 'highest'} | {u:.0f} | " + ' | '.join(lim(s, k, u, n) for n in PL.DIRS) + ' |' for k in (1, 0) for s in ('low', 'high') for u in (6., 8., 10.)) + f"""

This table keeps the original 5 g criterion; the crew table above uses the {PC.LOAD:.0f} g the mounts are now checked for. On the bow quarter the limit is acceleration, not roll: at 10 m/s in 0.10 m chop with the damper on, roll peaks at {M(p['quarter'][10.], 'roll_max'):.0f}° but the CG sees up to {M(p['quarter'][10.], 'acg_max'):.1f} g ({M(p['quarter'][8.], 'acg_max'):.1f} g at 8 m/s, {M(p['quarter'][6.], 'acg_max'):.1f} g at 6 m/s), because the lowered side lands almost flat. That is the highest of six 30 s runs, not a limit: longer exposure gives higher peaks. The peaks are unfiltered and last a few milliseconds.

**Stopping.** Cutting the throttle at 10 m/s halves the speed in {p['stop']['calm', 0]['half_dist']:.0f} m. The bow drops to {min(x['trim_min'] for x in p['stop'].values()):.0f}° at worst (reverse thrust in a following sea).

## RoboBoat

Natural periods: heave {r['natural']['heave']['period']:.2f} s, roll {r['natural']['roll']['period']:.2f} s, pitch {r['natural']['pitch']['period']:.2f} s, with damping ratios {r['natural']['heave']['damping']:.2f}, {r['natural']['roll']['damping']:.2f} and {r['natural']['pitch']['damping']:.2f}. The longest effective fetch at Nathan Benderson Park is {r['design_fetch']:.0f} m, so 8 m/s of wind raises {r['sea'][8., 0.]['hs']:.2f} m waves with a {r['sea'][8., 0.]['tp']:.1f} s period.

![Motions](figs/robo_motion.png)

At 8 m/s of wind and up to 1.5 m/s boat speed the camera pitches {max(cam[8., 0.]['pitch'], cam[8., 1.5]['pitch']):.1f}° rms at {max(cam[8., 0.]['pitch_rate'], cam[8., 1.5]['pitch_rate']):.0f}°/s and rolls {cam[8., 0.]['roll']:.1f}° rms. The bridge stays clear of the water. At 80 % thrust the boat holds station in {r['keeping'][:, 1].min():.0f} m/s of wind on the beam and {r['keeping'][-1, 1]:.1f} m/s on the bow; mean wave drift is only {np.max(np.abs(r['drift'][10.]['sway'])):.1f} N at 10 m/s, against about {np.max(np.abs(r['keeping'][:, 3])):.0f} N of wind and current.

![Station keeping](figs/robo_station.png)

Wider hull spacing lowers roll but uses up the beam rule: 0.50 / 0.60 / 0.70 m give {' / '.join(f"{r['spacing'][s]['roll']:.1f}°" for s in (.5, .6, .7))} rms at 8 m/s. Keep 0.60 m.

Simulator coefficients (from the panel method at zero frequency and cross-flow strips): added mass surge {hy['added_mass']['surge']} kg, sway {hy['added_mass']['sway']} kg, yaw {hy['added_mass']['yaw']} kg m²; izz {hy['izz']} kg m²; sway drag {hy['sway']['lin']} v + {hy['sway']['quad']:.0f} v²; yaw drag {hy['yaw']['lin']} r + {hy['yaw']['quad']} r².

## Results

{table(R)}

Checks that start with B or say (bracket) use the worst-case drift moment. What is done about the failures added with the flow simulations; the others are in `../dispositions.yaml`:

{chr(10).join(f"- **{x['id']}** {x['disposition']}" for x in bad if 'disposition' in x)}

## Benchmarks

{bench(R)}

![Porpoising benchmark](figs/porpoising_benchmark.png)

No constant was tuned to these data. Halving the time step, doubling the stations or doubling the wave components changes the rms acceleration in chop by at most {100 * max(abs(p['chop_conv'][k]['acg_rms'] / p['chop_conv']['base']['acg_rms'] - 1) for k in p['chop_conv']):.0f} %. Finer panels change RoboBoat motions by at most {100 * max(abs(a / b - 1) for a, b in r['convergence'].values()):.1f} %.

Limits: {' '.join(R.d['limits'])}

## Recommendations

""" + '\n'.join(f'- {x}' for x in R.d['recommendations']) + """

Sources: shoreline (c) OpenStreetMap contributors (ODbL); fetch growth from Hasselmann et al. (1973); course position from the RoboNation 2023 venue map.
"""
    (HERE / 'report.md').write_text(t)
