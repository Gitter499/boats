"""Roll stiffness of the bare hull from the two engineering methods, at exactly the attitudes of the CFD runs and at the condition of
NACA TN 4187. Strip model and Lewandowski (1998) come from ../seakeeping. Run: python roll_formulas.py -> roll_formulas.json"""
import json
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / 'seakeeping'), str(HERE.parents[1])]
import cases                      # noqa: E402
import geom                       # noqa: E402
import planing as P               # noqa: E402
import strip as S                 # noqa: E402
from navarch import RHO_BRACKISH  # noqa: E402


def strip_loads(h, cg, trim, zcg, heel, V):
    """Body-axis loads X, Y, Z, K, M, N about cg, and lift, of the strip model held at a fixed attitude on a straight course."""
    s = np.zeros(14)
    s[2], s[3], s[4] = -zcg, np.radians(heel), np.radians(trim)
    R = S._rot(s[3], s[4], 0.0)
    s[6:9] = R.T @ np.array([V, 0, 0])
    F, A = np.zeros(6), np.zeros((6, 6))
    S.hull_forces(s, 0., np.ascontiguousarray(h.table(np.asarray(cg, float))), h.rho, h.beam, np.array(S.CONST, float), P.NOWAVE, F, A)
    return F, float(-(R @ F[:3])[2])


def main():
    c, _ = cases.naca()
    b, V = c['beam'], c['speed']
    q, x = .5 * c['rho'] * V ** 2 * b ** 2, c['exp']
    F, L = strip_loads(S.prismatic(9 * b, b, 20, rho=c['rho'], n=181, bow=1 / 9), [3 * b, 0, 0], 6, geom.body_to_world(c['cg'], 6, c['draft'])[1], 15, V)
    lw = P.lewandowski(b, 20, 6, x['Lk'] * b, V, 0.0, c['rho'], phi=15)
    out = dict(naca_h15=dict(measured={k: x[k] for k in ('lift_wind', 'Y', 'N1', 'K', 'err')},
                             strip=dict(lift_wind=L / q, Y=F[1] / q, N1=(F[5] / b + 3 * F[1]) / q, K=F[3] / q / b),
                             lewandowski=dict(K=(lw[0] + lw[1]) * np.radians(15) / q / b)), pep={})
    D = cases.pep_data()
    h = S.pep(geom.load_lines('pep'), RHO_BRACKISH, 161)
    for V, (t, d) in cases.ROLL_ATTITUDE.items():
        z = geom.body_to_world(D['cg'], t, d)[1]
        w = P.lewandowski(D['B'], D['beta'], t, d / np.sin(np.radians(t)), V, D['cg'][1], RHO_BRACKISH)
        s = {f'heel {f:g}': dict(K=G[0][3], Y=G[0][1], lift=G[1], stiffness=-G[0][3] / np.radians(f)) for f in (5., 10.) for G in [strip_loads(h, [D['cg'][0], 0, D['cg'][1]], t, z, f, V)]}
        out['pep'][f'{V:g}'] = dict(trim=t, draft=d, strip=s, lewandowski=dict(static=-w[0], dynamic=-w[1], total=-w[0] - w[1]))
    (HERE / 'roll_formulas.json').write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == '__main__':
    main()
