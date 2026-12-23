"""Renders with shared/render (three.js in Chromium). Used by make.py and steps.py."""
import json
import os
import subprocess
import tempfile
from pathlib import Path
import cadquery as cq
import params as P

WORK = Path(tempfile.gettempdir()) / 'allegheny_view'


def export(parts, tag):
    """parts: list of dict(name, shape, color, alpha). Returns the manifest path."""
    d = WORK / tag
    d.mkdir(parents=True, exist_ok=True)
    man = []
    for i, p in enumerate(parts):
        s = p['shape'].val() if isinstance(p['shape'], cq.Workplane) else p['shape']
        s.exportStl(str(d / f'{i}.stl'), .25, .3)
        man.append(dict(name=p['name'], file=f'{i}.stl', color=p['color'], alpha=p.get('alpha', 1), group=p.get('group', '')))
    (d / 'manifest.json').write_text(json.dumps(man))
    return str(d / 'manifest.json')


def render(jobs, colors=96):
    """Run the jobs and squeeze each PNG under 300 kB."""
    if not jobs:
        return
    f = WORK / f'job_{os.getpid()}.json'
    f.write_text(json.dumps(jobs))
    subprocess.run(['node', str(P.ROOT / 'shared/render/render.mjs'), str(f)], check=True, stdout=subprocess.DEVNULL)
    from PIL import Image
    for j in jobs:
        for n in (colors, 64, 32):
            Image.open(j['out']).convert('RGB').quantize(n).save(j['out'], optimize=True)
            if os.path.getsize(j['out']) < 290_000:
                break
