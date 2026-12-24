# -*- coding: utf-8 -*-
"""Slides of the middle of the day: blocks 7-9 of the manual (brake, tank, steering wheel)."""
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

from lib import E, G, SW, dl, gfill, line
from slides_1 import FOCUS, car_part, field


def numrows(D, c, items, x=None, y=None, w=None, sz=19, gap=0.2, d=0.6, hot=None):
    """Numbered rows: a number in a circle and a line of text. hot - index of the highlighted row."""
    x = c.x if x is None else x
    y = c.y if y is None else y
    w = c.w if w is None else w
    for i, t in enumerate(items):
        tw = w - d - 0.3
        hh = max(d, D.th(t, tw, sz, hot == i, 1.08))
        o = dl.oval(c.s, x, y + (hh - d) / 2, d, G['lime'] if hot == i else G['brand'])
        dl.put_text(o.text_frame, [dict(t=str(i + 1), sz=int(d * 30), b=True, color=G['deep'] if hot == i else G['white'],
                                        align=PP_ALIGN.CENTER, typo=False)], anchor=MSO_ANCHOR.MIDDLE)
        D.tx(c, x + d + 0.3, y, tw, hh, t, sz, c.ink, b=(hot == i), an='m', lnsp=1.08)
        y += hh + gap
    if y - gap > c.bottom + 0.03:
        D.warn.append('slide %d: numbered rows end at %.2f' % (c.no, y - gap))
    return y - gap


def caution(D, c, x, y, w, text, sz=13.5):
    """A safety note: who does the exercise in a lighter way."""
    h = D.th(text, w - 0.75, sz, False, 1.1) + 0.24
    sh = dl.card(c.s, x, y, w, h, G['sand'], r_in=0.14)
    line(sh, G['amber'], 1.0)
    dl.shadow(sh, None)
    c.s.shapes.add_picture(D.icon('alert-triangle', 'g'), E(x + 0.18), E(y + (h - 0.3) / 2), E(0.3), E(0.3))
    D.tx(c, x + 0.62, y + 0.02, w - 0.75, h - 0.04, text, sz, '6A4300', an='m', lnsp=1.1)
    return y + h


def verdict(D, c, x, y, w, h, icon, head, text, tag, good):
    """A card with a coloured verdict: what works and what does not."""
    col = G['brand'] if good else G['red']
    D.panel(c, x, y, w, h)
    top = dl.rrect(c.s, x + 0.3, y, w - 0.6, 0.075, col, radius=0.5)
    dl.shadow(top, None)
    dl.oval(c.s, x + 0.3, y + 0.36, 0.8, col)
    c.s.shapes.add_picture(D.icon(icon, 'w'), E(x + 0.48), E(y + 0.54), E(0.44), E(0.44))
    D.tx(c, x + 1.3, y + 0.36, w - 1.55, 0.8, head, 21, G['ink'], b=True, an='m')
    D.tx(c, x + 0.34, y + 1.4, w - 0.64, h - 2.15, text, 17, G['text'], lnsp=1.12)
    D.pill(c, x + 0.34, y + h - 0.6, tag, name='v_' + tag[:5], fill=col, color=G['white'])


def breath(D, c, big, word, cx=10.0, cy=4.05):
    """The breathing circle: it is small before the inhale and large after it, so a slow Morph shows the breath."""
    for k, (dd, dash, a) in enumerate(((4.6, 'dash', 80), (4.95, None, 35))):
        r = c.s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - dd / 2), E(cy - dd / 2), E(dd), E(dd))
        r.fill.background()
        line(r, G['lime'], 1.1 if dash else 0.75, dash, alpha=a)
        dl.shadow(r, None)
        r.name = '!!br_ring%d' % k
    d = 4.2 if big else 1.75
    o = c.s.shapes.add_shape(MSO_SHAPE.OVAL, E(cx - d / 2), E(cy - d / 2), E(d), E(d))
    gfill(o, [(0, '8CF06E', None), (100, '55D337', None)], 90)
    dl.no_line(o)
    dl.shadow(o, G['deep'], 26, blur=0.3, dist=0.05)
    o.name = '!!breath'
    D.tx(c, cx - 2.0, cy - 0.5, 4.0, 1.0, word, 44 if big else 21, G['deep'], b=True, al='c', an='m', name='!!br_word')


def count5(D, c, x, y):
    """One to five: the count of a breath."""
    for i in range(5):
        o = dl.oval(c.s, x + i * 0.86, y, 0.66, None, name='!!cnt%d' % i)
        line(o, G['lime'], 1.1, alpha=80)
        dl.put_text(o.text_frame, [dict(t=str(i + 1), sz=20, b=True, color=G['white'], align=PP_ALIGN.CENTER, typo=False)],
                    anchor=MSO_ANCHOR.MIDDLE)


def zones(D, c, cx, cy, d=3.7):
    """Three circles one inside another: what I control, what I influence, what I accept."""
    spec = [(1.0, G['soft'], 'Принимаю', G['ink']), (0.69, G['mint'], 'Влияю', G['ink']), (0.4, G['brand'], 'Контролирую', G['white'])]
    for k, (f, col, label, ink) in enumerate(spec):
        dd = d * f
        o = dl.oval(c.s, cx - dd / 2, cy - dd / 2, dd, col, name='!!zone%d' % k)
        line(o, G['brand'] if k == 0 else G['white'], 1.0 if k == 0 else 1.5, 'dash' if k == 0 else None)
        dl.shadow(o, None)
        if k < 2:
            band = d * (f - spec[k + 1][0]) / 2
            D.tx(c, cx - 1.2, cy - dd / 2 + band / 2 - 0.16, 2.4, 0.32, label, 13.5, ink, b=True, al='c', an='m')
        else:
            D.tx(c, cx - dd / 2, cy - 0.16, dd, 0.32, label, 12.5, ink, b=True, al='c', an='m')


def chat(D, c, x, y, w, who, when, text):
    """A message in a work chat."""
    h = 2.85
    D.panel(c, x, y, w, h)
    D.chip(c, x + 0.26, y + 0.2, 0.56, 'user')
    D.rich(c, x + 0.98, y + 0.18, w - 1.2, 0.6, [dict(t=who, sz=16, b=True, color=G['ink']), dict(t='рабочий чат', sz=12, color=G['grey'])], an='m')
    ln = dl.rrect(c.s, x + 0.26, y + 0.92, w - 0.52, 0.02, G['line'], radius=0.5)
    dl.shadow(ln, None)
    bub = dl.card(c.s, x + 0.26, y + 1.14, w - 1.0, 1.15, G['soft'], r_in=0.22)
    dl.shadow(bub, None)
    D.tx(c, x + 0.5, y + 1.14, w - 1.48, 1.15, text, 20, G['ink'], b=True, an='m', lnsp=1.1)
    D.tx(c, x + 0.26, y + 2.38, w - 1.0, 0.3, when, 12, G['grey'], al='r')
    return y + h


def build(D):
    # ============================================================ block 7: the brake
    car_part(D, 7, 'brake', 'Тормоз: четыре приёма, которые останавливают разгон прямо в момент стресса',
             'Каждый приём пробуем на себе.', 'pedals', (1.72, 0.42, 0.44) + FOCUS, 'player-pause', D.man(7, 1, 1, 1),
             pill='Тормоз · в момент стресса')

    c = D.slide('dark', 7, 'Ответь сразу', 'Сейчас прозвучит реплика клиента. Сразу запишите первое, что хочется ответить', icon='bolt', tw=4.9,
                max_lines=6, sizes=[28, 26, 24], notes=D.man(7, 1, 2, 3), bars=False)
    D.rows(c, [('pencil', 'Дословно, как есть'), ('lock', 'Это только для вас: вслух читать не будем')], w=4.9, sz=16.5, gap=0.2, d=0.54)
    vw = 6.35
    D.video(c, D.media('scena2.mp4'), D.media('scena2_poster.jpg'), SW - vw - 0.72, 1.75, vw, vw * 9 / 16.0, name='scene2')

    c = D.slide('light', 7, 'Ответь сразу', 'Запишите ответ – и поставьте рядом число напряжения от 0 до 10', icon='pencil', notes=D.man(7, 1, 3, 4))
    D.quote(c, c.x, c.y + 0.05, c.w, 1.6, '«Я звоню третий раз, и каждый раз мне говорят разное. Вы там друг с другом вообще разговариваете?»',
            who='Клиент, по телефону', sz=20)
    D.scale(c, c.x + 0.1, c.y + 2.0, 10.2, '0 – совсем спокойно', '10 – предельное напряжение')

    c = D.slide('light', 7, 'Как работает тормоз', 'Ответ пришёл раньше, чем вы его выбрали: тело решает за нас – бей, беги или замри',
                icon='bolt', max_lines=2, notes=D.man(7, 2) + '\n\n' + D.man(7, 3, 11, 11))
    yb = D.cards(c, [dict(icon='sword', h='Бей', t='Нападаю: спорю, повышаю голос'), dict(icon='run', h='Беги', t='Ухожу: отмалчиваюсь, передаю клиента другому'),
                     dict(icon='snowflake', h='Замри', t='Теряюсь и не могу подобрать слова')], y=c.y + 0.02, h=2.48)
    D.quote(c, c.x, yb + 0.2, c.w, 1.28, 'Первую вспышку мы не выбираем. А что будет через секунду после неё – это уже навык',
            who='Газ нажимается сам – значит, в такой момент нужен тормоз', sz=18)

    c = D.slide('light', 7, 'Как работает тормоз', '«Выпустить пар» злость не снижает – снижает то, что успокаивает тело', icon='flame',
                notes=D.man(7, 3, 12, 12))
    cw = (c.w - 0.36) / 2
    verdict(D, c, c.x, c.y + 0.1, cw, 3.2, 'flame', 'Выплеснуть злость', 'Накричать, стукнуть по столу, порвать бумагу', 'Злость не снижает', False)
    verdict(D, c, c.x + cw + 0.36, c.y + 0.1, cw, 3.2, 'leaf', 'Успокоить тело', 'Дыхание, мышцы, пауза', 'Снижает', True)

    c = D.slide('light', 7, 'Как работает тормоз', 'У тормоза четыре приёма – от самого короткого до самого полного', icon='player-pause',
                notes=D.man(7, 3, 12, 13))
    D.cards(c, [dict(icon='wind', h='Три длинных выдоха', t='Когда нет и минуты'),
                dict(icon='lungs', h='Медленное дыхание «вдох 5 – выдох 5»', t='Когда есть минута и больше'),
                dict(icon='hand-rock', h='Расслабление мышц вполсилы', t='Когда тело зажато'),
                dict(icon='hand-stop', h='Пауза СТОП', t='Чтобы ответить по делу, а не на эмоции')], y=c.y + 0.15, hsz=18.5, tsz=15, num=True)

    c = D.slide('light', 7, 'Приём 1 · три длинных выдоха', 'Нет и минуты – три длинных выдоха: со стороны их почти не видно', icon='wind',
                badge=('3', 'цикла'), notes=D.man(7, 4))
    yb = D.route(c, [('wind', 'Вдох носом', ''), ('wind', 'Ещё один короткий вдох сверху', ''), ('wind', 'Медленный выдох', 'вдвое длиннее вдоха, без усилия')],
                 y=c.y + 0.2, w=c.w, d=1.0, sz=15, head_sz=18, numbered=True, pre='ex')
    x = c.x + 1.4
    for icon, t in (('building-bank', 'У окна – выдох ртом'), ('phone-call', 'На звонке – выдох носом')):
        w = dl.text_w(t, 17, True) + 1.25
        D.panel(c, x, yb + 0.45, w, 0.84, r=0.42)
        D.chip(c, x + 0.14, yb + 0.59, 0.56, icon)
        D.tx(c, x + 0.86, yb + 0.45, w - 1.0, 0.84, t, 17, G['ink'], b=True, an='m')
        x += w + 0.28

    c = D.slide('dark', 7, 'Приём 2 · медленное дыхание', 'Есть минута – дышим медленно: вдох на счёт до пяти, выдох на счёт до пяти', icon='lungs',
                tw=6.3, max_lines=4, sizes=[28, 26, 24], badge=('3', 'минуты'), notes=D.man(7, 5, 20, 21))
    D.rows(c, [('pencil', 'До и после запишите число напряжения от 0 до 10'), ('lungs', 'Вдох обычной глубины: дышим не глубже, а медленнее'),
               ('alert-triangle', 'Закружилась голова – вернитесь к обычному дыханию')], w=6.2, sz=16.5, gap=0.16, d=0.54)
    breath(D, c, False, '5 – 5')
    # one cycle on the slides: the circle grows and shrinks for five seconds each; the next cycles the trainer counts aloud
    c = D.slide('dark', 7, 'Приём 2 · медленное дыхание', 'Вдох носом – на счёт до пяти', icon='lungs', tw=6.0, morph=5000,
                notes=D.man(7, 5, 21, 21, lead='Круг растёт пять секунд – это вдох. Щёлкните дальше – круг сожмётся: выдох.'),
                mark='круг растёт 5 секунд')
    count5(D, c, c.x, c.y + 0.2)
    breath(D, c, True, 'Вдох')
    c = D.slide('dark', 7, 'Приём 2 · медленное дыхание', 'Выдох – на счёт до пяти', icon='lungs', tw=6.0, morph=5000,
                notes=D.man(7, 5, 21, 21, lead='Круг сжимается пять секунд – это выдох. Второй цикл и дальше – под счёт тренера, уже без слайдов.'),
                mark='круг сжимается 5 секунд')
    count5(D, c, c.x, c.y + 0.2)
    breath(D, c, False, 'Выдох')

    D.slide('dark', 7, 'Приём 2 · вывод', 'Число не изменилось – это тоже результат: приём помогает многим, но не всем. Поэтому приёмов четыре',
            icon='chart-line', big=True, rings=True, sizes=[40, 36, 32, 30], notes=D.man(7, 5, 21, 23))

    c = D.slide('light', 7, 'Приём 3 · мышцы вполсилы', 'Напрягаем вполсилы на 5 секунд, отпускаем на 20–30 – и следим за разницей', icon='hand-rock',
                notes=D.man(7, 6, 25, 27))
    yb = D.route(c, [('hand-rock', 'Кисти и предплечья', ''), ('user', 'Плечи', ''), ('mood-nervous', 'Лицо', 'зажмуриться, зубы не стискивать'),
                     ('circle-dot', 'Живот', ''), ('walk', 'Стопы и голени', '')], y=c.y + 0.1, d=0.9, sz=13.5, head_sz=16, numbered=True, pre='mu')
    caution(D, c, c.x, max(yb + 0.3, c.y + 2.35), c.w, 'Не до боли. При травмах, судорогах и хронической боли – только отпускаем, не напрягая. '
            'Проблемы со спиной – спину и живот не напрягаем. Гипертония, болезни сердца, беременность – едва заметно или просто наблюдаем.')

    c = D.slide('light', 7, 'Приём 3 · на рабочем месте', 'На рабочем месте тот же приём делают так, что клиент не заметит', icon='building-bank',
                notes=D.man(7, 6, 28, 30))
    yb = D.cards(c, [dict(icon='hand-rock', h='Кулаки под столом', t='Сжать на 5 секунд – отпустить на 20'),
                     dict(icon='user', h='Плечи к ушам', t='Поднять на 5 секунд – отпустить'),
                     dict(icon='phone-call', h='На звонке', t='Ничего не напрягаем: просто отпустите челюсть, плечи и кисти')], y=c.y + 0.1)
    D.quote(c, c.x, yb + 0.22, c.w, 1.0, 'Что из этого вы сделаете так, что клиент не заметит?', sz=20)

    c = D.slide('light', 7, 'Приём 4 · пауза СТОП', 'Между эмоцией и ответом помещается пауза – и в ней четыре шага', icon='hand-stop',
                notes=D.man(7, 7, 32, 33))
    yb = D.route(c, [('hand-stop', 'Остановись', ''), ('wind', 'Выдохни', ''), ('eye', 'Заметь', 'одним словом: что во мне'),
                     ('message-2', 'Ответь', 'по делу')], y=c.y + 0.15, d=1.0, sz=15, head_sz=20, numbered=True, pre='st')
    D.quote(c, c.x, max(yb + 0.35, c.y + 2.45), c.w, 1.0, 'Пауза нужна не чтобы промолчать, а чтобы ответить по делу', sz=20)

    c = D.slide('light', 7, 'Приём 4 · пауза СТОП в парах', 'В парах: партнёр читает карточку – вы делаете паузу СТОП и отвечаете', icon='users',
                wm='users', badge=('9', 'минут'), notes=D.man(7, 7, 34, 39))
    yb = D.rows(c, [('message-2', 'Первый читает карточку вслух – так, как это прозвучало бы в жизни'),
                    ('player-pause', 'Второй делает паузу СТОП про себя – 30 секунд – и отвечает вслух'),
                    ('arrows-exchange', 'Потом меняетесь: каждый отвечает на три карточки')], w=8.6, y=c.y + 0.08, gap=0.18, sz=18.5)
    D.quote(c, c.x, yb + 0.24, c.w, 0.96, 'У окна и на звонке СТОП – это один выдох и секунда тишины, а не уход от клиента', sz=18, icon='hand-stop')

    c = D.slide('light', 7, 'Мой ответ после паузы', 'Вернитесь к своему первому ответу клиенту: сделайте паузу СТОП – и запишите новый', icon='refresh',
                badge=('3', 'минуты'), notes=D.man(7, 8, 41, 46))
    D.formula(c, c.x, c.y + 0.2, c.w, 'То, что записали в начале блока', 'То, что ответите после паузы СТОП', a_head='Первый ответ',
              b_head='Новый ответ', h=1.75, sz=20)
    D.rows(c, [('scale', 'Сравните два ответа: чем они отличаются?')], y=c.y + 2.35, sz=19)

    c = D.slide('light', 7, 'Мои планы', 'Приём сработает в нужную секунду, если привязать его к сигналу', icon='anchor', badge=('2', 'минуты'),
                notes=D.man(7, 8, 47, 47))
    D.formula(c, c.x, c.y + 0.1, c.w, '[мой сигнал]\nто, что отметили на силуэте', '[мой приём]\nодин из четырёх', h=1.75, sz=19)
    D.quote(c, c.x, c.y + 2.2, c.w, 1.05, 'Например: «Если сжались плечи, то делаю три длинных выдоха»', sz=19)

    c = D.slide('dark', 7, 'Тормоз · вывод блока', 'Первый ответ в стрессе приходит сам – это газ. Тормоз нажимаю я', icon='player-pause', big=True,
                rings=True, sub='«Выпустить пар» не тормозит, а разгоняет.', notes=D.man(7, None, 0, -1, concl=True))
    x = 0.98
    for t in ('три длинных выдоха', 'медленное дыхание', 'мышцы вполсилы', 'пауза СТОП'):
        x += D.pill(c, x, c.y + 0.1, t, name='p_' + t[:4], sz=11.5) + 0.2

    c = D.slide('dark', 7, 'Обед', 'Обед – ровно час.\nВстречаемся в 14:00', icon='tools-kitchen-2', big=True, tw=6.4, wm=False,
                sub='У тормоза есть предел: на пустом баке не поможет и он.', notes='ОБЕД 13:00–14:00 (по мануалу).\n\n' + D.man(7, None, 0, -1, concl=True))
    D.pic(c, 'lunch', 7.75, 1.75, 4.75, 3.9)

    # ============================================================ block 8: the tank
    car_part(D, 8, 'tank', 'Бак: запас сил заправляют и перед трудным днём, и после него',
             'Заправка одна и та же: паузы днём, точка в конце дня, сон и движение.', 'fuel', (1.12, 0.815, 0.47) + FOCUS, 'gas-station',
             D.man(8, 1, 1, 1), pill='Бак · запас сил')

    c = D.slide('light', 8, 'Мой бак после обеда', 'Замер: насколько вы сейчас бодры – от 0 до 10?', icon='gas-station', wm='gas-station', notes=D.man(8, 1, 2, 2))
    D.scale(c, c.x + 0.1, c.y + 0.45, 10.2, '0 – сил нет совсем', '10 – полны сил', warm=False)
    D.rows(c, [('tools-kitchen-2', 'И одной строкой: что вы делали в обед, кроме еды')], y=c.y + 2.45, sz=19)

    c = D.slide('light', 8, 'Заправки и утечки', 'Последняя рабочая неделя: что давало вам силы – и что их забирало?', icon='scale', badge=('4', 'минуты'),
                notes=D.man(8, 1, 3, 7))
    cw = (c.w - 0.36) / 2
    for i, (icon, hd, t, col) in enumerate((('gas-station', 'Заправки', 'Всё, что давало силы, – на работе и после неё', G['brand']),
                                            ('trending-down', 'Утечки', 'Всё, что силы забирало', G['amber']))):
        x = c.x + i * (cw + 0.36)
        D.panel(c, x, c.y + 0.05, cw, 1.75)
        top = dl.rrect(c.s, x + 0.3, c.y + 0.05, cw - 0.6, 0.075, col, radius=0.5)
        dl.shadow(top, None)
        dl.oval(c.s, x + 0.3, c.y + 0.42, 0.8, col)
        c.s.shapes.add_picture(D.icon(icon, 'w'), E(x + 0.48), E(c.y + 0.6), E(0.44), E(0.44))
        D.rich(c, x + 1.3, c.y + 0.3, cw - 1.55, 1.1, [dict(t=hd, sz=21, b=True, color=G['ink']), dict(t=t, sz=15.5, color=G['text'], bef=3, lnsp=1.08)],
               an='m')
    D.rows(c, [('pencil', 'Пишите конкретно: не «отдых», а «в среду прошёлся пешком после работы»'),
               ('calculator', 'Потом посчитайте строки и обведите заправки, которые были в рабочее время')], y=c.y + 2.1, sz=16.5, gap=0.14, d=0.52)

    D.slide('dark', 8, 'Заправки и утечки · вывод', 'Мы тратим бак не глядя – и вспоминаем о нём, когда лампочка уже горит', icon='gas-station', big=True,
            rings=True, sub='А бак заправляют и перед дальней дорогой, и после неё – и заправка одна и та же.', notes=D.man(8, 2))

    c = D.slide('light', 8, 'Четыре заправки', 'Бак наполняют четыре заправки – действие каждой проверено исследованиями', icon='gas-station',
                notes=D.man(8, 3))
    yb = D.cards(c, [dict(icon='coffee', h='Паузы днём', t='Короткая пауза, до 10 минут, прибавляет бодрости и снижает усталость'),
                     dict(icon='flag', h='Точка в конце дня', t='Закрытый рабочий день легче оставить на работе'),
                     dict(icon='moon', h='Сон', t='Не меньше 7 часов, один режим, приглушить свет за час-два до сна'),
                     dict(icon='walk', h='Движение', t='Любая регулярная нагрузка, которая вам по силам')], y=c.y + 0.05, h=3.25, hsz=18.5, tsz=14.5,
                 num=True)
    D.tx(c, c.x, yb + 0.2, c.w, 0.36, 'Питание, вода, дневной сон и выходные – страница «Проверено и не проверено» в тетради.', 13.5, G['grey'])

    c = D.slide('dark', 8, 'Заправка 1 · минута движения', 'Минута движения: встаньте, потянитесь, пройдитесь, посмотрите в окно', icon='stretching',
                tw=6.6, max_lines=4, sizes=[30, 28, 26], notes=D.man(8, 4))
    D.rows(c, [('pencil', 'До и после запишите число бодрости от 0 до 10'), ('user', 'Кому трудно стоять – делайте сидя')], w=6.4, sz=17, gap=0.16, d=0.54)
    D.timer(c, 'timer_60', 10.35, 3.75, 3.0)

    c = D.slide('light', 8, 'Заправка 1 · меню пауз', 'Чтобы пауза не осталась намерением, привяжите её к событию дня', icon='coffee',
                badge=('3', 'минуты'), notes=D.man(8, 5))
    D.rows(c, [('sofa', 'Пауза «на месте»', 'клиент её не заметит'), ('walk', 'Пауза «можно встать»', ''),
               ('calendar-event', 'Три события дня – к каждому пауза из меню', '«После трудного звонка – …»'),
               ('clock', 'Одну из трёх сделайте в ближайший перерыв', '')], w=5.9, y=c.y + 0.1, sz=17.5, gap=0.2, d=0.56)
    D.pic(c, 'window', 8.25, c.y + 0.05, 4.3, 3.55)

    c = D.slide('light', 8, 'Заправка 2 · точка в конце дня', 'Выпишите незаконченное, что держите в голове, – и к главному допишите план',
                icon='list-check', badge=('3', 'минуты'), notes=D.man(8, 6, 27, 29))
    D.rows(c, [('list-check', 'Коротко, без имён клиентов и сумм: пяти строк хватит'), ('target', 'Главных дел – не больше трёх'),
               ('map-pin', 'К каждому из них: где, когда и как продолжу')], w=5.9, y=c.y + 0.2, gap=0.3, sz=18.5)
    D.pic(c, 'evening', 8.25, c.y + 0.05, 4.3, 3.55)

    c = D.slide('light', 8, 'Заправка 2 · точка в конце дня', 'Дело с планом отпустить легче: точка в конце дня – это пять шагов', icon='flag',
                notes=D.man(8, 6, 30, 31))
    yb = D.route(c, [('list-check', 'Выписать незаконченное'), ('map-pin', 'К главным делам: где, когда и как продолжу'),
                     ('sofa', 'Убрать стол и закрыть программы'), ('message-2', 'Сказать себе фразу-точку'),
                     ('walk', 'Сделать действие-переход')], y=c.y + 0.1, d=0.9, sz=14.5, numbered=True, pre='pt')
    D.quote(c, c.x, max(yb + 0.3, c.y + 2.3), c.w, 1.2, 'Запишите свою фразу-точку и действие-переход – и расскажите партнёру: «Моя точка: … → … → …»',
            who='На запись – минута, на разговор – 3 минуты', sz=17)

    c = D.slide('light', 8, 'Заправка 3 · план сна', 'Что крадёт ваш сон? Поставьте против этого одно действие вечером – в одно и то же время',
                icon='moon', badge=('2', 'минуты'), notes=D.man(8, 7, 33, 36))
    D.formula(c, c.x, c.y + 0.1, 6.3, 'на часах 22:30', 'ставлю телефон на зарядку в коридоре', h=2.05, sz=17)
    D.tx(c, c.x, c.y + 2.35, 6.3, 0.34, 'Это пример – замените его своим.', 14, G['grey'])
    D.rows(c, [('walk', 'Движение впишите в личный план в конце дня: какое и в какие дни')], y=c.y + 2.85, w=6.3, sz=15.5, d=0.5)
    D.pic(c, 'bedroom', 8.6, c.y + 0.05, 3.95, 3.3, focus=(0.4, 0.5))

    D.slide('dark', 8, 'Бак · вывод блока', 'Заправляться нужно по расписанию, а не когда загорелась лампочка', icon='gas-station', big=True, rings=True,
            sub='Заправка одна и та же до трудного дня и после него: паузы днём, точка в конце дня, сон и движение.',
            notes=D.man(8, None, 0, -1, concl=True))

    # ============================================================ block 9: the steering wheel
    car_part(D, 9, 'wheel', 'Руль: если дорога каждый день ведёт в одну и ту же яму, пора работать с причиной',
             'Тормоз и бак помогают справиться с состоянием. Но причина остаётся.', 'pothole', (1.25, 0.575, 0.565) + FOCUS, 'steering-wheel',
             D.man(9, 1, 1, 1), pill='Руль · работа с причиной', d=3.0)

    c = D.slide('light', 9, 'Зайдите ко мне', 'Пятница, 16:40. В рабочем чате – сообщение от руководителя', icon='message-2', notes=D.man(9, 1, 2, 5))
    chat(D, c, c.x, c.y + 0.1, 5.7, 'Руководитель', 'пятница, 16:40', '«Зайдите ко мне в понедельник в 9:00»')
    D.rows(c, [('pencil', 'Запишите первую мысль – дословно'), ('chart-line', 'И число напряжения от 0 до 10')], x=c.x + 6.2, w=c.w - 6.2,
           y=c.y + 0.75, gap=0.4, sz=19)

    D.slide('dark', 9, 'Зайдите ко мне · вывод', 'Сообщение у всех одно, а стресс у каждого свой: многое решает не событие, а то, как мы его оцениваем',
            icon='eye', big=True, rings=True, sizes=[40, 36, 32, 30], sub='Мысль звучит как факт, а говорит о будущем. Это прогноз.', notes=D.man(9, 2))

    c = D.slide('light', 9, 'Две причины – два инструмента', 'У стресса две причины – и у каждой свой инструмент', icon='steering-wheel',
                notes=D.man(9, 3, 11, 12) + '\n\n' + D.man(9, 3, 16, 16))
    cw = (c.w - 0.36) / 2
    for i, (icon, hd, t, tool) in enumerate((
            ('eye', 'Мой прогноз', 'Событие ещё не случилось, а я уже живу в худшем варианте', 'Четыре вопроса'),
            ('clipboard-list', 'Настоящая нагрузка', 'Задач больше, чем времени; сроки сдвинули; внедрили новую систему', 'Три зоны и просьба'))):
        x = c.x + i * (cw + 0.36)
        D.panel(c, x, c.y + 0.1, cw, 3.3)
        D.chip(c, x + 0.3, c.y + 0.4, 0.8, icon)
        D.tx(c, x + 1.3, c.y + 0.4, cw - 1.55, 0.8, hd, 22, G['ink'], b=True, an='m')
        D.tx(c, x + 0.34, c.y + 1.45, cw - 0.64, 1.0, t, 17, G['text'], lnsp=1.12)
        c.s.shapes.add_picture(D.icon('arrow-right', 'g'), E(x + 0.34), E(c.y + 2.72), E(0.36), E(0.36))
        D.pill(c, x + 0.84, c.y + 2.73, tool, name='tool%d' % i, fill=G['brand'], color=G['white'], sz=12)

    c = D.slide('light', 9, 'Инструмент 1 · четыре вопроса', 'Тревожный прогноз проверяют четыре вопроса – и последний превращает страх в план',
                icon='message-question', notes=D.man(9, 3, 12, 15))
    yb = numrows(D, c, ['Худшее, что может случиться, – насколько это вероятно, от 0 до 100?', 'Лучшее, что может случиться?',
                        'Что вероятнее всего?', 'Если всё-таки худшее – что я сделаю и кто мне поможет?'], y=c.y + 0.05, sz=20, gap=0.2, hot=3)
    D.tx(c, c.x, yb + 0.22, c.w, 0.36, 'Страх при этом настоящий – проверяем не его, а прогноз.', 14.5, G['grey'])

    c = D.slide('light', 9, 'Инструмент 2 · три зоны', 'Настоящую нагрузку не проверяют, а раскладывают: силы – туда, где возможен шаг', icon='target',
                notes=D.man(9, 3, 16, 16))
    zones(D, c, c.x + 1.95, c.y + 1.95, 3.7)
    D.rows(c, [('circle-check', 'Контролирую', 'зависит от меня'), ('speakerphone', 'Влияю', 'зависит не только от меня, но я могу попросить или предложить'),
               ('leaf', 'Принимаю', 'от меня не зависит')], x=c.x + 4.5, w=c.w - 4.5, y=c.y + 0.35, sz=19, gap=0.32)

    c = D.slide('light', 9, 'Четыре вопроса к своей мысли', 'Четыре вопроса к своей мысли: сначала письменно сами, потом в парах – и партнёр '
                'только спрашивает', icon='pencil', notes=D.man(9, 4, 18, 24))
    cw = (c.w - 0.36) / 2
    for i, (hd, items) in enumerate((
            ('Сами · 6 минут', [('pencil', 'Запишите тревожную мысль дословно – и письменно ответьте на четыре вопроса'),
                                ('scale', 'Рабочая ситуация средней трудности, не самая тяжёлая'),
                                ('note', 'Своей мысли нет – возьмите карточку вашей роли')]),
            ('В парах · по 4 минуты каждому', [('message-question', 'Партнёр читает четыре вопроса с карточки'),
                                               ('message-2', 'Вы отвечаете вслух – столько, сколько хотите рассказать'),
                                               ('ban', 'Партнёру нельзя: советовать, оценивать, говорить «да ерунда»')]))):
        x = c.x + i * (cw + 0.36)
        D.panel(c, x, c.y + 0.05, cw, 3.4)
        D.pill(c, x + 0.3, c.y + 0.3, hd, name='who%d' % i, fill=G['brand'], color=G['white'], sz=12)
        D.rows(c, items, x=x + 0.3, y=c.y + 0.86, w=cw - 0.6, sz=16, gap=0.16, d=0.52)

    c = D.slide('light', 9, 'Три зоны · стикеры', 'Что на работе забирает больше всего сил? Разложите это по трём зонам', icon='sticker',
                notes=D.man(9, 5, 26, 30), mark='пример с полями')
    yb = D.rows(c, [('sticker', '5–6 стикеров: один стикер – один стрессор, два-три слова', '2 минуты'),
                    ('target', 'Разложите стикеры по трём зонам в тетради', '3 минуты'),
                    ('arrows-exchange', 'В стрессоре есть и ваше, и не ваше – разделите его на два стикера', '')], w=6.3, y=c.y + 0.05, sz=17, gap=0.2,
                d=0.54)
    field(D, c, c.x, yb + 0.25, 6.3, 'Пример, замените своим: «Новая система с [месяц]: контролирую – пройти обучение до [дата]; влияю – попросить '
          'наставника; принимаю – сроки внедрения»', 12.5)
    zones(D, c, 10.55, c.y + 1.7, 3.3)
    D.tx(c, 8.9, c.y + 3.5, 3.3, 0.34, 'На общий лист ничего не выносим', 13.5, G['grey'], al='c')

    c = D.slide('light', 9, 'Три зоны · просьба руководителю', 'К руководителю идут не с жалобой, а с просьбой: факты – варианты – вопрос',
                icon='speakerphone', badge=('4', 'минуты'), notes=D.man(9, 5, 31, 33))
    yb = D.cards(c, [dict(icon='clipboard-list', h='Факты', t='«К пятнице у меня задачи А, Б и В. Все три без потери качества не успеваю»'),
                     dict(icon='arrows-exchange', h='Варианты', t='«Сдвинуть В или подключить коллегу»'),
                     dict(icon='message-question', h='Вопрос', t='«Что для вас важнее?»')], y=c.y + 0.05, h=2.7, hsz=19, tsz=15, num=True)
    D.rows(c, [('calendar-event', 'Возьмите стикер из зоны «влияю», напишите свою просьбу – и поставьте дату, когда с ней пойдёте')], y=yb + 0.2,
           sz=15.5, d=0.5)

    c = car_part(D, 9, 'panel', 'Бывает, что тормоз, бак и руль не помогают. Тогда горит лампочка «Нужен сервис»', None, 'cluster',
                 (1.62, 0.51, 0.365) + FOCUS, 'bulb', D.man(9, 6, 35, 36), pill='Лампочка «Нужен сервис»', d=2.4, minimap=False, ty=1.85,
                 sizes=[28, 26, 24], mark='согласовать с врачом или психологом [кто]')
    yb = D.rows(c, [('battery-1', 'Усталость не проходит после отдыха'), ('moon', 'Сон или аппетит резко изменились'),
                    ('pill', 'Чтобы справиться, нужен алкоголь или таблетки'), ('mood-sad', 'Появились мысли о безнадёжности')],
                w=6.3, sz=17, gap=0.12, d=0.5)
    D.tx(c, c.x, yb + 0.2, 6.3, 0.62, 'Эти четыре признака – не слабость и не диагноз, а сигнал: пора к врачу или психологу', 15, G['lime'], b=True,
         lnsp=1.06)

    c = D.slide('light', 9, 'Мои планы', 'Мысль вернётся. Решите заранее, какой вопрос зададите себе первым', icon='anchor', wm='anchor', notes=D.man(9, 6, 37, 38))
    D.formula(c, c.x, c.y + 0.25, c.w, 'поймал(а) тревожную мысль', 'задаю себе вопрос № …', h=1.75, sz=21)
    D.rows(c, [('notebook', 'Запишите эту строку в «Мои планы» – и впишите свой номер')], y=c.y + 2.4, sz=18)

    D.slide('dark', 9, 'Руль · вывод блока', 'Тормоз и бак – про моё состояние, руль – про причину', icon='steering-wheel', big=True, rings=True,
            sub='Прогноз проверяю четырьмя вопросами. Нагрузку раскладываю на три зоны. А если лампочка горит неделями – иду к специалисту.',
            notes=D.man(9, None, 0, -1, concl=True))

    c = D.slide('dark', 9, 'Перерыв', 'Перерыв 15 минут.\nВозвращаемся в 15:50', icon='coffee', big=True, tw=6.4, wm=False,
                sub='После перерыва – о тех, кто едет рядом.', notes='ПЕРЕРЫВ 15:35–15:50 (по мануалу).')
    D.pic(c, 'tea', 7.75, 1.75, 4.75, 3.9)
