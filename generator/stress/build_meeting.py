# -*- coding: utf-8 -*-
"""Slides of the meeting in a month: D04_Vstrecha_cherez_mesyac.pptx - nine slides for 60 minutes.

usage: build_meeting.py <template.pptx> <assets_dir> <meeting_notes.json|-> <out.pptx> [bank|teal|green]

The same template, look and pieces as the deck of the day (build_deck.py; bank - the glass look, the default): cover, cards, the self-test slide,
the three doors, the final table of steps. The steps and their minutes are the row «Встреча через месяц» of section 4.5
of Struktura_novogo_treninga.md and the chapter of the trainer notebook (MEETING_ROWS in trainer_book.py).
What only the bank knows stays a field in square brackets; in the notes a rule the bank has not approved is marked
«предложение», an unconfirmed fact - «допущение».

The list of slides is fixed: SLIDES holds the nine headings, check_meeting() compares the built file with it.
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_deck import Deck, DOORS, DOORS_FOOT, GAP                                    # noqa: E402
from decklib import X0, CW, X1, card, label, audit_text                                # noqa: E402

# n -> (heading, time line for the notes, materials in the hands of the participants)
SLIDES = [
    ('1', 'Сегодня сверяем, что прижилось за месяц, — и уходим с тремя новыми планами',
     'минуты 0–5 из 60 · слайды 1–3: открытие, правила и два замера', ''),
    ('2', 'Правила те же: делаю мягко, могу пропустить, чужое не выношу',
     'минуты 0–5 из 60 · слайды 1–3: открытие, правила и два замера', 'тетрадь, стр. 17'),
    ('3', 'Сначала два замера: число от 0 до 10 — себе, анонимный лист «что применял» — в ящик',
     'минуты 0–5 из 60 · слайды 1–3: открытие, правила и два замера', 'лист встречи; лист «что применял»'),
    ('4', 'Тот же самотест даёт второе число — сравниваю его только с собой',
     'минуты 5–15 · 10 минут; самотеста в день тренинга не было — слайд скрыт', 'тетрадь, стр. 7 и 6'),
    ('5', 'Один случай за месяц разбираем в тройке — свой или с карточки, на 3–5 баллов и без имён',
     'минуты 15–35 · 20 минут: 5 сам + 15 в тройке', 'лист встречи; карточки ситуаций для СТОП'),
    ('6', 'Письмо себе — проверка месяца: что из написанного я уже делаю',
     'минуты 35–45 · 10 минут', 'запечатанное письмо; тетрадь, стр. 20'),
    ('7', 'На следующий месяц — три новых плана: точный сигнал и одно действие',
     'минуты 45–55 · 10 минут', 'лист встречи; тетрадь, стр. 18'),
    ('8', 'Самопомощи мало — идём за помощью: три двери, и любая может быть первой; при прямой угрозе жизни — сразу 103',
     'минуты 55–60 · слайды 8 и 9', 'тетрадь, стр. 17'),
    ('9', 'С завтрашнего утра: делаю первый из трёх новых планов — и раз в неделю пишу напарнику',
     'минуты 55–60 · слайды 8 и 9', 'лист встречи'),
]
TITLE = {n: t for n, t, _, _ in SLIDES}
# Line breaks set by hand where the automatic balance splits a phrase. Only the breaks differ from the heading.
BREAKS = {
    '1': 'Сегодня сверяем,\nчто прижилось за месяц, —\nи уходим с тремя\nновыми планами',
}


class Meeting(Deck):
    def __init__(self, template, key, assets, notes):
        Deck.__init__(self, template, key, assets, notes, '')
        self.map = {n: (when, hands) for n, _, when, hands in SLIDES}
        self.breaks = BREAKS

    def note_text(self, n):
        when, hands = self.map[n]
        parts = ['Время: ' + when + ('\nВ руках: ' + hands if hands else '')]
        d = self.notes.get(n) or {}
        for key, cap in (('say', 'ГОВОРЮ'), ('do', 'ДЕЛАЮ'), ('trainer', 'ДЛЯ ТРЕНЕРА')):
            t = (d.get(key) or '').strip()
            if t:
                parts.append(cap + '\n' + t)
        return '\n\n'.join(parts)


def build(d):
    # ------------------------------------------------------------------ открытие, минуты 0-5
    d.section = 'Встреча через месяц · открытие'
    d.full('1', TITLE['1'], 'cover_v1_kalendar.jpg', 'ВСТРЕЧА ЧЕРЕЗ МЕСЯЦ · 60 МИНУТ',
           thoughts=['Сверяем числа — только с собой', 'Разбираем один случай за месяц', 'Открываем письмо и пишем три новых плана'],
           foot='[дата] · Учебный центр', tw=6.0)

    s, top = d.new('2', TITLE['2'])
    d.cards(s, [
        dict(num='01', title='«Пас» на любое упражнение', text='Без объяснений'),
        dict(num='02', title='Ситуация — на 3–5 баллов из 10'),
        dict(num='03', title='Чужие истории из зала не выносим'),
    ], top + 0.2, 3.25, tsizes=(24, 22, 20, 18), bsizes=(16, 15, 14))
    b = card(s, X0, top + 3.75, CW, 0.7, 'accent1', r_in=0.18, name='Строка внизу')
    label(b, 'Тяжёлая тема — стр. 17, записка или разговор со мной', 17, 'FFFFFF', inset=(0.3, 0, 0.3, 0))

    d.section = 'Встреча через месяц · два замера'
    s, top = d.new('3', TITLE['3'])
    d.cards(s, [
        dict(num='1', kicker='себе', title='Напряжение сейчас — число от 0 до 10', text='Обведите на листе встречи. Вслух не называем'),
        dict(num='2', kicker='в ящик у выхода', title='Лист «что применял»', text='Анонимно. Отметка согласия — по желанию'),
    ], top + 0.3, 3.9, tsizes=(26, 24, 22, 20), bsizes=(17, 16, 15), tmax=2)

    d.selftest('4', TITLE['4'], 'Тот же самотест', '2', 'числа: в день тренинга и сегодня',
               ['Не диагноз и не оценка сотрудника', 'Число видите только вы', 'Запись — стр. 7 тетради, строка «Через месяц»'])

    # ------------------------------------------------------------------ один случай, минуты 15-35
    d.section = 'Встреча через месяц · один случай'
    s, top = d.new('5', TITLE['5'])
    d.cards(s, [
        dict(num='1', title='Что произошло — только факты'),
        dict(num='2', title='Какой приём я применил — или какой подошёл бы'),
        dict(num='3', title='Что сделаю в следующий раз'),
    ], top + 0.3, 3.0, tsizes=(22, 20, 19, 18, 17))
    d.chips(s, ['5 минут сам', '15 минут в тройке: слушаем и спрашиваем, не советуем'], y=top + 3.65)

    # ------------------------------------------------------------------ письмо себе, минуты 35-45
    d.section = 'Встреча через месяц · письмо себе'
    s, top = d.new('6', TITLE['6'])
    pw, hh = 3.6, 4.2
    d.pic(s, 'm_68_konvert.jpg', X1 - pw, top + 0.1, pw, hh, 'Иллюстрация: конверт')
    d.rows(s, top + 0.1, ['Что из письма уже делаю', 'Что оказалось труднее, чем я думал', 'Что беру на следующий месяц: один приём или один план'],
           h=1.23, gap=0.255, w=CW - pw - GAP, sz=20)

    # ------------------------------------------------------------------ три новых плана, минуты 45-55
    d.section = 'Встреча через месяц · три новых плана'
    s, top = d.new('7', TITLE['7'])
    d.cards(s, [
        dict(num='?', title='Сигнал точный?'),
        dict(num='?', title='Действие одно?'),
        dict(num='?', title='Что помешает — и какой запасной план?'),
    ], top + 0.3, 3.0, tsizes=(24, 22, 20, 18))
    d.chips(s, ['Три плана — на листе встречи', 'Проверка — с соседом по тройке'], y=top + 3.65)

    # ------------------------------------------------------------------ что дальше, минуты 55-60
    d.section = 'Встреча через месяц · что дальше'
    s, top = d.new('8', TITLE['8'])
    yb = d.doors(s, top, DOORS)
    d.foot(s, DOORS_FOOT, y=yb + 0.3, sz=17, color='tx1', bold=True)

    s, top = d.new('9', TITLE['9'])
    d.next_steps(s, top, (('Завтра', 'Я', 'Первый из трёх новых планов'), ('Каждую неделю', 'Я и напарник', 'Одно сообщение'),
                          ('Через месяц', 'Я', 'Перечитываю лист встречи')), 'm_70_shagi.jpg', 'Иллюстрация: шаги')


def check_meeting(d, notes):
    """The file follows the list: nine slides, the headings word for word, notes for every slide."""
    bad = []
    built = [(i['n'], i['title']) for i in d.info]
    want = [(n, t) for n, t, _, _ in SLIDES]
    if built != want:
        bad.append('the slides differ from the list: %s' % [b for b, w in zip(built, want) if b != w][:3])
    for n, _, _, _ in SLIDES:
        nn = notes.get(n) or {}
        for key in ('say', 'do', 'trainer'):
            if not (nn.get(key) or '').strip():
                bad.append('slide %s: the notes have no «%s»' % (n, key))
    extra = sorted(set(notes) - {n for n, _, _, _ in SLIDES})
    if extra:
        bad.append('notes for slides that do not exist: %s' % extra)
    return bad


def main():
    template, assets, notes_path, out = sys.argv[1:5]
    key = sys.argv[5] if len(sys.argv) > 5 else 'bank'
    notes = {}
    if notes_path != '-' and os.path.isfile(notes_path):
        with open(notes_path, encoding='utf-8') as f:
            notes = json.load(f)
    d = Meeting(template, key, assets, notes)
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
    print('palette', key, '| slides', len(d.info), '| notes', len(notes))
    for i in d.info:
        print('  heading %s: %spt, %d lines' % (i['n'], i['size'], i['lines']))
    bad = check_meeting(d, notes) if notes_path != '-' else []
    for b in bad + ['%s is wider than its box' % name for name, _ in wide]:
        print('FAIL:', b)
    print('RESULT:', 'OK' if not (bad or wide) else 'FAIL')
    sys.exit(1 if (bad or wide) else 0)


if __name__ == '__main__':
    main()
