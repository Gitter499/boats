"""Stage 1: verify the vortex-lattice code against DTMB 4119 tests and the B-series regression, with a lattice convergence study;
verify the motor model against the vendor's bench curves. Criteria set before running: KT and KQ within 10 % and efficiency within
0.03 at J/(P/D) = 0.6 to 0.8 (the band both boats use); motor efficiency within 0.03."""
import numpy as np
from common import *
import vlm, section2d as sd
from navarch import bseries as bs, drivetrain as dt

V = []
# --- 2-D: lift slope and zero-lift angle of the panel code route
src2 = 'Abbott & von Doenhoff 1959 (lift); Ladson 1988, tripped, https://turbmodels.larc.nasa.gov/naca0012_val.html (drag)'
A, L, D = sd.polar(.12, 0.0, 3e6, 'naca4_sharp', 'parabolic'); k = (A >= -3) & (A <= 4)
V.append(verif('XFOIL route, NACA 0012, Re 3e6, tripped: lift slope per degree', src2, np.polyfit(A[k], L[k], 1)[0], .107, 6))
A, L, D = sd.polar(.12, 0.0, 6e6, 'naca4_sharp', 'parabolic')
V.append(verif('XFOIL route, NACA 0012, Re 6e6, tripped: drag at zero lift', src2, np.interp(0, A, D), .0081, 15))

# --- DTMB 4119
exp = np.array([(.5, .285, .0477), (.7, .200, .0360), (.833, .146, .0280), (.9, .120, .0239), (1.1, .034, .0106)])
b = vlm.dtmb4119(); P = sd.Polars(b, 7.7e5)
conv = []
for M, N in ((8, 5), (12, 7), (16, 10), (24, 14)):
    r = vlm.VLM(b, M, N).solve(.833, rn=7.7e5, polars=P); conv.append((M, N, r['KT'], r['KQ']))
h = np.array([1 / np.sqrt(m * n) for m, n, *_ in conv])
kt_ext = np.polyfit(h[1:], [c[2] for c in conv[1:]], 1)[1]
s = vlm.VLM(b, 16, 10); r4119 = [s.solve(j, rn=7.7e5, polars=P) for j in exp[:, 0]]
ref = 'Jessup 1989 data as tabulated in METU thesis table 2.3, https://open.metu.edu.tr/bitstream/handle/11511/101180/index.pdf'
for (j, kt, kq), r in zip(exp, r4119):
    if j <= .9:
        V.append(verif(f'DTMB 4119 KT at J={j}', ref, r['KT'], kt, 10)); V.append(verif(f'DTMB 4119 KQ at J={j}', ref, r['KQ'], kq, 10))

# --- B-series
bser = {}
for pd, ear, z in ((1.25, .55, 3), (1.0, .50, 3), (1.0, .70, 4)):
    b = vlm.bseries_blade(pd, ear, z); P = sd.Polars(b, 2e6); s = vlm.VLM(b, 14, 8)
    js = np.array([.2, .4, .6, .7, .8, .9]) * pd
    rr = [s.solve(j, polars=P) for j in js]
    bser[b.name] = dict(J=js, KT=[r['KT'] for r in rr], KQ=[r['KQ'] for r in rr], pd=pd, ear=ear, z=z)
    for q in (2, 4):
        j, r = js[q], rr[q]
        V.append(verif(f'{b.name} KT at J/P={j/pd:.1f}', 'B-series polynomials, Oosterveld & van Oossanen 1975', r['KT'], bs.kt(j, pd, ear, z), 10))
        V.append(verif(f'{b.name} KQ at J/P={j/pd:.1f}', 'B-series polynomials, Oosterveld & van Oossanen 1975', r['KQ'], bs.kq(j, pd, ear, z), 10))
        V.append(verif(f'{b.name} efficiency at J/P={j/pd:.1f}', 'B-series polynomials, Oosterveld & van Oossanen 1975', r['eta'], bs.eta(j, pd, ear, z), 5))

# --- the comparison that matters for design: same propeller, same thrust and boat speed; does the code give the same rpm and efficiency?
from drive import Prop, SET, thrust_needed, adv
import blades
rec = SET['choice']['prop']; DR = drag_table(); vd = PEP['race']['v_cruise']
for nm, q, v in (('drawn propeller', PEP['propulsion']['prop'], vd), ('chosen propeller', rec, vd), ('chosen propeller', rec, 5.0)):
    T = thrust_needed(v, DR(v)); o = Prop(q['d_mm'] / 1000, q['p_d'], q['ear'], q['z']).at_thrust(T, adv(v))
    b = vlm.bseries_blade(q['p_d'], q['ear'], q['z']); P = sd.Polars(b, 1.1e6)
    r = blades.at_loading(b, T / (RHO * (q['d_mm'] / 1000) ** 2 * adv(v) ** 2), o['j'], polars=P, rn=1.1e6)[0]
    V.append(verif(f'{nm} at {v:.0f} m/s, rpm for the needed thrust', 'B-series polynomials', o['j'] / r['J'], 1.0, 4))
    V.append(verif(f'{nm} at {v:.0f} m/s, open-water efficiency', 'B-series polynomials', r['eta'], o['eta'], 5))

# --- motor model against vendor bench curves (Flipsky PDFs): torque, rpm, current, efficiency at the maximum-efficiency point
from drive import MOTORS, motor_state, esc_loss
for key, tq, rpm, i, eta in (('63100-140', 1.5114, 6078, 22.5, .891), ('7070-110', 1.1819, 4755, 13.4, .912)):
    m = MOTORS[key]; w = rpm * np.pi / 30; s_ = motor_state(m, tq, rpm); V.append(verif(f'{key} motor current at {tq:.2f} Nm', m['curve_url'], s_['i'], i, 8))
    for tag in ('nom', 'hi'):
        s_ = motor_state(m, tq, rpm, 25, m['r_ll'][tag]); V.append(verif(f"{key} motor plus controller loss at {tq:.2f} Nm, {rpm} rpm, R {tag} {1000 * m['r_ll'][tag]:.0f} mohm", m['curve_url'], s_['pcu'] + s_['pfe'] + esc_loss('75100', s_['iq'], 48), 48 * i - tq * w, 15))

save('verify', verification=V, conv=conv, kt_ext=kt_ext, conv_unc_pct=100 * abs(conv[2][2] / kt_ext - 1))
p = plt()
fig, ax = p.subplots(1, 3, figsize=(12.5, 4))
jj = np.linspace(.2, 1.15, 50)
a = ax[0]
for i, (lab, q, e) in enumerate((('KT', [r['KT'] for r in r4119], exp[:, 1]), ('10 KQ', [10 * r['KQ'] for r in r4119], 10 * exp[:, 2]))):
    a.plot(exp[:, 0], q, color=SER[i], label=f'{lab}, this code'); a.plot(exp[:, 0], e, 'o', color=SER[i], ms=7, mec='white', mew=1.5, label=f'{lab}, tank test')
a.set(title='DTMB 4119 against tank test', xlabel='advance ratio J', ylabel='coefficient'); a.legend()
a = ax[1]; n0 = 'B3-55 P/D 1.25'; q = bser[n0]; jj = np.linspace(.2, 1.3, 60)
for i, (lab, y, f) in enumerate((('KT', q['KT'], bs.kt(jj, 1.25, .55, 3)), ('10 KQ', 10 * np.array(q['KQ']), 10 * bs.kq(jj, 1.25, .55, 3)))):
    a.plot(jj, f, color=SER[i], label=f'{lab}, B-series tests'); a.plot(q['J'], y, 'o', color=SER[i], ms=7, mec='white', mew=1.5, label=f'{lab}, this code')
a.set(title='B3-55, P/D 1.25 against B-series', xlabel='advance ratio J', ylabel='coefficient'); a.legend()
a = ax[2]
a.plot(h, [c[2] for c in conv], 'o-', color=SER[0], mec='white', ms=7)
for x, c in zip(h, conv): a.annotate(f'{c[0]}x{c[1]}', (x, c[2]), xytext=(4, 5), textcoords='offset points', fontsize=8, color=globals()['C']['ink2'])
refline(a, .146, 'tank test 0.146')
a.set(title='Lattice convergence, DTMB 4119, J = 0.833', xlabel='panel size 1/sqrt(M N)', ylabel='KT', xlim=(0, None))
fig.tight_layout(); fig.savefig(FIGS / 'verification.png')
for v in V: print('%-70s %8.4f %8.4f %6.1f%% %s' % (v['case'][:70], v['computed'], v['expected'], v['error_pct'], 'ok' if v['pass'] else 'FAIL'))
print('grid', conv, kt_ext)
