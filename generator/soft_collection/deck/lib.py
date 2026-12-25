# -*- coding: utf-8 -*-
"""Layouts of the «Soft Collection» deck: a dark slide, a title column on the left, tall glass cards on the right,
one card lit with green silk. All text is live text in Tahoma; only the silk, the numerals and the background
are pictures. Sizes are in inches, the slide is 13.333 x 7.5."""
import os
import re
import subprocess
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.lang import MSO_LANGUAGE_ID
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from PIL import Image, ImageFont

import art

HERE = os.path.dirname(os.path.abspath(__file__))
SW, SH = 13.333, 7.5
PXIN = 200                     # px per inch of the silk pictures
NUMPX = 300                    # px per inch of the numerals
FONT = 'Tahoma'
WHITE, LIME, MUTED, SOFT, GREY = 'FFFFFF', '4CEA4C', 'B9CABF', 'E8F2EB', '6F8679'
LX = 0.62                      # left margin
CX0, CX1 = 5.05, 12.85         # the cards' area
CY0, CY1 = 0.48, 7.02
GAP = 0.14
RAD = 0.2                      # corner radius of a card
LH = 0.95                      # line spacing of the texts
LHF = 1.207 * LH               # ...and the height of a line as a share of the font size
A_NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
P_NS = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
R_NS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def E(v):
    return Emu(int(round(v * 914400)))


# ---------------------------------------------------------------- text: typography and measuring
_BIND = re.compile(r'(?<![\w«„])((?:[«„(]?)(?:в|во|с|со|к|ко|и|а|у|о|об|на|не|ни|по|до|за|из|от|но|для|без|при|под|над|про)) (?=\S)', re.I)


def ty(s):
    """Russian typography: a short word stays with the next one, a dash with the previous one, a number with its unit."""
    s = s.replace(' – ', '\u00a0– ').replace(' · ', '\u00a0· ').replace(' → ', '\u00a0→ ')
    s = _BIND.sub(lambda m: m.group(1) + '\u00a0', s)
    s = _BIND.sub(lambda m: m.group(1) + '\u00a0', s)
    s = re.sub(r' (же|ли|бы)(?=[\s,.?!:;»]|$)', '\u00a0\\1', s)
    s = re.sub(r'(?<=\d) (?=\d{3}\b)', '\u00a0', s)
    s = re.sub(r'(\d) (?=(?:минут|мин|секунд|дн|день|сум|числ|час)\w*)', '\\1\u00a0', s)
    s = re.sub(r'(№|ст\.|пп\.|п\.) (?=\d)', '\\1\u00a0', s)
    s = re.sub(r'(?<=[а-яё]{4}) (?=\d{1,2}(?:\b|$))(?!\d+[:.]\d)', '\u00a0', s)       # «приложение 3», «ступень 2»
    return s


def soft(s, pt, w, bold=False):
    """ty() for a box of width w: a group of bound words that is wider than the box gets its spaces back."""
    out = []
    for line in ty(s).split('\v'):
        words = []
        for chunk in line.split(' '):
            while text_w(plain(chunk), pt, bold) > w:
                m = re.search('\u00a0(?![–·→])', chunk)          # a dash never starts a line
                if not m:
                    break
                words.append(chunk[:m.start()])
                chunk = chunk[m.end():]
            words.append(chunk)
        out.append(' '.join(words))
    return '\v'.join(out)


def _font_file(bold):
    try:
        out = subprocess.run(['fc-match', '-f', '%{file}', FONT + (':bold' if bold else '')],
                             capture_output=True, text=True).stdout.strip()
        if out and os.path.exists(out):
            return out
    except Exception:
        pass
    return '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else '')


_mf = {}


def text_w(s, pt, bold=False, spc=0):
    """Width of a line in inches."""
    key = (bold, round(pt * 2))
    if key not in _mf:
        _mf[key] = ImageFont.truetype(_font_file(bold), int(round(pt * 20)))
    return _mf[key].getlength(s) / 20 / 72 + len(s) * spc / 72


def plain(s):
    return s.replace('**', '')


def wrap(s, pt, w, bold=False):
    """Greedy word wrap the way PowerPoint does it; returns the lines."""
    lines = []
    for para in soft(plain(s), pt, w, bold).replace('\v', '\n').split('\n'):
        cur = ''
        for word in para.split(' '):
            t = (cur + ' ' + word) if cur else word
            if not cur or text_w(t, pt, bold) <= w:
                cur = t
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def fit(s, w, sizes, bold=False, max_h=None, max_lines=None):
    """The largest size from `sizes` with which the text fits; returns (size, number of lines)."""
    for pt in sizes:
        n = len(wrap(s, pt, w, bold))
        if (max_lines is None or n <= max_lines) and (max_h is None or n * pt * LHF / 72 <= max_h):
            return pt, n
    return sizes[-1], len(wrap(s, sizes[-1], w, bold))


def balance(s, pt, w, bold=True):
    """The same number of lines as the greedy wrap gives, but of even length: no lonely word in the last line.
    Returns the text with \\v at the line breaks."""
    s = soft(plain(s), pt, w, bold)
    if '\v' in s:
        return s                                          # the breaks are set by hand
    n = len(wrap(s, pt, w, bold))
    words = s.split(' ')
    if n < 2 or len(words) < n:
        return s
    lim = w * 0.985
    sp = text_w(' ', pt, bold)
    ww = [text_w(x, pt, bold) for x in words]
    pre = [0.0]
    for x in ww:
        pre.append(pre[-1] + x)
    W, INF = len(words), 1e18
    best = [[INF] * (n + 1) for _ in range(W + 1)]
    cut = [[0] * (n + 1) for _ in range(W + 1)]
    best[0][0] = 0.0
    for k in range(1, n + 1):
        for j in range(k, W + 1):
            for i in range(k - 1, j):
                if best[i][k - 1] >= INF:
                    continue
                lw = pre[j] - pre[i] + sp * (j - i - 1)
                if lw > lim:
                    continue
                c = best[i][k - 1] + (lim - lw) ** 2
                if j < W and words[j - 1][-1] not in ',.:;!?–…':
                    c += 0.5 + (2.5 if len(words[j - 1]) <= 3 else 0)   # not after a short word, better after a comma
                if c < best[j][k]:
                    best[j][k], cut[j][k] = c, i
    if best[W][n] >= INF:
        return s
    lines, j = [], W
    for k in range(n, 0, -1):
        i = cut[j][k]
        lines.append(' '.join(words[i:j]))
        j = i
    return '\v'.join(reversed(lines))


def height(paras, w):
    """Height in inches of a list of paragraphs dict(t, size, bold, after)."""
    h = 0.0
    for p in paras:
        h += len(wrap(p['t'], p['size'], w, p.get('bold', False))) * p['size'] * LHF / 72 + p.get('after', 0) / 72
    return h


# ---------------------------------------------------------------- the deck
class Deck:
    def __init__(self, cache_dir):
        self.cache = art.Cache(cache_dir)
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = E(SW), E(SH)
        self._layout()
        self.n = 0
        self.outline = []            # [number, kicker, title, texts on the slide]
        self.warnings = []
        self._seed = 0
        self._words = None

    # ---- the only layout: the dark background lives in it, not on the slides
    def _layout(self):
        prs = self.prs
        keep = prs.slide_layouts[6]
        for lay in list(prs.slide_layouts):
            if lay is not keep:
                prs.slide_layouts.remove(lay)
        for sp in list(keep.shapes):
            sp._element.getparent().remove(sp._element)
        keep._element.cSld.set('name', 'Soft Collection')
        solid = '<p:bg %s %s><p:bgPr><a:solidFill><a:srgbClr val="050E0A"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>' % (P_NS, A_NS)
        mc = prs.slide_master._element.cSld
        for old in mc.findall(qn('p:bg')):
            mc.remove(old)
        mc.insert(0, parse_xml(solid))
        _, rid = keep.part.get_or_add_image_part(self.cache.background())
        bg = ('<p:bg %s %s %s><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="%s"/><a:srcRect/>'
              '<a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>') % (P_NS, A_NS, R_NS, rid)
        keep._element.cSld.insert(0, parse_xml(bg))
        self.layout = keep
        self.logo = os.path.join(HERE, 'assets', 'logo.png')
        self.logo_ratio = Image.open(self.logo).size[0] / Image.open(self.logo).size[1]

    # ---- primitives
    def slide(self, kicker, title, notes='', morph=False, page=True):
        s = self.prs.slides.add_slide(self.layout)
        self.n += 1
        self._words = []
        self.outline.append([self.n, kicker, title, self._words])
        if page:
            pic = s.shapes.add_picture(self.logo, E(LX), E(6.82), E(0.25 * self.logo_ratio), E(0.25))
            pic.name = 'logo'
            self.text(s.shapes, 1.6, 6.875, 0.6, 0.18, [dict(t='%02d' % self.n, size=9, color=GREY)], count=False, name='page')
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        if morph:
            tr = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
                  '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
                  '<p:transition %s spd="slow"><p159:morph option="byObject"/></p:transition></mc:Choice>'
                  '<mc:Fallback><p:transition %s spd="med"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>') % (P_NS, P_NS)
        else:
            tr = '<p:transition %s spd="med"><p:fade/></p:transition>' % P_NS
        s._element.append(parse_xml(tr))
        return s

    def seed(self):
        self._seed += 1
        return art.SEEDS[(self._seed * 5) % len(art.SEEDS)]

    def warn(self, msg):
        self.warnings.append('slide %d: %s' % (self.n, msg))

    def text(self, shapes, x, y, w, h, paras, anchor='t', name=None, rot=None, count=True, check=True):
        """paras: dict(t, size, color, bold, align, spc, after); **…** inside t is bold and white, \\v is a line break."""
        tb = shapes.add_textbox(E(x), E(y), E(w), E(h))
        if name:
            tb.name = name
        tf = tb.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}[anchor]
        for i, p in enumerate(paras):
            par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            par.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[p.get('align', 'l')]
            par.line_spacing = LH
            if p.get('after'):
                par.space_after = Pt(p['after'])
            k = 0
            for li, ln in enumerate(soft(p['t'], p['size'], w, p.get('bold', False)).split('\v')):
                if li:
                    par.add_line_break()
                for seg in ln.split('**'):
                    if seg:
                        r = par.add_run()
                        r.text = seg
                        f = r.font
                        f.name = FONT
                        f.size = Pt(p['size'])
                        f.bold = bool(p.get('bold')) or k % 2 == 1
                        f.color.rgb = RGBColor.from_string(WHITE if (k % 2 == 1 and not p.get('bold')) else p.get('color', WHITE))
                        f.language_id = MSO_LANGUAGE_ID.RUSSIAN
                        if p.get('spc'):
                            r._r.get_or_add_rPr().set('spc', str(int(p['spc'] * 100)))
                    k += 1
                k -= 1
            if count and self._words is not None:
                self._words.append(plain(p['t']).replace('\v', ' '))
            if check and not rot:
                for word in soft(plain(p['t']), p['size'], w, p.get('bold', False)).replace('\v', ' ').split(' '):
                    if text_w(word, p['size'], p.get('bold', False), p.get('spc', 0)) > w + 0.02:
                        self.warn('a word is wider than its box: %s' % word)
        if rot:
            tb.rotation = rot
        if check and not rot:
            need = height(paras, w)
            if need > h + 0.04:
                self.warn('text does not fit (%.2f of %.2f in): %s' % (need, h, plain(paras[0]['t'])[:40]))
        return tb

    def _style(self, sp, fill, ln='', effect=''):
        """Replaces the fill, the outline and the effects of a shape; drops the theme style."""
        el = sp._element
        st = el.find(qn('p:style'))
        if st is not None:
            el.remove(st)
        spPr = el.spPr
        for tag in ('a:noFill', 'a:solidFill', 'a:gradFill', 'a:blipFill', 'a:pattFill', 'a:ln', 'a:effectLst'):
            for old in spPr.findall(qn(tag)):
                spPr.remove(old)
        for xml in (fill, ln, effect):
            if xml:
                spPr.append(parse_xml(re.sub(r'^<(a:\w+)', r'<\1 ' + A_NS, xml, count=1)))

    def _round(self, shapes, x, y, w, h, r=RAD, name=None):
        sp = shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, E(x), E(y), E(w), E(h))
        sp.adjustments[0] = min(0.5, r / min(w, h))
        if name:
            sp.name = name
        return sp

    def glass(self, shapes, x, y, w, h, r=RAD, a=(17, 6), la=22, name='glass'):
        """A translucent card: a light green tint that fades downwards, a hairline border."""
        sp = self._round(shapes, x, y, w, h, r, name)
        fill = ('<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr val="C9E7D3"><a:alpha val="%d"/></a:srgbClr></a:gs>'
                '<a:gs pos="100000"><a:srgbClr val="C9E7D3"><a:alpha val="%d"/></a:srgbClr></a:gs></a:gsLst>'
                '<a:lin ang="5400000" scaled="0"/></a:gradFill>') % (a[0] * 1000, a[1] * 1000)
        ln = '<a:ln w="9525"><a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="%d"/></a:srgbClr></a:solidFill></a:ln>' % (la * 1000)
        self._style(sp, fill, ln)
        return sp

    def silk(self, shapes, x, y, w, h, seed, r=RAD, top=0.35, bottom=0.86, dim=0.0, zoom=0.55, text_h=0.0, name='silk'):
        """The lit card: a silk picture with rounded corners, a light border and a lime glow.
        text_h – the height of the text at the bottom of the card: the silk is darkened under it."""
        kw = dict(top=top, bottom=bottom, dim=dim, zoom=zoom)
        if text_h:
            kw.update(hold=round(min(0.8, text_h / h) * 20 + 0.499) / 20.0, bottom=min(bottom, 0.76))
        path = self.cache.silk(int(round(w * PXIN)), int(round(h * PXIN)), seed, **kw)
        pic = shapes.add_picture(path, E(x), E(y), E(w), E(h))
        pic.name = name
        pic.auto_shape_type = MSO_SHAPE.ROUNDED_RECTANGLE
        prst = pic._element.spPr.find(qn('a:prstGeom'))
        av = prst.find(qn('a:avLst'))
        if av is None:
            av = etree.SubElement(prst, qn('a:avLst'))
        gd = etree.SubElement(av, qn('a:gd'))
        gd.set('name', 'adj')
        gd.set('fmla', 'val %d' % int(min(0.5, r / min(w, h)) * 100000))
        fr = self._round(shapes, x, y, w, h, r, name + ' frame')
        ln = '<a:ln w="15875"><a:solidFill><a:srgbClr val="DFFFE4"><a:alpha val="90000"/></a:srgbClr></a:solidFill></a:ln>'
        glow = '<a:effectLst><a:glow rad="114300"><a:srgbClr val="4CEA4C"><a:alpha val="38000"/></a:srgbClr></a:glow></a:effectLst>'
        self._style(fr, '<a:noFill/>', ln, glow)
        return pic

    def num_cap(self, s, cap, max_w):
        """The digit height with which the numeral is not wider than max_w."""
        wdt = Image.open(self.cache.numeral(s, 100)).size[0] / 100.0 - 2 * art.PAD      # the width in digit heights
        return min(cap, max_w / wdt)

    def num(self, shapes, s, x, y, cap, outline=False, align='l', name='numeral'):
        """A numeral picture: x is the left edge of the digits (the right one, the middle), y – their top, cap – their height."""
        px = int(round(cap * NUMPX))
        if outline:
            path = self.cache.numeral(s, px, color=(214, 240, 222), alpha=140, outline=3)
        else:
            path = self.cache.numeral(s, px)
        iw, ih = Image.open(path).size
        w, h, pad = iw / NUMPX, ih / NUMPX, cap * art.PAD
        left = x - pad if align == 'l' else (x - w + pad if align == 'r' else x - w / 2)
        pic = shapes.add_picture(path, E(left), E(y - pad), E(w), E(h))
        pic.name = name

    def line(self, shapes, x1, y1, x2, y2, color=LIME, alpha=70, pt=0.75, name='line'):
        c = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, E(x1), E(y1), E(x2), E(y2))
        c.name = name
        self._style(c, '', '<a:ln w="%d"><a:solidFill><a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:solidFill></a:ln>'
                    % (int(pt * 12700), color, alpha * 1000))
        return c

    def kicker(self, shapes, s, x, y, w):
        """The small lime label with a hairline under it; \\v or a long text make it two lines.
        Returns how much lower everything under it has to start."""
        lines = []
        for part in s.upper().split('\v'):
            cur = ''
            for word in ty(part).split(' '):
                t = (cur + ' ' + word) if cur else word
                if not cur or text_w(t, 11, True, 1.4) <= w:
                    cur = t
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
        extra = 0.175 * (len(lines) - 1)
        self.text(shapes, x, y, w + 0.3, 0.21 + extra, [dict(t='\v'.join(lines), size=11, color=LIME, bold=True, spc=1.4)], name='kicker', check=False)
        self.line(shapes, x, y + 0.31 + extra, x + min(max(text_w(l, 11, True, 1.4) for l in lines), w), y + 0.31 + extra)
        return extra

    # ---- the left column: kicker, title, body
    def left(self, s, kicker, title, body=None, chev=True):
        w = CX0 - LX - 0.42
        top = 0.55
        ty0 = top + 0.58 + self.kicker(s.shapes, kicker, LX, top, w)
        bp, body_h = None, 0.0
        if body:
            bp = [dict(t=body, size=14, color=MUTED)]
            body_h = height(bp, w)
        room = 6.5 - ty0 - (body_h + 0.3 if body else 0)
        mw = w * 0.97                                      # a margin: other fonts and renderers are a little wider
        tokens = re.split('[ \v]|\u00a0(?![–·→])', ty(plain(title)))
        cand = [(pt, len(wrap(title, pt, mw, True))) for pt in (30, 28, 26, 24, 22, 20)
                if pt == 20 or max(text_w(t, pt, True) for t in tokens) <= mw]
        size, n = cand[-1]
        for lines, least in ((4, 26), (5, 24), (6, 22), (9, 20)):
            ok = [c for c in cand if c[1] <= lines and c[0] >= least and c[1] * c[0] * LHF / 72 <= room]
            if ok:
                size, n = ok[0]
                break
        th = n * size * LHF / 72
        self.text(s.shapes, LX, ty0, w + 0.2, th + 0.08, [dict(t=balance(title, size, mw), size=size, color=WHITE, bold=True)], name='title')
        if body:
            self.text(s.shapes, LX, 6.5 - body_h - 0.04, w, body_h + 0.04, bp, anchor='b', name='body')
        free = 6.5 - body_h - (ty0 + th)
        if chev and free >= 2.0:
            y0 = ty0 + th + 0.45
            for dy in (0.0, 0.4):
                self.line(s.shapes, LX, y0 + dy, LX + 1.15, y0 + dy + 0.34, alpha=45, name='chevron')
                self.line(s.shapes, LX + 1.15, y0 + dy + 0.34, LX, y0 + dy + 0.68, alpha=45, name='chevron')
        return ty0 + th

    def _top(self, s, kicker, title, w=11.6):
        y = 1.12 + self.kicker(s.shapes, kicker, LX, 0.55, w)
        mw = w * 0.97
        size, n = fit(title, mw, (30, 28, 26), True, max_lines=1)
        if n > 1:
            size, n = fit(title, mw, (30, 28, 26, 24, 22), True, max_lines=2)
        th = n * size * LHF / 72
        self.text(s.shapes, LX, y, w + 0.2, th + 0.08, [dict(t=balance(title, size, mw), size=size, color=WHITE, bold=True)], name='title')
        return y + th

    # ---- one card
    def card(self, s, x, y, w, h, title, body=None, num=None, active=False, seed=0, tsize=18, bsize=14, cap=0.62, name='card'):
        g = s.shapes.add_group_shape()
        g.name = name
        sh = g.shapes
        pad = 0.24 if w >= 2.2 else 0.19
        tw = w - 2 * pad
        groups = ty(plain(title)).replace('\v', ' ').split(' ')
        while tsize > 14 and max(text_w(g, tsize + (1 if active else 0), True) for g in groups) > tw:
            tsize -= 0.5
        if active:
            paras = [dict(t=title, size=tsize + 1, bold=True, after=6)]
            if body:
                paras.append(dict(t=body, size=bsize + 0.5, color=SOFT))
            self.silk(sh, x, y, w, h, seed, text_h=height(paras, tw) + pad)
            top = y + pad
            if num:
                c = self.num_cap(num, cap, tw)
                self.num(sh, num, x + w - pad, y + pad + 0.04, c, align='r')
                top += c + 0.3
            self.text(sh, x + pad, top, tw, y + h - pad - top, paras, anchor='b', name='text')
        else:
            self.glass(sh, x, y, w, h)
            bottom = y + h - pad
            if num:
                c = self.num_cap(num, cap, tw)
                self.num(sh, num, x + pad, y + h - pad - c, c, outline=True)
                bottom -= c + 0.3
            paras = [dict(t=title, size=tsize, bold=True, after=6)]
            if body:
                paras.append(dict(t=body, size=bsize, color=MUTED))
            self.text(sh, x + pad, y + pad, tw, bottom - (y + pad), paras, name='text')
        return g

    def _row(self, s, items, x0, x1, y0, y1, active, nums, seed, stairs=False, tsize=18, bsize=14, cap=0.62):
        """A row of cards; items – (title, text[, detail]): the detail replaces the text on the lit card."""
        n = len(items)
        w = (x1 - x0 - GAP * (n - 1)) / n
        act = list(active) if isinstance(active, (list, tuple, set)) else ([active] if active else [])
        for i, it in enumerate(items):
            on = (i + 1) in act
            body = it[1] if len(it) > 1 else None
            if on and len(it) > 2 and it[2]:
                body = it[2]
            top = y0 + ((n - 1 - i) * 0.95 if stairs else 0)
            num = None if nums is False else (nums[i] if nums else '%02d' % (i + 1))
            self.card(s, x0 + i * (w + GAP), top, w, y1 - top, it[0], body, num, on,
                      (seed + i * 7) if len(act) > 1 else seed, tsize, bsize, cap, name='card %d' % (i + 1))

    # ---- layouts
    def cards(self, kicker, title, items, body=None, active=None, nums=None, stairs=False, seed=None, notes='', morph=False):
        """The main layout: the title column and 2–3 tall cards."""
        s = self.slide(kicker, title, notes, morph)
        self.left(s, kicker, title, body)
        ts, bs, cap = {2: (22, 16, 0.74), 3: (18, 14, 0.62)}[len(items)]
        self._row(s, items, CX0, CX1, CY0, CY1, active, nums, seed if seed is not None else self.seed(), stairs, ts, bs, cap)
        return s

    def wide(self, kicker, title, items, active=None, nums=None, seed=None, notes='', morph=False):
        """The title on top, 4–6 cards across the slide."""
        s = self.slide(kicker, title, notes, morph)
        bottom = self._top(s, kicker, title)
        ts, bs, cap = {4: (19, 14.5, 0.6), 5: (18, 14, 0.54), 6: (16, 13, 0.46)}[len(items)]
        self._row(s, items, LX, CX1, max(bottom + 0.4, 2.2), 6.56, active, nums, seed if seed is not None else self.seed(), False, ts, bs, cap)
        return s

    def clinic(self, kicker, title, items, bar, active=None, body=None, notes=''):
        """The map of the day «Приём у врача»: three cards and the rule under them; active – 1..3, 'bar' or 'all'."""
        s = self.slide(kicker, title, notes)
        self.left(s, kicker, title, body)
        sd = self.seed()
        by = 5.92
        act = [1, 2, 3] if active == 'all' else active
        self._row(s, items, CX0, CX1, CY0, by - GAP, act, None, sd, False, 18, 14, 0.62)
        g = s.shapes.add_group_shape()
        g.name = 'bar'
        x, w, h = CX0, CX1 - CX0, CY1 - by
        on = active in ('bar', 'all')
        if on:
            self.silk(g.shapes, x, by, w, h, sd + 3, top=0.0, bottom=0.0, dim=0.5)
        else:
            self.glass(g.shapes, x, by, w, h)
        tw = text_w(ty(bar[0]), 19, True)
        self.text(g.shapes, x + 0.3, by, tw + 0.2, h, [dict(t=bar[0], size=19, bold=True)], anchor='m', name='text')
        self.text(g.shapes, x + 0.3 + tw + 0.4, by, w - tw - 1.0, h, [dict(t=bar[1], size=14, color=SOFT if on else MUTED)], anchor='m', name='text 2')
        return s

    def matrix(self, kicker, title, cols, rows, cells, active=None, body=None, seed=None, notes='', morph=False):
        """2 x 2: cells – [[(name, short, detail), …], […]] by rows; active – (row, col) from 1."""
        s = self.slide(kicker, title, notes, morph)
        self.left(s, kicker, title, body)
        x0, y0 = CX0 + 0.42, CY0 + 0.36
        cw, ch = (CX1 - x0 - GAP) / 2, (CY1 - y0 - GAP) / 2
        sd = seed if seed is not None else self.seed()
        for j, c in enumerate(cols):
            self.text(s.shapes, x0 + j * (cw + GAP), CY0 + 0.02, cw, 0.2, [dict(t=c.upper(), size=11, color=LIME, bold=True, spc=1.4, align='c')], name='axis', check=False)
        for i, r in enumerate(rows):
            cy = y0 + i * (ch + GAP) + ch / 2
            self.text(s.shapes, CX0 + 0.1 - ch / 2, cy - 0.1, ch, 0.2, [dict(t=r.upper(), size=11, color=LIME, bold=True, spc=1.4, align='c')], rot=270, name='axis')
        for i in range(2):
            for j in range(2):
                name, short, detail = cells[i][j]
                on = active == (i + 1, j + 1)
                x, y = x0 + j * (cw + GAP), y0 + i * (ch + GAP)
                g = s.shapes.add_group_shape()
                g.name = 'cell %d%d' % (i + 1, j + 1)
                pad = 0.26
                if on:
                    paras = [dict(t=name, size=21, bold=True, after=7), dict(t=detail, size=15, color=SOFT)]
                    self.silk(g.shapes, x, y, cw, ch, sd, top=0.25, bottom=0.8, dim=0.1, text_h=height(paras, cw - 2 * pad) + pad)
                    self.text(g.shapes, x + pad, y + pad, cw - 2 * pad, ch - 2 * pad, paras, anchor='b', name='text')
                else:
                    self.glass(g.shapes, x, y, cw, ch)
                    self.text(g.shapes, x + pad, y + pad, cw - 2 * pad, ch - 2 * pad,
                              [dict(t=name, size=20, bold=True, after=6), dict(t=short, size=14.5, color=MUTED)], name='text')
        return s

    def big(self, kicker, title, panel, caption=None, label=None, body=None, numeral=None, seed=None, notes=''):
        """The title column and one large lit panel: a phrase, a quote or a big figure with a caption."""
        s = self.slide(kicker, title, notes)
        self.left(s, kicker, title, body)
        x, y, w, h = CX0, CY0, CX1 - CX0, CY1 - CY0
        g = s.shapes.add_group_shape()
        g.name = 'panel'
        pad = 0.55
        tw = w - 2 * pad
        sd = seed if seed is not None else self.seed()
        if numeral:
            self.silk(g.shapes, x, y, w, h, sd, top=0.0, bottom=0.8, dim=0.34, zoom=0.5)
            cap = self.num_cap(numeral, 1.45, tw)
            self.num(g.shapes, numeral, x + w / 2, y + h * 0.30, cap, align='c')
            paras = [dict(t=panel, size=22, bold=True, align='c', after=6)]
            if caption:
                paras.append(dict(t=caption, size=15, color=SOFT, align='c'))
            self.text(g.shapes, x + pad, y + h * 0.30 + cap + 0.55, tw, h * 0.70 - cap - 0.55 - pad, paras, name='text')
            return s
        top = y + pad + (0.5 if label else 0)
        cap_h = (height([dict(t=caption, size=15)], tw) + 0.25) if caption else 0
        room = y + h - pad - top - cap_h
        nw = len(plain(panel).split())
        sizes = (40, 36, 32, 30, 28, 26, 24, 22, 21, 20, 19)
        sizes = sizes if nw <= 9 else (sizes[3:] if nw <= 16 else sizes[5:])
        size, n = fit(panel, tw * 0.97, sizes, True, max_h=room)
        t = balance(panel, size, tw * 0.97) if n <= 6 else panel
        paras = [dict(t=t, size=size, bold=True, after=14 if caption else 0)]
        if caption:
            paras.append(dict(t=caption, size=15, color=SOFT))
        self.silk(g.shapes, x, y, w, h, sd, top=0.3 if label else 0.0, bottom=0.8, dim=0.22, zoom=0.5, text_h=height(paras, tw) + pad)
        self.text(g.shapes, x + pad, top, tw, y + h - pad - top, paras, anchor='b', name='text')
        if label:
            self.text(g.shapes, x + pad, y + pad - 0.08, tw, 0.21, [dict(t=label.upper(), size=11, color=LIME, bold=True, spc=1.4)], name='label', check=False)
        return s

    def figure(self, kicker, title, fig, caption, side, body=None, seed=None, notes=''):
        """One big figure on a lit panel and two facts beside it."""
        s = self.slide(kicker, title, notes)
        self.left(s, kicker, title, body)
        x, y, h = CX0, CY0, CY1 - CY0
        w = 4.5
        g = s.shapes.add_group_shape()
        g.name = 'figure'
        pad = 0.4
        self.silk(g.shapes, x, y, w, h, seed if seed is not None else self.seed(), top=0.15, bottom=0.8, dim=0.15,
                  text_h=height([dict(t=caption, size=19, bold=True)], w - 2 * pad) + pad)
        self.num(g.shapes, fig, x + pad, y + pad + 0.5, self.num_cap(fig, 1.5, w - 2 * pad))
        self.text(g.shapes, x + pad, y + h * 0.5, w - 2 * pad, h * 0.5 - pad, [dict(t=caption, size=19, bold=True)], anchor='b', name='text')
        sx, sw = x + w + GAP, CX1 - (x + w + GAP)
        shh = (h - GAP * (len(side) - 1)) / len(side)
        for i, (t, b) in enumerate(side):
            g2 = s.shapes.add_group_shape()
            g2.name = 'fact %d' % (i + 1)
            yy = y + i * (shh + GAP)
            self.glass(g2.shapes, sx, yy, sw, shh)
            self.text(g2.shapes, sx + 0.26, yy + 0.26, sw - 0.52, shh - 0.52,
                      [dict(t=t, size=19, bold=True, after=6), dict(t=b, size=14.5, color=MUTED)], anchor='b', name='text')
        return s

    def key(self, kicker, title, rows, notes=''):
        """The key to the mini-test: numbered rows in two columns."""
        s = self.slide(kicker, title, notes)
        bottom = self._top(s, kicker, title)
        y0, y1 = max(bottom + 0.4, 2.2), 6.56
        half = (len(rows) + 1) // 2
        cw = (CX1 - LX - GAP) / 2
        rh = (y1 - y0 - GAP * (half - 1)) / half
        for i, r in enumerate(rows):
            x, y = LX + (i // half) * (cw + GAP), y0 + (i % half) * (rh + GAP)
            g = s.shapes.add_group_shape()
            g.name = 'row %d' % (i + 1)
            self.glass(g.shapes, x, y, cw, rh, r=0.16)
            self.num(g.shapes, str(i + 1), x + 0.3, y + (rh - 0.34) / 2, 0.34)
            self.text(g.shapes, x + 0.95, y, cw - 1.2, rh, [dict(t=r, size=16, color=SOFT)], anchor='m', name='text')
        return s

    def listing(self, kicker, title, rows, foot=None, notes=''):
        """An appendix slide: a plain two-column list on a glass panel."""
        s = self.slide(kicker, title, notes)
        bottom = self._top(s, kicker, title)
        y0 = max(bottom + 0.4, 2.2)
        half = (len(rows) + 1) // 2
        cw = (CX1 - LX - 0.9) / 2
        cols = [[dict(t=r, size=13.5, color=SOFT, after=7) for r in rows[k * half:(k + 1) * half]] for k in range(2)]
        hh = max(height(c, cw) for c in cols) + 0.5
        if y0 + hh > 6.6:
            self.warn('the list is too long for the slide')
        self.glass(s.shapes, LX, y0, CX1 - LX, hh)
        for k in range(2):
            self.text(s.shapes, LX + 0.3 + k * (cw + 0.3), y0 + 0.28, cw, hh - 0.4, cols[k], name='list %d' % (k + 1))
        if foot:
            self.text(s.shapes, 2.4, 6.86, CX1 - 2.4, 0.2, [dict(t=foot, size=10, color=GREY, align='r')], name='foot', check=False)
        return s

    def cover(self, kicker, title, sub, foot, items, notes=''):
        """The cover in the same layout: the main thought on the left, three cards as steps on the right."""
        s = self.slide(kicker, title, notes, page=False)
        w = CX0 - LX - 0.42 + 1.55
        pic = s.shapes.add_picture(self.logo, E(LX), E(0.6), E(0.46 * self.logo_ratio), E(0.46))
        pic.name = 'logo'
        self.kicker(s.shapes, kicker, LX, 1.95, w)
        size, n = fit(title, w, (44, 42, 40, 38, 36, 34), True, max_lines=3)
        th = n * size * LHF / 72
        self.text(s.shapes, LX, 2.52, w, th + 0.1, [dict(t=balance(title, size, w), size=size, bold=True)], name='title')
        self.text(s.shapes, LX, 2.52 + th + 0.3, w, 1.0, [dict(t=balance(sub, 21, w, False), size=21, color=LIME)], name='subtitle')
        self.text(s.shapes, LX, 6.62, w, 0.24, [dict(t=foot, size=13, color=MUTED)], name='foot')
        self._row(s, items, CX0 + 1.55, CX1, CY0, CY1, 1, None, 23, True, 16, 13, 0.5)
        return s

    def save(self, path):
        self.prs.save(path)
