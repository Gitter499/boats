"""Hand of the propeller model, read from the shape itself. x forward, y to port, z up."""
import sys
from pathlib import Path
import numpy as np
import pytest

cq = pytest.importorskip('cadquery')
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'shared/cad'))
from propeller import propeller    # noqa: E402


def helix_sign(p, r0=42, r1=48):
    """+1 when the blade climbs forward (+x) as it turns about +x, which takes the top blade from up to starboard: clockwise seen from aft, right-handed."""
    ring = cq.Workplane('YZ', origin=(-60, 0, 0)).circle(r1).circle(r0).extrude(120)
    out = []
    for blade in p.intersect(ring).solids().vals():
        v = np.array([q.toTuple() for q in blade.tessellate(.2, .3)[0]])
        c = np.arctan2(np.sin(np.arctan2(v[:, 2], v[:, 1])).mean(), np.cos(np.arctan2(v[:, 2], v[:, 1])).mean())
        t = np.angle(np.exp(1j * (np.arctan2(v[:, 2], v[:, 1]) - c)))
        out.append(np.sign(np.cov(t, v[:, 0])[0, 1]))
    return out


@pytest.mark.parametrize('hand', [1, -1])
def test_hand(hand):
    assert helix_sign(propeller(d=130, z=3, hub_d=24, hub_l=32, hand=hand)) == [hand] * 3


def test_front_edge_of_the_top_blade_is_to_starboard():
    """The rule a builder can check by eye: right-handed, seen from aft, the edge nearer the bow is on the right."""
    v = np.array([q.toTuple() for q in propeller(d=130, z=1, hub_d=24, hub_l=32, skew=0, hand=1).val().tessellate(.2, .3)[0]])
    v = v[np.hypot(v[:, 1], v[:, 2]) > 30]
    assert v[v[:, 0].argmax(), 1] < v[v[:, 0].argmin(), 1]


def test_default_is_right_handed():
    assert helix_sign(propeller(z=2)) == [1, 1]
