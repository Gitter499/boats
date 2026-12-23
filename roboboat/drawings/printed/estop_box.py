"""Red button and reset button in one box on the port end of the cross bar (issue B15). Boat coordinates."""
from common import *

X, ZB = P.BAR_X, P.ZD + 20
S_, H, W = 80., 74., 3.                                 # outside width, inside depth, wall
YC = P.BAR_L / 2 + 6 + S_ / 2


def body():
    z0 = ZB
    b = box(S_, S_, H + W, (X, YC, z0 + (H + W) / 2), 8).cut(box(S_ - 2 * W, S_ - 2 * W, H, (X, YC, z0 + H / 2 - .01), 5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = (X + sx * (S_ / 2 - 7.5), YC + sy * (S_ / 2 - 7.5))
            b = b.union(box(11, 11, 16, (*q, z0 + 8), 2)).cut(cyl(INS['M3'][0], INS['M3'][1], (*q, z0)))
    arm = box(26, 42, 7, (X, P.BAR_L / 2 + 6 + 2 - 21, z0 + 3.5)).union(
        cq.Workplane('YZ').polyline([(P.BAR_L / 2 + 8, z0 + 5), (P.BAR_L / 2 + 8, z0 + 40), (P.BAR_L / 2 - 6, z0 + 5)]).close().extrude(2, both=True).translate((X - 11, 0, 0))).union(
        cq.Workplane('YZ').polyline([(P.BAR_L / 2 + 8, z0 + 5), (P.BAR_L / 2 + 8, z0 + 40), (P.BAR_L / 2 - 6, z0 + 5)]).close().extrude(2, both=True).translate((X + 11, 0, 0)))
    b = b.union(arm)
    for y in (P.RAIL_Y, P.BAR_L / 2 - 25):                # the outer one goes on through bar and plate into the rail
        b = b.cut(cyl(CLR['M5'], 30, (X, y, z0 - 5)))
    b = b.cut(cyl(22.4, 20, (X, YC, z0 + H - 5)))
    b = b.cut(cyl(16.2, 20, (X, YC + S_ / 2 - 10, z0 + 42), 'y'))                          # reset button, seaward face
    return b.cut(cyl(16.2, 20, (X - S_ / 2 - 5, YC, z0 + 22), 'x'))                        # gland PG9, aft face, low


def lid():
    l = box(S_, S_, 3, (X, YC, ZB - 1.5), 8).union(box(S_ - 2 * W - .6, S_ - 2 * W - .6, 2, (X, YC, ZB + 1), 5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = (X + sx * (S_ / 2 - 7.5), YC + sy * (S_ / 2 - 7.5))
            l = l.cut(box(12.5, 12.5, 4, (*q, ZB + 2.0))).cut(cyl(CLR['M3'], 20, (*q, ZB - 8)))
    return l.cut(cyl(3, 20, (X + 20, YC, ZB - 8)))                                         # drain


def parts():
    return [part('estop_box', body(), 1, '4 x M3 inserts; 1 x M5 x 14 into the bar, 1 x M5 x 40 through the bar into the rail; PG9 gland', infill=60, down=(0, 0, 1), color=(.95, .8, .1), note='Print in yellow. Button hole 22.4, reset hole 16.2: measure both buttons.'),
            part('estop_lid', lid(), 1, '4 x M3 x 10', color=(.95, .8, .1), min_wall=2)]


if __name__ == '__main__':
    export(parts())
