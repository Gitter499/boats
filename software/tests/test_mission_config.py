"""One number, one place: what the software believes about the boat is what the design says."""
import math

import pytest
import yaml

from helm.comms import LocalFrame
from helm.mission.config import ROOT, load
from helm.mission.skills import aim, nozzle_at
from helm.types import NavState

CFG = load()
DESIGN = yaml.safe_load((ROOT.parent / 'roboboat' / 'design.yaml').read_text())
SEE = yaml.safe_load((ROOT / 'config' / 'perception.yaml').read_text())


def test_camera_is_where_the_design_puts_it():
    """perception.yaml repeats the design until the real camera is calibrated; its place on the boat stays the same."""
    assert SEE['camera']['mount_x'] == DESIGN['camera']['mount_x'] == CFG['camera']['mount_x']


def test_nozzle_position_and_aim():
    p = {'nozzle_x': 0.7, 'nozzle_y': -0.1}                      # 0.1 m to starboard: east of the middle when heading north
    assert nozzle_at(0, 0, 0, p) == pytest.approx((0.7, 0.1))
    assert nozzle_at(0, 0, math.pi / 2, p) == pytest.approx((-0.1, 0.7))
    cfg = {'design': {'payload': p}}
    assert aim(NavState(0, 0, 0, 0), 2.7, 0.1, cfg) == pytest.approx(0)          # straight ahead of the nozzle, not of the boat
    assert aim(NavState(0, 0, 0, 0), 1.7, 1.1, cfg) == pytest.approx(math.pi / 4)
    pay = CFG['design']['payload']
    assert 0 < pay['nozzle_x'] < DESIGN['hull']['loa'] / 2 and abs(pay['nozzle_y']) < DESIGN['hull']['overall_beam'] / 2


def test_nozzle_servo_pulses_and_position():
    pytest.importorskip('pymavlink')
    from helm.drivers.mavlink import MavlinkVehicle, mav
    origin = (36.8585, -76.348)
    make = lambda **pan: MavlinkVehicle('udpin:127.0.0.1:0', origin, pan={**CFG['onboard']['nozzle_servo'], 'max_deg': 60, **pan})
    v = make()
    try:
        us = lambda v, deg: v._pan_us(math.radians(deg))
        assert [us(v, d) for d in (0, 30, 60, 90, -90)] == [1500, 1722, 1944, 1944, 1056]     # 270 degree servo, stopped at 60
        # 300 m from the origin a flat earth of 111319 m per degree is 1 m out; the driver must agree with the comms link's map
        lat, lon = LocalFrame(*origin).to_latlon(300.0, -200.0)
        now = v.clock()
        v._offset = 0.0
        v.msg['GLOBAL_POSITION_INT'] = now, mav.MAVLink_global_position_int_message(0, round(lat * 1e7), round(lon * 1e7), 0, 0, 100, 0, 0, 0)
        v.msg['ATTITUDE'] = now, mav.MAVLink_attitude_message(0, 0, 0, 0, 0, 0, 0)
        n = v.state()
        assert (n.x, n.y, n.u) == pytest.approx((300, -200, 1.0), abs=0.02)
    finally:
        v.close()
    v = make(sign=-1, centre_us=1480)
    try:
        assert v._pan_us(math.radians(30)) == 1258
    finally:
        v.close()
