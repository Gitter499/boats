"""OPTIONAL grille over the thruster intake, to keep weed, rope and fingers out. Not part of the boat. The nylon duct already shrouds the propeller.
MEASURE A DELIVERED THRUSTER FIRST and set the sizes below. A grille costs thrust: how much is to be measured (bollard pull with and without)."""
from common import *

DUCT_OD = 97.                                           # outside of the duct at the intake: MEASURE
DUCT_LIP = 8.                                           # straight length of duct the ring can grip: MEASURE
CLEAR = .4                                              # gap on the diameter for the fit
WALL = 3.
BAR, PITCH, DEPTH = 2.4, 14.4, 5.                       # bar thickness, bar spacing, bar depth along the flow: 12 mm openings
STAND = 6.                                              # bars stand this far ahead of the duct edge: MEASURE that nothing touches


def grille():
    d = DUCT_OD + CLEAR
    h = DUCT_LIP + STAND + DEPTH
    g = cyl(d + 2 * WALL, h).cut(cyl(d, DUCT_LIP + .01, (0, 0, h - DUCT_LIP))).cut(cyl(d - 6, h + 2, (0, 0, -1)))
    n = int((d / 2) // PITCH)
    bars = None
    for k in range(-n, n + 1):
        b = box(d + WALL, BAR, DEPTH, (0, k * PITCH, DEPTH / 2))
        bars = b if bars is None else bars.union(b)
    bars = bars.union(box(BAR, d + WALL, DEPTH, (0, 0, DEPTH / 2))).intersect(cyl(d + WALL, DEPTH))
    g = g.union(bars)
    for a in (0, 120, 240):
        g = g.cut(cyl(2.6, 20, (d / 2 - 6, 0, h - DUCT_LIP / 2), 'x').rotate((0, 0, 0), (0, 0, 1), a + 30))
    return g


def parts():
    return [part('intake_grille', grille(), 4, '3 x M3 x 6 stainless each, tips clear of the propeller', 'PETG', 100, min_wall=2.2,
                 note='OPTIONAL. Print none before a delivered thruster is measured. Turn the propeller by hand after fitting.')]


if __name__ == '__main__':
    export(parts())
