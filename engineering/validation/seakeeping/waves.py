"""Wind-wave spectra for sheltered water, effective fetch from the shoreline polygons, and wave trains for the time-domain model."""
import json
from pathlib import Path
import numpy as np
from navarch import G

HERE = Path(__file__).resolve().parent


def jonswap_fetch(u10, fetch):
    """Hasselmann et al. (1973) fetch-limited growth: significant height [m], peak period [s]. fetch in metres."""
    x = G * fetch / u10 ** 2
    return .0016 * np.sqrt(x) * u10 ** 2 / G, .2857 * x ** (1 / 3) * u10 / G


def jonswap(w, hs, tp, gamma=3.3):
    """One-sided spectrum S(omega), scaled so 4 sqrt(m0) = hs."""
    wp = 2 * np.pi / tp
    s = np.where(w <= wp, .07, .09)
    shape = w ** -5.0 * np.exp(-1.25 * (wp / w) ** 4) * gamma ** np.exp(-(w - wp) ** 2 / (2 * s ** 2 * wp ** 2))
    g = np.linspace(.3 * wp, 12 * wp, 4000)
    sg = np.where(g <= wp, .07, .09)
    m0 = np.trapezoid(g ** -5.0 * np.exp(-1.25 * (wp / g) ** 4) * gamma ** np.exp(-(g - wp) ** 2 / (2 * sg ** 2 * wp ** 2)), g)
    return shape * hs ** 2 / 16 / m0


def train(hs, tp, heading=180.0, n=24, seed=0, wmax=3.2, spread=0.0):
    """Component table for strip._wave. heading [deg] is the direction the waves travel relative to +X: 180 = head sea, 0 = following.
    Frequencies are the centres of equal-energy bands, jittered, so few components still give a non-repeating record."""
    rng = np.random.default_rng(seed)
    wp = 2 * np.pi / tp
    g = np.linspace(.5 * wp, wmax * wp, 3000)
    S = jonswap(g, hs, tp)
    c = np.cumsum(S) / S.sum()
    q = (np.arange(n) + rng.uniform(.1, .9, n)) / n
    w = np.interp(q, c, g)
    a = np.full(n, hs / 4 * np.sqrt(2 / n))
    d = np.radians(heading) + (rng.normal(0, np.radians(spread), n) if spread else 0)
    d = d * np.ones(n)
    return np.c_[a, w, w ** 2 / G, np.cos(d), np.sin(d), rng.uniform(0, 2 * np.pi, n)]


def effective_fetch(f, dirs, wind_from):
    """Saville's cosine-weighted effective fetch over +-45 deg. f: straight-line fetch [m] at the bearings dirs [deg]."""
    r = np.radians((np.asarray(dirs) - wind_from + 180) % 360 - 180)
    k = np.abs(r) <= np.radians(45.1)
    return float((np.asarray(f)[k] * np.cos(r[k]) ** 2).sum() / np.cos(r[k]).sum())


def site(name): return json.loads((HERE / 'sites.json').read_text())[name]
