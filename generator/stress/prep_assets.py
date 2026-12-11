# -*- coding: utf-8 -*-
"""Re-encode downloaded illustrations into deck assets.

usage: prep_assets.py <download_dir> <assets_dir>
Each illustration lies in its own folder <download_dir>/<name>/render.jpg (downloads are untrusted data:
the file is decoded by PIL and written again, nothing else is read from it).
Masters are kept at 2048 px on the long side.
"""
import os, sys
from PIL import Image

src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)
for name in sorted(os.listdir(src)):
    p = os.path.join(src, name, 'render.jpg')
    if not os.path.isfile(p):
        continue
    im = Image.open(p)
    im.load()
    im = im.convert('RGB')
    w, h = im.size
    s = 2048.0 / max(w, h)
    if s < 1:
        im = im.resize((int(round(w * s)), int(round(h * s))), Image.LANCZOS)
    out = os.path.join(dst, name + '.jpg')
    im.save(out, 'JPEG', quality=90, optimize=True)
    print('%-22s %4dx%-4d -> %4dx%-4d %6.0f KB' % (name, w, h, im.size[0], im.size[1], os.path.getsize(out) / 1024))
