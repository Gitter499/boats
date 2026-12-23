"""Pump inlet and small parts on the inner side of the starboard hull (issue B11). Origin on the hull side, z = 0 at the keel datum, y away from the hull."""
from common import *

OFF, BORE, OD = 15., 10.5, 17.


def pickup():
    p = box(56, 4, 66, (0, 2, 83)).edges('|Y').fillet(6)
    p = p.union(cyl(OD, 114, (0, OFF, 6))).union(box(10, OFF, 60, (0, OFF / 2, 83)))
    for i in range(3):
        p = p.union(cq.Workplane('XY').circle(7.2).workplane(offset=-7).circle(6.2).loft().translate((0, OFF, 141 - 7 * i)))
    p = p.cut(cyl(BORE, 108, (0, OFF, 10))).cut(cyl(8.5, 60, (0, OFF, 100)))
    for i in range(9):                                   # 2 mm slots: strainer
        for a in range(3):
            p = p.cut(box(30, 5.2, 2, (0, 0, 0)).rotate((0, 0, 0), (0, 0, 1), 60 * a).translate((0, OFF, 13 + 3.6 * i)))
    return p


def lead_clip():
    """Holds the three leads of one thruster against the hull side."""
    p = box(26, 24, 3, (0, 0, 1.5), 4).union(cyl(17, 16, (0, -8, 9.5), 'y'))
    return p.cut(cyl(12, 60, (0, -30, 9.5), 'y')).cut(box(7.5, 60, 30, (0, 0, 26))).cut(box(60, 60, 20, (0, 0, -10)))


def parts():
    return [part('pump_pickup', pickup(), 1, 'glued with polyurethane sealant; hose clamp', 'PETG', 100, color=(.1, .4, .75), min_wall=1.5, note='Print standing. Clears the hull bottom: the inlet is about 20 mm above the keel line, 45 mm under water.'),
            part('lead_clip', lead_clip(), 16, 'glued with polyurethane sealant', 'PETG', 60, min_wall=2, color=(.32, .35, .39))]


if __name__ == '__main__':
    export(parts())
