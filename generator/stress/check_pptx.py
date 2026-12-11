# -*- coding: utf-8 -*-
"""Structural check of a .pptx package: dangling relationships, unreferenced parts,
content types, slide ids named outside sldIdLst, fonts used in runs."""
import sys, re, zipfile, posixpath
from xml.etree import ElementTree as ET
path = sys.argv[1]
z = zipfile.ZipFile(path)
names = set(z.namelist())
bad = 0
RELNS = '{http://schemas.openxmlformats.org/package/2006/relationships}'
referenced = set()
for n in sorted(names):
    if not n.endswith('.rels'):
        continue
    base = posixpath.dirname(posixpath.dirname(n))  # folder of the source part
    root = ET.fromstring(z.read(n))
    for rel in root.iter(RELNS + 'Relationship'):
        if rel.get('TargetMode') == 'External':
            continue
        t = rel.get('Target')
        tgt = posixpath.normpath(posixpath.join(base, t)) if not t.startswith('/') else t.lstrip('/')
        referenced.add(tgt)
        if tgt not in names:
            print('DANGLING', n, '->', t); bad += 1
parts = {n for n in names if not n.endswith('.rels') and n != '[Content_Types].xml'}
orphans = sorted(parts - referenced)
if orphans:
    print('UNREFERENCED parts:', len(orphans), orphans[:8])
ct = z.read('[Content_Types].xml').decode('utf-8')
over = set(re.findall(r'PartName="/([^"]+)"', ct))
missing_ct = sorted(o for o in over if o not in names)
if missing_ct:
    print('CONTENT TYPE without part:', len(missing_ct), missing_ct[:8]); bad += 1
pres = z.read('ppt/presentation.xml').decode('utf-8')
ids = re.findall(r'<p:sldId id="(\d+)"', pres)
other = set(re.findall(r'sldId id="(\d+)"', pres)) - set(ids)
if other:
    print('slide ids named outside sldIdLst:', sorted(other)[:10]); bad += 1
fonts = {}
for n in names:
    if re.match(r'ppt/slides/slide\d+\.xml$', n):
        x = z.read(n).decode('utf-8')
        for f in re.findall(r'<a:latin typeface="([^"]+)"', x):
            fonts[f] = fonts.get(f, 0) + 1
size = sum(i.file_size for i in z.infolist())
print('parts', len(names), '| slides', len(ids), '| layouts', len([n for n in names if re.match(r'ppt/slideLayouts/slideLayout\d+\.xml$', n)]),
      '| masters', len([n for n in names if re.match(r'ppt/slideMasters/slideMaster\d+\.xml$', n)]),
      '| media', len([n for n in names if n.startswith('ppt/media/')]), '| unpacked MB', round(size / 1e6, 2))
print('fonts in runs:', fonts)
print('RESULT', 'OK' if not bad else 'PROBLEMS %d' % bad)
