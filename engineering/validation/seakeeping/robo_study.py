"""RoboBoat seakeeping study on the current design: motions, camera, wet deck, jet aim, station keeping, simulator coefficients."""
import numpy as np
from common import G, design, lines, silhouette
import waves as WV
import robo
from robo import Case, DEG, HEAD

WINDS = (4., 6., 8., 10.)
EXPOSURE, LATENCY = .005, .03                                         # camera exposure and IMU-to-image time offset [s]
WF = np.linspace(1.6, 14, 311)


def slim(s): return {k: v for k, v in s.items() if k not in ('R', 'Bv', 'S', 'wf')}


def fetch_table(boat='roboboat'):
    """Effective fetch by wind direction [deg, metres] at every course point of sites.json."""
    import json
    d = json.loads((WV.HERE / 'sites.json').read_text())
    return [[(b, WV.effective_fetch(p['fetch_m'], d['bearings_deg'], b)) for b in range(0, 360, 15)] for p in d[boat]['points']]


def study():
    D, o = design('roboboat'), {}
    L = lines('roboboat')
    c = Case()
    o['geo'], o['mp'] = c.geo, dict(mass=c.mp['mass'], cg=c.mp['cg'], inertia=c.mp['inertia'])
    o['K'], o['A0'] = c.K, c.db['A0']
    o['fetch'] = fetch_table()
    F = max(x[1] for p in o['fetch'] for x in p)
    o['design_fetch'] = F
    o['sea'] = {}
    for u in WINDS:
        hs, tp = WV.jonswap_fetch(u, F)
        for U in (0., 1.5): o['sea'][u, U] = dict(slim(c.sea(hs, tp, U)), hs=hs, tp=tp)
    s8 = c.sea(*WV.jonswap_fetch(8., F))
    o['natural'], o['drift'] = c.natural(s8), {u: c.drift(c.sea(*WV.jonswap_fetch(u, F))) for u in WINDS}
    # numerical uncertainty: panels and frequency step
    fine = Case(nx=36, m=8, points=False, omegas=robo.OMEGA[::2])
    f8 = fine.sea(*WV.jonswap_fetch(8., F))
    o['convergence'] = {k: (np.nanmax(s8[k]), np.nanmax(f8[k])) for k in ('heave', 'roll', 'pitch')}
    o['cross_flow'] = robo.cross_flow(c)
    # wind areas from the CAD
    A, h, x = silhouette(c.parts, c.geo['sink'], 1)
    Af, hf, _ = silhouette(c.parts, c.geo['sink'], 0)
    o['area'] = dict(side=A, front=Af, x_centre=x - c.mp['cg'][0], height=h)
    q = o['cross_flow']
    hy = D['hydro']
    o['keeping'] = robo.keeping(c, A, Af, x - c.mp['cg'][0], HEAD, F, current=.15, surge=(hy['surge']['lin'], hy['surge']['quad']), sway=(0., q['sway']))
    # demihull spacing
    o['spacing'] = {}
    for sep in (.50, .60, .70):
        k = Case(nx=20, m=6, sep=sep, omegas=robo.OMEGA[::2], headings=np.array([90., 135., 180.]))
        s = k.sea(*WV.jonswap_fetch(8., F))
        o['spacing'][sep] = dict(gm=k.K[3, 3] / (k.mp['mass'] * G), roll=np.max(s['roll']), pitch=np.max(s['pitch']), heave=np.max(s['heave']), roll_rate=np.max(s['roll_rate']),
                                 rel=max(np.max(v['rms']) for nm, v in s['rel'].items() if 'crossbeam' in nm))
    # response to first-order forces while the thrusters hold station is not controlled: report the slow part only
    return o


def camera(o, D):
    """Pixels per degree, blur per exposure and the attitude error left after correction with a delayed IMU, from rms rates."""
    cam = D['camera']
    f = cam['width'] / 2 / np.tan(np.radians(cam['hfov_deg'] / 2))
    out = {}
    for (u, U), s in o['sea'].items():
        r = max(np.max(np.hypot(s['pitch_rate'], s['yaw_rate'])), 0)
        out[u, U] = dict(pitch=np.max(s['pitch']), roll=np.max(s['roll']), pitch_rate=np.max(s['pitch_rate']), roll_rate=np.max(s['roll_rate']), blur_px=2 * np.radians(r) * EXPOSURE * f,
                         attitude_error=np.max(s['pitch_rate']) * LATENCY, out_of_frame=3 * np.max(s['pitch']))
    vf = 2 * DEG(np.arctan(np.tan(np.radians(cam['hfov_deg'] / 2)) * cam['height'] / cam['width']))
    return out, vf


def coefficients(o, D):
    """Values for the hydro block of roboboat/design.yaml. Sway and yaw drag from strips; linear terms make the damping at 0.05 m/s or
    0.05 rad/s twice the quadratic part, which is what an oscillating flat-sided hull shows at small amplitude."""
    A, q = o['A0'], o['cross_flow']
    cy = 2 * q['sway'] * .05
    return dict(added_mass=dict(surge=round(float(A[0, 0]), 1), sway=round(float(A[1, 1]), 1), yaw=round(float(A[5, 5]), 2)), izz=round(float(o['mp']['inertia'][2, 2]), 2),
                sway=dict(lin=round(cy, 1), quad=round(q['sway'], 0)), yaw=dict(lin=round(2 * q['yaw'] * .05, 2), quad=round(q['yaw'], 1)))


def checks(R, o):
    c, D = R.check, design('roboboat')
    cam, vf = camera(o, D)
    k = {q: max(cam[8., 0.][q], cam[8., 1.5][q]) for q in cam[8., 0.]}                        # worst of holding station and running at 1.5 m/s
    lim = np.degrees(.012)
    top = vf / 2 - abs(D['camera']['pitch_deg'])
    c('S20', 'roboboat', 'Horizon stays in frame: 3 x rms pitch at 8 m/s wind, 0 to 1.5 m/s', 'panel method + viscous damping, fetch-limited sea', k['out_of_frame'], 'deg', f'<= {top:.1f}', top - k['out_of_frame'], k['out_of_frame'] <= top, 'IMU log at anchor on a windy day')
    c('S21', 'roboboat', 'Camera attitude error after IMU correction with 30 ms offset, 8 m/s wind, 0 to 1.5 m/s', 'rms pitch rate x offset', k['attitude_error'], 'deg', f'<= {lim:.2f} (tracker setting)', lim - k['attitude_error'], k['attitude_error'] <= lim, 'log image and IMU time stamps')
    c('S22', 'roboboat', 'Motion blur at 5 ms exposure, 2 x rms, 8 m/s wind, 0 to 1.5 m/s', 'rms pitch and yaw rate', k['blur_px'], 'px', '<= 2', 2 - k['blur_px'], k['blur_px'] <= 2, 'dock test with the camera')
    rel = o['sea'][10., 0.]['rel']
    b = min((v['clearance'] / np.max(v['in1000']), nm) for nm, v in rel.items() if 'crossbeam' in nm)
    c('S23', 'roboboat', f'Bridge clearance over the 1-in-1000 relative wave at 10 m/s wind ({b[1]})', 'diffracted, radiated and incident waves', b[0], '-', '>= 1.2', b[0] - 1.2, b[0] >= 1.2, 'video under the bridge')
    w = max(np.max(v['per_hour']) for nm, v in o['sea'][8., 0.]['rel'].items() if 'deck' in nm)
    c('S24', 'roboboat', 'Water over a bow or stern deck at 8 m/s wind', 'same, events per hour', w, '1/h', '<= 60', 60 - w, w <= 60, 'video')
    j = o['sea'][6., 0.]
    e = np.max(np.hypot(j['jet_v'], j['jet_h']))
    c('S25', 'roboboat', 'Water-jet miss at 4 m from boat motion, rms, 6 m/s wind, no aim correction', 'panel method', e, 'm', '<= 0.10', .10 - e, e <= .10, 'jet test in waves')
    w = o['keeping'][:, 1].min()
    c('S26', 'roboboat', 'Holds station with the weather on any side, 80 % thrust, 0.15 m/s current', 'wind + mean wave drift + current against the thruster allocation', w, 'm/s wind', '>= 10', w - 10, w >= 10, 'hold test on a windy day')


def summary(o):
    f = lambda d: {str(k): f(v) for k, v in d.items()} if isinstance(d, dict) else d
    cam, vf = camera(o, design('roboboat'))
    r = f(o)
    r.update(camera=f(cam), vertical_fov=vf, hydro=coefficients(o, design('roboboat')))
    return r
