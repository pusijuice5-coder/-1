# -*- coding: utf-8 -*-
"""Сверка PDF карточек с содержанием.

    python3 cards_check.py <out_dir> [--final]

Жёсткие проверки: PDF есть; страниц столько, сколько листов в manifest.json; каждая строка каждой карточки
есть в тексте своей страницы; шрифты только Inter, все встроены как TrueType; ни одна карточка не переполнена (fit.json);
красная строка «до согласования» есть в черновике и отсутствует при --final; в тексте не осталось разметки.
Предупреждения: масштаб текста ниже 0.86; карточка заполнена меньше чем на 45 %.
"""
import io
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decklib import typo  # noqa: E402


def norm(s):
    s = s.replace(' ', ' ').replace(' ', ' ').replace('‑', '-').replace('­', '').replace('**', '')
    return re.sub(r'\s+', '', s)


def pdf_pages(pdf):
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    res = []
    for i in range(1, n + 1):
        t = subprocess.run(['pdftotext', '-raw', '-f', str(i), '-l', str(i), pdf, '-'], capture_output=True, text=True).stdout
        res.append(t)
    return res


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    final = '--final' in sys.argv
    out = args[0]
    man = json.load(io.open(os.path.join(out, 'manifest.json'), encoding='utf-8'))
    fit = json.load(io.open(os.path.join(out, 'fit.json'), encoding='utf-8'))
    fails, warns = [], []
    if bool(man.get('final')) != final:
        fails.append('manifest собран с final=%s, проверка запущена с final=%s' % (man.get('final'), final))
    for c in fit.get('overflow', []):
        fails.append('%s: карточка %s (%s) не поместилась' % (c['file'], c['id'], c['side']))
    fitmap = {f['file']: f['cards'] for f in fit['files']}
    total_cards = 0
    for f in man['files']:
        name = f['file']
        pdf = os.path.join(out, name + '.pdf')
        if not os.path.exists(pdf):
            fails.append('%s: нет PDF' % name)
            continue
        pages = pdf_pages(pdf)
        if len(pages) != len(f['pages']):
            fails.append('%s: страниц %d, а листов по раскладке %d' % (name, len(pages), len(f['pages'])))
            continue
        fonts = subprocess.run(['pdffonts', pdf], capture_output=True, text=True).stdout.split('\n')[2:]
        names = set()
        type3 = False
        for line in fonts:
            if not line.strip():
                continue
            parts = line.split()
            fn = parts[0].split('+')[-1]
            names.add(fn)
            emb = parts[-5] if len(parts) >= 6 else '?'
            if emb != 'yes':
                fails.append('%s: шрифт %s не встроен' % (name, fn))
            if 'Type 3' in line:
                type3 = True
        if type3:
            fails.append('%s: шрифт встроен как набор рисунков (Type 3), а не как шрифт TrueType' % name)
        extra = sorted(n for n in names if n not in ('Inter-Regular', 'Inter-Bold'))
        if extra:
            fails.append('%s: посторонние шрифты %s — в тексте есть знак, которого нет в Inter' % (name, extra))
        nfields = 0
        for pi, (pg, text) in enumerate(zip(f['pages'], pages), 1):
            body = norm(text)
            if '**' in text:
                fails.append('%s, лист %d: в тексте осталась разметка **' % (name, pi))
            for card in pg['cards']:
                total_cards += 1
                for s in card['strings']:
                    t = norm(typo(str(s)))
                    if t not in body and norm(typo(str(s)).upper()) not in body:
                        fails.append('%s, лист %d, карточка %s: в PDF нет строки «%s»' % (name, pi, card['id'], str(s)[:90]))
                    nfields += len(re.findall(r'\[[^\[\]]+\]', str(s)))
        for c in fitmap.get(name, []):
            if c['k'] < 0.86:
                warns.append('%s: карточка %s (%s) — мелкий текст, масштаб %.2f' % (name, c['id'], c['side'], c['k']))
            if c['fill'] < 45:
                warns.append('%s: карточка %s (%s) заполнена на %d %%' % (name, c['id'], c['side'], c['fill']))
        gate = any('Черновик' in t or 'до согласования' in t for t in pages)
        print('%s: листов %d | шрифты %s | полей в скобках %d | строка «до согласования»: %s' % (
            name, len(pages), sorted(names), nfields, 'есть' if gate else 'нет'))
        if final and gate:
            fails.append('%s: в финальной сборке осталась строка «до согласования»' % name)
    print('карточек на листах: %d' % total_cards)
    for w in warns:
        print('  предупреждение:', w)
    if fails:
        for x in fails:
            print('  ОШИБКА:', x)
        print('RESULT: FAIL (%d)' % len(fails))
        sys.exit(1)
    print('RESULT: OK' + (' | предупреждений %d' % len(warns) if warns else ''))


if __name__ == '__main__':
    main()
