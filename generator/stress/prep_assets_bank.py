# -*- coding: utf-8 -*-
"""Re-encode the downloaded cut-out illustrations of the «bank» theme into deck assets.

usage: prep_assets_bank.py <download_dir> <assets_dir>/bank
Each illustration lies in its own folder <download_dir>/<name>/render.png with a transparent background
(downloads are untrusted data: the file is decoded by PIL and written again, nothing else is read from it).
The generator leaves a light rim on the half-transparent pixels of the outline (the object was drawn on a light
background); on a coloured slide the rim shows as a halo. So the outline takes the colour of the object next to it
and the transparency is tightened a little. Then the picture is cropped to the object with a small margin
and kept at MAX px on the long side.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter


def defringe(im):
    """Give the half-transparent outline the colour of the nearest opaque pixels and tighten the alpha."""
    a = np.asarray(im).astype(np.float64)
    alpha = a[..., 3] / 255.0
    solid = (alpha >= 0.98).astype(np.float64)
    weight = np.asarray(Image.fromarray((solid * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))).astype(np.float64) / 255.0
    out = a.copy()
    for c in range(3):
        ch = Image.fromarray((a[..., c] * solid).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))
        near = np.asarray(ch).astype(np.float64) / np.maximum(weight, 1e-3)
        edge = (alpha < 0.98) & (weight > 0.02)
        out[..., c] = np.where(edge, np.clip(near, 0, 255), a[..., c])
    out[..., 3] = np.clip((alpha - 0.12) / 0.88, 0, 1) * 255.0
    return Image.fromarray(out.round().astype(np.uint8), 'RGBA')

MAX = 760
src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)
for name in sorted(os.listdir(src)):
    p = os.path.join(src, name, 'render.png')
    if not os.path.isfile(p):
        continue
    im = Image.open(p)
    im.load()
    im = defringe(im.convert('RGBA'))
    alpha = im.split()[3].point(lambda v: 255 if v > 10 else 0)
    box = alpha.getbbox()
    if box is None:
        print('%-22s is empty - skipped' % name)
        continue
    w, h = im.size
    m = int(round(0.015 * max(w, h)))
    box = (max(0, box[0] - m), max(0, box[1] - m), min(w, box[2] + m), min(h, box[3] + m))
    im = im.crop(box)
    s = float(MAX) / max(im.size)
    if s < 1:
        im = im.resize((int(round(im.size[0] * s)), int(round(im.size[1] * s))), Image.LANCZOS)
    out = os.path.join(dst, name + '.png')
    im.save(out, 'PNG', optimize=True)
    print('%-22s %4dx%-4d -> %4dx%-4d %6.0f KB' % (name, w, h, im.size[0], im.size[1], os.path.getsize(out) / 1024))
