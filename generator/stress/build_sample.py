# -*- coding: utf-8 -*-
"""Sample slides on the «We build Products» template in a given palette.

usage: build_sample.py <template.pptx> <title_image> <out.pptx> <green|teal>

The palette lives in the theme (dk1/dk2, lt2, accent1), so template shapes
bound to scheme colours are recoloured together with the new slides.
"""
import re
import sys
import copy
from lxml import etree
from PIL import ImageFont
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

EMU = 914400
NS_A = 'http://schemas.openxmlformats.org/drawingml/2006/main'

PALETTES = {
    'green': dict(dark='0F2F1D', main='2E8B3E', light='EAF1EC', bright='4CEA4C', muted='4F6359', name='Тёмно-зелёная'),
    'teal': dict(dark='0B3C49', main='0F7F8C', light='E6F0F2', bright='5FE0D0', muted='4C6770', name='Сине-бирюзовая'),
}
ZONE = dict(green='3CD278', yellow='FFC837', orange='FF784B', red='F0323C')
FONT = 'Inter'
FONT_FILES = {
    (False,): '/usr/share/fonts/opentype/inter/Inter-Regular.otf',
    (True,): '/usr/share/fonts/opentype/inter/Inter-Bold.otf',
}
_fc = {}


def font(sz, bold):
    k = (sz, bold)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONT_FILES[(bool(bold),)], int(round(sz * 20)))
    return _fc[k]


def text_w(s, sz, bold):
    """Width of a string in inches."""
    return font(sz, bold).getlength(s) / 20.0 / 72.0


def wrap(s, w_in, sz, bold):
    """Greedy word wrap -> list of lines (what PowerPoint will roughly do)."""
    lines, cur = [], ''
    for word in s.split(' '):
        t = (cur + ' ' + word).strip()
        if cur and text_w(t, sz, bold) > w_in:
            lines.append(cur)
            cur = word
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def fit(s, w_in, sizes, bold, max_lines):
    s = typo(s)
    for sz in sizes:
        ls = wrap(s, w_in, sz, bold)
        if len(ls) <= max_lines and all(text_w(x, sz, bold) <= w_in for x in ls):
            return sz, ls
    sz = sizes[-1]
    return sz, wrap(s, w_in, sz, bold)


def E(v):
    return Emu(int(round(v * EMU)))


SHORT = ('в', 'на', 'и', 'а', 'не', 'к', 'с', 'о', 'у', 'за', 'из', 'от', 'по', 'до', 'но', 'то', 'ни', 'во', 'со', 'об', 'для', 'при', 'без', 'под', 'над', 'про', 'как', 'что', 'это')


def typo(s):
    """Russian typography: no dash at the start of a line, no short word left at its end."""
    s = s.replace(' — ', '\u00a0— ')
    words = s.split(' ')
    out = []
    for i, w in enumerate(words):
        out.append(w)
        if i < len(words) - 1:
            bare = w.strip('«»"(),.:;').lower()
            out.append('\u00a0' if bare in SHORT or re.fullmatch(r'\d+', bare) else ' ')
    return ''.join(out)


# ------------------------------------------------------------------ package
def patch_theme(prs, pal):
    done = 0
    for master in prs.slide_masters:
        theme = master.part.part_related_by(RT.THEME)
        x = theme.blob.decode('utf-8')
        y = x
        for a, b in (
            ('<a:dk1><a:srgbClr val="05050F"/></a:dk1>', '<a:dk1><a:srgbClr val="%s"/></a:dk1>' % pal['dark']),
            ('<a:dk2><a:srgbClr val="05050F"/></a:dk2>', '<a:dk2><a:srgbClr val="%s"/></a:dk2>' % pal['dark']),
            ('<a:lt2><a:srgbClr val="EFEFF5"/></a:lt2>', '<a:lt2><a:srgbClr val="%s"/></a:lt2>' % pal['light']),
            ('<a:accent1><a:srgbClr val="0056FB"/></a:accent1>', '<a:accent1><a:srgbClr val="%s"/></a:accent1>' % pal['main']),
        ):
            if a in y:
                y = y.replace(a, b)
                done += 1
        theme._blob = y.encode('utf-8')
    return done


def strip_package(prs, keep_layouts):
    lst = prs.slides._sldIdLst
    for sld in list(lst):
        prs.part.drop_rel(sld.rId)
        lst.remove(sld)
    # the section list still names the removed slides
    pres = prs.part._element
    ext_lst = pres.find(qn('p:extLst'))
    if ext_lst is not None:
        for ext in list(ext_lst):
            if 'sectionLst' in etree.tostring(ext).decode('utf-8'):
                ext_lst.remove(ext)
    # drop every master but the first, and every layout we do not use
    masters = list(prs.slide_masters)
    for layout in list(masters[0].slide_layouts):
        if layout.name not in keep_layouts:
            masters[0].slide_layouts.remove(layout)
    mlst = pres.find(qn('p:sldMasterIdLst'))
    for mid in list(mlst)[1:]:
        prs.part.drop_rel(mid.get(qn('r:id')))
        mlst.remove(mid)


# ------------------------------------------------------------------- shapes
def no_line(sh):
    sh.line.fill.background()


def set_fill(sh, color):
    sh.fill.solid()
    if color in ('bg2', 'accent1', 'tx1', 'bg1'):
        sp_pr = sh._element.spPr
        solid = sp_pr.find(qn('a:solidFill'))
        for c in list(solid):
            solid.remove(c)
        etree.SubElement(solid, qn('a:schemeClr')).set('val', color)
    else:
        sh.fill.fore_color.rgb = RGBColor.from_string(color)


def shadow(sh, color, alpha=30, blur=0.4, dist=0.1):
    sp_pr = sh._element.spPr
    for old in sp_pr.findall(qn('a:effectLst')):
        sp_pr.remove(old)
    eff = etree.SubElement(sp_pr, qn('a:effectLst'))
    if color is None:
        return
    sh_el = etree.SubElement(eff, qn('a:outerShdw'))
    sh_el.set('blurRad', str(int(blur * EMU)))
    sh_el.set('dist', str(int(dist * EMU)))
    sh_el.set('dir', '5400000')
    sh_el.set('algn', 't')
    sh_el.set('rotWithShape', '0')
    if color in ('accent1', 'tx1'):
        c = etree.SubElement(sh_el, qn('a:schemeClr'))
    else:
        c = etree.SubElement(sh_el, qn('a:srgbClr'))
    c.set('val', color)
    etree.SubElement(c, qn('a:alpha')).set('val', str(alpha * 1000))


def rrect(slide, x, y, w, h, fill, radius=0.12568, shadow_color=None, shadow_alpha=30, name=None, geom=MSO_SHAPE.ROUNDED_RECTANGLE):
    sh = slide.shapes.add_shape(geom, E(x), E(y), E(w), E(h))
    if geom == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    set_fill(sh, fill)
    no_line(sh)
    shadow(sh, shadow_color, shadow_alpha)
    if name:
        sh.name = name
    sh.text_frame.text = ''
    return sh


def run_color(run, color, alpha=None):
    r_pr = run._r.get_or_add_rPr()
    for old in r_pr.findall(qn('a:solidFill')):
        r_pr.remove(old)
    solid = etree.Element(qn('a:solidFill'))
    if color in ('tx1', 'bg1', 'accent1', 'bg2'):
        c = etree.SubElement(solid, qn('a:schemeClr'))
    else:
        c = etree.SubElement(solid, qn('a:srgbClr'))
    c.set('val', color)
    if alpha is not None:
        etree.SubElement(c, qn('a:alpha')).set('val', str(alpha * 1000))
    r_pr.insert(0, solid)


def put_text(tf, paras, anchor=MSO_ANCHOR.TOP, inset=(0, 0, 0, 0), wrap_text=True):
    """paras: list of dicts {t, sz, b, color, align, lnsp, bef} - one run per paragraph."""
    tf.word_wrap = wrap_text
    tf.auto_size = None
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = [E(v) for v in inset]
    tf.vertical_anchor = anchor
    first = True
    for p in paras:
        par = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        par.alignment = p.get('align', PP_ALIGN.LEFT)
        par.line_spacing = p.get('lnsp', 1.0)
        if p.get('bef') is not None:
            par.space_before = Pt(p['bef'])
        run = par.add_run()
        run.text = typo(p['t'])
        f = run.font
        f.name = FONT
        f.size = Pt(p['sz'])
        f.bold = bool(p.get('b'))
        run_color(run, p.get('color', 'tx1'), p.get('alpha'))
        r_pr = run._r.get_or_add_rPr()
        r_pr.set('lang', 'ru-RU')
        for tag in ('a:ea', 'a:cs'):
            el = r_pr.find(qn(tag))
            if el is None:
                el = etree.SubElement(r_pr, qn(tag))
            el.set('typeface', FONT)


def textbox(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, name=None, inset=(0, 0, 0, 0)):
    tb = slide.shapes.add_textbox(E(x), E(y), E(w), E(h))
    put_text(tb.text_frame, paras, anchor, inset)
    if name:
        tb.name = name
    return tb


def heading(slide, text, layout_title=True):
    """Slide heading = one thought. Uses the layout's title placeholder so the outline keeps it."""
    sz, lines = fit(text, 11.08, (28, 26, 24, 22), True, 2)
    t = slide.shapes.title
    t.text_frame.clear()
    put_text(t.text_frame, [dict(t=text, sz=sz, b=True, color='tx1', lnsp=1.0)], anchor=MSO_ANCHOR.TOP)
    return sz, lines


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ------------------------------------------------------------------- slides
def slide_title(prs, pal, image):
    lay = prs.slide_layouts.get_by_name('Full screen background image layout')
    s = prs.slides.add_slide(lay)
    ph = [p for p in s.placeholders if p.placeholder_format.idx == 22][0]
    ph.insert_picture(image)
    title = 'Стрессоустойчивость — не «не волноваться», а умение быстро приходить в себя и поддержать коллегу'
    x, w = 0.95, 6.35
    # tag pill
    tag = 'ТРЕНИНГ НАВЫКОВ · ОДИН ДЕНЬ'
    tw = text_w(tag, 11, True) + 0.5
    pill = rrect(s, x, 1.55, tw, 0.4, pal['bright'], radius=0.5, name='Метка')
    put_text(pill.text_frame, [dict(t=tag, sz=11, b=True, color=pal['dark'], align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)
    sz, lines = fit(title, w, (40, 38, 36, 34, 32, 30, 28), True, 5)
    th = len(lines) * sz * 1.08 / 72.0
    textbox(s, x, 2.2, w, th + 0.1, [dict(t=title, sz=sz, b=True, color='FFFFFF', lnsp=0.98)], name='Заголовок')
    y = 2.2 + th + 0.35
    textbox(s, x, y, w, 0.45, [dict(t='Для сотрудников банка', sz=18, color='FFFFFF', alpha=85)], name='Подзаголовок')
    textbox(s, x, 6.45, w, 0.35, [dict(t='[дата] · Учебный центр', sz=12, color='FFFFFF', alpha=70)], name='Подпись')
    notes(s, 'Введение за полминуты. «Клиент, план, ошибка, перегрузка — в работе банка это каждый день, и не волноваться здесь невозможно. '
             'Приходить в себя быстрее — навык. Сегодня отработаем приёмы, а закрепят их 30 дней практики. И научимся поддержать коллегу, которому тяжело».')
    return dict(title=title, size=sz, lines=lines)


def slide_skills(prs, pal):
    lay = prs.slide_layouts.get_by_name('Default Layout')
    s = prs.slides.add_slide(lay)
    title = 'Стрессоустойчивость складывается из четырёх навыков: заметить, переключить, восстановиться, поддержать'
    sz, lines = heading(s, title)
    cards = [
        ('01', 'Заметить', 'Ловлю первый сигнал раньше срыва'),
        ('02', 'Переключить', 'За минуту возвращаю себя'),
        ('03', 'Восстановиться', 'Не коплю усталость'),
        ('04', 'Поддержать', 'Довожу коллегу до помощи'),
    ]
    x0, gap, w, h, y0 = 1.12, 0.3, (11.08 - 0.9) / 4, 3.45, 2.45
    nsz = min(fit(c[1], w - 0.56, (20, 19, 18, 17, 16), True, 1)[0] for c in cards)
    for i, (num, name, text) in enumerate(cards):
        x = x0 + i * (w + gap)
        hot = (i == 1)
        rrect(s, x, y0, w, h, 'accent1' if hot else 'bg2', shadow_color='accent1' if hot else None, shadow_alpha=35, name='Карточка ' + num)
        badge = rrect(s, x + 0.28, y0 + 0.3, 0.62, 0.62, 'FFFFFF' if hot else 'accent1', radius=0.22619,
                      shadow_color=None if hot else 'accent1', shadow_alpha=22, name='Номер ' + num)
        put_text(badge.text_frame, [dict(t=num, sz=14, b=True, color='accent1' if hot else 'FFFFFF', align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)
        textbox(s, x + 0.28, y0 + 1.25, w - 0.56, 0.45, [dict(t=name, sz=nsz, b=True, color='FFFFFF' if hot else 'tx1')], name='Навык ' + num)
        textbox(s, x + 0.28, y0 + 1.8, w - 0.56, 1.2, [dict(t=text, sz=14, color='FFFFFF' if hot else pal['muted'], lnsp=1.1)], name='Что это ' + num)
        if i < 3:  # small arrow between cards, as a step sequence
            ar = s.shapes.add_shape(MSO_SHAPE.CHEVRON, E(x + w + 0.07), E(y0 + h / 2 - 0.11), E(0.16), E(0.22))
            set_fill(ar, 'accent1')
            no_line(ar)
            shadow(ar, None)
            ar.name = 'Стрелка %d' % (i + 1)
    textbox(s, 1.12, 6.25, 11.08, 0.4, [dict(t='Теории — меньше 20 минут на весь день. Остальное время пробуем приёмы на себе и на рабочих ситуациях.', sz=13, color=pal['muted'])], name='Строка внизу')
    notes(s, '«Теории сегодня — меньше двадцати минут на весь день. Остальное время вы пробуете приёмы на себе и на рабочих ситуациях. '
             'Уйдёте с тремя личными планами, картой на 30 дней и пониманием, когда и куда идти за помощью».')
    return dict(title=title, size=sz, lines=lines)


def slide_zones(prs, pal):
    lay = prs.slide_layouts.get_by_name('Default Layout')
    s = prs.slides.add_slide(lay)
    title = '«Светофор» меряет недели, а не минуту: для минуты есть шкала 0–10'
    sz, lines = heading(s, title)
    zones = [
        ('green', 'Зелёная', 'В порядке', 'Ровное настроение, нормальный сон'),
        ('yellow', 'Жёлтая', 'Реагирую', 'Раздражительность, хуже сон'),
        ('orange', 'Оранжевая', 'Перегружен', 'Держится дольше и мешает работе'),
        ('red', 'Красная', 'Нужна помощь', 'Самому не справиться'),
    ]
    x0, gap, w, h, y0 = 1.12, 0.3, (11.08 - 0.9) / 4, 3.6, 2.35
    nsz = min(fit(z[2], w - 0.56, (20, 19, 18, 17, 16), True, 1)[0] for z in zones)
    for i, (key, zone, name, text) in enumerate(zones):
        x = x0 + i * (w + gap)
        rrect(s, x, y0, w, h, 'bg2', name='Зона ' + zone)
        lamp = s.shapes.add_shape(MSO_SHAPE.OVAL, E(x + 0.28), E(y0 + 0.32), E(0.95), E(0.95))
        set_fill(lamp, ZONE[key])
        no_line(lamp)
        shadow(lamp, ZONE[key], 45, blur=0.3, dist=0.08)
        lamp.name = 'Лампа ' + zone
        lamp.text_frame.text = ''
        textbox(s, x + 0.28, y0 + 1.5, w - 0.56, 0.3, [dict(t=zone.upper() + ' ЗОНА', sz=10.5, b=True, color=pal['muted'])], name='Подпись ' + zone)
        textbox(s, x + 0.28, y0 + 1.83, w - 0.56, 0.45, [dict(t=name, sz=nsz, b=True, color='tx1')], name='Название ' + zone)
        textbox(s, x + 0.28, y0 + 2.38, w - 0.56, 1.0, [dict(t=text, sz=14, color=pal['muted'], lnsp=1.1)], name='Признаки ' + zone)
    textbox(s, 1.12, 6.25, 11.08, 0.4, [dict(t='Зона — самооценка, а не диагноз. Оранжевую от красной отличит только специалист.', sz=13, color=pal['muted'])], name='Строка внизу')
    notes(s, 'Цвет — про недели, а не про момент: острый стресс бывает в любой зоне. '
             'Зона — самооценка, а не диагноз; оранжевую от красной отличит только специалист.')
    return dict(title=title, size=sz, lines=lines)


def main():
    template, image, out, key = sys.argv[1:5]
    pal = PALETTES[key]
    prs = Presentation(template)
    strip_package(prs, {'Default Layout', 'Full screen background image layout'})
    n = patch_theme(prs, pal)
    info = [slide_title(prs, pal, image), slide_skills(prs, pal), slide_zones(prs, pal)]
    prs.save(out)
    print('palette', key, '| theme replacements', n, '| layouts', [l.name for l in prs.slide_layouts])
    for i in info:
        print('  %2dpt  %d lines | %s' % (i['size'], len(i['lines']), ' / '.join(i['lines'])))


if __name__ == '__main__':
    main()
