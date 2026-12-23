# -*- coding: utf-8 -*-
"""Собирает сертификат-благодарность Учебного центра Ipak Yuli Bank (A4, альбомный).

Фон, узор из «нитей», логотип и заголовок в кривых лежат в макетах (Вид → Образец
слайдов), на слайдах — только редактируемый текст: имя, текст благодарности, подпись.

    python3 build_cert.py [out.pptx]

Заголовки в кривых берутся из headlines.json (см. make_headlines.py).
"""
import json, math, os, re, sys, zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
MM = 36000                       # EMU в миллиметре
PT = 12700                       # EMU в пункте
SW, SH = 10693400, 7562850       # размер листа исходного файла (A4 альбомный)
W, H = SW / MM, SH / MM          # 297.04 x 210.08 мм

# ---- фирменные цвета (логотип и сайт банка) ----
GREEN = "02691A"     # тёмно-зелёный логотипа
LIME = "4CEA4C"      # салатовый логотипа
INK = "173F35"       # текст на светлом
MINT = "DEECDD"      # светлый зелёный фон
SAGE = "C1DFC4"
WHITE = "FFFFFF"
FONT = "Arial"       # живой текст: есть на любом компьютере, близок к Suisse Intl

# ---- сетка, мм ----
ML = 20.0                        # левое поле
COL_R = 184.0                    # правая граница текстовой колонки
PANEL_L = 200.0                  # левая граница узора
EDGE = 10.0                      # отступ карточки от края листа


Q = {'"': "&quot;"}


def emu(v_mm):
    return int(round(v_mm * MM))


# ------------------------------------------------------------------ геометрия
class Geom:
    """Набор контуров в миллиметрах -> одна фигура custGeom."""

    def __init__(self):
        self.paths = []          # каждый path — список команд ('M',x,y) ('L',..) ('Q',..) ('C',..) ('Z',)

    def add(self, cmds):
        if cmds:
            self.paths.append(cmds)

    def bbox(self):
        xs, ys = [], []
        for p in self.paths:
            for c in p:
                v = c[1:]
                xs += v[0::2]
                ys += v[1::2]
        return min(xs), min(ys), max(xs), max(ys)

    def xml(self, sid, name, fill, alpha=None):
        x0, y0, x1, y1 = self.bbox()
        k = 1000.0                                   # единица контура — микрон
        w, h = max(1, int(round((x1 - x0) * k))), max(1, int(round((y1 - y0) * k)))

        def pt(x, y):
            return '<a:pt x="%d" y="%d"/>' % (round((x - x0) * k), round((y - y0) * k))

        out = []
        for p in self.paths:
            s = ['<a:path w="%d" h="%d">' % (w, h)]
            for c in p:
                t = c[0]
                if t == "M":
                    s.append("<a:moveTo>%s</a:moveTo>" % pt(c[1], c[2]))
                elif t == "L":
                    s.append("<a:lnTo>%s</a:lnTo>" % pt(c[1], c[2]))
                elif t == "Q":
                    s.append("<a:quadBezTo>%s%s</a:quadBezTo>" % (pt(c[1], c[2]), pt(c[3], c[4])))
                elif t == "C":
                    s.append("<a:cubicBezTo>%s%s%s</a:cubicBezTo>" % (pt(c[1], c[2]), pt(c[3], c[4]), pt(c[5], c[6])))
                else:
                    s.append("<a:close/>")
            s.append("</a:path>")
            out.append("".join(s))
        clr = '<a:srgbClr val="%s"/>' % fill if alpha is None else \
              '<a:srgbClr val="%s"><a:alpha val="%d"/></a:srgbClr>' % (fill, alpha * 1000)
        return (
            '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
            '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
            "<a:pathLst>%s</a:pathLst></a:custGeom><a:solidFill>%s</a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>"
            '<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"/><a:lstStyle/><a:p><a:endParaRPr lang="ru-RU"/></a:p></p:txBody></p:sp>'
            % (sid, escape(name, {'"': "&quot;"}), emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0), "".join(out), clr)
        )


# ------------------------------------------------------------------ логотип
def _svg_cmds(d, sx, ox, oy):
    """Абсолютные M L H V C Z из SVG -> команды в мм."""
    toks = re.findall(r"[MLHVCZ]|-?\d*\.?\d+(?:[eE][-+]?\d+)?", d)
    i, cmd, x, y, out = 0, None, 0.0, 0.0, []

    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v

    while i < len(toks):
        if toks[i] in "MLHVCZ":
            cmd = toks[i]; i += 1
            if cmd == "Z":
                out.append(("Z",)); continue
        if cmd == "M":
            x, y = num(), num(); out.append(("M", ox + x * sx, oy + y * sx)); cmd = "L"
        elif cmd == "L":
            x, y = num(), num(); out.append(("L", ox + x * sx, oy + y * sx))
        elif cmd == "H":
            x = num(); out.append(("L", ox + x * sx, oy + y * sx))
        elif cmd == "V":
            y = num(); out.append(("L", ox + x * sx, oy + y * sx))
        elif cmd == "C":
            a = [num() for _ in range(6)]; x, y = a[4], a[5]
            out.append(("C",) + tuple((ox if k % 2 == 0 else oy) + v * sx for k, v in enumerate(a)))
    return out


def logo(ids, x, y, h, dark_bg=False):
    """Официальный логотип с сайта банка, высота h мм. На тёмном фоне «ipak yuli» — белым."""
    svg = open(os.path.join(HERE, "iyb_logo_v2.svg"), encoding="utf-8").read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    sx = h / vb[3]
    groups = {}
    for d, fill in re.findall(r'<path d="([^"]+)" fill="#([0-9A-Fa-f]{6})"', svg):
        groups.setdefault(fill.upper(), Geom()).add(_svg_cmds(d, sx, x, y))
    parts = []
    for fill, g in groups.items():
        color = WHITE if (dark_bg and fill == GREEN) else fill
        parts.append(g.xml(ids(), "Логотип: " + ("знак и bank" if fill == LIME else "ipak yuli"), color))
    return group(ids(), "Логотип Ipak Yuli Bank", parts, x, y, vb[2] * sx, h, descr="Логотип Ipak Yuli Bank"), vb[2] * sx


def group(sid, name, parts, x, y, w, h, descr=""):
    return (
        '<p:grpSp><p:nvGrpSpPr><p:cNvPr id="%d" name="%s" descr="%s"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr>'
        '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/><a:chOff x="%d" y="%d"/><a:chExt cx="%d" cy="%d"/></a:xfrm>'
        "</p:grpSpPr>%s</p:grpSp>"
        % (sid, escape(name, Q), escape(descr, Q), emu(x), emu(y), emu(w), emu(h), emu(x), emu(y), emu(w), emu(h),
           "".join(parts))
    )


# ------------------------------------------------------------------ заголовок в кривых
HL = json.load(open(os.path.join(HERE, "headlines.json"), encoding="utf-8"))


def headline(ids, key, x, cap_top, size_pt, color, accent=None, accent_words=(), lead=1.12):
    """Заголовок фирменным шрифтом (кривые). accent_words красятся цветом accent.
    Возвращает (xml, нижняя граница по базовой линии последней строки, ширина)."""
    meta = HL["meta"]
    u = size_pt / meta["upm"] * PT / MM              # мм на единицу шрифта
    base = cap_top + meta["cap"] * u
    step = size_pt * lead * PT / MM
    by_color, wmax = {}, 0.0
    for li, line in enumerate(HL[key]):
        text = line["text"]
        hot = set()
        for wd in accent_words:
            k = text.find(wd)
            if k >= 0:
                hot.update(range(k, k + len(wd)))
        yb = base + li * step
        for g in line["glyphs"]:
            col = accent if (accent and g["ci"] in hot) else color
            cmds = []
            for c in g["cmds"]:
                if c[0] == "Z":
                    cmds.append(("Z",))
                else:
                    v = c[1:]
                    cmds.append((c[0],) + tuple(
                        (x + v[k] * u) if k % 2 == 0 else (yb - v[k] * u) for k in range(len(v))))
            by_color.setdefault(col, Geom()).add(cmds)
        wmax = max(wmax, line["adv"] * u)
    last = base + (len(HL[key]) - 1) * step
    parts, boxes = [], []
    for col, g in by_color.items():
        parts.append(g.xml(ids(), "Заголовок: контуры", col))
        boxes.append(g.bbox())
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    title = " ".join(l["text"] for l in HL[key])
    return group(ids(), "Заголовок (кривые)", parts, x0, y0, x1 - x0, y1 - y0, descr=title), last, wmax


# ------------------------------------------------------------------ узор из нитей
def _sstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def arch(u, v):
    """Толщина нити 0..1: тонкая сверху, плотная под аркой — как в знаке логотипа, только крупно."""
    c = 0.27 + 0.40 * (abs(u - 0.5) * 2) ** 1.35
    return _sstep((v - c) / 0.17 + 0.5)


def _lens(t):
    t = abs(t)
    return 0.0 if t >= 1 else (math.cos(math.pi * t) + 1) / 2


def ribbon(u, v):
    """Лента шёлка, поднимается слева направо, с двумя тонкими отголосками."""
    c = 0.80 - 0.62 * u + 0.07 * math.sin(2 * math.pi * u * 1.3)
    return max(_lens((v - c) / 0.20), 0.45 * _lens((v - c + 0.30) / 0.16), 0.45 * _lens((v - c - 0.30) / 0.16))


def threads(x0, y0, x1, y1, pitch=2.3, wmin=0.26, wmax=1.40, field=ribbon, radius=0.0, step=1.0, side=0.0):
    """Вертикальные нити переменной толщины в прямоугольнике (мм).
    radius скругляет углы области, side — минимальный отступ крайних нитей от её боков."""
    g = Geom()
    w, h = x1 - x0, y1 - y0
    n = int((w - 2 * side - wmax) // pitch) + 1
    left = x0 + (w - (n - 1) * pitch) / 2
    for i in range(n):
        x = left + i * pitch
        u = (x - x0) / w
        ya, yb = y0, y1
        if radius:
            d = min(x - wmin / 2 - x0, x1 - (x + wmin / 2))        # до ближнего бока области
            if d < radius:
                cut = radius - math.sqrt(max(0.0, radius * radius - (radius - d) ** 2))
                ya, yb = y0 + cut, y1 - cut
        k = max(2, int(round((yb - ya) / step)))
        L, R = [], []
        for j in range(k + 1):
            y = ya + (yb - ya) * j / k
            hw = (wmin + (wmax - wmin) * field(u, (y - y0) / h)) / 2
            L.append((x - hw, y)); R.append((x + hw, y))
        pts = L + R[::-1]
        g.add([("M",) + pts[0]] + [("L",) + p for p in pts[1:]] + [("Z",)])
    return g


# ------------------------------------------------------------------ простые фигуры и текст
def rect(sid, name, x, y, w, h, fill, radius=0.0):
    if radius:
        adj = int(round(radius / min(w, h) * 100000))
        geom = '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val %d"/></a:avLst></a:prstGeom>' % adj
    else:
        geom = '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    return (
        '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
        '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>%s'
        '<a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>'
        '<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"/><a:lstStyle/><a:p><a:endParaRPr lang="ru-RU"/></a:p></p:txBody></p:sp>'
        % (sid, escape(name), emu(x), emu(y), emu(w), emu(h), geom, fill)
    )


def line(sid, name, x, y, w, color, weight_pt=0.75):
    return (
        '<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="%d" name="%s"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>'
        '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="0"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        '<a:ln w="%d" cap="flat"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:ln></p:spPr></p:cxnSp>'
        % (sid, escape(name), emu(x), emu(y), emu(w), int(weight_pt * PT), color)
    )


def text(sid, name, x, y, w, h, paras, lang, anchor="t", fit=False):
    """paras: список абзацев; абзац — dict(runs=[(text, {sz,b,color,spc})], lnsp=%, after=pt)."""
    ps = []
    for p in paras:
        ppr = '<a:pPr algn="%s">' % p.get("algn", "l")
        if p.get("lnsp"):
            ppr += '<a:lnSpc><a:spcPct val="%d"/></a:lnSpc>' % (p["lnsp"] * 1000)
        if p.get("after"):
            ppr += '<a:spcAft><a:spcPts val="%d"/></a:spcAft>' % (p["after"] * 100)
        ppr += "</a:pPr>"
        rs = []
        for t, o in p["runs"]:
            if t == "\n":
                rs.append("<a:br/>")
                continue
            rs.append(
                '<a:r><a:rPr lang="%s" sz="%d" b="%d" i="0"%s dirty="0"><a:solidFill><a:srgbClr val="%s"/></a:solidFill>'
                '<a:latin typeface="%s"/><a:cs typeface="%s"/></a:rPr><a:t>%s</a:t></a:r>'
                % (lang, round(o["sz"] * 100), 1 if o.get("b") else 0,
                   ' spc="%d"' % o["spc"] if o.get("spc") else "", o["color"], FONT, FONT, escape(t))
            )
        ps.append("<a:p>%s%s</a:p>" % (ppr, "".join(rs)))
    auto = "<a:normAutofit/>" if fit else "<a:noAutofit/>"
    return (
        '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>'
        '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
        '<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="%s">%s</a:bodyPr><a:lstStyle/>%s</p:txBody></p:sp>'
        % (sid, escape(name), emu(x), emu(y), emu(w), emu(h), anchor, auto, "".join(ps))
    )


# ------------------------------------------------------------------ содержание
TEXTS = {
    "uz": {
        "lang": "uz-Latn-UZ",
        "eyebrow": "TASHAKKURNOMA  ·  2026",
        "accent": ("rahmat!",),
        "name": "[Ism Familiya]",
        "body": "Sizga o‘rganishga va bilim ulashishga intilishingiz, samimiy yordamingiz hamda jamoaviy "
                "hamkorlikni mustahkamlashga qo‘shayotgan qimmatli hissangiz uchun chuqur minnatdorlik bildiramiz!",
        "post": "Xodimlar bilan ishlash\ndepartamenti boshlig‘i",
        "signer": "[I. Familiya]",
        "layout": "O‘zbekcha",
    },
    "ru": {
        "lang": "ru-RU",
        "eyebrow": "БЛАГОДАРНОСТЬ  ·  2026",
        "accent": ("Спасибо,",),
        "name": "[Имя Фамилия]",
        "body": "Выражаем Вам искреннюю благодарность за стремление учиться и делиться знаниями, отзывчивость "
                "и поддержку коллег. Ваше неравнодушие и инициативность — пример настоящего командного духа!",
        "post": "Начальник департамента\nпо работе с персоналом",
        "signer": "[И. О. Фамилия]",
        "layout": "Русский",
    },
}

_LIGHT = dict(bg=WHITE, head=GREEN, head_accent=GREEN, eyebrow=GREEN, name=INK, body=INK, muted=INK,
              rule=INK, logo_dark=False)
THEMES = {
    # светлая: мало заливки, спокойно печатается на офисном принтере
    "mint": dict(_LIGHT, card=MINT, thread=GREEN, title="светлая, для печати"),
    # яркая: цвета логотипа, для цветной печати
    "card": dict(_LIGHT, card=GREEN, thread=LIME, title="яркая"),
    # тёмная: для рассылки в мессенджерах и почте
    "dark": dict(bg=GREEN, head=WHITE, head_accent=LIME, eyebrow=LIME, name=LIME, body=WHITE, muted=MINT,
                 rule=SAGE, logo_dark=True, card=None, thread=LIME, title="тёмная, для экрана"),
}

HEAD_PT = 40.0
TOP = {3: 50.0, 2: 56.0}         # верх надзаголовка: для 3 и для 2 строк заголовка


def fit_pt(s, box_mm, sz, floor=12.0):
    """Кегль, при котором строка s (Arial Bold) помещается в box_mm: PowerPoint сам пересчитывает
    автоподбор только при правке текста, поэтому для готовых имён считаем заранее."""
    try:
        from PIL import ImageFont
        em = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 1000).getlength(s) / 1000.0
    except Exception:
        em = 0.62 * len(s)                       # грубая оценка, если шрифта с метриками Arial нет
    if em <= 0:
        return sz
    return max(floor, min(sz, math.floor(box_mm * MM / PT / em * 0.98 * 2) / 2))


class Ids:
    def __init__(self):
        self.n = 1

    def __call__(self):
        self.n += 1
        return self.n


def layout_xml(theme, key):
    """Неизменяемая часть: фон, узор, логотип, заголовок в кривых."""
    th, tx, ids, sp = THEMES[theme], TEXTS[key], Ids(), []
    if th["card"]:
        sp.append(rect(ids(), "Карточка", PANEL_L, EDGE, W - EDGE - PANEL_L, H - 2 * EDGE, th["card"], radius=6))
        g = threads(PANEL_L, EDGE, W - EDGE, H - EDGE, field=th.get("field", ribbon), radius=6, side=1.6)
    else:
        g = threads(PANEL_L, 0, W + 0.6, H, field=th.get("field", ribbon))
    sp.append(g.xml(ids(), "Узор: нити", th["thread"]))
    lg, _ = logo(ids, ML, 17.0, 12.0, dark_bg=th["logo_dark"])
    sp.append(lg)
    top = TOP[len(HL[key])]
    hd, _, _ = headline(ids, key, ML, top + 10.5, HEAD_PT, th["head"], th["head_accent"], tx["accent"])
    sp.append(hd)
    name = "Благодарность — %s — %s" % (th["title"], tx["layout"])
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" preserve="1" userDrawn="1">'
        '<p:cSld name="%s"><p:bg><p:bgPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
        '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr>'
        '<a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        "%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>"
        % (escape(name), th["bg"], "".join(sp))
    )


def slide_xml(theme, key, name=None):
    """Редактируемая часть: надзаголовок, имя, текст, подпись."""
    th, tx, ids, sp = THEMES[theme], TEXTS[key], Ids(), []
    lang, colw = tx["lang"], COL_R - ML
    nlines = len(HL[key])
    top = TOP[nlines]
    step = HEAD_PT * 1.12 * PT / MM
    head_bottom = top + 10.5 + HL["meta"]["cap"] * HEAD_PT / HL["meta"]["upm"] * PT / MM + (nlines - 1) * step

    sp.append(text(ids(), "Надзаголовок", ML, top, colw, 5.0, [
        dict(runs=[(tx["eyebrow"], dict(sz=10.5, b=True, color=th["eyebrow"], spc=160))])], lang))
    y_name = head_bottom + 12.0
    name, name_w = name or tx["name"], PANEL_L - 8.0 - ML
    sp.append(text(ids(), "Имя", ML, y_name, name_w, 11.5, [
        dict(runs=[(name, dict(sz=fit_pt(name, name_w, 24), b=True, color=th["name"]))])], lang, anchor="ctr", fit=True))
    sp.append(text(ids(), "Текст благодарности", ML, y_name + 15.5, colw - 6, 22.0, [
        dict(runs=[(tx["body"], dict(sz=13, color=th["body"]))], lnsp=128)], lang))

    # подпись: должность — линия для подписи — фамилия
    ys = H - 20.0 - 11.0
    post = []
    for k, part in enumerate(tx["post"].split("\n")):
        post += ([("\n", {})] if k else []) + [(part, dict(sz=10, color=th["muted"]))]
    sp.append(text(ids(), "Должность", ML, ys, 60.0, 11.0, [dict(runs=post, lnsp=120)], lang, anchor="b"))
    sp.append(line(ids(), "Линия для подписи", ML + 66.0, ys + 10.6, 46.0, th["rule"]))
    sp.append(text(ids(), "Подписант", ML + 118.0, ys, colw - 118.0, 11.0, [
        dict(runs=[(tx["signer"], dict(sz=10, b=True, color=th["body"]))], lnsp=120)], lang, anchor="b"))
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr>'
        '<a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        "%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>" % "".join(sp)
    )


# ------------------------------------------------------------------ пакет
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
HDR = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def rels(items):
    return HDR + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % "".join(
        '<Relationship Id="rId%d" Type="%s" Target="%s"/>' % (i + 1, t if t.startswith("http") else REL + t, tgt)
        for i, (t, tgt) in enumerate(items))


def theme_xml():
    fonts = '<a:latin typeface="%s"/><a:ea typeface=""/><a:cs typeface="%s"/>' % (FONT, FONT)
    c = lambda tag, v: "<a:%s><a:srgbClr val=\"%s\"/></a:%s>" % (tag, v, tag)
    fill3 = ('<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3)
    ln3 = "".join('<a:ln w="%d" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
                  '<a:prstDash val="solid"/></a:ln>' % w for w in (6350, 12700, 19050))
    return (
        HDR + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Ipak Yuli Bank — сертификат">'
        '<a:themeElements><a:clrScheme name="Ipak Yuli Bank">'
        + c("dk1", INK) + c("lt1", WHITE) + c("dk2", GREEN) + c("lt2", MINT) + c("accent1", LIME) + c("accent2", GREEN)
        + c("accent3", INK) + c("accent4", SAGE) + c("accent5", MINT) + c("accent6", "EDEFEE") + c("hlink", GREEN)
        + c("folHlink", INK) +
        '</a:clrScheme><a:fontScheme name="Ipak Yuli Bank"><a:majorFont>%s</a:majorFont><a:minorFont>%s</a:minorFont></a:fontScheme>'
        '<a:fmtScheme name="Office"><a:fillStyleLst>%s</a:fillStyleLst><a:lnStyleLst>%s</a:lnStyleLst>'
        "<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle>"
        "<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst>%s</a:bgFillStyleLst></a:fmtScheme>"
        "</a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>" % (fonts, fonts, fill3, ln3, fill3)
    )


def master_xml(n_layouts):
    lvl = "".join(
        '<a:lvl%dpPr marL="%d" algn="l" defTabSz="914400" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1">'
        '<a:defRPr sz="1300" kern="1200"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill>'
        '<a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/><a:cs typeface="+mn-cs"/></a:defRPr></a:lvl%dpPr>'
        % (i, (i - 1) * 457200, i) for i in range(1, 10))
    return (
        HDR + "<p:sldMaster %s><p:cSld><p:bg><p:bgPr><a:solidFill><a:schemeClr val=\"bg1\"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>"
        '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr>'
        '<a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        "</p:spTree></p:cSld>"
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" '
        'accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        "<p:sldLayoutIdLst>%s</p:sldLayoutIdLst>"
        "<p:txStyles><p:titleStyle>%s</p:titleStyle><p:bodyStyle>%s</p:bodyStyle><p:otherStyle>%s</p:otherStyle></p:txStyles>"
        "</p:sldMaster>"
        % (NS, "".join('<p:sldLayoutId id="%d" r:id="rId%d"/>' % (2147483649 + i, i + 1) for i in range(n_layouts)),
           lvl, lvl, lvl)
    )


def build(out, slides=None):
    """slides: список (тема, язык, имя или None). По умолчанию — шесть образцов: три темы на двух языках."""
    slides = slides or [(t, k, None) for t in THEMES for k in TEXTS]
    combos = []
    for t, k, _ in slides:
        if (t, k) not in combos:
            combos.append((t, k))
    n, nl = len(slides), len(combos)
    files = {}
    ct = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>']
    ov = lambda part, kind: ct.append(
        '<Override PartName="%s" ContentType="application/vnd.openxmlformats-%s+xml"/>' % (part, kind))
    P = "officedocument.presentationml."
    ov("/ppt/presentation.xml", P + "presentation.main")
    ov("/ppt/slideMasters/slideMaster1.xml", P + "slideMaster")
    for i, (theme, key) in enumerate(combos, 1):
        files["ppt/slideLayouts/slideLayout%d.xml" % i] = layout_xml(theme, key)
        files["ppt/slideLayouts/_rels/slideLayout%d.xml.rels" % i] = rels([("slideMaster", "../slideMasters/slideMaster1.xml")])
        ov("/ppt/slideLayouts/slideLayout%d.xml" % i, P + "slideLayout")
    for i, (theme, key, name) in enumerate(slides, 1):
        files["ppt/slides/slide%d.xml" % i] = slide_xml(theme, key, name)
        files["ppt/slides/_rels/slide%d.xml.rels" % i] = rels(
            [("slideLayout", "../slideLayouts/slideLayout%d.xml" % (combos.index((theme, key)) + 1))])
        ov("/ppt/slides/slide%d.xml" % i, P + "slide")
    for part, kind in (("/ppt/theme/theme1.xml", "officedocument.theme"), ("/ppt/presProps.xml", P + "presProps"),
                       ("/ppt/viewProps.xml", P + "viewProps"), ("/ppt/tableStyles.xml", P + "tableStyles"),
                       ("/docProps/core.xml", "package.core-properties"),
                       ("/docProps/app.xml", "officedocument.extended-properties")):
        ov(part, kind)
    files["[Content_Types].xml"] = HDR + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">%s</Types>' % "".join(ct)
    files["_rels/.rels"] = rels([
        ("officeDocument", "ppt/presentation.xml"),
        ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml"),
        ("extended-properties", "docProps/app.xml")])
    files["ppt/slideMasters/slideMaster1.xml"] = master_xml(nl)
    files["ppt/slideMasters/_rels/slideMaster1.xml.rels"] = rels(
        [("slideLayout", "../slideLayouts/slideLayout%d.xml" % i) for i in range(1, nl + 1)] + [("theme", "../theme/theme1.xml")])
    files["ppt/theme/theme1.xml"] = theme_xml()
    files["ppt/presentation.xml"] = (
        HDR + '<p:presentation %s saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        "<p:sldIdLst>%s</p:sldIdLst><p:sldSz cx=\"%d\" cy=\"%d\"/><p:notesSz cx=\"6858000\" cy=\"9144000\"/>"
        "<p:defaultTextStyle><a:defPPr><a:defRPr lang=\"ru-RU\"/></a:defPPr></p:defaultTextStyle></p:presentation>"
        % (NS, "".join('<p:sldId id="%d" r:id="rId%d"/>' % (255 + i, i + 1) for i in range(1, n + 1)), SW, SH))
    files["ppt/_rels/presentation.xml.rels"] = rels(
        [("slideMaster", "slideMasters/slideMaster1.xml")] + [("slide", "slides/slide%d.xml" % i) for i in range(1, n + 1)]
        + [("presProps", "presProps.xml"), ("viewProps", "viewProps.xml"), ("theme", "theme/theme1.xml"),
           ("tableStyles", "tableStyles.xml")])
    files["ppt/presProps.xml"] = HDR + "<p:presentationPr %s/>" % NS
    files["ppt/viewProps.xml"] = HDR + '<p:viewPr %s><p:gridSpacing cx="72008" cy="72008"/></p:viewPr>' % NS
    files["ppt/tableStyles.xml"] = (HDR + '<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                                    'def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>')
    files["docProps/core.xml"] = (
        HDR + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>Благодарность Учебного центра Ipak Yuli Bank</dc:title>'
        "<dc:creator>Учебный центр Ipak Yuli Bank</dc:creator></cp:coreProperties>")
    files["docProps/app.xml"] = (
        HDR + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        "<Application>Microsoft Office PowerPoint</Application><Slides>%d</Slides></Properties>" % n)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", files.pop("[Content_Types].xml"))
        for name in sorted(files):
            z.writestr(name, files[name])
    print("wrote", out, os.path.getsize(out), "bytes")


def main(argv):
    """build_cert.py [out.pptx] [--names список.txt --theme mint|card|dark --lang uz|ru]

    Без --names собирает шесть образцов. С --names — по сертификату на строку файла (одна строка — одно имя)."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(HERE, "..", "..", "Sertifikaty", "Blagodarnost_Uchebnyj_centr.pptx"))
    ap.add_argument("--names")
    ap.add_argument("--theme", default="mint", choices=list(THEMES))
    ap.add_argument("--lang", default="uz", choices=list(TEXTS))
    a = ap.parse_args(argv)
    slides = None
    if a.names:
        with open(a.names, encoding="utf-8") as fh:
            slides = [(a.theme, a.lang, ln.strip()) for ln in fh if ln.strip()]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    build(a.out, slides)


if __name__ == "__main__":
    main(sys.argv[1:])
