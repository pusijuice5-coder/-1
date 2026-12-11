# -*- coding: utf-8 -*-
"""Checks of the built «Стресс-менеджмент» deck against the approved structure.

usage: check_deck.py <deck.pptx> <Struktura_novogo_treninga.md> <notes.json>

Hard rules (exit code 1): headings word for word as in section 3 of the structure, slide order, the hidden spare
slide, notes on every slide equal to notes.json, no word wider than its box, one font. The word count is printed
for information: the structure itself decides how much text a slide carries.
"""
import io
import json
import os
import re
import sys

from pptx import Presentation
from pptx.util import Emu

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decklib import audit_text, FONT          # noqa: E402
from slide_map import MAP, ORDER              # noqa: E402

deck_path, struct_path, notes_path = sys.argv[1:4]
prs = Presentation(deck_path)
struct = io.open(struct_path, encoding='utf-8').read()
notes = json.load(io.open(notes_path, encoding='utf-8'))
bad = []


def norm(t):
    return re.sub(r'\s+', ' ', t.replace('\x0b', ' ').replace(' ', ' ')).strip()


def fail(what):
    bad.append(what)
    print('НЕ ПРОШЛО:', what)


# ---- approved headings: section 3 of the structure and the spare heading from the notes to slide 15
sec = struct.split('\n## 3. Слайды', 1)[1].split('\n## 4. ', 1)[0]
approved = {}
for m in re.finditer(r'^### (\d+|П\d)\. (.+)$', sec, re.M):
    approved[m.group(1)] = norm(m.group(2))
m = re.search(r'запасной 15-В с заголовком «([^»]+(?:»[^»«]*«[^»]+)*)»; на нём', sec)
if m:
    approved['15-В'] = norm(m.group(1))
if sorted(approved) != sorted(ORDER):
    fail('в структуре найдено %d заголовков, ждём %d: %s' % (len(approved), len(ORDER),
                                                              sorted(set(ORDER) ^ set(approved))))

# ---- slides
slides = list(prs.slides)
names = [(s._element.cSld.get('name') or '').replace('Слайд ', '') for s in slides]
in_file = [n for n in ORDER if n != '15-В'] + ['15-В']        # the spare slide is kept last, hidden
if names != in_file:
    fail('порядок слайдов в файле отличается от утверждённого: %s' % names)
hidden = [n for s, n in zip(slides, names) if s._element.get('show') == '0']
if hidden != ['15-В']:
    fail('скрыт должен быть только запасной слайд 15-В, а скрыты: %s' % hidden)

fonts, counts = set(), []
for s, n in zip(slides, names):
    title = None
    if s.shapes.title is not None and s.shapes.title.has_text_frame and s.shapes.title.text_frame.text.strip():
        title = s.shapes.title.text_frame.text
    else:
        for sh in s.shapes:
            if sh.name == 'Заголовок':
                title = sh.text_frame.text
    if title is None:
        fail('слайд %s: не нашёл заголовок' % n)
    elif norm(title) != approved.get(n):
        fail('слайд %s: заголовок отличается\n   в файле:      %s\n   в структуре:  %s' % (n, norm(title), approved.get(n)))

    # notes: exactly what notes.json and slide_map give
    time, pages = MAP[n]
    want = 'Время: ' + time + ('\nТетрадь: ' + pages if pages else '')
    for key, cap in (('say', 'ГОВОРЮ'), ('do', 'ДЕЛАЮ'), ('trainer', 'ДЛЯ ТРЕНЕРА')):
        t = (notes.get(n, {}).get(key) or '').strip()
        if t:
            want += '\n\n' + cap + '\n' + t
    got = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ''
    if got.replace('\x0b', '\n') != want:
        fail('слайд %s: заметки в файле не совпадают с notes.json' % n)
    if 'ГОВОРЮ' not in got:
        fail('слайд %s: в заметках нет речи тренера' % n)

    words = 0
    for sh in s.shapes:
        if sh.is_placeholder and sh.placeholder_format.type is not None and not sh.has_text_frame:
            continue
        if not sh.has_text_frame:
            continue
        for par in sh.text_frame.paragraphs:
            for run in par.runs:
                el = run._r.find('{http://schemas.openxmlformats.org/drawingml/2006/main}rPr')
                latin = el.find('{http://schemas.openxmlformats.org/drawingml/2006/main}latin') if el is not None else None
                if latin is not None:
                    fonts.add(latin.get('typeface'))
                elif run.text.strip():
                    fonts.add('(шрифт не задан: %s, слайд %s)' % (run.text[:20], n))
        if sh.name in ('Раздел', 'Номер') or sh == s.shapes.title or sh.name == 'Заголовок':
            continue
        text = re.sub(r'\[[^\]]*\]', ' ', sh.text_frame.text)          # fields are not text for the audience
        words += len(re.findall(r'[A-Za-zА-Яа-яЁё0-9]+(?:[-–][A-Za-zА-Яа-яЁё0-9]+)*', text))
    counts.append((n, words))
    # empty placeholders would show a prompt in the editor
    for sh in s.placeholders:
        if sh.has_text_frame and not sh.text_frame.text.strip() and sh.placeholder_format.type is not None \
                and 'PICTURE' not in str(sh.placeholder_format.type):
            fail('слайд %s: пустое поле шаблона «%s»' % (n, sh.name))

if fonts != {FONT}:
    fail('шрифты в файле: %s' % sorted(fonts))

repaired, wide = audit_text(prs, repair=False)
for name, what in wide:
    fail('%s: слово шире своей рамки — %s' % (name, what))

body = [(n, w) for n, w in counts if n not in ('П1', 'П2')]
over = sorted([(n, w) for n, w in body if w > 30], key=lambda x: -x[1])
print('Слайдов: %d (из них скрытый запасной: %s). Заголовки сверены со структурой: %d.' % (len(slides), ', '.join(hidden), len(approved)))
print('Слов на слайде без заголовка и полей: медиана %d; больше 30 — %s' % (
    sorted(w for _, w in body)[len(body) // 2], ', '.join('%s: %d' % x for x in over) or 'нет'))
print('Приложение (читают сами, без докладчика): ' + ', '.join('%s: %d' % x for x in counts if x[0] in ('П1', 'П2')))
print('ИТОГ: нарушений —', len(bad))
sys.exit(1 if bad else 0)
