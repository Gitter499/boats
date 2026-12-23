"""Link budget over water with a two-ray model: direct path plus one reflection with the Fresnel coefficient of fresh water, vertical polarisation."""
import cmath
import math

import numpy as np

C = 2.998e8
WATER = dict(eps=78.0, sigma=0.02)                                  # fresh river or lake water


def gamma_v(sin_g, f, eps=WATER['eps'], sigma=WATER['sigma'], horizontal=False):
    e = complex(eps, -sigma / (2 * math.pi * f * 8.854e-12))
    r = cmath.sqrt(e - 1 + sin_g ** 2)
    return (sin_g - r) / (sin_g + r) if horizontal else (e * sin_g - r) / (e * sin_g + r)


def gain_db(d, h1, h2, f, rough_m=0.0, gamma=None):
    """Path gain between isotropic antennas, dB. Waves of rms height rough_m weaken the reflection (Ament factor)."""
    k = 2 * math.pi * f / C
    r1, r2 = math.hypot(d, h1 - h2), math.hypot(d, h1 + h2)
    s = (h1 + h2) / r2
    g = gamma if gamma is not None else gamma_v(s, f)
    g *= math.exp(-2 * (k * rough_m * s) ** 2)
    field = cmath.exp(-1j * k * r1) / r1 + g * cmath.exp(-1j * k * r2) / r2
    return 20 * math.log10(abs(field) / (2 * k))


def worst_gain(d, h1, h2, f):
    """Lowest value while the boat heaves +-0.1 m and moves by 3 % in range: a boat sits in a null only for a moment, but it does sit there."""
    return min(gain_db(x, h1, h2 + dz, f, r) for x in np.linspace(0.97 * d, 1.03 * d, 7) for dz in np.linspace(-0.1, 0.1, 9) for r in (0, 0.05) if h2 + dz > 0.05)


# loss: hand, body and pocket at the person's end plus aim and polarisation at the boat's end, dB. Sensitivities: receiver data in the sources of report.md.
LINKS = {
    'kill link 915 MHz': dict(f=911e6, p=22, gt=0, gr=2, sens=-117, loss=10, h1=1.2),
    'RC 2.4 GHz, 250 Hz': dict(f=2.44e9, p=20, gt=2, gr=2, sens=-108, loss=13, h1=1.2),
    'RC 2.4 GHz, 50 Hz': dict(f=2.44e9, p=20, gt=2, gr=2, sens=-115, loss=13, h1=1.2),
    'WiFi 5.8 GHz, 6 Mbit/s': dict(f=5.785e9, p=17, gt=2, gr=4, sens=-92, loss=6, h1=3.0),          # boat router to shore antenna, the weaker direction
    'WiFi 5.8 GHz, 58 Mbit/s': dict(f=5.785e9, p=17, gt=2, gr=4, sens=-77, loss=6, h1=3.0)}
BOATS = {'roboboat': dict(range_m=150, h=0.64, tests=(50, 150, 300)), 'pep': dict(range_m=500, h=0.60, tests=(200, 500, 1000))}


def margin(link, d, h2):
    k = LINKS[link]
    return k['p'] + k['gt'] + k['gr'] - k['loss'] + worst_gain(d, k['h1'], h2, k['f']) - k['sens']


def height_needed(link, d, want=10.0):
    for h in np.arange(0.15, 3.0, 0.05):
        if min(margin(link, x, h) for x in np.linspace(0.3 * d, d, 8)) >= want:
            return float(h)
    return math.inf


def reach(link, h2, want=0.0):
    ds = np.geomspace(20, 20000, 90)
    ok = [d for d in ds if margin(link, d, h2) >= want]
    first_bad = next((d for d in ds if margin(link, d, h2) < want), 20000)
    return float(first_bad), float(max(ok) if ok else 0)


def verify():
    f = 900e6
    lam = C / f
    pr = 10 * math.log10((1e-3 / 1e-3) * 1)                         # Rappaport example 4.6: E0 = 1e-3 V/m at 1 km, d = 5 km, ht 50 m, hr 1.5 m, gain 2.55 dB
    e0, d0, d, ht, hr = 1e-3, 1000.0, 5000.0, 50.0, 1.5
    pt_dbm = 10 * math.log10(e0 ** 2 * 4 * math.pi * d0 ** 2 / 377 * 1000)      # isotropic power that gives this field
    exact = pt_dbm + 2.55 + gain_db(d, ht, hr, f, gamma=-1.0) + pr
    free = gain_db(100.0, 1e4, 1e4 + 1e-9, f, gamma=0.0)
    far = gain_db(20000.0, 2.0, 1.0, f, gamma=-1.0)
    br = math.degrees(math.asin(1 / math.sqrt(81)))                 # Brewster (pseudo) angle for eps 80: grazing asin(1/sqrt(1+eps))
    ang = np.linspace(1, 20, 4000)
    num = ang[np.argmin([abs(gamma_v(math.sin(math.radians(a)), 2.4e9, 80.0, 0.0)) for a in ang])]
    return [dict(case='Two-ray received power, 900 MHz, 5 km, 50 m and 1.5 m', reference='Rappaport, Wireless Communications, example 4.6: -92.7 dBm (approximate form)', computed=exact, expected=-92.7, tol=1.0),
            dict(case='Free-space loss at 100 m, 900 MHz', reference='20 log(lambda / 4 pi d)', computed=free, expected=20 * math.log10(lam / (4 * math.pi * 100)), tol=0.1),
            dict(case='Far two-ray loss, 20 km, 2 m and 1 m', reference='20 log(h1 h2 / d2)', computed=far, expected=20 * math.log10(2 * 1 / 20000 ** 2), tol=0.1),
            dict(case='Angle of least reflection, vertical polarisation, eps 80', reference='asin(1/sqrt(81))', computed=float(num), expected=br, tol=0.5)]


def psd_check(p_dbm=22.0, bw_khz=500.0):
    """47 CFR 15.247(e): at most 8 dBm in any 3 kHz. LoRa spreads evenly over its bandwidth; 3 dB added for ripple."""
    return p_dbm - 10 * math.log10(bw_khz / 3) + 3


if __name__ == '__main__':
    for v in verify():
        print(v['case'], round(v['computed'], 2), round(v['expected'], 2))
    for b, x in BOATS.items():
        for k in LINKS:
            print(b, k, {d: round(margin(k, d, x['h']), 1) for d in x['tests']}, 'height for 10 dB', height_needed(k, x['range_m']), 'reach 0 dB', [round(r) for r in reach(k, x['h'])], '10 dB', round(reach(k, x['h'], 10)[0]))
    print('psd', psd_check())
