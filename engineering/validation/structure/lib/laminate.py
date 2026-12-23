"""Classical laminate theory for plywood with glass, and ply-by-ply safety factors."""
import numpy as np


def Q_of(E1, E2, G12, nu12):
    n21 = nu12 * E2 / E1
    d = 1 - nu12 * n21
    return np.array([[E1 / d, nu12 * E2 / d, 0], [nu12 * E2 / d, E2 / d, 0], [0, 0, G12]])


class Laminate:
    """layers: list of (material dict, thickness mm, angle deg from material axis 1), from z=-t/2 upward.

    Material dict: E1 E2 G12 nu12 G13 G23 rho[t/mm3] and strengths ft fc (axial 1), fb (bending 1), ft2 fc2, fs, kind.
    """

    def __init__(self, layers, name=''):
        self.layers, self.name = layers, name
        self.t = sum(l[1] for l in layers)
        z = -self.t / 2
        self.A, self.B, self.D = np.zeros((3, 3)), np.zeros((3, 3)), np.zeros((3, 3))
        S = np.zeros((2, 2))
        self.zs, self.rt = [], 0
        for m, t, a in layers:
            c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
            Te = np.array([[c * c, s * s, c * s], [s * s, c * c, -c * s], [-2 * c * s, 2 * c * s, c * c - s * s]])
            Qb = Te.T @ Q_of(m['E1'], m['E2'], m['G12'], m['nu12']) @ Te
            z1 = z + t
            self.A += Qb * t
            self.B += Qb * (z1 ** 2 - z ** 2) / 2
            self.D += Qb * (z1 ** 3 - z ** 3) / 3
            Sg = np.diag([m['G13'], m['G23']])
            r = np.array([[c, s], [-s, c]])
            S += r.T @ Sg @ r * t
            self.zs.append((z, z1, Te, Q_of(m['E1'], m['E2'], m['G12'], m['nu12']), m))
            self.rt += m['rho'] * t
            z = z1
        self.S = S * self._kshear()

    def _kshear(self):
        """Shear correction from the energy of the parabolic-type shear flow of the actual stack (about axis 1 and 2, averaged)."""
        out = []
        for ax in (0, 1):
            E, Gs, zz = [], [], []
            n = 40
            for (z0, z1, Te, Q, m) in self.zs:
                a = Te.T @ Q @ Te
                g = (m['G13'] if (ax == 0) == (abs(Te[0, 0]) > .5) else m['G23'])
                for k in range(n):
                    zz.append(z0 + (k + .5) * (z1 - z0) / n)
                    E.append(a[ax, ax]); Gs.append(g)
            zz, E, Gs = map(np.array, (zz, E, Gs))
            w = np.concatenate([[(z1 - z0) / n] * n for (z0, z1, *_) in self.zs])
            zc = (E * zz * w).sum() / (E * w).sum()
            D = (E * (zz - zc) ** 2 * w).sum()
            f = -np.cumsum(E * (zz - zc) * w) / D
            comp = (f ** 2 / Gs * w).sum()
            out.append(1 / comp / (Gs * w).sum())
        return np.clip(np.mean(out), .02, 1.0)

    def abd(self): return self.A, self.B, self.D, self.S, self.rt
    @property
    def kg_m2(self): return self.rt * 1e9                                       # tonne/mm2 -> kg/m2

    def shear_util(self, Q, rolling=1.0):
        """Transverse shear forces Q (...,2) [N/mm] -> worst index. The stress profile follows the real stack; a veneer loaded across
        its grain is held to the rolling-shear strength, along its grain to the parallel strength, glass to 15 MPa interlaminar."""
        worst = 0
        for ax in (0, 1):
            zz, E, w, st = [], [], [], []
            for (z0, z1, Te, Qm, m) in self.zs:
                a = Te.T @ Qm @ Te
                lim = 15. if m['kind'] == 'glass' else m['fs'] if m['kind'] == 'foam' else (m['fs'] if (abs(Te[0, 0]) > .5) == (ax == 0) else rolling)
                n = 20
                for k in range(n):
                    zz.append(z0 + (k + .5) * (z1 - z0) / n); E.append(a[ax, ax]); w.append((z1 - z0) / n); st.append(lim)
            zz, E, w, st = map(np.array, (zz, E, w, st))
            zc = (E * zz * w).sum() / (E * w).sum()
            f = np.abs(np.cumsum(E * (zz - zc) * w)) / (E * (zz - zc) ** 2 * w).sum()
            worst = np.maximum(worst, np.abs(Q[..., ax]) * (f / st).max())
        return worst

    def utilisation(self, E):
        """E (...,6) generalised strains -> dict(kind -> max index over plies). Index 1 = nominal failure.

        Membrane and bending parts of the fibre stress are compared with axial and bending strengths separately (ISO uses the
        flexural strength of the wood for plating), then added. Cross-grain cracking of veneers is not a net-strength failure
        and is reported under 'crack'."""
        e0, k = E[..., :3], E[..., 3:]
        out = {}
        for z0, z1, Te, Q, m in self.zs:
            sm = np.einsum('ij,...j->...i', Q @ Te, e0)
            for z in (z0, z1):
                sb = np.einsum('ij,...j->...i', Q @ Te, k) * z
                s1m, s1b = sm[..., 0], sb[..., 0]
                fa = np.where(s1m > 0, m['ft'], m['fc'])
                i1 = np.abs(s1m) / fa + np.abs(s1b) / m['fb']
                s2 = sm[..., 1] + sb[..., 1]
                t12 = np.abs(sm[..., 2] + sb[..., 2]) / m['fs']
                if m['kind'] == 'glass':                                        # balanced cloth: both directions carry fibre
                    i2 = np.abs(sm[..., 1]) / np.where(sm[..., 1] > 0, m['ft'], m['fc']) + np.abs(sb[..., 1]) / m['fb']
                    idx = np.maximum(np.maximum(i1, i2), t12)
                else:
                    idx = np.maximum(i1, t12)
                    out['crack'] = np.maximum(out.get('crack', 0), np.maximum(s2, 0) / m['ft2'])
                out[m['kind']] = np.maximum(out.get(m['kind'], 0), idx)
        return out
