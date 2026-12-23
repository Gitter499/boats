"""Thruster pylon: a solid block between the pad on the hull and the thruster (issues B3, B4). Origin on the thruster axis, x along the thrust.
MEASURE A THRUSTER FIRST: hole spacing and the shape of its mounting face are not on the vendor page."""
from common import *

M4_X, M4_Y = 30., 20.                                   # assumed from "20/30 spacing"
ROUND_FOOT = True                                       # True: duct is round where it bolts on. False: flat face
BASE = (78., 56., 8.)
SCREW = [(x, y) for x in (-29, 29) for y in (-18, 18)]  # M3 nylon, the parts that break in a knock


def pylon():
    top, foot = P.DROP, P.R_T
    p = box(*BASE, (0, 0, top - BASE[2] / 2), 10)
    h = top - BASE[2] - foot + 6
    p = p.union(box(50, 32, h + 1, (0, 0, top - BASE[2] + .5 - h / 2), 8))
    if ROUND_FOOT:
        p = p.cut(cyl(2 * foot + .6, 200, (-100, 0, 0), 'x'))
    else:
        p = p.cut(box(200, 200, 40, (0, 0, foot - 20)))
    for x, y in SCREW:
        p = p.cut(cyl(CLR['M3'], 40, (x, y, top - 30)))
    for x in (-M4_X / 2, M4_X / 2):
        for y in (-M4_Y / 2, M4_Y / 2):
            p = p.cut(cyl(CLR['M4'], 60, (x, y, top - 50))).cut(cyl(8.4, 5, (x, y, top - 4.6)))
    return p.cut(cyl(4, 80, (0, -40, top - BASE[2] - 3.5), 'y'))      # safety cord


def parts():
    return [part('thruster_pylon', pylon(), 5, '4 x M4 x 20 stainless into the thruster; 4 x M3 x 12 NYLON into the pad', infill=100, down=(0, 0, 1),
                 note='Print solid, base down. One spare. Measure a thruster before printing four.')]


if __name__ == '__main__':
    export(parts())
