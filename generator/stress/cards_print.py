# -*- coding: utf-8 -*-
"""Лист «Как печатать»: сколько копий каждого файла и листов А4 нужно на группу из 6, 10 и 15 человек.

    python3 -I cards_print.py <content_dir>

Читает <content_dir>/files.json и карточки, считает листы каждого файла той же раскладкой, что и cards.py,
и пишет <content_dir>/pechat.json — две карточки-листа А4 (группа `pechat`), которые cards.py печатает
файлом 00_Kak_pechatat. Тираж считается по правилам главы «Печать и реквизит» тетради тренера:
каждому — участников плюс один; паре — пар плюс один; тройке — троек и четвёрок плюс один.
"""
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cards as C  # noqa: E402

SIZES = (6, 10, 15)
# глава «Партнёр дня и тройка дня» тетради тренера: сколько пар (тройка при нечётном числе считается за пару),
# троек и четвёрок в группе
PAIRS = {6: 3, 10: 5, 15: 7}
TRIADS = {6: (2, 0), 10: (2, 1), 15: (5, 0)}            # (троек, четвёрок)
LAYOUT_RU = {'a6': 'А6, 4 на листе', 'a7': 'А7, 8 на листе', 'a5': 'А5, 2 на листе', 'a4': 'А4, лист целиком'}


def copies(rule, n, per):
    """Сколько раз печатать файл целиком для группы из n человек; None — считается по списку участников."""
    t3, t4 = TRIADS[n]
    if rule == 'each':                      # каждому участнику и один запасной
        return math.ceil((n + 1) / per)
    if rule == 'seat':                      # по числу участников
        return math.ceil(n / per)
    if rule == 'triad':                     # комплект на тройку или четвёрку и один запасной
        return t3 + t4 + 1
    if rule == 'pair':                      # набор на пару и один запасной
        return PAIRS[n] + 1
    if rule == 'pair4':                     # в файле четыре разных набора: нужно «пар плюс один» наборов
        return math.ceil((PAIRS[n] + 1) / 4)
    if rule == 'triad3':                    # в файле три разных набора: тройке — один, четвёрке — два, и один запасной
        return math.ceil((t3 + 2 * t4 + 1) / 3)
    if rule == 'once':
        return 1
    if rule == 'role':
        return None
    raise SystemExit('неизвестное правило тиража %r' % rule)


def main():
    content = sys.argv[1]
    groups = C.load_groups(content)
    groups.pop('pechat', None)
    files = json.load(io.open(os.path.join(content, 'files.json'), encoding='utf-8'))['files']
    rows = []
    for spec in files:
        tir = spec.get('tirage')
        if not tir:
            continue
        _, meta = C.compose(spec, groups, False)
        pages = len(meta)
        duplex = any(p['side'] == 'оборот' for p in meta)
        sheets = pages // 2 if duplex else pages
        if duplex and pages % 2:
            raise SystemExit('%s: двусторонний файл с нечётным числом страниц' % spec['file'])
        per = C.LAYOUTS[spec['layout']][0] * C.LAYOUTS[spec['layout']][1]
        cp = [copies(tir['rule'], n, per) for n in SIZES]
        rows.append(dict(spec=spec, pages=pages, sheets=sheets, duplex=duplex, copies=cp,
                         total=[None if c is None else c * sheets for c in cp]))

    def fmt(vals):
        return 'по списку' if vals[0] is None else '\u00a0·\u00a0'.join(str(v) for v in vals)      # неразрывные пробелы: три числа не рвутся по строкам

    def table(part):
        out = [['Файл', 'Что внутри, кому и когда', 'Печать', 'Копий файла', 'Листов А4']]
        for r in part:
            s = r['spec']
            what = '%s. %s: %s' % (s['title'], s['tirage']['who'][0].upper() + s['tirage']['who'][1:], s['tirage']['when'])
            pr = '%s; %s' % (LAYOUT_RU[s['layout']], 'двусторонняя' if r['duplex'] else 'односторонняя')
            out.append([s['file'].split('_')[0], what, pr, fmt(r['copies']), fmt(r['total'])])
        return out

    kit = [r for r in rows if r['spec'].get('dir', '').startswith('05')]
    after = [r for r in rows if not r['spec'].get('dir', '').startswith('05')]
    half = [r for r in kit if r['spec']['tirage']['rule'] in ('each', 'seat')]
    sets = [r for r in kit if r not in half]
    tot = [sum(r['total'][i] for r in kit if r['total'][0] is not None) for i in range(len(SIZES))]
    head = 'Числа через точку — для группы из 6, 10 и 15 человек.'
    cards = [
        dict(id='ПЧ1', band='Как печатать · лист 1 из 2', title='Каждому участнику: копий файла и листов А4',
             lead=head + ' Тираж — участников плюс один; карточек стола — по числу участников.',
             blocks=[
                 dict(t='kv', head=True, grid=True, kw=7, rows=table(half)),
                 dict(t='box', tone='info', title='Как пользоваться таблицей', lines=[
                     '«Копий файла» — сколько раз напечатать файл целиком; «Листов А4» — сколько бумаги это займёт.',
                     'Двусторонние файлы печатаю с переворотом по длинному краю: оборот карточки попадёт на своё лицо.',
                     'Режу по пунктирным линиям. Код в углу карточки — по нему собираю наборы после резки.',
                     'Красная строка «Черновик…» на карточке значит: до согласования её не печатаю. '
                     'После согласования файлы собирают заново без этих строк.',
                 ]),
                 dict(t='p', small=True, text='Бумага плотнее обычной, 160–200 г/м², — предложение: карточки проходят через руки весь день.'),
             ]),
        dict(id='ПЧ2', band='Как печатать · лист 2 из 2', title='Наборы для пар и троек, карточки тренера',
             lead=head + ' Набор — паре: пар плюс один; тройке: троек и четвёрок плюс один.',
             blocks=[
                 dict(t='kv', head=True, grid=True, kw=7, rows=table(sets)),
                 dict(t='list', items=[
                     '**Наборы роли** (K08, K09) печатаю по списку участников: лист роли — по числу участников с этой ролью '
                     'и один запасной лист каждой роли (запас — предложение). Роль участника выбираю по его подразделению.',
                     '**Ситуации для СТОП** (K07): в файле четыре разных набора — клиент, резкое письмо, планёрка, найденная ошибка; '
                     'паре — один набор.',
                     '**«Коллеге тяжело»** (K10): в файле три разных набора — А, Б и В; тройке — один, четвёрке — два разных.',
                     '**Всего на день тренинга без наборов роли:** %s листов А4.' % fmt(tot),
                 ]),
                 dict(t='h', text='К встрече через месяц — папка 06_Do_i_posle'),
                 dict(t='kv', head=True, grid=True, kw=7, rows=table(after)),
             ]),
    ]
    io.open(os.path.join(content, 'pechat.json'), 'w', encoding='utf-8').write(
        json.dumps(dict(group='pechat', cards=cards), ensure_ascii=False, indent=1))
    for r in rows:
        print('%-40s стр. %d | листов в копии %d | копий %s | листов %s' % (
            r['spec']['file'], r['pages'], r['sheets'], fmt(r['copies']), fmt(r['total'])))
    print('всего листов на день тренинга без наборов роли: %s' % fmt(tot))


if __name__ == '__main__':
    main()
