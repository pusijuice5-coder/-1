# -*- coding: utf-8 -*-
"""Draw the outline figure for the workbook sheet «Мой первый сигнал».

The slide picture has glowing spots on it; a printed sheet needs a clean figure the participant marks with a pen.

usage: python3 -I make_silhouette.py <out.png>
"""
import sys
from PIL import Image, ImageDraw, ImageFilter

S = 4                      # supersampling
W, H = 520, 1080           # final size, px
FILL = (238, 245, 246)     # a little lighter than the light tint of the palette
LINE = (15, 127, 140)      # main colour


def mask():
    m = Image.new('L', (W * S, H * S), 0)
    d = ImageDraw.Draw(m)

    def el(cx, cy, rx, ry):
        d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=255)

    def rr(x0, y0, x1, y1, r):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=255)

    def limb(x0, y0, x1, y1, w):
        d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=255, width=w * S)
        el(x0, y0, w / 2, w / 2)
        el(x1, y1, w / 2, w / 2)

    cx = W / 2
    el(cx, 150, 98, 112)                       # head
    rr(cx - 32, 236, cx + 32, 300, 10)         # neck
    rr(cx - 104, 282, cx + 104, 640, 70)       # torso
    for s in (-1, 1):
        limb(cx + s * 118, 338, cx + s * 196, 600, 50)     # arm
        el(cx + s * 203, 634, 29, 38)                      # hand
        rr(cx + s * 56 - 46, 560, cx + s * 56 + 46, 1016, 40)   # leg
        el(cx + s * 66, 1016, 56, 30)                      # foot
    m = m.filter(ImageFilter.GaussianBlur(6 * S))          # melt the joints together
    return m.point(lambda v: 255 if v > 128 else 0)


def main(out):
    m = mask()
    k = 2 * (2 * S) + 1                                    # outline about 4 px thick in the final picture
    outer = m.filter(ImageFilter.MaxFilter(k))
    img = Image.new('RGB', m.size, (255, 255, 255))
    img.paste(LINE, mask=outer)
    img.paste(FILL, mask=m.filter(ImageFilter.MinFilter(k)))
    img = img.resize((W, H), Image.LANCZOS)
    img.save(out, dpi=(300, 300))
    print('saved', out, img.size)


if __name__ == '__main__':
    main(sys.argv[1])
