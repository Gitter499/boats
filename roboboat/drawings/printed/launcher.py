"""Ball launcher: three spring barrels, one cam shaft on one servo (issue B10). Local frame: u along the barrels, v across (to port), w up from the barrel axis.
The plunger is pulled back by hand until its tooth drops behind the cam shaft. The shaft has one flat per barrel at 60, 150 and 240 degrees; when a flat faces
the tooth, the tooth passes and latex tube pulls the plunger forward. Range has not been measured."""
from common import *

ID, WL, LB, PITCH, CAP = 60., 2.6, 130., 66., 5.        # ball is 57 mm
ELEV = 35.
SHAFT_D, FLAT, BITE = 20., 4.8, 4.                      # flat deeper than the tooth bites
U_SHAFT, W_SHAFT = -18., -10. - 6.                      # shaft centre behind the barrels and below the rod
VS = (-PITCH, 0., PITCH)
ANG = (60., 150., 240.)
TIP_H = 24.                                             # height of the barrel mouth floor above the plate, aft lower edge


def barrels():
    b = None
    for v in VS:
        q = cyl(ID + 2 * WL, LB + CAP, (-CAP, v, 0), 'x')
        b = q if b is None else b.union(q)
    b = b.union(box(LB + CAP, 2 * PITCH, 14, ((LB - CAP) / 2, 0, -12)))
    for v in VS:
        b = b.cut(cyl(ID, LB + 1, (0, v, 0), 'x')).cut(cyl(12.4, 30, (-20, v, 0), 'x')).cut(box(20, 7, 14, (-5, v, -8)))   # rod and tooth pass the cap
        b = b.cut(box(56, 9, 12, (36, v, ID / 2 + 1)))                                     # slot, its end stops the plunger for the plunger's ear, top only
        b = b.union(cyl(7, 9, (LB - 12, v, ID / 2 + 1))).union(cyl(11, 2.5, (LB - 12, v, ID / 2 + 9)))                     # peg for the latex loop
    for s in (-1, 1):                                    # side rails for the stands
        b = b.union(box(110, 8, 22, (70, s * (PITCH + ID / 2 + WL + 2), 0)))
        for u in (35, 105):
            b = b.cut(cyl(INS['M4'][0], INS['M4'][1], (u, s * (PITCH + ID / 2 + WL + 6) - (INS['M4'][1] if s > 0 else 0), 0), 'y'))
    return b


def plunger():
    """Origin at the back of the disc. Cocked: disc at u = 14, tooth against the back of the shaft at u = -26. Stroke 44 mm."""
    p = cyl(ID - 1.6, 6, axis='x').union(cyl(10, 66, (-66, 0, 0), 'x')).union(box(14, 6, 10 - 3, (-47, 0, -6.5)))
    p = p.union(box(6, 7.4, 20, (3, 0, ID / 2 + 4))).union(box(12, 7.4, 5, (0, 0, ID / 2 + 11.5)))
    return p.cut(cyl(4, 30, (-60, -15, 0), 'y'))         # cord to pull it back


def shaft():
    ln = 2 * PITCH + 60
    s = cyl(SHAFT_D, ln, (0, -ln / 2, 0), 'y').union(cyl(12, 14, (0, -ln / 2 - 14, 0), 'y'))
    for v, a in zip(VS, ANG):
        s = s.cut(box(40, 14, 20, (0, v, SHAFT_D / 2 - FLAT + 10)).rotate((0, 0, 0), (0, 1, 0), a))
    for i in range(4):                                   # metal horn on the port end
        s = s.cut(cyl(2.5, 10, (7 * np.cos(i * np.pi / 2), ln / 2 - 10, 7 * np.sin(i * np.pi / 2)), 'y'))
    return s.cut(cyl(6.5, 8, (0, ln / 2 - 8, 0), 'y'))


Z0 = 66.                                                # barrel axis at u = 0 above the deck plate


def to_deck(p):
    return p.rotate((0, 0, 0), (0, 1, 0), -ELEV).translate((P.LAUNCH[0] + 36, P.LAUNCH[1], P.ZD + Z0))


def stand(s):
    """Side plate in deck coordinates before the shift: x aft edge at the shaft."""
    c, d = np.cos(np.radians(ELEV)), np.sin(np.radians(ELEV))
    pt = lambda u, w: (u * c - w * d, u * d + w * c)
    v0 = PITCH + ID / 2 + WL + 6 + (0 if s > 0 else 0)
    sx, sz = pt(U_SHAFT, W_SHAFT)
    a, b = pt(122, 11), pt(122, -11)
    o = cq.Workplane('XZ').polyline([(sx - 16, -Z0), (b[0], -Z0), b, a, pt(15, 11), (sx - 16, sz + 16)]).close().extrude(-5)
    o = o.union(box(b[0] - sx + 16, 20, 5, ((b[0] + sx - 16) / 2, 10, -Z0 + 2.5)))
    for u in (35, 105):
        q = pt(u, 0); o = o.cut(cyl(CLR['M4'], 30, (q[0], -10, q[1]), 'y'))
    o = o.cut(cyl(SHAFT_D + .6 if s > 0 else 12.6, 30, (sx, -10, sz), 'y'))
    for x in (sx + 2, b[0] - 16):
        o = o.cut(cyl(CLR['M5'], 30, (x, 12, -Z0 - 5)))
    o = o.cut(cq.Workplane('XZ').polyline([(sx + 34, -Z0 + 12), (b[0] - 12, -Z0 + 12), (b[0] - 12, b[1] - 16)]).close().extrude(-20).translate((0, -5, 0)))
    if s > 0:                                            # servo bolts to four posts outside the port stand
        for px in (-24.75, 24.75):
            for pz in (-5, 5):
                o = o.union(cyl(9, 24, (sx + 10 + px, 0, sz + pz), 'y'))
        o = o.union(box(9, 24, 14, (sx + 10 - 24.75, 12, sz))).union(box(9, 24, 14, (sx + 10 + 24.75, 12, sz)))
        for px in (-24.75, 24.75):
            for pz in (-5, 5):
                o = o.cut(cyl(INS['M3'][0], INS['M3'][1], (sx + 10 + px, 24 - INS['M3'][1], sz + pz), 'y'))
    o = o.translate((0, v0, 0))
    return o if s > 0 else o.mirror('XZ')


def parts():
    f = 'latex tube loop from peg to ear'
    return [part('launcher_barrels', barrels(), 1, '4 x M4 inserts; ' + f, infill=30, down=(-1, 0, 0), min_wall=2.4, note='Print standing on the closed end, with a brim.'),
            part('launcher_plunger', plunger(), 3, f, 'PETG', 80, down=(0, 1, 0), min_wall=2, note='Print on its side, support under the disc.'),
            part('launcher_shaft', shaft(), 1, '4 x M2.5 into the servo horn', 'PETG', 100, down=(0, 1, 0), min_wall=1.7, note='Print standing, or turn it from 20 mm rod.'),
            part('launcher_stand_port', stand(1), 1, '2 x M4 x 14; 2 x M5 x 16; 4 x M3 inserts for the servo', infill=50, down=(0, -1, 0)),
            part('launcher_stand_stbd', stand(-1), 1, '2 x M4 x 14; 2 x M5 x 16', infill=50, down=(0, 1, 0))]


if __name__ == '__main__':
    export(parts())
