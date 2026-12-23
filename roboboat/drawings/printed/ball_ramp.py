"""Ball ramp: an open trough for three racquetballs in single file, sloping down to the bow. One servo gate lets one ball roll out at a time.
Gravity only: no tube, no spring, no stored energy (issue B10). Boat coordinates. The path is that of the ball centre, from roboboat/design.yaml, layout.ball_ramp."""
from common import *
from build import ramp_path, ramp_profile

R_ = P.Y['ball_ramp']
LIP, BALL = [float(q) for q in R_['lip']], 57.
YR = LIP[1]
RI, T, WALL_UP = 32., 2.4, 10.                          # trough radius, wall, height of the side walls above the ball centre
GAP = .3
G = 9.81


def reach(loss=0.):
    """Estimate: a racquetball is a hollow shell (I = 2/3 m r2). Rolling without slip, 3/5 of the drop goes into forward speed. loss: share of the speed lost. -> speed m/s, x of landing, m ahead of the bow, s"""
    v = (1 - loss) * np.sqrt(1.2 * G * R_['drop'] / 1000)
    h = (LIP[2] - BALL / 2 - P.WL) / 1000
    t = np.sqrt(2 * h / G)
    return dict(speed_m_s=round(float(v), 2), release_height_m=round((LIP[2] - P.WL) / 1000, 3), fall_m=round(h, 3), lands_x_m=round(LIP[0] / 1000 + float(v * t), 3),
                ahead_of_bow_m=round((LIP[0] - P.LOA) / 1000 + float(v * t), 3), ahead_of_lip_m=round(float(v * t), 3))


PTS = ramp_path()                                       # (x, z) of the ball centre, from the back of the queue to the lip
S_ = np.r_[0, np.cumsum(np.hypot(*np.diff(PTS, axis=0).T))]
GATE_S = float(S_[-1] - ramp_path(length=True))         # where ball 1 waits


def at(s):
    x, z = (np.interp(s, S_, PTS[:, i]) for i in (0, 1))
    i = int(np.clip(np.searchsorted(S_, s) - 1, 0, len(PTS) - 2))
    d = PTS[i + 1] - PTS[i]
    return np.array([x, z]), d / np.hypot(*d)


def trough(a, b, ri=RI, t=T, up=WALL_UP):
    """Piece of the trough between two distances along the path."""
    ss = np.unique(np.r_[a, S_[(S_ > a + 1) & (S_ < b - 1)], b])
    secs = []
    for s in ss:
        c, d = at(s)
        n = np.array([-d[1], d[0]])
        secs.append([(c[0] + n[0] * w, YR + v, c[1] + n[1] * w) for v, w in ramp_profile(ri, t, up)])
    from util import loft_sections
    return cq.Workplane(obj=loft_sections(secs))


def local(shape, s):
    """Put a shape drawn with u along the path, v to port, w up from the ball centre at distance s."""
    c, d = at(s)
    return shape.rotate((0, 0, 0), (0, 1, 0), -float(np.degrees(np.arctan2(d[1], d[0])))).translate((c[0], YR, c[1]))


L_ALL = float(S_[-1])
N_SEG = int(np.ceil(L_ALL / 215))
CUTS = [L_ALL * i / N_SEG for i in range(N_SEG + 1)]
RIB = RI + T
PIV = (-28.5, 50.)                                      # gate shaft, above the gap between ball 1 and ball 2 (u, w)
SUP = (1300., 1590.)                                    # x of the two supports


def flange(s, side):
    """Half of a bolted joint, 5 mm thick, on the given side of the cut."""
    f = box(5, 2 * RIB + 26, 22, (side * 2.5, 0, -8)).cut(cyl(2 * RI, 40, (-20, 0, 32 - BALL / 2), 'x')).cut(box(40, 2 * RI, 60, (0, 0, 32 - BALL / 2 + 30)))
    for v in (-1, 1): f = f.cut(cyl(CLR['M4'], 40, (-20, v * (RIB + 7.5), -8), 'x'))
    return local(f, s)


def lug(x):
    """Flat ears under the trough for a support, at the piece that carries station x."""
    s = float(np.interp(x, PTS[:, 0], S_))
    e = box(30, 26, 14, (0, 0, -BALL / 2 - T - 5)).cut(cyl(2 * RI, 60, (-30, 0, 32 - BALL / 2), 'x')).cut(cyl(CLR['M4'], 60, (0, -30, -BALL / 2 - T - 6), 'y'))
    return local(e, s), s


def segment(i):
    a, b = CUTS[i], CUTS[i + 1]
    q = trough(a, b)
    if i: q = q.union(flange(a, 1))
    if i < N_SEG - 1: q = q.union(flange(b, -1))
    if i == 0:                                          # back stop
        q = q.union(local(box(3, 2 * RI + 2, 34, (1.5, 0, -7)).cut(box(20, 200, 40, (0, 0, -BALL / 2 - T - 20 + 1))), 0))
    for x in SUP:
        e, s = lug(x)
        if a < s < b: q = q.union(e)
    if a < GATE_S < b:                                  # cheeks: servo on port, bearing on starboard
        for v in (-1, 1):
            k = box(66 if v > 0 else 22, 5, 44, (PIV[0] + (10 if v > 0 else 0), v * (RIB + 1.5), PIV[1] - 18))
            if v > 0:
                k = k.cut(box(41, 20, 20.6, (PIV[0] + 10, v * RIB, PIV[1])))
                for u in (-24.75, 24.75):
                    for w in (-5, 5): k = k.cut(cyl(2.6, 30, (PIV[0] + 10 + u, v * RIB - 15, PIV[1] + w), 'y'))
            else:
                k = k.cut(cyl(CLR['M4'], 30, (PIV[0], v * RIB - 15, PIV[1]), 'y'))
            q = q.union(local(k, GATE_S))
    return q


SWING = 58.                                             # servo travel between HOLD (0) and RELEASE
REAR = 36.                                              # length of the rear finger


def fingers():
    """Outlines (u, w) of the gate in HOLD, relative to the shaft: front finger down in front of ball 1, rear finger lifted above ball 2."""
    t = np.radians(SWING)
    rot = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])                       # RELEASE -> HOLD turns the rear finger up and back
    front = np.array([(0, -4), (54.5, -4), (54.5, -40), (59, -40), (59, 4), (0, 4)], float)
    rear = np.array([(-2.2, 0), (-2.2, -REAR), (2.2, -REAR), (2.2, 0)], float) @ rot.T
    return front, rear


def rocker(turn=0.):
    r = cyl(20, 40, (0, -20, 0), 'y')
    for q in fingers():
        r = r.union(cq.Workplane('XZ').polyline([tuple(map(float, k)) for k in q]).close().extrude(12, both=True))
    r = r.cut(cyl(4.2, 16, (0, -21, 0), 'y')).cut(cyl(6.5, 8, (0, 13, 0), 'y'))
    for a in range(4): r = r.cut(cyl(2.0, 9, (7 * np.cos(a * np.pi / 2), 12, 7 * np.sin(a * np.pi / 2)), 'y'))
    return r.rotate((0, 0, 0), (0, 1, 0), -turn)


def gate_check(n=59):
    """Smallest free opening through the whole swing: at every angle at least one finger must stand lower than a ball can pass. -> worst (lowest) tip height [mm above ball centre]"""
    worst = -99.
    for a in np.radians(np.linspace(0, SWING, n)):
        m = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        f, k = (q @ m.T + PIV for q in fingers())
        worst = max(worst, min(f[:, 1].min(), k[:, 1].min()))
    return round(float(worst), 1)


def rocker_at(turn=0.):
    return local(rocker(turn).translate((PIV[0], 0, PIV[1])), GATE_S)


def support(x):
    """(tube, head, foot) of the leaning post from the rail to the trough."""
    e, s = lug(x)
    c, d = at(s); n = np.array([-d[1], d[0]])
    p = c + n * (-BALL / 2 - T - 6)
    top = np.array([p[0], YR, p[1] - 4]); bot = np.array([p[0], P.RAIL_Y, P.ZD + 6])
    u = (top - bot) / np.linalg.norm(top - bot)
    od = P.TUBE + 8
    head = rod(top - u * 44, top - u * 12, od).union(cq.Workplane('XY').box(24, 38, 26).translate((p[0], YR, p[1] - 5)))
    head = head.cut(local(box(60, 26.8, 80, (0, 0, -BALL / 2 - T + 25)), s)).cut(local(cyl(2 * RIB + 1, 200, (-100, 0, 32 - BALL / 2), 'x'), s)).cut(rod(top - u * 60, top - u * 20, P.TUBE + .3)).cut(cyl(CLR['M4'], 80, (p[0], YR - 40, p[1]), 'y'))
    head = head.cut(rod(top - u * 32 - np.array([30, 0, 0]), top - u * 32 + np.array([30, 0, 0]), CLR['M4']))
    foot = box(64, 30, 6, (p[0], P.RAIL_Y - 5, P.ZD + 3), 4).union(rod(bot - u * 8, bot + u * 34, od)).cut(box(300, 300, 40, (p[0], P.RAIL_Y, P.ZD - 20)))
    foot = foot.cut(rod(bot + u * 2, bot + u * 80, P.TUBE + .3))
    for h in (-24, 24): foot = foot.cut(cyl(CLR['M5'], 40, (p[0] + h, P.RAIL_Y, P.ZD - 5))).cut(cyl(11, 60, (p[0] + h, P.RAIL_Y, P.ZD + 6)))
    foot = foot.cut(rod(bot + u * 22 - np.array([30, 0, 0]), bot + u * 22 + np.array([30, 0, 0]), CLR['M4']))
    a, b = bot + u * 3, top - u * 21
    return rod(a, b, P.TUBE).cut(rod(a - u, b + u, 12.6)), head, foot, float(np.linalg.norm(b - a))


def balls():
    return [at(GATE_S - BALL * i)[0] for i in range(3)]


def parts():
    g = (.95, .72, .12); d = (.32, .35, .39)
    f = '2 x M4 x 16 and nuts at each joint'
    o = []
    for i in range(N_SEG):
        _, t = at((CUTS[i] + CUTS[i + 1]) / 2)
        c0, _ = at(CUTS[i]); c1, _ = at(CUTS[i + 1]); t = (c1 - c0) / np.hypot(*(c1 - c0))
        down = (-t[0], 0, -t[1]) if i == 0 else (t[0], 0, t[1]) if i == N_SEG - 1 else (-t[0], 0, -t[1])
        o.append(part(f'ball_ramp_trough_{i + 1}', segment(i), 1, f + ('; 4 x M3 x 10 self-cutting for the servo; 1 x M4 x 25' if CUTS[i] < GATE_S < CUTS[i + 1] else ''), infill=60, down=down, color=g, min_wall=2,
                      note='Print standing on its end with a brim. Sand the inside smooth. ' + ('Aft end.' if i == 0 else 'Bow end.' if i == N_SEG - 1 else '')))
    o.append(part('ball_ramp_gate', rocker(), 1, '4 x M2.5 into the servo horn, 1 x M4 x 25 as pivot', 'PETG', 80, down=(0, 1, 0), color=(.85, .1, .12), min_wall=2, note='Horn hole circle 14 mm assumed.'))
    for k, x in zip(('aft', 'fwd'), SUP):
        _, h, ft, _ = support(x)
        o.append(part(f'ball_ramp_head_{k}', h, 1, '1 x M4 x 45 through the trough, 1 x M4 x 30 through the tube', infill=60, color=d, min_wall=2, note='Support inside the fork.'))
        o.append(part(f'ball_ramp_foot_{k}', ft, 1, '2 x M5 x 16 into rail T-nuts; 1 x M4 x 30', infill=60, color=d))
    return o


if __name__ == '__main__':
    print('estimate, no losses:', reach()); print('estimate, 20 % of the speed lost:', reach(.2))
    print('gate: lowest finger tip never above', gate_check(), 'mm over the ball centre; a ball passes only above', BALL / 2)
    print('tubes', [round(support(x)[3]) for x in SUP], 'mm; top of the highest ball z', round(max(b[1] for b in balls()) + BALL / 2), 'segments', N_SEG, 'path', round(L_ALL))
    export(parts())
