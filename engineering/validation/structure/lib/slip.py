"""Bolted T-slot joint, rail on top of a crossbeam, held by corner brackets: factor on a load at which the first bracket leg slips.
Brackets, rail and beam are stiff; every leg touches its bar at four points on contact springs under the bolt preload. The load is shared by stiffness, and a leg slips when the friction it needs passes friction x (preload + change in pressure).
A limit analysis (free choice of pressure) gave up to 30 % more and is not used. Rail and beam only push on each other, without friction. T-nuts against the slot walls are not counted.
Origin in the middle of the rail over the middle of the beam, x along the rail, y along the beam, z up. N, mm."""
import numpy as np

MU, PRE = .15, 3700.                                                            # friction and preload of an M5 at 4.5 N m (handbook-type values)
PAD = 8.                                                                        # half side of the square a leg presses on [mm]
KN, KT = 1., .8                                                                 # contact stiffness, normal and sideways: only the ratio counts


def legs(n):
    """(middle of the leg = bolt, normal from bar to bracket, which bar) for each of n brackets: two beside the rail, the third under the rail against the front of the beam, the fourth the same behind the beam."""
    b = [[((0, t * 20., -10.), (0, 0, 1.), 'beam'), ((0, t * 10., 0.), (0, float(t), 0), 'rail')] for t in (1, -1)]
    for t in (1., -1.)[:n - 2]:
        b.append([((t * 20., 0, -10.), (0, 0, -1.), 'rail'), ((t * 10., 0, -20.), (t, 0, 0), 'beam')])
    return b


def G_(r):
    """Movement of point r from the six movements of a stiff body."""
    x, y, z = r
    return np.array([[1, 0, 0, 0, z, -y], [0, 1, 0, -z, 0, x], [0, 0, 1, y, -x, 0.]])


def margin(F, M, n_br=2, mu=MU, pre=PRE, detail=False):
    B = legs(n_br)
    nb = len(B); n6 = 6 * (nb + 1); K0 = np.zeros((n6, n6)); pts = []
    for k, br in enumerate(B):
        for j, (at, n, bar) in enumerate(br):
            at, n = np.array(at, float), np.array(n, float)
            t1 = np.eye(3)[np.argmin(np.abs(n))]; t2 = np.cross(n, t1)
            ks = KN * np.outer(n, n) + KT * (np.eye(3) - np.outer(n, n))
            for a in (-PAD, PAD):
                for b in (-PAD, PAD):
                    g = np.zeros((3, n6)); r = at + a * t1 + b * t2
                    g[:, 6 * k:6 * k + 6] = G_(r)
                    if bar == 'rail': g[:, 6 * nb:] -= G_(r)
                    K0 += g.T @ ks @ g; pts.append(((k, j), n, ks, g))
    push = []
    for a in (-10., 10.):
        for b in (-10., 10.):
            g = np.zeros(n6); g[6 * nb:] = G_((a, b, -10.))[2]; push.append(g)
    f = np.zeros(n6); f[6 * nb:] = np.r_[F, M]
    on = [True] * 4
    for _ in range(12):
        K = K0 + sum(KN * np.outer(g, g) for g, o in zip(push, on) if o)
        u = np.linalg.solve(K, f)
        new = [bool(g @ u < 0) for g in push]
        if new == on: break
        on = new
    legs_ = {}
    for key, n, ks, g in pts:                                                   # force from bar on bracket
        q = -ks @ g @ u; p = q @ n; t = np.linalg.norm(q - p * n)
        s = legs_.setdefault(key, [0., 0.]); s[0] += p; s[1] += t
    lam = {k: (mu * pre / (t - mu * p) if t > mu * p else np.inf) for k, (p, t) in legs_.items()}
    w = min(lam, key=lam.get)
    return (lam[w], w, legs_) if detail else lam[w]
