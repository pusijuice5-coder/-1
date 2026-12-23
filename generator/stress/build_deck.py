# -*- coding: utf-8 -*-
"""The «Стресс-менеджмент» deck: 70 slides, appendix П1-П2 and the hidden spare slide 15-В.

usage: build_deck.py <template.pptx> <assets_dir> <notes.json|-> <out.pptx> [bank|teal|green] [media_dir]

Two looks. bank - the glass look: a light fluted-glass background, white cards with a soft shadow, the corporate
greens, cut-out pictures from assets/bank, handwritten remarks instead of the bright pills. teal and green - the
first look on the «We build Products» template. The words of the slides and the notes are the same in every look.

Headings are the approved ones from Struktura_novogo_treninga.md (section 3) and are not edited here:
check_deck.py compares them with the structure after every build, check_notes.py guards the trainer notes.
media_dir may hold taymer_15.mp4 (+ taymer_15_poster.png) for the break slides and scenaN.mp4
(+ scenaN_poster.jpg) for the three video slides; without a file the slide gets a placeholder.
"""
import os
import sys
import json
import atexit
import shutil
import tempfile

from pptx import Presentation
from pptx.util import Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decklib import (PALETTES, ZONE, X0, CW, X1, SW, SH, E, EMU, SLACK, fit, wrap, balance, typo, text_w, line_h, block_h,   # noqa: E402
                     patch_theme, strip_package, set_fill, set_line, no_line, shadow, rrect, card, oval,
                     chevron, arrow_right, put_text, textbox, label, picture_fill, hide_slide, audit_text,
                     set_style, soft_shadow, picture_fit, grad_fill, set_background, drop_master_shape, set_descr)
from slide_map import MAP   # noqa: E402
from handwrite import remark   # noqa: E402

M = MSO_ANCHOR.MIDDLE
# Line breaks set by hand where the automatic balance splits a phrase. Only the breaks differ from the approved heading.
BREAKS = {
    '8': 'Навык 1. Заметить:\nкто ловит первый сигнал,\nтот успевает сработать\nдо срыва',
    '10': 'Тело отвечает на трудную задачу двумя волнами —\nэто мобилизация, а не поломка',
    '18': 'Навык 2. Переключить:\nза минуту вернуть себя —\nсначала телом,\nпотом паузой\nи проверкой мысли',
    '36': 'У трудного разговора одна схема:\nвыслушать — признать чувство — уточнить суть —\nрешить или объяснить — завершить',
    '37': 'Граница звучит спокойно —\nи за ней есть следующий шаг по правилам банка',
    '39': 'Улыбка поверх злости связана с выгоранием —\nпробуем сменить взгляд',
    '40': 'Схему закрепляем в игре:\nкаждый — «сотрудник» один раз, уровень выбирает сам',
    '41': 'Минута восстановления: этот разговор закончен,\nследующий человек — новый',
    '48': 'Навык 3. Восстановиться:\nкороткие паузы днём\nи точка в конце дня\nне дают усталости копиться',
    '55': 'Навык 4. Поддержать:\nя не психолог —\nмоя задача заметить,\nвыслушать и довести\nдо помощи',
    '68': 'Письмо себе вы откроете через месяц —\nна встрече группы [дата]',
}
C = PP_ALIGN.CENTER
GAP = 0.3
RED_TINT = 'FDE8E9'
# The three doors of help: slide 60 and the slides of the meeting in a month show the same words.
DOORS = (dict(k='В банке', t='Руководитель или HR', f='[кто, контакт]'),
         dict(k='Специалист', t='Врач или психолог', f='[как выбрать]'),
         dict(k='103', t='Прямая угроза жизни — или сомневаюсь, есть ли она', red=True))
DOORS_FOOT = 'К специалисту можно идти сразу, не сообщая в банк'
# A label that carries a name keeps its capital letter when it is written by hand (the glass look).
HAND = {'ОПЫТ «НАЙДИ ТОРМОЗ»': 'Опыт «Найди тормоз»'}
# What the cut-out pictures show: the alternative text of the picture.
PICTURES = {
    'cover_01_pribor': 'прибор: стрелка вернулась в зелёную зону', 'cover_08_datchik': 'датчик первого сигнала',
    'cover_18_tumbler': 'тумблер переключён', 'cover_34_okno': 'окно обслуживания и очередь',
    'cover_48_batareya': 'батарея на зарядке', 'cover_55_most': 'мост между двумя людьми',
    'cover_v1_kalendar': 'календарь на 30 клеток и письмо',
}


class Deck(object):
    def __init__(self, template, key, assets, notes, media):
        self.pal = PALETTES[key]
        self.glass = bool(self.pal.get('glass'))
        set_style(self.pal)
        self.assets = assets
        self.notes = notes
        self.media = media
        self.prs = Presentation(template)
        strip_package(self.prs, {'Default Layout', 'No title layout' if self.glass else 'Full screen background image layout'})
        self.theme_hits = patch_theme(self.prs, self.pal)
        self.inset = self.pal.get('inset', 'FFFFFF')                      # a field inside a card
        self.accent_text = self.pal['main'] if self.glass else 'accent1'   # a coloured word in a text
        self.hbold = not self.glass                                        # headings: bold on the template, regular on the glass
        if self.glass:
            set_background(self.prs, self.asset('bg_glass.jpg'))
            for decoration in ('Straight Connector 10', 'Rectangle 6'):     # the top line of the template and its glow
                drop_master_shape(self.prs, decoration)
            self.scratch = tempfile.mkdtemp(prefix='remarks_')       # the drawn remarks; the folder goes away with the process
            atexit.register(shutil.rmtree, self.scratch, True)
        self.info = []
        self.content = []
        self.section = ''
        self.map = MAP              # slide -> (time, pages of the workbook): the head of the notes
        self.breaks = BREAKS        # slide -> the heading with line breaks set by hand

    # ------------------------------------------------------------ basics
    def asset(self, name):
        """A picture of the deck. The glass look takes its own cut-out version from assets/bank when there is one."""
        if self.glass:
            for cand in (name, os.path.splitext(name)[0] + '.png'):
                path = os.path.join(self.assets, 'bank', cand)
                if os.path.isfile(path):
                    return path
        return os.path.join(self.assets, name)

    def media_file(self, name):
        """A video or its poster. The glass look takes its own version from media/bank when there is one."""
        if not self.media:
            return ''
        if self.glass and os.path.isfile(os.path.join(self.media, 'bank', name)):
            return os.path.join(self.media, 'bank', name)
        return os.path.join(self.media, name)

    def note_text(self, n):
        time, pages = self.map[n]
        head = 'Время: ' + time + ('\nТетрадь: ' + pages if pages else '')
        d = self.notes.get(n)
        if not d:
            return head
        parts = [head]
        for key, cap in (('say', 'ГОВОРЮ'), ('do', 'ДЕЛАЮ'), ('trainer', 'ДЛЯ ТРЕНЕРА')):
            t = (d.get(key) or '').strip()
            if t:
                parts.append(cap + '\n' + t)
        return '\n\n'.join(parts)

    def _register(self, s, n, title, sz, lines):
        s._element.cSld.set('name', 'Слайд ' + n)
        s.notes_slide.notes_text_frame.text = self.note_text(n)
        self.info.append(dict(n=n, title=title, size=sz, lines=len(lines)))

    def _by_hand(self, n, title, w, sizes, bold=True):
        """Lines from BREAKS at the largest size they fit. The words must be the approved heading."""
        text = self.breaks[n]
        assert text.replace('\n', ' ') == title, 'BREAKS[%s] differs from the heading' % n
        lines = typo(text).split('\n')
        for sz in sizes:
            if all(text_w(x, sz, bold) <= w * 0.97 for x in lines):
                return sz, lines
        raise ValueError('BREAKS[%s] does not fit' % n)

    def new(self, n, title):
        """Content slide: heading in the title placeholder, footer tag, notes. Returns (slide, top of content)."""
        s = self.prs.slides.add_slide(self.prs.slide_layouts.get_by_name('Default Layout'))
        hb = self.hbold
        # the glass look sets the heading in the regular weight, so it can be larger
        tiers = (((28, 26, 24, 22), 2), ((22, 21, 20), 3)) if hb else (((32, 30, 28, 26, 24), 2), ((24, 23, 22, 21, 20), 3))
        if n in self.breaks:
            sz, lines = self._by_hand(n, title, CW - 0.2, tiers[0][0] + tiers[1][0], hb)
        else:
            for sizes, ml in tiers:
                sz, lines = fit(title, CW - 0.2, sizes, hb, ml)
                if len(lines) <= ml:
                    break
            lines = balance(title, CW - 0.2, sz, hb, len(lines))
        t = s.shapes.title
        t.text_frame.clear()
        put_text(t.text_frame, [dict(t='\n'.join(lines), sz=sz, b=hb, color='tx1', lnsp=1.0, typo=False)], anchor=MSO_ANCHOR.TOP)
        self._register(s, n, title, sz, lines)
        textbox(s, X0, 7.02, 6.0, 0.25, [dict(t=self.section, sz=9.5, color=self.pal['muted'], typo=False)], name='Раздел')
        textbox(s, X1 - 1.0, 7.02, 1.0, 0.25, [dict(t=n, sz=9.5, color=self.pal['muted'], align=PP_ALIGN.RIGHT, typo=False)], name='Номер')
        bottom = 0.58 + len(lines) * line_h(sz)
        self.content.append((s, bottom))
        return s, max(1.62, bottom + 0.42)

    def settle(self, floor=6.85, share=0.42, most=0.6):
        """Move the content of every slide down a little so the free space is split above and below it."""
        for s, head in self.content:
            shapes = [sh for sh in s.shapes if not sh.is_placeholder and sh.name not in ('Раздел', 'Номер')]
            if not shapes:
                continue
            top = min(sh.top for sh in shapes) / float(EMU)
            bottom = max(sh.top + sh.height for sh in shapes) / float(EMU)
            above = top - head
            free = above + (floor - bottom)
            shift = min(most, free * share - above)
            if shift < 0.05:
                continue
            for sh in shapes:
                sh.top = sh.top + E(shift)

    def full(self, n, title, image, tag, sub=None, thoughts=None, foot=None, tw=6.3):
        """Title or block cover on a full-screen picture (the glass look: a white panel, see cover())."""
        if self.glass:
            return self.cover(n, title, image, tag, sub, thoughts, foot, tw)
        s = self.prs.slides.add_slide(self.prs.slide_layouts.get_by_name('Full screen background image layout'))
        ph = [p for p in s.placeholders if p.placeholder_format.idx == 22][0]
        ph.insert_picture(self.asset(image))
        x = 0.95
        wtag = text_w(tag, 11, True) + 0.5
        pill = rrect(s, x, 1.25 if thoughts else 1.55, wtag, 0.4, self.pal['bright'], radius=0.5, name='Метка')
        label(pill, tag, 11, self.pal['dark'])
        y = (1.25 if thoughts else 1.55) + 0.65
        sizes = (34, 32, 30, 28, 26) if thoughts else (40, 38, 36, 34, 32, 30, 28)
        if n in self.breaks:
            sz, lines = self._by_hand(n, title, tw, sizes)
        else:
            sz, lines = fit(title, tw, sizes, True, 5)
            lines = balance(title, tw, sz, True, len(lines))
        th = len(lines) * sz * 1.08 / 72.0
        textbox(s, x, y, tw + 0.3, th + 0.1, [dict(t='\n'.join(lines), sz=sz, b=True, color='FFFFFF', lnsp=0.98, typo=False)], name='Заголовок')
        y += th + 0.35
        if sub:
            textbox(s, x, y, tw, 0.45, [dict(t=sub, sz=18, color='FFFFFF', alpha=85)], name='Подзаголовок')
        if thoughts:
            y += 0.05
            for i, th_text in enumerate(thoughts):
                tsz, tl = fit(th_text, tw - 0.42, (17, 16, 15), False, 2)
                hh = len(tl) * line_h(tsz)
                oval(s, x + 0.02, y + line_h(tsz) / 2 - 0.07, 0.14, self.pal['bright'], name='Точка %d' % (i + 1))
                textbox(s, x + 0.42, y, tw - 0.42, hh + 0.05, [dict(t=th_text, sz=tsz, color='FFFFFF', alpha=92)], name='Мысль %d' % (i + 1))
                y += hh + 0.2
        if foot:
            textbox(s, x, 6.45, tw, 0.35, [dict(t=foot, sz=12, color='FFFFFF', alpha=70)], name='Подпись')
        self._register(s, n, title, sz, lines)
        return s

    def cover(self, n, title, image, tag, sub=None, thoughts=None, foot=None, tw=6.3):
        """Glass look: the title or a block cover - a white panel over the glass, the object steps over its right edge."""
        s = self.prs.slides.add_slide(self.prs.slide_layouts.get_by_name('No title layout'))
        px, py, pw, ph = 0.62, 0.45, SW - 1.24, SH - 0.9
        card(s, px, py, pw, ph, 'bg2', r_in=0.4, name='Панель')
        x = px + 0.62
        y = py + 0.5
        self.tag(s, x, y + 0.12, tag)
        y += 0.8
        sizes = (32, 30, 28, 26) if thoughts else (40, 38, 36, 34, 32, 30, 28)
        if n in self.breaks:
            sz, lines = self._by_hand(n, title, tw, sizes, False)
        else:
            sz, lines = fit(title, tw, sizes, False, 5)
            lines = balance(title, tw, sz, False, len(lines))
        th = len(lines) * line_h(sz)
        textbox(s, x, y, tw + 0.3, th + 0.1, [dict(t='\n'.join(lines), sz=sz, b=False, color='tx1', lnsp=1.0, typo=False)], name='Заголовок')
        y += th + 0.32
        if sub:
            textbox(s, x, y, tw, 0.45, [dict(t=sub, sz=18, color=self.pal['muted'])], name='Подзаголовок')
        if thoughts:
            for i, th_text in enumerate(thoughts):
                tsz, tl = fit(th_text, tw - 0.42, (17, 16, 15), False, 2)
                hh = len(tl) * line_h(tsz)
                oval(s, x + 0.02, y + line_h(tsz) / 2 - 0.07, 0.14, self.pal['bright'], name='Точка %d' % (i + 1))
                textbox(s, x + 0.42, y, tw - 0.42, hh + 0.05, [dict(t=th_text, sz=tsz, color='tx1')], name='Мысль %d' % (i + 1))
                y += hh + 0.18
        if foot:
            textbox(s, x, py + ph - 0.85, tw, 0.35, [dict(t=foot, sz=12, color=self.pal['muted'])], name='Подпись')
        ox = x + tw + 0.3
        what = PICTURES.get(os.path.splitext(image)[0], '')
        picture_fit(s, self.asset(image), ox, py + 0.55, SW - 0.22 - ox, ph - 1.1, name='Иллюстрация' + (': ' + what if what else ''),
                    halign='right', descr=what or None)
        self._register(s, n, title, sz, lines)
        return s

    # ------------------------------------------------------------ pieces
    def tag(self, s, x, y, text, name='Метка'):
        """The small label over a block: a bright pill, in the glass look - a handwritten remark. Returns its width."""
        if self.glass:
            words = HAND.get(text) or (text[0] + text[1:].lower())
            path, w, h = remark(words, self.pal['main'], self.scratch, pt=23)
            pic = s.shapes.add_picture(path, E(x - 0.04), E(y - 0.03), E(w), E(h))
            pic.rotation = -2.0
            pic.name = name
            set_descr(pic, words)
            return w
        w = text_w(text, 11, True) + 0.5
        pill = rrect(s, x, y, w, 0.4, self.pal['bright'], radius=0.5, name=name)
        label(pill, text, 11, self.pal['dark'])
        return w

    def pic(self, s, image, x, y, w, h, name, focus=(0.5, 0.5), pad=0.24):
        """An illustration in its box: cropped to fill it, in the glass look - the cut-out object on a soft green tile."""
        if not self.glass:
            return picture_fill(s, self.asset(image), x, y, w, h, name=name, focus=focus)
        tile = card(s, x, y, w, h, self.pal['tile_bottom'], name='Плитка', lift=True)
        grad_fill(tile, self.pal['tile_top'], self.pal['tile_bottom'])
        return picture_fit(s, self.asset(image), x + pad, y + pad, w - 2 * pad, h - 2 * pad, name=name,
                           descr=name.replace('Иллюстрация: ', ''))

    def chips(self, s, texts, y=6.2, x=X0, sz=13, h=0.46, fill='bg2', color='tx1', center=False):
        """Row of pills (timing, rules of the round)."""
        widths = [text_w(typo(t), sz, True) + 0.5 for t in texts]
        total = sum(widths) + 0.2 * (len(texts) - 1)
        if total > CW:      # shrink the font until the row fits
            for sz in (12, 11.5, 11, 10.5, 10):
                widths = [text_w(typo(t), sz, True) + 0.44 for t in texts]
                total = sum(widths) + 0.2 * (len(texts) - 1)
                if total <= CW:
                    break
        cx = X0 + (CW - total) / 2 if center else x
        for i, (t, w) in enumerate(zip(texts, widths)):
            p = rrect(s, cx, y, w, h, fill, radius=0.5, name='Плашка %d' % (i + 1))
            label(p, t, sz, color)
            cx += w + 0.2
        return y + h

    def foot(self, s, text, y=6.28, sz=14, color=None, bold=False, w=CW, x=X0):
        fsz, lines = fit(text, w, (sz, sz - 1, sz - 2), bold, 2)
        textbox(s, x, y, w, len(lines) * line_h(fsz) + 0.05, [dict(t=text, sz=fsz, b=bold, color=color or self.pal['muted'])], name='Строка внизу')

    def kicker(self, s, x, y, w, text, color=None, sz=10.5, name='Подпись'):
        textbox(s, x, y, w, 0.28, [dict(t=text.upper(), sz=sz, b=True, color=color or self.pal['muted'], typo=False)], name=name)

    def badge(self, s, x, y, text, hot=False, d=0.62, sz=14, fill=None, color=None):
        if self.glass and fill is None:        # the button of the bank: bright green, dark figure - on a white and on a dark card
            b = rrect(s, x, y, d, d, self.pal['bright'], radius=0.26, name='Номер ' + text)
            label(b, text, sz, color or self.pal['dark'])
            return b
        b = rrect(s, x, y, d, d, fill or ('FFFFFF' if hot else 'accent1'), radius=0.22619,
                  shadow_color=None if hot else 'accent1', shadow_alpha=22, name='Номер ' + text)
        label(b, text, sz, color or ('accent1' if hot else 'FFFFFF'))
        return b

    def _card_need(self, it, inner, ts, bs, pad, tmax):
        y = pad
        if it.get('num'):
            y += it.get('bd', 0.62) + 0.3
        if it.get('lamp'):
            y += 0.95 + 0.25
        if it.get('kicker'):
            y += 0.33
        if it.get('title'):
            y += len(wrap(typo(it['title']), inner, ts, True)) * line_h(ts) + 0.14
        if it.get('text'):
            y += len(wrap(typo(it['text']), inner, bs, False)) * line_h(bs, 1.1) + 0.1
        if it.get('field'):
            y += len(wrap(it['field'], inner, 11, False)) * line_h(11) + 0.1
        return y + pad - 0.1

    def cards(self, s, items, top, h, x=X0, w=CW, gap=GAP, chev=False, pad=0.28,
              tsizes=(20, 19, 18, 17, 16, 15, 14, 13), bsizes=(14, 13, 12), tmax=3, name='Карточка'):
        """Row of equal cards. item: num | lamp, kicker, title, text, field, hot, fill, dash."""
        n = len(items)
        cw = (w - gap * (n - 1)) / n
        inner = cw - 2 * pad
        ts, bs = tsizes[-1], bsizes[-1]
        done = False
        for b in bsizes:
            for i in range(len(tsizes)):
                titles = [it['title'] for it in items if it.get('title')]
                t = min([fit(tt, inner, tsizes[i:], True, tmax, SLACK)[0] for tt in titles] or [tsizes[i]])
                roomy = all(text_w(x, b, False) <= inner * SLACK       # no word or glued chain wider than the card
                            for it in items if it.get('text') for x in typo(it['text']).replace('\n', ' ').split(' '))
                if (roomy or b == bsizes[-1]) and max(self._card_need(it, inner, t, b, pad, tmax) for it in items) <= h:
                    ts, bs, done = t, b, True
                    break
            if done:
                break
        for i, it in enumerate(items):
            cx = x + i * (cw + gap)
            hot = it.get('hot')
            fill = it.get('fill') or ('accent1' if hot else 'bg2')
            if it.get('dash'):
                c = card(s, cx, top, cw, h, None, name='%s %d' % (name, i + 1))
                set_line(c, self.pal['main'], 1.5, 'dash')
            else:
                card(s, cx, top, cw, h, fill, shadow_color='accent1' if hot else None, shadow_alpha=35, name='%s %d' % (name, i + 1), lift=True)
            fg = 'FFFFFF' if hot else 'tx1'
            sub = 'FFFFFF' if hot else self.pal['muted']
            y = top + pad
            if it.get('num'):
                bd = it.get('bd', 0.62)
                self.badge(s, cx + pad, y, it['num'], hot=hot, d=bd, sz=14 if bd >= 0.6 else 12)
                y += bd + 0.3
            if it.get('lamp'):
                oval(s, cx + pad, y + 0.02, 0.95, ZONE[it['lamp']], name='Лампа %d' % (i + 1), glow=ZONE[it['lamp']])
                y += 0.95 + 0.25
            if it.get('kicker'):
                self.kicker(s, cx + pad, y, inner, it['kicker'], color=sub, name='Подпись %d' % (i + 1))
                y += 0.33
            if it.get('title'):
                th = len(wrap(typo(it['title']), inner, ts, True)) * line_h(ts)
                textbox(s, cx + pad, y, inner, th + 0.05, [dict(t=it['title'], sz=ts, b=True, color=fg)], name='Название %d' % (i + 1))
                y += th + 0.14
            if it.get('text'):
                bh = len(wrap(typo(it['text']), inner, bs, False)) * line_h(bs, 1.1)
                textbox(s, cx + pad, y, inner, bh + 0.05, [dict(t=it['text'], sz=bs, color=sub, lnsp=1.1)], name='Текст %d' % (i + 1))
                y += bh + 0.1
            if it.get('field'):
                textbox(s, cx + pad, y, inner, 0.5, [dict(t=it['field'], sz=11, color=sub, typo=False, alpha=85 if hot else None)], name='Поле %d' % (i + 1))
            if chev and i < n - 1:
                chevron(s, cx + cw + (gap - 0.16) / 2, top + h / 2 - 0.11, name='Стрелка %d' % (i + 1))
        return ts, bs

    def strip(self, s, steps, y, h=0.62, x=X0, w=CW, sz=13):
        """Compact line of steps under a video."""
        n = len(steps)
        gap = 0.34
        cw = (w - gap * (n - 1)) / n
        fs = min(fit(t, cw - 0.3, (sz, sz - 1, sz - 2, sz - 3), True, 2)[0] for t in steps)
        for i, t in enumerate(steps):
            cx = x + i * (cw + gap)
            p = card(s, cx, y, cw, h, 'bg2', r_in=0.16, name='Шаг %d' % (i + 1))
            label(p, t, fs, 'tx1', inset=(0.12, 0, 0.12, 0))
            if i < n - 1:
                chevron(s, cx + cw + (gap - 0.14) / 2, y + h / 2 - 0.09, w=0.14, h=0.18, name='Стрелка %d' % (i + 1))

    def columns(self, s, cols, top, h, x=X0, w=CW, gap=GAP, tsz=20, isz=16):
        """Comparison columns: {title, mark (hex), items [..] | text, hot}."""
        n = len(cols)
        cw = (w - gap * (n - 1)) / n
        pad = 0.32
        for i, c in enumerate(cols):
            cx = x + i * (cw + gap)
            hot = c.get('hot')
            card(s, cx, top, cw, h, 'accent1' if hot else 'bg2', shadow_color='accent1' if hot else None, shadow_alpha=35, name='Колонка %d' % (i + 1))
            fg = 'FFFFFF' if hot else 'tx1'
            y = top + pad
            if c.get('mark'):
                oval(s, cx + pad, y + 0.06, 0.24, c['mark'], name='Метка %d' % (i + 1))
                textbox(s, cx + pad + 0.38, y, cw - 2 * pad - 0.38, 0.4, [dict(t=c['title'], sz=tsz, b=True, color=fg)], name='Заголовок колонки %d' % (i + 1))
            else:
                textbox(s, cx + pad, y, cw - 2 * pad, 0.4, [dict(t=c['title'], sz=tsz, b=True, color=fg)], name='Заголовок колонки %d' % (i + 1))
            y += line_h(tsz) + 0.25
            if c.get('items'):
                paras = [dict(t=t, sz=isz, color=fg, lnsp=1.05, bef=0 if j == 0 else 7) for j, t in enumerate(c['items'])]
                textbox(s, cx + pad, y, cw - 2 * pad, h - (y - top) - pad, paras, name='Список %d' % (i + 1))
            if c.get('text'):
                fs, _ = fit(c['text'], cw - 2 * pad, (isz + 2, isz + 1, isz, isz - 1, isz - 2), False, 4)
                textbox(s, cx + pad, y, cw - 2 * pad, h - (y - top) - pad, [dict(t=c['text'], sz=fs, color=fg, lnsp=1.08)], name='Текст колонки %d' % (i + 1))

    def plan(self, s, top, num, k1, t1, k2, t2, example=None, extra=None):
        """One design for the six «если — то» plans (and the anchor formula)."""
        if num:
            self.tag(s, X0, top, 'МОЙ ПЛАН «ЕСЛИ — ТО» № %d' % num, name='Метка плана')
            top += 0.62
        h = 2.25 if (example or extra) else 2.6
        aw = 0.62
        cw = (CW - aw - 0.3) / 2
        pad = 0.36
        s1 = fit(t1, cw - 2 * pad, (26, 24, 22, 20, 18), True, 3)[0]
        s2 = fit(t2, cw - 2 * pad, (26, 24, 22, 20, 18), True, 3)[0]
        fs = min(s1, s2)
        for i, (k, t, hot) in enumerate(((k1, t1, False), (k2, t2, True))):
            cx = X0 + i * (cw + aw + 0.3)
            card(s, cx, top, cw, h, 'accent1' if hot else 'bg2', shadow_color='accent1' if hot else None, shadow_alpha=35, name='Часть плана %d' % (i + 1))
            self.kicker(s, cx + pad, top + 0.3, cw - 2 * pad, k, color='FFFFFF' if hot else self.pal['main'], sz=13, name='Слово %d' % (i + 1))
            textbox(s, cx + pad, top + 0.78, cw - 2 * pad, h - 1.0, [dict(t=t, sz=fs, b=True, color='FFFFFF' if hot else 'tx1', lnsp=1.02)], name='Текст плана %d' % (i + 1))
        arrow_right(s, X0 + cw + 0.15 + (aw - 0.55) / 2, top + h / 2 - 0.17, name='Стрелка')
        y = top + h + 0.32
        if example:
            textbox(s, X0, y, CW, 0.7, [dict(runs=[dict(t='Пример (замените своим): ', b=True, color=self.pal['muted']), dict(t=example, color=self.pal['muted'])], sz=15, lnsp=1.05)], name='Пример')
        if extra:
            self.strip(s, extra, y, h=0.66, sz=12)
        return y

    def measure(self, s, top, tag, action, h=2.5, k=('до', 'после')):
        """Number -> action -> number."""
        if tag:
            self.tag(s, X0, top, tag)
            top += 0.62
        nw, aw = 2.45, 0.62
        mw = CW - 2 * nw - 2 * aw - 0.6
        xs = (X0, X0 + nw + aw + 0.3, X0 + nw + aw + 0.3 + mw + aw + 0.3)
        for i, kk in ((0, k[0]), (2, k[1])):
            card(s, xs[i], top, nw, h, 'bg2', name='Число ' + kk)
            self.kicker(s, xs[i] + 0.3, top + 0.28, nw - 0.6, kk, sz=12, name='Подпись ' + kk)
            textbox(s, xs[i] + 0.3, top + 0.7, nw - 0.6, 0.6, [dict(t='число', sz=26, b=True, color='tx1')], name='Слово ' + kk)
            box = card(s, xs[i] + 0.3, top + h - 0.95, nw - 0.6, 0.62, self.inset, r_in=0.12, name='Поле ' + kk)
            label(box, '0–10', 13, self.pal['muted'], bold=False)
        card(s, xs[1], top, mw, h, 'accent1', shadow_color='accent1', shadow_alpha=35, name='Действие')
        fs, ls = fit(action, mw - 0.72, (24, 22, 20, 18, 17, 16), True, 4)
        tb = textbox(s, xs[1] + 0.36, top + 0.2, mw - 0.72, h - 0.4, [dict(t=action, sz=fs, b=True, color='FFFFFF', lnsp=1.03)], anchor=M, name='Что делаю')
        arrow_right(s, xs[0] + nw + 0.15 + (aw - 0.55) / 2, top + h / 2 - 0.17, name='Стрелка 1')
        arrow_right(s, xs[1] + mw + 0.15 + (aw - 0.55) / 2, top + h / 2 - 0.17, name='Стрелка 2')
        return top + h

    def video(self, s, top, num, secs, who, quote, under_steps=None, under_text=None):
        """Video frame on the left, the line on the right, steps or a question under it."""
        vw, vh = 5.9, 3.32
        path = self.media_file('scena%d.mp4' % num)
        poster = self.media_file('scena%d_poster.jpg' % num)
        if self.glass:                 # the video lies on a white card, like a photo in a frame
            card(s, X0 - 0.13, top - 0.13, vw + 0.26, vh + 0.26, 'bg2', r_in=0.16, name='Рамка видео')
        if path and os.path.isfile(path) and os.path.isfile(poster):
            mv = s.shapes.add_movie(path, E(X0), E(top), E(vw), E(vh), poster_frame_image=poster, mime_type='video/mp4')
            mv.name = 'Видеосцена %d' % num
        else:
            fr = card(s, X0, top, vw, vh, self.pal['dark'], r_in=0.2, name='Место для видеосцены %d' % num)
            tri = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, E(X0 + vw / 2 - 0.3), E(top + vh / 2 - 0.55), E(0.7), E(0.6))
            tri.rotation = 90
            set_fill(tri, self.pal['bright'])
            no_line(tri)
            shadow(tri, None)
            tri.name = 'Значок видео'
            textbox(s, X0, top + vh / 2 + 0.3, vw, 0.4, [dict(t='Видеосцена № %d — вставьте файл scena%d.mp4' % (num, num), sz=12, color='FFFFFF', alpha=80, align=C)], name='Подпись места')
        rx = X0 + vw + 0.45
        rw = X1 - rx
        self.kicker(s, rx, top + 0.1, rw, 'Видеосцена № %d · %d секунд' % (num, secs), color=self.pal['main'], sz=12, name='Метка сцены')
        textbox(s, rx, top + 0.5, rw, 0.4, [dict(t=who, sz=15, color=self.pal['muted'])], name='Кто в кадре')
        qs, ql = fit(quote, rw, (28, 26, 24, 22, 20), True, 4)
        textbox(s, rx, top + 1.05, rw, len(ql) * line_h(qs) + 0.1, [dict(t=quote, sz=qs, b=True, color='tx1', lnsp=1.02)], name='Реплика')
        y = top + vh + 0.28
        if under_steps:
            self.strip(s, under_steps, y, h=0.66)
        if under_text:
            b = card(s, X0, y, CW, 0.66, 'bg2', r_in=0.16, name='Вопрос под видео')
            label(b, under_text, 16, 'tx1', inset=(0.3, 0, 0.3, 0))

    def pause(self, n, title, back_at, tag, minutes):
        """Break slide: when we continue, a countdown, a picture."""
        s, top = self.new(n, title)
        self.tag(s, X0, top, tag)
        path = self.media_file('taymer_%d.mp4' % minutes)
        poster = self.media_file('taymer_%d_poster.png' % minutes)
        when = 'Продолжаем в ' + back_at
        if path and os.path.isfile(path) and os.path.isfile(poster):
            # with a countdown: the time in one line, the timer under it, as tall as the picture on the right
            sz = fit(when, 6.7, (44, 42, 40, 38, 36), True, 1)[0]
            textbox(s, X0, top + 0.62, 6.8, line_h(sz) + 0.1, [dict(t=when, sz=sz, b=True, color=self.accent_text)], name='Когда продолжаем')
            vy, vw = top + 0.62 + line_h(sz) + 0.35, 5.6
            vh = vw * 360 / 960.0
            pad = 0.13 if self.glass else 0.0
            if self.glass:             # the timer lies on a white card, as the video scenes do
                vy += 0.08
                card(s, X0 - pad, vy - pad, vw + 2 * pad, vh + 2 * pad, 'bg2', r_in=0.16, name='Рамка таймера')
            mv = s.shapes.add_movie(path, E(X0), E(vy), E(vw), E(vh), poster_frame_image=poster, mime_type='video/mp4')
            mv.name = 'Таймер %d минут' % minutes
            textbox(s, X0, vy + vh + pad + 0.12, vw, 0.3, [dict(t='Таймер: нажмите, чтобы запустить', sz=12, color=self.pal['muted'])], name='Подпись таймера')
        else:
            textbox(s, X0, top + 0.7, 6.6, 1.7, [dict(t=when, sz=48, b=True, color=self.accent_text)], name='Когда продолжаем')
        self.pic(s, 'm_break_chashka.jpg', X1 - 3.9, top, 3.9, 4.25, 'Иллюстрация: чашка у окна')
        return s

    def rows(self, s, top, rows, h=0.82, gap=0.16, x=X0, w=CW, num=True, sz=17):
        """Vertical list of step rows."""
        inner = w - (1.05 if num else 0.6) - 0.3
        fs = min(fit(t, inner, (sz, sz - 1, sz - 2, sz - 3, sz - 4), True, 2)[0] for t in rows)
        for i, t in enumerate(rows):
            y = top + i * (h + gap)
            card(s, x, y, w, h, 'bg2', r_in=0.18, name='Строка %d' % (i + 1))
            if num:
                self.badge(s, x + 0.2, y + (h - 0.46) / 2, '%d' % (i + 1), d=0.46, sz=13)
            textbox(s, x + (0.9 if num else 0.3), y, inner, h, [dict(t=t, sz=fs, b=True, color='tx1', lnsp=1.02)], anchor=M, name='Шаг %d' % (i + 1))
        return top + len(rows) * (h + gap) - gap


    def selftest(self, n, title, tag, big, what, points):
        """A big number on the left, two or three rules on the right."""
        d = self
        s, top = d.new(n, title)
        lw = 3.5
        hh = 4.0
        card(s, X0, top + 0.15, lw, hh, 'accent1', shadow_color='accent1', shadow_alpha=35, name='Самотест')
        d.kicker(s, X0 + 0.36, top + 0.5, lw - 0.7, tag, color='FFFFFF', sz=12, name='Название самотеста')
        textbox(s, X0 + 0.36, top + 0.85, lw - 0.7, 1.6, [dict(t=big, sz=96, b=True, color='FFFFFF')], name='Крупное число')
        textbox(s, X0 + 0.36, top + 2.75, lw - 0.72, 1.2, [dict(t=what, sz=20, b=True, color='FFFFFF', lnsp=1.05)], name='Что считаем')
        rx = X0 + lw + GAP
        rh = (hh - 0.2 * (len(points) - 1)) / len(points)
        fs = min(fit(p, X1 - rx - 1.3, (22, 20, 18, 17, 16), True, 2)[0] for p in points)
        for i, p in enumerate(points):
            y = top + 0.15 + i * (rh + 0.2)
            card(s, rx, y, X1 - rx, rh, 'bg2', name='Правило %d' % (i + 1))
            d.badge(s, rx + 0.3, y + (rh - 0.5) / 2, '%d' % (i + 1), d=0.5, sz=13)
            textbox(s, rx + 1.05, y, X1 - rx - 1.3, rh, [dict(t=p, sz=fs, b=True, color='tx1', lnsp=1.03)], anchor=M, name='Текст правила %d' % (i + 1))
        return s

    def doors(self, s, top, doors):
        """Three doors of help: {k, t, f - a field, red}. Returns the bottom of the cards."""
        d = self
        muted = self.pal['muted']
        cw3 = (CW - GAP * 2) / 3
        dh = 3.45
        for i, dd in enumerate(doors):
            cx = X0 + i * (cw3 + GAP)
            red = dd.get('red')
            card(s, cx, top + 0.15, cw3, dh, RED_TINT if red else 'bg2', name='Дверь %d' % (i + 1), lift=True)
            door = s.shapes.add_shape(MSO_SHAPE.ROUND_2_SAME_RECTANGLE, E(cx + 0.32), E(top + 0.45), E(0.52), E(0.78))
            set_fill(door, ZONE['red'] if red else 'accent1')
            no_line(door)
            shadow(door, None)
            door.name = 'Значок двери %d' % (i + 1)
            oval(s, cx + 0.32 + 0.36, top + 0.45 + 0.42, 0.08, 'FFFFFF', name='Ручка %d' % (i + 1))
            textbox(s, cx + 1.05, top + 0.52, cw3 - 1.3, 0.7, [dict(t=dd['k'], sz=30 if red else 24, b=True, color=ZONE['red'] if red else 'tx1')], anchor=M, name='Название двери %d' % (i + 1))
            tb = textbox(s, cx + 0.32, top + 1.6, cw3 - 0.64, 1.3, [dict(t=dd['t'], sz=19, b=True, color='tx1', lnsp=1.05)], name='Кто за дверью %d' % (i + 1))
            if dd.get('f'):
                textbox(s, cx + 0.32, top + 0.15 + dh - 0.6, cw3 - 0.64, 0.35, [dict(t=dd['f'], sz=12, color=muted, typo=False)], name='Поле двери %d' % (i + 1))
        return top + 0.15 + dh


    def next_steps(self, s, top, rows, image, image_name):
        """The final table «когда - кто - что»: three rows, the first one is the step of tomorrow; a picture on the right."""
        d = self
        pal = self.pal
        pw = 3.4
        tw = CW - pw - GAP
        widths = (2.35, 2.15, tw - 2.35 - 2.15)
        heads = ('когда', 'кто', 'что')
        xx = X0
        for j, hd in enumerate(heads):
            d.kicker(s, xx + 0.3, top + 0.05, widths[j] - 0.3, hd, color=pal['main'], sz=12, name='Шапка: ' + hd)
            xx += widths[j]
        rh = 1.08
        for i, r in enumerate(rows):
            y = top + 0.42 + i * (rh + 0.16)
            hot = (i == 0)
            card(s, X0, y, tw, rh, 'accent1' if hot else 'bg2', r_in=0.18, shadow_color='accent1' if hot else None, shadow_alpha=30, name='Шаг %d' % (i + 1))
            xx = X0
            for j, t in enumerate(r):
                fs = fit(t, widths[j] - 0.45, (19, 18, 17, 16, 15), True, 2)[0]
                textbox(s, xx + 0.3, y, widths[j] - 0.4, rh, [dict(t=t, sz=fs, b=(j != 2) or True, color='FFFFFF' if hot else 'tx1', lnsp=1.03)], anchor=M, name='Шаг %d: %s' % (i + 1, heads[j]))
                xx += widths[j]
        d.pic(s, image, X1 - pw, top + 0.05, pw, 0.42 + 3 * rh + 2 * 0.16 - 0.05, image_name)


# ---------------------------------------------------------------------------------------------- slides
def build(d):
    pal = d.pal
    muted = pal['muted']

    # ================================================================== Старт
    d.section = 'Старт'
    d.full('1', 'Стрессоустойчивость — не «не волноваться», а умение быстро приходить в себя и поддержать коллегу',
           'cover_01_pribor.jpg', 'ТРЕНИНГ НАВЫКОВ · ОДИН ДЕНЬ', sub='Для сотрудников банка', foot='[дата] · Учебный центр', tw=6.35)

    s, top = d.new('2', 'Стрессоустойчивость складывается из четырёх навыков: заметить, переключить, восстановиться, поддержать')
    skills = (('Заметить', 'Ловлю первый сигнал раньше срыва', 'cover_08_datchik.jpg'),
              ('Переключить', 'За минуту возвращаю себя', 'cover_18_tumbler.jpg'),
              ('Восстановиться', 'Не коплю усталость', 'cover_48_batareya.jpg'),
              ('Поддержать', 'Довожу коллегу до помощи', 'cover_55_most.jpg'))
    if d.glass:
        # four picture cards with a button under each picture: the object of a skill returns on the cover of its block
        cw4 = (CW - GAP * 3) / 4
        ch, y0 = 3.6, top + 0.2
        for i, (t, tx, img) in enumerate(skills):
            cx = X0 + i * (cw4 + GAP)
            card(s, cx, y0, cw4, ch, 'bg2', name='Карточка %d' % (i + 1))
            tile = card(s, cx + 0.16, y0 + 0.16, cw4 - 0.32, 1.72, pal['tile_bottom'], r_in=0.16, name='Плитка %d' % (i + 1))
            grad_fill(tile, pal['tile_top'], pal['tile_bottom'])
            picture_fit(s, d.asset(img), cx + 0.36, y0 + 0.28, cw4 - 0.72, 1.5, name='Иллюстрация навыка %d' % (i + 1),
                        descr=PICTURES[os.path.splitext(img)[0]])
            btn = rrect(s, cx + 0.16, y0 + 2.04, cw4 - 0.32, 0.5, pal['bright'], radius=0.5, name='Навык %d' % (i + 1))
            label(btn, t, 16, pal['dark'])
            textbox(s, cx + 0.2, y0 + 2.72, cw4 - 0.4, 0.75, [dict(t=tx, sz=14, color=muted, lnsp=1.08, align=C)], name='Текст %d' % (i + 1))
            if i < 3:
                chevron(s, cx + cw4 + (GAP - 0.16) / 2, y0 + ch / 2 - 0.11, name='Стрелка %d' % (i + 1))
        yc = y0 + ch + 0.32
    else:
        d.cards(s, [dict(num='%02d' % (i + 1), title=t, text=tx) for i, (t, tx, _) in enumerate(skills)], top + 0.35, 3.0, chev=True, tmax=1)
        yc = top + 3.65
    tag_w = d.tag(s, X0, yc + 0.03, 'КАЖДЫЙ ПРИЁМ')
    d.chips(s, ['Делаем', 'Разбираем', 'Берём схему', 'Примеряем'], y=yc, x=X0 + tag_w + 0.2)

    s, top = d.new('3', 'Здесь безопасно: делаю мягко, могу пропустить, чужое не выношу')
    d.cards(s, [
        dict(num='01', title='«Пас» на любое упражнение', text='Без объяснений'),
        dict(num='02', title='Ситуация — на 3–5 баллов из 10'),
        dict(num='03', title='Чужие истории из зала не выносим'),
    ], top + 0.35, 3.3, tsizes=(24, 22, 20, 18), bsizes=(16, 15, 14))

    s, top = d.new('4', 'Это тренинг навыков, а не терапия и не оценка сотрудника')
    d.cards(s, [
        dict(num='01', title='Диагнозов не ставим'),
        dict(num='02', title='Числа и тетрадь видите только вы'),
        dict(num='03', title='Банку — только общее по группе', text='Без имён и с вашего согласия; исключение — жизнь и безопасность'),
    ], top + 0.2, 3.25, tsizes=(22, 20, 18, 17), bsizes=(15, 14, 13))
    b = card(s, X0, top + 3.75, CW, 0.7, 'accent1', r_in=0.18, name='Строка внизу')
    label(b, 'Тяжёлая тема — стр. 17, записка или разговор со мной', 17, 'FFFFFF', inset=(0.3, 0, 0.3, 0))

    s, top = d.new('5', 'В этой группе напряжение чаще всего поднимает [источник из анкеты]')
    y = top + 0.2
    d.kicker(s, X0, y, 2.0, 'чаще', color=pal['main'], sz=12)
    textbox(s, X1 - 2.0, y, 2.0, 0.28, [dict(t='РЕЖЕ', sz=12, b=True, color=muted, align=PP_ALIGN.RIGHT, typo=False)], name='Реже')
    ln = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, E(X0 + 0.85), E(y + 0.06), E(CW - 1.7), E(0.16))
    set_fill(ln, pal['bright'] if d.glass else pal['soft'])
    no_line(ln)
    shadow(ln, None)
    ln.name = 'От частого к редкому'
    d.cards(s, [
        dict(title='Клиент'),
        dict(title='План'),
        dict(title='Ошибка'),
        dict(title='Перегрузка и перемены'),
    ], y + 0.55, 2.3, pad=0.36, tsizes=(26, 24, 22, 20, 18), tmax=2)
    textbox(s, X0, y + 3.15, CW, 0.4, [dict(t='[порядок из анкеты]', sz=14, color=muted, typo=False)], name='Поле порядка')

    s, top = d.new('6', 'Напряжение можно оценить числом от 0 до 10 — и сравнить до и после приёма')
    y = top + 0.5
    cw = CW / 11.0
    c0, c1 = (0xE6, 0xF0, 0xF2), (0x0B, 0x3C, 0x49)
    if pal['dark'] != '0B3C49':
        c0 = tuple(int(pal.get('scale0', pal['light'])[i:i + 2], 16) for i in (0, 2, 4))
        c1 = tuple(int(pal['dark'][i:i + 2], 16) for i in (0, 2, 4))
    for i in range(11):
        k = i / 10.0
        col = '%02X%02X%02X' % tuple(int(round(c0[j] + (c1[j] - c0[j]) * k)) for j in range(3))
        cell = card(s, X0 + i * cw + 0.04, y, cw - 0.08, 1.25, col, r_in=0.14, name='Деление %d' % i)
        label(cell, '%d' % i, 26, 'FFFFFF' if i >= 5 else 'tx1')
    textbox(s, X0, y + 1.75, CW, 0.5, [dict(t='Запишите число в тетрадь', sz=24, b=True, color='tx1')], name='Что делаю')
    textbox(s, X0, y + 2.4, CW, 0.9, [dict(t='Термометр — трижды за день, плюс быстрые замеры до и после приёмов', sz=18, color=muted)], name='Когда меряем')

    s, top = d.new('7', 'Утром работаем с одной своей ситуацией — на 3–5 баллов, не самой тяжёлой')
    for i, t in enumerate(('Что произошло', 'Что я почувствовал', 'Что я сделал')):
        y = top + 0.2 + i * 1.18
        card(s, X0, y, CW, 0.98, 'bg2', r_in=0.18, name='Строка %d' % (i + 1))
        d.badge(s, X0 + 0.25, y + 0.24, '%d' % (i + 1), d=0.5, sz=13)
        textbox(s, X0 + 1.0, y, 3.6, 0.98, [dict(t=t, sz=20, b=True, color='tx1')], anchor=M, name='Вопрос %d' % (i + 1))
        line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(X0 + 4.7), E(y + 0.62), E(CW - 5.0), E(0.02))
        set_fill(line, pal['soft'])
        no_line(line)
        shadow(line, None)
        line.name = 'Линия для записи %d' % (i + 1)
    d.chips(s, ['4 минуты сам', '3 минуты с партнёром дня: суть одной фразой'], y=top + 3.85)

    # ================================================================== Навык 1. Заметить
    d.section = 'Навык 1 · Заметить'
    d.full('8', 'Навык 1. Заметить: кто ловит первый сигнал, тот успевает сработать до срыва', 'cover_08_datchik.jpg', 'НАВЫК 1 ИЗ 4',
           thoughts=['Первый сигнал у каждого свой', '«Светофор» показывает состояние за недели', 'Число самотеста — точка отсчёта на месяц'])

    s, top = d.new('9', 'Клиент повысил голос — тело уже ответило: заметьте, где')
    d.video(s, top, 1, 8, 'Клиент у окна', '«Я стою уже сорок минут!»', under_text='Где в теле отозвалось? Одно слово — в тетрадь')

    s, top = d.new('10', 'Тело отвечает на трудную задачу двумя волнами — это мобилизация, а не поломка')
    ph = 4.1
    d.pic(s, 'm_10_volny.jpg', X1 - 5.3, top + 0.1, 5.3, ph, 'Иллюстрация: две волны', pad=0.4)
    lw = CW - 5.3 - 0.35
    for i, (k, t, tx, col) in enumerate((('секунды', 'Адреналин', 'Пульс, дыхание, мышцы, внимание', ZONE['orange']),
                                         ('минуты', 'Кортизол', 'Энергия, чтобы держать нагрузку дольше', pal['main']))):
        y = top + 0.1 + i * (ph / 2 + 0.075)
        hh = ph / 2 - 0.075
        card(s, X0, y, lw, hh, 'bg2', name='Волна %d' % (i + 1))
        oval(s, X0 + 0.32, y + 0.36, 0.2, col, name='Цвет волны %d' % (i + 1))
        d.kicker(s, X0 + 0.66, y + 0.32, lw - 1.0, k, sz=12, name='Время волны %d' % (i + 1))
        textbox(s, X0 + 0.32, y + 0.72, lw - 0.64, 0.5, [dict(t=t, sz=24, b=True, color='tx1')], name='Гормон %d' % (i + 1))
        textbox(s, X0 + 0.32, y + 1.22, lw - 0.64, 0.7, [dict(t=tx, sz=15, color=muted, lnsp=1.08)], name='Что делает %d' % (i + 1))

    s, top = d.new('11', 'Вредит не всплеск, а жизнь без возврата в покой')
    d.kicker(s, X0, top, CW, '«бюджет тела»', color=pal['main'], sz=12, name='Название схемы')
    top += 0.32
    pw = 3.5
    colw = (CW - pw - 2 * GAP) / 2
    hh = 4.0
    for i, (title, items, col) in enumerate((('Траты', ['клиент', 'отчёт', 'проверка'], ZONE['orange']),
                                             ('Пополнение', ['выдох', 'перерыв', 'движение', 'разговор', 'сон'], ZONE['green']))):
        cx = X0 if i == 0 else X0 + colw + GAP + pw + GAP
        card(s, cx, top + 0.1, colw, hh, 'bg2', name='Колонка: ' + title)
        oval(s, cx + 0.32, top + 0.48, 0.24, col, name='Цвет: ' + title)
        textbox(s, cx + 0.7, top + 0.4, colw - 1.0, 0.45, [dict(t=title, sz=22, b=True, color='tx1')], name='Заголовок: ' + title)
        paras = [dict(t=t, sz=18, color='tx1', bef=0 if j == 0 else 6) for j, t in enumerate(items)]
        textbox(s, cx + 0.32, top + 1.15, colw - 0.64, hh - 1.3, paras, name='Список: ' + title)
    d.pic(s, 'm_11_vesy.jpg', X0 + colw + GAP, top + 0.1, pw, hh, 'Иллюстрация: весы')

    s, top = d.new('12', 'Первый сигнал у каждого свой — найдите свой датчик')
    fw, fh = 2.75, 3.75
    d.pic(s, 'm_12_figura.jpg', X0, top + 0.1, fw, fh, 'Иллюстрация: силуэт', focus=(0.5, 0.42))
    gx = X0 + fw + GAP
    cols = ('Тело', 'Мысли', 'Эмоции', 'Поведение')
    cw4 = (X1 - gx - 0.2 * 3) / 4
    csz = min(fit(t, cw4 - 0.44, (20, 19, 18, 17, 16, 15), True, 1)[0] for t in cols)
    for i, t in enumerate(cols):
        cx = gx + i * (cw4 + 0.2)
        card(s, cx, top + 0.1, cw4, fh, 'bg2', name='Колонка: ' + t)
        textbox(s, cx + 0.2, top + 0.38, cw4 - 0.3, 0.45, [dict(t=t, sz=csz, b=True, color='tx1')], name='Название: ' + t)
        for j in range(4):
            line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(cx + 0.2), E(top + 1.45 + j * 0.56), E(cw4 - 0.4), E(0.02))
            set_fill(line, pal['soft'])
            no_line(line)
            shadow(line, None)
            line.name = 'Линия %s %d' % (t, j + 1)
    d.chips(s, ['7 минут сам', '6 минут с партнёром дня: «Мой первый сигнал — …, обычно когда …»'], y=top + fh + 0.4)

    s, top = d.new('13', '«Светофор» меряет недели, а не минуту: для минуты есть шкала 0–10')
    d.cards(s, [
        dict(lamp='green', kicker='Зелёная зона', title='В порядке', text='Ровное настроение, нормальный сон'),
        dict(lamp='yellow', kicker='Жёлтая зона', title='Реагирую', text='Раздражительность, хуже сон'),
        dict(lamp='orange', kicker='Оранжевая зона', title='Перегружен', text='Держится дольше и мешает работе'),
        dict(lamp='red', kicker='Красная зона', title='Нужна помощь', text='Самому не справиться'),
    ], top + 0.3, 3.6, tmax=1)

    s, top = d.new('14', 'У каждой зоны своё действие: в красной — к специалисту, а не «потерплю»')
    d.cards(s, [
        dict(lamp='green', kicker='Зелёная зона', title='Поддерживаю привычки'),
        dict(lamp='yellow', kicker='Жёлтая зона', title='Перерывы, сон, движение'),
        dict(lamp='orange', kicker='Оранжевая зона', title='Говорю и прошу о помощи'),
        dict(lamp='red', kicker='Красная зона', title='К специалисту', text='Стр. 17 тетради, можно никому не говорить', fill=RED_TINT),
    ], top + 0.3, 3.75, tsizes=(19, 18, 17, 16, 15), tmax=3)

    d.selftest('15', 'Десять вопросов дают число — сравнивать его только с собой через месяц', 'Самотест ШВС-10', '10',
             'вопросов о последнем месяце', ['Не диагноз и не оценка сотрудника', 'Порогов «норма — не норма» нет', 'Число видите только вы'])

    s, top = d.new('16', 'Сигнал без действия бесполезен — через час подберём к нему приём')
    hh = 2.9
    cw2 = (CW - 1.1) / 2
    card(s, X0, top + 0.4, cw2, hh, 'accent1', shadow_color='accent1', shadow_alpha=35, name='Сигнал')
    d.kicker(s, X0 + 0.4, top + 0.75, cw2 - 0.8, 'сейчас', color='FFFFFF', sz=12, name='Сейчас')
    textbox(s, X0 + 0.4, top + 1.2, cw2 - 0.8, 1.8, [dict(t='Обведите свой первый сигнал в тетради', sz=26, b=True, color='FFFFFF', lnsp=1.03)], name='Что делаю')
    arrow_right(s, X0 + cw2 + 0.27, top + 0.4 + hh / 2 - 0.17, name='Стрелка')
    fr = card(s, X0 + cw2 + 1.1, top + 0.4, cw2, hh, None, name='Пустая рамка')
    set_line(fr, pal['main'], 1.75, 'dash')
    d.kicker(s, X0 + cw2 + 1.5, top + 0.75, cw2 - 0.8, 'до обеда', color=pal['main'], sz=12, name='До обеда')
    textbox(s, X0 + cw2 + 1.5, top + 1.2, cw2 - 0.8, 1.8, [dict(t='Мой приём — выберу до обеда', sz=26, b=True, color=muted, lnsp=1.03)], name='Мой приём')

    d.pause('17', 'Перерыв 15 минут: встаньте, пройдитесь, посмотрите в окно — это тоже практика', '11:20', 'ПЕРЕРЫВ 15 МИНУТ', 15)

    # ================================================================== Навык 2. Переключить
    d.section = 'Навык 2 · Переключить'
    d.full('18', 'Навык 2. Переключить: за минуту вернуть себя — сначала телом, потом паузой и проверкой мысли', 'cover_18_tumbler.jpg', 'НАВЫК 2 ИЗ 4',
           thoughts=['Медленное дыхание — тормоз, который всегда с собой', 'Между эмоцией и ответом помещается пауза', 'Мысль — не факт'])

    s, top = d.new('19', 'Телесные приёмы делаем мягко: без задержек дыхания и усилий, пропустить можно всегда')
    d.cards(s, [
        dict(num='01', title='Закружилась голова — дышим как обычно'),
        dict(num='02', title='Щадящий вариант или пропуск — любому', text='Без объяснения причин'),
        dict(num='03', title='Глаза можно не закрывать'),
    ], top + 0.35, 3.3, tsizes=(22, 20, 18, 17), bsizes=(16, 15, 14))

    s, top = d.new('20', 'Медленное дыхание — тормоз, который всегда с собой: вдох 5 секунд, выдох 5')
    d.tag(s, X0, top, 'ОПЫТ «НАЙДИ ТОРМОЗ»')
    d.cards(s, [
        dict(num='1', title='Вспомните утреннюю ситуацию'),
        dict(num='2', title='Число 0–10'),
        dict(num='3', title='5 минут дыхания', text='«Вдох 5 — выдох 5»', hot=True),
        dict(num='4', title='Число'),
    ], top + 0.65, 2.9, chev=True, tsizes=(20, 19, 18, 17, 16), bsizes=(16, 15, 14))
    d.chips(s, ['Пульс — по желанию', 'Что заметил — слово в тетрадь'], y=top + 3.85)

    s, top = d.new('21', '«Выпустить пар» злость не снижает — снижает то, что успокаивает')
    lw, hh = 3.3, 4.0
    card(s, X0, top + 0.15, lw, hh, 'accent1', shadow_color='accent1', shadow_alpha=35, name='Крупная цифра')
    textbox(s, X0 + 0.36, top + 0.75, lw - 0.6, 1.5, [dict(t='154', sz=88, b=True, color='FFFFFF')], name='Цифра')
    textbox(s, X0 + 0.36, top + 2.6, lw - 0.72, 0.8, [dict(t='исследования', sz=22, b=True, color='FFFFFF')], name='Что считаем')
    d.columns(s, [
        dict(title='Не снижает', mark=ZONE['red'], items=['бить', 'кричать', '«выплёскивать»', 'бегать, чтобы остыть']),
        dict(title='Снижает', mark=ZONE['green'], items=['медленное дыхание', 'расслабление мышц']),
    ], top + 0.15, hh, x=X0 + lw + GAP, w=CW - lw - GAP, isz=18)

    s, top = d.new('22', 'Когда нет и минуты — три длинных выдоха: версия для окна и звонка')
    d.cards(s, [
        dict(num='1', title='Вдох носом'),
        dict(num='2', title='Ещё один короткий вдох сверху'),
        dict(num='3', title='Медленный выдох, вдвое длиннее', hot=True),
    ], top + 0.3, 3.0, chev=True, tsizes=(24, 22, 20, 18))
    d.chips(s, ['Три цикла', 'У окна — выдох ртом, на звонке — носом'], y=top + 3.65)

    s, top = d.new('23', 'Мышцы напрягаем вполсилы: нужна не сила, а разница между «зажато» и «отпущено»')
    d.cards(s, [
        dict(num='1', title='Кисти и предплечья'),
        dict(num='2', title='Плечи'),
        dict(num='3', title='Лицо'),
        dict(num='4', title='Живот'),
        dict(num='5', title='Стопы и голени'),
    ], top + 0.3, 2.75, chev=True, pad=0.22, gap=0.34, tsizes=(18, 17, 16, 15, 14))
    d.chips(s, ['5 секунд — напрячь, 20–30 — отпустить', 'Дышим ровно'], y=top + 3.4)

    s, top = d.new('24', 'Приём пригодится, только если он примерен к рабочему месту: окно, звонок, планёрка')
    d.cards(s, [
        dict(num='?', title='Какой приём беру'),
        dict(num='?', title='Где и когда сделаю его на работе'),
        dict(num='?', title='Как он выглядит со стороны — покажи'),
    ], top + 0.3, 3.0, tsizes=(24, 22, 20, 18))
    d.chips(s, ['Три вопроса партнёру', '9 минут'], y=top + 3.65)

    s, top = d.new('25', 'Мой сигнал получает свою технику: план «если — то» № 1')
    d.plan(s, top, 1, 'если', 'замечу [мой первый сигнал],', 'то', '[моя техника]',
           example='«Если замечу, что сжал челюсть, то делаю три длинных выдоха»')

    s, top = d.new('26', 'Между эмоцией и ответом помещается пауза — СТОП')
    pw = 3.6
    hh = 3.75
    d.pic(s, 'm_26_pauza.jpg', X1 - pw, top + 0.1, pw, hh, 'Иллюстрация: знак паузы', pad=0.4)
    gw = CW - pw - GAP
    cw2 = (gw - GAP) / 2
    rh = (hh - GAP) / 2
    steps = ('Остановись', 'Выдохни', 'Заметь, что во мне, одним словом', 'Ответь по делу')
    fs = min(fit(t, cw2 - 1.25, (20, 19, 18, 17, 16), True, 3)[0] for t in steps)
    for i, t in enumerate(steps):
        cx = X0 + (i % 2) * (cw2 + GAP)
        cy = top + 0.1 + (i // 2) * (rh + GAP)
        card(s, cx, cy, cw2, rh, 'bg2', name='Шаг %d' % (i + 1))
        d.badge(s, cx + 0.28, cy + 0.3, '%d' % (i + 1), d=0.56, sz=14)
        textbox(s, cx + 1.05, cy + 0.2, cw2 - 1.25, rh - 0.4, [dict(t=t, sz=fs, b=True, color='tx1', lnsp=1.03)], anchor=M, name='Текст шага %d' % (i + 1))
    d.foot(s, 'С-Т-О-П — стой, тише, осмотрись, продолжай', y=top + hh + 0.4, sz=13)

    s, top = d.new('27', 'СТОП у окна и на звонке — это выдох и секунда тишины, а не уход от клиента')
    d.video(s, top, 2, 8, 'Звонок: слышен только голос клиента', '«Вы тут все некомпетентны!»',
            under_steps=['Остановись', 'Выдохни', 'Заметь, что во мне, одним словом', 'Ответь по делу'])

    s, top = d.new('28', 'Пауза нужна ради ответа: проверьте на карточках, меняет ли она его')
    d.cards(s, [
        dict(num='1', title='Партнёр читает карточку'),
        dict(num='2', title='30 секунд СТОП про себя', hot=True),
        dict(num='3', title='Ответ вслух'),
        dict(num='4', title='Смена'),
    ], top + 0.3, 3.0, chev=True, tsizes=(22, 20, 19, 18, 17, 16))
    d.chips(s, ['Порядок в паре', '9 минут'], y=top + 3.65)

    s, top = d.new('29', 'Мысль — не факт: тревожный прогноз можно проверить')
    pw, hh = 3.9, 4.1
    d.pic(s, 'm_29_oblako.jpg', X1 - pw, top + 0.1, pw, hh, 'Иллюстрация: облако мысли под лупой', pad=0.36)
    lw = CW - pw - GAP
    cl = s.shapes.add_shape(MSO_SHAPE.CLOUD_CALLOUT, E(X0), E(top + 0.1), E(lw), E(2.75))
    set_fill(cl, 'bg2')
    no_line(cl)
    shadow(cl, None)
    if d.glass:
        soft_shadow(cl, 2.0)
    cl.name = 'Облако мысли'
    put_text(cl.text_frame, [dict(t='«Не выполню план — уволят»', sz=24, b=True, color='tx1', align=C)], anchor=M, inset=(0.9, 0.5, 0.9, 0.5))
    textbox(s, X0, top + 3.3, lw, 0.9, [dict(runs=[dict(t='Это прогноз. ', color='tx1'), dict(t='Проверим', color=d.accent_text)], sz=28, b=True)], name='Вывод')

    s, top = d.new('30', 'Четыре вопроса превращают тревожный прогноз в план')
    qs = ('Худшее — насколько вероятно, от 0 до 100?', 'Лучшее?', 'Вероятное?', 'Если худшее — что сделаю и кто поможет?')
    cw2 = (CW - GAP) / 2
    rh = 1.85
    fs = min(fit(t, cw2 - 1.5, (24, 22, 20, 19, 18), True, 2)[0] for t in qs)
    for i, t in enumerate(qs):
        cx = X0 + (i % 2) * (cw2 + GAP)
        cy = top + 0.2 + (i // 2) * (rh + GAP)
        hot = (i == 3)
        card(s, cx, cy, cw2, rh, 'accent1' if hot else 'bg2', shadow_color='accent1' if hot else None, shadow_alpha=35, name='Вопрос %d' % (i + 1))
        d.badge(s, cx + 0.32, cy + (rh - 0.62) / 2, '%d' % (i + 1), hot=hot)
        textbox(s, cx + 1.2, cy + 0.15, cw2 - 1.5, rh - 0.3, [dict(t=t, sz=fs, b=True, color='FFFFFF' if hot else 'tx1', lnsp=1.03)], anchor=M, name='Текст вопроса %d' % (i + 1))

    s, top = d.new('31', 'В паре партнёр только спрашивает: советы и «да ерунда» мешают проверить мысль')
    d.cards(s, [
        dict(num='1', title='8 минут сам'),
        dict(num='2', title='10 минут в паре', text='По 5 на человека'),
        dict(num='3', title='Партнёр читает вопросы с карточки', hot=True),
        dict(num='4', title='Не советует и не оценивает', hot=True),
    ], top + 0.35, 3.2, tsizes=(22, 20, 19, 18, 17, 16), bsizes=(16, 15, 14))

    s, top = d.new('32', 'Тревожная мысль — сигнал задать вопросы: мой план «если — то» № 2')
    d.plan(s, top, 2, 'если', 'поймаю мысль «…»,', 'то', 'задам себе четыре вопроса')

    d.pause('33', 'Обед 60 минут: попробуйте провести его без рабочего чата', '13:50', 'ОБЕД 60 МИНУТ', 60)

    # ================================================================== Трудные ситуации
    d.section = 'Трудные ситуации'
    d.full('34', 'Там, где труднее всего, одной паузы мало: клиент, ошибка и проверка, перегрузка и перемены', 'cover_34_okno.jpg', 'ТРУДНЫЕ СИТУАЦИИ',
           thoughts=['У трудного разговора одна схема', 'После ошибки — СТОП, факты, сообщить', 'Силы — туда, где возможен шаг'])

    s, top = d.new('35', 'Приём ваш, если вспомнили его без подсказки: минута дыхания — и замер до и после')
    d.measure(s, top + 0.2, 'ТЕРМОМЕТР № 2', 'Минута дыхания по памяти')

    s, top = d.new('36', 'У трудного разговора одна схема: выслушать — признать чувство — уточнить суть — решить или объяснить — завершить')
    d.cards(s, [
        dict(num='1', title='Выслушать'),
        dict(num='2', title='Признать чувство'),
        dict(num='3', title='Уточнить суть'),
        dict(num='4', title='Решить или объяснить', text='Объяснить и дать выбор', hot=True),
        dict(num='5', title='Завершить'),
    ], top + 0.3, 3.0, chev=True, pad=0.22, gap=0.34, tsizes=(18, 17, 16, 15, 14), bsizes=(14, 13, 12))
    d.chips(s, ['Примеры фраз — на карточке'], y=top + 3.65)

    s, top = d.new('37', 'Граница звучит спокойно — и за ней есть следующий шаг по правилам банка')
    hh = 3.3
    aw = 0.62
    cw2 = (CW - aw - 0.3) / 2
    for i, (k, t, f, hot) in enumerate((('фраза-граница', '«Я помогу, если мы говорим без оскорблений»', '[формулировка — по регламенту банка]', False),
                                        ('следующий шаг', '«Продолжается — зову руководителя или охрану»', '[порог — по регламенту банка]', True))):
        cx = X0 + i * (cw2 + aw + 0.3)
        card(s, cx, top + 0.3, cw2, hh, 'accent1' if hot else 'bg2', shadow_color='accent1' if hot else None, shadow_alpha=35, name='Часть %d' % (i + 1))
        d.kicker(s, cx + 0.36, top + 0.62, cw2 - 0.72, k, color='FFFFFF' if hot else pal['main'], sz=12, name='Подпись %d' % (i + 1))
        textbox(s, cx + 0.36, top + 1.08, cw2 - 0.72, 1.6, [dict(t=t, sz=24, b=True, color='FFFFFF' if hot else 'tx1', lnsp=1.03)], name='Фраза %d' % (i + 1))
        textbox(s, cx + 0.36, top + 0.3 + hh - 0.62, cw2 - 0.72, 0.35, [dict(t=f, sz=12, color='FFFFFF' if hot else muted, typo=False, alpha=85 if hot else None)], name='Поле %d' % (i + 1))
    arrow_right(s, X0 + cw2 + 0.15 + (aw - 0.55) / 2, top + 0.3 + hh / 2 - 0.17, name='Стрелка')

    s, top = d.new('38', 'Даже под камерой телефона схема та же: цель — своё спокойствие и ясные шаги')
    d.video(s, top, 3, 8, 'Клиент снимает на телефон', '«Я всё записываю. Будет жалоба в Центральный банк!»',
            under_steps=['Выслушать', 'Признать чувство', 'Уточнить суть', 'Решить или объяснить', 'Завершить'])

    s, top = d.new('39', 'Улыбка поверх злости связана с выгоранием — пробуем сменить взгляд')
    d.columns(s, [
        dict(title='Маска', mark=ZONE['orange'], text='Улыбаюсь, а внутри злюсь'),
        dict(title='Смена взгляда', text='«Он злится на правила, а не на меня»', hot=True),
    ], top + 0.3, 3.3, tsz=24, isz=22)

    s, top = d.new('40', 'Схему закрепляем в игре: каждый — «сотрудник» один раз, уровень выбирает сам')
    d.cards(s, [
        dict(num='1', title='Сотрудник', hot=True),
        dict(num='2', title='Клиент'),
        dict(num='3', title='Наблюдатель\nс чек-листом'),
    ], top + 0.15, 2.2, tsizes=(24, 22, 20, 18), tmax=2)
    d.chips(s, ['3 минуты игра + 2 — обратная связь, три раунда', 'Уровни 1–2 — всем, 3 — по желанию'], y=top + 2.65)
    d.chips(s, ['Сигнал остановки — «Тайм-аут», жест «Т»'], y=top + 3.3, fill='accent1', color='FFFFFF')

    s, top = d.new('41', 'Минута восстановления: этот разговор закончен, следующий человек — новый')
    d.cards(s, [
        dict(num='1', kicker='20 секунд', title='«Что сейчас во мне?»'),
        dict(num='2', kicker='20 секунд', title='Два длинных выдоха'),
        dict(num='3', kicker='20 секунд', title='Плечи вниз, стопы на полу'),
    ], top + 0.15, 2.65, chev=True, tsizes=(22, 20, 19, 18))
    b = card(s, X0, top + 3.1, CW, 0.95, 'accent1', r_in=0.2, shadow_color='accent1', shadow_alpha=30, name='Фраза')
    label(b, '«Этот разговор закончен. Следующий человек — новый»', 20, 'FFFFFF', inset=(0.3, 0, 0.3, 0))

    s, top = d.new('42', 'Давление собеседника — мой сигнал к паузе: план «если — то» № 3')
    d.plan(s, top, 3, 'если', '[клиент, внутренний заказчик или проверяющий] давит,', 'то', '[мой первый шаг]')

    s, top = d.new('43', 'После ошибки: сначала СТОП, потом факты, потом сообщить')
    d.cards(s, [
        dict(num='1', title='СТОП', text='Остановись и выдохни', hot=True),
        dict(num='2', title='Спроси себя', text='«Что я сказал бы коллеге?»'),
        dict(num='3', title='Запиши факты'),
        dict(num='4', title='Сообщи', field='[кому и в какой срок — по регламенту банка]'),
        dict(num='5', title='Исправь', text='И поменяй одно в своей проверке'),
    ], top + 0.3, 3.5, chev=True, pad=0.22, gap=0.34, tsizes=(19, 18, 17, 16, 15), bsizes=(14, 13, 12))

    s, top = d.new('44', 'Своя ошибка — сигнал открыть карточку: мой план «если — то» № 4')
    d.plan(s, top, 4, 'если', 'замечу свою ошибку,', 'то', 'открываю карточку «После ошибки» и иду по шагам',
           extra=['СТОП: остановись и выдохни', '«Что я сказал бы коллеге?»', 'Запиши факты', 'Сообщи', 'Исправь и поменяй одно в проверке'])

    s, top = d.new('45', 'Силы — туда, где возможен шаг: контролирую, влияю, принимаю')
    d.cards(s, [
        dict(num='1', title='Контролирую', text='Первый шаг и срок', hot=True),
        dict(num='2', title='Влияю', text='Кого и о чём попросить', fill=pal['soft']),
        dict(num='3', title='Принимаю', text='Какой приём поможет выдержать'),
    ], top + 0.2, 3.1, tsizes=(26, 24, 22, 20), bsizes=(17, 16, 15), tmax=1)
    d.foot(s, '«Принимаю» — не значит «терплю нарушения»', y=top + 3.65, sz=17, color='tx1', bold=True)

    s, top = d.new('46', 'Просьба руководителю звучит как факты и варианты, а не как жалоба')
    d.cards(s, [
        dict(num='1', title='Факты'),
        dict(num='2', title='Последствия для дела'),
        dict(num='3', title='Два варианта'),
        dict(num='4', title='Просьба', hot=True),
    ], top + 0.3, 3.0, chev=True, tsizes=(24, 22, 20, 18), tmax=2)
    d.chips(s, ['Пример — на карточке вашей роли'], y=top + 3.65)

    s, top = d.new('47', 'Что не в вашей власти, банк получит одним обезличенным списком — если вы захотите')
    d.cards(s, [
        dict(num='1', title='Одна строка на листе', text='Без имени и подразделения'),
        dict(num='2', title='Сдавать необязательно'),
        dict(num='3', title='Ящик у выхода'),
        dict(num='4', title='Список получит [кто в банке]', text='Ответ — [когда и в какой форме]'),
    ], top + 0.3, 3.6, tsizes=(20, 19, 18, 17, 16), bsizes=(15, 14, 13))

    # ================================================================== Навык 3. Восстановиться
    d.section = 'Навык 3 · Восстановиться'
    d.full('48', 'Навык 3. Восстановиться: короткие паузы днём и точка в конце дня не дают усталости копиться', 'cover_48_batareya.jpg', 'НАВЫК 3 ИЗ 4',
           thoughts=['Пауза до 10 минут прибавляет бодрости', 'Рабочий день надо закрыть', 'Найдите отдых, которого вам не хватает'])

    s, top = d.new('49', 'Минута движения — уже пауза: сравните числа до и после')
    yb = d.measure(s, top + 0.2, 'ПАУЗА ПРЯМО СЕЙЧАС', 'Встаньте, потянитесь, пройдитесь, посмотрите в окно')
    textbox(s, X0, yb + 0.3, CW, 0.5, [dict(t='Что сдвинулось?', sz=22, b=True, color=d.accent_text)], name='Вопрос')

    s, top = d.new('50', 'Пауза до 10 минут прибавляет бодрости и снижает усталость — привяжите три паузы к событиям дня')
    d.cards(s, [
        dict(kicker='Меню пауз', title='На месте', text='Выдох, плечи вниз, глоток воды'),
        dict(kicker='Меню пауз', title='Можно встать', text='Ходьба, растяжка'),
        dict(kicker='Моя пауза', title='После трудного звонка — …', dash=True),
    ], top + 0.3, 3.3, tsizes=(24, 22, 20, 18), bsizes=(17, 16, 15), tmax=2)

    s, top = d.new('51', 'Закрытый рабочий день легче оставить на работе: пять шагов «точки в конце дня»')
    pw = 3.75
    yb = d.rows(s, top + 0.05, ['Выписать незаконченное', 'К трём главным делам: где, когда и как продолжу', 'Убрать стол, закрыть программы',
                                'Фраза-точка «На сегодня рабочий день закрыт»', 'Действие-переход'], h=0.74, gap=0.13, w=CW - pw - GAP, sz=17)
    d.pic(s, 'm_51_tochka.jpg', X1 - pw, top + 0.05, pw, yb - top - 0.05, 'Иллюстрация: точка в конце дня')

    s, top = d.new('52', 'Отдых бывает четырёх видов — проверьте, какого у вас нет')
    d.cards(s, [
        dict(num='1', title='Отключение', text='«Не думаю о работе»'),
        dict(num='2', title='Расслабление'),
        dict(num='3', title='Новое умение', text='«Учусь, и получается»'),
        dict(num='4', title='Свой выбор', text='«Сам решаю, чем занят»'),
    ], top + 0.3, 3.1, tsizes=(22, 20, 19, 18, 17), bsizes=(16, 15, 14), tmax=2)
    d.chips(s, ['Отметьте вид, которого меньше всего', 'Меню — дома, стр. 15'], y=top + 3.75)

    s, top = d.new('53', 'Сон начинается с одного действия вечером: мой план «если — то» № 5')
    d.plan(s, top, 5, 'если', 'на часах [время],', 'то', '[одно действие]',
           example='«Если на часах 22:30, то ставлю телефон на зарядку в коридоре»')

    d.pause('54', 'Перерыв 15 минут: возьмите одну паузу из своего меню', '15:37', 'ПЕРЕРЫВ 15 МИНУТ', 15)

    # ================================================================== Навык 4. Поддержать
    d.section = 'Навык 4 · Поддержать'
    d.full('55', 'Навык 4. Поддержать: я не психолог — моя задача заметить, выслушать и довести до помощи', 'cover_55_most.jpg', 'НАВЫК 4 ИЗ 4',
           thoughts=['«Соберись» закрывает разговор', 'Разговор держится на четырёх шагах', 'Флажок — повод идти за помощью, а не терпеть'], tw=5.55)

    s, top = d.new('56', '«Соберись» и «у других хуже» закрывают разговор — открывают вопрос и молчание')
    d.columns(s, [
        dict(title='Мешает', mark=ZONE['red'], items=['«Соберись»', '«У других хуже»', '«Тебе надо…»', '«Я знаю, что ты чувствуешь»']),
        dict(title='Помогает', mark=ZONE['green'], items=['«Как ты?»', '«Расскажи, если хочешь»', 'Пауза', '«Правильно я понял, что…?»']),
    ], top + 0.25, 4.0, tsz=22, isz=19)

    s, top = d.new('57', 'Разговор с коллегой держится на четырёх шагах: заметил — спросил — выслушал — направил')
    d.cards(s, [
        dict(num='1', title='Заметил', text='«Я вижу, что последние недели ты…»'),
        dict(num='2', title='Спросил', text='«Как ты?»'),
        dict(num='3', title='Выслушал', text='Молчу, уточняю, пересказываю'),
        dict(num='4', title='Направил', text='«Что могло бы помочь?»', hot=True),
    ], top + 0.35, 3.45, chev=True, tsizes=(22, 20, 19, 18), bsizes=(16, 15, 14), tmax=1)

    s, top = d.new('58', 'Играем придуманные роли, а не свои истории: личное остаётся при вас')
    d.cards(s, [
        dict(num='1', title='Говорящий по карточке'),
        dict(num='2', title='Помогающий', hot=True),
        dict(num='3', title='Наблюдатель\nс чек-листом'),
    ], top + 0.15, 2.2, tsizes=(24, 22, 20, 18), tmax=2)
    d.chips(s, ['4 минуты разговор + 2 минуты обратная связь, три раунда'], y=top + 2.65)
    d.chips(s, ['Сигнал остановки — «Тайм-аут», жест «Т»'], y=top + 3.3, fill='accent1', color='FFFFFF')

    s, top = d.new('59', 'Флажок — не диагноз, а повод идти за помощью; слова о нежелании жить — действую сразу')
    flags = ('Не проходит после отдыха', 'Сон или аппетит резко изменились', 'Алкоголь или таблетки, «чтобы справиться»', 'Слова о безнадёжности')
    cw4 = (CW - GAP * 3) / 4
    fh = 1.95
    fs = min(fit(t, cw4 - 0.5, (17, 16, 15, 14), True, 3)[0] for t in flags)
    for i, t in enumerate(flags):
        cx = X0 + i * (cw4 + GAP)
        card(s, cx, top + 0.05, cw4, fh, 'bg2', name='Флажок %d' % (i + 1))
        pole = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(cx + 0.28), E(top + 0.3), E(0.045), E(0.5))
        set_fill(pole, pal['dark'])
        no_line(pole)
        shadow(pole, None)
        pole.name = 'Древко %d' % (i + 1)
        fl = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, E(cx + 0.33), E(top + 0.3), E(0.3), E(0.36))
        fl.rotation = 90
        set_fill(fl, ZONE['orange'])
        no_line(fl)
        shadow(fl, None)
        fl.name = 'Полотнище %d' % (i + 1)
        textbox(s, cx + 0.25, top + 0.95, cw4 - 0.5, fh - 1.0, [dict(t=t, sz=fs, b=True, color='tx1', lnsp=1.03)], name='Текст флажка %d' % (i + 1))
    uy = top + 0.05 + fh + 0.25
    uh = 2.0
    card(s, X0, uy, CW, uh, RED_TINT, name='Срочный случай', lift=True)
    bar = card(s, X0, uy, 0.16, uh, ZONE['red'], r_in=0.08, name='Красная полоса', lift=False)
    put_text(textbox(s, X0 + 0.5, uy + 0.22, CW - 0.9, uh - 0.4, [], name='Текст срочного случая').text_frame, [
        dict(t='Срочно — не оставляю одного', sz=20, b=True, color=ZONE['red']),
        dict(runs=[dict(t='Слова о нежелании жить: ', b=True), dict(t='зову HR или руководителя', b=False)], sz=18, color='tx1', bef=8),
        dict(runs=[dict(t='Прямая угроза жизни — опасен для себя сейчас — или сомневаюсь: ', b=True), dict(t='103', b=True, color=ZONE['red'])], sz=18, color='tx1', bef=6),
    ])

    s, top = d.new('60', 'Помощь — три двери, и любая может быть первой; при прямой угрозе жизни — сразу 103')
    yb = d.doors(s, top, DOORS)
    d.foot(s, DOORS_FOOT, y=yb + 0.3, sz=17, color='tx1', bold=True)

    s, top = d.new('61', 'Довести до помощи — значит найти контакт вместе, а не дать совет')
    pw, hh = 3.9, 4.1
    d.pic(s, 'm_61_ukazatel.jpg', X1 - pw, top + 0.1, pw, hh, 'Иллюстрация: указатель маршрута', pad=0.34)
    lw = CW - pw - GAP
    card(s, X0, top + 0.1, lw, 2.6, 'accent1', shadow_color='accent1', shadow_alpha=35, name='Фраза')
    d.kicker(s, X0 + 0.4, top + 0.42, lw - 0.8, 'фраза', color='FFFFFF', sz=12, name='Подпись фразы')
    textbox(s, X0 + 0.4, top + 0.85, lw - 0.8, 1.7, [dict(t='«Мне важно, чтобы тебе помог специалист. Давай найдём контакт вместе»', sz=22, b=True, color='FFFFFF', lnsp=1.04)], name='Текст фразы')
    b = card(s, X0, top + 0.1 + 2.6 + 0.25, lw, hh - 2.85, 'bg2', name='Задание')
    put_text(b.text_frame, [dict(t='Мини-случаи в парах: флажок или нет? Что делаю?', sz=18, b=True, color='tx1', lnsp=1.03)], anchor=M, inset=(0.4, 0.1, 0.4, 0.1))

    s, top = d.new('62', 'Заметил перемену в коллеге — спрашиваю: мой план «если — то» № 6')
    d.plan(s, top, 6, 'если', 'увижу, что коллега изменился,', 'то', 'спрошу: «Как ты?»')

    # ================================================================== Финал
    d.section = 'Финал · закрепить'
    s, top = d.new('63', 'Закрепляет повтор, а не конспект: на каждую ситуацию выберите приём и сделайте его')
    d.cards(s, [
        dict(num='1', title='Клиент повысил голос'),
        dict(num='2', title='Нашёл свою ошибку'),
        dict(num='3', title='Вечер после трудного дня'),
        dict(num='4', title='Коллега замолчал'),
    ], top + 0.3, 3.0, tsizes=(22, 20, 19, 18, 17))
    d.chips(s, ['45 секунд на приём', 'Тетрадь закрыта'], y=top + 3.65)

    s, top = d.new('64', 'Из шести черновиков оставляем три плана: точный сигнал и одно действие')
    d.cards(s, [
        dict(num='?', title='Сигнал точный?'),
        dict(num='?', title='Действие одно?'),
        dict(num='?', title='Что помешает — и какой запасной план?'),
    ], top + 0.3, 3.0, tsizes=(24, 22, 20, 18))
    d.chips(s, ['Проверка с партнёром дня'], y=top + 3.65)

    s, top = d.new('65', 'Привычке нужен якорь: после ежедневного дела — минута практики')
    pw, hh = 3.3, 4.2
    d.pic(s, 'm_65_yakor.jpg', X1 - pw, top + 0.1, pw, hh, 'Иллюстрация: якорь', pad=0.3)
    lw = CW - pw - GAP
    rh = (hh - 0.25) / 2
    for i, (k, t, hot) in enumerate((('после', '[включил компьютер / налил чай / закрыл смену]', False),
                                     ('', '— [минута: замер, выдох или точка]', True))):
        y = top + 0.1 + i * (rh + 0.25)
        card(s, X0, y, lw, rh, 'accent1' if hot else 'bg2', shadow_color='accent1' if hot else None, shadow_alpha=35, name='Часть формулы %d' % (i + 1))
        fs = fit(t, lw - 0.8, (24, 22, 20, 18), True, 2)[0]
        if k:
            d.kicker(s, X0 + 0.4, y + 0.28, lw - 0.8, k, color=pal['main'], sz=13, name='Слово формулы %d' % (i + 1))
            textbox(s, X0 + 0.4, y + 0.75, lw - 0.8, rh - 0.9, [dict(t=t, sz=fs, b=True, color='tx1', lnsp=1.03)], name='Текст формулы %d' % (i + 1))
        else:
            textbox(s, X0 + 0.4, y, lw - 0.8, rh, [dict(t=t, sz=fs, b=True, color='FFFFFF', lnsp=1.03, typo=False)], anchor=M, name='Текст формулы %d' % (i + 1))

    s, top = d.new('66', 'Привычка складывается месяцами — пропуск её не обнуляет')
    gw = 4.75
    gx = X1 - gw
    card(s, gx, top + 0.1, gw, 4.25, 'bg2', name='Карта')
    d.kicker(s, gx + 0.35, top + 0.38, gw - 0.7, 'карта на 30 клеток', color=pal['main'], sz=12, name='Название карты')
    cs = (gw - 0.7 - 5 * 0.12) / 6
    for i in range(30):
        cx = gx + 0.35 + (i % 6) * (cs + 0.12)
        cy = top + 0.85 + (i // 6) * (cs + 0.12)
        done = i < 4 and i != 2
        cell = card(s, cx, cy, cs, cs, (pal['bright'] if d.glass else 'accent1') if done else d.inset, r_in=0.1, name='Клетка %d' % (i + 1), lift=False)
        if done:
            label(cell, '✓', 16, pal['dark'] if d.glass else 'FFFFFF')
    yb = d.rows(s, top + 0.1, ['Отмечаю день, когда сделал хотя бы минуту', 'Не пропускаю два дня подряд', 'Напарник: одно сообщение в неделю'],
                h=1.25, gap=0.25, w=CW - gw - GAP, sz=19)

    s, top = d.new('67', 'Число до и после — честная проверка: работает ли приём именно у вас')
    yb = d.measure(s, top + 0.1, 'ТЕРМОМЕТР № 3', 'Минута дыхания «вдох 5 — выдох 5»', h=2.35)
    d.foot(s, 'Сравните пары «до — после»: дыхание — три раза за день, минута движения', y=yb + 0.3, sz=17, color='tx1', bold=True)

    s, top = d.new('68', 'Письмо себе вы откроете через месяц — на встрече группы [дата]')
    pw, hh = 3.6, 4.2
    d.pic(s, 'm_68_konvert.jpg', X1 - pw, top + 0.1, pw, hh, 'Иллюстрация: конверт')
    d.rows(s, top + 0.1, ['Что я понял о своём стрессе', 'Мои три плана', 'Что скажу себе в трудный день'], h=1.23, gap=0.255, w=CW - pw - GAP, sz=20)

    s, top = d.new('69', 'Три вопроса за три минуты помогут сделать тренинг полезнее')
    d.cards(s, [
        dict(num='1', title='Насколько это применимо к моей работе, от 1 до 10?'),
        dict(num='2', title='Какой приём применю первым?'),
        dict(num='3', title='Что убрать из тренинга?'),
    ], top + 0.15, 2.75, tsizes=(22, 20, 19, 18, 17))
    b = card(s, X0, top + 3.15, CW, 1.2, 'bg2', name='Отметка согласия')
    box = card(s, X0 + 0.35, top + 3.15 + 0.3, 0.42, 0.42, 'FFFFFF', r_in=0.08, name='Квадрат для отметки', lift=False)
    set_line(box, pal['main'], 1.75)
    textbox(s, X0 + 1.05, top + 3.15 + 0.2, CW - 1.4, 0.45, [dict(t='Согласен на общие цифры группы', sz=19, b=True, color='tx1')], name='Текст отметки')
    textbox(s, X0 + 1.05, top + 3.15 + 0.7, CW - 1.4, 0.35, [dict(t='[бумажный лист; QR-код — после согласования канала с ИБ банка]', sz=12, color=muted, typo=False)], name='Поле канала')

    s, top = d.new('70', 'С завтрашнего утра: замечаю сигнал, делаю выдох и паузу, закрываю день — и спрашиваю «Как ты?», если коллега изменился')
    d.next_steps(s, top, (('Завтра', 'Я', 'Якорь и первая клетка'), ('Каждую неделю', 'Я и напарник', 'Одно сообщение'), ('[Дата]', 'Группа', 'Встреча')),
                 'm_70_shagi.jpg', 'Иллюстрация: шаги')

    # ================================================================== Приложение
    d.section = 'Приложение'
    s, top = d.new('П1', 'Читать дальше: семь книг на русском — от простого к глубокому')
    books = (
        ('Джули Смит', '«Почему никто не сказал мне об этом раньше?»', 'Когнитивно-поведенческая терапия простым языком'),
        ('Эмили и Амелия Нагоски', '«Выгорание»', 'Со стрессором и со стрессом работают по отдельности: телу нужно «закрыть цикл»'),
        ('Би Джей Фогг', '«Нанопривычки»', 'Привычку цепляют к готовому действию и начинают с крошечной версии'),
        ('Расс Хэррис', '«Ловушка счастья»', 'С трудной мыслью не борются, а отцепляются от неё и делают шаг по своим ценностям'),
        ('Джадсон Брюер', '«Размотай свои нервы»', 'Тревога работает как привычка: триггер → действие → мнимая награда'),
        ('Келли Макгонигал', '«Хороший стресс как способ стать сильнее и лучше»', 'Реакцию можно понять как подготовку к действию'),
        ('Роберт Сапольски', '«Почему у зебр не бывает инфаркта»', 'Стресс-реакция рассчитана на короткую угрозу; вредит её долгое включение'),
    )
    rh = 0.56
    for i, (a, t, about) in enumerate(books):
        y = top - 0.1 + i * (rh + 0.085)
        card(s, X0, y, CW, rh, 'bg2', r_in=0.14, name='Книга %d' % (i + 1))
        d.badge(s, X0 + 0.14, y + 0.1, '%d' % (i + 1), d=0.36, sz=11)
        textbox(s, X0 + 0.65, y, 4.6, rh, [dict(runs=[dict(t=a + ' ', b=True), dict(t=t, b=False)], sz=11.5, color='tx1', lnsp=1.0)], anchor=M, name='Книга %d: автор и название' % (i + 1))
        textbox(s, X0 + 5.4, y, CW - 5.6, rh, [dict(t=about, sz=11.5, color=muted, lnsp=1.0)], anchor=M, name='Книга %d: о чём' % (i + 1))

    s, top = d.new('П2', 'Каждая цифра тренинга имеет источник и оговорку')
    rowsd = (
        ('«154 исследования»: успокаивающее снижает злость, «выпустить пар» — нет (слайд 21)', 'Kjærvik & Bushman, 2024, метаанализ', 'Подтверждено по аннотации; перед выпуском открыть статью [кто]'),
        ('Пауза «до 10 минут» прибавляет бодрости и снижает усталость (слайды 48, 50)', 'Albulescu и др., 2022, метаанализ', 'Эффект небольшой; страницу статьи открыть не удалось — сверить до печати [кто]'),
        ('Дыхательные практики снижают стресс (слайд 20)', 'Fincham и др., 2023, 12 испытаний', 'Эффект небольшой: g = −0,35'),
        ('План «если — то» доводит намерение до дела (слайд 25)', 'Gollwitzer & Sheeran, 2006, 94 проверки', 'd = 0,65; новые оценки скромнее'),
        ('Привычка: в среднем 66 дней, от 18 до 254 (слайд 66)', 'Lally и др.', 'Верхняя граница — прогноз модели; один пропуск не мешал'),
        ('Рабочее напряжение: риск болезни сердца выше примерно на четверть (слайд 11)', 'Kivimäki и др., 2012', 'Наблюдение, а не эксперимент; сверить с первоисточником [кто]'),
        ('Три длинных выдоха (слайд 22)', 'Balban и др., 2023, одно испытание', '5 минут в день улучшали настроение; лабораторная проверка эффект на настроение не подтвердила'),
        ('«50 и ниже» по ВОЗ-5 (запасной слайд 15-В)', 'Отчёты исследования 09 и 10_C', 'Шкала «от 0 до 100» — по памяти; сверить с бланком ВОЗ [кто]'),
    )
    wds = (4.35, 2.75, CW - 4.35 - 2.75)
    heads = ('цифра', 'исследование', 'насколько надёжно')
    xx = X0
    for j, hd in enumerate(heads):
        d.kicker(s, xx + 0.2, top - 0.2, wds[j] - 0.2, hd, color=pal['main'], sz=10.5, name='Шапка: ' + hd)
        xx += wds[j]
    rh = 0.5
    for i, r in enumerate(rowsd):
        y = top + 0.1 + i * (rh + 0.06)
        card(s, X0, y, CW, rh, 'bg2', r_in=0.12, name='Строка %d' % (i + 1))
        xx = X0
        for j, t in enumerate(r):
            textbox(s, xx + 0.2, y, wds[j] - 0.3, rh, [dict(t=t, sz=10, b=(j == 0), color='tx1' if j < 2 else muted, lnsp=0.98)], anchor=M, name='Строка %d: %s' % (i + 1, heads[j]))
            xx += wds[j]

    # ================================================================== Запасной слайд
    d.section = 'Запасной слайд — вместо слайда 15, если нет разрешения на ШВС-10'
    s = d.selftest('15-В', 'Пять вопросов о двух неделях дают число от 0 до 100: 50 и ниже — не диагноз, а повод для следующего шага', 'Самотест ВОЗ-5', '5',
                 'вопросов о двух неделях', ['Не диагноз и не оценка сотрудника', 'Число видите только вы'])
    hide_slide(s)


def main():
    template, assets, notes_path, out = sys.argv[1:5]
    key = sys.argv[5] if len(sys.argv) > 5 else 'bank'
    media = sys.argv[6] if len(sys.argv) > 6 else ''
    notes = {}
    if notes_path != '-' and os.path.isfile(notes_path):
        with open(notes_path, encoding='utf-8') as f:
            notes = json.load(f)
    d = Deck(template, key, assets, notes, media)
    build(d)
    d.settle()
    repaired, wide = audit_text(d.prs)
    d.prs.save(out)
    for name, what in repaired:
        print('  glue released, %s: %s' % (name, what))
    for name, what in wide:
        print('  WIDER THAN ITS BOX, %s: %s' % (name, what))
    with open(os.path.splitext(out)[0] + '.titles.json', 'w', encoding='utf-8') as f:
        json.dump(d.info, f, ensure_ascii=False, indent=1)
    print('palette', key, '| theme replacements', d.theme_hits, '| slides', len(d.info), '| notes', len(notes))
    small = [i for i in d.info if i['size'] <= 21 or i['lines'] > 2]
    for i in small:
        print('  heading %s: %spt, %d lines' % (i['n'], i['size'], i['lines']))


if __name__ == '__main__':
    main()
