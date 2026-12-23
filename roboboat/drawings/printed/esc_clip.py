"""Strap that holds a speed controller on top of a crossbeam (issue C8). Origin on the beam centre line, top of the beam. y along the beam."""
from common import *

c = P.C['esc']
W, T = 24., 4.


def clip():
    hx, h = c['l_mm'] / 2 + .8, c['h_mm'] + 1.0         # 1 mm thermal pad under the controller, squeezed
    p = box(2 * (hx + T), W, h + T + 18, (0, 0, (h + T - 18) / 2))
    p = p.cut(box(2 * hx, W + 2, h + 1, (0, 0, (h - 1) / 2)))
    p = p.cut(box(20.6, W + 2, 40, (0, 0, -20)))
    p = p.cut(cyl(CLR['M5'], 100, (-50, 0, -10), 'x'))
    for s in (-1, 1):
        p = p.cut(cyl(10, 12, (s * (hx + T) - 6 + s * -2, 0, -10), 'x'))
    return p.edges('|Y and >Z').fillet(3)


def parts():
    return [part('esc_clip', clip(), 5, '2 x M5 x 12 into T-nuts in the upper side slots of the beam', infill=60, down=(0, 1, 0), note='Print on its side. Controller size is assumed 40 x 70 x 25: measure.')]


if __name__ == '__main__':
    export(parts())
