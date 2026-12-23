"""Pod for two 11 mm piezo tubes 15 mm apart, side by side across the boat (issue B12). Origin on the hull bottom, x forward, z up. Software: elements at y = +/-7.5 mm."""
from common import *

GAP, TUBE_D, TUBE_H = 15., 11.6, 11.
L_, W_, T_ = 100., 40., 30.


def pod():
    foil = cq.Workplane('XY').spline([(L_ / 2, 0), (L_ / 4, W_ / 2 - 1), (-L_ / 8, W_ / 2 - 3), (-L_ / 2, 0)]).spline([(-L_ / 8, -W_ / 2 + 3), (L_ / 4, -W_ / 2 + 1), (L_ / 2, 0)], includeCurrent=True).close().extrude(-T_)
    p = foil.union(box(110, 54, 3, (0, 0, -1.5), 14))
    for s in (-1, 1):
        p = p.cut(cyl(TUBE_D, TUBE_H + 6, (14, s * GAP / 2, -T_ - 1)))                     # open below, potted
        p = p.cut(cyl(4.2, 30, (14, s * GAP / 2, -T_ + 4)))
    p = p.cut(box(60, 22, 6, (-6, 0, -5))).cut(box(60, 8, 6, (-50, 0, -5)))                # leads aft, potted
    return p


def parts():
    return [part('hydrophone_pod', pod(), 1, 'glued to the hull with polyurethane sealant; elements potted in polyurethane or epoxy', infill=100, down=(0, 0, 1), color=(.32, .35, .39), min_wall=2,
                 note='Tier 3 task. Port element on the left audio input. Shielded cable.')]


if __name__ == '__main__':
    export(parts())
