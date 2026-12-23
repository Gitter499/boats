"""Pad between hull and pylon, shaped to the hull bottom, toe angle built in (issue A2). Four different pads. Boat coordinates."""
import functools
from common import *
from pylon import SCREW

SIZE = (94., 60., 12.)                                  # length, width, corner radius
GAP = .5                                                # room for glue
SKIN = .8                                               # glass and fairing outside the foam


@functools.lru_cache(None)
def pad(i, s):
    import build
    x, y = P.TX[i], s * P.HS
    hull = build.hull(s * P.L.SEP / 2)
    a = box(SIZE[0], SIZE[1], 34, (0, 0, 17), SIZE[2])
    for px, py in SCREW:
        a = a.cut(cyl(INS['M3'][0], INS['M3'][1], (px, py, 0)))
    for px in (-13, 13):                                # two wood screws up into the plywood
        a = a.cut(cyl(4.6, 40, (px, 0, 0))).cut(cq.Workplane('XY').circle(4.6).workplane(offset=4).circle(2.3).loft().translate((px, 0, 0)))
    a = a.rotate((0, 0, 0), (0, 0, 1), P.toe(i, s)).translate((x, y, 0))
    return a.cut(cq.Workplane(obj=hull.translate(cq.Vector(0, 0, -GAP - SKIN))))


def parts():
    out = []
    for i, e in enumerate(('aft', 'fwd')):
        for s, n in ((1, 'port'), (-1, 'stbd')):
            out.append(part(f'pylon_pad_{e}_{n}', pad(i, s), 1, '4 x M3 heat-set inserts from below; 2 x no. 8 x 1-1/4 in stainless wood screws into the hardpoint; epoxy and flock',
                            infill=100, min_wall=2, note='Label it at once. Bottom face down. Edges run out thin against the hull: fill with epoxy.'))
    return out


if __name__ == '__main__':
    export(parts())
