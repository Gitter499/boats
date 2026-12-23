"""Which checks belong to the chosen design, wording that stands alone, and what is done about each failure. Used by report.py."""
import re

# ids (regular expressions) of variants that were not chosen
OPTION = [r'option', r'^recommended hull', r'^propeller (strength|fatigue|blade mode): (?!6061)']
CASE = {'wave on two diagonal corners, 2 g': 'a wave under two diagonal corners at 2 g', 'lifted by one bow corner, 2 g': 'a lift by one bow corner at 2 g', 'crane lift by four points, 3 g': 'a four-point crane lift at 3 g',
        'dock hit on one bow, 1.5 m/s': 'one bow hitting a dock at 1.5 m/s', 'full spin, all thrusters': 'a full-power spin', 'tow by both legs, 3 g': 'a 3 g tow on both legs', 'tow with one leg slack, 3 g': 'a 3 g tow pull on one leg only', 'tow with one leg slack, 3 g, 30 degrees up': 'a 3 g tow pull on one leg only, 30 degrees upward'}
PART = {'frame': 'aluminium crossbeams and rails stay elastic', 'frame joints': 'bolted joints between beams and rails do not slip', 'hardpoint in foam': 'foam and skin around the deck hardpoints hold'}
HULL = {'tow 3 g ahead': 'a 3 g tow snatch straight ahead', 'tow 3 g 30 deg up': 'a 3 g tow snatch 30 degrees upward', 'tow 3 g 30 deg to the side': 'a 3 g tow snatch 30 degrees to the side', 'slam amidships': 'a 10 m/s slam amidships', 'slam forward': 'a 10 m/s slam forward',
        'two-person lift, 2 g, payload in': 'a two-person lift with the payload in, at 2 g', 'rudder hard over at 12 m/s': 'the rudder hard over at 12 m/s', 'full thrust with propeller jam torque': 'full thrust with the propeller jamming',
        '5 g head-on collision': 'a 5 g head-on collision', 'dropped on one transom corner, 2 g': 'a drop on one transom corner at 2 g'}
CLAIM = {'panel mesh uncertainty': 'PEP bottom panel: stress result does not depend on the mesh', 'bottom plating, design slam': 'PEP bottom plywood and glass hold a slam at 10 m/s in 0.12 m chop', 'bottom rolling shear, design slam': 'PEP bottom plywood core does not shear in a slam at 10 m/s in 0.12 m chop',
         'bottom deflection, design slam': 'PEP bottom bends less than 2 % of its span in a slam at 10 m/s in 0.12 m chop', 'bottom plating, corner slam': 'PEP bottom plywood and glass hold a slam at 12 m/s in 0.15 m chop',
         'bottom rolling shear, corner slam': 'PEP bottom plywood core does not shear in a slam at 12 m/s in 0.15 m chop',
         'rudder servo torque at 12 m/s': 'PEP rudder servo can hold a fully stalled rudder at 12 m/s', 'motor plate: 7 g slam and jam torque': 'PEP motor plate, 6 mm 6061, holds a 7 g slam and a propeller jam',
         'log strike, 2 m/s, pylon': 'RoboBoat thruster pylon survives hitting a 10 kg log at 2 m/s without breaking off', 'thruster pull on the hull bottom, full reversal': 'RoboBoat hull bottom holds the pylon in a full thrust reversal',
         'racking stiffness, as drawn': 'RoboBoat frame: twist between the two hulls stays under 2 % of length on a diagonal wave at 2 g',
         'camera blur, as drawn': 'RoboBoat camera mast: thruster vibration blurs the picture by less than one pixel', 'propeller strength: 6061-T6, CNC': 'PEP propeller milled in 6061 holds full thrust at the blade root', 'propeller fatigue: 6061-T6, CNC': 'PEP propeller milled in 6061 lives through 5 million turns at 10 m/s',
         'propeller blade mode: 6061-T6, CNC': 'PEP propeller milled in 6061: blade vibration stays clear of shaft and blade rate at 10 m/s'}
RUN = 'Accelerometer on the motor plate and the thrust block in the first run-up decides; stop if a peak shows.'
CHOP = 'Accepted with a speed limit by chop height: 10.9 m/s (the rpm limit) to 0.10 m, 10 m/s to 0.12 m, 8 m/s to 0.15 m, 6 m/s to 0.20 m. '
WHY = {'bottom plating, corner slam': CHOP + '5 mm bottom ply would not lift it: the core shear stays the weak point.', 'bottom rolling shear, corner slam': CHOP + 'Short-beam shear strips decide if it can be raised.',
       'rudder servo torque at 12 m/s': 'Accepted: the software shrinks full rudder above 6.5 m/s (16 degrees at 12 m/s, stall is near 20). A spring scale at the tiller confirms it.',
       'log strike, 2 m/s, pylon': 'Accepted: the nylon screws are meant to part before the hull is damaged; a cord keeps the thruster and spare screws are carried.',
       'log strike, hull, nylon M3 screws': 'Open until one pylon is pulled to failure on a test block: the hull holds, but with 1.3 instead of 1.5 against the highest estimate of the screws. If they part above 560 N, use M2.5 nylon screws and inserts.',
       'frame joints, as drawn: tow with one leg slack, 3 g': 'The third bracket raised it from 2.1. Proposed, not drawn: a fourth bracket at each forward rail joint, behind the beam, and a third at each aft one (four brackets in all); then 4.0. The 520 N proof pull of the manual is within what the joints hold as drawn.',
       'frame joints, as drawn: tow with one leg slack, 3 g, 30 degrees up': 'The aft joints decide here, so the third bracket at the forward ones does not help. The same four extra brackets as for the level pull are proposed, not drawn; then 4.1.',
       'frame joints, as drawn: dock hit on one bow, 1.5 m/s': 'Proposed, not drawn: a third bracket at the two aft rail joints as well; then 2.9. A joint that slips skews the frame but does not break it: measure the diagonals after a hard knock.',
       'frame, as drawn: tow with one leg slack, 3 g, 30 degrees up': 'Accepted: still far from bending, and only when one leg takes 3 g outward and upward at once. Lift the boat by all four U-bolts, never by the tow rope.',
       r'shaft: blade rate in \d m/s turns': 'Accepted: a turn lasts about 8 s, and the shaft is also checked right on that mode, see `shaken on the mode, turns`. ' + RUN,
       'shaft: shaken on the mode, turns': 'Accepted: {fos:.2f} against 2.0 for endless life, while turns last about 8 s each. ' + RUN,
       'coupling: torsion in turns, worst input error': 'Accepted: only one input, 30 to 40 % wrong, closes the gap, and only in turns of about 8 s. The ripple of the motor current in the run-up shows the real mode.',
       'shear pin: running torque': 'Break three pins from the bought rod; use it if they part between 13.8 and 15 N m. Calculated with the weakest brass.',
       'shear pin: breaks before the coupling': 'Same pin test: only rod that parts below 15 N m is used, whatever its data sheet says. After a jam, replace the coupling spider.',
       'shear pin: shaft outlasts it': 'Same pin test: at 15 N m the factor is 2.3.',
       'motor rocking on its plate, beds and webs': 'Cannot be tuned away: water on the bottom moves the mode from 47 to 105 Hz and the motor can only be held by its front plate. Accepted on the forced-vibration result, see `motor shaking`: even right on the mode the lowest fatigue factor is 2.8 (2 needed). ' + RUN,
       r'motor shaking.*': 'Balance the motor can to G2.5, or keep under 2 g at shaft rate on the motor plate. ' + RUN,
       r'rudder boss round the stock, .*': 'Accepted at full stall only for a moment: the autopilot limits the rudder to 19 degrees at 10 m/s and 16 at 12 m/s. Side pull on the blade to 2x before racing.',
       r'rudder blade below the boss, .*': 'Accepted: the autopilot shrinks full rudder above 6.5 m/s, which cuts the load. A longer boss would cost several newtons of drag. Side pull on the blade to 2x before racing.',
       'vertical peak 9 g: bottom': 'Proposed, not yet drawn: pull the keel fillet 30 mm wide between the payload bearers (x 410 to 570, 14 g). The load is the upper estimate of a strip model; an accelerometer in the first run in chop shows the real peak.',
       'vertical peak 9 g: rebound, wood above the slot, payload': 'Proposed, not yet drawn: three layers of 6 oz tape, 60 mm long, over the top of the payload bearers above each strap slot (7 g).',
       r'rudder bending mode, .*': 'Accepted: the stock is checked right on this mode, see `rudder shaken on its mode`. Accelerometer on the tiller in the run-up.'}


def apply(c):
    i = c['id']
    c['applies_to'] = 'option' if any(re.search(q, i) for q in OPTION) else 'design'
    if i in CLAIM:
        c['claim'] = CLAIM[i]
    elif 'foredeck doubler' in i:
        c['claim'] = f"PEP hull without the foredeck doubler survives {HULL[i.split(': ')[-1]]}"
    elif i.replace('recommended hull: ', '') in HULL:
        c['claim'] = f"PEP hull{' in the lightest layout' if 'recommended' in i else ''} survives {HULL[i.replace('recommended hull: ', '')]}"
    elif m := re.match(r'(recommended hull: )?bottom bay (\d+)-(\d+) mm', i):
        c['claim'] = f"PEP bottom{', lightest layout,' if m[1] else ''} between {int(m[2]) / 1000:.2f} and {int(m[3]) / 1000:.2f} m from the transom holds its slam pressure at 10 m/s"
    elif m := re.match(r'(frame|frame joints|hardpoint in foam), (.*?): ((?:wave|lift|crane|dock|full|tow).*)$', i):
        c['claim'] = f"RoboBoat {'with 20x20 beams and short hardpoints: ' if 'option' in m[2] else ''}{PART[m[1]]} in {CASE[m[3]]}"
    elif not c['claim'].startswith(('PEP', 'RoboBoat')):
        c['claim'] = f"{c['boat']} {c['claim']}" if c['applies_to'] == 'design' else f"{c['boat']}, {i.replace('option: ', '')}: {c['claim']}"
    c.pop('disposition', None)
    if c['applies_to'] == 'design' and not c['pass']:
        w = next((v for k, v in WHY.items() if k == i or re.fullmatch(k, i)), None)
        if w:
            c['disposition'] = w.replace('{fos:.2f}', f"{c['fos']:.2f}" if c['fos'] is not None else '')
    return c
