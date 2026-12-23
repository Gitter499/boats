"""3-D Timoshenko beam elements with lumped point masses, springs, rigid offsets. Dofs ux uy uz rx ry rz."""
import numpy as np
import scipy.linalg as la


class Beam:
    def __init__(self):
        self.X, self.el, self.pm, self.sp = [], [], [], []

    def node(self, *p):
        self.X.append(np.array(p, float))
        return len(self.X) - 1

    def line(self, a, b, n, sec, **kw):
        """n elements between existing nodes a and b. Returns all node ids along it."""
        ids = [a] + [self.node(*(self.X[a] + (self.X[b] - self.X[a]) * i / n)) for i in range(1, n)] + [b]
        for i, j in zip(ids[:-1], ids[1:]):
            self.el.append((i, j, sec, kw.get('up', (0, 0, 1)), kw.get('tag', '')))
        return ids

    def mass(self, i, m, I=(0, 0, 0)): self.pm.append((i, m, I))

    def spring(self, i, j, k6):
        """Six-component spring between nodes i and j (j=None: to ground), global axes, coincident nodes."""
        self.sp.append((i, j, np.asarray(k6, float)))

    def _ke(self, e):
        i, j, s, up, _ = e
        d = self.X[j] - self.X[i]
        L = np.linalg.norm(d)
        ex = d / L
        u = np.asarray(up, float)
        if abs(ex @ u) > .95:
            u = np.array([1., 0, 0])
        ey = np.cross(u, ex); ey /= np.linalg.norm(ey)
        ez = np.cross(ex, ey)
        R = np.array([ex, ey, ez])
        E, Gm, A, Iy, Iz, J, rho = s['E'], s['G'], s['A'], s['Iy'], s['Iz'], s['J'], s['rho']
        k = np.zeros((12, 12))
        k[np.ix_([0, 6], [0, 6])] = E * A / L * np.array([[1, -1], [-1, 1]])
        k[np.ix_([3, 9], [3, 9])] = Gm * J / L * np.array([[1, -1], [-1, 1]])
        for I, (v, r), sg in ((Iz, (1, 5), 1), (Iy, (2, 4), -1)):
            ph = 12 * E * I / (Gm * A * s.get('ks', .85) * L * L)
            c = E * I / L ** 3 / (1 + ph)
            m = c * np.array([[12, 6 * L * sg, -12, 6 * L * sg], [6 * L * sg, (4 + ph) * L * L, -6 * L * sg, (2 - ph) * L * L],
                              [-12, -6 * L * sg, 12, -6 * L * sg], [6 * L * sg, (2 - ph) * L * L, -6 * L * sg, (4 + ph) * L * L]])
            q = [v, r, v + 6, r + 6]
            k[np.ix_(q, q)] += m
        mm = np.zeros((12, 12))
        w = rho * A * L
        for a in (0,):
            mm[np.ix_([0, 6], [0, 6])] = w / 6 * np.array([[2, 1], [1, 2]])
        mm[np.ix_([3, 9], [3, 9])] = rho * J * L / 6 * np.array([[2, 1], [1, 2]]) if s.get('Ip') is None else rho * s['Ip'] * L / 6 * np.array([[2, 1], [1, 2]])
        for (v, r), sg in (((1, 5), 1), ((2, 4), -1)):
            m = w / 420 * np.array([[156, 22 * L * sg, 54, -13 * L * sg], [22 * L * sg, 4 * L * L, 13 * L * sg, -3 * L * L],
                                    [54, 13 * L * sg, 156, -22 * L * sg], [-13 * L * sg, -3 * L * L, -22 * L * sg, 4 * L * L]])
            q = [v, r, v + 6, r + 6]
            mm[np.ix_(q, q)] += m
        T = np.kron(np.eye(4), R)
        return T.T @ k @ T, T.T @ mm @ T, k, T

    def build(self):
        n = 6 * len(self.X)
        K, M = np.zeros((n, n)), np.zeros((n, n))
        for e in self.el:
            k, m, *_ = self._ke(e)
            d = np.r_[np.arange(6) + 6 * e[0], np.arange(6) + 6 * e[1]]
            K[np.ix_(d, d)] += k
            M[np.ix_(d, d)] += m
        for i, m, I in self.pm:
            d = np.arange(6) + 6 * i
            M[d, d] += np.r_[[m] * 3, I]
        for i, j, k in self.sp:
            a = np.arange(6) + 6 * i
            K[a, a] += k
            if j is not None:
                b = np.arange(6) + 6 * j
                K[b, b] += k; K[a, b] -= k; K[b, a] -= k
        self.K, self.M, self._lu = K, M, None
        return self

    def solve(self, f, fixed=()):
        n = len(self.K)
        fr = np.setdiff1d(np.arange(n), fixed)
        u = np.zeros(n)
        u[fr] = np.linalg.solve(self.K[np.ix_(fr, fr)], f[fr])
        return u

    def free_solve(self, f):
        """Inertia relief: rigid-body accelerations balance f, elastic displacement returned with mean rigid motion removed."""
        n = len(self.X)
        X = np.array(self.X)
        Rb = np.zeros((6 * n, 6))
        for i in range(3):
            Rb[i::6, i] = 1
            Rb[i + 3::6, i + 3] = 1
        Rb[1::6, 3], Rb[2::6, 3] = -X[:, 2], X[:, 1]
        Rb[0::6, 4], Rb[2::6, 4] = X[:, 2], -X[:, 0]
        Rb[0::6, 5], Rb[1::6, 5] = -X[:, 1], X[:, 0]
        a = np.linalg.solve(Rb.T @ self.M @ Rb, Rb.T @ f)
        g = f - self.M @ Rb @ a
        if getattr(self, '_lu', None) is None:
            k = np.trace(self.K) / len(self.K) * 1e-6
            self._lu = la.lu_factor(self.K + k * Rb @ np.linalg.pinv(Rb.T @ Rb) @ Rb.T)
        return la.lu_solve(self._lu, g), a

    def modes(self, fixed=(), k=6):
        n = len(self.K)
        fr = np.setdiff1d(np.arange(n), fixed)
        M = self.M[np.ix_(fr, fr)].copy()
        M[np.diag_indices(len(fr))] += 1e-9 * M.diagonal().max()
        w, v = la.eigh(self.K[np.ix_(fr, fr)], M, subset_by_index=[0, min(k, len(fr)) - 1])
        U = np.zeros((n, len(w)))
        U[fr] = v
        return np.sqrt(np.maximum(w, 0)) / 2 / np.pi, U

    def forces(self, u):
        """End forces per element in local axes: N, Vy, Vz, T, My, Mz at both ends (12)."""
        out = []
        for e in self.el:
            *_, k, T = self._ke(e)
            d = np.r_[np.arange(6) + 6 * e[0], np.arange(6) + 6 * e[1]]
            out.append(k @ (T @ u[d]))
        return np.array(out)


def tube(E, G, rho, od, id=0.0):
    A, I = np.pi / 4 * (od ** 2 - id ** 2), np.pi / 64 * (od ** 4 - id ** 4)
    return dict(E=E, G=G, rho=rho, A=A, Iy=I, Iz=I, J=2 * I, Ip=2 * I, c=od / 2, ks=.9)


def rect(E, G, rho, b, h):
    a, c = max(b, h), min(b, h)
    return dict(E=E, G=G, rho=rho, A=b * h, Iy=b * h ** 3 / 12, Iz=h * b ** 3 / 12, J=a * c ** 3 * (1 / 3 - .21 * c / a * (1 - c ** 4 / 12 / a ** 4)), Ip=b * h * (b * b + h * h) / 12, c=h / 2, ks=.833)
