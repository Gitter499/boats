"""Lat/lon <-> local metres (x north, y east) on a WGS84 tangent plane at the course origin.

Exact ECEF projection for points on the ellipsoid; the inverse iterates to < 1 um. Compared with geodesic
distance and azimuth the error stays below 0.1 mm within 2 km (tests/test_comms_geo.py).
"""
from __future__ import annotations
from math import cos, degrees, radians, sin, sqrt

_A = 6378137.0
_E2 = 6.69437999014e-3


def _ecef(lat: float, lon: float) -> tuple[float, float, float]:
    n = _A / sqrt(1 - _E2 * sin(lat) ** 2)
    return n * cos(lat) * cos(lon), n * cos(lat) * sin(lon), n * (1 - _E2) * sin(lat)


class LocalFrame:
    def __init__(self, lat0: float, lon0: float):
        self.lat0, self.lon0 = lat0, lon0
        self._p, self._l = radians(lat0), radians(lon0)
        self._o = _ecef(self._p, self._l)
        w = sqrt(1 - _E2 * sin(self._p) ** 2)
        self._rm, self._rn = _A * (1 - _E2) / w ** 3, _A / w     # meridian and prime-vertical radii

    def to_local(self, lat: float, lon: float) -> tuple[float, float]:
        X, Y, Z = _ecef(radians(lat), radians(lon))
        dx, dy, dz = X - self._o[0], Y - self._o[1], Z - self._o[2]
        sp, cp, sl, cl = sin(self._p), cos(self._p), sin(self._l), cos(self._l)
        return -sp * cl * dx - sp * sl * dy + cp * dz, -sl * dx + cl * dy

    def to_latlon(self, x: float, y: float) -> tuple[float, float]:
        lat, lon = self._p, self._l
        for _ in range(8):
            ex, ey = self.to_local(degrees(lat), degrees(lon))
            dx, dy = x - ex, y - ey
            lat += dx / self._rm
            lon += dy / (self._rn * cos(lat))
            if abs(dx) + abs(dy) < 1e-7:
                break
        return degrees(lat), degrees(lon)
