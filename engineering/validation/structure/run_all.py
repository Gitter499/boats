"""One command for the structure track: runs every check from the live design files, then writes results.json and report.md.

    python engineering/validation/structure/run_all.py            # everything
    python engineering/validation/structure/run_all.py --report   # only rebuild results.json and report.md from parts/
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ['check_verify', 'check_pep_hull', 'optimize_hull', 'check_pep_line', 'check_pep_shaking', 'check_pep_bow', 'check_pep_peak', 'check_prop', 'check_rb_local', 'check_rb_frame']

if '--report' not in sys.argv:
    for s in ORDER:
        t = time.time()
        r = subprocess.run(['nice', '-n', '5', sys.executable, '-u', str(HERE / f'{s}.py')], capture_output=True, text=True)
        print(f'{s:18s} {"ok" if r.returncode == 0 else "ERROR"} {time.time() - t:5.0f} s')
        if r.returncode:
            sys.exit(r.stderr[-3000:])
sys.path.insert(0, str(HERE))
from lib import report
d = report.build()
print(f"{len(d['checks'])} checks, {sum(not c['pass'] for c in d['checks'])} fail; {len(d['verification'])} verification cases, {sum(not c['pass'] for c in d['verification'])} fail; design {d['design_hash']}")
