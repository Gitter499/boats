"""RoboBoat motions, camera, wet deck, jet and station keeping on the panel-method database of bem.py."""
import pickle
import numpy as np
import capytaine as cpt
from capytaine.post_pro.mean_drift_force import compute_far_field_mean_drift_force
from common import CACHE, G, RHO, RHO_AIR, assembly, design, design_hash, lines, mass_props
import bem
import hydro3d as H
import waves as WV
from navarch import stationkeeping as SK

DEG = np.degrees
HEAD = np.arange(0., 181., 30.)                                       # direction the waves travel: 0 following, 180 head
OMEGA = np.r_[1.5, 2.0, 2.5, np.arange(3.0, 12.1, .4), 13.0, 14.0]


class Case:
    """Boat, loading and hydrodynamic database. sep and dx_cg override the hull spacing and shift the CG fore and aft [m]."""

    def __init__(self, nx=26, m=6, sep=None, dx_cg=0.0, omegas=OMEGA, headings=HEAD, points=True):
        self.D, self.L, self.parts, self.rho = design('roboboat'), lines('roboboat'), assembly('roboboat'), RHO['roboboat']
        self.sep0 = self.L.SEP
        if sep: self.L.SEP = sep
        self.mp = mp = mass_props(self.parts)
        mp['cg'] = mp['cg'] + [dx_cg, 0, 0]
        if sep:                                                       # hulls carry their own inertia outward
            mh = sum(p['mass'] for p in self.parts if abs(p['com'][1]) > .28)
            d = (sep ** 2 - self.sep0 ** 2) / 4 * mh
            mp['inertia'] = mp['inertia'] + np.diag([d, 0, d])
        self.b, self.M, self.geo = bem.robo_body(self.L, mp, self.rho, nx, m)
        self.K = bem.stiffness(self.b, mp['mass'], self.rho)
        # points on the underside of the structure, body axes of bem.py (x fwd from CG, y port, z above water)
        t = np.tan(np.radians(self.geo['trim']))
        zw = lambda x: self.geo['sink'] - (x - mp['cg'][0]) * t
        L, st, la = self.L, self.D['structure'], self.D['layout']
        under = min(p['verts'][:, 2].min() for p in self.parts if p['name'].startswith('crossbeam'))
        self.points = {}
        for nm, x in zip(('aft crossbeam', 'forward crossbeam'), st['crossbeam_x_mm']):
            for y in (0.0, .15): self.points[f'{nm}, y {y:.2f}'] = (x / 1e3, y, under)
        zt = float(L.section(L.LOA * .97)[:, 1].max())
        self.points['bow deck'] = (L.LOA * .97, self.L.SEP / 2, zt)
        self.points['stern deck'] = (.05, self.L.SEP / 2, float(L.section(.05)[:, 1].max()))
        self.xyz = np.array([(x - mp['cg'][0], y, z - zw(x)) for x, y, z in self.points.values()])
        key = f"robo_{design_hash('roboboat')}_{nx}_{m}_{self.L.SEP:.3f}_{dx_cg:.3f}_{len(omegas)}_{len(headings)}_{points}.pkl"
        f = CACHE / key
        if f.exists(): self.db = pickle.loads(f.read_bytes())
        else:
            self.db = self._solve(omegas, headings, points)
            f.write_bytes(pickle.dumps(self.db))
        self.visc = bem.element_vectors(bem.viscous_quadratic(L, self.geo, mp, tx=[x / 1e3 for x in la['thruster_x']]), self.geo['zg'])

    def _solve(self, omegas, headings, points):
        k = dict(body=self.b, rho=self.rho, g=G, water_depth=np.inf)
        S = cpt.BEMSolver(method='indirect')
        pr = [cpt.RadiationProblem(omega=w, radiating_dof=d, **k) for w in omegas for d in bem.DOFS]
        pr += [cpt.DiffractionProblem(omega=w, wave_direction=np.radians(h), **k) for w in omegas for h in headings]
        rs = [S.solve(p, keep_details=True) for p in pr]
        ds = cpt.assemble_dataset(rs)
        theta = np.linspace(-.05, 2 * np.pi + .05, 121)
        ds.update(cpt.io.xarray.kochin_data_array(rs, theta))
        lst = lambda a: a.sel(radiating_dof=bem.DOFS, influenced_dof=bem.DOFS).transpose('omega', 'influenced_dof', 'radiating_dof').values
        X = (ds.Froude_Krylov_force + ds.diffraction_force).sel(influenced_dof=bem.DOFS).transpose('omega', 'wave_direction', 'influenced_dof').values
        o = dict(w=np.asarray(omegas), h=np.asarray(headings), A=lst(ds.added_mass), B=lst(ds.radiation_damping), X=X, ds=ds)
        if points:
            # free-surface elevation at the wet-deck points: radiated per unit motion, and incident + diffracted per unit wave
            p = np.array([[x, y, 0.0] for x, y, z in self.xyz])
            er = np.zeros((len(omegas), 6, len(p)), complex)
            ed = np.zeros((len(omegas), len(headings), len(p)), complex)
            from capytaine.bem.airy_waves import airy_waves_free_surface_elevation as airy
            n = 0
            for i in range(len(omegas)):
                for j in range(6): er[i, j] = S.compute_free_surface_elevation(p[:, :2], rs[n]); n += 1
            for i in range(len(omegas)):
                for j in range(len(headings)): ed[i, j] = S.compute_free_surface_elevation(p[:, :2], rs[n]) + airy(p[:, :2], rs[n]); n += 1
            o.update(er=er, ed=ed)
        z = [S.solve(cpt.RadiationProblem(omega=0.0, radiating_dof=d, **k)) for d in bem.DOFS]
        o['A0'] = np.array([[r.added_masses[a] for r in z] for a in bem.DOFS])
        return o

    def fine(self, wf):
        """Database interpolated onto the frequency grid wf."""
        w, db = self.db['w'], self.db
        def it(a):
            q = a.reshape(len(w), -1)
            f = lambda c: np.interp(wf, w, c)
            r = np.array([f(q[:, j].real) + (1j * f(q[:, j].imag) if np.iscomplexobj(q) else 0) for j in range(q.shape[1])]).T
            return r.reshape((len(wf),) + a.shape[1:])
        return dict(w=wf, h=db['h'], **{k: it(db[k]) for k in ('A', 'B', 'X', 'er', 'ed') if k in db})

    def sea(self, hs, tp, U=0.0, wf=np.linspace(1.6, 14, 311)):
        """Rms motions for every heading in a long-crested sea. Rates and relative motions use the encounter frequency."""
        d = self.fine(wf)
        S = WV.jonswap(wf, hs, tp)
        R, Bv = bem.response(d, self.M, self.K, self.rho, S, self.visc, U=U)
        we = np.abs(wf[:, None] - wf[:, None] ** 2 / G * U * np.cos(np.radians(d['h'])))
        rms = lambda T: np.sqrt(np.trapezoid(np.abs(T) ** 2 * S[:, None], wf, axis=0))
        o = dict(h=d['h'], heave=rms(R[:, :, 2]), roll=DEG(rms(R[:, :, 3])), pitch=DEG(rms(R[:, :, 4])), yaw=DEG(rms(R[:, :, 5])), surge=rms(R[:, :, 0]), sway=rms(R[:, :, 1]),
                 roll_rate=DEG(rms(we * R[:, :, 3])), pitch_rate=DEG(rms(we * R[:, :, 4])), yaw_rate=DEG(rms(we * R[:, :, 5])))
        # nozzle: vertical and sideways miss at the target plane, aimed abeam or ahead without any stabilisation
        p = self.D['payload']
        la = [self.D['hull'].get('loa', 1.78) * 500 + self.D['payload']['nozzle_x'] * 1000, self.D['payload']['nozzle_y'] * 1000, self.D['payload']['nozzle_z'] * 1000]
        r = np.array([la[0] / 1e3 - self.mp['cg'][0], la[1] / 1e3, la[2] / 1e3 - self.mp['cg'][2]])
        rg = p['water_range_m']
        ahead_v = R[:, :, 2] - (r[0] + rg) * R[:, :, 4] + r[1] * R[:, :, 3]
        ahead_h = R[:, :, 1] + (r[0] + rg) * R[:, :, 5] - r[2] * R[:, :, 3]
        o.update(jet_v=rms(ahead_v), jet_h=rms(ahead_h))
        if 'ed' in d and U == 0:
            rel = {}
            for i, (nm, (x, y, z)) in enumerate(zip(self.points, self.xyz)):
                zeta = R[:, :, 2] - x * R[:, :, 4] + y * R[:, :, 3]
                eta = d['ed'][:, :, i] + np.einsum('wj,whj->wh', d['er'][:, :, i], R)
                T = zeta - eta
                s0, s1 = rms(T), rms(we * T)
                n = 3600 / (2 * np.pi * s0 / s1) * np.exp(-z * z / (2 * s0 ** 2))
                # impacts matter above the Ochi threshold 0.09 sqrt(g L); report the touch rate and the 1-in-1000 relative wave
                rel[nm] = dict(clearance=float(z), rms=s0, per_hour=n, in1000=s0 * np.sqrt(2 * np.log(1000)))
            o['rel'] = rel
        o['R'], o['Bv'], o['S'], o['wf'] = R, Bv, S, wf
        return o

    def natural(self, sea):
        """Undamped natural period and damping ratio of heave, roll and pitch with added mass at the natural frequency."""
        out = {}
        w, A, B = self.db['w'], self.db['A'], self.db['B']
        for nm, i, h in (('heave', 2, -1), ('roll', 3, len(HEAD) // 2), ('pitch', 4, -1)):
            wn = 6.0
            for _ in range(200): wn = .5 * wn + .5 * np.sqrt(self.K[i, i] / (self.M[i, i] + np.interp(wn, w, A[:, i, i])))
            m = self.M[i, i] + np.interp(wn, w, A[:, i, i])
            out[nm] = dict(period=2 * np.pi / wn, damping=(np.interp(wn, w, B[:, i, i]) + sea['Bv'][h][i, i]) / (2 * m * wn), radiation_share=float(np.interp(wn, w, B[:, i, i]) / (np.interp(wn, w, B[:, i, i]) + sea['Bv'][h][i, i])))
        return out

    def drift(self, sea):
        """Mean second-order force per heading [N] in the sea, far-field method: rows (along the waves' axis x, y)."""
        import xarray as xr
        w = self.db['w']
        Rw = np.array([[np.interp(w, sea['wf'], sea['R'][:, j, k].real) + 1j * np.interp(w, sea['wf'], sea['R'][:, j, k].imag) for k in range(6)] for j in range(len(self.db['h']))])
        rao = xr.DataArray(Rw.transpose(2, 0, 1), dims=('omega', 'wave_direction', 'radiating_dof'), coords=dict(omega=self.db['ds'].omega.values, wave_direction=self.db['ds'].wave_direction.values, radiating_dof=bem.DOFS))
        f = compute_far_field_mean_drift_force(self.db['ds'], rao=rao).mean_drift_force_far_field.transpose('omega', 'wave_direction', 'other_wave_direction', 'influenced_dof').values.real
        S = np.interp(w, sea['wf'], sea['S'])
        n = np.arange(len(self.db['h']))
        q = f[:, n, n, :]                                             # force per squared amplitude in regular waves
        return dict(surge=2 * np.trapezoid(q[:, :, 0] * S[:, None], w, axis=0), sway=2 * np.trapezoid(q[:, :, 1] * S[:, None], w, axis=0), regular=q)


def cross_flow(c, cd=1.1, n=400):
    """Quadratic sway and yaw drag and their coupling from strips along both hulls plus the thruster units."""
    L, g, mp = c.L, c.geo, c.mp
    x = np.linspace(0, L.LOA, n)
    T = np.maximum(g['sink'] - (x - mp['cg'][0]) * np.tan(np.radians(g['trim'])) - np.array([float(L.keel(q)) for q in x]), 0)
    r = x - mp['cg'][0]
    dx = x[1] - x[0]
    th = np.array(c.D['layout']['thruster_x']) / 1e3 - mp['cg'][0]
    at = 2 * .0101 * 1.2                                              # two ducts and pylons side on per station
    k = .5 * c.rho
    return dict(area=float(2 * (T * dx).sum()), sway=float(k * (2 * cd * (T * dx).sum() + at * len(th))), yaw=float(k * (2 * cd * (T * np.abs(r) ** 3 * dx).sum() + at * (np.abs(th) ** 3).sum())))


def keeping(c, area, area_front, x_wind, dirs, fetch, current=0.1, share=.8, surge=(1.0, 1.9), sway=(0., 75.)):
    """Highest wind each bow-to-weather angle allows with the thrusters at `share` of rated force: wind + mean drift + current, moments balanced."""
    p = c.D['propulsion']
    B = SK.allocation_matrix(p['half_l'], p['half_b'], p['toe_deg'])
    cd = c.D['windage']['cd']
    out = []
    for a in dirs:                                                    # 180 = weather on the bow
        t = np.radians(a)
        def load(u):
            hs, tp = WV.jonswap_fetch(u, fetch)
            s = c.sea(hs, tp, wf=np.linspace(2, 14, 121))
            d = c.drift(s)
            j = [np.interp(a, c.db['h'], d[k]) for k in ('surge', 'sway')]
            q = .5 * RHO_AIR * cd * u * u
            fx, fy = q * area_front * np.cos(t), q * area * np.sin(t)          # y to port in bem axes
            vc = np.array([np.cos(t), np.sin(t)]) * current
            hx, hy = (surge[0] + surge[1] * abs(vc[0])) * vc[0], (sway[0] + sway[1] * abs(vc[1])) * vc[1]
            return np.array([fx + j[0] + hx, fy + j[1] + hy, fy * x_wind]), j
        for u in np.arange(3, 25.1, .5):
            F, j = load(u)
            need = -F * [1, -1, -1]                                   # thrusters use y starboard, yaw to starboard
            n = np.linalg.norm(need)
            if SK.max_force(B, need / n, p['thrust_fwd_n'] * share, p['thrust_rev_n'] * share) < n: break
        out.append((a, u - .5, *F, *j))
    return np.array(out)
