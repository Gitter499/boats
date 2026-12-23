"""Thruster pylon: a solid block between the pad on the hull and the thruster (issues B3, B4). Origin on the thruster axis, x along the thrust.
MEASURE A THRUSTER FIRST: hole spacing and the shape of its mounting face are not on the vendor page."""
from common import *

M4_X, M4_Y = 30., 20.                                   # assumed from "20/30 spacing"
ROUND_FOOT = True                                       # True: duct is round where it bolts on. False: flat face
BASE = (78., 56., 8.)
SCREW = [(x, y) for x in (-29, 29) for y in (-18, 18)]  # M3 nylon, the parts that break in a knock


COLLAR = (4., 8.)                                       # how far the collar stands out where the strut meets the base, height


def pylon(hand=1):
    """In hull directions: base plate square to the hull, only the strut and the thruster holes are toed. hand +1: thrust axis turned TOE toward port, -1 toward starboard."""
    top, foot, zb = P.DROP, P.R_T, P.DROP - BASE[2]
    turn = lambda q: q.rotate((0, 0, 0), (0, 0, 1), hand * P.TOE)
    h = zb - foot + 6
    e, eh = COLLAR
    strut = box(50, 32, h + 1, (0, 0, zb + .5 - h / 2), 8)
    col = box(50 + 2 * e, 32 + 2 * e, eh, (0, 0, zb - eh / 2), 8 + e).faces('<Z').edges().chamfer(eh - .5, e - .3)
    p = turn(strut.union(col)).intersect(box(BASE[0], BASE[1], 200, (0, 0, zb - 90), 10)).union(box(*BASE, (0, 0, top - BASE[2] / 2), 10))
    p = p.cut(turn(cyl(2 * foot + .6, 200, (-100, 0, 0), 'x') if ROUND_FOOT else box(200, 200, 40, (0, 0, foot - 20))))
    for x, y in SCREW:
        p = p.cut(cyl(CLR['M3'], 40, (x, y, top - 30))).cut(cyl(6.6, 30, (x, y, zb - 30)))        # hole, room for the screw head
    for x in (-M4_X / 2, M4_X / 2):
        for y in (-M4_Y / 2, M4_Y / 2):
            p = p.cut(turn(cyl(CLR['M4'], 60, (x, y, top - 50)))).cut(turn(cyl(8.4, 5, (x, y, top - 4.6))))
    return p.cut(turn(cyl(4, 80, (0, -40, zb - 3.5), 'y')))            # safety cord


def parts():
    f = '4 x M4 x 20 stainless into the thruster; 4 x M3 x 12 NYLON into the pad'
    return [part('thruster_pylon_A', pylon(1), 3, f, 'PA6-CF', 100, down=(0, 0, 1), note='Forward starboard and aft port, one spare. Print solid, base down, filament dried. Measure a thruster before printing.'),
            part('thruster_pylon_B', pylon(-1), 2, f, 'PA6-CF', 100, down=(0, 0, 1), note='Forward port and aft starboard. Mirror image of A.')]


if __name__ == '__main__':
    export(parts())
