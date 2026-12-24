# -*- coding: utf-8 -*-
"""The look of the training deck: the old deck's stamps and band, in the bank's green, with Morph between slides.

Three kinds of slides share one set of named shapes, so PowerPoint's Morph moves them instead of fading:
  light - pale paper, a green band on the left with a stamp on it (the working slides);
  dark  - the band grows to the whole slide: the green gradient, bars at the bottom, a thin lime frame (conclusions);
  photo - a full-bleed picture under a green veil (block openers and the car map).
Shapes named with '!!' are the ones Morph pairs up: band, frame, pill, title, accent, stamp rings, footer, progress.
"""
import json
import os
import sys

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import decklib as dl          # noqa: E402  text measuring and basic shapes of the earlier decks

dl.FONT = 'Arial'             # the trainer's PC has Arial; Liberation Sans has the same metrics and measures the text here
dl.FONT_FILES = {False: '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
                 True: '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'}
dl._fc.clear()
dl.STYLE['glass'] = False
_typo_line = dl._typo_line
dl._typo_line = lambda t: _typo_line(t.replace(' – ', '\u00a0– '))     # the manual writes « – »: no dash at the start of a line
E = dl.E
SW, SH = 13.333, 7.5
BW = 0.5                      # the band of the light slides

G = dict(deep='06320F', dark='0B4416', mid='15601F', brand='1B7A27', lime='6BE64B', mint='B7F3A1', ink='0D3B18', text='2A4531',
         grey='647868', line='C3D9C0', soft='DDEBDA', pale='EEF5EC', white='FFFFFF', amber='F2A51D', red='E2533A', sand='FFF4DC')
AL = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}
AN = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}
BLOCK_NAMES = ['Старт', 'Знакомство', 'Зачем нам это', 'Самотест', 'Как работает стресс', 'Газ и тормоз', 'Тормоз', 'Бак', 'Руль',
               'Стресс у других', 'Личный план']
MORPH = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
         'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
         '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
         '<p:transition spd="slow" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" p14:dur="%d">'
         '<p159:morph option="byObject"/></p:transition></mc:Choice>'
         '<mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')


def lh(sz, lnsp=1.0):
    """Height of a text line in inches (Arial: about 1.17 of the size)."""
    return sz * 1.17 * lnsp / 72.0


def gfill(sh, stops, ang=90):
    """Gradient fill. stops: [(position %, hex, alpha % or None)], ang in degrees (0 - left to right, 90 - top to bottom)."""
    sp = sh._element.spPr
    for tag in ('a:solidFill', 'a:gradFill', 'a:noFill', 'a:pattFill', 'a:blipFill'):
        for el in sp.findall(qn(tag)):
            sp.remove(el)
    g = etree.Element(qn('a:gradFill'))
    g.set('rotWithShape', '1')
    lst = etree.SubElement(g, qn('a:gsLst'))
    for pos, col, alpha in stops:
        gs = etree.SubElement(lst, qn('a:gs'))
        gs.set('pos', str(int(pos * 1000)))
        c = etree.SubElement(gs, qn('a:srgbClr'))
        c.set('val', col)
        if alpha is not None and alpha < 100:
            etree.SubElement(c, qn('a:alpha')).set('val', str(int(alpha * 1000)))
    lin = etree.SubElement(g, qn('a:lin'))
    lin.set('ang', str(int(ang * 60000)))
    lin.set('scaled', '0')
    sp.find(qn('a:prstGeom')).addnext(g)


def line(sh, color, width=1.0, dash=None, alpha=None):
    dl.set_line(sh, color, width, dash)
    if alpha is not None:
        c = sh._element.spPr.find(qn('a:ln')).find(qn('a:solidFill')).find(qn('a:srgbClr'))
        etree.SubElement(c, qn('a:alpha')).set('val', str(int(alpha * 1000)))


def spacing(tb, pts):
    """Letter spacing of every run of a text box, in points."""
    for r in tb._element.iter(qn('a:rPr')):
        r.set('spc', str(int(pts * 100)))


class Ctx(object):
    """One slide being built: the slide, its tone and the box left for the content."""

    def __init__(self, deck, s, kind, no):
        self.d, self.s, self.kind, self.no = deck, s, kind, no
        self.tone = 'light' if kind == 'light' else 'dark'
        self.x, self.y, self.w, self.bottom = 1.98, 2.6, 10.55, 6.72
        self.focus = None

    # colours of the tone
    @property
    def ink(self):
        return G['ink'] if self.tone == 'light' else G['white']

    @property
    def body(self):
        return G['text'] if self.tone == 'light' else 'E9F5E6'

    @property
    def accent(self):
        return G['brand'] if self.tone == 'light' else G['lime']

    @property
    def ic(self):
        return 'g' if self.tone == 'light' else 'l'


class Deck(object):
    def __init__(self, manual_json, assets):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = E(SW), E(SH)
        self.blank = self.prs.slide_layouts[6]
        self.assets = assets
        with open(manual_json, encoding='utf-8') as f:
            self.blocks = [b for b in json.load(f) if b.get('flow')]
        self.titles, self.warn, self.words = [], [], []
        self.used = set()                                         # icon files the deck really takes
        self.n = 0

    # ---------------------------------------------------------------- files
    def img(self, name):
        for ext in ('.jpg', '.png'):
            p = os.path.join(self.assets, 'img', name + ext)
            if os.path.isfile(p):
                return p
        raise IOError('no picture ' + name)

    def icon(self, name, tone='g'):
        p = os.path.join(self.assets, 'icons', '%s_%s.png' % (name, tone))
        if not os.path.isfile(p):
            raise IOError('no icon %s: add the name to icons.py and render it with render_icons.js' % p)
        self.used.add(os.path.basename(p))
        return p

    def gen(self, name):
        return os.path.join(self.assets, 'gen', name)

    def media(self, name):
        """The video scenes made for the earlier deck."""
        return os.path.join(os.path.dirname(HERE), 'media', name)

    def src(self, name):
        """Pictures of the earlier deck that are reused here."""
        return os.path.join(os.path.dirname(HERE), 'assets', name)

    # ---------------------------------------------------------------- text
    def tx(self, c, x, y, w, h, text, sz, color=None, b=False, al='l', an='t', name=None, lnsp=1.0, i=False, alpha=None, check=True):
        color = color or c.body
        need = len(dl.wrap(dl.typo(text), w, sz, b)) * lh(sz, lnsp)
        if check and need > h + 0.03:
            self.warn.append('slide %d: text %.2f in > box %.2f in: %s' % (c.no, need, h, text[:50].replace('\n', ' / ')))
        self._unbroken(c, text, w, sz, b)
        return dl.textbox(c.s, x, y, w, h, [dict(t=text, sz=sz, b=b, color=color, align=AL[al], lnsp=lnsp, i=i, alpha=alpha)],
                          anchor=AN[an], name=name)

    def _unbroken(self, c, text, w, sz, b, typo=True):
        """Warn when a word (or words glued by a no-break space) is wider than the box: it would be cut in the middle."""
        for unit in (dl.typo(text) if typo else text).replace('\n', ' ').split(' '):
            if unit and dl.text_w(unit, sz, b) > w + 0.02:
                self.warn.append('slide %d: «%s» is wider than its box (%.2f in)' % (c.no, unit.replace(u'\u00a0', '_'), w))

    def rich(self, c, x, y, w, h, paras, an='t', name=None):
        for p in paras:
            self._unbroken(c, p['t'], w, p['sz'], p.get('b', False), p.get('typo', True))
            p.setdefault('color', c.body)
            if isinstance(p.get('align'), str):
                p['align'] = AL[p['align']]
        return dl.textbox(c.s, x, y, w, h, paras, anchor=AN[an], name=name)

    def th(self, text, w, sz, b=False, lnsp=1.0):
        """Height the text takes at this width."""
        return len(dl.wrap(dl.typo(text), w, sz, b)) * lh(sz, lnsp)

    def fit(self, text, w, sizes, b=True, max_lines=3):
        sz, _ = dl.fit(text, w, sizes, bold=b, max_lines=max_lines)
        lines = dl.balance(text, w, sz, b) if '\n' not in text else dl.wrap(dl.typo(text), w, sz, b)
        return sz, lines

    # ---------------------------------------------------------------- chrome
    def _bg(self, s, path):
        _, rid = s.part.get_or_add_image_part(path)
        bg = etree.fromstring(
            '<p:bg xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:bgPr>'
            '<a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="%s"/><a:srcRect/><a:stretch><a:fillRect/></a:stretch></a:blipFill>'
            '<a:effectLst/></p:bgPr></p:bg>' % rid)
        s._element.cSld.insert(0, bg)

    def photo(self, c, name, zoom=None):
        """A full-bleed picture. zoom = (scale, fx, fy, px, py): the picture is scaled and the point (fx, fy) of it
        (shares of its width and height) lands on the slide point (px, py) in inches - Morph turns it into a camera move."""
        path = self.img(name)
        with Image.open(path) as im:
            iw, ih = im.size
        k = max(SW / iw, SH / float(ih))
        w, h = iw * k, ih * k
        x, y = (SW - w) / 2, (SH - h) / 2
        if zoom:
            sc, fx, fy, px, py = zoom
            w, h = w * sc, h * sc
            x = min(0.0, max(SW - w, px - fx * w))
            y = min(0.0, max(SH - h, py - fy * h))
            c.focus = (x + fx * w, y + fy * h)                  # where the point really landed (the picture cannot leave a gap)
        pic = c.s.shapes.add_picture(path, E(x), E(y), E(w), E(h))
        pic.name = '!!photo_' + name
        return pic

    def band(self, c, mode):
        if mode == 'light':
            sh = c.s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(0), E(0), E(BW), E(SH))
            gfill(sh, [(0, G['dark'], None), (100, G['brand'], None)], 90)
        elif mode == 'dark':
            sh = c.s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(0), E(0), E(SW), E(SH))
            gfill(sh, [(0, G['deep'], None), (55, G['dark'], None), (100, '1C6F25', None)], 35)
        else:                                                     # the veil over a photo
            sh = c.s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(0), E(0), E(SW), E(SH))
            gfill(sh, {'veil': [(0, G['deep'], 96), (42, G['deep'], 86), (100, G['deep'], 18)],
                       'veil_full': [(0, G['deep'], 92), (100, G['deep'], 78)],
                       'veil_low': [(0, G['deep'], 90), (38, G['deep'], 62), (100, G['deep'], 0)]}[mode], 0)
        dl.no_line(sh)
        dl.shadow(sh, None)
        sh.name = '!!band'
        return sh

    def frame(self, c):
        sh = c.s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, E(0.26), E(0.26), E(SW - 0.52), E(SH - 0.52))
        sh.adjustments[0] = 0.045
        sh.fill.background()
        line(sh, G['lime'], 1.0, alpha=60)
        dl.shadow(sh, None)
        sh.name = '!!frame'
        return sh

    def stamp(self, c, cx, cy, d, icon, tone=None, pre='', pic_tone=None, morph=True, text=None):
        """Concentric circles with a line icon - the stamp of the old deck. Returns nothing; shapes are named for Morph."""
        tone = tone or c.tone
        ring = G['brand'] if tone == 'light' else G['lime']
        s = c.s
        r1 = s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - d / 2), E(cy - d / 2), E(d), E(d))
        r1.fill.background() if tone != 'light' else dl.set_fill(r1, G['white'], 70)
        line(r1, ring, 1.25, 'dash')
        r2 = s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - d * 0.41), E(cy - d * 0.41), E(d * 0.82), E(d * 0.82))
        r2.fill.background()
        line(r2, ring, 0.75, alpha=55)
        core = s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - d * 0.33), E(cy - d * 0.33), E(d * 0.66), E(d * 0.66))
        if tone == 'light':
            gfill(core, [(0, G['brand'], None), (100, G['dark'], None)], 90)
        else:
            gfill(core, [(0, '8CF06E', None), (100, '55D337', None)], 90)
        dl.no_line(core)
        mk = '!!' if morph else ''
        for sh, nm in ((r1, 'ring1'), (r2, 'ring2'), (core, 'core')):
            dl.shadow(sh, None)
            sh.name = '%s%s%s' % (mk, pre, nm)
        dl.shadow(core, G['deep'], 22, blur=0.12, dist=0.03)
        if text is not None:
            dl.put_text(core.text_frame, [dict(t=text, sz=max(12, int(d * 24)), b=True, color=G['white'] if tone == 'light' else G['deep'],
                                               align=PP_ALIGN.CENTER, typo=False)], anchor=MSO_ANCHOR.MIDDLE)
            return
        i = d * 0.37
        pic = s.shapes.add_picture(self.icon(icon, pic_tone or ('w' if tone == 'light' else 'g')), E(cx - i / 2), E(cy - i / 2), E(i), E(i))
        pic.name = '%s%sico_%s' % (mk, pre, icon)

    def pill(self, c, x, y, text, name='!!pill', fill=None, color=None, sz=10.5):
        t = text.upper()
        w = dl.text_w(t, sz, True) + len(t) * 1.2 / 72.0 + 0.44
        sh = dl.rrect(c.s, x, y, w, 0.34, fill or G['lime'], radius=0.5, name=name)
        dl.put_text(sh.text_frame, [dict(t=t, sz=sz, b=True, color=color or G['deep'], align=PP_ALIGN.CENTER, typo=False)],
                    anchor=MSO_ANCHOR.MIDDLE)
        spacing(sh, 1.2)
        return w

    def footer(self, c, block):
        light = c.tone == 'light'
        col = G['grey'] if light else '9CC79A'                    # a solid muted tone: translucent text with letter-spacing gets clipped in some viewers
        x0 = 1.98 if c.kind == 'light' else 0.72
        tb = dl.textbox(c.s, x0, 7.04, 5.0, 0.24, [dict(t='Стресс-менеджмент · Учебный центр', sz=9.5, color=col, typo=False)], anchor=MSO_ANCHOR.MIDDLE, name='!!foot')
        spacing(tb, 0.4)
        step, d = 0.19, 0.075
        xr = SW - (0.62 if light else 0.78)
        xs = [xr - 0.55 - step * (10 - i) for i in range(11)]
        for i, x in enumerate(xs):
            dot = dl.oval(c.s, x - d / 2, 7.16 - d / 2, d, G['line'] if light else G['white'], name='!!dot%d' % i)
            if not light:
                dl.set_fill(dot, G['white'], 38)
        cur = dl.rrect(c.s, xs[block - 1] - 0.12, 7.16 - 0.055, 0.24, 0.11, G['brand'] if light else G['lime'], radius=0.5, name='!!prog')
        dl.shadow(cur, None)
        num = c.s.shapes.add_textbox(E(xr - 0.42), E(7.04), E(0.42), E(0.24))
        tf = num.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT
        fld = etree.SubElement(p._p, qn('a:fld'))
        fld.set('id', '{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}')
        fld.set('type', 'slidenum')
        rpr = etree.SubElement(fld, qn('a:rPr'))
        rpr.set('lang', 'ru-RU')
        rpr.set('sz', '950')
        sf = etree.SubElement(rpr, qn('a:solidFill'))
        cc = etree.SubElement(sf, qn('a:srgbClr'))
        cc.set('val', col)
        etree.SubElement(rpr, qn('a:latin')).set('typeface', 'Arial')
        etree.SubElement(fld, qn('a:t')).text = '‹#›'
        num.name = '!!num'

    def watermark(self, c, icon, x=None, y=None, d=5.4):
        """A large, barely visible one-colour picture behind the content."""
        x = SW - d * 0.80 if x is None else x
        y = SH - d * 0.86 if y is None else y
        tone = 'wm_g' if c.tone == 'light' else 'wm_w'
        if not os.path.isfile(os.path.join(self.assets, 'icons', '%s_%s.png' % (icon, tone))):
            self.warn.append('no watermark icon %s (%s): add it to icons.py' % (icon, tone))
            return None
        pic = c.s.shapes.add_picture(self.icon(icon, tone), E(x), E(y), E(d), E(d))
        pic.name = 'wm_' + icon
        return pic

    def badge(self, c, num, unit, cx=None, cy=None, d=1.42):
        """«2 минуты» in a dashed circle - how long the exercise takes (not a running timer)."""
        cx = SW - 1.28 if cx is None else cx
        cy = 1.3 if cy is None else cy
        light = c.tone == 'light'
        r1 = c.s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - d / 2), E(cy - d / 2), E(d), E(d))
        r1.fill.background()
        line(r1, G['brand'] if light else G['lime'], 1.25, 'dash')
        core = c.s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - d * 0.41), E(cy - d * 0.41), E(d * 0.82), E(d * 0.82))
        if light:
            dl.set_fill(core, G['white'])
            line(core, G['line'], 0.75)
            dl.shadow(core, G['dark'], 14, blur=0.16, dist=0.04)
        else:
            dl.set_fill(core, G['white'], 10)
            line(core, G['lime'], 0.75, alpha=55)
            dl.shadow(core, None)
        dl.shadow(r1, None)
        r1.name, core.name = '!!tb_ring', '!!tb_core'
        nsz = 30 if len(num) <= 2 else 22
        self.rich(c, cx - d / 2, cy - d * 0.36, d, d * 0.72,
                  [dict(t=num, sz=nsz, b=True, color=G['brand'] if light else G['lime'], align='c', lnsp=0.9, typo=False),
                   dict(t=unit, sz=10.5, b=True, color=G['grey'] if light else 'DFF3D9', align='c', typo=False)], an='m', name='!!tb_txt')

    # ---------------------------------------------------------------- slide
    def slide(self, kind, block, sec, title, icon='target', wm=None, photo=None, zoom=None, veil='veil', badge=None, sizes=None,
              tw=None, max_lines=3, notes='', morph=1200, big=False, ty=None, sub=None, rings=False, bars=True, listed=True, mark=None):
        """Start a slide and draw everything that repeats. Returns the context with the box left for the content.

        kind: light | dark | photo;  block: 1-11 (the progress marker);  sec: the text of the pill;
        big: a statement slide - the title is the content;  sub: a line under the title;  mark: a note for the list of titles."""
        s = self.prs.slides.add_slide(self.blank)
        self.n += 1
        c = Ctx(self, s, kind, self.n)
        self._bg(s, self.gen('bg_light.jpg'))
        if kind == 'photo':
            self.photo(c, photo, zoom)
        self.band(c, 'light' if kind == 'light' else ('dark' if kind == 'dark' else veil))
        if kind == 'dark':
            if bars:
                b = s.shapes.add_picture(self.gen('bars_dark.png'), E(0), E(SH - SW * 300 / 1920.0), E(SW), E(SW * 300 / 1920.0))
                b.name = '!!bars'
            if rings:
                r = s.shapes.add_picture(self.gen('rings_dark.png'), E(SW - 4.7), E(-1.6), E(6.6), E(6.6))
                r.name = '!!rings'
        if wm is None and kind == 'dark' and big and os.path.isfile(os.path.join(self.assets, 'icons', icon + '_wm_w.png')):
            self.watermark(c, icon, SW - 4.35, SH - 4.45, 4.7)    # a statement slide: the stamp's picture, large and barely visible
        elif wm:
            self.watermark(c, wm)
        if kind != 'light':
            self.frame(c)
        if kind == 'light':
            sx, sy, sd, px, py = 1.02, 1.22, 1.3, 1.98, 0.56
            tx, tyy, tww = 1.98, 1.04, (tw or (8.75 if badge else 10.55))
            sizes = sizes or [32, 30, 28, 26, 24]
        elif big:
            sx, sy, sd, px, py = 1.52, 1.5, 1.3, 2.42, 1.33
            tx, tyy, tww = 0.98, 2.55, (tw or 11.3)
            sizes = sizes or [46, 42, 38, 34, 30]
        else:
            sx, sy, sd, px, py = 1.38, 1.3, 1.15, 2.2, 1.13
            tx, tyy, tww = 0.86, 2.08, (tw or (10.2 if badge else 11.6))
            sizes = sizes or [34, 32, 30, 28, 26]
        if ty is not None:
            tyy = ty
        self.stamp(c, sx, sy, sd, icon)
        self.pill(c, px, py, sec)
        sz, lines = self.fit(title, tww, sizes, True, max_lines)
        if len(lines) > max_lines:
            self.warn.append('slide %d: the title takes %d lines' % (self.n, len(lines)))
        th = len(lines) * lh(sz, 1.04)
        dl.textbox(s, tx, tyy, tww, th + 0.05, [dict(t='\n'.join(lines), sz=sz, b=True, color=c.ink, lnsp=1.04, typo=False)], name='!!title')
        ay = tyy + th + 0.16
        acc = dl.rrect(s, tx, ay, 1.15, 0.065, G['lime'] if kind != 'light' else G['brand'], radius=0.5, name='!!accent')
        dl.shadow(acc, None)
        c.x, c.w = tx, tww if not badge else 10.55 if kind == 'light' else 11.6
        c.y = ay + 0.38
        if sub:
            ssz = 22 if big else 18
            hh = self.th(sub, tww, ssz, False, 1.1)
            self.tx(c, tx, c.y - 0.06, tww, hh + 0.05, sub, ssz, 'DDF2D8' if kind != 'light' else G['text'], lnsp=1.1, name='!!sub')
            c.y += hh + 0.3
        if badge:
            self.badge(c, badge[0], badge[1], cy=1.3 if kind == 'light' else 1.42)
        self.footer(c, block)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        anchor = s._element.find(qn('p:clrMapOvr'))
        if anchor is None:
            anchor = s._element.find(qn('p:cSld'))
        anchor.addnext(etree.fromstring(MORPH % morph))
        if listed:
            self.titles.append((self.n, block, title.replace('\n', ' '), mark or ''))
        return c

    # ---------------------------------------------------------------- notes from the manual
    def man(self, b, step=None, a=None, z=None, lead=None, concl=False):
        """Speaker notes: the text of a step of the manual (or of its flow items a..z), word for word."""
        blk = self.blocks[b - 1]
        flow = blk['flow']
        out = []
        if step:
            idx = [i for i, f in enumerate(flow) if f[0] == 'step']
            st = idx[step - 1]
            en = idx[step] if step < len(idx) else len(flow)
            head = 'МАНУАЛ · блок №%d «%s» · шаг %d «%s» · %d мин' % (b, blk['theme'], step, flow[st][1], flow[st][2])
            lo, hi = (st + 1, en - 1) if a is None else (a, z)
        else:
            head = 'МАНУАЛ · блок №%d «%s»' % (b, blk['theme'])
            lo, hi = (a, z) if a is not None else (0, -1)
        out.append(head)
        if lead:
            out.append(lead)
        for f in flow[lo:hi + 1]:
            kind, val = f[0], f[1]
            if kind == 'step':
                out.append('— шаг «%s», %d мин —' % (val, f[2]))
            elif kind == 'say':
                out.append(val)
            elif kind == 'do':
                out.append('▸ ' + val)
            elif kind == 'ask':
                out.extend('? ' + q for q in val)
            else:
                out.extend('• ' + q for q in (val if isinstance(val, list) else [val]))
        if concl:
            cc = blk['conclusion']
            out.append('ВЫВОД БЛОКА: ' + (' '.join(cc) if isinstance(cc, list) else cc))
            out.append('СВЯЗКА: ' + blk['link'])
        return '\n\n'.join(out).replace('**', '').replace('{{', '').replace('}}', '')

    # ---------------------------------------------------------------- content pieces
    def chip(self, c, x, y, d, icon, fill=None, tone=None):
        """A small round icon holder."""
        light = c.tone == 'light'
        o = dl.oval(c.s, x, y, d, fill or (G['soft'] if light else G['white']))
        if not light and not fill:
            dl.set_fill(o, G['white'], 12)
        k = d * 0.56
        c.s.shapes.add_picture(self.icon(icon, tone or c.ic), E(x + (d - k) / 2), E(y + (d - k) / 2), E(k), E(k))
        return o

    def panel(self, c, x, y, w, h, fill=None, alpha=None, r=0.2, name=None, stroke=None):
        """A card: white with a soft shadow on light, translucent with a thin line on dark."""
        if c.tone == 'light':
            sh = dl.card(c.s, x, y, w, h, fill or G['white'], r_in=r, name=name, alpha=alpha)
            dl.shadow(sh, G['dark'], 13, blur=0.2, dist=0.05)
            if stroke:
                line(sh, stroke, 1.0)
        else:
            sh = dl.card(c.s, x, y, w, h, fill or G['white'], r_in=r, name=name, alpha=alpha if alpha is not None else (9 if not fill else None))
            line(sh, stroke or G['lime'], 0.75, alpha=45)
            dl.shadow(sh, None)
        return sh

    def rows(self, c, items, x=None, y=None, w=None, sz=20, gap=0.2, d=0.62, bold_first=True):
        """Icon + text rows. items: (icon, text) or (icon, head, text). Returns the bottom y."""
        x = c.x if x is None else x
        y = c.y if y is None else y
        w = c.w if w is None else w
        for it in items:
            icon, head, text = (it[0], None, it[1]) if len(it) == 2 else it
            tw = w - d - 0.28
            paras = []
            hh = 0.0
            if head:
                paras.append(dict(t=head, sz=sz, b=True, color=c.ink, lnsp=1.05))
                hh += self.th(head, tw, sz, True, 1.05)
            if text:
                paras.append(dict(t=text, sz=sz if not head else sz - 3, color=c.body, lnsp=1.08, bef=2 if head else None))
                hh += self.th(text, tw, sz if not head else sz - 3, False, 1.08) + (0.03 if head else 0)
            rh = max(d, hh)
            self.chip(c, x, y + (rh - d) / 2, d, icon)
            self.rich(c, x + d + 0.28, y, tw, rh, paras, an='m')
            y += rh + gap
        if y - gap > c.bottom + 0.03:
            self.warn.append('slide %d: rows end at %.2f' % (c.no, y - gap))
        return y - gap

    def cards(self, c, items, x=None, y=None, w=None, h=None, gap=0.24, hsz=20, tsz=15.5, icon_d=0.74, accent=None, num=False):
        """Cards in a row. items: dicts icon, h, t; accent - index of the highlighted card. Returns the bottom y."""
        x = c.x if x is None else x
        y = c.y if y is None else y
        w = c.w if w is None else w
        n = len(items)
        cw = (w - gap * (n - 1)) / n
        pad = 0.26
        need = 0.0
        for it in items:
            hh = pad + icon_d + 0.2 + self.th(it['h'], cw - 2 * pad, hsz, True, 1.05)
            if it.get('t'):
                hh += 0.1 + self.th(it['t'], cw - 2 * pad, tsz, False, 1.1)
            need = max(need, hh + pad)
        if h is None:
            h = need
        elif need > h + 0.03:
            self.warn.append('slide %d: a card needs %.2f in, has %.2f' % (c.no, need, h))
        if y + h > c.bottom + 0.06:
            self.warn.append('slide %d: cards end at %.2f in' % (c.no, y + h))
        for i, it in enumerate(items):
            cx = x + i * (cw + gap)
            hot = accent == i
            if hot:
                sh = dl.card(c.s, cx, y, cw, h, G['dark'], r_in=0.2)
                gfill(sh, [(0, G['brand'], None), (100, G['dark'], None)], 90)
                dl.shadow(sh, G['dark'], 22, blur=0.22, dist=0.06)
            else:
                self.panel(c, cx, y, cw, h)
            ink = G['white'] if hot else c.ink
            body = 'E3F4DF' if hot else c.body
            if num:
                o = dl.oval(c.s, cx + pad, y + pad, icon_d, G['lime'] if (hot or c.tone != 'light') else G['brand'])
                dl.put_text(o.text_frame, [dict(t=str(i + 1), sz=22, b=True, color=G['deep'] if (hot or c.tone != 'light') else G['white'],
                                                align=PP_ALIGN.CENTER, typo=False)], anchor=MSO_ANCHOR.MIDDLE)
                if it.get('icon'):
                    k = 0.46
                    c.s.shapes.add_picture(self.icon(it['icon'], 'l' if (hot or c.tone != 'light') else 'g'),
                                           E(cx + cw - pad - k), E(y + pad + (icon_d - k) / 2), E(k), E(k))
            else:
                if hot:
                    o = dl.oval(c.s, cx + pad, y + pad, icon_d, G['lime'])
                    k = icon_d * 0.56
                    c.s.shapes.add_picture(self.icon(it['icon'], 'g'), E(cx + pad + (icon_d - k) / 2), E(y + pad + (icon_d - k) / 2), E(k), E(k))
                else:
                    self.chip(c, cx + pad, y + pad, icon_d, it['icon'])
            ty = y + pad + icon_d + 0.2
            paras = [dict(t=it['h'], sz=hsz, b=True, color=ink, lnsp=1.05)]
            if it.get('t'):
                paras.append(dict(t=it['t'], sz=tsz, color=body, lnsp=1.1, bef=7))
            self.rich(c, cx + pad, ty, cw - 2 * pad, h - (ty - y) - pad + 0.1, paras)
        return y + h

    def pic(self, c, name, x, y, w, h, focus=(0.5, 0.5), r=0.24, pname=None, ring=True):
        """A rounded picture with a soft shadow and a dashed corner ring behind it."""
        if ring:
            rr = c.s.shapes.add_shape(MSO_SHAPE.OVAL, E(x + w - 0.95), E(y - 0.55), E(1.5), E(1.5))
            rr.fill.background()
            line(rr, c.accent, 1.0, 'dash', alpha=70)
            dl.shadow(rr, None)
        p = dl.picture_fill(c.s, self.img(name), x, y, w, h, r_in=r, name=pname or ('!!pic_' + name), focus=focus)
        dl.shadow(p, G['deep'], 22, blur=0.25, dist=0.07)
        return p

    def scale(self, c, x, y, w, left, right, warm=True, name='!!scale'):
        """0-10 in circles with the two ends signed."""
        n, gap = 11, 0.14
        d = (w - gap * (n - 1)) / n
        cold, hot = (0x6B, 0xE6, 0x4B), (0xF2, 0xA5, 0x1D)
        for i in range(n):
            t = i / 10.0 if warm else 1 - i / 10.0
            col = '%02X%02X%02X' % tuple(int(round(cold[k] + (hot[k] - cold[k]) * t)) for k in range(3))
            o = dl.oval(c.s, x + i * (d + gap), y, d, col, name='%s%d' % (name, i))
            dl.put_text(o.text_frame, [dict(t=str(i), sz=int(d * 30), b=True, color=G['deep'], align=PP_ALIGN.CENTER, typo=False)],
                        anchor=MSO_ANCHOR.MIDDLE)
        self.tx(c, x, y + d + 0.14, w / 2 - 0.1, 0.34, left, 15, c.body)
        self.tx(c, x + w / 2 + 0.1, y + d + 0.14, w / 2 - 0.1, 0.34, right, 15, c.body, al='r')
        return y + d + 0.5

    def video(self, c, path, poster, x, y, w, h, round_=False, name=None):
        mv = c.s.shapes.add_movie(path, E(x), E(y), E(w), E(h), poster_frame_image=poster, mime_type='video/mp4')
        geom = mv._element.spPr.find(qn('a:prstGeom'))
        if geom is not None:
            geom.set('prst', 'ellipse' if round_ else 'roundRect')
            if not round_:
                av = geom.find(qn('a:avLst'))
                if av is None:
                    av = etree.SubElement(geom, qn('a:avLst'))
                gd = etree.SubElement(av, qn('a:gd'))
                gd.set('name', 'adj')
                gd.set('fmla', 'val %d' % int(round(0.22 / min(w, h) * 100000)))
        if name:
            mv.name = name
        return mv

    def timer(self, c, name, cx, cy, d=3.3):
        """A running countdown (press to start): a round video on a panel of the video's own background colour,
        so the slide looks the same whether or not the viewer clips the video to a circle."""
        k = d * 1.16
        sh = dl.card(c.s, cx - k / 2, cy - k / 2, k, k, '0B4416', r_in=0.36, name='!!tm_panel')
        line(sh, G['lime'], 0.9, alpha=55)
        dl.shadow(sh, G['deep'], 30, blur=0.3, dist=0.08)
        self.video(c, self.gen(name + '.mp4'), self.gen(name + '_poster.png'), cx - d / 2, cy - d / 2, d, d, round_=True, name='timer')
        self.tx(c, cx - k / 2, cy + k / 2 + 0.12, k, 0.3, 'нажмите на таймер, чтобы запустить', 11.5, 'CFE9C9', al='c')

    def quote(self, c, x, y, w, h, text, who=None, sz=24, fill=None, icon='message-2'):
        """A speech bubble: what someone says (or, with another icon, a note in a frame)."""
        sh = self.panel(c, x, y, w, h, fill=fill)
        if y + h > c.bottom + 0.06:
            self.warn.append('slide %d: a quote ends at %.2f in' % (c.no, y + h))
        mark = c.s.shapes.add_picture(self.icon(icon, 'l' if c.tone != 'light' else 'g'), E(x + 0.3), E(y + 0.26), E(0.5), E(0.5))
        mark.name = 'qm'
        paras = [dict(t=text, sz=sz, b=True, color=c.ink, lnsp=1.12)]
        if who:
            paras.append(dict(t=who, sz=14, color=c.body, bef=8))
        self.rich(c, x + 1.0, y + 0.22, w - 1.3, h - 0.44, paras, an='m')
        return sh

    def formula(self, c, x, y, w, a_text, b_text, a_head='ЕСЛИ', b_head='ТО', h=1.5, sz=20):
        """«Если …, то …» as two joined cards with an arrow."""
        gap = 0.7
        cw = (w - gap) / 2
        for i, (hd, t) in enumerate(((a_head, a_text), (b_head, b_text))):
            cx = x + i * (cw + gap)
            if i == 0:
                self.panel(c, cx, y, cw, h)
            else:
                sh = dl.card(c.s, cx, y, cw, h, G['dark'], r_in=0.2)
                gfill(sh, [(0, G['brand'], None), (100, G['dark'], None)], 90)
                dl.shadow(sh, G['dark'], 22, blur=0.22, dist=0.06)
            self.pill(c, cx + 0.28, y + 0.24, hd, name='f%d' % i, fill=G['lime'] if i else (G['brand'] if c.tone == 'light' else G['lime']),
                      color=G['deep'] if (i or c.tone != 'light') else G['white'])
            self.tx(c, cx + 0.28, y + 0.7, cw - 0.56, h - 0.86, t, sz, G['white'] if i else c.ink, b=True, an='m', lnsp=1.08)
        ar = dl.arrow_right(c.s, x + cw + 0.12, y + h / 2 - 0.2, gap - 0.24, 0.4, G['lime'] if c.tone != 'light' else G['brand'])
        return y + h

    def route(self, c, items, x=None, y=None, w=None, d=0.92, sz=14, numbered=False, head_sz=None, pre='rt'):
        """Stops on a dashed line: stamps with a caption under each. items: (icon, caption) or (icon, head, caption)."""
        x = c.x if x is None else x
        y = c.y if y is None else y
        w = c.w if w is None else w
        n = len(items)
        cw = w / float(n)
        ln = c.s.shapes.add_connector(1, E(x + cw / 2), E(y + d / 2), E(x + w - cw / 2), E(y + d / 2))
        line(ln, c.accent, 1.25, 'dash', alpha=75)
        bottom = y
        for i, it in enumerate(items):
            icon, head, cap = (it[0], None, it[1]) if len(it) == 2 else it
            cx = x + cw * (i + 0.5)
            self.stamp(c, cx, y + d / 2, d, icon, pre='%s%d_' % (pre, i), morph=False, text=str(i + 1) if numbered else None)
            paras, hh = [], 0.0
            if head:
                hs = head_sz or sz + 2
                paras.append(dict(t=head, sz=hs, b=True, color=c.ink, align='c', lnsp=1.05, typo=False))
                hh += len(dl.wrap(head, cw - 0.16, hs, True)) * lh(hs, 1.05)
            if cap:
                paras.append(dict(t=cap, sz=sz, color=c.body, align='c', lnsp=1.08, bef=3 if head else None, typo=False))
                hh += len(dl.wrap(cap, cw - 0.16, sz, False)) * lh(sz, 1.08) + (0.05 if head else 0)
            self.rich(c, cx - cw / 2 + 0.08, y + d + 0.16, cw - 0.16, hh + 0.06, paras)
            bottom = max(bottom, y + d + 0.16 + hh)
        if bottom > c.bottom + 0.05:
            self.warn.append('slide %d: the route ends at %.2f' % (c.no, bottom))
        return bottom

    CAR = [('gas', 'Газ', 'bolt'), ('brake', 'Тормоз', 'player-pause'), ('tank', 'Бак', 'gas-station'),
           ('wheel', 'Руль', 'steering-wheel'), ('panel', 'Панель', 'gauge'), ('hazard', 'Аварийка', 'alert-triangle')]

    def minimap(self, c, active=None, x=0.98, y=5.55, w=6.6, d=0.56, caps=None, sz=11.5):
        """The car map as a row of stops; the active one is bigger and lime. Shapes are named, so Morph grows the next stop."""
        n = len(self.CAR)
        cw = w / float(n)
        ln = c.s.shapes.add_connector(1, E(x + cw / 2), E(y), E(x + w - cw / 2), E(y))
        line(ln, G['lime'], 1.0, 'dash', alpha=70)
        ln.name = '!!mm_line'
        for i, (key, label, icon) in enumerate(self.CAR):
            cx = x + cw * (i + 0.5)
            on = key == active or active == 'all'
            dd = d * 1.5 if key == active else d
            ring = c.s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - dd / 2), E(y - dd / 2), E(dd), E(dd))
            if on:
                gfill(ring, [(0, '8CF06E', None), (100, '55D337', None)], 90)
                dl.no_line(ring)
            else:
                dl.set_fill(ring, G['deep'], 78)
                line(ring, G['lime'], 0.9, alpha=70)
            dl.shadow(ring, None)
            ring.name = '!!mm_%s' % key
            k = dd * 0.56
            pic = c.s.shapes.add_picture(self.icon(icon, 'g' if on else 'l'), E(cx - k / 2), E(y - k / 2), E(k), E(k))
            pic.name = '!!mm_%s_i%s' % (key, 'on' if on else 'off')
            paras = [dict(t=label, sz=sz + (1.5 if key == active else 0), b=on, color=G['lime'] if key == active else G['white'], align='c',
                          typo=False)]
            if caps and caps.get(key):
                paras.append(dict(t=caps[key], sz=sz - 0.5, color='CFE9C9', align='c', bef=2))
            self.rich(c, cx - cw / 2 + 0.03, y + d * 0.75 + 0.1, cw - 0.06, 0.8 if caps else 0.3, paras, name='!!mm_%s_t' % key)

    # ---------------------------------------------------------------- finish
    def save(self, path):
        self.prs.core_properties.title = 'Стресс-менеджмент'
        self.prs.core_properties.author = 'Учебный центр'
        self.prs.save(path)
