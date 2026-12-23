"""Corner block that stops a case sliding. A 25 mm cam strap over the lid holds it down. Origin on the inside corner of the block, case toward -x -y."""
from common import *


def corner(r, y_edge):
    """r: corner radius of the case. y_edge: half width of the case; the bolt must land on the rail slot at y = RAIL_Y."""
    yb = P.RAIL_Y - y_edge                               # bolt line measured from the case side
    out = min(P.PLATE_W / 2 - y_edge, 12.)               # stay on the plate
    a = cq.Workplane('XY').box(64, 40 + out, 34).edges('|Z').fillet(4).translate((-4, (out - 40) / 2, 17))
    a = a.cut(box(80, 80, 60, (-40, -40, 20)).edges('|Z and >X and >Y').fillet(r))       # the case itself
    a = a.cut(box(60, 90, 60, (36, 0, 38)))                                               # tab for the bolt
    a = a.cut(cq.Workplane('XY').slot2D(16, CLR['M5']).extrude(20).translate((17, yb, -1)))
    return a


def parts():
    f = '1 x M5 x 14, washer, T-nut in the rail'
    a, b = corner(18, P.C['case']['w_mm'] / 2), corner(8, P.C['battery_box']['w_mm'] / 2)
    m = lambda s: s.mirror('XZ')
    return [part('case_corner_computer_L', a, 2, f, 'PETG', 50), part('case_corner_computer_R', m(a), 2, f, 'PETG', 50),
            part('case_corner_battery_L', b, 2, f, 'PETG', 50, min_wall=2.4), part('case_corner_battery_R', m(b), 2, f, 'PETG', 50, min_wall=2.4)]


if __name__ == '__main__':
    export(parts())
