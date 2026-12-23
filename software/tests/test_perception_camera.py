"""Camera model: projection round trip against OpenCV, attitude compensation, range fusion, water-plane gating."""
import math

import cv2
import numpy as np
import pytest

from helm.perception.camera import CameraModel

DIST = (-0.28, 0.09, 0.0008, -0.0005, -0.012)


def cam(dist=(0, 0, 0, 0, 0)):
    return CameraModel.from_config({'hfov_deg': 80, 'width': 1280, 'height': 720, 'mount_x': 0.35, 'mount_z': 0.70,
                                    'pitch_deg': -5, 'dist': dist})


@pytest.mark.parametrize('dist', [(0, 0, 0, 0, 0), DIST])
@pytest.mark.parametrize('roll,pitch', [(0, 0), (0.12, -0.06), (-0.2, 0.08)])
def test_project_and_rays_are_inverse(dist, roll, pitch):
    c, rng = cam(dist), np.random.default_rng(0)
    pts = np.column_stack([rng.uniform(3, 20, 200), rng.uniform(-6, 6, 200), rng.uniform(-1, 0, 200)])
    uv, z = c.project(pts, roll, pitch)
    ok = (z > 0) & (uv[:, 0] > 0) & (uv[:, 0] < 1280) & (uv[:, 1] > 0) & (uv[:, 1] < 720)
    assert ok.sum() > 50
    want = pts[ok] - c.origin(roll, pitch)
    want /= np.linalg.norm(want, axis=1, keepdims=True)
    assert np.abs(c.rays(uv[ok], roll, pitch) - want).max() < 1e-3


def test_projection_matches_opencv():
    c = cam(DIST)
    pts_cam = np.random.default_rng(1).uniform((-2, -1, 4), (2, 1, 10), (50, 3))
    want, _ = cv2.projectPoints(pts_cam, np.zeros(3), np.zeros(3), c._K, c._D)
    level = pts_cam @ c._mount_rot.T + c.origin()
    assert np.abs(c.project(level)[0] - want.reshape(-1, 2)).max() < 1e-6


def test_sign_conventions():
    c = cam()
    (u, v), = c.project([(10, 3, 0)])[0]
    assert u > 640                                              # starboard is right in the image
    assert v > c.horizon_v(u)                                   # water is below the horizon
    assert c.horizon_v(640, pitch=0.1) > c.horizon_v(640)       # bow up: horizon moves down in the frame
    assert c.horizon_v(1200, roll=0.1) < c.horizon_v(80, roll=0.1)  # starboard down: right side of the horizon rises


@pytest.mark.parametrize('roll,pitch', [(0, 0), (0.1, 0.05), (-0.1, -0.05)])
@pytest.mark.parametrize('r,brg', [(2.5, 0.3), (6, -0.5), (12, 0.1)])
def test_waterline_and_size_ranges_are_exact_without_noise(roll, pitch, r, brg):
    c, D = cam(DIST), 0.30
    x, y = r * math.cos(brg), r * math.sin(brg)
    o = c.origin(roll, pitch)
    perp = np.array([-(y - o[1]), x - o[0]]) / math.hypot(x - o[0], y - o[1])
    (u, v), a, b = c.project([(x, y, 0), (x - perp[0] * D / 2, y - perp[1] * D / 2, 0),
                              (x + perp[0] * D / 2, y + perp[1] * D / 2, 0)], roll, pitch)[0]
    # locate() assumes a level width; roll turns the baseline, so give it the rotated length
    f = c.locate(u, v, math.hypot(*(b - a)), D, 0.05, roll, pitch)
    assert abs(f.r_water - r) < 0.02 * r and abs(f.r_size - r) < 0.03 * r
    assert abs(f.bearing - brg) < 0.004 and f.disagreement < 0.5
    assert abs(f.range - r) < 0.03 * r


def test_uncompensated_pitch_ruins_the_waterline_range_and_compensation_fixes_it():
    c, pitch = cam(), math.radians(2)
    (u, v), = c.project([(8, 0, 0)], 0, pitch)[0]
    assert abs(math.hypot(*c.water_point(u, v, 0, pitch)) - 8) < 1e-6
    p = c.water_point(u, v)
    assert p is None or abs(math.hypot(*p) - 8) > 2


def test_reported_sigma_matches_monte_carlo():
    c, rng, D = cam(), np.random.default_rng(2), 0.35
    for r in (3, 6, 12):
        err, sig = [], []
        for _ in range(400):
            att = rng.normal(0, 0.012, 2)
            size = D * (1 + rng.normal(0, 0.08))
            (u, v), (ua, _), (ub, _) = c.project([(r, 0, 0), (r, -size / 2, 0), (r, size / 2, 0)], 0, att[1])[0]
            f = c.locate(u, v + rng.normal(0, 1), ub - ua + rng.normal(0, 1), D, 0.08)
            err.append(f.range - r); sig.append(f.range_sigma)
        assert 0.6 < np.std(err) / np.mean(sig) < 1.3, (r, np.std(err), np.mean(sig))


def test_objects_off_the_water_plane_disagree():
    c = cam()
    for r, z, bad in ((8, 0, False), (14, 0, False), (8, -1.2, True), (5, -0.6, True)):
        (u, v), (a, _), (b, _) = c.project([(r, 0, z), (r, -.15, z), (r, .15, z)])[0]
        f = c.locate(u, v, b - a, 0.30, 0.08)
        assert (f.disagreement > 3) == bad, (r, z, f)
    # a 3 m red tent 100 m away on the shore is as wide as a buoy at 10 m but sits on the horizon
    (u, v), (a, _), (b, _) = c.project([(100, 0, 0), (100, -1.5, 0), (100, 1.5, 0)])[0]
    assert c.locate(u, v, b - a, 0.30, 0.08).disagreement > 3


def test_an_edge_above_the_lens_ranges_as_well_as_the_waterline():
    """Top of a dock banner, 0.93 m above the water, with the lens at 0.70 m."""
    c = cam()
    for r in (3.0, 6.0, 10.0):
        uv, _ = c.project([(r, -.305, -.93), (r, .305, -.93), (r, 0, -.93)], .02, -.01)
        w = math.hypot(*(uv[1] - uv[0]))
        f = c.locate(uv[2, 0], uv[2, 1], w, .61, .1, .02, -.01, elevation=.93)
        assert f.range == pytest.approx(r, rel=.02) and f.disagreement < .3
        low = c.project([(r, 0, 0)], .02, -.01)[0][0]             # the same width seen at the waterline is not a banner top
        assert c.locate(low[0], low[1], w, .61, .1, .02, -.01, elevation=.93).disagreement > 3
