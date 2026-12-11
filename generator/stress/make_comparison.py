# -*- coding: utf-8 -*-
"""Side-by-side sheet of two palette samples.

usage: make_comparison.py <out.png> <label A> <a1.png> <a2.png> <a3.png> <label B> <b1.png> <b2.png> <b3.png>

Slide images are page renders of the sample decks (pdftoppm -r 110 gives 1467 px wide pages).
"""
import sys
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
cols = [(sys.argv[2], sys.argv[3:6]), (sys.argv[6], sys.argv[7:10])]
FONT = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
M, GAP, STRIP, BG, INK = 14, 28, 88, (201, 206, 211), (15, 47, 29)
SW = 1467
SH = round(SW * 9 / 16)
W = M * 2 + SW * 2 + GAP
H = M * 2 + STRIP + GAP + SH * 3 + GAP * 2
sheet = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(sheet)
font = ImageFont.truetype(FONT, 34)
for c, (label, files) in enumerate(cols):
    x = M + c * (SW + GAP)
    d.rectangle([x, M, x + SW - 1, M + STRIP - 1], fill=(255, 255, 255))
    d.text((x + 30, M + STRIP // 2), label, font=font, fill=INK, anchor='lm')
    y = M + STRIP + GAP
    for f in files:
        im = Image.open(f).convert('RGB').resize((SW, SH), Image.LANCZOS)
        sheet.paste(im, (x, y))
        y += SH + GAP
sheet.save(out, optimize=True)
print(out, sheet.size)
