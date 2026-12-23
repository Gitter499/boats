#!/usr/bin/env python
"""Test of horizontal chine flats on the race boat at 10 m/s. Own geometry and cases; the design and the shared mesh code are not changed.

  python chine_flats.py --check                 geometry checks and a section figure
  python chine_flats.py CASE ... [--mesh-only]  pep_v10_c1        flats, upright, half width, trim 3.0 deg, draft 75 mm
                                                roll_v10_h5_c2    flats, heeled 5 deg, full width, attitude of roll_v10_h5
                                                roll_v10_h5_c0    plain hull, same mesh recipe and attitude as c2
The flats are W wide at a total chine beam of 0.42 m: the V part ends W inboard of the present chine and the flat runs out level from there, so the
chine sits W tan(20 deg) = 5.5 mm lower. Towards the bow they narrow with the hull. Cells are one level finer on the outer 35 mm of the bottom
and at the lower transom edge, on both sides of the boat (the shared 'edge' option marks one side only)."""
import sys
import numpy as np
import cases
import foam
import geom

W, BAND = .015, .035
OLD = dict(trim=2.96, draft=.0761, cg=(.718, .126), r=1.1)     # attitude of roll_v10_h5; cells 1.1 times larger to fit both runs into the time left


def flat_edges(w=W):
    """keel, inner and outer edge of the flat, sheer. The inner edge lies on the present bottom."""
    k, c, s = geom.load_lines('pep').curves(401)
    f = 1 - np.minimum(w / np.maximum(c[:, 1], 1e-9), .3)                   # flat never wider than 30 % of the half-width
    i = k + (c - k) * f[:, None]
    o = c.copy()
    o[:, 2] = i[:, 2]
    return k, i, o, s


def flats():
    k, i, o, s = flat_edges()
    top = k.copy()
    top[:, 0], top[:, 2] = s[:, 0], s[:, 2]
    mid = lambda c: np.c_[np.clip(c[:, 0], .02, k[-1, 0] * .97), 0 * c[:, 0], np.interp(c[:, 0], k[:, 0], (k[:, 2] + s[:, 2]) / 2)]
    st = geom._strip
    q = {'bottom': np.r_[st(k, i), st(i, o)], 'side': st(o, s), 'deck': st(s, top),
         'transom': np.array([[k[0], i[0], top[0]], [i[0], o[0], s[0]], [i[0], s[0], top[0]]])}
    if o[-1, 1] > 1e-6:
        q['side'] = np.r_[q['side'], [[k[-1], i[-1], s[-1]], [i[-1], o[-1], s[-1]]]]
    return {r: geom._orient(np.r_[t, geom._mirror(t)], mid) for r, t in q.items()}


def marker(flat, x1, full):
    """Surface that marks where cells get refined: last 80 mm of the bottom, lowest 30 mm of the transom, outer BAND of the wetted bottom."""
    k, i, o, _ = flat_edges() if flat else flat_edges(0.)
    rows = [k, k + (o - k) * (1 - BAND / .21), i, o] if not flat else [k, k + (i - k) * (1 - (BAND - W) / (.21 - W)), i, o]
    cut = lambda c, a: np.c_[np.linspace(0, a, 60), [[np.interp(x, c[:, 0], c[:, j]) for j in (1, 2)] for x in np.linspace(0, a, 60)]]
    t = [geom._strip(cut(a, .08), cut(b, .08)) for a, b in zip(rows[:-1], rows[1:])]
    t += [geom._strip(cut(a, x1), cut(b, x1)) for a, b in zip(rows[1:-1], rows[2:])]
    e = np.array([r[0] for r in rows])
    t.append(geom._strip(e, e + [0, 0, .03]))
    t = np.concatenate([q for q in t if len(q)])
    return np.r_[t, geom._mirror(t)] if full else t


def build(flat, **k):
    full = 'heel' in k
    cg = k.pop('cg', None)
    c, m = (cases.pep_roll if full else cases.pep)(speed=10., **k)
    if cg:
        c['cg'] = cg
    c['surface'] = flats if flat else geom.pep
    m['edge'] = dict(level=4, bottom=.08, transom=.03, half=.21, beta=20., marker=[bool(flat), float(m['split_bottom'])])
    return c, m


_place = geom.place


def place(surf, *a, **k):                                   # foam.py passes its one-sided marker here; use ours instead
    if list(surf) == ['strip']:
        surf = {'strip': marker(*place.now)}
    return _place(surf, *a, **k)


CASES = {
    'pep_v10_c1': ('chine', dict(trim=3.0, draft=.075), True),
    'roll_v10_h5_c2': ('chine', dict(heel=5., **OLD), True),
    'roll_v10_h5_c0': ('chine0', dict(heel=5., **OLD), False),
}


def check():
    for n, s in (('plain', geom.pep()), ('flats', flats())):
        t = np.concatenate(list(s.values()))
        nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
        print(n, 'closed', geom.is_closed(s), f'volume {np.sum(nn[:, 2] * t[:, :, 2].mean(axis=1)):.5f} m3', {r: len(v) for r, v in s.items()},
              'normal sums', np.round(nn.sum(axis=0), 9))
    k, i, o, s = flat_edges()
    for x in (0, .5, 1.1, 1.5, 1.8, 2.0, 2.15):
        a = [np.interp(x, q[:, 0], q[:, 1]) for q in (i, o)]
        print(f'x {x:.2f}: flat {1000 * a[0]:.1f} to {1000 * a[1]:.1f} mm from the centreline, height {1000 * np.interp(x, i[:, 0], i[:, 2]):.1f} mm, keel {1000 * np.interp(x, k[:, 0], k[:, 2]):.1f}')


if __name__ == '__main__':
    if '--check' in sys.argv:
        check()
        sys.exit()
    import run
    geom.place = place
    geom.BUILD.update(chine=flats, chine0=geom.pep)
    reg = {n: ('chine-test', f, k, None) for n, (f, k, _) in CASES.items()}
    cases.registry = lambda: reg
    cases.FAMILY.update(chine=lambda **k: build(True, **k), chine0=lambda **k: build(False, **k))
    for n in [a for a in sys.argv[1:] if not a.startswith('-')]:
        c, m = cases.FAMILY[CASES[n][0]](**CASES[n][1])
        place.now = (CASES[n][2], m['split_bottom'], bool(m.get('full')))
        try:
            run.run_case(n, 4, mesh_only='--mesh-only' in sys.argv, force='--mesh-only' in sys.argv)
        except Exception as e:
            print(n, 'FAILED', repr(e), flush=True)
