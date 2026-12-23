# -*- coding: utf-8 -*-
"""Background of the «bank» theme: a light sheet of fluted glass with soft green glows behind it.

usage: make_glass_bg.py <out.jpg> [width]

The picture is drawn from scratch (numpy + PIL), nothing is copied from the reference deck: a smooth field of
pale green glows on a near-white base, seen through vertical glass flutes - every flute shows its own slightly
shifted and squeezed piece of the field, so thin vertical steps appear, as on frosted fluted glass.
The colours are the corporate ones: light grey-green #EDEFEE, soft greens #DEECDD and #C1DFC4, a hint of #4CEA4C.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

out = sys.argv[1]
W = int(sys.argv[2]) if len(sys.argv) > 2 else 2400
H = int(round(W * 9 / 16.0))
FLUTES = 26                    # vertical flutes across the slide


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def field(x, y):
    """The smooth picture behind the glass. x, y in 0..1 (arrays) -> RGB array."""
    base = rgb('F3F6F4')
    img = np.empty(x.shape + (3,), dtype=np.float64)
    img[...] = base
    glows = (                    # centre x, y, radius x, radius y, colour, strength
        (0.93, 0.02, 0.42, 0.62, 'BFE6C4', 0.85),
        (1.02, 0.98, 0.36, 0.52, 'A9E8B0', 0.55),
        (0.02, 0.92, 0.42, 0.58, 'CDE7D2', 0.80),
        (0.42, -0.08, 0.40, 0.40, 'FFFFFF', 0.90),
        (0.10, 0.10, 0.30, 0.38, 'E3F1E5', 0.70),
        (0.62, 1.08, 0.34, 0.36, 'E0F0E2', 0.60),
    )
    for cx, cy, rx, ry, col, k in glows:
        d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
        a = (k * np.exp(-1.6 * d))[..., None]
        img = img * (1 - a) + rgb(col) * a
    return img


xs = (np.arange(W) + 0.5) / W
ys = (np.arange(H) + 0.5) / H
fw = 1.0 / FLUTES
idx = np.floor(xs / fw)
u = xs / fw - idx                                   # 0..1 inside a flute
# every flute shows a squeezed, mirrored piece of the field around its own centre
sample_x = (idx + 0.5 - (u - 0.5) * 0.9) * fw + 0.012 * np.sin(idx * 1.7)
X, Y = np.meshgrid(sample_x, ys)
img = field(X, Y)
# the round profile of a flute: a little lighter on its left slope, a little darker on the right edge
shade = 1.0 + 0.012 * np.cos(np.pi * u) - 0.016 * np.exp(-((1 - u) / 0.06) ** 2) + 0.010 * np.exp(-(u / 0.05) ** 2)
img = img * shade[None, :, None]
# the glass is frosted: the steps fade toward the middle of the slide, where the content sits
cx = np.abs(xs - 0.5) * 2
keep = 0.55 + 0.45 * cx ** 1.5
smooth = field(*np.meshgrid(xs, ys))
img = smooth * (1 - keep[None, :, None]) + img * keep[None, :, None]
img = np.clip(img, 0, 255).astype(np.uint8)
im = Image.fromarray(img, 'RGB').filter(ImageFilter.GaussianBlur(0.6))
im.save(out, 'JPEG', quality=90, optimize=True, subsampling=0)
print(out, im.size)
