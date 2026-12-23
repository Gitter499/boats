"""Cable ports for the case walls (issue B1). Every wire has its own hole. The cup is filled with neutral-cure silicone 10 mm deep, from outside.
Origin on the outside of the case wall, z outward."""
from common import *

WALL_T, CUP, FL = 8., 12., 4.                           # part that goes through the wall, cup depth outside, flange
# hole diameters, rows from top. Wire outside diameter plus about 0.5 mm.
LAYOUT = {
    'power': [[5.2] * 8, [4.2, 4.2, 3.6, 3.6, 3.6, 3.6]],                                  # 4 thruster pairs; computers, pump, servo supply
    'battery_signal': [[5.6] * 5, [7.4, 7.4, 5.6, 5.6]],                                   # 4 controllers, button; loom to the computers x 2, lights, reset
    'computer': [[4.2, 4.2, 7.4, 7.4, 6.6], [5.6, 5.6, 5.6, 5.6]]}                        # supply, loom x 2, GNSS and radio; hydrophones x 2, two servo signals
PITCH_Y = 13.


def port(rows, usb=False):
    gap = 3.0
    w = max(sum(r) + gap * (len(r) - 1) for r in rows) + 8
    w += 26 if usb else 0
    h = PITCH_Y * len(rows) + 6
    p = box(w + 26, h + 8, FL, (0, 0, FL / 2), 6)
    p = p.union(box(w + 5, h + 5, FL + CUP, (0, 0, (FL + CUP) / 2), 4)).cut(box(w, h, CUP + 1, (0, 0, FL + (CUP + 1) / 2 - 0), 2.5))
    p = p.union(box(w - 2, h - 2, WALL_T, (0, 0, -WALL_T / 2 + .01), 2.5)).cut(box(w - 8, h - 8, WALL_T, (0, 0, -WALL_T / 2 - 2), 1.5))
    for i, r in enumerate(rows):
        y = PITCH_Y * ((len(rows) - 1) / 2 - i)
        x = -(sum(r) + gap * (len(r) - 1)) / 2 - (13 if usb else 0)
        for d in r:
            p = p.cut(cyl(d, 60, (x + d / 2, y, -30)))
            x += d + gap
    if usb:                                              # the plug of the camera cable passes, then the split plug closes it
        p = p.cut(box(9, 17, 60, (w / 2 - 12, 0, 0), 3))
    for sx in (-1, 1):
        p = p.cut(cyl(CLR['M4'], 40, (sx * (w / 2 + 8), 0, -20)))
    return p, (w - 2, h - 2)


def parts():
    f = '2 x M4 x 16, nut, wide washer; silicone under the flange'
    return [part(f'cable_port_{k}', port(v, k == 'computer')[0], 1, f, 'ASA', 60, note=f'Case cut-out {port(v, k == "computer")[1][0] + 1:.0f} x {port(v, k == "computer")[1][1] + 1:.0f} mm, corners R3. Support under the flange.', color=(.32, .35, .39), min_wall=2.2, down=(0, 0, -1))
            for k, v in LAYOUT.items()]


if __name__ == '__main__':
    export(parts())
