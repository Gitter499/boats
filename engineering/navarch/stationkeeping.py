"""Wind load and vectored-thruster authority for a 4-thruster X-configuration."""
import numpy as np
from scipy.optimize import linprog
from . import RHO_AIR


def wind_force(v_wind, area, cd=1.1):
    return 0.5 * RHO_AIR * v_wind ** 2 * area * cd


def allocation_matrix(half_l, half_b, toe_deg):
    """Columns: FP, FS, AP, AS thrusters. +x fwd, +y stbd, +n yaw to stbd (NED).
    toe_deg: angle of each thruster axis from the centreline; forward pair toed in, aft pair toed out."""
    a = np.radians(toe_deg)
    pos = np.array([[half_l, -half_b], [half_l, half_b], [-half_l, -half_b], [-half_l, half_b]])
    ang = np.array([a, -a, -a, a])
    d = np.c_[np.cos(ang), np.sin(ang)]
    n = pos[:, 0] * d[:, 1] - pos[:, 1] * d[:, 0]
    return np.vstack([d[:, 0], d[:, 1], n])


def max_force(bmat, direction, tmax_f, tmax_r):
    """Largest force along `direction` (3-vector X,Y,N) with the other axes balanced to zero ratio."""
    n = bmat.shape[1]
    # maximise s : B u = s*direction, -tr<=u<=tf
    c = np.r_[np.zeros(n), -1]
    aeq = np.c_[bmat, -np.asarray(direction, float)]
    r = linprog(c, A_eq=aeq, b_eq=np.zeros(3), bounds=[(-tmax_r, tmax_f)] * n + [(0, None)])
    return r.x[-1] if r.success else 0.0
