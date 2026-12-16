# -*- coding: utf-8 -*-
"""Лист «Как печатать»: сколько копий каждого файла и листов А4 нужно на группу из 6, 10 и 15 человек.

    python3 -I cards_print.py <content_dir> [--final]

--final — чистовая сборка: все файлы согласованы, пометок «черновик» на листе нет.

Читает <content_dir>/files.json и карточки, считает листы каждого файла той же раскладкой, что и cards.py,
и пишет <content_dir>/pechat.json — три карточки-листа А4 (группа `pechat`), которые cards.py печатает
файлом 00_Kak_pechatat. Тираж считается по правилам главы «Печать и реквизит» тетради тренера:
каждому — участников плюс один; паре — пар плюс один; тройке — троек и четвёрок плюс один.

Файл — черновик, если красная строка «Черновик…» (поле gate) стоит на каждой его карточке: такой файл помечен
в таблице. Файл, где черновики лежат вперемешку с готовыми карточками, собрать нельзя: готовую карточку пришлось бы
печатать вместе с несогласованной.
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
    if rule == 'triad_card':                # одна карточка в каждый комплект тройки; на листе — per одинаковых
        return math.ceil((t3 + t4 + 1) / per)
    if rule == 'triad3':                    # в файле три разных набора: тройке — один, четвёрке — два, и один запасной
        return math.ceil((t3 + 2 * t4 + 1) / 3)
    if rule == 'once':
        return 1
    if rule in ('role', 'managers'):        # по списку участников: листы ролей; карточка каждому руководителю
        return None
    raise SystemExit('неизвестное правило тиража %r' % rule)


def is_draft(spec, groups):
    """Файл-черновик: красная строка стоит на каждой карточке файла. Вперемешку — ошибка сборки."""
    marks = []
    for part in spec['parts']:
        for cid in part['cards']:
            g, i = cid.split(':')
            c = [x for x in groups[g] if x['id'] == i][0]
            marks.append(bool(c.get('gate') or (c.get('back') or {}).get('gate')))
    if any(marks) and not all(marks):
        raise SystemExit('%s: карточки-черновики лежат в одном файле с готовыми' % spec['file'])
    return all(marks)


def main():
    content = sys.argv[1]
    final = '--final' in sys.argv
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
        rows.append(dict(spec=spec, pages=pages, sheets=sheets, duplex=duplex, copies=cp, draft=is_draft(spec, groups) and not final,
                         total=[None if c is None else c * sheets for c in cp]))

    def fmt(vals):
        return 'по списку' if vals[0] is None else ' · '.join(str(v) for v in vals)      # неразрывные пробелы: три числа не рвутся по строкам

    def code(stem):
        """Код файла по хвосту его имени: коды в текстах не расходятся с именами файлов."""
        hit = [r['spec']['file'].split('_')[0] for r in rows if r['spec']['file'].split('_', 1)[1] == stem]
        assert len(hit) == 1, stem
        return hit[0]

    def table(part):
        out = [['Файл', 'Что внутри, кому и когда', 'Печать', 'Копий файла', 'Листов А4']]
        for r in part:
            s = r['spec']
            # `proposal` in the tirage: the file is not in the programme, it is a proposal of the author
            what = '%s%s. %s: %s' % (s['title'], ' (предложение)' if s['tirage'].get('proposal') else '',
                                    s['tirage']['who'][0].upper() + s['tirage']['who'][1:], s['tirage']['when'])
            if r['draft']:
                what += '. **Черновик — печатаю после согласования**'
            pr = '%s; %s' % (LAYOUT_RU[s['layout']], 'двусторонняя' if r['duplex'] else 'односторонняя')
            out.append([s['file'].split('_')[0], what, pr, fmt(r['copies']), fmt(r['total'])])
        return out

    kit = [r for r in rows if r['spec'].get('dir', '').startswith('05')]
    after = [r for r in rows if not r['spec'].get('dir', '').startswith('05')]
    half = [r for r in kit if r['spec']['tirage']['rule'] in ('each', 'seat')]
    mine = [r for r in kit if r['spec']['tirage']['rule'] in ('once', 'managers')]
    sets = [r for r in kit if r not in half and r not in mine]
    tot = [sum(r['total'][i] for r in kit if r['total'][0] is not None) for i in range(len(SIZES))]
    ready = [sum(r['total'][i] for r in kit if r['total'][0] is not None and not r['draft']) for i in range(len(SIZES))]
    head = 'Числа через точку — для группы из 6, 10 и 15 человек.'
    cards = [
        dict(id='ПЧ1', band='Как печатать · лист 1 из 3', title='Каждому участнику: копий файла и листов А4',
             lead=head + ' Тираж — участников плюс один; карточек стола — по числу участников.',
             blocks=[
                 dict(t='kv', head=True, grid=True, kw=7, rows=table(half)),
                 dict(t='box', tone='info', title='Как пользоваться таблицей', lines=[
                     '«Копий файла» — сколько раз напечатать файл целиком; «Листов А4» — сколько бумаги это займёт.',
                     'Двусторонние файлы печатаю с переворотом по длинному краю: оборот карточки попадёт на своё лицо.',
                     'Режу по пунктирным линиям. Код в углу карточки — по нему собираю наборы.',
                 ] + ([] if final else [
                     'Красная строка «Черновик…» стоит на каждой карточке файла-черновика: такой файл печатаю только после '
                     'согласования — в таблицах он помечен. После согласования всех черновиков файлы собирают заново, уже без красной строки.',
                 ])),
                 dict(t='p', small=True, text='Бумага плотнее обычной, 160–200 г/м², — предложение: карточки проходят через руки весь день.'),
             ]),
        dict(id='ПЧ2', band='Как печатать · лист 2 из 3', title='Наборы для пар и троек',
             lead=head + ' Набор — паре: пар плюс один; тройке: троек и четвёрок плюс один.',
             blocks=[
                 dict(t='kv', head=True, grid=True, kw=7, rows=table(sets)),
                 dict(t='list', items=[
                     '**Наборы роли** (%s, %s) печатаю по списку участников: лист роли — по числу участников с этой ролью '
                     'и один запасной лист каждой роли (запас — предложение). Роль участника выбираю по его подразделению.'
                     % (code('Nabory_roli'), code('Nabor_roli_rukovoditelya')),
                     '**Ситуации для СТОП** (%s): в файле четыре разных набора — клиент, резкое письмо, планёрка, найденная ошибка; '
                     'паре — один набор.' % code('Situacii_dlya_STOP'),
                     '**«Коллеге тяжело»** (%s): в файле три разных набора — А, Б и В; тройке — один, четвёрке — два разных.'
                     % code('Kollege_tyazhelo'),
                     ('**«Трудный клиент», продажи, уровень 3** (%s): вкладываю по карточке в каждый комплект %s.' if final else
                      '**«Трудный клиент», продажи, уровень 3** (%s): печатаю после ответа банка [канал, кто] и вкладываю '
                      'по карточке в каждый комплект %s. До ответа продажи играют уровни 1 и 2.')
                     % (code('Trudnyy_klient_prodazhi_uroven_3'), code('Trudnyy_klient')),
                     'В каждом наборе, кроме фраз (%s) и «Трудного клиента» (%s), сверх карточек из тетради тренера — ещё карточка правил '
                     'или обложка (предложение).' % (code('Frazy_pomogaet_meshaet'), code('Trudnyy_klient')),
                 ]),
             ]),
        dict(id='ПЧ3', band='Как печатать · лист 3 из 3', title='Карточки тренера и листы к встрече через месяц',
             lead=head,
             blocks=[
                 dict(t='kv', head=True, grid=True, kw=7, rows=table(mine)),
                 dict(t='list', items=[
                     '**«Разбор без поиска виноватых»** (%s): по карточке каждому руководителю в группе и одна запасная; '
                     'лист даёт четыре карточки.' % code('Razbor_bez_poiska_vinovatyh'),
                     ('**Всего на день тренинга** — без наборов роли и карточек руководителям: %s листов А4.' % fmt(tot)) if final else
                     ('**Всего на день тренинга** — без наборов роли и карточек руководителям: %s листов А4; '
                      'из них без файлов-черновиков — %s.' % (fmt(tot), fmt(ready))),
                     'Рабочую тетрадь участника (7 · 11 · 16 экземпляров), бланки самотеста и запасные листы тетради '
                     'печатаю по главе «Печать и реквизит» тетради тренера.',
                 ]),
                 dict(t='h', text='К встрече через месяц'),
                 dict(t='p', small=True, text='Файлы лежат в папке 06_Do_i_posle — рядом с анкетой до тренинга, памяткой руководителю, '
                                             'напоминаниями и слайдами встречи. Лист встречи — предложение.'),
                 dict(t='kv', head=True, grid=True, kw=7, rows=table(after)),
             ]),
    ]
    io.open(os.path.join(content, 'pechat.json'), 'w', encoding='utf-8').write(
        json.dumps(dict(group='pechat', cards=cards), ensure_ascii=False, indent=1))
    for r in rows:
        print('%-40s стр. %d | листов в копии %d | копий %s | листов %s%s' % (
            r['spec']['file'], r['pages'], r['sheets'], fmt(r['copies']), fmt(r['total']), ' | черновик' if r['draft'] else ''))
    print('всего листов на день тренинга без наборов роли и карточек руководителям: %s; без черновиков: %s' % (fmt(tot), fmt(ready)))


if __name__ == '__main__':
    main()
