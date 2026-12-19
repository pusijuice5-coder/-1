"""Мини-библиотека OOXML для пересборки слайдов курса в фирменном стиле Ipak Yuli Bank.

Слайд собирается из прямоугольников/картинок с явными координатами (дюймы).
Имена объектов с префиксом «!!» одинаковы от слайда к слайду — по ним работает
переход «Трансформация» (Morph), взятый из шаблона «Градиентная трансформация».
"""
import html
import os
import re

try:
    from PIL import ImageFont
except Exception:  # pragma: no cover
    ImageFont = None

EMU = 914400
W, H = 13.333, 7.5
MX = 0.6                      # боковое поле
CW = W - 2 * MX               # ширина контента

# Цвета банка (ipakyulibank.uz, :root)
DARK, GREEN, BRIGHT = '173F35', '02691A', '4CEA4C'
BG, WHITE, TINT, TINT2 = 'F9F9F9', 'FFFFFF', 'DEECDD', 'EDEFEE'
MUTE, MINT, TEAL, WARN = '636967', 'C1DFC4', '00CC9E', 'F8485E'

R_IMAGE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image'
R_SLIDE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide'
R_HLINK = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink'

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')


def emu(v):
    return int(round(v * EMU))


def esc(t):
    return html.escape(t, quote=False)


# ---------- измерение текста (Arial ≈ Liberation Sans по метрикам) ----------
_FONTS = {}
_FDIR = '/usr/share/fonts/truetype/liberation/'


def _font(bold):
    if bold not in _FONTS:
        path = _FDIR + ('LiberationSans-Bold.ttf' if bold else 'LiberationSans-Regular.ttf')
        _FONTS[bold] = ImageFont.truetype(path, 200) if (ImageFont and os.path.exists(path)) else None
    return _FONTS[bold]


def text_w(t, pt, bold=False):
    f = _font(bold)
    if f is None:
        return len(t) * pt * (0.56 if bold else 0.52) / 72
    return f.getlength(t) / 200 * pt / 72


def R(t, b=None, c=None, link=None, i=False):
    return dict(t=t, b=b, c=c, link=link, i=i)


def P(runs, bullet=False, algn=None, before=None, pt=None, bold=None, color=None):
    if isinstance(runs, str):
        runs = [R(runs)]
    return dict(runs=runs, bullet=bullet, algn=algn, before=before, pt=pt, bold=bold, color=color)


def ptext(p):
    return ''.join(r['t'] for r in p['runs'])


def n_lines(p, pt, width, bold=False):
    pt = p.get('pt') or pt
    bold = p['bold'] if p.get('bold') is not None else bold
    x, n = 0.0, 1
    sp = text_w(' ', pt, bold)
    for r in p['runs']:
        b = r['b'] if r['b'] is not None else bold
        for tok in re.findall(r'\S+|\s+', r['t']):
            if tok.isspace():
                x += sp
                continue
            w = text_w(tok, pt, b)
            if x + w > width and x > 0:
                n += 1
                x = 0.0
            x += w
    return n


LH = 1.2          # высота строки в кеглях (одинарный интервал Arial)
GAP = 0.45        # отступ между абзацами, в кеглях


def text_h(paras, pt, width, bold=False, lnsp=1.0, gap=GAP):
    h = 0.0
    for k, p in enumerate(paras):
        ppt = p.get('pt') or pt
        ind = 0.26 if p['bullet'] else 0.0
        h += n_lines(p, pt, width - ind, bold) * ppt * LH * lnsp / 72
        if k:
            h += (p['before'] if p['before'] is not None else gap * ppt) / 72
    return h


def fit(paras, width, max_h, sizes, bold=False, lnsp=1.0, gap=GAP):
    """Самый крупный кегль из sizes, при котором текст укладывается в max_h."""
    for s in sizes:
        if text_h(paras, s, width, bold, lnsp, gap) <= max_h:
            return s
    return sizes[-1]


# ---------- слайд ----------
class Slide:
    def __init__(self, n, dark=False, lang='ru', media=None):
        self.n, self.dark, self.lang = n, dark, lang
        self.sp, self.rels = [], []
        self._id, self._rid = 1, 100
        self.media = media if media is not None else {}
        self.fg = WHITE if dark else DARK
        self.accent = BRIGHT if dark else GREEN
        self.sub = MINT if dark else MUTE
        self.pts = []             # (кегль, длина абзаца) — для контроля мелкого текста

    # --- служебное ---
    def nid(self):
        self._id += 1
        return self._id

    def rel(self, typ, target, ext=False):
        for rid, t, tg, e in self.rels:
            if t == typ and tg == target:
                return rid
        self._rid += 1
        rid = 'rId%d' % self._rid
        self.rels.append((rid, typ, target, ext))
        return rid

    def _links(self, click, hover):
        out = ''
        for tag, spec in (('hlinkClick', click), ('hlinkHover', hover)):
            if spec is None:
                continue
            if spec in ('next', 'prev', 'end'):
                jump = {'next': 'nextslide', 'prev': 'previousslide', 'end': 'endshow'}[spec]
                out += '<a:%s r:id="" action="ppaction://hlinkshowjump?jump=%s"/>' % (tag, jump)
            elif isinstance(spec, int):
                rid = self.rel(R_SLIDE, 'slide%d.xml' % spec)
                out += '<a:%s r:id="%s" action="ppaction://hlinksldjump"/>' % (tag, rid)
            else:
                rid = self.rel(R_HLINK, spec, ext=True)
                out += '<a:%s r:id="%s"/>' % (tag, rid)
        return out

    def _fill(self, fill, alpha=None, grad=None):
        if grad:
            c1, c2, ang = grad
            return ('<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr val="%s"/></a:gs>'
                    '<a:gs pos="100000"><a:srgbClr val="%s"/></a:gs></a:gsLst>'
                    '<a:lin ang="%d" scaled="0"/></a:gradFill>' % (c1, c2, int(ang * 60000)))
        if fill is None:
            return '<a:noFill/>'
        a = '' if alpha is None else '<a:alpha val="%d"/>' % int(alpha * 1000)
        return '<a:solidFill><a:srgbClr val="%s">%s</a:srgbClr></a:solidFill>' % (fill, a)

    def _txbody(self, paras, pt, color, bold, algn, anchor, ins, lnsp, gap):
        l, t, r_, b = ins
        lang = 'ru-RU' if self.lang == 'ru' else 'uz-Latn-UZ'
        s = ('<p:txBody><a:bodyPr wrap="square" lIns="%d" tIns="%d" rIns="%d" bIns="%d" rtlCol="0" anchor="%s">'
             '<a:noAutofit/></a:bodyPr><a:lstStyle/>' % (emu(l), emu(t), emu(r_), emu(b), anchor))
        for k, p in enumerate(paras):
            ppt = p.get('pt') or pt
            pb = p['bold'] if p.get('bold') is not None else bold
            pc = p.get('color') or color
            al = p['algn'] or algn
            before = 0 if k == 0 else (p['before'] if p['before'] is not None else gap * ppt)
            self.pts.append((ppt, len(ptext(p))))
            if p['bullet']:
                q = '<a:p><a:pPr marL="%d" indent="%d" algn="%s">' % (emu(0.26), -emu(0.26), al)
            else:
                q = '<a:p><a:pPr marL="0" indent="0" algn="%s">' % al
            q += ('<a:lnSpc><a:spcPct val="%d"/></a:lnSpc><a:spcBef><a:spcPts val="%d"/></a:spcBef>'
                  '<a:spcAft><a:spcPts val="0"/></a:spcAft>' % (int(lnsp * 100000), int(before * 100)))
            if p['bullet']:
                q += ('<a:buClr><a:srgbClr val="%s"/></a:buClr><a:buFont typeface="Arial"/><a:buChar char="•"/>'
                      % (BRIGHT if pc == WHITE else GREEN))
            else:
                q += '<a:buNone/>'
            q += '</a:pPr>'
            for r in p['runs']:
                if not r['t']:
                    continue
                rb = r['b'] if r['b'] is not None else pb
                rc = r['c'] or pc
                attrs = 'lang="%s" sz="%d" b="%d" i="%d"' % (lang, int(round(ppt * 100)), 1 if rb else 0,
                                                             1 if r.get('i') else 0)
                tail = ''
                if r['link']:
                    attrs += ' u="sng"'
                    rc = GREEN
                    tail = '<a:hlinkClick r:id="%s"/>' % self.rel(R_HLINK, r['link'], ext=True)
                q += ('<a:r><a:rPr %s dirty="0"><a:solidFill><a:srgbClr val="%s"/></a:solidFill>'
                      '<a:latin typeface="+mn-lt"/><a:cs typeface="+mn-lt"/>%s</a:rPr><a:t>%s</a:t></a:r>'
                      % (attrs, rc, tail, esc(r['t'])))
            s += q + '<a:endParaRPr lang="%s" sz="%d" dirty="0"/></a:p>' % (lang, int(round(ppt * 100)))
        return s + '</p:txBody>'

    # --- фигуры ---
    def box(self, x, y, w, h, fill=None, alpha=None, line=None, lw=1.0, lalpha=None, r=None, geom=None,
            name=None, shadow=False, paras=None, pt=14, color=None, bold=False, algn='l', anchor='t',
            ins=(0.0, 0.0, 0.0, 0.0), click=None, hover=None, ph=None, grad=None, lnsp=1.0, gap=GAP, dash=None):
        sid = self.nid()
        name = name or 'Shape %d' % sid
        if geom is None:
            geom = 'roundRect' if r else 'rect'
        av = ''
        if geom == 'roundRect':
            adj = min(50000, int(round((r or 0.1) / min(w, h) * 100000)))
            av = '<a:gd name="adj" fmla="val %d"/>' % adj
        ln = '<a:ln><a:noFill/></a:ln>'
        if line:
            la = '' if lalpha is None else '<a:alpha val="%d"/>' % int(lalpha * 1000)
            dz = '<a:prstDash val="%s"/>' % dash if dash else ''
            ln = ('<a:ln w="%d"><a:solidFill><a:srgbClr val="%s">%s</a:srgbClr></a:solidFill>%s</a:ln>'
                  % (int(lw * 12700), line, la, dz))
        eff = ''
        if shadow:
            eff = ('<a:effectLst><a:outerShdw blurRad="317500" dist="76200" dir="5400000" algn="t" rotWithShape="0">'
                   '<a:srgbClr val="173F35"><a:alpha val="%d"/></a:srgbClr></a:outerShdw></a:effectLst>'
                   % (int((shadow if shadow is not True else 9) * 1000)))
        txbox = paras is not None and fill is None and not line and not grad and not ph
        nvpr = '<p:nvPr><p:ph type="%s"/></p:nvPr>' % ph if ph else '<p:nvPr/>'
        s = ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s">%s</p:cNvPr><p:cNvSpPr%s/>%s</p:nvSpPr>'
             '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
             '<a:prstGeom prst="%s"><a:avLst>%s</a:avLst></a:prstGeom>%s%s%s</p:spPr>'
             % (sid, esc(name), self._links(click, hover), ' txBox="1"' if txbox else '', nvpr,
                emu(x), emu(y), emu(w), emu(h), geom, av, self._fill(fill, alpha, grad), ln, eff))
        if paras is not None:
            s += self._txbody(paras, pt, color or self.fg, bold, algn, anchor, ins, lnsp, gap)
        s += '</p:sp>'
        self.sp.append(s)
        return sid

    def text(self, x, y, w, h, paras, pt=14, **kw):
        if isinstance(paras, str):
            paras = [P(paras)]
        return self.box(x, y, w, h, paras=paras, pt=pt, **kw)

    def pic(self, key, x, y, w, h, name=None, alpha=None, geom='rect', r=None, click=None, hover=None,
            shadow=False):
        sid = self.nid()
        fname = self.media[key]
        rid = self.rel(R_IMAGE, '../media/' + fname)
        am = '' if alpha is None else '<a:alphaModFix amt="%d"/>' % int(alpha * 1000)
        av = ''
        if geom == 'roundRect':
            av = '<a:gd name="adj" fmla="val %d"/>' % min(50000, int(round((r or 0.1) / min(w, h) * 100000)))
        eff = ''
        if shadow:
            eff = ('<a:effectLst><a:outerShdw blurRad="381000" dist="101600" dir="5400000" algn="t" rotWithShape="0">'
                   '<a:srgbClr val="173F35"><a:alpha val="18000"/></a:srgbClr></a:outerShdw></a:effectLst>')
        self.sp.append(
            '<p:pic><p:nvPicPr><p:cNvPr id="%d" name="%s" descr="">%s</p:cNvPr><p:cNvPicPr>'
            '<a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="%s">%s</a:blip><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="%s"><a:avLst>%s</a:avLst></a:prstGeom>%s</p:spPr></p:pic>'
            % (sid, esc(name or 'Picture %d' % sid), self._links(click, hover), rid, am,
               emu(x), emu(y), emu(w), emu(h), geom, av, eff))
        return sid

    # --- сборка XML ---
    def xml(self, tail, dur=1000, adv=None):
        """tail — исходные <p:custDataLst>/<p:extLst> слайда (привязки iSpring) без изменений."""
        advs = '' if adv is None else ' advClick="%s"' % adv
        trans = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
                 'xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main"><mc:Choice Requires="p159">'
                 '<p:transition spd="slow" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" '
                 'p14:dur="%d"%s><p159:morph option="byObject"/></p:transition></mc:Choice><mc:Fallback xmlns="">'
                 '<p:transition spd="slow"%s><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>'
                 % (dur, advs, advs))
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:sld %s><p:cSld><p:bg><p:bgPr>'
                '<a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree>'
                '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>'
                '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm>'
                '</p:grpSpPr>%s</p:spTree>%s</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>%s</p:sld>'
                % (NS, DARK if self.dark else BG, ''.join(self.sp), tail, trans))
