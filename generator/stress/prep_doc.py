# -*- coding: utf-8 -*-
"""Prepare a document source for the docx builders: typography, character widths, picture sizes, icons.

usage: prep_doc.py <src.json> <out.json> [assets_dir]

- every text string goes through decklib.typo (no dash at the start of a line, no short word left at its end);
- in a flowing document (`flow`) a code is not broken at its hyphen: ШВС-10, ВОЗ-5, 15-В get the non-breaking hyphen U+2011
  (Inter has the glyph); the sheets of the workbook are laid out line by line and keep the plain hyphen;
- "_metrics" gets the advance width of every character used, for Inter Regular and Bold (in em):
  the builder wraps text with them and knows the height of every block before Word lays it out;
- blocks with "file" get "_px": the picture size in pixels;
- small icons (check box, circle) are drawn next to the output file, in icons/.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from decklib import typo, FONT_FILES        # noqa: E402

SKIP = {'t', 'file', 'tone', 'fill', 'fills', 'dir', 'k', 'align', 'id', 'kind', 'key', 'keys', 'valign', 'color', 'icon', 'slides', 'marks', 'tints'}
chars = set(' 0123456789.,:;—–-«»„“()[]?!№%·→…/+=')
FLOW = False
# a letter, a hyphen, a digit (ШВС-10) or a digit, a hyphen, one capital letter (15-В)
CODE = re.compile(r'(?<=[A-Za-zА-Яа-яЁё])-(?=\d)|(?<=\d)-(?=[A-ZА-ЯЁ](?![A-Za-zА-Яа-яЁё]))')


def walk(x, key=None, assets=None):
    if isinstance(x, str):
        if key in SKIP:
            return x
        s = typo(x)
        if FLOW:
            s = CODE.sub('\u2011', s)
        chars.update(s)
        return s
    if isinstance(x, list):
        return [walk(v, key, assets) for v in x]
    if isinstance(x, dict):
        d = {k: walk(v, k, assets) for k, v in x.items()}
        if 'file' in d and assets:
            p = os.path.join(assets, d['file'])
            with Image.open(p) as im:
                d['_px'] = list(im.size)
            d['_path'] = os.path.abspath(p)
        return d
    return x


def icons(folder):
    os.makedirs(folder, exist_ok=True)
    s = 160
    im = Image.new('RGBA', (s, s), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, s - 10, s - 10), radius=26, outline=(15, 127, 140, 255), width=11, fill=(255, 255, 255, 255))
    im.save(os.path.join(folder, 'box.png'))
    im = Image.new('RGBA', (s, s), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((10, 10, s - 10, s - 10), outline=(15, 127, 140, 255), width=11, fill=(255, 255, 255, 255))
    im.save(os.path.join(folder, 'circle.png'))


def main():
    src, out = sys.argv[1:3]
    assets = sys.argv[3] if len(sys.argv) > 3 else None
    global FLOW
    data = json.load(open(src, encoding='utf-8'))
    FLOW = bool(data.get('flow'))
    data = walk(data, None, assets)
    metrics = {}
    for name, bold in (('r', False), ('b', True)):
        f = ImageFont.truetype(FONT_FILES[bold], 1000)
        metrics[name] = {ch: round(f.getlength(ch) / 1000.0, 4) for ch in sorted(chars) if ch != '\n'}
    data['_metrics'] = metrics
    icon_dir = os.path.join(os.path.dirname(os.path.abspath(out)), 'icons')
    icons(icon_dir)
    data['_icons'] = icon_dir
    json.dump(data, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('prepared', out, '| characters', len(chars))


if __name__ == '__main__':
    main()
