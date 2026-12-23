import sys, pathlib, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
warnings.filterwarnings('ignore')
import numpy as np, pytest
from navarch import bseries, savitsky as sv, slender, stationkeeping as sk, drivetrain as dt, G


def test_bseries_published_points():
    # Read from the published B4-70 P/D=1.0 open-water chart (chart-reading tolerance)
    assert bseries.kt(0.0, 1.0, .70, 4) == pytest.approx(0.455, abs=0.01)
    assert bseries.kq(0.0, 1.0, .70, 4) == pytest.approx(0.0675, abs=0.002)
    j = np.linspace(.3, 1.0, 71)
    assert np.max(bseries.eta(j, 1.0, .70, 4)) == pytest.approx(0.69, abs=0.02)


@pytest.mark.parametrize('pd', [.8, 1.0, 1.2, 1.4])
def test_bseries_physical(pd):
    j = np.linspace(0, 1.6, 161)
    k = bseries.kt(j, pd, .6, 3)
    assert np.all(np.diff(k) < 0)                      # thrust falls monotonically with J
    j0 = np.interp(0, -k, j)
    assert pd < j0 < pd * 1.18                         # zero thrust slightly above geometric pitch
    pos = k > 0.02
    assert np.all(bseries.eta(j[pos], pd, .6, 3) < 0.82)


@pytest.mark.parametrize('v,mass,beta', [(8, 42, 14), (10, 42, 14), (12, 42, 14), (9, 60, 20)])
def test_savitsky_vs_openplaning(v, mass, beta):
    op = pytest.importorskip('openplaning')
    h = sv.PlaningHull(mass=mass, beam=.5, deadrise=beta, lcg=.8, vcg=.12, shaft_angle=0.0, shaft_arm=0.0,
                       rho=1025, dcf=.0, air_area=0, appendage_area=0, spray_factor=1.0)
    mine = sv.equilibrium(h, v)
    b = op.PlaningBoat(speed=v, weight=mass * G, beam=.5, lcg=.8, vcg=.12, r_g=.5, beta=beta, epsilon=0,
                       vT=0.0, lT=0.0, rho=1025, nu=1.05e-6, ahr=0)
    b.get_steady_trim()
    b.get_forces()
    theirs_tau = b.tau
    theirs_drag = abs(b.hydrodynamic_force[0] + b.skin_friction[0])
    print(v, mass, beta, 'mine', mine['tau'], mine['drag'], 'openplaning', theirs_tau, theirs_drag)
    assert mine['tau'] == pytest.approx(theirs_tau, abs=0.6)
    assert mine['drag'] == pytest.approx(theirs_drag, rel=0.12)


def test_michell_wigley():
    """Wigley hull L/B=10, B/T=1.6: linear theory Cw at Fn=0.316 ~ 1.7e-3, large hump near Fn 0.5 (~4e-3)."""
    L = 1.0; B = .1; T = .0625
    x = np.linspace(-.5, .5, 161); z = np.linspace(-T, 0, 41)
    y = B / 2 * np.outer(1 - (2 * x / L) ** 2, 1 - (z / T) ** 2)
    s = slender.hydrostatics(x, z, y)['wetted']
    cw = {}
    for fn in (.316, .5, 1.0):
        v = fn * np.sqrt(G * L)
        cw[fn] = slender.michell(x, z, y, v, 1000) / (.5 * 1000 * v ** 2 * s)
    print(cw)
    assert 1.0e-3 < cw[.316] < 2.6e-3
    assert 3.0e-3 < cw[.5] < 6.0e-3
    assert cw[1.0] < cw[.5]


def test_xconfig_full_rank_and_symmetry():
    b = sk.allocation_matrix(.5, .3, 35)
    assert np.linalg.matrix_rank(b) == 3
    fwd = sk.max_force(b, (1, 0, 0), 40, 32)
    assert fwd == pytest.approx(4 * 40 * np.cos(np.radians(35)), rel=1e-6)
    assert sk.max_force(b, (0, 1, 0), 40, 32) == pytest.approx(sk.max_force(b, (0, -1, 0), 40, 32), rel=1e-6)


def test_porpoising_limit_matches_published_curves():
    """Savitsky fig. 18 at 10 deg deadrise, sqrt(CL/2)=0.179: 4.1 deg; Celano (1998) gives 3.2 deg. We must return the lower."""
    from navarch.savitsky import porpoising_limit
    assert abs(porpoising_limit(2 * .179 ** 2, 10) - 3.2) < 0.15
    x = np.linspace(.13, .30, 12)
    lim = [porpoising_limit(2 * q * q, 15) for q in x]
    assert all(np.diff(lim) > 0) and porpoising_limit(.08, 20) > porpoising_limit(.08, 10)


def test_box_barge_trim_matches_closed_form():
    """Box 2.0 x 0.5 m, draft 0.10 m, CG 20 mm aft of midships and 0.15 m above the keel."""
    from shapely.geometry import box
    from scipy.optimize import brentq
    from navarch import sections as S
    L, B, T, kg, off = 2.0, .5, .10, .15, .02
    st = [(x, box(-B / 2, 0, B / 2, .3)) for x in np.linspace(0, L, 401)]
    r = S.float_at(st, 1000 * L * B * T, L / 2 - off, kg, 1000)
    # wedge: centroid shift aft = L^2 tan(t)/(12T), height T/2 + L^2 tan^2(t)/(24T)
    f = lambda t: (-L ** 2 * np.tan(t) / (12 * T) + off) * np.cos(t) - (T / 2 + L ** 2 * np.tan(t) ** 2 / (24 * T) - kg) * np.sin(t)
    t = np.degrees(brentq(f, 0, .3))
    assert abs(r['trim'] - t) < 0.01 * t
