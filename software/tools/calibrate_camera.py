"""Camera calibration in three steps. Run from software/. Do it at the resolution and focus used on the boat.

  python tools/calibrate_camera.py board --out board.png          print at 100 % on A3/A2, glue to something flat, measure a square
  python tools/calibrate_camera.py lens frames_dir --square 0.040  25+ sharp views, board tilted and in every corner -> fx fy cx cy dist
  python tools/calibrate_camera.py mount marks.csv --yaml lens.yaml  boat afloat and loaded -> mount_z and pitch_deg

marks.csv for `mount` has the columns range_m,u,v[,roll,pitch]: tape distance from the boat's reference point to a float,
the pixel where that float meets the water, and the autopilot attitude [rad]. Five distances between 2 and 12 m are enough.
Mount height is worth measuring this way: 5 cm wrong gives 8 % range error.
Paste the printed YAML into `camera:` of config/perception.yaml.
"""
from __future__ import annotations
import argparse
import csv
import math
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from helm.perception.camera import CameraModel  # noqa: E402

DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)


def charuco(cols: int, rows: int, square: float) -> cv2.aruco.CharucoBoard:
    return cv2.aruco.CharucoBoard((cols, rows), square, .74 * square, DICT)


def corners_of(img, board=None, inner=None):
    """-> (object points, image points) of one view, or None."""
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    if board is not None:
        c, ids, _, _ = cv2.aruco.CharucoDetector(board).detectBoard(grey)
        if ids is None or len(ids) < 8:
            return None
        return board.getChessboardCorners()[np.ravel(ids)].astype(np.float32), c.reshape(-1, 1, 2)
    (nx, ny), square = inner
    ok, c = cv2.findChessboardCornersSB(grey, (nx, ny), flags=cv2.CALIB_CB_EXHAUSTIVE | cv2.CALIB_CB_ACCURACY)
    if not ok:
        return None
    obj = np.zeros((nx * ny, 3), np.float32)
    obj[:, :2] = np.mgrid[0:nx, 0:ny].T.reshape(-1, 2) * square
    return obj, c


def solve_lens(views, size) -> dict:
    """Calibrates, drops views whose error is far above the rest, calibrates again."""
    for _ in range(2):
        obj, img = [v[0] for v in views], [v[1] for v in views]
        rms, K, D, _, _, _, _, err = cv2.calibrateCameraExtended(obj, img, size, None, None)
        err = err.ravel()
        good = err < max(2.5 * np.median(err), .3)
        if good.all():
            break
        views = [v for v, g in zip(views, good) if g]
    pts = np.concatenate([v[1].reshape(-1, 2) for v in views]) / size
    cover = len({(int(x * 4), int(y * 3)) for x, y in np.clip(pts, 0, .999)}) / 12
    D = np.ravel(D)[:5]
    return dict(fx=float(K[0, 0]), fy=float(K[1, 1]), cx=float(K[0, 2]), cy=float(K[1, 2]), dist=[round(float(d), 5) for d in D],
                width=size[0], height=size[1], views=len(views), rms_px=float(rms), coverage=cover,
                hfov_deg=math.degrees(2 * math.atan(size[0] / 2 / K[0, 0])))


def solve_mount(cam_cfg: dict, marks: list[dict]) -> tuple[dict, np.ndarray]:
    """Height and pitch of the lens from waterline points at known distances. -> (settings, range residuals [m])"""
    def residual(p):
        cam = CameraModel.from_config({**cam_cfg, 'mount_z': p[0], 'pitch_deg': p[1]})
        out = []
        for m in marks:                                              # compare image rows: errors there are even
            roll, pitch = float(m.get('roll') or 0), float(m.get('pitch') or 0)
            b, rng = cam.water_point(float(m['u']), float(m['v']), roll, pitch), float(m['range_m'])
            brg = math.atan2(b[1], b[0]) if b is not None else 0.0
            uv, _ = cam.project([(rng * math.cos(brg), rng * math.sin(brg), 0.0)], roll, pitch)
            out.append(uv[0, 1] - float(m['v']))
        return np.array(out)
    p = np.array([cam_cfg.get('mount_z', .62), cam_cfg.get('pitch_deg', -5.0)])
    for _ in range(12):
        r = residual(p)
        J = np.column_stack([(residual(p + d) - r) / h for d, h in ((np.array([1e-3, 0]), 1e-3), (np.array([0, 1e-2]), 1e-2))])
        step = np.linalg.lstsq(J, -r, rcond=None)[0]
        p = p + np.clip(step, [-.1, -2], [.1, 2])
        if np.abs(step).max() < 1e-6:
            break
    cam = CameraModel.from_config({**cam_cfg, 'mount_z': p[0], 'pitch_deg': p[1]})
    err = []
    for m in marks:
        w = cam.water_point(float(m['u']), float(m['v']), float(m.get('roll') or 0), float(m.get('pitch') or 0))
        err.append(math.hypot(w[0], w[1]) - float(m['range_m']) if w is not None else math.nan)
    return {'mount_z': round(float(p[0]), 3), 'pitch_deg': round(float(p[1]), 2)}, np.array(err)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='do', required=True)
    b = sub.add_parser('board'); b.add_argument('--out', default='board.png')
    l = sub.add_parser('lens'); l.add_argument('frames'); l.add_argument('--square', type=float, required=True, help='measured, m')
    l.add_argument('--chess', help='plain chessboard instead, inner corners, e.g. 9x6'); l.add_argument('--yaml', default='lens.yaml')
    m = sub.add_parser('mount'); m.add_argument('marks'); m.add_argument('--yaml', default='lens.yaml')
    for p in (b, l):
        p.add_argument('--cols', type=int, default=9); p.add_argument('--rows', type=int, default=6)
    a = ap.parse_args()
    if a.do == 'board':
        cv2.imwrite(a.out, charuco(a.cols, a.rows, .04).generateImage((a.cols * 400, a.rows * 400), marginSize=80))
        print(f'{a.out}: {a.cols} x {a.rows} squares. Measure one square after printing and pass it as --square.')
    elif a.do == 'lens':
        board = None if a.chess else charuco(a.cols, a.rows, a.square)
        inner = (tuple(map(int, a.chess.split('x'))), a.square) if a.chess else None
        files = sorted(p for p in Path(a.frames).iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png'))
        views, size = [], None
        for p in files:
            img = cv2.imread(str(p))
            if img is None:
                continue
            if size and size != img.shape[1::-1]:
                raise SystemExit(f'{p.name}: {img.shape[1::-1]} differs from {size}. Calibrate one resolution at a time.')
            size = img.shape[1::-1]
            v = corners_of(img, board, inner)
            print(f'{p.name}: {"no board" if v is None else str(len(v[1])) + " corners"}')
            views += [v] if v else []
        if len(views) < 8:
            raise SystemExit(f'only {len(views)} usable views, need at least 8, better 25')
        r = solve_lens(views, size)
        print(f"{r['views']} views used, error {r['rms_px']:.2f} px, {100 * r['coverage']:.0f} % of the image covered, HFOV {r['hfov_deg']:.1f} deg")
        if r['rms_px'] > .6 or r['coverage'] < .9 or r['views'] < 15:
            print('WEAK: aim for < 0.6 px, > 90 % coverage, 15+ views. Usual causes: motion blur, a bent board, no views in the corners.')
        out = {k: (round(r[k], 2) if isinstance(r[k], float) else r[k]) for k in ('width', 'height', 'fx', 'fy', 'cx', 'cy', 'dist')}
        Path(a.yaml).write_text(yaml.safe_dump(out, sort_keys=False))
        print(f'camera:   # {a.yaml}\n' + yaml.safe_dump(out, sort_keys=False))
    else:
        cam_cfg = yaml.safe_load(open(a.yaml))
        marks = list(csv.DictReader(open(a.marks, newline='')))
        if len(marks) < 3:
            raise SystemExit('need at least 3 marks')
        got, err = solve_mount(cam_cfg, marks)
        for mk, e in zip(marks, err):
            print(f"  {float(mk['range_m']):5.2f} m  range error {e:+.2f} m")
        print(yaml.safe_dump(got, sort_keys=False))


if __name__ == '__main__':
    main()
