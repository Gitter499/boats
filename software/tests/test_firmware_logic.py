"""Kill-link decision logic (firmware/estop/include/kill_logic.h), compiled natively and driven through every timing."""
import shutil
import subprocess
from pathlib import Path

import pytest

ESTOP = Path(__file__).parents[2] / 'firmware' / 'estop'
pytestmark = pytest.mark.skipif(not shutil.which('g++'), reason='g++ not installed')
CASES = ('siphash_vector', 'cutoff_link_loss', 'cutoff_stop', 'latch_holds', 'replay_attack', 'foreign_transmitters', 'corrupted_frames',
         'counter_wrap', 'stale_stamp_49_days', 'invariant_fuzz', 'nuisance_trips', 'hung_receiver', 'pep_sequence', 'battery_rules', 'airtime')


@pytest.fixture(scope='session')
def exe(tmp_path_factory):
    out = tmp_path_factory.mktemp('fw') / 'logic_test'
    subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', '-o', out, ESTOP / 'test' / 'logic_test.cpp'], check=True)
    assert set(subprocess.run([out], capture_output=True, text=True).stdout.split()) == set(CASES)
    return out


@pytest.mark.parametrize('case', CASES)
def test_logic(exe, case):
    r = subprocess.run([exe, case], capture_output=True, text=True, timeout=120)
    print(f'\n[{case}] ' + ', '.join(r.stdout.split('\n')[:-1]))
    assert r.returncode == 0, r.stdout + r.stderr
