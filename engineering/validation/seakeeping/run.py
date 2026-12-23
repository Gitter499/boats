"""Seakeeping of both boats. `python run.py` rewrites results.json and figs/ from pep/ and roboboat/design.yaml (stages: verify limits offset guard crew yaw tabs pep robo; default all).

Each stage is cached under $BOATS_SK_CACHE by the content of the designs and of this folder's code, so a rerun after a design change
recomputes only what changed.
"""
import hashlib
import pickle
import sys
import time
import warnings
from pathlib import Path
import numpy as np
from common import CACHE, G, HERE, RHO, Results, design, design_hash
import waves as WV

warnings.filterwarnings('ignore')
DEG = np.degrees
CODE = dict(tabs=('strip', 'planing', 'rudder', 'pep', 'waves', 'hydro3d', 'pep_tabs'), yaw=('strip', 'planing', 'rudder', 'pep', 'waves', 'hydro3d', 'pep_limits', 'pep_crew', 'verify', 'pep_yaw'), crew=('strip', 'planing', 'rudder', 'pep', 'waves', 'hydro3d', 'pep_limits', 'pep_crew'), guard=('strip', 'planing', 'rudder', 'pep', 'waves', 'hydro3d', 'pep_limits', 'pep_guard'), offset=('strip', 'planing', 'rudder', 'pep', 'waves', 'hydro3d', 'pep_limits', 'pep_offset'), limits=('strip', 'planing', 'rudder', 'pep', 'waves', 'hydro3d', 'pep_limits'), verify=('strip', 'planing', 'rudder', 'verify', 'hydro3d'), pep=('strip', 'planing', 'rudder', 'pep', 'waves', 'hydro3d', 'pep_study'), robo=('bem', 'robo', 'waves', 'hydro3d', 'robo_study'))
BOATS = dict(tabs=('pep',), yaw=('pep',), crew=('pep',), guard=('pep',), offset=('pep',), limits=('pep',), verify=('pep',), pep=('pep',), robo=('roboboat',))


CFD = dict(yaw=('roll_v10_h0_y3',), tabs=('pep_v10_eq_edge1', 'pep_v10_tabs2'))              # flow simulations a stage reads


def stage(name, fn):
    h = hashlib.sha256(''.join([design_hash(b) for b in BOATS[name]] + [(HERE / f'{m}.py').read_text() for m in CODE[name]] + [(HERE / f'../cfd/cases/{c}/case.json').read_text() for c in CFD.get(name, ())]).encode()).hexdigest()[:12]
    f = CACHE / f'stage_{name}_{h}.pkl'
    if f.exists(): return pickle.loads(f.read_bytes())
    t = time.time()
    d = fn()
    f.write_bytes(pickle.dumps(d))
    print(f'{name}: {time.time() - t:.0f} s', flush=True)
    return d


def verify_stage():
    import verify as V
    hs, conv = V.hemisphere()
    po, tab = V.porpoising()
    fr, ft = V.fridsma()
    hp, ht = V.heeled_prism()
    return dict(rows=hs + po + fr + V.heeled_lift() + hp + V.static_heel() + V.rudder_slope() + V.lewandowski_example(), hemisphere=conv, porpoising=tab, fridsma=ft, prism=ht)


def main():
    want = sys.argv[1:] or ['verify', 'limits', 'offset', 'guard', 'crew', 'yaw', 'tabs', 'pep', 'robo']
    data = {}
    if 'verify' in want: data['verify'] = stage('verify', verify_stage)
    if 'limits' in want:
        import pep_limits
        data['limits'] = stage('limits', pep_limits.study)
    if 'offset' in want:
        import pep_offset
        data['offset'] = stage('offset', pep_offset.study)
    if 'guard' in want:
        import pep_guard
        data['guard'] = stage('guard', pep_guard.study)
    if 'crew' in want:
        import pep_crew
        data['crew'] = stage('crew', pep_crew.study)
    if 'yaw' in want:
        import pep_yaw
        data['yaw'] = stage('yaw', pep_yaw.study)
    if 'tabs' in want:
        import pep_tabs
        data['tabs'] = stage('tabs', pep_tabs.study)
    if 'pep' in want:
        import pep_study
        data['pep'] = stage('pep', pep_study.study)
    if 'robo' in want:
        import robo_study
        data['robo'] = stage('robo', robo_study.study)
    if len(data) < 9: return data
    R = Results('seakeeping', ('pep', 'roboboat'))
    for r in data['verify']['rows']: R.verify(*r)
    pep_study.checks(R, data['pep'])
    pep_limits.checks(R, data['limits'])
    pep_yaw.checks(R, data['yaw'])
    pep_tabs.checks(R, data['tabs'])
    robo_study.checks(R, data['robo'])
    for c in R.d['checks']:
        if not c['pass'] and c['id'] in {**pep_yaw.DISPOSITION, **pep_tabs.DISPOSITION}: c['disposition'] = {**pep_yaw.DISPOSITION, **pep_tabs.DISPOSITION}[c['id']]
    import figures
    import report
    figures.draw(data)
    report.write(R, data)
    R.save(HERE, dict(pep=pep_study.summary(data['pep']), pep_roll=pep_limits.summary(data['limits']), pep_offset=pep_offset.summary(data['offset']), pep_guard=pep_guard.summary(data['guard']), pep_crew=pep_crew.summary(pep_yaw.rows(data['yaw'], pep_yaw.BEST, data['crew'], data['tabs'])), pep_yaw=pep_yaw.summary(data['yaw']), pep_tabs=pep_tabs.summary(data['tabs']), robo=robo_study.summary(data['robo'])))
    bad = [r for r in R.d['verification'] if not r['pass']]
    print(len(R.d['verification']), 'verification cases,', len(bad), 'outside tolerance'); [print('  ', r['case'], r['computed'], r['expected'], r['error_pct']) for r in bad]
    for r in R.d['checks']: print(r['id'], r['boat'], r['claim'], '|', r['value'], r['unit'], r['criterion'], 'margin', r['margin'], 'PASS' if r['pass'] else 'FAIL')
    return data


if __name__ == '__main__':
    main()
