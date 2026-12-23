"""Underwater gear drag, Hoerner (Fluid-Dynamic Drag, 1965) and Hadler (SNAME 1966), shared by the drag table and stage 8.
  inclined shaft  D = q L d (1.1 sin^3 e + pi Cf);  foils  Cd = 2 Cf (1 + 2 t/c + 60 (t/c)^4) on planform area;
  strut-to-hull junction  D = q t^2 (0.75 t/c - 0.0003/(t/c)^2);  surface-piercing spray  D = 0.24 q t^2;  square plate edge Cd 0.8 on frontal area;
  propeller hub: body of revolution behind the bearing barrel, Cd 0.20 on its frontal area with a square end and 0.08 with a tail cone, plus 0.35 on
  the step where the hub is wider than the barrel, 0.05 if a nose fairing covers the step (Hoerner ch. 3, base drag 0.029/sqrt(Cf) and blunt forebody with rounded edge)."""
from common import *

BL = .37 * PEP['lcg_from_transom'] / (10 * PEP['lcg_from_transom'] / NU) ** .2       # hull boundary layer near the transom, mean wetted length ~ LCG


def cf(V, L, rough=.0004): return .075 / (np.log10(max(V * L / NU, 1e5)) - 2) ** 2 + rough


def hub_drag(V, hub_d, barrel_d, cone=False, nose=False):
    q = .5 * RHO * V ** 2; a = np.pi / 4 * (hub_d / 1000) ** 2; s = max(a - np.pi / 4 * (barrel_d / 1000) ** 2, 0)
    return q * (a * (.08 if cone else .20) + s * (.05 if nose else .35))


def drag_parts(g, V, race=1.12, prop_d=None):
    q = .5 * RHO * V ** 2; e = np.radians(g['shaft_deg']); zc = g['shaft_z'] / 1000
    Lx = zc / np.sin(e)                                                             # disc centre to hull bottom along the shaft
    inc = lambda L, d: q * L * d * (1.1 * np.sin(e) ** 3 + np.pi * cf(V, Lx))
    tube0 = g['tube_start'] / 1000; tl = max(Lx - tube0, 0)
    out = {'exposed stern tube': inc(tl, g['tube_od'] / 1000), 'exposed shaft': inc(Lx - tl, g['shaft_d'] / 1000)}
    c, t = g['strut_c'] / 1000, g['strut_t'] / 1000; h = max(zc - .059 * np.sin(e) - .009, .01) / np.cos(np.radians(g.get('cant', 0)))
    tc = t / c; fo = lambda V, c, tc: 2 * cf(V, c) * (1 + 2 * tc + 60 * tc ** 4)
    out['strut leg'] = g.get('legs', 1) * (q * c * h * fo(V, c, tc) + 2 * q * t * t * max(.75 * tc - .0003 / tc ** 2, 0))
    db = g['barrel_d'] / 1000; lb = g.get('barrel_l', 38) / 1000; di = (g['tube_od'] if tube0 <= .06 + lb else g['shaft_d']) / 1000        # a tube that runs into the barrel shelters its middle
    out['strut bearing barrel'] = q * (np.pi / 4 * (db ** 2 - di ** 2) * .20 + np.pi * db * lb * cf(V, .04))
    hb = g['base_proud'] / 1000; bl = 7 / 9 * min(hb / BL, 1) ** (2 / 7) if hb else 0             # mean q in a 1/7-power boundary layer
    out['strut base plate edge'] = q * bl * g['base_w'] / 1000 * hb * .8
    out['propeller hub'] = hub_drag(V, g.get('hub_d', 30), g['barrel_d'], g.get('hub_cone', False))
    out['rudder blade'], out['rudder spray'] = rudder_drag(V, g['rud_c'], g['rud_s'], g['rud_t'], g['rud_top'], prop_d or PEP['propulsion']['prop']['d_mm'], race, g['shaft_z'])
    return out, Lx


def rudder_drag(V, c, s, t, top, prop_d, race=1.12, shaft_z=80.0):
    """Blade friction and form, spray. All lengths in mm; the blade runs from z = top down to top - s, water from z = 0. The race covers the span inside the disc."""
    q = .5 * RHO * V ** 2; wet = max(s - max(top, 0), 20) / 1000; tip = s - top; ins = max(min(tip, shaft_z + prop_d / 2) - (shaft_z - prop_d / 2), 0) / 1000 / wet
    tc = t / c; qr = q * (ins * race ** 2 + 1 - ins)
    return qr * c / 1000 * wet * 2 * cf(V, c / 1000) * (1 + 2 * tc + 60 * tc ** 4), .24 * q * (t / 1000) ** 2 * 1.5


def as_designed(P=PEP):
    """Geometry in design.yaml. Strut feet pass through the bottom to pads inside since iteration 4, so nothing stands proud."""
    LY, CO, RU = P['layout'], P['components'], P['propulsion']['rudder']; st, sh = CO['strut'], CO['shaft']; new = 'from_prop_mm' in st
    return dict(shaft_deg=P['propulsion']['shaft_angle_deg'], shaft_z=-LY['propeller'][2], shaft_d=sh['dia_mm'], tube_od=sh['tube_od_mm'], tube_start=sh.get('tube_start_mm', 95), legs=2 if st.get('cant_deg') else 1,
                cant=st.get('cant_deg', 0), strut_c=st.get('chord_mm', 36), strut_t=st.get('thick_mm', 7), barrel_d=st.get('barrel_od_mm', 18), barrel_l=st.get('barrel_len_mm', 38), base_w=44, base_proud=0 if new else 5,
                rud_c=RU['chord_mm'], rud_s=RU['span_mm'], rud_t=RU['thick_mm'], rud_top=LY['rudder'][2], hub_d=P['propulsion']['prop'].get('hub_d_mm', 30), hub_cone='hub_d_mm' in P['propulsion']['prop'])

