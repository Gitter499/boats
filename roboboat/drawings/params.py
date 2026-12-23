"""Dimensions for the drawings, printed parts and manual pictures. Everything comes from design.yaml except the overrides below, each of which
answers an item in roboboat/docs/design-issues.md. Delete an override once design.yaml carries the change. Millimetres; x from transom, y to port, z from keel."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for p in ('shared/cad', 'engineering', 'roboboat/cad', 'roboboat/drawings', 'roboboat/drawings/printed'):
    if str(ROOT / p) not in sys.path:
        sys.path.insert(0, str(ROOT / p))
import lines as L                                      # noqa: E402

D = L.D
Y, S, C, H = D['layout'], D['structure'], D['components'], D['hull']
LOA, DZ, HS = L.LOA * 1000, L.DEPTH * 1000, L.SEP * 500
PLANK = 50.8
# frame
BEAM_H = 40.                                            # A5: 20 x 40 crossbeams on edge
XB, BEAM_L = S['crossbeam_x_mm'], S['crossbeam_len_mm']
BEAM_Z = DZ + 1 + BEAM_H / 2
RAIL_Y, RAIL_X = S['rail_y_mm'], (215., float(S['rail_x_mm'][1]))   # B7: rails start further aft
RAIL_Z = DZ + 1 + BEAM_H + 10
PLATE_T = 4.
PLATE_X, PLATE_W = (RAIL_X[0], RAIL_X[1] - 30), 2 * RAIL_Y + 20
ZD = RAIL_Z + 10 + PLATE_T                              # top of the deck plate
# hardpoints                                              A3, A4
HP_TOP = dict(l=140., t=12.)                            # full hull width
HP_BOT = dict(l=160., w=62., t=12.)
# thrusters
TX, TOE, DROP = Y['thruster_x'], D['propulsion']['toe_deg'], Y['thruster_drop']
R_T = C['thruster']['dia_mm'] / 2


def toe(i, s):
    """Angle of the thrust axis to the bow, + to port. i: 0 aft, 1 forward. s: +1 port, -1 starboard."""
    return -s * TOE if i == 1 else s * TOE


# deck gear
BAR_X, BAR_L = float(Y['gnss'][0]), 360.                # B6: cross bar for the posts
TUBE = 16.
GNSS_Z, CAM = float(Y['gnss'][2]), [float(q) for q in Y['camera']]
BRACE_X = 1400.                                         # B5: feet of the two forward mast legs
LIGHT = [float(q) for q in Y['light']]
TOW_Y = 212.                                            # A6
LAUNCH = (1435., 53.4)                                  # aft edge and centre line of the launcher (B10)
NOZZLE = (1570., -100.)
PUMP = (1160., -120.)                                    # clear of the case corner block; design.yaml has x 1132
PICKUP_X, HYDRO_X = 1000., 900.
CRADLE_X = (620., 1100.)
BED = (220, 220, 250)                                   # printer bed assumed: check the makerspace machines

WL = json.loads((ROOT / 'roboboat/cad/out/summary.json').read_text())['draft_keel_m'] * 1000     # waterline above the keel datum
