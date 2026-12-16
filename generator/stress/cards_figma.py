# -*- coding: utf-8 -*-
"""Карточки и листы: данные для макетов в Figma — то же содержание и та же раскладка по листам, что в PDF.

    python3 cards_figma.py <content_dir> <build_dir> <out_dir>

<build_dir> — папка сборки (build_cards.sh с KEEP=...), в ней measure.json от cards_measure.js: масштаб текста каждой
карточки и доли ширины столбцов таблиц — как в напечатанном PDF.
Пишет <out_dir>/<файл>.json — по одному на файл для печати:
    {file, title, layout, print, pages: [{side, slots: [ключ карточки | null]}], cards: {ключ: карточка}}
Карточка — как в cards_content, но строки уже прошли типографику (неразрывные пробелы), подписи в полосе и подзаголовки
стоят прописными, добавлены code (код в углу), k (масштаб текста), tables (доли столбцов), uni (группа общего масштаба).
Макет строит cards_figma_plugin.js: его код вместе с этими данными исполняется в файле Figma.
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cards import LAYOUTS, EXAMPLE, FOOT, load_groups, plan   # noqa: E402
from decklib import typo                                      # noqa: E402


def T(s):
    return typo(str(s))


def prep_blocks(blocks):
    out = []
    for b in blocks:
        t = b['t']
        n = dict(t=t)
        if t == 'p':
            n['text'] = T(b['text'])
            if b.get('small'):
                n['small'] = 1
        elif t == 'h':
            n['text'] = T(b['text'].upper())
        elif t in ('list', 'checks'):
            n['items'] = [T(x) for x in b['items']]
        elif t == 'steps':
            n['items'] = [[T(it['h']), T(it['d']) if it.get('d') else ''] if isinstance(it, dict) else [T(it), '']
                          for it in b['items']]
        elif t == 'say':
            n['label'] = T(b['label'].upper()) if b.get('label') else ''
            n['items'] = [T(x) for x in b['items']]
        elif t == 'box':
            n['tone'] = b.get('tone', 'info')
            n['title'] = T(b['title']) if b.get('title') else ''
            n['lines'] = [T(x) for x in b['lines']]
        elif t in ('quote', 'big'):
            n['text'] = T(b['text'])
        elif t == 'kv':
            n['rows'] = [[T(c) if str(c) != '' else '' for c in row] for row in b['rows']]
            for k in ('head', 'wide', 'grid', 'check'):
                if b.get(k):
                    n[k] = 1
            for k in ('rowh', 'kw'):
                if b.get(k):
                    n[k] = b[k]
        elif t == 'lines':
            n['label'] = T(b['label']) if b.get('label') else ''
            n['n'] = int(b.get('n', 2))
            if b.get('h'):
                n['h'] = b['h']
        elif t == 'fields':
            n['rows'] = [T(x) for x in b['rows']]
        elif t == 'scale':
            n['items'] = [T(x) for x in b['items']]
        elif t == 'cols':
            n['cols'] = [prep_blocks(col) for col in b['cols']]
        elif t != 'spacer':
            raise SystemExit('неизвестный блок: %r' % t)
        out.append(n)
    return out


def prep_card(card, code, m, uni, final):
    c = dict(code=code, k=m['k'], band=T(card['band'].upper()), blocks=prep_blocks(card.get('blocks', [])))
    for k in ('title', 'lead'):
        if card.get(k):
            c[k] = T(card[k])
    c['foot'] = T(card.get('foot') or FOOT)
    if card.get('level'):
        c['level'] = card['level']
    if card.get('center'):
        c['center'] = 1
    if card.get('example'):
        c['example'] = T(EXAMPLE)
    if card.get('gate') and not final:
        c['gate'] = T(card['gate'])
    if card.get('tone'):
        c['tone'] = card['tone']
    if m['tables']:
        c['tables'] = m['tables']
    if uni:
        c['uni'] = uni
    return c


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    final = '--final' in sys.argv
    content_dir, build_dir, out_dir = args[:3]
    os.makedirs(out_dir, exist_ok=True)
    groups = load_groups(content_dir)
    files = json.load(io.open(os.path.join(content_dir, 'files.json'), encoding='utf-8'))
    measure = {f['file']: f['cards'] for f in json.load(io.open(os.path.join(build_dir, 'measure.json'), encoding='utf-8'))['files']}
    total = 0
    for spec in files['files']:
        ms = iter(measure[spec['file']])
        pages, cards = [], {}
        for pg in plan(spec, groups):
            slots = []
            for s in pg['slots']:
                if s is None:
                    slots.append(None)
                    continue
                card, code = s
                m = next(ms)
                if (m['id'], m['side']) != (code, pg['side']):
                    raise SystemExit('%s: замер %s (%s) не совпал с карточкой %s (%s)' % (spec['file'], m['id'], m['side'], code, pg['side']))
                key = '%s|%s|%s%s' % (code, pg['side'], m['k'], '|' + pg['uni'].rsplit('#', 1)[1] if pg['uni'] else '')      # своя на каждую часть файла
                new = prep_card(card, code, m, pg['uni'], final)
                if cards.setdefault(key, new) != new:
                    raise SystemExit('%s: карточка %s стоит на листах в двух разных видах' % (spec['file'], key))
                slots.append(key)
            pages.append(dict(side=pg['side'], slots=slots))
        if next(ms, None) is not None:
            raise SystemExit('%s: в measure.json карточек больше, чем на листах' % spec['file'])
        cols, rows = LAYOUTS[spec['layout']][:2]
        data = dict(file=spec['file'], title=T(spec['title']), layout=spec['layout'], print=T(spec.get('print', '')), pages=pages, cards=cards)
        text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        io.open(os.path.join(out_dir, spec['file'] + '.json'), 'w', encoding='utf-8').write(text)
        total += len(text)
        print('%-40s листов %d, разных карточек %2d, ячеек %d×%d, знаков %6d' % (spec['file'], len(pages), len(cards), cols, rows, len(text)))
    print('всего знаков: %d' % total)


if __name__ == '__main__':
    main()
