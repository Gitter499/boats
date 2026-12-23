"""Camera housing, bezel and hood (issue B13). Origin on the lens axis at the front face of the body, x forward, z up.
MEASURE THE CAMERA FIRST: board size, hole spacing and lens length are assumed. The 5 degree tilt is in the mast head, not here."""
from common import *

BOARD, HOLES, LENS_OUT = 38., 34., 22.                  # square board, M2 hole spacing, board face to lens tip
IN, WALL, DEEP = (50., 46.), 3., 44.                    # inside width, height, depth
WIN = 3.                                                # polycarbonate window thickness
HFOV, VFOV = 85., 60.                                   # full sensor, seller's figure and 16:10 ratio
OW, OH = IN[0] + 2 * WALL, IN[1] + 2 * WALL
EARS = [(y, z) for y in (-OW / 2 - 3, OW / 2 + 3) for z in (-15, 15)]


def ears(x0, l, hole):
    e = None
    for y, z in EARS:
        q = box(l, 11, 11, (x0 + l / 2, y - np.sign(y) * 1.5, z)).edges('|X').fillet(2)
        e = q if e is None else e.union(q)
    return e, [(y + np.sign(y) * .2, z) for y, z in EARS]


def body():
    b = box(DEEP + WALL, OW, OH, (-(DEEP + WALL) / 2, 0, 0)).edges('|X').fillet(4)
    e, pts = ears(-14, 14, 0)
    b = b.union(e)
    b = b.cut(box(DEEP, IN[0], IN[1], (-DEEP / 2, 0, 0)))
    for y in (-HOLES / 2, HOLES / 2):                   # posts for the board
        for z in (-HOLES / 2, HOLES / 2):
            b = b.union(cyl(6, DEEP - LENS_OUT - 2, (-DEEP, y, z), 'x')).cut(cyl(1.7, 9, (-LENS_OUT - 2 - 9 + .1, y, z), 'x'))
    for y, z in pts:
        b = b.cut(cyl(INS['M3'][0], INS['M3'][1], (-INS['M3'][1], y, z), 'x'))
    b = b.cut(box(20, 17, 9, (-DEEP, 0, 0)).edges('|X').fillet(3))                       # USB plug passes, then the split plug goes in
    b = b.union(box(30, 34, 6, (-24, 0, -OH / 2 - 3 + .01)))                              # foot
    for x in (-34, -14):
        b = b.cut(cyl(INS['M4'][0], INS['M4'][1], (x, 0, -OH / 2 - 6)))
    return b


def bezel():
    t = 4 + WIN
    b = box(t, OW, OH, (t / 2, 0, 0)).edges('|X').fillet(4)
    e, pts = ears(0, 5, 0)
    b = b.union(e).cut(box(WIN + .3, IN[0] + .4, IN[1] + .4, ((WIN + .3) / 2 - .01, 0, 0)))
    w = [2 * ((LENS_OUT - LENS_OUT + 2 + WIN + 4) * np.tan(np.radians(a / 2)) + 9) for a in (HFOV, VFOV)]
    b = b.cut(box(40, min(w[0], IN[0] - 8), min(w[1], IN[1] - 8), (0, 0, 0)).edges('|X').fillet(3))
    for y, z in pts:
        b = b.cut(cyl(CLR['M3'], 30, (-5, y, z), 'x'))
    return b


HOOD_L = 30.


def hood():
    """Slides over the bezel, held by two M3 screws. Keeps sun and spray off the window."""
    a = box(HOOD_L + 14, OW + 5.2, OH + 5.2, ((HOOD_L + 14) / 2 - 7, 0, 0)).edges('|X').fillet(5.5)
    a = a.cut(box(200, OW + .4, OH + .4, (0, 0, 0)).edges('|X').fillet(4))
    a = a.cut(box(200, 200, 60, (0, 0, -30 - OH / 2 + 14)))                               # open below
    side = cq.Workplane('XZ').polyline([(9, -60), (60, -60), (60, 20), (HOOD_L + 7, OH / 2 - 2), (9, -4)]).close().extrude(100, both=True)
    a = a.cut(side)
    for y, z in EARS:
        a = a.cut(box(17, 14, 13, (-2.4, y, z)))
    return a.cut(cyl(CLR['M3'], 200, (3, -100, 0), 'y'))


def fov_ok():
    """The hood must stay outside the picture: angle from the lens tip (2 mm behind the window) to the front edge of the roof."""
    a = np.degrees(np.arctan((OH / 2 + .2) / (HOOD_L + 7 + 2)))
    return round(float(a), 1), VFOV / 2


def plug():
    p = box(8, 16.6, 8.6, (0, 0, 0)).edges('|X').fillet(3).union(box(3, 24, 16, (5.4, 0, 0)).edges('|X').fillet(3))
    return p.cut(cyl(4.6, 60, (-30, 0, 0), 'x')).cut(box(60, 40, .6, (0, 0, 0)))


def parts():
    f = '4 x M3 x 16 through the bezel; window sealed with silicone'
    return [part('camera_body', body(), 1, '4 x M3 inserts, 2 x M4 inserts, 4 x M2 x 6 for the board', down=(-1, 0, 0), color=(.12, .13, .15), min_wall=1.5),
            part('camera_bezel', bezel(), 1, f, down=(1, 0, 0), color=(.2, .22, .25), min_wall=2.2),
            part('camera_hood', hood(), 1, '2 x M3 x 8 into the bezel edge, self-cutting', down=(-1, 0, 0), color=(.12, .13, .15), note='Paint matt black inside.', min_wall=2.2),
            part('camera_cable_plug', plug(), 2, 'silicone', 'PETG', down=(1, 0, 0), min_wall=1.5, note='Print two: one for the camera, one for the computer case.')]


if __name__ == '__main__':
    print('hood edge at', *fov_ok(), 'deg (edge, half picture angle)')
    export(parts())
