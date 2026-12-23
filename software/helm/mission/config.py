"""One config dict: config/roboboat.yaml plus roboboat/design.yaml under the key 'design'. `camera` comes from the design; on the
boat a calibration in perception.yaml replaces it (helm/run.py)."""
from __future__ import annotations
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def merge(base: dict, over: dict) -> dict:
    """Recursive dict merge; `over` wins. Returns a new dict."""
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load(path=None, design=None, **over) -> dict:
    cfg = yaml.safe_load(Path(path or ROOT / 'config' / 'roboboat.yaml').read_text())
    cfg['design'] = yaml.safe_load(Path(design or ROOT.parent / 'roboboat' / 'design.yaml').read_text())
    cfg['camera'] = {k: cfg['design']['camera'][k] for k in ('hfov_deg', 'mount_x')}
    if 'nozzle_y' not in (pay := cfg['design']['payload']):      # until the drawings give the final place (metres, y to port)
        pay.update(nozzle_x=0.68, nozzle_y=-0.10)
    return merge(cfg, over)


def override(cfg: dict, pairs) -> dict:
    """Apply 'a.b.c=value' strings (YAML values) for one-off runs. Unknown keys are an error, not a silent no-op."""
    for p in pairs or ():
        key, value = p.split('=', 1)
        *path, last = key.split('.')
        d = cfg
        for k in path:
            d = d[k]
        if last not in d:
            raise KeyError(key)
        d[last] = yaml.safe_load(value)
    return cfg
