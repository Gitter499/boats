"""Parts for the drawings and the manual pictures. The geometry is the model itself (pep/cad/build.py); this file adds names the sheets use and all parts in place."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'pep/cad')]
import build as B                                     # noqa: E402
from build import *                                   # noqa: E402,F401,F403
from build import _t, C, D, L, PLY, ST, TANB, TB, Y   # noqa: E402,F401

# names used on the sheets
BUY = dict(shaft=SD, tube_od=C['shaft']['tube_od_mm'], tube_id=C['shaft']['tube_id_mm'], barrel_od=STR['barrel_od_mm'], bush=(SD, BUSH['od_mm'], BUSH['len_mm']), bearing=(SD, BRG_OD, BRG_W),
           collar=TB['collar_mm'], seal=(SEAL['bore_mm'], SEAL['od_mm'], SEAL['width_mm']), coupling=(CP['od_mm'], CP['len_mm']), servo_nm=C['servo']['torque_nm'])
F = dict(tube_len=C['shaft']['tube_len_mm'], seal_od=SEAL['housing_od_mm'], seal_len=SEAL['housing_len_mm'], block_s=BLOCK_S, collar=TB['collar_mm'], web_t=ST['thrust_web']['thick_mm'],
         coupling_od=CP['od_mm'], coupling_len=CP['len_mm'], hub_len=C['shaft']['fwd_hub_bore_mm'], plate_hole=MNT['hole_mm'], plate_half=MNT['half_width_mm'], bed_top=ST['engine_bed_top_mm'],
         pin_d=PIN['dia_mm'], slot_l=PIN['slot_mm'][0], slot_w=PIN['slot_mm'][1], slot_depth=PIN['slot_mm'][2], strut_web_x=tuple(ST['strut_floor']['x_mm']), tang=STR['tang_mm'],
         stock_above=RD['stock_len_mm'], boss_d=RD['boss_mm'][0], boss_h=RD['boss_mm'][1], brk_z=tuple(BK['z_mm']), brk_bolts=tuple(map(tuple, BK['bolts_yz_mm'])), lug_t=BK['lug_mm'], lug_z=tuple(BK['lug_z_mm']))

_sec = section_outline


def edge_y(e, x):
    return float(np.interp(x, e[:, 0], e[:, 1])) if e[0, 0] - 1e-6 <= x <= e[-1, 0] + 1e-6 else None


NAMES = {'propeller nut cone': 'tail cone', 'thrust bearing block': 'thrust block', 'shaft collar aft': 'collar aft', 'shaft collar fwd': 'collar fwd', 'motor mount plate': 'motor plate', 'shaft strut': 'strut',
         'rudder': 'rudder blade', 'motor plate angle port': 'plate angle port', 'motor plate angle stbd': 'plate angle stbd', 'transom doubler': 'transom pad'}
_boat = None


def boat():
    """The whole model, built once."""
    global _boat
    if _boat is None: _boat = B.build()[0]
    return _boat


def built():
    """Every part of the model in place, by the short name the sheets use."""
    return {NAMES.get(p['name'], p['name']): p['shape'] for p in boat().parts if p['name'] != 'wiring and fasteners'}


def mass(*names):
    """Mass [kg] of the named model parts together."""
    return sum(p['mass'] for p in boat().parts if p['name'] in names)
