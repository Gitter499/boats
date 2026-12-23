"""Shape optimization of both hulls.   python run.py [pep|rb|all]"""
import json
import sys
import time
from pathlib import Path
import numpy as np
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.problem import ElementwiseProblem
from pymoo.optimize import minimize
import models as M
HERE = Path(__file__).parent


class Pep(ElementwiseProblem):
    """min (-speed at fixed shaft power, impact acceleration, -porpoising margin)."""
    names = ['L', 'B', 'beta', 'lcg']

    def __init__(self):
        super().__init__(n_var=4, n_obj=3, n_ieq_constr=6, xl=[1.7, .28, 10, .40], xu=[2.40, .62, 24, 1.0])

    def _evaluate(self, x, out, *a, **k):
        r = M.pep_eval(*x)
        if r is None:
            out['F'], out['G'] = [0, 50, 10], [9] * 6
            return
        out['F'] = [-r['v'], r['n_cg'], -r['margin']]
        out['G'] = [0.4 - r['margin'], 1.5 - r['trim_min'], .12 - r['gm'], r['girth'] - 1.13, x[3] - .45 * x[0], r['n_cg'] - 4]


class Rb(ElementwiseProblem):
    """min (mean propulsive power, -pitch stiffness, mass)."""
    names = ['L', 'B', 'sep', 'rock', 'tb']

    def __init__(self):
        super().__init__(n_var=5, n_obj=3, n_ieq_constr=5, xl=[1.1, .10, .40, .6, .30], xu=[1.80, .20, .72, 3.0, 1.0])

    def _evaluate(self, x, out, *a, **k):
        r = M.rb_eval(*x)
        if r is None:
            out['F'], out['G'] = [900, 0, 99], [9] * 5
            return
        out['F'] = [r['power'], -r['pitch_stiff'], r['mass']]
        out['G'] = [r['width'] - .80, .35 - r['gmt'], .10 - r['freeboard'], 2.0 - r['reserve'], 6 - x[0] / x[1]]


def go(P, pop, gen):
    t = time.time()
    r = minimize(P, NSGA2(pop_size=pop), ('n_gen', gen), seed=1, verbose=False)
    o = np.argsort(r.F[:, 0])
    print(type(P).__name__, len(o), f'{time.time() - t:.0f}s')
    return r.X[o], r.F[o]


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('pep', 'all'):
        X, F = go(Pep(), 60, 40)
        (HERE / 'pep_front.json').write_text(json.dumps(dict(names=Pep.names, X=X.round(4).tolist(), F=F.round(4).tolist())))
    if what in ('rb', 'all'):
        X, F = go(Rb(), 48, 30)
        (HERE / 'rb_front.json').write_text(json.dumps(dict(names=Rb.names, X=X.round(4).tolist(), F=F.round(4).tolist())))
