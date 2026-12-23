# -*- coding: utf-8 -*-
"""Handwritten remarks of the «bank» theme: a short phrase in a marker script with a quick underline, as a PNG.

The phrase goes to the slide as a picture, so the show computer needs no extra font; the words are repeated in the
alternative text of the picture. Font: Caveat, bold instance (SIL OFL, assets/fonts/OFL_Caveat.txt).
"""
import hashlib
import math
import os

from PIL import Image, ImageDraw, ImageFont

FONT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts', 'Caveat.ttf')
PX_PER_IN = 300


def _font(px):
    f = ImageFont.truetype(FONT_FILE, px)
    try:
        f.set_variation_by_axes([700])
    except Exception:           # a static file or FreeType without variations: the regular weight is used
        pass
    return f


def remark(text, color, out_dir, pt=24, underline=True):
    """Draw the phrase. Returns (path to the PNG, width in inches, height in inches)."""
    key = hashlib.md5(('%s|%s|%s|%s' % (text, color, pt, underline)).encode('utf-8')).hexdigest()[:16]
    path = os.path.join(out_dir, 'remark_%s.png' % key)
    px = int(round(pt / 72.0 * PX_PER_IN))
    f = _font(px)
    left, top, right, bottom = f.getbbox(text)
    ascent, descent = f.getmetrics()
    pad = int(px * 0.3)
    w = right - left + 2 * pad
    h = ascent + descent + pad + (int(px * 0.32) if underline else 0)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rgb = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))
    d.text((pad - left, pad // 2), text, font=f, fill=rgb + (255,))
    if underline:
        # one quick stroke of a marker: slightly bent, thicker in the middle, a little longer than the phrase
        seed = int(key[:6], 16)
        bend = px * (0.05 + 0.04 * ((seed % 7) / 6.0))
        tilt = px * 0.05 * (((seed // 7) % 5) / 2.0 - 1.0)
        x0, x1 = pad * 0.6, w - pad * 0.7
        y0 = pad // 2 + ascent + px * 0.14
        r0 = px * 0.045
        steps = int(x1 - x0)
        for i in range(steps + 1):
            t = i / float(steps)
            x = x0 + (x1 - x0) * t
            y = y0 - bend * math.sin(math.pi * t) + tilt * t
            r = r0 * (0.45 + 0.55 * math.sin(math.pi * min(1.0, t * 1.15) ** 0.7))
            d.ellipse((x - r, y - r, x + r, y + r), fill=rgb + (255,))
    box = im.split()[3].getbbox()
    m = int(px * 0.06)
    box = (max(0, box[0] - m), max(0, box[1] - m), min(w, box[2] + m), min(h, box[3] + m))
    im = im.crop(box)
    im.save(path, 'PNG', optimize=True)
    return path, im.size[0] / float(PX_PER_IN), im.size[1] / float(PX_PER_IN)
