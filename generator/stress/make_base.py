# -*- coding: utf-8 -*-
"""Make a slide-less base from the «We build Products» template.

usage: make_base.py <template.pptx> <out.pptx> [all|slim]
all  - keep both masters and every layout; slim - first master, layouts listed in KEEP.
"""
import sys
from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn
KEEP = {'Default Layout', 'Full screen background image layout', 'No title layout', 'Intro layout', 'Default long title layout'}
src, dst = sys.argv[1:3]
mode = sys.argv[3] if len(sys.argv) > 3 else 'slim'
prs = Presentation(src)
lst = prs.slides._sldIdLst
for sld in list(lst):
    prs.part.drop_rel(sld.rId)
    lst.remove(sld)
pres = prs.part._element
ext_lst = pres.find(qn('p:extLst'))
if ext_lst is not None:
    for ext in list(ext_lst):
        if 'sectionLst' in etree.tostring(ext).decode('utf-8'):
            ext_lst.remove(ext)
if mode == 'slim':
    masters = list(prs.slide_masters)
    for layout in list(masters[0].slide_layouts):
        if layout.name not in KEEP:
            masters[0].slide_layouts.remove(layout)
    mlst = pres.find(qn('p:sldMasterIdLst'))
    for mid in list(mlst)[1:]:
        prs.part.drop_rel(mid.get(qn('r:id')))
        mlst.remove(mid)
prs.save(dst)
print(mode, 'layouts kept:', sum(len(m.slide_layouts) for m in prs.slide_masters))
