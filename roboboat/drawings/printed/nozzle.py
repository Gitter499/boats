"""Water nozzle: pan base for a DS3218 servo, yoke with adjustable elevation, nozzle with 4 mm jet. Boat coordinates at the pan axis, z = 0 on the deck plate."""
from common import *

SV = dict(l=40.6, w=20.6, h=28., tab=55., hole=(49.5, 10.), shaft=10.)     # DS3218 body, tab height above the servo's bottom, shaft offset
JET, BARB = 4.0, 13.4                                    # 1/2 in ID hose
H0 = 34.                                                 # top of the base = servo tabs


def base():
    x0 = -SV['shaft']                                    # servo body centre; the shaft is on the pan axis
    b = box(66, 34, H0, (x0, 0, H0 / 2), 4).cut(box(SV['l'], SV['w'], 60, (x0, 0, H0 - SV['h'] + 30)))
    b = b.cut(box(20, 8, 12, (x0 - 30, 0, 14)))          # lead
    b = b.union(box(96, 34, 6, (x0, 0, 3), 6))
    for sx in (-1, 1):
        b = b.cut(cyl(CLR['M5'], 30, (x0 + sx * 40.5, 0, -5)))
        for sy in (-1, 1):
            b = b.cut(cyl(INS['M3'][0], INS['M3'][1], (x0 + sx * SV['hole'][0] / 2, sy * SV['hole'][1] / 2, H0 - INS['M3'][1])))
    return b


def yoke():
    z = H0 + 17                                          # horn face above the tabs: measure
    y = cyl(44, 5, (0, 0, z))
    for s in (-1, 1):
        y = y.union(box(18, 5, 46, (0, s * 13.6, z + 23), 0)).cut(cyl(CLR['M4'], 80, (0, -40, z + 36), 'y'))
    for a in range(4):
        y = y.cut(cyl(CLR['M3'], 20, (7 * np.cos(a * np.pi / 2), 7 * np.sin(a * np.pi / 2), z - 5)))
    return y.cut(cyl(6.5, 20, (0, 0, z - 5)))


def nozzle(elev=35.):
    n = cyl(22, 52, (-14, 0, 0), 'x').union(cq.Workplane('YZ').circle(11).workplane(offset=16).circle(5).loft().translate((38, 0, 0)))
    for i in range(3):
        n = n.union(cq.Workplane('YZ').circle(BARB / 2 - .9).workplane(offset=7).circle(BARB / 2 + .3).loft().translate((-35 + 7 * i, 0, 0)))
    n = n.cut(cyl(8, 24, (-36, 0, 0), 'x')).cut(cyl(9.5, 38, (-13, 0, 0), 'x')).cut(cq.Workplane('YZ').circle(4.75).workplane(offset=22).circle(JET / 2).loft().translate((23.9, 0, 0))).cut(cyl(JET, 20, (44, 0, 0), 'x'))
    n = n.union(cyl(14, 21.6, (0, -10.8, 14), 'y')).union(box(14, 21.6, 14, (0, 0, 7)).cut(cyl(20, 60, (-30, 0, 0), 'x')))
    n = n.cut(cyl(CLR['M4'], 80, (0, -40, 14), 'y'))
    return n.translate((0, 0, -14)).rotate((0, 0, 0), (0, 1, 0), -elev).translate((0, 0, H0 + 17 + 36))


def parts():
    c = (.1, .4, .75)
    return [part('nozzle_base', base(), 1, '2 x M5 x 16 to the plate; 4 x M3 inserts for the servo', color=c),
            part('nozzle_yoke', yoke(), 1, '4 x M3 x 8 into the metal servo horn; 1 x M4 x 40 with lock nut sets the elevation', infill=60, color=c, note='Horn hole circle 14 mm assumed.'),
            part('nozzle_jet', nozzle(0), 1, 'hose clamp', 'PETG', 100, down=(-1, 0, 0), color=c, min_wall=1.7, note='Print standing. Drill the jet to 4.0 mm. Elevation 20 to 50 degrees.')]


if __name__ == '__main__':
    export(parts())
