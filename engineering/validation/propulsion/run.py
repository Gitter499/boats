#!/usr/bin/env python3
"""Regenerate the whole propulsion track from pep/design.yaml, roboboat/design.yaml, bom/sources/propulsion.yaml and data/*.yaml.
    python engineering/validation/propulsion/run.py            all stages, one core (lattice and XFOIL results are cached)
    python engineering/validation/propulsion/run.py merge      only rebuild results.json and report.md from out/*.json
    python engineering/validation/propulsion/run.py drive thermal ...   chosen stages, then merge"""
import subprocess, sys, time
from common import *

STAGES = dict(verify='s1_verify.py', gear='s8_gear.py', prop='s2_prop.py', metal='s9_metal.py', drive='s3_drive.py', thermal='s4_thermal.py', thrusters='s6_thrusters.py', battery='s5_battery.py', montecarlo='s7_montecarlo.py')


def main(a):
    todo = [] if a == ['merge'] else (a or list(STAGES))
    for s in todo:
        t = time.time(); r = subprocess.run([sys.executable, str(HERE / STAGES[s])], cwd=HERE, capture_output=True, text=True)
        (OUT / f'{s}.log').write_text(r.stdout + r.stderr); print(f'{s:11s} {"ok" if r.returncode == 0 else "FAILED"}  {time.time() - t:.0f} s')
        if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
    import report
    report.build(STAGES)


if __name__ == '__main__': main(sys.argv[1:])
