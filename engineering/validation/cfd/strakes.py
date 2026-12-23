"""Race boat hull with spray strakes, for a comparison at one fixed attitude. Does not touch pep/design.yaml or the default hull.

A strake is a triangle under the bottom: flat and horizontal below, vertical on the outside, WIDTH wide. Its section centre is at y, it ends square
at x = end and fades in over the last 40 mm before x = START, which is dry at the attitude studied (the real one would run on to the stem).
is_closed reports the strake variants as open: neighbouring patches have extra points on shared straight edges, there are no gaps."""
import numpy as np
import geom

WIDTH, START, FADE = .012, 1.40, .04
PAIRS = {'v0': (), 'v1': ((.105, 1.02),), 'v2': ((.105, 1.02), (.155, .80))}      # (y of the section centre, x of the aft end) [m]


def hull(shape):
    """{region: triangles}: the default hull for v0, otherwise with the extra region 'strake'."""
    base = geom.pep()
    if not PAIRS[shape]:
        return base
    k, c, _ = geom.load_lines('pep').curves(401)
    i, x = np.arange(len(k)), k[:, 0]
    marks = [START, START - FADE] + [e for _, e in PAIRS[shape]]
    u = np.unique(np.r_[i, np.interp(marks, x, i)])
    at = lambda q: np.stack([np.interp(u, i, q[:, j]) for j in range(3)], axis=1)
    K, C = at(k), at(c)
    X, yc = K[:, 0], C[:, 1]
    s = np.minimum(1, yc / np.interp(START, x, c[:, 1]))                             # lines converge with the chine ahead of START
    w = WIDTH * np.clip((START - X) / FADE, 0, 1)
    on = lambda y: K + (y / yc)[:, None] * (C - K)                                    # point of the plain bottom at half-breadth y
    bottom, strake, inner = [], [], K
    for y, end in PAIRS[shape]:
        O = on((y + WIDTH / 2) * s)
        I = on((y + WIDTH / 2) * s - w)
        T = np.c_[O[:, 0], O[:, 1], I[:, 2]]                                          # outer lower corner
        j = int(np.argmin(np.abs(X - end)))
        bottom += [geom._strip(inner, I), geom._strip(I[:j + 1], O[:j + 1])]
        fwd = X[j:] <= START + 1e-9
        n = j + int(fwd.sum())
        strake += [geom._strip(I[j:n], T[j:n]), geom._strip(T[j:n], O[j:n]), np.array([[I[j], O[j], T[j]]])]
        inner = O
    bottom.append(geom._strip(inner, C))

    def out(t, d):
        """Turn triangles so that their normal has a positive part along d."""
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        bad = n @ np.asarray(d, float) < 0
        t[bad] = t[bad][:, ::-1]
        return t
    b = out(np.concatenate(bottom), (0, .05, -1))
    q = np.concatenate([out(t, d) for t, d in zip(strake, [(0, 0, -1), (0, 1, 0), (-1, 0, 0)] * len(PAIRS[shape]))])
    return {**base, 'bottom': np.r_[b, geom._mirror(b)], 'strake': np.r_[q, geom._mirror(q)]}


def bands(shape='v2', both=False):
    """Patches of the plain bottom around the strake lines of `shape`, on both sides if wanted. Every variant compared gets the same finer cells
    there, strake or not, so the mesh recipe does not differ."""
    k, c, _ = geom.load_lines('pep').curves(401)
    out = []
    for y, end in PAIRS[shape]:
        w = (k[:, 0] > end - .03) & (k[:, 0] < START + .005)
        p = lambda q: k[w] + (q / c[w, 1])[:, None] * (c[w] - k[w])
        out.append(geom._strip(p(y - .012), p(y + .012)))
    out = np.concatenate(out)
    return np.r_[out, geom._mirror(out)] if both else out


if __name__ == '__main__':
    for v in PAIRS:
        s = hull(v)
        a = {r: np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2 for r, t in s.items()}
        t = np.concatenate(list(s.values()))
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
        print(v, 'closed', geom.is_closed(s), 'volume %.6f' % np.sum(n[:, 2] * t[:, :, 2].mean(axis=1)), {r: round(float(q), 5) for r, q in a.items()})
