# -*- coding: utf-8 -*-
"""Builds the deck «Soft Collection: общение с должниками».
usage: build_deck.py out.pptx [outline.txt]
The trainer's words for the notes come from the manual's sources (dump_blocks.js needs node).
DECK_CACHE – a folder for the drawn pictures (default: a folder in the system temp)."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib            # noqa: E402
import notes          # noqa: E402
import slides         # noqa: E402

LIMIT = 45            # words on a slide: more than that is a warning


def words(texts):
    return sum(len(re.findall(r'[0-9A-Za-zА-Яа-яЁё]+(?:[-–][0-9A-Za-zА-Яа-яЁё]+)*', t)) for t in texts)


def main(out, outline=None):
    day = json.loads(subprocess.run(['node', os.path.join(HERE, 'dump_blocks.js')], capture_output=True, text=True, check=True).stdout)
    cache = os.environ.get('DECK_CACHE') or os.path.join(tempfile.gettempdir(), 'soft_collection_deck_cache')
    d = lib.Deck(cache)
    slides.build(d, notes.Manual(day))
    d.save(out)
    rows, prev, heavy = [], None, []
    for n, kicker, title, texts in d.outline:
        w = words(texts)
        if w > LIMIT:
            heavy.append((n, w))
        if title == prev:
            rows[-1][0] = '%s–%d' % (rows[-1][0].split('–')[0], n)
            rows[-1][3] = max(rows[-1][3], w)
        else:
            rows.append([str(n), kicker.replace('\v', ' · '), title, w])
        prev = title
    text = '\n'.join('%-6s %-44s %s  [%d]' % (r[0], r[1], r[2], r[3]) for r in rows)
    if outline:
        open(outline, 'w', encoding='utf-8').write(text + '\n')
    print('deck: %d slides, %d titles' % (d.n, len(rows)))
    for msg in d.warnings:
        print('WARNING', msg)
    for n, w in heavy:
        print('WARNING slide %d: %d words on the slide' % (n, w))
    return 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
