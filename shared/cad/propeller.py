"""Parametric propeller for milling, casting or printing. Chord and thickness follow Wageningen B-series proportions."""
import numpy as np
import cadquery as cq
from scipy.interpolate import PchipInterpolator
from util import foil, v

# B-series 3-blade chord factor c*Z/(D*EAR) at r/R (Oosterveld & van Oossanen)
_R = np.array([.2, .3, .4, .5, .6, .7, .8, .9, 1.0])
_K = PchipInterpolator(_R, [1.633, 1.832, 2.000, 2.120, 2.186, 2.168, 2.050, 1.700, .75])


def propeller(d=133.0, pitch_ratio=1.25, ear=.55, z=3, hub_d=30.0, hub_l=36.0, bore=8.0, t_root=.075, t_tip=.018,
              rake=6.0, skew=18.0, hand=1, camber=.028, t_scale=1.0, pitch_root=1.0, pitch_tip=1.0):
    """Right-handed when hand=1 (clockwise seen from astern, boat moving forward), left-handed when hand=-1.
    Axis is +x (forward), y to port, z up, so the front edge of the top blade is on the starboard side (-y) when hand=1."""
    R, hand = d / 2, -hand                            # below, +1 would sweep the front edge to port
    rr = np.array([hub_d / 2 * .80 / R, .30, .42, .55, .68, .78, .86, .92, .965, .995])
    wires = []
    for q in rr:
        r = q * R
        c = float(_K(max(q, .2))) * d * ear / z
        if q > .85:                                   # round the tip
            c *= np.sqrt(max(1 - ((q - .85) / .157) ** 2, .05))
        t = d * np.interp(q, [.15, 1.0], [t_root, t_tip]) * .62 * t_scale
        t = max(t, 1.6)
        s = foil(c, t, camber=camber * c, n=18)
        pf = np.interp(q, [.18, .45, .70, 1.0], [pitch_root, 1.0, 1.0, pitch_tip])   # radial pitch factor from the lattice optimisation
        phi = np.arctan2(pitch_ratio * pf * d, 2 * np.pi * r)
        sk = np.radians(skew) * q ** 2
        xc = s[:, 0] - c * .5
        # chord direction lies along the helix: axial = sin(phi), tangential = cos(phi); leading edge forward
        ax = -xc * np.sin(phi) + s[:, 1] * np.cos(phi) - np.tan(np.radians(rake)) * r
        tg = (-xc * np.cos(phi) - s[:, 1] * np.sin(phi)) * hand
        # planar section in the tangent plane at radius r (keeps loft caps planar), then rotate by skew
        ch = np.cos(-sk * hand), np.sin(-sk * hand)
        pts = np.c_[ax, tg * ch[0] + r * ch[1], -tg * ch[1] + r * ch[0]]
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeSpline([v(p) for p in pts[:18]]),
                                            cq.Edge.makeSpline([v(p) for p in pts[17:]]),
                                            cq.Edge.makeLine(v(pts[-1]), v(pts[0]))]))
    blade = cq.Solid.makeLoft(wires, False)
    hub = (cq.Workplane('YZ').circle(hub_d / 2).extrude(hub_l).translate((-hub_l * .62, 0, 0))
           )
    out = hub
    for i in range(z):
        out = out.union(cq.Workplane(obj=blade).rotate((0, 0, 0), (1, 0, 0), 360 / z * i))
    out = out.cut(cq.Workplane('YZ').circle(bore / 2).extrude(200, both=True))
    return out
