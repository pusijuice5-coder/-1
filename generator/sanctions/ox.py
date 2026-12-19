"""Мини-библиотека OOXML для пересборки слайдов курса в фирменном стиле Ipak Yuli Bank.

Слайд собирается из фигур и картинок с явными координатами (дюймы).
Объекты с именами «!!…» повторяются от слайда к слайду — по ним работает переход «Трансформация»
(Morph, шаблон «Градиентная трансформация»). Появление блоков внутри слайда — эффекты из шаблонов
«300 слайдов» и «We build Products»: плавный подъём (затухание + путь), масштаб, вылет, появление слева,
пульсация кнопки.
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
MX = 0.7                      # боковое поле
CW = W - 2 * MX               # ширина контента
NB = '\u00a0'                 # неразрывный пробел

# Цвета банка (ipakyulibank.uz, :root)
DARK, GREEN, BRIGHT = '173F35', '02691A', '4CEA4C'
BG, WHITE, SOFT, LINE = 'F9F9F9', 'FFFFFF', 'EDEFEE', 'DAE4DC'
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


# ---------- измерение текста (Manrope) ----------
_FONTS = {}
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
LH = 1.366        # высота строки Manrope в кеглях (ascent + descent = 2732 / 2000)
GAP = 0.5         # отступ между абзацами, в кеглях
LNSP = 0.92       # межстрочный интервал основного текста
LNSP_H = 0.86     # межстрочный интервал заголовков


def _font(bold):
    if bold not in _FONTS:
        path = os.path.join(FONT_DIR, 'Manrope-Bold.ttf' if bold else 'Manrope-Regular.ttf')
        _FONTS[bold] = ImageFont.truetype(path, 200) if (ImageFont and os.path.exists(path)) else None
    return _FONTS[bold]


def text_w(t, pt, bold=False):
    f = _font(bold)
    if f is None:
        return len(t) * pt * (0.60 if bold else 0.57) / 72
    return f.getlength(t) / 200 * pt / 72


def R(t, b=None, c=None, link=None, i=False, pt=None):
    return dict(t=t, b=b, c=c, link=link, i=i, pt=pt)


def P(runs, bullet=False, algn=None, before=None, pt=None, bold=None, color=None):
    if isinstance(runs, str):
        runs = [R(runs)]
    return dict(runs=runs, bullet=bullet, algn=algn, before=before, pt=pt, bold=bold, color=color)


def ptext(p):
    return ''.join(r['t'] for r in p['runs'])


def n_lines(p, pt, width, bold=False):
    """Число строк абзаца. Рвём только по обычному пробелу: неразрывный держит слова вместе."""
    pt = p.get('pt') or pt
    bold = p['bold'] if p.get('bold') is not None else bold
    x, n = 0.0, 1
    sp = text_w(' ', pt, bold)
    toks = []                                   # слова могут состоять из кусков разных прогонов
    for r in p['runs']:
        b = r['b'] if r['b'] is not None else bold
        rp = r.get('pt') or pt
        for tok in re.findall(r'[^ ]+| +', r['t']):
            if tok.startswith(' '):
                toks.append(None)
            elif toks and toks[-1] is not None:
                toks[-1] += text_w(tok, rp, b)
            else:
                toks.append(text_w(tok, rp, b))
    for w in toks:
        if w is None:
            x += sp
            continue
        if x + w > width and x > 0:
            n += 1
            x = 0.0
        x += w
    return n


def text_h(paras, pt, width, bold=False, lnsp=LNSP, gap=GAP):
    h = 0.0
    for k, p in enumerate(paras):
        ppt = max([p.get('pt') or pt] + [r.get('pt') or 0 for r in p['runs']])
        ind = 0.26 if p['bullet'] else 0.0
        h += n_lines(p, pt, width - ind, bold) * ppt * LH * lnsp / 72
        if k:
            h += (p['before'] if p['before'] is not None else gap * (p.get('pt') or pt)) / 72
    return h


def fit(paras, width, max_h, sizes, bold=False, lnsp=LNSP, gap=GAP):
    """Самый крупный кегль из sizes, при котором текст укладывается в max_h."""
    for s in sizes:
        if text_h(paras, s, width, bold, lnsp, gap) <= max_h:
            return s
    return sizes[-1]


def max_word(paras, pt, bold=False):
    """Ширина самого длинного неразрывного куска — чтобы не сузить колонку меньше слова."""
    m = 0.0
    for p in paras:
        for tok in re.findall(r'[^ ]+', ptext(p)):
            m = max(m, text_w(tok, p.get('pt') or pt, bold))
    return m


# ---------- слайд ----------
class Slide:
    def __init__(self, n, lang='ru', media=None):
        self.n, self.lang = n, lang
        self.sp, self.rels = [], []
        self._id, self._rid = 1, 100
        self.media = media if media is not None else {}
        self.pts = []             # (кегль, длина абзаца) — для контроля мелкого текста
        self.kind = {}            # id фигуры → ('sp'|'pic', есть ли заливка/контур)
        self.fx_list = []         # (эффект, id, задержка мс)
        self.form_rect = None     # прямоугольник тёмной формы — по нему шапка выбирает цвета
        self._shape_link = None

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

    def on_form(self, x, y):
        if not self.form_rect:
            return False
        fx, fy, fw, fh = self.form_rect
        return fx <= x <= fx + fw and fy <= y <= fy + fh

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
            stops, ang = grad
            gs = ''.join('<a:gs pos="%d"><a:srgbClr val="%s"/></a:gs>' % (int(p * 1000), c) for p, c in stops)
            return ('<a:gradFill rotWithShape="1"><a:gsLst>%s</a:gsLst><a:lin ang="%d" scaled="0"/></a:gradFill>'
                    % (gs, int(ang * 60000)))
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
                rp = r.get('pt') or ppt
                attrs = 'lang="%s" sz="%d" b="%d" i="%d"' % (lang, int(round(rp * 100)), 1 if rb else 0,
                                                             1 if r.get('i') else 0)
                tail = ''
                if r['link'] and pc == WHITE:
                    # Ссылка на тёмной форме. Цвет гиперссылки PowerPoint берёт из темы (тёмно-зелёный),
                    # на тёмном он не читается — поэтому текст просто подчёркнут ярким, а ссылку несёт вся надпись.
                    attrs += ' u="sng"'
                    rc = BRIGHT
                    assert self._shape_link in (None, r['link']), 'две разные ссылки в одной тёмной надписи'
                    self._shape_link = r['link']
                elif r['link']:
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
            name=None, shadow=False, paras=None, pt=14, color=DARK, bold=False, algn='l', anchor='t',
            ins=(0.0, 0.0, 0.0, 0.0), click=None, hover=None, ph=None, grad=None, lnsp=None, gap=GAP, dash=None,
            rot=None):
        sid = self.nid()
        name = name or 'Shape %d' % sid
        if geom is None:
            geom = 'roundRect' if r is not None else 'rect'
        av = ''
        if geom == 'roundRect':
            adj = min(50000, int(round((r or 0.0) / min(w, h) * 100000)))
            av = '<a:gd name="adj" fmla="val %d"/>' % adj
        ln = '<a:ln><a:noFill/></a:ln>'
        if line:
            la = '' if lalpha is None else '<a:alpha val="%d"/>' % int(lalpha * 1000)
            dz = '<a:prstDash val="%s"/>' % dash if dash else ''
            ln = ('<a:ln w="%d"><a:solidFill><a:srgbClr val="%s">%s</a:srgbClr></a:solidFill>%s</a:ln>'
                  % (int(lw * 12700), line, la, dz))
        eff = ''
        if shadow:
            eff = ('<a:effectLst><a:outerShdw blurRad="381000" dist="114300" dir="5400000" algn="t" rotWithShape="0">'
                   '<a:srgbClr val="173F35"><a:alpha val="%d"/></a:srgbClr></a:outerShdw></a:effectLst>'
                   % (int((shadow if shadow is not True else 12) * 1000)))
        txbox = paras is not None and fill is None and not line and not grad and not ph
        self._shape_link, tx = None, ''
        if paras is not None:
            tx = self._txbody(paras, pt, color, bold, algn, anchor, ins,
                              (LNSP_H if bold else LNSP) if lnsp is None else lnsp, gap)
            if self._shape_link and click is None and hover is None:
                click = self._shape_link
        nvpr = '<p:nvPr><p:ph type="%s"/></p:nvPr>' % ph if ph else '<p:nvPr/>'
        rt = ' rot="%d"' % int(rot * 60000) if rot else ''
        s = ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s">%s</p:cNvPr><p:cNvSpPr%s/>%s</p:nvSpPr>'
             '<p:spPr><a:xfrm%s><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
             '<a:prstGeom prst="%s"><a:avLst>%s</a:avLst></a:prstGeom>%s%s%s</p:spPr>'
             % (sid, esc(name), self._links(click, hover), ' txBox="1"' if txbox else '', nvpr, rt,
                emu(x), emu(y), emu(w), emu(h), geom, av, self._fill(fill, alpha, grad), ln, eff))
        s += tx + '</p:sp>'
        self.sp.append(s)
        self.kind[sid] = ('sp', bool(fill or grad or line))
        return sid

    def text(self, x, y, w, h, paras, pt=14, **kw):
        if isinstance(paras, str):
            paras = [P(paras)]
        return self.box(x, y, w, h, paras=paras, pt=pt, **kw)

    def line(self, x1, y1, x2, y2, color=DARK, lw=1.5, head=False, name=None, alpha=None, dash=None):
        """Прямая линия (со стрелкой на конце при head=True)."""
        sid = self.nid()
        x, y, w, h = min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1)
        flip = (' flipH="1"' if x2 < x1 else '') + (' flipV="1"' if y2 < y1 else '')
        a = '' if alpha is None else '<a:alpha val="%d"/>' % int(alpha * 1000)
        dz = '<a:prstDash val="%s"/>' % dash if dash else ''
        he = '<a:tailEnd type="triangle" w="med" len="med"/>' if head else ''
        self.sp.append(
            '<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="%d" name="%s"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
            '<p:spPr><a:xfrm%s><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="%d" cap="rnd"><a:solidFill>'
            '<a:srgbClr val="%s">%s</a:srgbClr></a:solidFill>%s<a:round/>%s</a:ln></p:spPr></p:cxnSp>'
            % (sid, esc(name or 'Line %d' % sid), flip, emu(x), emu(y), emu(w), emu(h), int(lw * 12700),
               color, a, dz, he))
        self.kind[sid] = ('cxn', True)
        return sid

    def pic(self, key, x, y, w, h, name=None, alpha=None, geom='rect', r=None, click=None, hover=None,
            shadow=False, crop=None, rot=None):
        """crop=(l, t, r, b) — доли исходной картинки, срезаемые с каждой стороны."""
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
                   '<a:srgbClr val="173F35"><a:alpha val="22000"/></a:srgbClr></a:outerShdw></a:effectLst>')
        src = ''
        if crop:
            src = '<a:srcRect l="%d" t="%d" r="%d" b="%d"/>' % tuple(int(round(c * 100000)) for c in crop)
        rt = ' rot="%d"' % int(rot * 60000) if rot else ''
        self.sp.append(
            '<p:pic><p:nvPicPr><p:cNvPr id="%d" name="%s" descr="">%s</p:cNvPr><p:cNvPicPr>'
            '<a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="%s">%s</a:blip>%s<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            '<p:spPr><a:xfrm%s><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="%s"><a:avLst>%s</a:avLst></a:prstGeom>%s</p:spPr></p:pic>'
            % (sid, esc(name or 'Picture %d' % sid), self._links(click, hover), rid, am, src, rt,
               emu(x), emu(y), emu(w), emu(h), geom, av, eff))
        self.kind[sid] = ('pic', False)
        return sid

    # --- анимация появления (эффекты из шаблонов) ---
    def fx(self, effect, ids, delay=0):
        """effect: rise | shift_r | shift_l | fade | zoom | wipe | wipe_up | wipe_down | fly_r | fly_l | fly_b |
        pulse. ids — id или список id."""
        if isinstance(ids, int):
            ids = [ids]
        for i in ids:
            if i is not None:
                self.fx_list.append((effect, i, int(delay)))

    def _timing(self):
        if not self.fx_list:
            return ''
        cid = [4]
        grp = {}
        bld = []

        def nxt():
            cid[0] += 1
            return cid[0]

        def gattr(sid):
            if self.kind[sid][0] != 'sp':
                return ''
            g = grp.get(sid, 0)
            grp[sid] = g + 1
            bld.append('<p:bldP spid="%d" grpId="%d"%s/>' % (sid, g, ' animBg="1"' if self.kind[sid][1] else ''))
            return ' grpId="%d"' % g

        def tgt(sid):
            return '<p:tgtEl><p:spTgt spid="%d"/></p:tgtEl>' % sid

        def vis(sid):
            return ('<p:set><p:cBhvr><p:cTn id="%d" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/>'
                    '</p:stCondLst></p:cTn>%s<p:attrNameLst><p:attrName>style.visibility</p:attrName>'
                    '</p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>' % (nxt(), tgt(sid)))

        def node(pid, cls, sub, sid, delay, inner, extra=''):
            a = nxt()
            return ('<p:par><p:cTn id="%d" presetID="%d" presetClass="%s" presetSubtype="%d"%s fill="hold"%s '
                    'nodeType="withEffect"><p:stCondLst><p:cond delay="%d"/></p:stCondLst><p:childTnLst>%s'
                    '</p:childTnLst></p:cTn></p:par>' % (a, pid, cls, sub, extra, gattr(sid), delay, inner(sid)))

        def fade(sid, dur=500):
            return vis(sid) + ('<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="%d" dur="%d"/>%s'
                               '</p:cBhvr></p:animEffect>' % (nxt(), dur, tgt(sid)))

        def path(dx, dy):
            def f(sid):
                return ('<p:animMotion origin="layout" path="M 0 0 L %.5f %.5f " pathEditMode="relative" rAng="0" '
                        'ptsTypes="AA"><p:cBhvr><p:cTn id="%d" dur="1000" spd="-100000" fill="hold"/>%s'
                        '<p:attrNameLst><p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName>'
                        '</p:attrNameLst></p:cBhvr><p:rCtr x="%d" y="%d"/></p:animMotion>'
                        % (dx, dy, nxt(), tgt(sid), int(dx * 50000), int(dy * 50000)))
            return f

        def zoom(sid):
            out = vis(sid)
            for at in ('ppt_w', 'ppt_h'):
                out += ('<p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="%d" dur="500" fill="hold"/>%s'
                        '<p:attrNameLst><p:attrName>%s</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>'
                        '<p:tav tm="0"><p:val><p:fltVal val="0"/></p:val></p:tav><p:tav tm="100000"><p:val>'
                        '<p:strVal val="#%s"/></p:val></p:tav></p:tavLst></p:anim>' % (nxt(), tgt(sid), at, at))
            return out + ('<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="%d" dur="500"/>%s'
                          '</p:cBhvr></p:animEffect>' % (nxt(), tgt(sid)))

        def wipe(direction):
            def f(sid):
                return vis(sid) + ('<p:animEffect transition="in" filter="wipe(%s)"><p:cBhvr><p:cTn id="%d" '
                                   'dur="750"/>%s</p:cBhvr></p:animEffect>' % (direction, nxt(), tgt(sid)))
            return f

        def fly(x0, y0):
            def f(sid):
                out = vis(sid)
                for at, v0 in (('ppt_x', x0), ('ppt_y', y0)):
                    out += ('<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="%d" '
                            'dur="900" fill="hold"/>%s<p:attrNameLst><p:attrName>%s</p:attrName></p:attrNameLst>'
                            '</p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="%s"/></p:val></p:tav>'
                            '<p:tav tm="100000"><p:val><p:strVal val="#%s"/></p:val></p:tav></p:tavLst></p:anim>'
                            % (nxt(), tgt(sid), at, v0, at))
                return out
            return f

        def pulse(sid):
            return ('<p:animScale><p:cBhvr><p:cTn id="%d" dur="1200" fill="hold"/>%s</p:cBhvr>'
                    '<p:by x="106000" y="106000"/></p:animScale>' % (nxt(), tgt(sid)))

        nodes = ''
        for effect, sid, delay in self.fx_list:
            if effect == 'rise':            # «300 слайдов»: затухание + путь снизу на место
                nodes += node(10, 'entr', 0, sid, delay, fade)
                nodes += node(63, 'path', 0, sid, delay, path(0, 0.11), ' accel="14000" decel="86000"')
            elif effect in ('shift_r', 'shift_l'):   # то же, но путь горизонтальный: блок приезжает сбоку
                nodes += node(10, 'entr', 0, sid, delay, fade)
                nodes += node(63, 'path', 0, sid, delay, path(0.09 if effect == 'shift_r' else -0.09, 0),
                              ' accel="14000" decel="86000"')
            elif effect == 'fade':
                nodes += node(10, 'entr', 0, sid, delay, fade)
            elif effect == 'zoom':          # «We build Products»: масштабирование
                nodes += node(53, 'entr', 16, sid, delay, zoom)
            elif effect == 'wipe':          # появление слева направо
                nodes += node(22, 'entr', 8, sid, delay, wipe('left'))
            elif effect == 'wipe_up':       # сверху вниз
                nodes += node(22, 'entr', 1, sid, delay, wipe('up'))
            elif effect == 'wipe_down':     # снизу вверх
                nodes += node(22, 'entr', 4, sid, delay, wipe('down'))
            elif effect == 'fly_r':         # вылет справа
                nodes += node(2, 'entr', 2, sid, delay, fly('1+#ppt_w/2', '#ppt_y'), ' decel="100000"')
            elif effect == 'fly_l':
                nodes += node(2, 'entr', 8, sid, delay, fly('0-#ppt_w/2', '#ppt_y'), ' decel="100000"')
            elif effect == 'fly_b':
                nodes += node(2, 'entr', 4, sid, delay, fly('#ppt_x', '1+#ppt_h/2'), ' decel="100000"')
            elif effect == 'pulse':         # «300 слайдов»: плавная пульсация (увеличение — возврат), три раза
                nodes += node(6, 'emph', 0, sid, delay, pulse, ' repeatCount="3000" autoRev="1"')
            else:
                raise ValueError(effect)
        return ('<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
                '<p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
                '<p:childTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
                '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst><p:par>'
                '<p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>%s'
                '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
                '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>'
                '</p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl>'
                '</p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>%s</p:timing>'
                % (nodes, '<p:bldLst>%s</p:bldLst>' % ''.join(bld) if bld else ''))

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
                '</p:grpSpPr>%s</p:spTree>%s</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>%s%s</p:sld>'
                % (NS, BG, ''.join(self.sp), tail, trans, self._timing()))
