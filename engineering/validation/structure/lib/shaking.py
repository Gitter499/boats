"""Forced shaking of the motor on the real hull: harmonic answer of the whole shell model with the water that moves along, the motor as a rigid body on its front plate, and unbalance and thrust ripple as loads."""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from . import driveline as DL, materials as M
from .fem_shell import Shell

FATIGUE = .25                                                                  # share of static strength left to plywood and glue lines after 1e7 to 1e8 reversals (Wood Handbook: 28 % at 3e7)


def joint(H, u, name, along='y'):
    """Glue-line use between a web or bed and the bottom, from the internal forces of its own elements: 1.0 MPa shear, 0.5 MPa pull, 12 mm wood plus two fillets."""
    sel = np.where(H.g == H.names.index(name))[0]
    sub = Shell(H.X, H.q[sel]); sub.set_laminate(*H.lam[name].abd()); sub.assemble()
    be = np.unique(H.q[np.array([n.startswith('bottom') for n in H.names])[H.g]])
    jn, worst = np.intersect1d(np.unique(H.q[sel]), be), 0.
    for side in ((1,) if along == 'y' else (1, -1)):
        j = jn if along == 'y' else jn[H.X[jn, 1] * side > 0]
        j = j[np.argsort(H.X[j, 1 if along == 'y' else 0])]
        R = (sub.K @ u).reshape(-1, 6)[j]
        sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H.X[j], axis=0), axis=1))]
        tr = np.gradient(sl); tr[[0, -1]] /= 2
        box = lambda v: np.convolve(v, np.ones(5), 'same') / np.convolve(tr, np.ones(5), 'same')
        te = 24.
        mo = np.hypot(box(R[:, 4]), box(R[:, 3])) if along == 'y' else np.abs(box(R[:, 3]))
        worst = max(worst, float((np.hypot(box(R[:, 0]), box(R[:, 1])) / te + (np.abs(box(R[:, 2])) / te + mo * 6 / te ** 2) / .5).max()))
    return worst


class Shaker:
    """plate: (sideways and vertical, tilting) stiffness of the motor plate; stays: list of (point on the motor plate [mm], ids of hull nodes, EA/L [N/mm])."""

    def __init__(self, H, D, plate, m, I, stays=(), zeta=.03):
        self.H, self.D, self.zeta, self.m = H, D, zeta, m
        g = self.g = DL.geometry(D)
        eq = [e for e in H.equipment() if not e[0].startswith('motor')]
        if not hasattr(H.sh, 'K'):
            H.sh.assemble()
        nn = H.sh.nn
        nod = np.zeros(nn)
        for k in range(4):
            np.add.at(nod, H.q[:, k], H.sh.area * (H.sh.rt + H.smear) / 4)
        for _, mass, _, ids in eq:
            nod[ids] += mass / 1000 / len(ids)
        self.nod = nod
        self.be = np.where(np.array([n.startswith('bottom') for n in H.names])[H.g])[0]
        X = H.X[H.q[self.be]]
        nv = np.cross(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1]); self.nv = nv / np.linalg.norm(nv, axis=1)[:, None]
        held = np.zeros(nn * 6, bool); held[DL._held(H)] = True
        self.free = np.where(~held & (np.asarray(H.sh.K.diagonal()) > 0))[0]
        P0 = np.array([g['x'](g['face']), 0, g['z'](g['face'])])
        xf = P0[0]
        self.beds = H.near('engine bed', (xf - 52, xf + 6), None, (H.o['bed_top'] - .1, 1e5))
        w = H.near('floor1', None); self.xT = H.X[w[0], 0]
        self.zT = float(D['layout']['propeller'][2] + self.xT * np.tan(g['t']))
        self.web = w[(np.abs(H.X[w, 1]) <= 32) & (np.abs(H.X[w, 2] - self.zT) <= 26)]
        L = []
        for F, Mo in [(e, (0, 0, 0)) for e in np.eye(3)] + [((0, 0, 0), e) for e in np.eye(3)]:
            f = np.zeros(nn * 6); H.spread(f, self.beds, P0, F, Mo); L.append(f)
        B, C = [np.eye(6)], [1e-6, 1 / plate[0], 1 / plate[0], 1e-9, 1 / plate[1], 1 / plate[1]]
        for p, ids, k in stays:
            c = H.X[ids].mean(0); d = (np.asarray(p, float) - c); d /= np.linalg.norm(d)
            f = np.zeros(nn * 6); H.spread(f, ids, c, d); L.append(f)
            B.append(np.r_[d, np.cross(np.asarray(p, float) - P0, d)][None]); C.append(1 / k)
        self.ni = len(L)
        for F in np.eye(3):
            f = np.zeros(nn * 6); H.spread(f, self.web, (self.xT, 0, self.zT), F); L.append(f)
        self.L, self.B, self.C = np.array(L).T, np.vstack(B), np.diag(C) / (1 + 2j * zeta)
        r = np.array([g['x'](g['s_motor']), 0, g['z'](g['s_motor'])]) - P0
        S = np.array([[0, r[2], -r[1]], [-r[2], 0, r[0]], [r[1], -r[0], 0]])       # v_cg = v + w x r = v + S w
        T = np.hstack([np.eye(3), S])
        self.M6, self.T = T.T @ T * (m / 1000), T
        self.M6[3:, 3:] += np.eye(3) * I
        rc = np.array([g['x'](750.), 0, g['z'](750.)]) - P0
        self.Tc = np.hstack([np.eye(3), np.array([[0, rc[2], -rc[1]], [-rc[2], 0, rc[0]], [rc[1], -rc[0], 0]])])

    def solve(self, rpm, Lw):
        """Factor the hull at one speed with the bottom wet from the transom to Lw [mm]."""
        H, w = self.H, 2 * np.pi * rpm / 60
        n = H.sh.nn * 6
        d = np.zeros((H.sh.nn, 6)); d[:, :3] = self.nod[:, None]; d[:, 3:] = self.nod[:, None] * 60.
        wt = np.clip((Lw - H.sh.c[self.be, 0]) / 30 + .5, 0, 1)
        am = 1.01e-9 * self.D['hull']['chine_beam'] * 1000 / np.pi * H.sh.area[self.be] * wt / 4
        I_, J_, V_ = [], [], []
        for k in range(4):
            q = H.q[self.be, k]
            for a in range(3):
                for b in range(3):
                    I_.append(q * 6 + a); J_.append(q * 6 + b); V_.append(am * self.nv[:, a] * self.nv[:, b])
        Mw = sp.csc_matrix((np.concatenate(V_), (np.concatenate(I_), np.concatenate(J_))), shape=(n, n)) + sp.diags(d.ravel())
        A = (H.sh.K * (1 + 2j * self.zeta) - w * w * Mw).tocsc()[self.free][:, self.free]
        U = np.zeros((n, self.L.shape[1]), complex)
        U[self.free] = spl.splu(A.tocsc(), permc_spec='MMD_AT_PLUS_A', options=dict(SymmetricMode=True), diag_pivot_thresh=.01).solve(self.L[self.free].astype(complex))
        self.U, self.w, self.R = U, w, self.L.T @ U

    def answer(self, F_motor=(0, 0, 0), F_web=(0, 0, 0)):
        """Loads at the motor's centre of mass and on the thrust web. Returns hull motion, motor motion [plate point: 3 moves, 3 turns], movement across the coupling [mm]."""
        ni = self.ni
        Hii, Hiw = self.R[:ni, :ni], self.R[:ni, ni:]
        A = np.block([[self.B.astype(complex), Hii + self.C], [self.w ** 2 * self.M6, self.B.T]])
        Fw = np.asarray(F_web, complex)
        x = np.linalg.solve(A, np.r_[Hiw @ Fw, -self.T.T @ np.asarray(F_motor, complex)])
        qm, R = x[:6], x[6:]
        u = self.U[:, :ni] @ (-R) + self.U[:, ni:] @ Fw
        qw = self.L[:, ni:].T @ u
        return u, qm, (self.Tc @ qm - qw)[1:]

    def use(self, u):
        """Largest share of static strength reached over a cycle: plywood of bottom, beds and webs, and glue lines."""
        ply = glue = 0.
        for ph in np.arange(4) * np.pi / 4:
            v = (u * np.exp(1j * ph)).real
            r, _ = self.H.evaluate(v)
            ply = max(ply, max(max(q['u'], q['shear']) for n, q in r.items() if n.startswith(('bottom', 'floor', 'engine'))))
            glue = max(glue, *(joint(self.H, v, n) for n in self.H.names if n in ('floor1', 'floor2')), joint(self.H, v, 'engine bed', 'x'))
        return ply, glue
