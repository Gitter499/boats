"""Neutral messages: the JSON-able dicts that travel between boat, relay and season backends.

A Report leaves the boat as {'kind', 't', **fields} with every position in lat/lon. Fields by kind, as helm.mission sends
them (positions are x, y in the local frame; enums or their string values; optional ones in brackets):

  heartbeat  nav (a NavState), task [safety]     send every tick, the link thins it to 1 Hz. Without nav it is ignored.
                                                 battery_v (from nav) and safety are for the shore page only
  object     id, color, x, y [object, light, shape, task]      a newer report with the same id replaces a waiting one
  passage    event ('entry'|'exit'), x, y        the buoy that was circled
  gate       event ('start'|'finish'|'entry'|'exit') [x, y]
  delivery   what ('water'|'ball'), shape, color, x, y
  docking    slip [dock]
  fire       slip [window]
  ready      x, y [seq]                          on station; seq defaults to the latest rally command
  ack        seq                                 sent by the link itself while auto_ack is on; then explicit ones are dropped

A tasking arrives as {'seq', 'kind', 'lat', 'lon', 'radius', 'shapes', ...}. TASKING_FIELDS is the complete vocabulary
the boat will accept: where to go, what to deliver, what to avoid. There is no word in it for mode, arm, speed,
heading demand, thrust or steering, so control data cannot be expressed on this link (RB26 5.3.1).
"""
from __future__ import annotations
from enum import Enum
from math import degrees, hypot, isfinite
from typing import Any, Optional

from ..types import Report, Shape, Tasking
from .geo import LocalFrame

# 'ready_confirm' (RoboCommand saw our 'ready' report) and 'course' (boundary, pinger frequency) extend helm.types.
TASKING_KINDS = ('deliver_water', 'deliver_ball', 'rally', 'keep_out', 'all_clear', 'run_start', 'ready_confirm', 'course')
TASKING_FIELDS = {'seq': int, 'kind': str, 'lat': float, 'lon': float, 'radius': float, 'shapes': list, 'ack': bool,
                  'run_id': int, 'object_heading_deg': float, 'object_speed_mps': float, 'report_seq': int,
                  'course_id': str, 'pinger_freq_hz': int, 'corners': list}


def _plain(v: Any, frame: Optional[LocalFrame]) -> Any:
    if isinstance(v, Enum):
        return v.value
    if isinstance(v, dict):
        out = {k: _plain(x, frame) for k, x in v.items()}
        if out.get('lat') is None and out.get('x') is not None and out.get('y') is not None and frame:
            out['lat'], out['lon'] = frame.to_latlon(out['x'], out['y'])
        if out.get('lat') is not None:
            out.pop('x', None), out.pop('y', None)
        return out
    if isinstance(v, (list, tuple)):
        return [_plain(x, frame) for x in v]
    if hasattr(v, 'item'):                                    # numpy scalar
        return v.item()
    return v


def report_to_wire(r: Report, frame: Optional[LocalFrame]) -> dict:
    d = dict(r.fields)
    if (nav := d.pop('nav', None)) is not None:
        d = {'mode': nav.mode, 'x': nav.x, 'y': nav.y, 'spd_mps': hypot(nav.u, nav.v), 'heading_deg': degrees(nav.psi) % 360,
             'battery_v': nav.battery_v, **d}
    if 'kind' in d:                                           # object class under its Landmark name
        d.setdefault('object', d.pop('kind'))
    return {**_plain(d, frame), 'kind': r.kind, 't': r.t}


def clean_tasking(d: Any) -> Optional[dict]:
    """Whitelist filter run on the boat. Returns None for anything that is not well-formed tasking."""
    if not isinstance(d, dict) or d.get('kind') not in TASKING_KINDS:
        return None
    out = {}
    for k, typ in TASKING_FIELDS.items():
        if d.get(k) is None:
            continue
        try:
            out[k] = v = typ(d[k])
        except (TypeError, ValueError):
            return None
        if typ is float and not isfinite(v):
            return None
    if 'lat' in out and not (abs(out['lat']) <= 90 and abs(out.get('lon', 999)) <= 180):
        return None
    return out if 'seq' in out else None


def wire_to_tasking(d: dict, t: float, frame: Optional[LocalFrame]) -> Tasking:
    x = y = None
    if frame and 'lat' in d:
        x, y = frame.to_local(d['lat'], d['lon'])
    raw = dict(d)
    if frame and 'corners' in d:
        raw['corners_xy'] = [frame.to_local(*c) for c in d['corners']]
    shapes = [Shape(s) for s in d.get('shapes', ()) if s in Shape._value2member_map_]
    return Tasking(seq=d['seq'], kind=d['kind'], t=t, x=x, y=y, radius=d.get('radius') or 5.0, shapes=shapes, raw=raw)
