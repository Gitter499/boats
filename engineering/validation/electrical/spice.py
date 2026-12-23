"""Run ngspice in batch mode and return the waveforms."""
import subprocess
import tempfile
from pathlib import Path

import numpy as np

MODELS = """
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100 IBV=100u)
.model D1N4007 D(IS=7.03n RS=0.034 N=1.81 CJO=10p TT=5u BV=1000 IBV=5u)
.model D1N5822 D(IS=2.6u RS=0.03 N=1.05 CJO=500p BV=40 IBV=2m)
.model DZ12 D(IS=1f RS=2 BV=11.5 IBV=1m CJO=100p)
.model DZ24 D(IS=1f RS=1 BV=23.5 IBV=5m CJO=100p)
.model Q2N3904 NPN(IS=6.734f BF=200 VAF=74 IKF=66.8m RB=10 RC=1 CJE=4.5p CJC=3.6p TF=301p TR=239n XTB=1.5)
"""


def run(netlist, signals, tstop, tstep, tmax=None, temp=25, options=''):
    """signals: list of ngspice expressions. Returns (t, {signal: array})."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'o.dat'
        text = (f"* case\n.option temp={temp} method=gear reltol=1e-3 {options}\n{MODELS}\n{netlist}\n.tran {tstep:g} {tstop:g} 0 {(tmax or tstep):g} uic\n"
                f".control\nset wr_singlescale\nset numdgt=8\nrun\nwrdata {out} {' '.join(signals)}\nquit\n.endc\n.end\n")
        (Path(tmp) / 'c.cir').write_text(text)
        p = subprocess.run(['ngspice', '-b', str(Path(tmp) / 'c.cir')], capture_output=True, text=True, timeout=300)
        if not out.exists():
            raise RuntimeError((p.stdout + p.stderr)[-2500:])
        a = np.loadtxt(out)
    if a[-1, 0] < 0.999 * tstop:
        raise RuntimeError(f'ngspice stopped at {a[-1, 0]:g} s of {tstop:g} s\n' + (p.stdout + p.stderr)[-1500:])
    return a[:, 0], {s: a[:, k + 1] for k, s in enumerate(signals)}
