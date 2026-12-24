# -*- coding: utf-8 -*-
"""Build the training deck from the manual.

usage: python3 build.py <out.pptx> [<titles.txt>] [--prune-icons]
The speaker notes are taken word for word from the manual (../manual_blocks_*.js), so the deck follows it.
needs: python-pptx, Pillow, node (to read the manual), Liberation Sans; assets are made by prep_images.py,
render_icons.js and make_assets.py.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import Deck          # noqa: E402

DUMP = ("const b=[...require('./manual_blocks_1.js'),...require('./manual_blocks_2.js'),...require('./manual_blocks_3.js')];"
        "process.stdout.write(JSON.stringify(b));")


def main():
    out = sys.argv[1]
    data = subprocess.run(['node', '-e', DUMP], cwd=os.path.dirname(HERE), check=True, capture_output=True).stdout
    with tempfile.NamedTemporaryFile('wb', suffix='.json', delete=False) as f:
        f.write(data)
    D = Deck(f.name, os.path.join(HERE, 'assets'))
    os.unlink(f.name)
    for mod in ('slides_1', 'slides_2', 'slides_3'):
        if os.path.isfile(os.path.join(HERE, mod + '.py')):
            __import__(mod).build(D)
    D.save(out)
    print('%d slides -> %s' % (D.n, out))
    for w in D.warn:
        print('WARN', w)
    extra = sorted(set(os.listdir(os.path.join(HERE, 'assets', 'icons'))) - D.used)
    if extra and '--prune-icons' in sys.argv:
        for f in extra:
            os.remove(os.path.join(HERE, 'assets', 'icons', f))
        print('removed %d icon files the deck does not use' % len(extra))
    if len(sys.argv) > 2 and not sys.argv[2].startswith('--'):
        with open(sys.argv[2], 'w', encoding='utf-8') as f:
            blk = 0
            for n, b, t, mark in D.titles:
                if b != blk:
                    blk = b
                    f.write('\n— Блок №%d —\n' % b)
                f.write('%d. %s%s\n' % (n, t, ' [%s]' % mark if mark else ''))


if __name__ == '__main__':
    main()
