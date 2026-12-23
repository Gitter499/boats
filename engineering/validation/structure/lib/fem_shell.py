"""Laminated shell finite elements: MITC4 bending/shear + incompatible-mode membrane, drilling penalty, consistent mass.

Independent of CalculiX, so the two can check each other. Quads (n1,n2,n3,n4); a triangle is a quad with a repeated last node.
Dofs per node: ux uy uz rx ry rz (global). Laminate per element: A, B, D (3x3) in element material axes, shear S (2x2).
"""
import functools
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

_ein = functools.partial(np.einsum, optimize=True)
GP = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) / np.sqrt(3)


def shape(xi, et):
    s, t = np.array([-1, 1, 1, -1.]), np.array([-1, -1, 1, 1.])
    return .25 * (1 + s * xi) * (1 + t * et), .25 * s * (1 + t * et), .25 * t * (1 + s * xi)


class Shell:
    def __init__(self, xyz, quads, matdir=(1, 0, 0)):
        """matdir: global vector whose projection on each element is the material 1-axis (or (ne,3) array)."""
        self.x, self.q = np.asarray(xyz, float), np.asarray(quads, int)
        self.nn, self.ne = len(self.x), len(self.q)
        p = self.x[self.q]
        d1, d2 = p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]
        n = np.cross(d1, d2)
        self.area = .5 * np.linalg.norm(n, axis=1)
        n /= np.linalg.norm(n, axis=1)[:, None]
        a = np.broadcast_to(np.asarray(matdir, float), (self.ne, 3)).copy()
        a -= (a * n).sum(1)[:, None] * n
        bad = np.linalg.norm(a, axis=1) < .05                                  # material axis normal to the plate: use y
        b = np.tile([0, 1., 0], (bad.sum(), 1))
        a[bad] = b - (b * n[bad]).sum(1)[:, None] * n[bad]
        e1 = a / np.linalg.norm(a, axis=1)[:, None]
        e2 = np.cross(n, e1)
        self.R = np.stack([e1, e2, n], 1)                                       # rows: local axes
        self.c = p.mean(1)
        self.xl = _ein('eij,enj->eni', self.R, p - self.c[:, None])[:, :, :2]

    def set_laminate(self, A, B, D, S, rho_t, idx=None):
        """rho_t: areal mass [tonne/mm2]. idx: elements that get it (all by default)."""
        if not hasattr(self, 'ABD'):
            self.ABD, self.S, self.rt = np.zeros((self.ne, 6, 6)), np.zeros((self.ne, 2, 2)), np.zeros(self.ne)
        i = slice(None) if idx is None else idx
        self.ABD[i, :3, :3], self.ABD[i, :3, 3:], self.ABD[i, 3:, :3], self.ABD[i, 3:, 3:] = A, B, B, D
        self.S[i], self.rt[i] = S, rho_t

    def _jac(self, dN):
        J = _ein('an,eni->eai', dN, self.xl)
        det = J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0]
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        inv = np.stack([np.stack([J[:, 1, 1], -J[:, 0, 1]], -1), np.stack([-J[:, 1, 0], J[:, 0, 0]], -1)], 1) / det[:, None, None]
        return J, det, inv

    def strainB(self, xi, et):
        """(B6 24-dof membrane+curvature, Bs shear MITC4, Bdrill, det, N) at a natural point, in local dofs u v w tx ty tz."""
        N, dx, de = shape(xi, et)
        J, det, inv = self._jac(np.array([dx, de]))
        g = _ein('eab,bn->ean', inv, np.array([dx, de]))                   # e,2,n
        ne = self.ne
        B = np.zeros((ne, 6, 24))
        k = np.arange(4) * 6
        B[:, 0, k], B[:, 1, k + 1] = g[:, 0], g[:, 1]
        B[:, 2, k], B[:, 2, k + 1] = g[:, 1], g[:, 0]
        B[:, 3, k + 4] = g[:, 0]
        B[:, 4, k + 3] = -g[:, 1]
        B[:, 5, k + 4], B[:, 5, k + 3] = g[:, 1], -g[:, 0]
        # MITC4 transverse shear, tied at edge mid-points
        def cov(x, e, a):
            Nn, a1, a2 = shape(x, e)
            dn = (a1, a2)[a]
            t = _ein('n,eni->ei', dn, self.xl)
            r = np.zeros((ne, 24))
            r[:, k + 2] = dn
            r[:, k + 4] = Nn * t[:, :1]
            r[:, k + 3] = -Nn * t[:, 1:2]
            return r
        gx = .5 * (1 - et) * cov(0, -1, 0) + .5 * (1 + et) * cov(0, 1, 0)
        ge = .5 * (1 - xi) * cov(-1, 0, 1) + .5 * (1 + xi) * cov(1, 0, 1)
        Bs = _ein('eab,ebk->eak', inv, np.stack([gx, ge], 1))
        Bd = np.zeros((ne, 24))
        Bd[:, k + 5] = N
        Bd[:, k + 1] = -.5 * g[:, 0]
        Bd[:, k] = .5 * g[:, 1]
        return B, Bs, Bd, det, N

    def _T(self):
        T = np.zeros((self.ne, 24, 24))
        for i in range(8):
            T[:, 3 * i:3 * i + 3, 3 * i:3 * i + 3] = self.R
        return T

    def assemble(self, mass=False, drill=1e-2):
        ne = self.ne
        K = np.zeros((ne, 24, 24))
        M = np.zeros((ne, 24, 24))
        Kua, Kaa = np.zeros((ne, 24, 4)), np.zeros((ne, 4, 4))
        J0, det0, inv0 = self._jac(np.array(shape(0, 0)[1:]))
        for xi, et in GP:
            B, Bs, Bd, det, N = self.strainB(xi, et)
            w = np.abs(det)
            DB = _ein('eij,ejk->eik', self.ABD, B)
            K += _ein('eji,ejk,e->eik', B, DB, w)
            K += _ein('eji,ejl,elk,e->eik', Bs, self.S, Bs, w)
            K += _ein('ei,ek,e->eik', Bd, Bd, drill * self.ABD[:, 2, 2] * w)
            # Taylor-Wilson incompatible modes on the membrane part
            gi = np.stack([_ein('eab,b->ea', inv0, np.array([-2 * xi, 0.])), _ein('eab,b->ea', inv0, np.array([0., -2 * et]))], -1) * (np.abs(det0) / w)[:, None, None]
            G_ = np.zeros((ne, 6, 4))
            for m in range(2):
                G_[:, 0, 2 * m], G_[:, 1, 2 * m + 1] = gi[:, 0, m], gi[:, 1, m]
                G_[:, 2, 2 * m], G_[:, 2, 2 * m + 1] = gi[:, 1, m], gi[:, 0, m]
            Kaa += _ein('eji,ejl,elk,e->eik', G_, self.ABD, G_, w)
            Kua += _ein('eji,ejk,e->eik', DB, G_, w)
            if mass:
                for i in range(3):
                    k = np.arange(4) * 6 + i
                    M[:, k[:, None], k[None]] += _ein('n,m,e->enm', N, N, self.rt * w)
        tri = self.q[:, 2] == self.q[:, 3]
        ok = ~tri
        if ok.any():
            K[ok] -= _ein('eik,ekj->eij', Kua[ok], np.linalg.solve(Kaa[ok], np.swapaxes(Kua[ok], 1, 2)))
        T = self._T()
        K = _ein('eji,ejk,ekl->eil', T, K, T)
        dof = (self.q[:, :, None] * 6 + np.arange(6)).reshape(ne, 24)
        self.dof = dof
        I, Jx = np.repeat(dof, 24, 1).ravel(), np.tile(dof, (1, 24)).ravel()
        n = 6 * self.nn
        self.K = sp.csc_matrix((K.ravel(), (I, Jx)), shape=(n, n))
        if mass:
            M = _ein('eji,ejk,ekl->eil', T, M, T)
            self.M = sp.csc_matrix((M.ravel(), (I, Jx)), shape=(n, n))
        return self

    def pressure(self, p, idx=None):
        """Nodal load for pressure p (scalar or per element) acting along the element normal."""
        f = np.zeros(6 * self.nn)
        e = np.arange(self.ne) if idx is None else np.asarray(idx)
        p = np.broadcast_to(p, (len(e),))
        for xi, et in GP:
            N, dx, de = shape(xi, et)
            det = np.abs(self._jac(np.array([dx, de]))[1][e])
            for a in range(4):
                np.add.at(f, self.q[e, a][:, None] * 6 + np.arange(3), (p * det * N[a])[:, None] * self.R[e, 2])
        return f

    def solve(self, f, fixed, springs=None):
        n = 6 * self.nn
        K = self.K
        d = np.asarray(K.diagonal())
        free = np.setdiff1d(np.arange(n), fixed)
        free = free[d[free] > 0]
        if springs is not None:
            K = K + springs
        if not hasattr(self, '_lu') or getattr(self, '_key', None) != (len(free), float(np.sum(free)), springs is None):
            self._lu = spl.splu(K[free][:, free].tocsc(), permc_spec='MMD_AT_PLUS_A', options=dict(SymmetricMode=True), diag_pivot_thresh=.01)
            self._key = (len(free), float(np.sum(free)), springs is None)
        u = np.zeros((n,) + f.shape[1:])
        u[free] = self._lu.solve(f[free])
        return u

    def modes(self, fixed, k=6, added=None):
        """Natural frequencies [Hz] and shapes. added: extra diagonal mass (e.g. entrained water)."""
        n = 6 * self.nn
        free = np.setdiff1d(np.arange(n), fixed)
        M = self.M if added is None else self.M + added
        md = np.asarray(M.diagonal())
        kd = np.asarray(self.K.diagonal())
        free = free[kd[free] > 0]
        eps = sp.diags(np.where(md[free] > 0, 0, 1e-9 * md.max()))              # tiny rotary inertia keeps M positive
        w, v = spl.eigsh(self.K[free][:, free], k=k, M=(M[free][:, free] + eps).tocsc(), sigma=0)
        o = np.argsort(w)
        U = np.zeros((n, k))
        U[free] = v[:, o]
        return np.sqrt(np.abs(w[o])) / 2 / np.pi, U

    def strains(self, u, corner=False):
        """Generalised strains (6) in material axes at element corners (ne,4,6) extrapolated from Gauss points, plus shear forces."""
        T = self._T()
        ul = _ein('eij,ej->ei', T, u[self.dof])
        E, Q = np.zeros((self.ne, 4, 6)), np.zeros((self.ne, 4, 2))
        for i, (xi, et) in enumerate(GP):
            B, Bs, *_ = self.strainB(xi, et)
            E[:, i] = _ein('eij,ej->ei', B, ul)
            Q[:, i] = _ein('eij,ej->ei', _ein('eij,ejk->eik', self.S, Bs), ul)
        X = np.array([shape(s * np.sqrt(3), t * np.sqrt(3))[0] for s, t in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])
        Ec = _ein('ai,eik->eak', X, E)
        tri = self.q[:, 2] == self.q[:, 3]
        Ec[tri] = E[tri].mean(1)[:, None]
        return Ec, Q

    def recovery(self, group):
        """Sparse operator: element-centre values -> element-corner values by a linear least-squares patch fit inside each group.
        Second-order accurate at clamped edges, where plain averaging would return the value half an element inside."""
        g = np.asarray(group)
        key = self.q + self.nn * g[:, None]
        uk, inv = np.unique(key, return_inverse=True)
        inv = inv.reshape(key.shape)
        ne = np.arange(self.ne)
        N2E = sp.csr_matrix((np.ones(4 * self.ne), (inv.ravel(), np.repeat(ne, 4))), shape=(len(uk), self.ne))
        ring = (N2E @ (N2E.T @ N2E)).tocsr()                                    # elements touching any neighbour of the node
        r, c, v = [], [], []
        for n in range(len(uk)):
            e = ring.indices[ring.indptr[n]:ring.indptr[n + 1]]
            x0 = self.x[uk[n] % self.nn]
            R = self.R[N2E.indices[N2E.indptr[n]]]
            d = (self.c[e] - x0) @ R[:2].T
            L = np.abs(d).max(0) + 1e-9
            A = np.c_[np.ones(len(e)), d / L]
            if len(e) < 5 or np.linalg.matrix_rank(A, tol=1e-2) < 3:
                w = np.full(len(e), 1 / len(e))
            else:
                w = np.linalg.pinv(A)[0]
            r += [n] * len(e); c += list(e); v += list(w)
        W = sp.csr_matrix((v, (r, c)), shape=(len(uk), self.ne))
        self._rec = (W, inv)
        return self

    def recovered(self, E):
        """E: (ne,4,k) corner strains. Returns the same layout from the patch fit."""
        W, inv = self._rec
        return (W @ E.mean(1))[inv]

    def smooth(self, Ec, group=None):
        """Average corner values over nodes within each group (part); returns the same (ne,4,k) layout."""
        g = np.zeros(self.ne, int) if group is None else np.asarray(group)
        key = self.q + self.nn * g[:, None]
        m = key.max() + 1
        s, c = np.zeros((m, Ec.shape[2])), np.zeros(m)
        np.add.at(s, key, Ec)
        np.add.at(c, key, 1)
        return (s / np.maximum(c, 1)[:, None])[key]


def grid(xs, ys, z=0.0):
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    nx, ny = len(xs), len(ys)
    p = np.c_[X.ravel(), Y.ravel(), np.full(nx * ny, z)]
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing='ij')
    a = (i * ny + j).ravel()
    return p, np.c_[a, a + ny, a + ny + 1, a + 1]
