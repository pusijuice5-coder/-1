# -*- coding: utf-8 -*-
"""Собирает сертификаты-благодарности Учебного центра Ipak Yuli Bank (A4, альбомный).

Это документ, а не открытка: рамка, всё стоит по центральной оси — логотип и плашка «Учебный центр»,
заголовок «Благодарность», название подразделения, за что благодарим, текст; внизу слева подпись,
справа дата, по центру, на месте печати, — эмблема-награда. Фирменное — цвета банка, «нити» понизу
и глянцевая эмблема в полоску, как объекты на баннерах банка. Два стиля: «светлый» (основной,
печатается на офисном принтере) и «зелёный». Два вида: обычная благодарность и новогодняя —
с ёлочным шаром вместо розетки, снежинками и поздравлением в тексте.

Фоны с «нитями» и эмблемой лежат в assets/ (см. make_assets.py). Фон, рамка, логотип и заголовок
в кривых лежат в макетах (Вид → Образец слайдов); на слайдах — только редактируемый текст:
плашка, название подразделения, текст, подпись, дата.

    python3 build_cert.py [out.pptx] [--names список.txt --style light|green --kind thanks|ny --who partner|support --lang uz|ru]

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

# ---- сетка, мм: лист симметричен, всё стоит по центральной оси ----
CX = W / 2
FRAME, FRAME_R = 9.0, 7.0        # рамка: отступ от края листа и скругление
LOGO_TOP, LOGO_H = 20.0, 11.5
PILL_TOP, PILL_H = 36.5, 7.0     # плашка «Учебный центр» под логотипом
TITLE_TOP = 53.0                 # верх прописных заголовка
HEAD_PT = 46.0                   # кегль заголовка в кривых
LEAD = 1.10                      # интерлиньяж заголовка
NAME_W = 220.0                   # колонка названия подразделения
TEXT_W = 200.0                   # колонка текста
SIDE = 30.0                      # подпись и дата: отступ от края листа
SIG_Y = 150.0                    # линия подписи; ниже — «нити»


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


def logo_width(h):
    """Ширина логотипа при высоте h мм — чтобы поставить его по центру."""
    svg = open(os.path.join(HERE, "iyb_logo_v2.svg"), encoding="utf-8").read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    return vb[2] * h / vb[3]


def logo(ids, x, y, h, dark=False):
    """Официальный логотип с сайта банка, высота h мм. dark — версия для зелёного фона: «ipak yuli» белым."""
    svg = open(os.path.join(HERE, "iyb_logo_v2.svg"), encoding="utf-8").read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    sx = h / vb[3]
    groups = {}
    for d, fill in re.findall(r'<path d="([^"]+)" fill="#([0-9A-Fa-f]{6})"', svg):
        groups.setdefault(fill.upper(), Geom()).add(_svg_cmds(d, sx, x, y))
    parts = []
    for fill, g in groups.items():
        parts.append(g.xml(ids(), "Логотип: " + ("знак и bank" if fill == LIME else "ipak yuli"),
                           WHITE if (dark and fill != LIME) else fill))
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


def headline(ids, key, x, cap_top, size_pt, color, accent=None, accent_words=(), lead=LEAD):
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


# ------------------------------------------------------------------ картинка, линия, текст
def picture(sid, name, rid, x, y, w, h):
    return (
        '<p:pic><p:nvPicPr><p:cNvPr id="%d" name="%s" descr=""/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
        '<p:blipFill><a:blip r:embed="%s"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>'
        '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
        % (sid, escape(name, Q), rid, emu(x), emu(y), emu(w), emu(h))
    )


def line(sid, name, x, y, w, color, weight_pt=0.75):
    return (
        '<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="%d" name="%s"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>'
        '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="0"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        '<a:ln w="%d" cap="flat"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:ln></p:spPr></p:cxnSp>'
        % (sid, escape(name), emu(x), emu(y), emu(w), int(weight_pt * PT), color)
    )


def frame(sid, name, inset, radius, color, weight_pt=1.0):
    """Рамка сертификата: скруглённый контур без заливки на расстоянии inset от края листа."""
    w, h = W - 2 * inset, H - 2 * inset
    return (
        '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
        '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
        '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val %d"/></a:avLst></a:prstGeom>'
        '<a:noFill/><a:ln w="%d"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:ln></p:spPr>'
        '<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"/><a:lstStyle/><a:p><a:endParaRPr lang="ru-RU"/></a:p></p:txBody></p:sp>'
        % (sid, escape(name, Q), emu(inset), emu(inset), emu(w), emu(h),
           int(round(radius / min(w, h) * 100000)), int(weight_pt * PT), color)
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


def text_mm(s, pt, spc=0.0, bold=True):
    """Ширина строки в мм (метрики Arial); spc — разрядка в пунктах на знак."""
    try:
        from PIL import ImageFont
        face = "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"
        em = ImageFont.truetype("/usr/share/fonts/truetype/liberation/" + face, 1000).getlength(s) / 1000.0
    except Exception:
        em = 0.62 * len(s)                       # грубая оценка, если шрифта с метриками Arial нет
    return (em * pt + spc * len(s)) * PT / MM


def pill(sid, name, x, y, h, label, fill, color, lang, sz=9.5, spc=1.2, pad=4.2, center=False):
    """Плашка-ярлык со скруглёнными краями, как на баннерах банка; ширина считается по длине текста.
    center — x задаёт середину плашки, а не левый край."""
    w = text_mm(label, sz, spc) + 2 * pad
    if center:
        x -= w / 2
    return (
        '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
        '<a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
        '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val 50000"/></a:avLst></a:prstGeom>'
        '<a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>'
        '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="ctr"><a:noAutofit/></a:bodyPr>'
        '<a:lstStyle/><a:p><a:pPr algn="ctr"/><a:r><a:rPr lang="%s" sz="%d" b="1" i="0" spc="%d" dirty="0">'
        '<a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:latin typeface="%s"/><a:cs typeface="%s"/></a:rPr>'
        "<a:t>%s</a:t></a:r></a:p></p:txBody></p:sp>"
        % (sid, escape(name, Q), emu(x), emu(y), emu(w), emu(h), fill,
           lang, round(sz * 100), round(spc * 100), color, FONT, FONT, escape(label))
    )


# ------------------------------------------------------------------ содержание
SIGN = {
    "uz": dict(lang="uz-Latn-UZ", name="[Bo‘linma nomi]", signer="[I. Familiya]", date="[sana]",
               post="Xodimlar bilan ishlash\ndepartamenti boshlig‘i", layout="O‘zbekcha", eyebrow="O‘QUV MARKAZI"),
    "ru": dict(lang="ru-RU", name="[Название подразделения]", signer="[И. О. Фамилия]", date="[дата]",
               post="Начальник департамента\nпо работе с персоналом", layout="Русский", eyebrow="УЧЕБНЫЙ ЦЕНТР"),
}

# Получатель — подразделение: его название стоит отдельной строкой в именительном падеже.
# Получателей два рода (WHO), у каждого свой текст:
#   partner — заказчики, вместе с которыми Учебный центр создавал курсы и учебные материалы;
#   support — подразделения, которые помогали работе центра (бухгалтерия, хозяйственный отдел).
WHO = {"partner": "заказчикам курсов", "support": "за поддержку"}

# вид сертификата -> род получателя -> язык -> за что благодарим (lead), текст (body) и, в новогоднем,
# поздравление (greet). Формула документа: «Благодарность — кому — за что». Заголовок в кривых —
# в headlines.json, он один на оба вида.
_UZ_P = ("Bilimlaringiz, g‘oyalaringiz va har bir tafsilotga e’tiboringiz ta’limni hamkasblar uchun foydali "
         "qilishga yordam\u00a0berdi. ")
_UZ_S = ("Samimiy munosabatingiz va vazifalarimizga e’tiboringiz hamkasblar uchun ta’limni tashkil etishimizga "
         "yordam\u00a0berdi. ")
_RU_P = "Ваши знания, идеи и внимание к деталям помогли сделать обучение полезным для\u00a0коллег. "
_RU_S = "Ваши отзывчивость и внимание к нашим задачам помогали нам организовывать обучение для\u00a0коллег. "
TEXTS = {
    "thanks": {
        "title": "Благодарность",
        "partner": {
            "uz": dict(lead="Kurslar va o‘quv materiallarini yaratishdagi hamkorligi\u00a0uchun",
                       body=_UZ_P + "Kurslarni O‘quv markazi bilan birga yaratganingiz uchun\u00a0rahmat!"),
            "ru": dict(lead="За сотрудничество в создании курсов и учебных\u00a0материалов",
                       body=_RU_P + "Спасибо, что создавали курсы вместе с Учебным\u00a0центром!"),
        },
        "support": {
            "uz": dict(lead="O‘quv markazi ishidagi yordami va qo‘llab-quvvatlashi\u00a0uchun",
                       body=_UZ_S + "Jamoangizga\u00a0rahmat!"),
            "ru": dict(lead="За помощь и поддержку в работе Учебного\u00a0центра",
                       body=_RU_S + "Спасибо вашей\u00a0команде!"),
        },
    },
    "ny": {
        "title": "Благодарность новогодняя",
        "partner": {
            "uz": dict(lead="Bu yil kurslar va o‘quv materiallarini yaratishdagi hamkorligi\u00a0uchun",
                       body=_UZ_P + "Yangi yil yangi g‘oyalar, qiziqarli qo‘shma loyihalar va umumiy g‘alabalar "
                                    "olib\u00a0kelsin!",
                       greet="Yangi yil bilan!"),
            "ru": dict(lead="За год сотрудничества в создании курсов и учебных\u00a0материалов",
                       body=_RU_P + "Пусть новый год принесёт новые идеи, интересные совместные проекты и "
                                    "общие\u00a0победы!",
                       greet="С Новым годом!"),
        },
        "support": {
            "uz": dict(lead="Bu yil O‘quv markazi ishidagi yordami va qo‘llab-quvvatlashi\u00a0uchun",
                       body=_UZ_S + "Yangi yil jamoangizga omad, farovonlik va yangi umumiy g‘alabalar "
                                    "olib\u00a0kelsin!",
                       greet="Yangi yil bilan!"),
            "ru": dict(lead="За год помощи и поддержки в работе Учебного\u00a0центра",
                       body=_RU_S + "Пусть новый год принесёт успехи, благополучие и новые общие\u00a0победы!",
                       greet="С Новым годом!"),
        },
    },
}
KINDS = list(TEXTS)

# стиль -> фон, цвета текста и рамки, файлы фонов по видам сертификата
STYLES = {
    "light": dict(title="светлый", bg=WHITE, dark=False, head=GREEN, name=INK, lead=GREEN, body=INK, sign=INK,
                  frame=GREEN, pill=(LIME, INK), images={"thanks": "light.jpg", "ny": "light_ny.jpg"}),
    "green": dict(title="зелёный", bg=GREEN, dark=True, head=LIME, name=WHITE, lead=LIME, body=WHITE, sign=WHITE,
                  frame=LIME, pill=(LIME, INK), images={"thanks": "green.jpg", "ny": "green_ny.jpg"}),
}


def fit_pt(s, box_mm, sz, floor=12.0):
    """Кегль, при котором строка s (Arial Bold) помещается в box_mm."""
    w = text_mm(s, sz)
    if w <= 0:
        return sz
    return max(floor, min(sz, math.floor(sz * box_mm / w * 0.98 * 2) / 2))


def wrap_count(s, pt, box_mm, bold=False):
    """Сколько строк займёт абзац в колонке box_mm: перенос по пробелам и после дефиса
    (qo‘llab-quvvatlash), неразрывные пробелы не рвём."""
    n, cur = 1, ""
    for piece in re.findall(r"[^ -]*-|[^ -]+| ", s):
        if piece == " ":
            cur += " " if cur else ""
            continue
        if cur and text_mm((cur + piece).rstrip(), pt, bold=bold) > box_mm:
            n, cur = n + 1, piece
        else:
            cur += piece
    return n


LINE = 1.2                       # высота строки Arial в долях кегля при одинарном интервале

# слова, которыми строка названия не должна заканчиваться
HANG = {"и", "в", "с", "к", "о", "у", "по", "на", "за", "от", "для", "или", "va", "hamda", "yoki"}


def fit_name(s, box_mm):
    """Название подразделения или имя: (кегль, строки). Одна строка 30 pt, если помещается; длинное
    название делится на две (в крайнем случае три) ровные строки кеглем поменьше. Считаем заранее:
    PowerPoint пересчитывает автоподбор только при правке текста."""
    words = s.split()

    def splits(n, start=0):
        if n == 1:
            yield [" ".join(words[start:])]
            return
        for k in range(start + 1, len(words) - n + 2):
            for rest in splits(n - 1, k):
                yield [" ".join(words[start:k])] + rest

    for n, sizes in ((1, (30,)), (2, (28, 26, 24)), (3, (24, 22, 20))):
        if len(words) < n:
            break
        for sz in sizes:
            best, cost = None, None
            for lines in splits(n):
                ws = [text_mm(l, sz) for l in lines]
                if max(ws) > box_mm * 0.98:
                    continue
                c = max(ws) + 0.3 * box_mm * sum(l.split()[-1].lower() in HANG for l in lines[:-1])
                if cost is None or c < cost:
                    best, cost = lines, c
            if best:
                return sz, best
    return fit_pt(s, box_mm, 20.0), [s]


class Ids:
    def __init__(self):
        self.n = 1

    def __call__(self):
        self.n += 1
        return self.n


def layout_xml(style, kind, key):
    """Неизменяемая часть: фон с «нитями» и эмблемой, рамка, логотип и заголовок в кривых — по центру."""
    st, ids, sp = STYLES[style], Ids(), []
    sp.append(picture(ids(), "Фон", "rId2", 0, 0, W, H))
    sp.append(frame(ids(), "Рамка", FRAME, FRAME_R, st["frame"]))
    lg, _ = logo(ids, CX - logo_width(LOGO_H) / 2, LOGO_TOP, LOGO_H, dark=st["dark"])
    sp.append(lg)
    hkey = "thanks_%s" % key                                   # заголовок один на оба вида
    adv = max(l["adv"] for l in HL[hkey]) * HEAD_PT / HL["meta"]["upm"] * PT / MM
    hd, _, _ = headline(ids, hkey, CX - adv / 2, TITLE_TOP, HEAD_PT, st["head"])
    sp.append(hd)
    name = "%s — %s — %s" % (TEXTS[kind]["title"], st["title"], SIGN[key]["layout"])
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" preserve="1" userDrawn="1">'
        '<p:cSld name="%s"><p:bg><p:bgPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
        '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr>'
        '<a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        "%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>"
        % (escape(name), st["bg"], "".join(sp))
    )


def slide_xml(style, kind, key, name=None, who="partner"):
    """Редактируемая часть: плашка, название подразделения, за что благодарим и текст, подпись, дата."""
    st, sg, tx, ids, sp = STYLES[style], SIGN[key], TEXTS[kind][who][key], Ids(), []
    lang = sg["lang"]
    base = TITLE_TOP + HL["meta"]["cap"] * HEAD_PT / HL["meta"]["upm"] * PT / MM      # базовая линия заголовка

    sp.append(pill(ids(), "Ярлык", CX, PILL_TOP, PILL_H, sg["eyebrow"], st["pill"][0], st["pill"][1], lang,
                   center=True))
    paras = [dict(runs=[(tx["lead"], dict(sz=15, b=True, color=st["lead"]))], lnsp=112, after=6, algn="ctr"),
             dict(runs=[(tx["body"], dict(sz=13, color=st["body"]))], lnsp=128, algn="ctr")]
    h_text = (wrap_count(tx["lead"], 15, TEXT_W, bold=True) * 15 * LINE * 1.12 + 6
              + wrap_count(tx["body"], 13, TEXT_W) * 13 * LINE * 1.28) * PT / MM
    if tx.get("greet"):                                          # новогодний: поздравление отдельной строкой
        paras[1]["after"] = 7
        paras.append(dict(runs=[(tx["greet"], dict(sz=17, b=True, color=st["lead"]))], lnsp=100, algn="ctr"))
        h_text += (7 + 17 * LINE) * PT / MM

    # Название и текст стоят между заголовком и подписью. Короткий текст не прижимаем к заголовку:
    # часть свободного места уходит в отступы над названием и под ним. Длинному — уменьшаем кегль названия.
    sz, lines = fit_name(name or sg["name"], NAME_W)
    top, bottom, gap = base + 8.0, SIG_Y - 7.0, 5.5
    while True:
        h_name = len(lines) * sz * LINE * PT / MM                # высота блока названия
        slack = (bottom - top) - (h_name + gap + h_text)
        if slack >= 0 or sz <= 20:
            break
        sz -= 1
    y_name = top + min(6.0, max(0.0, slack) * 0.30)
    y_text = y_name + h_name + gap + min(3.0, max(0.0, slack) * 0.15)
    runs = []
    for k, part in enumerate(lines):
        runs += ([("\n", {})] if k else []) + [(part, dict(sz=sz, b=True, color=st["name"]))]
    sp.append(text(ids(), "Название", CX - NAME_W / 2, y_name, NAME_W, h_name,
                   [dict(runs=runs, lnsp=100, algn="ctr")], lang, fit=True))
    sp.append(text(ids(), "Текст", CX - TEXT_W / 2, y_text, TEXT_W, h_text + 1.0, paras, lang))

    # низ документа: слева линия для подписи, фамилия и должность, справа дата; по центру — эмблема на фоне
    ys, c = SIG_Y, st["sign"]
    sp.append(line(ids(), "Линия для подписи", SIDE, ys, 62.0, c))
    sp.append(text(ids(), "Подписант", SIDE, ys + 2.6, 80.0, 5.5, [
        dict(runs=[(sg["signer"], dict(sz=10.5, b=True, color=c))])], lang))
    post = []
    for k, part in enumerate(sg["post"].split("\n")):
        post += ([("\n", {})] if k else []) + [(part, dict(sz=9.5, color=c))]
    sp.append(text(ids(), "Должность", SIDE, ys + 8.4, 80.0, 9.5, [dict(runs=post, lnsp=118)], lang))
    sp.append(text(ids(), "Дата", W - SIDE - 62.0, ys + 2.6, 62.0, 5.5, [
        dict(runs=[(sg["date"], dict(sz=10.5, b=True, color=c))], algn="r")], lang))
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
    """slides: список (стиль, вид, язык, название подразделения или None, род получателя).
    По умолчанию — образцы: оба стиля, оба вида, оба текста, два языка."""
    slides = slides or [(st, kind, k, None, who) for st in STYLES for kind in KINDS for who in WHO for k in SIGN]
    combos = []
    for st, kind, k, _, _ in slides:
        if (st, kind, k) not in combos:
            combos.append((st, kind, k))
    n, nl = len(slides), len(combos)
    files = {}
    ct = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Default Extension="jpg" ContentType="image/jpeg"/>']
    ov = lambda part, kind: ct.append(
        '<Override PartName="%s" ContentType="application/vnd.openxmlformats-%s+xml"/>' % (part, kind))
    P = "officedocument.presentationml."
    ov("/ppt/presentation.xml", P + "presentation.main")
    ov("/ppt/slideMasters/slideMaster1.xml", P + "slideMaster")
    for i, (style, kind, key) in enumerate(combos, 1):
        img = STYLES[style]["images"][kind]
        files["ppt/slideLayouts/slideLayout%d.xml" % i] = layout_xml(style, kind, key)
        files["ppt/slideLayouts/_rels/slideLayout%d.xml.rels" % i] = rels(
            [("slideMaster", "../slideMasters/slideMaster1.xml"), ("image", "../media/" + img)])
        if "ppt/media/" + img not in files:
            with open(os.path.join(HERE, "assets", img), "rb") as fh:
                files["ppt/media/" + img] = fh.read()
        ov("/ppt/slideLayouts/slideLayout%d.xml" % i, P + "slideLayout")
    for i, (style, kind, key, name, who) in enumerate(slides, 1):
        files["ppt/slides/slide%d.xml" % i] = slide_xml(style, kind, key, name, who)
        files["ppt/slides/_rels/slide%d.xml.rels" % i] = rels(
            [("slideLayout", "../slideLayouts/slideLayout%d.xml" % (combos.index((style, kind, key)) + 1))])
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
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>Сертификаты Учебного центра Ipak Yuli Bank</dc:title>'
        "<dc:creator>Учебный центр Ipak Yuli Bank</dc:creator></cp:coreProperties>")
    files["docProps/app.xml"] = (
        HDR + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        "<Application>Microsoft Office PowerPoint</Application><Slides>%d</Slides></Properties>" % n)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", files.pop("[Content_Types].xml"))
        for name in sorted(files):
            # фотографии уже сжаты — кладём как есть
            z.writestr(name, files[name], zipfile.ZIP_STORED if name.endswith(".jpg") else zipfile.ZIP_DEFLATED)
    print("wrote", out, os.path.getsize(out), "bytes")


def main(argv):
    """build_cert.py [out.pptx] [--names список.txt --style light|green --kind thanks|ny --who partner|support --lang uz|ru]

    Без --names собирает шестнадцать образцов. С --names — по сертификату на строку файла:
    одна строка — одно подразделение. Текст по умолчанию задаёт --who; для отдельной строки его
    можно указать после черты: «Бухгалтерия | support»."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(HERE, "..", "..", "Sertifikaty", "Sertifikaty_Uchebnyj_centr.pptx"))
    ap.add_argument("--names")
    ap.add_argument("--style", default="light", choices=list(STYLES))
    ap.add_argument("--kind", default="thanks", choices=KINDS)
    ap.add_argument("--who", default="partner", choices=list(WHO))
    ap.add_argument("--lang", default="uz", choices=list(SIGN))
    a = ap.parse_args(argv)
    slides = None
    if a.names:
        slides = []
        with open(a.names, encoding="utf-8") as fh:
            for ln in fh:
                name, _, who = (x.strip() for x in ln.partition("|"))
                if not name:
                    continue
                if who and who not in WHO:
                    sys.exit("неизвестный текст «%s» в строке «%s»: нужно partner или support" % (who, name))
                slides.append((a.style, a.kind, a.lang, name, who or a.who))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    build(a.out, slides)


if __name__ == "__main__":
    main(sys.argv[1:])
