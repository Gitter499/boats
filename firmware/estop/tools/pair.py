#!/usr/bin/env python3
"""Write include/secrets.h with a random pairing ID and 128-bit key per boat. Run once; keep the file out of git."""
import secrets
import sys
from pathlib import Path

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parents[1] / 'include' / 'secrets.h'
if out.exists() and '--force' not in sys.argv:
    sys.exit(f'{out} exists. New keys mean re-flashing every board; use: pair.py {out} --force')
text = '#pragma once\n#include <stdint.h>\n'
for boat in ('ROBOBOAT', 'PEP'):
    text += f'#define {boat}_ID 0x{secrets.randbelow(0xFFFE) + 1:04X}\n'
    text += f'static const uint8_t {boat}_KEY[16] = {{{", ".join(f"0x{b:02X}" for b in secrets.token_bytes(16))}}};\n'
out.write_text(text)
print(f'wrote {out}')
