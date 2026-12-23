"""Compiles the four firmware images with the real ESP32 toolchain. Opt-in, because the first run downloads about 1 GB:
    PIO=pio python -m pytest tests/test_firmware_build.py"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

PIO = os.environ.get('PIO')
ESTOP = Path(__file__).parents[2] / 'firmware' / 'estop'


@pytest.mark.skipif(not PIO, reason='set PIO to the platformio executable to compile the firmware')
@pytest.mark.parametrize('env', ['rx_roboboat', 'tx_roboboat', 'rx_pep', 'tx_pep'])
def test_firmware_compiles(tmp_path, env):
    subprocess.run([sys.executable, ESTOP / 'tools' / 'pair.py', tmp_path / 'secrets.h'], check=True)
    r = subprocess.run([PIO, 'run', '-d', ESTOP, '-e', env], capture_output=True, text=True,
                       env={**os.environ, 'PLATFORMIO_BUILD_FLAGS': f'-I{tmp_path}'})
    assert r.returncode == 0, r.stderr[-3000:]
    print([x for x in r.stdout.splitlines() if x.startswith(('RAM', 'Flash'))])
