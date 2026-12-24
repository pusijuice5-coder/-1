# -*- coding: utf-8 -*-
"""Turn the generated pictures into deck assets.

usage: prep_images.py <dir with the generated PNG files> <assets/img>
The source files come from an image service, so they are only decoded by PIL and written again (run with python3 -I).
Singles are saved as they are; a grid (2x2) or a diptych (1x2) is cut along its white gutters.
"""
import os
import sys

import numpy as np
from PIL import Image

SRC, DST = sys.argv[1:3]
SINGLES = {'5xttrv': 'car_view', 'usu8so': 'cover', 'b1pke4': 'fist', 'fop9eu': 'breath', '3m9dxc': 'pedals',
           'g5c31h': 'cluster', 'or10r1': 'pothole', 'a5n0xm': 'hazard', 'tkesn8': 'fuel', '3w9hkc': 'road'}
GRIDS = {'kqmlbo': (2, 2, ['pencils', 'sverka', 'test', 'envelope']), 'x9tuf0': (2, 2, ['talk', 'window', 'evening', 'tea']),
         'e39whk': (2, 1, ['sign_red', 'sign_yawn']), 'zc6haj': (2, 1, ['sign_tap', 'sign_smile']),
         '3ple4g': (2, 2, ['lunch', 'stretch', 'support', 'bedroom'])}


def gutter(a, axis, lo, hi):
    """The white stripe between two pictures: (first, last) index of near-white lines inside lo..hi."""
    prof = a.min(axis=2).mean(axis=1 - axis) if axis == 1 else a.min(axis=2).mean(axis=1)
    idx = [i for i in range(lo, hi) if prof[i] > 235]
    if not idx:
        mid = (lo + hi) // 2
        return mid, mid
    return idx[0], idx[-1]


def find(key):
    for f in os.listdir(SRC):
        if key in f and f.endswith('.png'):
            return os.path.join(SRC, f)
    raise SystemExit('no source file for ' + key)


def save(im, name):
    out = os.path.join(DST, name + '.jpg')
    im.convert('RGB').save(out, 'JPEG', quality=90, optimize=True)
    print('%-12s %4dx%-4d %5.0f KB' % (name, im.size[0], im.size[1], os.path.getsize(out) / 1024))


os.makedirs(DST, exist_ok=True)
for key, name in SINGLES.items():
    im = Image.open(find(key)); im.load()
    save(im, name)
for key, (cols, rows, names) in GRIDS.items():
    im = Image.open(find(key)).convert('RGB'); im.load()
    a = np.asarray(im).astype(np.int32)
    w, h = im.size
    x0, x1 = gutter(a, 1, w // 2 - 40, w // 2 + 40)       # vertical gutter: columns
    xs = [(0, x0 - 3), (x1 + 4, w)]
    if rows == 2:
        y0, y1 = gutter(a, 0, h // 2 - 40, h // 2 + 40)
        ys = [(0, y0 - 3), (y1 + 4, h)]
    else:
        ys = [(0, h)]
    k = 0
    for (ya, yb) in ys:
        for (xa, xb) in xs:
            save(im.crop((xa, ya, xb, yb)), names[k]); k += 1
