# -*- coding: utf-8 -*-
"""Guards for trainer notes: nothing in notes.json may bring a number, a name or a field the structure does not have.

usage: check_notes.py <notes.json> <Struktura_novogo_treninga.md>
Prints what needs a human look; exit code 1 if a hard rule is broken.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slide_map import MAP, ORDER   # noqa: E402

notes = json.load(open(sys.argv[1], encoding='utf-8'))
struct = open(sys.argv[2], encoding='utf-8').read()
plain = struct.replace('`', '').replace('**', '').replace(' ', ' ')
norm = re.sub(r'[„“"«»]', '"', plain)
map_text = ' '.join(a + ' ' + b for a, b in MAP.values())
hard = 0

# Derived from the structure, not written there literally:
#   16:27 = 16:22 (the finale starts three minutes earlier, section 2.5) + 5 minutes of the carousel.
DERIVED_NUMBERS = {'16:27'}
# Fields that exist only in the notes: the structure names who decides, the speech needs a slot for the decision.
NEW_FIELDS = {'следующий шаг — решает психолог или врач'}
# Lines quoted from the structure word for word (section 2.5), the form is not the trainer's own.
QUOTED = ('когда на прошлой неделе я заметил свой сигнал',)


def say(kind, n, f, what):
    print('%-10s слайд %-5s %-8s %s' % (kind, n, f, what))


missing = [n for n in ORDER if n not in notes]
extra = [n for n in notes if n not in ORDER]
if missing or extra:
    hard += 1
    print('НЕТ ЗАМЕТОК:', missing, 'ЛИШНИЕ:', extra)

num_re = re.compile(r'\d+(?:[:.,]\d+)*')
for n in ORDER:
    v = notes.get(n) or {}
    for f in ('say', 'do', 'trainer'):
        t = v.get(f, '')
        if re.search(r'\*\*|`|^#|\t', t, re.M):
            hard += 1
            say('РАЗМЕТКА', n, f, 'звёздочки, решётки или обратные кавычки')
        for m in num_re.finditer(t):
            tok = m.group(0).rstrip('.,:')
            if len(tok) == 1 and f == 'do':
                continue                      # numbers of the steps in the list
            if tok not in plain and tok not in map_text and tok not in DERIVED_NUMBERS:
                hard += 1
                say('ЧИСЛО', n, f, '%s … %s' % (tok, t[max(0, m.start() - 40):m.end() + 30].replace('\n', ' ')))
        for m in re.finditer(r'\[([^\]]+)\]', t):
            if '[' + m.group(1) + ']' not in plain and m.group(1) not in NEW_FIELDS:
                say('ПОЛЕ', n, f, '[%s] — такого поля в структуре нет' % m.group(1))
        for m in re.finditer(r'[A-Za-z][A-Za-z\-\.&]+', t):
            w = m.group(0).strip('.')
            if len(w) > 1 and w not in plain:
                hard += 1
                say('ИМЯ', n, f, w)
        if f == 'say':
            for m in re.finditer(r'«([^«»]{30,})»', t):
                q = re.sub(r'[„“"]', '"', m.group(1))
                if q not in norm:
                    say('ЦИТАТА', n, f, '«%s»' % m.group(1)[:110])
        for m in re.finditer(r'\b[Яя] (?:сам )?([а-яё]+(?:л|лся))\b', t):
            if not any(m.group(0) in q for q in QUOTED):
                say('РОД', n, f, m.group(0))

words = {n: len(re.findall(r'\w+', notes[n].get('say', ''))) for n in ORDER if n in notes}
print('Слов в речи: всего %d; самые длинные — %s' % (sum(words.values()),
      ', '.join('%s: %d' % (k, w) for k, w in sorted(words.items(), key=lambda x: -x[1])[:6])))
print('Пустая речь:', [n for n in ORDER if not notes[n].get('say')], '| пустое «ДЕЛАЮ»:', [n for n in ORDER if not notes[n].get('do')])
print('ИТОГ: жёстких нарушений —', hard)
sys.exit(1 if hard else 0)
