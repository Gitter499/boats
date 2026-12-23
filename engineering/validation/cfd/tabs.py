"""Race boat hull with trim tabs, for a comparison at one fixed attitude. Does not touch pep/design.yaml or the default hull.

Two flat plates behind the transom, parallel to the 20 deg bottom across the boat and bent `angle` down against its keel line. Lower face: true size
and position, front edge on the lower transom edge. The real plate is 2 mm thick; here it is THICK, added on the upper side only, which lies in the
dry space behind the transom, so that it can be meshed with the same cells as the transom edge. No flange, screws or wedge."""
import numpy as np
import geom

THICK = .006
NEAR = .003                                                 # refine the strip a little beyond the plate


def lower(q, angle, grow=0.0):
    """Corners of the lower face: front inner, front outer, aft outer, aft inner. Port side."""
    c, y0, y1 = q['chord_mm'] / 1e3 + grow, q['inner_mm'] / 1e3 - grow, (q['inner_mm'] + q['span_mm']) / 1e3 + grow
    k, a = np.tan(np.radians(20)), np.radians(angle)
    p = lambda x, y: (-x * np.cos(a), y, y * k - x * np.sin(a))
    return np.array([p(0, y0), p(0, y1), p(c, y1), p(c, y0)])


def spec():
    return geom.design('pep')['structure']['trim_tab']


def quad(a, b, c, d, out):
    t = np.array([[a, b, c], [a, c, d]])
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    t[n @ np.asarray(out, float) < 0] = t[n @ np.asarray(out, float) < 0][:, ::-1]
    return t


def hull(angle):
    """{region: triangles}: the default hull with 'tab' (lower face) and 'tabback' (upper face, sides, aft end). No front face: it would lie on the transom."""
    a, b, c, d = lower(spec(), angle)
    A, B, C, D = (p + [0, 0, THICK] for p in (a, b, c, d))
    low = quad(a, b, c, d, (0, 0, -1))
    back = np.concatenate([quad(A, B, C, D, (0, 0, 1)), quad(d, c, C, D, (-1, 0, 0)), quad(a, d, D, A, (0, -1, 0)), quad(b, c, C, B, (0, 1, 0))])
    return {**geom.pep(), 'tab': np.r_[low, geom._mirror(low)], 'tabback': np.r_[back, geom._mirror(back)]}


def strip(angle):
    """Extra patch, not a wall: where cells get refined around the tab."""
    return quad(*lower(spec(), angle, NEAR), (0, 0, -1))


def formula(angle, speed, rho, lcg, trim):
    """Savitsky and Brown (1976) as in ../seakeeping/planing.py: lift, moment about the CG (bow up +) and drag of both tabs."""
    q = spec()
    f = .046 * q['chord_mm'] / 1e3 * 2 * q['span_mm'] / 1e3 * angle * .5 * rho * speed ** 2
    return dict(lift=f, mom=-f * (lcg - .6 * geom.design('pep')['hull']['chine_beam']), drag=f * (.0052 * angle + np.sin(np.radians(trim))))


if __name__ == '__main__':
    print(spec(), formula(2., 10., 1010., .721, 3.12841))
    for v in (0., 2.):
        print(v, np.round(1e3 * lower(spec(), v), 2).tolist())
