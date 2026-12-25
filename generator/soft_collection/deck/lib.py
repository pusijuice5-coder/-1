# -*- coding: utf-8 -*-
"""The core of the «Soft Collection» deck: text measuring, the building blocks of a slide (glass, lit silk, rings,
lines, numerals, icons), the two headers and the entrance animations. The layouts themselves are in layouts.py.
All text is live text in Tahoma; only the silk, the photographs, the numerals, the icons and the background are
pictures. A lit element shows silk or, with `photo`, a photograph from photos/ (see art.photo).
Sizes are in inches, the slide is 13.333 x 7.5."""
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
WHITE, LIME, MUTED, SOFT, GREY, CORAL = 'FFFFFF', '4CEA4C', 'B9CABF', 'E8F2EB', '6F8679', 'FF6B5E'
LX = 0.62                      # left margin
CX0, CX1 = 5.05, 12.85         # the area to the right of the title column
CY0, CY1 = 0.48, 7.02
TY1 = 6.56                     # the bottom of the area under a title that runs across the slide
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
PRST = {'round': MSO_SHAPE.ROUNDED_RECTANGLE, 'rect': MSO_SHAPE.RECTANGLE, 'oval': MSO_SHAPE.OVAL,
        'bubble': MSO_SHAPE.ROUNDED_RECTANGULAR_CALLOUT, 'chevron': MSO_SHAPE.CHEVRON, 'plate': MSO_SHAPE.PENTAGON,
        'arc': MSO_SHAPE.ARC}
# entrance effects: (presetID, presetSubtype, duration ms)
FX = {'fade': (10, 0, 450), 'rise': (42, 0, 550), 'drop': (47, 0, 550), 'zoom': (53, 16, 450),
      'wipe-l': (22, 8, 500), 'wipe-r': (22, 2, 500), 'wipe-u': (22, 1, 500), 'wipe-d': (22, 4, 500)}
WIPE = {'wipe-l': 'left', 'wipe-r': 'right', 'wipe-u': 'up', 'wipe-d': 'down'}


def rgb_of(hexcolor):
    return tuple(int(hexcolor[i:i + 2], 16) for i in (0, 2, 4))


def flat(x):
    """A shape, None or nested lists of them -> a flat list of shapes."""
    if x is None:
        return []
    if isinstance(x, (list, tuple)):
        out = []
        for y in x:
            out += flat(y)
        return out
    return [x]


class Deck:
    def __init__(self, cache_dir):
        self.cache = art.Cache(cache_dir)
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = E(SW), E(SH)
        self._layout()
        self.n = 0
        self.s = None
        self.outline = []            # [number, kicker, title, texts on the slide, layout]
        self.warnings = []
        self.kinds = {}              # layout -> the numbers of its slides
        self.animated = 0
        self._seed = 0
        self._words = None
        self._fx, self._step, self._t, self._still, self._build = [], 0, 0, False, False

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

    # ---- a slide
    def slide(self, kicker, title, notes='', morph=False, page=True, build=False, kind='?'):
        """morph – the slide continues the previous one: its objects glide to their new places, nothing flies in.
        build – the slide is a step of a series: its objects get the names Morph pairs them by."""
        self._finish()
        s = self.prs.slides.add_slide(self.layout)
        self.s = s
        self.n += 1
        self._words = []
        self._fx, self._step, self._t = [], 0, 0
        self._still, self._build = bool(morph), bool(build or morph)
        self.outline.append([self.n, kicker, title, self._words, kind])
        self.kinds.setdefault(kind, []).append(self.n)
        if page:
            pic = s.shapes.add_picture(self.logo, E(LX), E(6.82), E(0.25 * self.logo_ratio), E(0.25))
            pic.name = 'logo'
            self.text(1.6, 6.875, 0.6, 0.18, [dict(t='%02d' % self.n, size=9, color=GREY)], count=False, name='page')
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

    def N(self, name):
        """The name of an object: in a series Morph pairs the objects whose names start with «!!»."""
        return ('!!' + name) if self._build else name

    def seed(self):
        self._seed += 1
        return art.SEEDS[(self._seed * 5) % len(art.SEEDS)]

    def warn(self, msg):
        self.warnings.append('slide %d: %s' % (self.n, msg))

    # ---- entrance animations
    def fx(self, shapes, kind='rise', click=False, at=None, gap=110, dur=None):
        """The shapes appear together. click – on the trainer's click (a new step), otherwise by themselves,
        `gap` ms after the previous group; `at` – at this moment of the step, the queue does not move."""
        if self._still:
            return
        if click:
            self._step += 1
            self._t = 0
        t = self._t if at is None else at
        for sp in flat(shapes):
            self._fx.append((self._step, int(t), kind, dur, sp))
        if at is None:
            self._t = t + gap

    def wait(self, ms):
        self._t += ms

    def _effect(self, nid, spid, kind, dur, delay, node):
        pid, sub, d0 = FX[kind]
        dur = dur or d0
        tgt = '<p:tgtEl><p:spTgt spid="%d"/></p:tgtEl>' % spid

        def n():
            nid[0] += 1
            return nid[0]

        def anim(attr, v0, v1):
            v0 = '<p:fltVal val="%s"/>' % v0 if isinstance(v0, (int, float)) else '<p:strVal val="%s"/>' % v0
            return ('<p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="%d" dur="%d" decel="100000" fill="hold"/>%s'
                    '<p:attrNameLst><p:attrName>%s</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>'
                    '<p:tav tm="0"><p:val>%s</p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="%s"/></p:val></p:tav>'
                    '</p:tavLst></p:anim>') % (n(), dur, tgt, attr, v0, v1)

        def effect(flt):
            return ('<p:animEffect transition="in" filter="%s"><p:cBhvr><p:cTn id="%d" dur="%d"/>%s</p:cBhvr></p:animEffect>'
                    % (flt, n(), dur, tgt))

        top = n()
        body = ('<p:set><p:cBhvr><p:cTn id="%d" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>%s'
                '<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                '<p:to><p:strVal val="visible"/></p:to></p:set>') % (n(), tgt)
        if kind == 'fade':
            body += effect('fade')
        elif kind in ('rise', 'drop'):
            body += effect('fade') + anim('ppt_x', '#ppt_x', '#ppt_x')
            body += anim('ppt_y', '#ppt_y+.1' if kind == 'rise' else '#ppt_y-.1', '#ppt_y')
        elif kind == 'zoom':
            body += anim('ppt_w', 0, '#ppt_w') + anim('ppt_h', 0, '#ppt_h') + effect('fade')
        else:
            body += effect('wipe(%s)' % WIPE[kind])
        return ('<p:par><p:cTn id="%d" presetID="%d" presetClass="entr" presetSubtype="%d" fill="hold" grpId="0" nodeType="%s">'
                '<p:stCondLst><p:cond delay="%d"/></p:stCondLst><p:childTnLst>%s</p:childTnLst></p:cTn></p:par>'
                % (top, pid, sub, node, delay, body))

    def _finish(self):
        """Writes the animation timeline of the slide that has just been filled."""
        s, fx = self.s, self._fx
        self._fx = []
        if s is None or not fx or self._still:
            return
        nid = [2]
        steps = {}
        for st, t, kind, dur, sp in fx:
            steps.setdefault(st, []).append((t, kind, dur, sp))
        pars = []
        for st in sorted(steps):
            effs = sorted(steps[st], key=lambda e: e[0])
            nid[0] += 2
            outer, inner = nid[0] - 1, nid[0]
            parts = []
            for k, (t, kind, dur, sp) in enumerate(effs):
                node = 'withEffect' if k else ('afterEffect' if st == 0 else 'clickEffect')
                parts.append(self._effect(nid, sp.shape_id, kind, dur, t, node))
            cond = '<p:cond delay="indefinite"/>'
            if st == 0:
                cond += '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>'
            pars.append('<p:par><p:cTn id="%d" fill="hold"><p:stCondLst>%s</p:stCondLst><p:childTnLst><p:par>'
                        '<p:cTn id="%d" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>%s</p:childTnLst>'
                        '</p:cTn></p:par></p:childTnLst></p:cTn></p:par>' % (outer, cond, inner, ''.join(parts)))
        seen, bld = set(), []
        for st, t, kind, dur, sp in fx:
            if sp.shape_id not in seen and sp._element.tag == qn('p:sp'):
                bld.append('<p:bldP spid="%d" grpId="0" animBg="1"/>' % sp.shape_id)
            seen.add(sp.shape_id)
        xml = ('<p:timing %s><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
               '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>%s</p:childTnLst></p:cTn>'
               '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
               '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
               '</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>%s</p:timing>'
               % (P_NS, ''.join(pars), ('<p:bldLst>%s</p:bldLst>' % ''.join(bld)) if bld else ''))
        s._element.append(parse_xml(xml))
        self.animated += 1
        self.outline[-1].append(max(steps))          # the number of clicks on the slide

    # ---- text
    def text(self, x, y, w, h, paras, anchor='t', name=None, rot=None, count=True, check=True, sh=None):
        """paras: dict(t, size, color, bold, align, spc, after, strike); **…** inside t is bold and white, \\v is a line break."""
        tb = (self.s.shapes if sh is None else sh).add_textbox(E(x), E(y), E(w), E(h))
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
                        rPr = r._r.get_or_add_rPr()
                        if p.get('spc'):
                            rPr.set('spc', str(int(p['spc'] * 100)))
                        if p.get('strike'):
                            rPr.set('strike', 'sngStrike')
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

    def tag(self, x, y, w, t, align='l', color=LIME, size=11, name='tag', sh=None):
        """A small label in capitals."""
        return self.text(x, y, w, size * LHF / 72 * (1 + t.count('\v')) + 0.03, [dict(t=t.upper(), size=size, color=color, bold=True, spc=1.4, align=align)],
                         name=name, check=False, sh=sh)

    # ---- shapes
    def _style(self, sp, fill, ln='', effect=''):
        """Replaces the fill, the outline and the effects of a shape; drops the theme style."""
        el = sp._element
        st = el.find(qn('p:style'))
        if st is not None:
            el.remove(st)
        spPr = el.spPr
        for tg in ('a:noFill', 'a:solidFill', 'a:gradFill', 'a:blipFill', 'a:pattFill', 'a:ln', 'a:effectLst'):
            for old in spPr.findall(qn(tg)):
                spPr.remove(old)
        for xml in (fill, ln, effect):
            if xml:
                spPr.append(parse_xml(re.sub(r'^<(a:\w+)', r'<\1 ' + A_NS, xml, count=1)))

    @staticmethod
    def _adj(spPr, adj):
        prst = spPr.find(qn('a:prstGeom'))
        av = prst.find(qn('a:avLst'))
        if av is None:
            av = etree.SubElement(prst, qn('a:avLst'))
        for old in list(av):
            av.remove(old)
        for k, v in adj.items():
            gd = etree.SubElement(av, qn('a:gd'))
            gd.set('name', k)
            gd.set('fmla', 'val %d' % int(round(v)))

    @staticmethod
    def _geo(geo, w, h, r, tail, depth):
        m = min(w, h)
        if geo == 'round':
            return {'adj': min(0.5, r / m) * 100000}
        if geo == 'bubble':
            return {'adj1': tail[0] * 100000, 'adj2': tail[1] * 100000, 'adj3': min(0.5, r / m) * 100000}
        if geo in ('chevron', 'plate'):
            return {'adj': depth / m * 100000}
        return {}

    def shape(self, x, y, w, h, geo='round', r=RAD, tail=(-0.3, 0.72), depth=0.5, name=None, sh=None):
        sp = (self.s.shapes if sh is None else sh).add_shape(PRST[geo], E(x), E(y), E(w), E(h))
        adj = self._geo(geo, w, h, r, tail, depth)
        if adj:
            self._adj(sp._element.spPr, adj)
        if name:
            sp.name = name
        return sp

    def glass(self, x, y, w, h, r=RAD, a=(17, 6), la=22, name='glass', dash=False, tint='C9E7D3', lc='FFFFFF', lw=0.75, **geo):
        """A translucent panel: a light green tint that fades downwards, a hairline border."""
        sp = self.shape(x, y, w, h, r=r, name=name, **geo)
        fill = ('<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:gs>'
                '<a:gs pos="100000"><a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:gs></a:gsLst>'
                '<a:lin ang="5400000" scaled="0"/></a:gradFill>') % (tint, a[0] * 1000, tint, a[1] * 1000) if a else '<a:noFill/>'
        ln = '<a:ln w="%d"><a:solidFill><a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:solidFill>%s</a:ln>' % (
            int(lw * 12700), lc, la * 1000, '<a:prstDash val="dash"/>' if dash else '')
        self._style(sp, fill, ln)
        return sp

    @staticmethod
    def photo_file(name):
        return os.path.join(HERE, 'photos', name + '.jpg')

    def lit(self, x, y, w, h, seed, r=RAD, top=0.35, bottom=0.86, dim=0.0, zoom=0.55, text_h=0.0, orb=0.0, xdark=None,
            name='silk', glow=True, photo=None, quiet=False, xlow=None, fname=None, **geo):
        """The lit element: a picture cut to the shape, a light border and a lime glow. Returns [picture, frame].
        text_h – the height of the text at the bottom: the picture is darkened under it.
        photo – (name, focus, zoom[, right]) or a name: a photograph instead of silk; `zoom` and `seed` are the silk's.
        quiet – a thin grey border without a glow: a picture that is not the lit element of its slide.
        fname – the name of the frame when it is not the picture's: in a Morph series the frame glides to the next
        place, while every photograph keeps its own name and fades where it is (silk is abstract and glides too)."""
        kw = dict(top=top, bottom=bottom, dim=dim, xdark=xdark)
        if text_h:
            kw.update(hold=round(min(0.8, text_h / h) * 20 + 0.499) / 20.0, bottom=min(bottom, 0.76))
        if photo:
            ph = (photo,) if isinstance(photo, str) else tuple(photo)
            kw.update(focus=ph[1] if len(ph) > 1 else (0.5, 0.5), zoom=ph[2] if len(ph) > 2 else 1.0, orb=0.45 if orb else 0.0,
                      right=ph[3] if len(ph) > 3 else 0.0, xlow=xlow)
            path = self.cache.photo(self.photo_file(ph[0]), int(round(w * PXIN)), int(round(h * PXIN)), **kw)
        else:
            path = self.cache.silk(int(round(w * PXIN)), int(round(h * PXIN)), seed, zoom=zoom, orb=orb, **kw)
        pic = self.s.shapes.add_picture(path, E(x), E(y), E(w), E(h))
        pic.name = name
        g = geo.get('geo', 'round')
        pic.auto_shape_type = PRST[g]
        adj = self._geo(g, w, h, r, geo.get('tail', (-0.3, 0.72)), geo.get('depth', 0.5))
        if adj:
            self._adj(pic._element.spPr, adj)
        fr = self.shape(x, y, w, h, r=r, name=fname or name + ' frame', **geo)
        if quiet:
            ln = '<a:ln w="9525"><a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="30000"/></a:srgbClr></a:solidFill></a:ln>'
            fx = ''
        else:
            ln = '<a:ln w="15875"><a:solidFill><a:srgbClr val="DFFFE4"><a:alpha val="90000"/></a:srgbClr></a:solidFill></a:ln>'
            fx = '<a:effectLst><a:glow rad="114300"><a:srgbClr val="4CEA4C"><a:alpha val="38000"/></a:srgbClr></a:glow></a:effectLst>' if glow else ''
        self._style(fr, '<a:noFill/>', ln, fx)
        return [pic, fr]

    def panel(self, x, y, w, h, on=False, seed=0, name='panel', **kw):
        """A glass panel, or the lit one; returns the list of its shapes."""
        if on:
            return self.lit(x, y, w, h, seed, name=name, **kw)
        return [self.glass(x, y, w, h, name=name, **{k: v for k, v in kw.items() if k in ('r', 'geo', 'tail', 'depth')})]

    def pic(self, path, x, y, w, h, name='picture'):
        p = self.s.shapes.add_picture(path, E(x), E(y), E(w), E(h))
        p.name = name
        return p

    def blend(self, x, y, w, h, seed, fade='l', name='art', px=150, photo=None, **kw):
        """Silk – or, with photo=(name, focus, zoom), a photograph – without a frame that melts into the background;
        the box has to lie inside the slide."""
        box = (x / SW, y / SH, w / SW, h / SH)
        if photo:
            ph = (photo,) if isinstance(photo, str) else tuple(photo)
            kw = {k: v for k, v in kw.items() if k in ('soft', 'dim', 'peak')}
            path = self.cache.photo_blend(self.photo_file(ph[0]), int(round(w * px)), int(round(h * px)), box, fade=fade,
                                          focus=ph[1] if len(ph) > 1 else (0.5, 0.5), zoom=ph[2] if len(ph) > 2 else 1.0, **kw)
        else:
            path = self.cache.blend(int(round(w * px)), int(round(h * px)), seed, box, fade=fade, **kw)
        return self.pic(path, x, y, w, h, name)

    def oval(self, cx, cy, r, fill=None, line=None, name='ring', dash=False, glow=None):
        """fill: None, 'glass' or (colour, alpha %); line: (colour, alpha %, pt)."""
        sp = self.s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - r), E(cy - r), E(2 * r), E(2 * r))
        sp.name = name
        if fill == 'glass':
            f = ('<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr val="C9E7D3"><a:alpha val="19000"/></a:srgbClr></a:gs>'
                 '<a:gs pos="100000"><a:srgbClr val="C9E7D3"><a:alpha val="6000"/></a:srgbClr></a:gs></a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>')
        elif fill:
            f = '<a:solidFill><a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:solidFill>' % (fill[0], fill[1] * 1000)
        else:
            f = '<a:noFill/>'
        ln = ''
        if line:
            ln = '<a:ln w="%d"><a:solidFill><a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:solidFill>%s</a:ln>' % (
                int(line[2] * 12700), line[0], line[1] * 1000, '<a:prstDash val="dash"/>' if dash else '')
        else:
            ln = '<a:ln><a:noFill/></a:ln>'
        ef = ('<a:effectLst><a:glow rad="%d"><a:srgbClr val="%s"><a:alpha val="40000"/></a:srgbClr></a:glow></a:effectLst>'
              % (int(glow[1] * 12700), glow[0])) if glow else ''
        self._style(sp, f, ln, ef)
        return sp

    def orb(self, cx, cy, r, on=True, seed=0, name='orb', ripples=0, dim=0.06, photo=None, pname=None):
        """A round node: a lit ball of silk or a glass disc. Returns the list of its shapes.
        photo – a portrait in the circle: lit when `on`, darker and with a quiet border otherwise;
        pname – the name of the portrait itself, the same in both states."""
        out = []
        for k in range(ripples):
            out.append(self.oval(cx, cy, r + 0.2 * (k + 1), line=(LIME, 34 - 13 * k, 0.75), name=name + ' ripple %d' % (k + 1)))
        if photo:
            out += self.lit(cx - r, cy - r, 2 * r, 2 * r, seed, top=0.0, bottom=0.0, dim=0.0 if on else 0.42, orb=0.75, name=pname or name,
                            fname=name + ' frame', geo='oval', photo=photo, quiet=not on)
        elif on:
            out += self.lit(cx - r, cy - r, 2 * r, 2 * r, seed, top=0.0, bottom=0.0, dim=dim, zoom=0.5, orb=0.75, name=name, geo='oval')
        else:
            out.append(self.oval(cx, cy, r, fill='glass', line=(WHITE, 24, 0.75), name=name))
        return out

    def line(self, x1, y1, x2, y2, color=LIME, alpha=70, pt=0.75, name='line', dash=False, head=False, glow=None):
        c = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, E(x1), E(y1), E(x2), E(y2))
        c.name = name
        ln = '<a:ln w="%d" cap="rnd"><a:solidFill><a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:solidFill>%s%s</a:ln>' % (
            int(pt * 12700), color, alpha * 1000, '<a:prstDash val="dash"/>' if dash else '',
            '<a:tailEnd type="triangle" w="med" len="med"/>' if head else '')
        ef = ('<a:effectLst><a:glow rad="%d"><a:srgbClr val="%s"><a:alpha val="45000"/></a:srgbClr></a:glow></a:effectLst>'
              % (int(glow * 12700), color)) if glow else ''
        self._style(c, '', ln, ef)
        return c

    def arc(self, cx, cy, r, a0, a1, color=LIME, alpha=100, pt=2.5, name='arc'):
        """An arc of a circle from a0 to a1 degrees, clockwise from 12 o'clock."""
        sp = self.s.shapes.add_shape(MSO_SHAPE.ARC, E(cx - r), E(cy - r), E(2 * r), E(2 * r))
        sp.name = name
        self._adj(sp._element.spPr, {'adj1': ((a0 - 90) % 360) * 60000, 'adj2': ((a1 - 90) % 360) * 60000})
        ln = '<a:ln w="%d" cap="rnd"><a:solidFill><a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr></a:solidFill></a:ln>' % (
            int(pt * 12700), color, alpha * 1000)
        self._style(sp, '<a:noFill/>', ln)
        return sp

    def num_cap(self, s, cap, max_w):
        """The digit height with which the numeral is not wider than max_w."""
        wdt = Image.open(self.cache.numeral(s, 100)).size[0] / 100.0 - 2 * art.PAD      # the width in digit heights
        return min(cap, max_w / wdt)

    def num_w(self, s, cap):
        return (Image.open(self.cache.numeral(s, 100)).size[0] / 100.0 - 2 * art.PAD) * cap

    def num(self, s, x, y, cap, outline=False, align='l', name='numeral', color=None, alpha=None):
        """A numeral picture: x is the left edge of the digits (the right one, the middle), y – their top, cap – their height."""
        px = int(round(cap * NUMPX))
        if outline:
            path = self.cache.numeral(s, px, color=rgb_of(color) if color else (214, 240, 222), alpha=alpha or 140, outline=3)
        elif color or alpha:
            path = self.cache.numeral(s, px, color=rgb_of(color or WHITE), alpha=alpha or 255)
        else:
            path = self.cache.numeral(s, px)
        iw, ih = Image.open(path).size
        w, h, pad = iw / NUMPX, ih / NUMPX, cap * art.PAD
        left = x - pad if align == 'l' else (x - w + pad if align == 'r' else x - w / 2)
        return self.pic(path, left, y - pad, w, h, name)

    def icon(self, kind, cx, cy, size, color=WHITE, alpha=255, name=None, weight=0.075):
        path = self.cache.icon(kind, int(round(size * 240)), color=rgb_of(color), alpha=alpha, weight=weight)
        return self.pic(path, cx - size / 2, cy - size / 2, size, size, name or kind)

    def wave(self, kind, x, y, w, h, color=LIME, alpha=255, name='voice'):
        path = self.cache.wave(kind, int(round(w * 220)), int(round(h * 220)), color=rgb_of(color), alpha=alpha)
        return self.pic(path, x, y, w, h, name)

    def pill(self, x, y, w, h, t, mode='glass', size=14, name='pill', bold=True):
        """A chip with a centred text: 'glass', 'lime' (a filled accent) or 'line' (an outline)."""
        sp = self.shape(x, y, w, h, r=h / 2, name=name)
        if mode == 'lime':
            self._style(sp, '<a:solidFill><a:srgbClr val="%s"/></a:solidFill>' % LIME, '<a:ln><a:noFill/></a:ln>')
            col = '06140D'
        elif mode == 'line':
            self._style(sp, '<a:noFill/>', '<a:ln w="9525"><a:solidFill><a:srgbClr val="%s"><a:alpha val="70000"/></a:srgbClr></a:solidFill></a:ln>' % LIME)
            col = LIME
        else:
            self._style(sp, '<a:solidFill><a:srgbClr val="C9E7D3"><a:alpha val="13000"/></a:srgbClr></a:solidFill>',
                        '<a:ln w="9525"><a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="24000"/></a:srgbClr></a:solidFill></a:ln>')
            col = WHITE
        tx = self.text(x + 0.12, y, w - 0.24, h, [dict(t=t, size=size, bold=bold, color=col, align='c')], anchor='m', name=name + ' text')
        return [sp, tx]

    # ---- the headers
    def kicker(self, s, x, y, w, anim=True):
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
        tb = self.text(x, y, w + 0.3, 0.21 + extra, [dict(t='\v'.join(lines), size=11, color=LIME, bold=True, spc=1.4)], name='kicker', check=False)
        ln = self.line(x, y + 0.31 + extra, x + min(max(text_w(l, 11, True, 1.4) for l in lines), w), y + 0.31 + extra, name='kicker line')
        if anim:
            self.fx([tb, ln], 'wipe-l', at=0, dur=450)
        return extra

    def head_left(self, kicker, title, body=None, chev=True, side=None):
        """The title column on the left; the rest of the slide is the area CX0…CX1.
        side – (name, focus, zoom) or a name: a photograph in the free space under the title, instead of the chevrons."""
        w = CX0 - LX - 0.42
        top = 0.55
        ty0 = top + 0.58 + self.kicker(kicker, LX, top, w)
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
        tt = self.text(LX, ty0, w + 0.2, th + 0.08, [dict(t=balance(title, size, mw), size=size, color=WHITE, bold=True)], name='title')
        self.fx(tt, 'rise', at=80)
        if body:
            bb = self.text(LX, 6.5 - body_h - 0.04, w, body_h + 0.04, bp, anchor='b', name='body')
            self.fx(bb, 'fade', at=380)
        free = 6.5 - body_h - (ty0 + th)
        if side:
            ph = min(2.75, free - 0.5 - (0.3 if body else 0))
            if ph < 1.7:
                self.warn('no room for the photograph under the title (%.2f in)' % ph)
            else:
                py = 6.5 - (body_h + 0.34 if body else 0) - ph
                self.fx(self.lit(LX, py, w, ph, 0, r=0.16, top=0.0, bottom=0.0, name='photo', photo=side, quiet=True), 'fade', at=380, dur=800)
        elif chev and free >= 2.0:
            y0 = ty0 + th + 0.45
            ch = []
            for dy in (0.0, 0.4):
                ch.append(self.line(LX, y0 + dy, LX + 1.15, y0 + dy + 0.34, alpha=45, name='chevron'))
                ch.append(self.line(LX + 1.15, y0 + dy + 0.34, LX, y0 + dy + 0.68, alpha=45, name='chevron'))
            self.fx(ch, 'wipe-l', at=320, dur=600)
        self._t = 300
        return ty0 + th

    def head_top(self, kicker, title, w=11.6):
        """The title across the slide; returns the top of the area under it."""
        y = 1.12 + self.kicker(kicker, LX, 0.55, w)
        mw = w * 0.97
        size, n = fit(title, mw, (30, 28, 26), True, max_lines=1)
        if n > 1:
            size, n = fit(title, mw, (30, 28, 26, 24, 22), True, max_lines=2)
        th = n * size * LHF / 72
        tt = self.text(LX, y, w + 0.2, th + 0.08, [dict(t=balance(title, size, mw), size=size, color=WHITE, bold=True)], name='title')
        self.fx(tt, 'rise', at=80)
        self._t = 300
        return max(y + th + 0.42, 2.25)

    def save(self, path):
        self._finish()
        self.s = None
        self.prs.save(path)
