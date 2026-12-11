# -*- coding: utf-8 -*-
"""Clean template leftovers from a built deck: document properties and thumbnail.

usage: finalize_pptx.py <in.pptx> <out.pptx> <title> <slides> [thumbnail.jpg]
"""
import sys, zipfile, datetime
from xml.sax.saxutils import escape
src, dst, title, n_slides = sys.argv[1:5]
thumb = sys.argv[5] if len(sys.argv) > 5 else None
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>%s</dc:title><dc:creator>Учебный центр</dc:creator><cp:lastModifiedBy></cp:lastModifiedBy>'
        '<cp:revision>1</cp:revision>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created>'
        '<dcterms:modified xsi:type="dcterms:W3CDTF">%s</dcterms:modified></cp:coreProperties>') % (escape(title), now, now)
app = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
       '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
       'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
       '<TotalTime>0</TotalTime><Application>Microsoft Office PowerPoint</Application>'
       '<PresentationFormat>Widescreen</PresentationFormat><Slides>%d</Slides><ScaleCrop>false</ScaleCrop>'
       '<LinksUpToDate>false</LinksUpToDate><SharedDoc>false</SharedDoc><HyperlinksChanged>false</HyperlinksChanged>'
       '<AppVersion>16.0000</AppVersion></Properties>') % int(n_slides)
zin = zipfile.ZipFile(src)
zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for item in zin.infolist():
    data = zin.read(item.filename)
    if item.filename == 'docProps/core.xml':
        data = core.encode('utf-8')
    elif item.filename == 'docProps/app.xml':
        data = app.encode('utf-8')
    elif item.filename == 'docProps/thumbnail.jpeg' and thumb:
        data = open(thumb, 'rb').read()
    zout.writestr(item, data)
zout.close()
print('finalized', dst)
