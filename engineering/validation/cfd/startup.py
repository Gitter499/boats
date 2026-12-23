"""How long must a run last? Linear unsteady wave theory for a hull started impulsively at full speed, like the CFD.

Wave drag grows from zero and overshoots its steady value; the error left at time t depends on speed and hull only.
  R(t) = C int_0^t ds int dk dtheta  k cos(theta) A(k, theta) sin(w s) sin(k V cos(theta) s),   w = sqrt(g k)
Thin ship:       A = w |source transform|^2          Planing bottom:  A = k^2 / w |pressure transform|^2
For t -> infinity this is the steady wave drag (Michell's integral for the thin ship), used here to normalise.
The RoboBoat is modelled as two parabolic (Wigley-type) hulls, the race boat as a smooth rectangular pressure patch, so the result
is a time scale and an order of magnitude, not a drag. Run: python startup.py
"""
import numpy as np
import cases

G = 9.80665


def integrand(kind, V, L, B, T=.05, sep=0.0):
    """callable (k, theta) -> k cos(theta) A(k, theta)"""
    def f(k, th):
        kx, ky, w = k * np.cos(th), k * np.sin(th), np.sqrt(G * k)
        if kind == 'thin':
            a = np.maximum(kx * L / 2, 1e-6)
            X = (np.sin(a) - a * np.cos(a)) / a ** 2                                     # transform of the slope of 1 - (2x/L)^2
            q = np.maximum(k * T, 1e-9)
            Z = (1 - np.exp(-q)) / q - (1 / q * (1 - 2 / q + 2 / q ** 2) - 2 / q ** 3 * np.exp(-q))   # int (1 - z^2) e^(kTz), z = -1..0
            Z = np.where(q < 1e-2, 2 / 3 - q / 4, Z)
            H = (X * Z) ** 2 * (4 * np.cos(ky * sep / 2) ** 2 if sep else 1)
            return kx * w * H
        e = .06 * B                                                                      # smoothing of the patch edge
        H = (np.sinc(kx * L / 2 / np.pi) * np.sinc(ky * B / 2 / np.pi)) ** 2 * np.exp(-(k * e) ** 2)
        return kx * k ** 2 / w * H
    return f


def history(kind, V, L, B, T=.05, sep=0.0, t_end=60., n=2400, nk=700, nth=96):
    """time and wave drag / steady wave drag"""
    f = integrand(kind, V, L, B, T, sep)
    x, wx = np.polynomial.legendre.leggauss(nth)
    th, wt = np.pi / 4 * (x + 1), np.pi / 4 * wx
    kmax = 60 / min(B if kind != 'thin' else T, L)
    u = np.linspace(0, 1, nk + 1)[1:] - .5 / nk
    k, wk = kmax * u ** 2, kmax * 2 * u / nk
    K, TH = np.meshgrid(k, th, indexing='ij')
    F = f(K, TH) * wk[:, None] * wt[None]
    w, O = np.sqrt(G * K), K * V * np.cos(TH)
    t = np.linspace(0, t_end, n)
    ker = np.array([(F * np.sin(w * s) * np.sin(O * s)).sum() for s in t])
    R = np.r_[0, np.cumsum((ker[1:] + ker[:-1]) / 2 * np.diff(t))]
    # steady value: w = k V cos(theta), int dk delta(w - O) = 2 / (V cos(theta))
    k0 = G / (V * np.cos(th)) ** 2
    ok = k0 < kmax
    R8 = np.pi / 2 * (f(k0, th) * 2 / (V * np.cos(th)) * wt)[ok].sum()
    return t, R / R8


def table(items, stops=(3, 5, 7, 10, 14, 20)):
    out = []
    for lab, kind, V, L, B, T, sep, ref in items:
        tu = ref / V
        t, r = history(kind, V, L, B, T, sep, t_end=max(stops) * tu * 1.02)
        mean = [float(np.trapezoid(r[(t >= (s - 1) * tu) & (t <= s * tu)], t[(t >= (s - 1) * tu) & (t <= s * tu)]) /
                      np.ptp(t[(t >= (s - 1) * tu) & (t <= s * tu)])) - 1 for s in stops]
        out.append(dict(case=lab, speed=V, wave_period_flow_throughs=float(8 * np.pi * V / G / tu), stops=list(stops), wave_drag_error_pct=[100 * m for m in mean]))
    return out


def cases_table():
    q, r = cases.pep_data(), cases.robo_data('cat')
    it = [('Wigley verification', 'thin', cases.wigley()[0]['speed'], 4., .4, .25, 0, 4.)]
    for v in (1.5, 2., 2.5):
        it.append((f'RoboBoat {v:g} m/s', 'thin', v, r['L'], r['B'], r['T'], r['sep'], r['L']))
    for v in (3., 4., 5., 6., 10.):
        e = cases.pep_savitsky(v, q)
        lm = e['keel_wetted'] * .8
        it.append((f'Race boat {v:g} m/s', 'patch', v, lm, q['B'], .05, 0, q['L']))
    return table(it)


if __name__ == '__main__':
    print('error of the wave drag averaged over the last flow-through time, % of steady wave drag')
    for x in cases_table():
        print(f"{x['case']:22s} start-up wave period {x['wave_period_flow_throughs']:5.1f} | " + '  '.join(f'{s}: {e:+6.1f}' for s, e in zip(x['stops'], x['wave_drag_error_pct'])))
