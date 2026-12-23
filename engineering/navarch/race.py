"""Point-mass race simulation: straights between two marks with 180-degree turns."""
import numpy as np
from . import M_PER_MILE, G


def race_time(v_cruise, v_turn, r_turn, thrust_avail, drag, mass, leg=402.336, distance=2 * M_PER_MILE,
              dt=0.02, decel=1.5, overshoot=4.0):
    """leg: mark spacing. drag(v) [N], thrust_avail(v) [N]. overshoot: extra metres per turn."""
    n_legs = int(round(distance / leg))
    v, t, e = 0.0, 0.0, 0.0
    log = []
    for k in range(n_legs):
        s = 0.0
        brake = (v_cruise ** 2 - v_turn ** 2) / (2 * decel)
        while s < leg:
            last = k == n_legs - 1
            target = v_cruise if (last or leg - s > brake) else np.sqrt(max(v_turn ** 2 + 2 * decel * (leg - s), 0.1))
            d = drag(max(v, 0.3))
            f = min(thrust_avail(v), d + mass * 1.05 * 2.5 * (target - v)) if target > v else max(d - mass * decel, 0)
            v += (f - d) / (mass * 1.05) * dt
            s += v * dt
            t += dt
            log.append((t, v, f))
        if k < n_legs - 1:
            arc = np.pi * r_turn + overshoot
            tt = arc / v_turn
            f = drag(v_turn) * 1.5
            t += tt
            v = v_turn
            log.append((t, v, f))
    return t, np.array(log)
