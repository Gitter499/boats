"""LocalFrame against an independent method: Vincenty's inverse geodesic on WGS84."""
import math
import random

from helm.comms.geo import LocalFrame


def vincenty(lat1, lon1, lat2, lon2):
    """Distance [m] and initial azimuth [rad]; converges to about 0.01 mm at these ranges."""
    a, f = 6378137.0, 1 / 298.257223563
    b = a * (1 - f)
    U1, U2 = (math.atan((1 - f) * math.tan(math.radians(p))) for p in (lat1, lat2))
    L = lam = math.radians(lon2 - lon1)
    s1, c1, s2, c2 = math.sin(U1), math.cos(U1), math.sin(U2), math.cos(U2)
    for _ in range(100):
        sl, cl = math.sin(lam), math.cos(lam)
        ss = math.hypot(c2 * sl, c1 * s2 - s1 * c2 * cl)
        if ss == 0:
            return 0.0, 0.0
        cs = s1 * s2 + c1 * c2 * cl
        sig = math.atan2(ss, cs)
        sa = c1 * c2 * sl / ss
        ca2 = 1 - sa * sa
        cm = cs - 2 * s1 * s2 / ca2
        C = f / 16 * ca2 * (4 + f * (4 - 3 * ca2))
        new = L + (1 - C) * f * sa * (sig + C * ss * (cm + C * cs * (2 * cm * cm - 1)))
        if abs(new - lam) < 1e-14:
            break
        lam = new
    u2 = ca2 * (a * a - b * b) / (b * b)
    A = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2)))
    B = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)))
    ds = B * ss * (cm + B / 4 * (cs * (2 * cm ** 2 - 1) - B / 6 * cm * (4 * ss ** 2 - 3) * (4 * cm ** 2 - 3)))
    return b * A * (sig - ds), math.atan2(c2 * math.sin(lam), c1 * s2 - s1 * c2 * math.cos(lam))


def test_local_frame_accuracy():
    rng = random.Random(1)
    worst_fwd = worst_inv = 0.0
    # Sarasota (RoboBoat), Portsmouth VA (PEP), Pittsburgh (home)
    for lat0, lon0 in ((27.3747, -82.4528), (36.8354, -76.2983), (40.4406, -79.9959)):
        fr = LocalFrame(lat0, lon0)
        for _ in range(500):
            x, y = rng.uniform(-1414, 1414), rng.uniform(-1414, 1414)
            lat, lon = fr.to_latlon(x, y)
            xb, yb = fr.to_local(lat, lon)
            worst_inv = max(worst_inv, math.hypot(xb - x, yb - y))
            s, az = vincenty(lat0, lon0, lat, lon)
            worst_fwd = max(worst_fwd, math.hypot(s * math.cos(az) - x, s * math.sin(az) - y))
    print(f'worst error within 2 km: {worst_fwd * 1e3:.3f} mm against geodesic, round trip {worst_inv * 1e3:.6f} mm')
    assert worst_fwd < 0.001
    assert worst_inv < 1e-5
    x, y = LocalFrame(27.0, -82.0).to_local(27.001, -81.999)
    assert x > 0 and y > 0                                    # x north, y east
