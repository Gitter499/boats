"""Posts on the cross bar: sockets, tie, GNSS and radio housing, light adapter (issues B6, B14, C7). Boat coordinates."""
from common import *

ZB = P.ZD + 20                                          # top of the cross bar
X, LY = P.BAR_X, P.LIGHT[1]
FIT, OD = P.TUBE + .3, P.TUBE + 8
LIGHT_Z, TIE_Z = 575., 540.


def socket(y):
    p = box(28, 66, 6, (X, y, ZB + 3), 4).union(cyl(OD, 44, (X, y, ZB)))
    p = p.cut(cyl(FIT, 60, (X, y, ZB + 3)))
    for d in (-24, 24):
        p = p.cut(cyl(CLR['M5'], 30, (X, y + d, ZB - 5)))
    return p.cut(cyl(CLR['M4'], 60, (X - 30, y, ZB + 28), 'x'))


def tie():
    """Joins both posts and carries the kill-link antenna."""
    p = box(14, LY, 12, (X, LY / 2, TIE_Z), 0)
    for y in (0, LY):
        p = p.union(cyl(OD + 2, 12, (X, y, TIE_Z - 6))).cut(cyl(FIT, 40, (X, y, TIE_Z - 20)))
        p = p.cut(cyl(3.0, 30, (X, y, TIE_Z), 'x'))
    return p.union(cyl(18, 5, (X, LY + 34, TIE_Z - 6))).union(box(14, 30, 5, (X, LY + 17, TIE_Z - 3.5))).cut(cyl(6.6, 40, (X, LY + 34, TIE_Z - 20))).cut(cyl(13, 20, (X, LY + 34, TIE_Z - 1)))


def gnss_base():
    z = P.GNSS_Z
    p = cyl(74, 22, (X, 0, z)).cut(cyl(68, 30, (X, 0, z + 3))).union(cyl(OD, 26, (X, 0, z - 25)))
    p = p.cut(cyl(FIT, 25, (X, 0, z - 25.5))).cut(cyl(8, 40, (X + 22, 0, z - 20)))
    for a in (45, 165, 285):
        q = (X + 29.8 * np.cos(np.radians(a)), 29.8 * np.sin(np.radians(a)))
        p = p.union(cyl(9.5, 19, (*q, z + 2))).cut(cyl(INS['M3'][0], 8, (*q, z + 21 - 7)))
    return p.cut(cyl(3.0, 60, (X - 30, 0, z - 14), 'x'))


def gnss_lid():
    z = P.GNSS_Z + 22
    p = cyl(78, 4, (X, 0, z)).faces('>Z').edges().fillet(1.5).union(cyl(78, 8, (X, 0, z - 7)).cut(cyl(74.6, 20, (X, 0, z - 14))))
    for a in (45, 165, 285):
        p = p.cut(cyl(CLR['M3'], 20, (X + 29.8 * np.cos(np.radians(a)), 29.8 * np.sin(np.radians(a)), z - 8)))
    return p


def light_adapter():
    z = LIGHT_Z
    p = cyl(60, 5, (X, LY, z)).union(cyl(OD, 28, (X, LY, z - 26))).cut(cyl(FIT, 26, (X, LY, z - 26.5))).cut(cyl(10, 40, (X, LY, z - 10)))
    for a in (0, 120, 240):                              # slots: the hole circle of the tower is not on the vendor page
        p = p.cut(cq.Workplane('XY').center(18, 0).slot2D(16, CLR['M4']).extrude(20).rotate((0, 0, 0), (0, 0, 1), a).translate((X, LY, z - 8)))
    return p.cut(cyl(3.0, 60, (X - 30, LY, z - 15), 'x'))


def parts():
    g = (.32, .35, .39)
    return [part('post_socket', socket(0), 2, '2 x M5 x 12 into the bar; 1 x M4 x 30; epoxy', infill=60, color=g),
            part('post_tie', tie(), 1, '2 x M3 x 12 self-cutting; SMA bulkhead for the antenna', infill=60, color=g),
            part('gnss_base', gnss_base(), 1, '3 x M3 inserts; 1 x M3 self-cutting into the tube', color=(.94, .95, .97), note='Socket down on a brim, support under the disc.', min_wall=2),
            part('gnss_lid', gnss_lid(), 1, '3 x M3 x 10; bead of silicone in the lip', color=(.94, .95, .97), down=(0, 0, 1), min_wall=1.6),
            part('light_adapter', light_adapter(), 1, '3 x M4 for the tower; seal the base with silicone', color=g, down=(0, 0, 1))]


if __name__ == '__main__':
    export(parts())
