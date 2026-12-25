# -*- coding: utf-8 -*-
"""Сборка сценария тренера и раздаточных материалов в .docx (python-docx).

Оформление повторяет исходный сценарий: Times New Roman 12, блок = таблица
из двух колонок, серые строки «Время/Тема», зелёные подписи остальных строк.

Разметка текста внутри ячейки «Ход работы» (по строке на абзац):
  ## текст   — заголовок шага (жирный, подчёркнутый)
  T: текст   — действие тренера (жирный)
  S: текст   — речь тренера (курсив)
  ? текст    — вопрос группе (курсив, маркер «?»)
  - текст    — пункт списка
  ~ текст    — пункт списка курсивом (внутри речи)
  > текст    — реплика диалога (курсив, отступ; «Клиент:» / «Сотрудник:» жирным)
  V: текст   — вывод («Вывод:» жирным курсивом + курсив)
  N: текст   — обычный текст
  --         — небольшой отступ (например, между диалогами)
  **жирный** — выделение внутри любой строки
"""
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Mm, RGBColor

FONT = "Times New Roman"
GREY, GREY_L = "AEAAAA", "F1F1F1"
GREEN, GREEN_L = "C5E0B3", "E2EFDA"
COL_L, COL_R = 1900, 8200          # ширины колонок блока, dxa
TABLE_W = COL_L + COL_R


# ---------- документ ----------
def new_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin, sec.right_margin = Mm(18), Mm(14)
    sec.top_margin, sec.bottom_margin = Mm(18), Mm(18)
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(12)
    rpr = st.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rfonts.set(qn("w:" + a), FONT)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "ru-RU")
    rpr.append(lang)
    st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.space_after = Pt(0)
    # в шаблоне python-docx у w:zoom нет обязательного w:percent
    zoom = doc.settings.element.find(qn("w:zoom"))
    if zoom is not None and zoom.get(qn("w:percent")) is None:
        zoom.set(qn("w:percent"), "100")
    doc._bul = _add_bullet_num(doc, "\u2022")
    doc._q = _add_bullet_num(doc, "?")
    _page_number_footer(sec)
    return doc


def _add_bullet_num(doc, char, left=380, hanging=260):
    numbering = doc.part.numbering_part.numbering_definitions._numbering
    ids = [int(a.get(qn("w:abstractNumId"))) for a in numbering.findall(qn("w:abstractNum"))]
    aid = max(ids + [0]) + 1
    an = OxmlElement("w:abstractNum")
    an.set(qn("w:abstractNumId"), str(aid))
    mlt = OxmlElement("w:multiLevelType")
    mlt.set(qn("w:val"), "hybridMultilevel")
    an.append(mlt)
    lvl = OxmlElement("w:lvl")
    lvl.set(qn("w:ilvl"), "0")
    for tag, val in (("w:start", "1"), ("w:numFmt", "bullet"), ("w:lvlText", char), ("w:lvlJc", "left")):
        e = OxmlElement(tag)
        e.set(qn("w:val"), val)
        lvl.append(e)
    ppr = OxmlElement("w:pPr")
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), str(left))
    ind.set(qn("w:hanging"), str(hanging))
    ppr.append(ind)
    lvl.append(ppr)
    rpr = OxmlElement("w:rPr")
    rf = OxmlElement("w:rFonts")
    for a in ("ascii", "hAnsi", "cs"):
        rf.set(qn("w:" + a), FONT)
    rpr.append(rf)
    lvl.append(rpr)
    an.append(lvl)
    first_num = numbering.find(qn("w:num"))
    if first_num is not None:
        first_num.addprevious(an)
    else:
        numbering.append(an)
    nids = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
    nid = max(nids + [0]) + 1
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(nid))
    a = OxmlElement("w:abstractNumId")
    a.set(qn("w:val"), str(aid))
    num.append(a)
    numbering.append(num)
    return nid


def _page_number_footer(sec):
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        r = p.add_run()
        r.font.size = Pt(10)
        if kind:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            r._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = text
            r._r.append(it)


# ---------- абзацы ----------
def _runs(p, text, bold=False, italic=False, underline=False, color=None, size=None):
    """Добавляет текст с поддержкой **жирного**."""
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if not part:
            continue
        r = p.add_run(part)
        r.bold = True if (bold or i % 2 == 1) else None
        r.italic = True if italic else None
        r.underline = True if underline else None
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
        if size:
            r.font.size = Pt(size)
    return p


def _fmt(p, align=None, before=0, after=3, left=None, first=None, keep_next=False):
    pf = p.paragraph_format
    if align is not None:
        pf.alignment = align
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    if left is not None:
        pf.left_indent = Mm(left)
    if first is not None:
        pf.first_line_indent = Mm(first)
    if keep_next:
        pf.keep_with_next = True
    return p


def _num(p, num_id):
    ppr = p._p.get_or_add_pPr()
    numpr = OxmlElement("w:numPr")
    il = OxmlElement("w:ilvl")
    il.set(qn("w:val"), "0")
    ni = OxmlElement("w:numId")
    ni.set(qn("w:val"), str(num_id))
    numpr.append(il)
    numpr.append(ni)
    ppr.append(numpr)


JUST = WD_ALIGN_PARAGRAPH.JUSTIFY
LEFT = WD_ALIGN_PARAGRAPH.LEFT
CENTER = WD_ALIGN_PARAGRAPH.CENTER


def markup(container, doc, text, base_italic=False, first=True):
    """Раскладывает размеченный текст по абзацам внутри ячейки или документа."""
    for raw in text.strip("\n").split("\n"):
        line = raw.strip()
        if not line:
            continue
        if first and hasattr(container, "paragraphs") and len(container.paragraphs) == 1 \
                and not container.paragraphs[0].text and not container.paragraphs[0].runs:
            p = container.paragraphs[0]
        else:
            p = container.add_paragraph()
        first = False
        if line == "--":
            _fmt(p, LEFT, after=0)
            p.paragraph_format.line_spacing = Pt(5)
        elif line.startswith("## "):
            _runs(p, line[3:], bold=True, underline=True)
            _fmt(p, LEFT, before=7, after=3, keep_next=True)
        elif line.startswith("T: "):
            _runs(p, line[3:], bold=True)
            _fmt(p, JUST, before=2)
        elif line.startswith("S: "):
            _runs(p, line[3:], italic=True)
            _fmt(p, JUST, first=5)
        elif line.startswith("V: "):
            _runs(p, "Вывод: ", bold=True, italic=True)
            _runs(p, line[3:], italic=True)
            _fmt(p, JUST, before=2)
        elif line.startswith("N: "):
            _runs(p, line[3:], italic=base_italic)
            _fmt(p, JUST)
        elif line.startswith("? "):
            _runs(p, line[2:], italic=True)
            _num(p, doc._q)
            _fmt(p, JUST, after=1)
        elif line.startswith("- "):
            _runs(p, line[2:], italic=base_italic)
            _num(p, doc._bul)
            _fmt(p, JUST, after=1)
        elif line.startswith("~ "):
            _runs(p, line[2:], italic=True)
            _num(p, doc._bul)
            _fmt(p, JUST, after=1)
        elif line.startswith("> "):
            body = line[2:]
            m = re.match(r"(Клиент(?:ка)?|Сотрудник|Тренер):\s*(.*)", body)
            if m:
                _runs(p, m.group(1) + ": ", bold=True, italic=True)
                _runs(p, m.group(2), italic=True)
            else:
                _runs(p, body, italic=True)
            _fmt(p, JUST, left=7, after=1)
        else:
            _runs(p, line, italic=base_italic)
            _fmt(p, JUST)
    return container


# ---------- таблицы ----------
def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def _borders(cell, val="single", sz=4, color="000000"):
    tcpr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement("w:" + side)
        e.set(qn("w:val"), val)
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    tcpr.append(b)


# порядок дочерних элементов w:tblPr по схеме — Word строг к нему
_TBLPR_ORDER = ("tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
                "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders",
                "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription")


def _tblpr_set(tblpr, el):
    """Ставит элемент в w:tblPr на место по схеме, заменяя одноимённый."""
    name = el.tag.split("}")[1]
    for old in tblpr.findall(qn("w:" + name)):
        tblpr.remove(old)
    later = {qn("w:" + n) for n in _TBLPR_ORDER[_TBLPR_ORDER.index(name) + 1:]}
    for child in tblpr:
        if child.tag in later:
            child.addprevious(el)
            return
    tblpr.append(el)


def _cell_margins(table, top=40, bottom=40, left=100, right=100):
    m = OxmlElement("w:tblCellMar")
    for side, w in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement("w:" + side)
        e.set(qn("w:w"), str(w))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    _tblpr_set(table._tbl.tblPr, m)


def make_table(doc, widths, rows=0):
    t = doc.add_table(rows=rows, cols=len(widths))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    tblpr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    _tblpr_set(tblpr, lay)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(sum(widths)))
    tw.set(qn("w:type"), "dxa")
    _tblpr_set(tblpr, tw)
    grid = t._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(w))
    _cell_margins(t)
    t._widths = widths
    return t


def add_row(t, cant_split=False, header=False):
    row = t.add_row()
    for c, w in zip(row.cells, t._widths):
        tcpr = c._tc.get_or_add_tcPr()
        tcw = tcpr.find(qn("w:tcW"))
        if tcw is None:
            tcw = OxmlElement("w:tcW")
            tcpr.append(tcw)
        tcw.set(qn("w:w"), str(w))
        tcw.set(qn("w:type"), "dxa")
    trpr = row._tr.get_or_add_trPr()
    if cant_split:
        trpr.append(OxmlElement("w:cantSplit"))
    if header:
        trpr.append(OxmlElement("w:tblHeader"))
    return row


def spacer(doc, pt=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    for r in p.runs:
        r.font.size = Pt(pt)
    pPr = p._p.get_or_add_pPr()
    rpr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(pt * 2))
    rpr.append(sz)
    pPr.append(rpr)
    return p


def page_break(doc):
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)
    return p


def title(doc, text, size=14, italic=True, after=6, align=CENTER):
    p = doc.add_paragraph()
    _runs(p, text, bold=True, italic=italic, size=size)
    _fmt(p, align, after=after, keep_next=True)
    return p


def para(doc, text, italic=False, bold=False, align=JUST, after=4, size=None):
    p = doc.add_paragraph()
    _runs(p, text, bold=bold, italic=italic, size=size)
    _fmt(p, align, after=after)
    return p


def bullets(doc, items, italic=False):
    for it in items:
        p = doc.add_paragraph()
        _runs(p, it, italic=italic)
        _num(p, doc._bul)
        _fmt(p, JUST, after=1)


# ---------- блок сценария ----------
def _label(cell, text, fill, white=False):
    shade(cell, fill)
    p = cell.paragraphs[0]
    _runs(p, text, bold=True, color="FFFFFF" if white else None)
    _fmt(p, CENTER, before=3, after=3)


def block(doc, b):
    """b: dict(time, title, result, materials, flow, conclusion, link, trainer)."""
    t = make_table(doc, [COL_L, COL_R])
    for lab, key in (("Время", "time"), ("Тема", "title")):
        r = add_row(t, cant_split=True)
        _label(r.cells[0], lab, GREY, white=True)
        shade(r.cells[1], GREY_L)
        r.cells[1].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = r.cells[1].paragraphs[0]
        _runs(p, b[key], bold=True)
        _fmt(p, CENTER, before=5, after=5)
    for lab, key, fill, it in (("Результат", "result", GREEN, False),
                               ("Подготовка и материалы", "materials", GREEN, False)):
        r = add_row(t)
        _label(r.cells[0], lab, fill)
        markup(r.cells[1], doc, b.get(key) or "—", base_italic=it)
    r = add_row(t)
    _label(r.cells[0], "Ход работы", GREEN_L)
    markup(r.cells[1], doc, b["flow"])
    for lab, key, fill, it in (("Вывод", "conclusion", GREEN, True),
                               ("Связка", "link", GREEN, True)):
        r = add_row(t)
        _label(r.cells[0], lab, fill)
        markup(r.cells[1], doc, b.get(key) or "—", base_italic=it)
    r = add_row(t)
    _label(r.cells[0], "Для тренера", "FFFFFF")
    markup(r.cells[1], doc, b.get("trainer") or "")
    spacer(doc, 8)
    return t


def pause(doc, name, time):
    t = make_table(doc, [COL_L, COL_R])
    r = add_row(t, cant_split=True)
    _label(r.cells[0], name, GREY, white=True)
    shade(r.cells[1], GREY_L)
    p = r.cells[1].paragraphs[0]
    _runs(p, time, bold=True)
    _fmt(p, CENTER, before=5, after=5)
    spacer(doc, 8)


# ---------- произвольные таблицы и карточки ----------
def _row_height(row, mm):
    trpr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:trHeight")
    h.set(qn("w:val"), str(int(mm * 56.7)))
    h.set(qn("w:hRule"), "atLeast")
    trpr.append(h)


def grid(doc, widths, header, rows, head_fill=GREEN, size=11, first_bold=True, heights=None):
    t = make_table(doc, widths)
    if header:
        r = add_row(t, cant_split=True, header=True)
        for c, h in zip(r.cells, header):
            shade(c, head_fill)
            _fmt(_runs(c.paragraphs[0], h, bold=True, size=size), CENTER, before=2, after=2)
    for n, row in enumerate(rows):
        r = add_row(t, cant_split=True)
        if heights:
            _row_height(r, heights[n] if isinstance(heights, (list, tuple)) else heights)
        for i, (c, val) in enumerate(zip(r.cells, row)):
            lines = val.split("\n") if isinstance(val, str) else list(val)
            for k, line in enumerate(lines):
                p = c.paragraphs[0] if k == 0 else c.add_paragraph()
                is_b = line.startswith("- ")
                _runs(p, line[2:] if is_b else line, bold=(first_bold and i == 0 and k == 0), size=size)
                if is_b:
                    _num(p, doc._bul)
                _fmt(p, LEFT, after=1)
    spacer(doc, 6)
    return t


def kv_table(doc, rows, left_w=2600, fill=GREEN):
    """Таблица «подпись — текст» (паспорт тренинга и т. п.)."""
    t = make_table(doc, [left_w, TABLE_W - left_w])
    for lab, text in rows:
        r = add_row(t)
        _label(r.cells[0], lab, fill)
        markup(r.cells[1], doc, text)
    spacer(doc, 8)
    return t


def cards(doc, items, cols=2, min_height_mm=None, size=11):
    """Карточки для разрезания: items = [(заголовок, текст с разметкой)]."""
    w = TABLE_W // cols
    t = make_table(doc, [w] * cols)
    row = None
    for i, (head, body) in enumerate(items):
        if i % cols == 0:
            row = add_row(t, cant_split=True)
            if min_height_mm:
                _row_height(row, min_height_mm)
        c = row.cells[i % cols]
        _borders(c, val="dashed", sz=6, color="7F7F7F")
        p = c.paragraphs[0]
        _runs(p, head, bold=True, size=size)
        _fmt(p, LEFT, before=3, after=3)
        markup(c, doc, body, first=False)
        for p in c.paragraphs[1:]:
            for r in p.runs:
                r.font.size = Pt(size)
    if row is not None and len(items) % cols:
        for j in range(len(items) % cols, cols):
            _borders(row.cells[j], val="dashed", sz=6, color="7F7F7F")
    spacer(doc, 6)
    return t
