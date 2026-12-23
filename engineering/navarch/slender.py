"""Thin-ship (Michell 1898) wave resistance for slender demihulls and catamarans,
plus ITTC-57 friction with form factor (Molland/Insel style).

Hull is given by offsets y(x, z) (half-breadth). Deep water. Good for L/B > ~6.
Catamaran interference is the standard linear 4*cos^2 factor on the wave spectrum.
"""
import numpy as np
from . import G
from .friction import cf_ittc57


def wigley_like(length, beam, draft, nx=81, nz=25, fullness=2.0, bilge=4.0, transom=0.0):
    """Generic demihull offsets. transom=fraction of max half-breadth kept at the stern."""
    x = np.linspace(-length / 2, length / 2, nx)
    z = np.linspace(-draft, 0, nz)
    xi = 2 * x / length
    fx = np.where(xi >= 0, 1 - np.abs(xi) ** fullness, 1 - (1 - transom) * np.abs(xi) ** fullness)
    fz = 1 - np.abs(z / draft) ** bilge
    return x, z, beam / 2 * np.outer(fx, fz)


def hydrostatics(x, z, y):
    vol = 2 * np.trapezoid(np.trapezoid(y, z, axis=1), x)
    awp = 2 * np.trapezoid(y[:, -1], x)
    it = 2 / 3 * np.trapezoid(y[:, -1] ** 3, x)
    # girth as arc length between the offsets, so that a flat bottom (a jump in y between two waterlines) is counted
    dyx = np.gradient(y, x, axis=0)
    seg = np.hypot(np.diff(y, axis=1), np.diff(z)[None, :]) * (y[:, 1:] > 1e-6)
    s = 2 * np.trapezoid(np.sum(seg * np.sqrt(1 + ((dyx[:, 1:] + dyx[:, :-1]) / 2) ** 2), axis=1), x)
    kb_num = 2 * np.trapezoid(np.trapezoid(y * (z - z[0]), z, axis=1), x)
    return dict(volume=vol, awp=awp, it_demi=it, wetted=s, kb=kb_num / vol)


def michell(x, z, y, v, rho, separation=None, ntheta=400):
    """Wave resistance of one hull, or a pair if separation (centreline spacing) is given."""
    k0 = G / v ** 2
    dyx = np.gradient(y, x, axis=0)
    th = np.linspace(0, np.pi / 2 - 0.02, ntheta)
    sec = 1 / np.cos(th)
    out = np.empty(ntheta)
    for i, s in enumerate(sec):
        ez = np.exp(k0 * s ** 2 * z)
        fz = np.trapezoid(dyx * ez, z, axis=1)
        p = np.trapezoid(fz * np.cos(k0 * s * x), x)
        q = np.trapezoid(fz * np.sin(k0 * s * x), x)
        amp = p * p + q * q
        if separation is not None:
            amp *= 4 * np.cos(0.5 * k0 * separation * np.sin(th[i]) * s ** 2) ** 2
        out[i] = amp * s ** 3
    return 4 * rho * G ** 2 / (np.pi * v ** 2) * np.trapezoid(out, th)


def total(x, z, y, v, rho, separation=None, form=1.25, dcf=0.0006):
    h = hydrostatics(x, z, y)
    n = 1 if separation is None else 2
    lwl = x[-1] - x[0]
    rf = 0.5 * rho * v ** 2 * n * h['wetted'] * (form * cf_ittc57(v, lwl) + dcf)
    rw = michell(x, z, y, v, rho, separation)
    return dict(total=rf + rw, friction=rf, wave=rw)
