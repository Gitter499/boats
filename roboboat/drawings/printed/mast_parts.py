"""Camera mast: head and feet for four legs of 16 mm tube (issue B5). Boat coordinates. Legs glued with epoxy and pinned with M4."""
from common import *

CX, _, CZ = P.CAM
TILT = -P.D['camera']['pitch_deg']
CAM_H = 32.                                             # lens axis above the head plate: half housing plus foot
ZT = CZ - CAM_H                                         # top of the head plate at the lens station
TOP = {'side': (CX - 13, 27., ZT - 24), 'brace': (CX + 15, 27., ZT - 24)}
FOOT = {'side': (CX - 13, P.RAIL_Y, P.ZD + 6), 'brace': (P.BRACE_X, P.RAIL_Y, P.ZD + 6)}
FIT, OD = P.TUBE + .3, P.TUBE + 8


def ends(k, s):
    a, b = (np.array(q, float) * [1, s, 1] for q in (FOOT[k], TOP[k]))
    return a, b


def tube(k, s):
    a, b = ends(k, s)
    u = (b - a) / np.linalg.norm(b - a)
    return rod(a + u * 4, b + u * 6, P.TUBE).cut(rod(a, b + u * 9, 12.6)), float(np.linalg.norm(b - a) + 2)


def head():
    h = box(66, 80, 8, (CX + 1, 0, ZT - 4), 8)
    core = box(56, 62, 22, (CX + 1, 0, ZT - 18), 6)
    h = h.union(core)
    for k in TOP:
        for s in (-1, 1):
            a, b = ends(k, s); u = (b - a) / np.linalg.norm(b - a)
            h = h.union(rod(b - u * 14, b + u * 10, OD))
    for k in TOP:
        for s in (-1, 1):
            a, b = ends(k, s); u = (b - a) / np.linalg.norm(b - a)
            h = h.cut(rod(b - u * 40, b + u * 6.5, FIT))
    h = h.cut(box(200, 200, 60, (CX, 0, ZT + 30)))
    for x in (-34, -14):                                # camera foot, screws from below between the sockets
        h = h.cut(cyl(CLR['M4'], 100, (CX + x + 24, 0, ZT - 60))).cut(cyl(9, 60, (CX + x + 24, 0, ZT - 68)))
    return h.cut(cyl(CLR['M4'], 300, (CX - 13, -150, ZT - 25), 'y')).cut(cyl(CLR['M4'], 300, (CX + 15, -150, ZT - 25), 'y'))


def wedge():
    """Between head and housing: gives the 5 degree nose-down tilt."""
    w = cq.Workplane('XZ').polyline([(-18, 0), (18, 0), (18, 3), (-18, 3 + 36 * np.tan(np.radians(TILT)))]).close().extrude(17, both=True)
    for x in (-10, 10):
        w = w.cut(cyl(CLR['M4'] + .3, 40, (x, 0, -5)))
    return w


def foot(k, s):
    a, b = ends(k, s); u = (b - a) / np.linalg.norm(b - a)
    x, y = a[0], a[1]
    zb = P.ZD
    hx = (-24, 24) if k == 'side' else (-34, 24)
    f = box(hx[1] - hx[0] + 16, 30, 6, (x + sum(hx) / 2, y - s * 5, zb + 3), 4)
    f = f.union(rod(a - u * 8, a + u * 34, OD)).cut(box(300, 300, 40, (x, y, zb - 20)))
    f = f.cut(rod(a + u * 2, a + u * 60, FIT))
    for h in hx:
        f = f.cut(cyl(CLR['M5'], 40, (x + h, y, zb - 5))).cut(cyl(11, 60, (x + h, y, zb + 6)))
    c = a + u * 20
    return f.cut(rod(c - np.array([0, 40, 0]) if k == 'brace' else c - np.array([40, 0, 0]), c + (np.array([0, 40, 0]) if k == 'brace' else np.array([40, 0, 0])), CLR['M4']))


def parts():
    f = '2 x M5 x 16 into rail T-nuts; 1 x M4 x 30 through the tube; epoxy'
    o = [part('mast_head', head(), 1, '2 x M4 x 30 up into the camera; 4 x M4 through the tubes; epoxy', infill=60, down=(0, 0, 1), color=(.32, .35, .39), min_wall=1.8),
         part('camera_wedge', wedge(), 1, 'none, clamped by the camera screws', infill=100, color=(.32, .35, .39))]
    for k in ('side', 'brace'):
        for s, n in ((1, 'port'), (-1, 'stbd')):
            o.append(part(f'mast_foot_{k}_{n}', foot(k, s), 1, f, infill=60, color=(.32, .35, .39)))
    return o


if __name__ == '__main__':
    print('cut tubes to', {k: round(tube(k, 1)[1]) for k in TOP}, 'mm')
    export(parts())
