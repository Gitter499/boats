"""2-D blade-section data from XFOIL, cached: viscous polars (tripped boundary layer) and inviscid minimum pressure buckets."""
import hashlib, json, os, subprocess, tempfile
from pathlib import Path
import numpy as np
from common import OUT
from vlm import mean_a08

CACHE = OUT / 'xfoil_cache.json'
_c = json.loads(CACHE.read_text()) if CACHE.exists() else {}
# NACA 66 (DTMB modified) half-thickness / t_max, Brockett 1966
_X = np.array([0, .005, .0075, .0125, .025, .05, .075, .1, .15, .2, .25, .3, .35, .4, .45, .5, .55, .6, .65, .7, .75, .8, .85, .9, .95, .975, 1.0])
_T = np.array([0, .0665, .0812, .1044, .1466, .2066, .2525, .2907, .3521, .4, .4363, .4637, .4832, .4952, .5, .4962, .4846, .4653, .4383, .4035,
               .3612, .3110, .2532, .1877, .1143, .0748, .0333])


def coords(tc, fc, tform='naca66', mean='parabolic', n=70):
    x = .5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    if tform in ('naca4', 'naca4_sharp'):                    # 'naca4' carries the blunt trailing edge of shared/cad/propeller.py
        yt = 5 * tc * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1015 * x ** 4) + (.10 * tc * x if tform == 'naca4' else 0)
    else:
        from scipy.interpolate import PchipInterpolator
        yt = tc * PchipInterpolator(np.sqrt(_X), _T)(np.sqrt(x))
    yc = fc * (4 * x * (1 - x) if mean == 'parabolic' else mean_a08(x))
    return np.r_[np.c_[x, yc + yt][::-1], np.c_[x, yc - yt][1:]]


def _env():
    """The Ubuntu xfoil package traps harmless floating-point exceptions and aborts; a one-line preload turns the trap off."""
    so = OUT / 'nofpe.so'
    if not so.exists():
        subprocess.run(['gcc', '-shared', '-fPIC', '-o', str(so), str(Path(__file__).parent / 'data/nofpe.c')], check=False)
    return {**os.environ, 'LD_PRELOAD': str(so)} if so.exists() else dict(os.environ)


def _guard():
    """In the child before exec: at most 45 s of CPU, and die with the parent, so a looping xfoil can never outlive its caller."""
    import ctypes, resource, signal
    resource.setrlimit(resource.RLIMIT_CPU, (45, 50)); ctypes.CDLL(None).prctl(1, signal.SIGKILL)


def _run(xy, cmds, wait=60):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / 's.dat').write_text('sec\n' + '\n'.join('%.6f %.6f' % tuple(p) for p in xy))
        txt = 'PLOP\nG F\n\nLOAD s.dat\nPANE\nOPER\n' + cmds + '\n\nQUIT\n'
        try: subprocess.run(['xfoil'], input=txt, capture_output=True, text=True, cwd=d, timeout=wait, env=_env(), preexec_fn=_guard)
        except subprocess.TimeoutExpired: pass
        f = d / 'p.txt'
        if not f.exists(): return []
        rows = []
        for ln in f.read_text().splitlines()[12:]:
            q = ln.split()
            try: rows.append([float(v) for v in q[:7]])
            except ValueError: pass
        return rows


def _key(*a): return hashlib.md5(json.dumps(a).encode()).hexdigest()[:14]


def polar(tc, fc, re, tform='naca66', mean='parabolic', trip=.05):
    """alpha, cl, cd for a turbulent-from-5%-chord boundary layer. Extended beyond convergence with flat-plate normal force."""
    tc, fc, re = round(tc, 4), round(fc, 5), float('%.2g' % re)
    k = _key('pol', tc, fc, re, tform, mean, trip)
    if k not in _c:
        xy = coords(tc, fc, tform, mean)
        rows = []
        for rng in ('ASEQ 0 8 0.5', 'ASEQ 0 -6 -0.5'):
            rows += _run(xy, f'VISC {re:.0f}\nVPAR\nXTR {trip} {trip}\n\nITER 40\nPACC\np.txt\n\n{rng}\nPACC\n')
        rows = sorted({round(r[0], 3): r[:3] for r in rows}.values())
        _c[k] = rows; CACHE.write_text(json.dumps(_c))
    a = np.array(_c[k])
    if len(a) < 6:
        al = np.arange(-6, 9, 1.); a = np.c_[al, .1 * (al + 1.15 * 100 * fc), .009 + .0002 * al ** 2]
    # Beyond the converged range the thin nose separates: lift keeps rising at half slope to |cl| = 1.0 (rotating blades hold a
    # leading-edge bubble) and the nose suction is lost, so the drag grows as cl tan(alpha - alpha_sep).
    al, cl, cd = a.T
    def ext(x, i, sg):
        d = np.abs(x - al[i])
        L = sg * np.clip(sg * cl[i] + .055 * d, None, max(1.0, sg * cl[i])) * np.where(d > 25, np.cos(np.radians(d - 25)), 1)
        return L, cd[i] + .9 * np.abs(L) * np.tan(np.radians(np.minimum(d, 60)))
    hi = np.arange(al[-1] + 1, 46, 1.); lo = np.arange(-45, al[0], 1.)
    Lh, Dh = ext(hi, -1, 1); Ll, Dl = ext(lo, 0, -1)
    return np.r_[lo, al, hi], np.r_[Ll, cl, Lh], np.r_[Dl, cd, Dh]


def bucket(tc, fc, tform='naca66', mean='parabolic', alphas=np.arange(-6, 10.1, 1.0)):
    """Inviscid alpha, Cl, Cp_min table."""
    tc, fc = round(tc, 4), round(fc, 5)
    k = _key('cp', tc, fc, tform, mean, list(map(float, alphas)))
    if k not in _c:
        # CPMN written to the polar file only in viscous mode, so read the Cp distribution at each angle instead
        xy = coords(tc, fc, tform, mean, 90)
        _c[k] = _cpmin(xy, alphas); CACHE.write_text(json.dumps(_c))
    return np.array(_c[k])


def _cpmin(xy, alphas):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / 's.dat').write_text('sec\n' + '\n'.join('%.6f %.6f' % tuple(p) for p in xy))
        cmd = 'PLOP\nG F\n\nLOAD s.dat\nPANE\nOPER\nPACC\np.txt\n\n' + ''.join(f'ALFA {a:.3f}\nCPWR c{i}.txt\n' for i, a in enumerate(alphas)) + 'PACC\n\nQUIT\n'
        subprocess.run(['xfoil'], input=cmd, capture_output=True, text=True, cwd=d, timeout=60, env=_env(), preexec_fn=_guard)
        cl = {}
        for ln in (d / 'p.txt').read_text().splitlines()[12:]:
            q = ln.split()
            if len(q) > 3: cl[round(float(q[0]), 2)] = float(q[1])
        out = []
        for i, a in enumerate(alphas):
            f = d / f'c{i}.txt'
            if not f.exists() or round(float(a), 2) not in cl: continue
            cp = [float(l.split()[-1]) for l in f.read_text().splitlines() if l.strip() and l.split()[0].replace('.', '').replace('-', '').isdigit()]
            out.append([float(a), cl[round(float(a), 2)], min(cp)])
        return out


class Polars:
    """cl, cd at a blade's radii by interpolation between a few computed sections; also the thin-aerofoil zero-lift angle."""

    def __init__(self, blade, re07, rs=(.3, .5, .7, .9)):
        self.rs = np.array(rs); self.p = []; self.a0 = np.zeros(len(rs))
        W = lambda r: np.hypot(np.pi * r, .8)
        for r in rs:
            c = float(blade.chord(np.array([r]))[0]); tc = float(np.interp(r, blade.r, blade.t)) / c; fc = float(np.interp(r, blade.r, blade.f))
            if blade.camline is not None:
                s = np.linspace(0, 1, 101); fc = float(np.max(blade.camline(s, r) - np.interp(s, [0, 1], blade.camline(np.array([0, 1.]), r))))
            re = re07 * W(r) * c / (W(.7) * float(blade.chord(np.array([.7]))[0]))
            mean = 'parabolic' if blade.mean == 'parabolic' or blade.camline is not None else 'a08'
            A, L, D = polar(min(tc, .20), fc, re, 'naca4' if blade.tform == 'naca4' else 'naca66', mean)
            self.p.append((A, L, D))
        # thin-aerofoil zero-lift angle by quadrature on the actual mean line (Glauert)
        for i, r in enumerate(rs):
            th = np.linspace(0, np.pi, 801)[1:-1]; x = .5 * (1 - np.cos(th))
            fc = float(np.interp(r, blade.r, blade.f))
            if blade.camline is not None:
                s = np.linspace(0, 1, 101); fc = float(np.max(blade.camline(s, r) - np.interp(s, [0, 1], blade.camline(np.array([0, 1.]), r))))
            y = fc * (4 * x * (1 - x) if (blade.mean == 'parabolic' or blade.camline is not None) else mean_a08(x))
            dy = np.gradient(y, x)
            self.a0[i] = -np.trapezoid(dy * (np.cos(th) - 1), th) / np.pi

    def __call__(self, r, al):
        """al in radians (per strip)."""
        ad = np.degrees(al)
        cl = np.array([np.interp(ad, A, L) for A, L, D in self.p]); cd = np.array([np.interp(ad, A, D) for A, L, D in self.p])
        i = np.clip(np.searchsorted(self.rs, r) - 1, 0, len(self.rs) - 2)
        w = np.clip((r - self.rs[i]) / (self.rs[i + 1] - self.rs[i]), 0, 1); k = np.arange(len(r))
        return cl[i, k] * (1 - w) + cl[i + 1, k] * w, cd[i, k] * (1 - w) + cd[i + 1, k] * w

    def alpha0(self, r): return np.interp(r, self.rs, self.a0)
