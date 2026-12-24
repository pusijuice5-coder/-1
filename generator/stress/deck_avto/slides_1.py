# -*- coding: utf-8 -*-
"""Slides of the morning: blocks 1-6 of the manual (start, acquaintance, why, self-test, how stress works, gas and brake)."""
from pptx.enum.shapes import MSO_SHAPE

from lib import E, G, SW, SH, dl, gfill, line, lh

FOCUS = (9.55, 3.85)          # where the camera looks on the car slides: the right part of the frame, free of text


def field(D, c, x, y, w, text, sz=12.5):
    """An amber tag: something the trainer has to fill in before the training."""
    h = D.th(text, w - 0.6, sz, False, 1.08) + 0.2
    sh = dl.card(c.s, x, y, w, h, G['sand'], r_in=0.12)
    line(sh, G['amber'], 1.0, 'dash')
    dl.shadow(sh, None)
    c.s.shapes.add_picture(D.icon('pencil', 'g'), E(x + 0.14), E(y + (h - 0.26) / 2), E(0.26), E(0.26))
    D.tx(c, x + 0.5, y + 0.02, w - 0.6, h - 0.04, text, sz, '7A4B00', an='m', lnsp=1.08)
    return y + h


def expectations(D, c, bx, by, bw=4.2, bh=3.45, done=False):
    """The flipchart «Ожидания»: stickers on the left in the morning, on the right when they came true."""
    D.panel(c, bx, by, bw, bh)
    D.tx(c, bx, by + 0.14, bw, 0.4, 'Ожидания', 16, G['ink'], b=True, al='c')
    mid = dl.rrect(c.s, bx + bw / 2 - 0.01, by + 0.68, 0.02, bh - 0.9, G['line'], radius=0.5)
    dl.shadow(mid, None)
    D.tx(c, bx + 0.1, by + 0.62, bw / 2 - 0.2, 0.3, 'утром', 12.5, G['grey'], al='c')
    D.tx(c, bx + bw / 2 + 0.1, by + 0.62, bw / 2 - 0.2, 0.3, 'сбылось', 12.5, G['grey'], al='c')
    left = ((0.34, 1.08, 'FFE27A', -4), (1.12, 1.5, 'B7F3A1', 5), (0.44, 2.18, 'FFD1A6', 3))
    right = ((0.42, 1.2), (1.2, 2.0))
    solid = [(bw / 2 + right[0][0], right[0][1], 'FFE27A', 4), (bw / 2 + right[1][0], right[1][1], 'B7F3A1', -5), left[2]] if done else left
    ghost = [(left[0][0], left[0][1]), (left[1][0], left[1][1])] if done else [(bw / 2 + px, py) for px, py in right]
    for px, py in ghost:
        st = c.s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(bx + px), E(by + py), E(0.82), E(0.82))
        st.fill.background()
        line(st, G['line'], 1.0, 'dash')
        dl.shadow(st, None)
    for px, py, col, rot in solid:
        st = c.s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(bx + px), E(by + py), E(0.82), E(0.82))
        dl.set_fill(st, col)
        dl.no_line(st)
        dl.shadow(st, G['deep'], 18, blur=0.08, dist=0.04)
        st.rotation = rot


def focus_ring(c, d=3.3, at=None):
    """The dashed circle that marks a part of the car; Morph carries it from part to part."""
    at = at or c.focus or FOCUS
    for k, (dd, dash, a, wd) in enumerate(((1.0, 'dash', 95, 1.5), (1.16, None, 40, 0.75))):
        r = c.s.shapes.add_shape(MSO_SHAPE.OVAL, E(at[0] - d * dd / 2), E(at[1] - d * dd / 2), E(d * dd), E(d * dd))
        r.fill.background()
        line(r, G['lime'], wd, dash, alpha=a)
        dl.shadow(r, None)
        r.name = '!!focus%d' % k


def car_part(D, block, key, title, sub, photo, zoom, icon, notes, pill='Карта дня: автомобиль', minimap=True, d=3.3):
    c = D.slide('photo', block, pill, title, icon=icon, photo=photo, zoom=zoom, veil='veil', tw=6.5, sizes=[34, 32, 30, 28, 26], max_lines=5,
                sub=sub, notes=notes, ty=2.05)
    focus_ring(c, d)
    if minimap:
        D.minimap(c, key, y=6.1)
    return c


def wave(c, x, y, w, h, peak, width, fill, alpha, name):
    """A bell curve as a filled shape: peak - where the top is (share of w), width - how wide the bell is."""
    import math
    pts = []
    n = 48
    for i in range(n + 1):
        t = i / float(n)
        v = math.exp(-((t - peak) ** 2) / (2 * width * width))
        pts.append((E(x + t * w), E(y + h - v * h)))
    fb = c.s.shapes.build_freeform(E(x), E(y + h), scale=1.0)
    fb.add_line_segments(pts + [(E(x + w), E(y + h))], close=True)
    sh = fb.convert_to_shape()
    dl.set_fill(sh, fill, alpha)
    line(sh, fill, 1.5)
    dl.shadow(sh, None)
    sh.name = name
    return sh


def build(D):
    # ============================================================ block 1: start
    D.slide('photo', 1, 'Учебный центр', 'Сроки и клиентов не убрать.\nУправлять своим состоянием –\nможно научиться', icon='heartbeat',
            photo='cover', big=True, tw=7.4, sizes=[40, 38, 36, 34], max_lines=5, sub='Тренинг «Стресс-менеджмент»', notes=D.man(1, 1))

    c = D.slide('light', 1, 'Старт', 'Сегодня не слушаем про стресс, а пробуем приёмы на себе', icon='target', wm='target',
                sub='Цель – научиться применять приёмы и техники, которые повышают стрессоустойчивость', notes=D.man(1, 2))
    D.route(c, [('brain', 'Как стресс работает в теле'), ('chart-line', 'Свой уровень стресса'), ('wind', 'Приёмы в момент стресса'),
                ('battery-1', 'Привычки для запаса сил'), ('report-search', 'Что делать с причиной'), ('heart-handshake', 'Как поддержать коллегу'),
                ('calendar-event', 'Личный план на месяц')], y=c.y + 0.35, sz=14.5)

    D.slide('dark', 1, 'Старт', 'Рабочая тетрадь остаётся у вас: всё, что в ней пишете, – только для вас', icon='notebook', big=True, rings=True,
            sub='В ней задания, схемы и место для записей. Тренер её не собирает и не проверяет.', notes=D.man(1, 3))

    c = D.slide('light', 1, 'Старт', 'Работаем с 10:00 до 17:00: обед в 13:00, два перерыва по 15 минут', icon='clock', wm='clock', notes=D.man(1, 4))
    x0, w, y = c.x + 0.1, 10.2, c.y + 1.55
    per = w / 420.0
    spans = [(0, 90, 'w'), (90, 105, 'b'), (105, 180, 'w'), (180, 240, 'l'), (240, 335, 'w'), (335, 350, 'b'), (350, 420, 'w')]
    for a, z, k in spans:
        sh = dl.rrect(c.s, x0 + a * per + 0.03, y, (z - a) * per - 0.06, 0.5, {'w': G['brand'], 'b': G['lime'], 'l': G['amber']}[k], radius=0.5)
        if k == 'w':
            gfill(sh, [(0, G['brand'], None), (100, G['dark'], None)], 90)
        dl.shadow(sh, None)
    for m, t, up in ((0, '10:00', True), (90, '11:30', False), (180, '13:00', True), (240, '14:00', False), (335, '15:35', False), (420, '17:00', True)):
        tick = dl.rrect(c.s, x0 + m * per - 0.012, y - 0.2 if up else y + 0.5, 0.024, 0.2, G['grey'], radius=0.5)
        dl.shadow(tick, None)
        D.tx(c, x0 + m * per - 0.6, y - 0.62 if up else y + 0.74, 1.2, 0.4, t, 20, G['ink'], b=True, al='c')
    for m, icon, cap, up in ((97.5, 'coffee', 'перерыв 15 минут', True), (210, 'tools-kitchen-2', 'обед – ровно час', True),
                             (342.5, 'coffee', 'перерыв 15 минут', True)):
        cx = x0 + m * per
        D.chip(c, cx - 0.3, y - 1.42, 0.6, icon)
        D.tx(c, cx - 1.0, y - 0.78, 2.0, 0.5, cap, 13.5, G['text'], al='c')
    D.tx(c, x0, y + 1.5, w, 0.4, 'Начало', 14, G['grey'])
    D.tx(c, x0, y + 1.5, w, 0.4, 'Финиш', 14, G['grey'], al='r')

    c = D.slide('light', 1, 'Старт', 'Договоримся о правилах – и день пройдёт с пользой', icon='list-check', notes=D.man(1, 5))
    rules = [('focus-2', 'Здесь и сейчас', 'посторонние вопросы оставляем за дверью'), ('bell-off', 'Без отвлечений', 'звук на телефоне выключен'),
             ('bolt', 'Активность', 'пробуем упражнения сами'), ('ear', 'Уважение', 'слушаем, не перебиваем и не оцениваем'),
             ('lock', 'Конфиденциальность', 'личное остаётся на тренинге'), ('player-track-next', 'Могу пропустить', 'любое упражнение, без объяснений'),
             ('scale', 'Берём рабочее и среднее', 'средней трудности, не самые тяжёлые')]
    gap, cw, ch = 0.16, (c.w - 0.48) / 4.0, 1.92
    for i, (icon, hd, t) in enumerate(rules + [(None, None, None)]):
        x, y = c.x + (i % 4) * (cw + gap), c.y + 0.05 + (i // 4) * (ch + gap)
        if i == 7:
            sh = dl.card(c.s, x, y, cw, ch, G['dark'], r_in=0.2)
            gfill(sh, [(0, G['brand'], None), (100, G['dark'], None)], 90)
            dl.shadow(sh, G['dark'], 22, blur=0.22, dist=0.06)
            c.s.shapes.add_picture(D.icon('message-question', 'l'), E(x + 0.22), E(y + 0.2), E(0.44), E(0.44))
            D.tx(c, x + 0.22, y + 0.76, cw - 0.4, ch - 0.9, 'Все согласны? Что добавить?', 17, G['white'], b=True, lnsp=1.08)
            continue
        D.panel(c, x, y, cw, ch)
        D.chip(c, x + 0.2, y + 0.18, 0.52, icon)
        D.rich(c, x + 0.18, y + 0.8, cw - 0.3, ch - 0.86, [dict(t=hd, sz=14, b=True, color=G['ink'], lnsp=1.02),
                                                         dict(t=t, sz=12.5, color=G['text'], lnsp=1.06, bef=3)])

    # ============================================================ block 2: acquaintance
    c = D.slide('light', 2, 'Портрет моего стресса', 'Нарисуйте свой рабочий стресс – таким, каким вы его чувствуете', icon='palette', badge=('2', 'минуты'),
                notes=D.man(2, 1, 1, 3))
    D.rows(c, [('palette', 'Предмет, животное, погода, просто линии и пятна'), ('thumb-up', 'Умение рисовать не нужно: чем проще, тем лучше'),
               ('pencil', 'В углу листа напишите своё имя')], w=5.9, y=c.y + 0.25, gap=0.34)
    D.pic(c, 'pencils', 8.25, c.y + 0.05, 4.3, 3.55)

    c = D.slide('light', 2, 'Портрет моего стресса', 'Представьтесь – и одной фразой расскажите о рисунке', icon='users', wm='users', notes=D.man(2, 1, 4, 5))
    x = c.x
    for icon, t in (('user', 'Имя'), ('building', 'Должность'), ('clock', 'Сколько работаете в банке')):
        w = dl.text_w(t, 19, True) + 1.25
        D.panel(c, x, c.y + 0.1, w, 0.86, r=0.43)
        D.chip(c, x + 0.14, c.y + 0.24, 0.58, icon)
        D.tx(c, x + 0.86, c.y + 0.1, w - 1.0, 0.86, t, 19, G['ink'], b=True, an='m')
        x += w + 0.26
    D.quote(c, c.x, c.y + 1.4, 8.4, 1.5, '«Мой стресс похож на …, потому что …»', sz=27)
    D.rows(c, [('map-pin', 'После рассказа прикрепите рисунок на «Галерею стресса»')], y=c.y + 3.25, sz=19)

    D.slide('dark', 2, 'Галерея стресса', 'Стресс у всех выглядит по-разному. Но он есть у каждого в этой комнате', icon='photo', big=True, rings=True,
            sub='В конце дня мы вернёмся к галерее, и вы дорисуете, что изменилось.', notes=D.man(2, 1, 6, 7))

    c = D.slide('light', 2, 'Ожидания', 'Что я хочу уметь делать по-другому после этого тренинга?', icon='flag', badge=('1', 'минута'),
                notes=D.man(2, 2, concl=True))
    D.rows(c, [('sticker', 'Один стикер – одно ожидание, подпишите его'), ('notebook', 'То же коротко запишите в рабочей тетради'),
               ('map-pin', 'Стикер – на левую половину листа «Ожидания»')], w=5.9, y=c.y + 0.25, gap=0.34)
    expectations(D, c, 8.35, c.y + 0.1)

    # ============================================================ block 3: problematisation
    c = D.slide('dark', 3, 'Срочная сверка · раунд 1', 'Найдите и обведите все строки, где столбцы не совпадают', icon='report-search', tw=7.0,
                max_lines=4, notes=D.man(3, 1, 1, 4))
    D.rows(c, [('clipboard-list', 'Лист «Сверка № 1»: номера счетов и суммы'), ('user', 'Каждый работает сам, в своём темпе'),
               ('clock', 'Времени – 2 минуты')], w=6.6, gap=0.26, sz=19)
    D.timer(c, 'timer_120_silent', 10.35, 3.75, 3.0)

    c = D.slide('light', 3, 'Срочная сверка', 'Насколько вы были напряжены – от 0 до 10?', icon='chart-line', notes=D.man(3, 1, 5, 5))
    D.scale(c, c.x + 0.1, c.y + 0.55, 10.2, '0 – совсем спокойно', '10 – предельное напряжение')
    D.rows(c, [('pencil', 'Запишите число на листе')], y=c.y + 2.55, sz=19)

    c = D.slide('dark', 3, 'Срочная сверка · раунд 2', 'Задача та же, но условия рабочие: это срочно', icon='stopwatch', tw=7.0, max_lines=4,
                notes=D.man(3, 2, 7, 10))
    D.rows(c, [('clipboard-list', 'Лист «Сверка № 2»'), ('stopwatch', 'Времени – 2 минуты, таймер на экране')], w=6.6, gap=0.26, sz=19)
    D.timer(c, 'timer_120_sound', 10.35, 3.75, 3.0)

    c = D.slide('light', 3, 'Срочная сверка', 'Сверьте оба листа: сколько нашли, сколько пропустили, сколько обвели зря', icon='clipboard-check',
                notes=D.man(3, 2, 11, 12), mark='поле: ответы листов')
    cw = (c.w - 0.3) / 2
    for i, t in enumerate(('Сверка № 1', 'Сверка № 2')):
        x = c.x + i * (cw + 0.3)
        D.panel(c, x, c.y + 0.05, cw, 1.7)
        D.tx(c, x + 0.3, c.y + 0.2, cw - 0.6, 0.4, t, 20, G['ink'], b=True)
        field(D, c, x + 0.3, c.y + 0.78, cw - 0.6, 'Строки с расхождением: [номера строк своего листа]', 14)
    D.rows(c, [('check', 'Нашёл(а)'), ('eye-off', 'Пропустил(а)'), ('x', 'Обвёл(а) зря')], y=c.y + 2.1, w=3.2, sz=18, gap=0.14, d=0.5)
    D.quote(c, c.x + 4.1, c.y + 2.15, c.w - 4.1, 1.45, 'И снова число от 0 до 10: насколько вы были напряжены сейчас?', sz=19)

    c = D.slide('light', 3, 'Срочная сверка · разбор', 'Задача была одна и та же. Что изменилось?', icon='message-question', notes=D.man(3, 3, 14, 16))
    D.cards(c, [dict(icon='heartbeat', h='В теле', t='Что вы заметили во втором раунде?'),
                dict(icon='eye', h='Во внимании и в мыслях', t='Что с ними происходило?'),
                dict(icon='chart-line', h='В результате', t='Пропусков и ошибок стало больше, столько же или меньше?')], y=c.y + 0.05, h=2.8)
    D.quote(c, c.x, c.y + 3.15, c.w, 1.0, 'Где в вашей работе бывает «раунд 2»?', sz=22)

    D.slide('dark', 3, 'Срочная сверка · вывод', 'Задача не поменялась – поменялись условия. А с ними тело, внимание и результат', icon='bolt', big=True,
            rings=True, sub='Кого-то давление собрало и ускорило, кого-то сбило. И то и другое – стресс: так организм отвечает на требование.',
            notes=D.man(3, 3, 17, 17))

    c = D.slide('light', 3, 'Чего мне стоит стресс', 'Вспомните последние две недели – и отметьте на флипчарте всё, что у вас было', icon='scale',
                badge=('2', 'минуты'), notes=D.man(3, 4, 19, 22))
    costs = [('moon', 'Плохо засыпал(а) или просыпался(ась) ночью из-за мыслей о работе'), ('mood-angry', 'Сорвался(ась) на коллегу, клиента или близких'),
             ('circle-x', 'Ошибся(ась) из-за спешки или усталости'), ('home', 'Не мог(ла) отключиться от работы дома'),
             ('medical-cross', 'К концу дня болела голова, шея или спина'), ('battery-1', 'Откладывал(а) важное, потому что не было сил')]
    cw, ch = (c.w - 0.5) / 3.0, 1.42
    for i, (icon, t) in enumerate(costs):
        x, y = c.x + (i % 3) * (cw + 0.25), c.y + 0.02 + (i // 3) * (ch + 0.18)
        D.panel(c, x, y, cw, ch)
        D.chip(c, x + 0.2, y + (ch - 0.6) / 2, 0.6, icon)
        D.tx(c, x + 0.98, y + 0.1, cw - 1.14, ch - 0.2, t, 15, G['ink'], an='m', lnsp=1.08)
    D.tx(c, c.x, c.y + 3.17, c.w, 0.36, 'Имён не пишем: тренер не смотрит, кто что отмечает.', 14, G['grey'])

    D.slide('dark', 3, 'Чего мне стоит стресс', 'Это не статистика из интернета – это наша группа за две недели', icon='users', big=True, rings=True,
            notes=D.man(3, 4, 22, 24))

    D.slide('dark', 3, 'Главное', 'Сроки, клиентов и планы из работы не убрать. А управлять своим состоянием – можно научиться', icon='heartbeat', big=True,
            rings=True, sub='Стресс есть у каждого, и мы платим за него сном, отношениями и ошибками. Сегодня учимся им управлять.',
            notes=D.man(3, None, 0, -1, concl=True))

    # ============================================================ block 4: self-test
    c = D.slide('light', 4, 'Самотест', 'Самотест: десять вопросов о последнем месяце – и это не диагноз', icon='clipboard-list', badge=('5', 'минут'),
                notes=D.man(4, 1) + '\n\n' + D.man(4, 2), mark='поле: бланк самотеста')
    D.rows(c, [('lock', 'Результат видите только вы, вслух его никто не называет'), ('check', 'На каждый вопрос – один ответ'),
               ('player-track-next', 'Отвечайте как есть и долго не раздумывайте')], w=5.9, y=c.y + 0.25, gap=0.34)
    D.pic(c, 'test', 8.25, c.y + 0.05, 4.3, 3.55)

    c = D.slide('light', 4, 'Самотест', 'Считаем по ключу вместе: я называю шаг – вы считаете', icon='calculator', wm='calculator', notes=D.man(4, 3),
                mark='поле: ключ подсчёта')
    kx, kw = c.x, 6.7
    sh = dl.card(c.s, kx, c.y + 0.05, kw, 3.3, G['white'], r_in=0.2, alpha=70)
    line(sh, G['brand'], 1.25, 'dash')
    dl.shadow(sh, None)
    D.tx(c, kx + 0.4, c.y + 0.3, kw - 0.8, 0.45, 'Ключ подсчёта', 20, G['ink'], b=True)
    D.tx(c, kx + 0.4, c.y + 0.85, kw - 0.8, 0.9, 'Шаги подсчёта – в тетради под бланком. На слайд их нужно вписать сюда.', 16, G['text'], lnsp=1.1)
    field(D, c, kx + 0.4, c.y + 1.95, kw - 0.8, 'Поле: бланк и ключ – после согласования прав на методику [юрист банка: кто]', 13.5)
    rx = kx + kw + 0.45
    rw = c.x + c.w - rx
    sh = dl.card(c.s, rx, c.y + 0.05, rw, 3.3, G['dark'], r_in=0.2)
    gfill(sh, [(0, G['brand'], None), (100, G['dark'], None)], 90)
    dl.shadow(sh, G['dark'], 22, blur=0.22, dist=0.06)
    D.tx(c, rx + 0.3, c.y + 0.3, rw - 0.6, 0.4, 'Сегодня', 20, G['white'], b=True, al='c')
    box = dl.card(c.s, rx + (rw - 1.7) / 2, c.y + 0.95, 1.7, 1.25, G['white'], r_in=0.16)
    line(box, G['lime'], 2.0)
    dl.shadow(box, None)
    D.tx(c, rx + 0.3, c.y + 2.42, rw - 0.6, 0.7, 'Итоговое число запишите в рамку', 15, 'E3F4DF', al='c', lnsp=1.08)

    c = D.slide('dark', 4, 'Самотест · вывод', 'Это число – точка отсчёта. Сравнивайте его с самим собой, а не с соседом', icon='map-pin', big=True,
                sub='Через месяц заполните тот же самотест – и увидите, что изменилось.', notes=D.man(4, 4, concl=True))
    y = c.y + 0.12
    for i, t in enumerate(('Сегодня', 'Через месяц')):
        x = 1.0 + i * 3.6
        o = dl.oval(c.s, x, y, 0.42, G['lime'] if i == 0 else None)
        if i:
            line(o, G['lime'], 1.5, 'dash')
        D.tx(c, x + 0.56, y - 0.02, 2.4, 0.46, t, 17, G['white'], b=True, an='m')
    ar = c.s.shapes.add_connector(1, E(3.3), E(y + 0.21), E(4.45), E(y + 0.21))
    line(ar, G['lime'], 1.25, 'dash', alpha=80)

    # ============================================================ block 5: what stress is
    c = D.slide('light', 5, 'Как работает стресс', 'Стресс – это не поломка, а мобилизация: тело готовится справиться с задачей', icon='bolt', notes=D.man(5, 1))
    lw = 5.6
    sh = dl.card(c.s, c.x, c.y + 0.05, lw, 3.3, G['dark'], r_in=0.2)
    gfill(sh, [(0, G['brand'], None), (100, G['dark'], None)], 90)
    dl.shadow(sh, G['dark'], 22, blur=0.22, dist=0.06)
    D.pill(c, c.x + 0.34, c.y + 0.36, 'Стресс', name='p_def')
    D.tx(c, c.x + 0.34, c.y + 0.92, lw - 0.68, 2.2, 'Реакция тела и психики на требование, которое мы оцениваем как трудное: на пределе наших сил или больше',
         20, G['white'], b=True, lnsp=1.12)
    rx = c.x + lw + 0.3
    rw = c.x + c.w - rx
    D.panel(c, rx, c.y + 0.05, rw, 3.3)
    D.pill(c, rx + 0.3, c.y + 0.36, 'Стрессор', name='p_str', fill=G['brand'], color=G['white'])
    D.tx(c, rx + 0.3, c.y + 0.86, rw - 0.6, 0.4, 'То, что запускает реакцию', 17, G['ink'], b=True)
    D.rows(c, [('mood-sad', 'Неприятный', 'жалоба клиента'), ('mood-smile', 'Приятный', 'повышение, свадьба')], x=rx + 0.3, y=c.y + 1.42, w=rw - 0.6,
           sz=17, gap=0.18, d=0.56)
    D.tx(c, c.x, c.y + 3.55, c.w, 0.34, 'Эти слова предложил учёный Ганс Селье. Реакцию «бей или беги» ещё раньше описал физиолог Уолтер Кеннон.', 13, G['grey'])

    c = D.slide('dark', 5, 'Показ · сцена № 1', 'Вы – сотрудник, перед вами клиент. Просто следите, что происходит в вашем теле', icon='movie', tw=4.9,
                max_lines=6, sizes=[28, 26, 24], notes=D.man(5, 2, 4, 5), bars=False)
    D.rows(c, [('movie', 'Сцена – 8 секунд, покажу её два раза'), ('hand-stop', 'Делать ничего не нужно')], w=4.9, sz=16.5, gap=0.2, d=0.54)
    vw = 6.35
    D.video(c, D.media('scena1.mp4'), D.media('scena1_poster.jpg'), SW - vw - 0.72, 1.75, vw, vw * 9 / 16.0, name='scene1')

    c = D.slide('light', 5, 'Показ · силуэт', 'Отметьте на силуэте, где тело отозвалось', icon='user', badge=('30', 'секунд'), notes=D.man(5, 2, 6, 8))
    parts = [('heartbeat', 'Сердце'), ('lungs', 'Дыхание'), ('user', 'Плечи'), ('circle-dot', 'Живот'), ('hand-stop', 'Руки'), ('mood-nervous', 'Лицо')]
    pw = 2.75
    for i, (icon, t) in enumerate(parts):
        x, y = c.x + (i % 2) * (pw + 0.25), c.y + 0.2 + (i // 2) * 1.08
        D.panel(c, x, y, pw, 0.86, r=0.43)
        D.chip(c, x + 0.14, y + 0.14, 0.58, icon)
        D.tx(c, x + 0.88, y, pw - 1.0, 0.86, t, 19, G['ink'], b=True, an='m')
    D.panel(c, 8.6, c.y - 0.2, 2.6, 4.25)
    dl.picture_fit(c.s, D.src('doc_siluet.png'), 8.75, c.y - 0.1, 2.3, 4.05, descr='Силуэт человека для отметок')

    D.slide('dark', 5, 'Показ · вывод', 'Клиент ещё говорит, а тело уже ответило. Это первая волна', icon='heartbeat', big=True, rings=True,
            sub='И это всего лишь видео: вам ничего не угрожало.', notes=D.man(5, 2, 9, 9))

    c = D.slide('light', 5, 'Две волны', 'Мозг видит трудную задачу – и запускает две волны: быструю и долгую', icon='wave-sine', notes=D.man(5, 3))
    gx, gy, gw, gh = c.x + 0.1, c.y + 0.1, 6.1, 2.75
    D.panel(c, gx - 0.1, gy - 0.1, gw + 0.2, gh + 0.75)
    wave(c, gx + 0.2, gy + 0.55, gw - 0.4, gh - 0.75, 0.52, 0.23, G['brand'], 30, '!!wave2')
    wave(c, gx + 0.2, gy + 0.15, gw - 0.4, gh - 0.35, 0.17, 0.065, G['amber'], 55, '!!wave1')
    ax = dl.rrect(c.s, gx + 0.2, gy + gh - 0.2, gw - 0.4, 0.03, G['grey'], radius=0.5)
    dl.shadow(ax, None)
    D.tx(c, gx + 0.2, gy + gh - 0.1, 2.0, 0.3, 'секунды', 12.5, G['grey'])
    D.tx(c, gx + gw - 3.2, gy + gh - 0.1, 3.0, 0.3, 'задача решена – реакция выключается сама', 12.5, G['grey'], al='r', check=False)
    rx = gx + gw + 0.45
    rw = c.x + c.w - rx
    D.rows(c, [('bolt', 'Первая – за секунды', 'Адреналин: сердце бьётся чаще, дыхание ускоряется, мышцы напрягаются, внимание сужается'),
               ('battery-1', 'Вторая – медленнее', 'Кортизол: подаёт в кровь энергию и помогает держать нагрузку дольше')], x=rx, y=c.y + 0.2, w=rw, sz=18.5,
           gap=0.4, d=0.6)

    c = D.slide('light', 5, 'Стресс помогает и мешает', 'Вспомните два случая из своей работы – и расскажите их партнёру', icon='users',
                badge=('1', 'минута\nкаждому'), notes=D.man(5, 4, 14, 18))
    yb = D.cards(c, [dict(icon='trending-up', h='Волнение помогло', t='сделать дело лучше'), dict(icon='trending-down', h='Волнение помешало', t='')],
                 w=5.9, y=c.y + 0.15, hsz=19, tsz=15)
    D.rows(c, [('users', 'Работаем в парах')], y=yb + 0.3, w=5.9, sz=18, d=0.54)
    D.pic(c, 'talk', 8.25, c.y + 0.05, 4.3, 3.55)

    c = D.slide('dark', 5, 'Как работает стресс · вывод', 'Одна и та же мобилизация может и помогать, и мешать', icon='scale', big=True, rings=True,
                sub='Важно, сколько это длится, верим ли мы, что справимся, и возвращаемся ли потом в покой.', notes=D.man(5, 4, 19, 19, concl=True))
    x = 0.98
    for t in ('эустресс – полезный', 'дистресс – вредный'):
        x += D.pill(c, x, 6.05, t, name='p_' + t[:3], fill=None, sz=11.5) + 0.2

    c = D.slide('dark', 5, 'Перерыв', 'Перерыв 15 минут.\nВозвращаемся в 11:45', icon='coffee', big=True, tw=6.4, wm=False, notes='ПЕРЕРЫВ 11:30–11:45 (по мануалу).')
    D.pic(c, 'tea', 7.75, 1.75, 4.75, 3.9)

    # ============================================================ block 6: gas and brake, the map of the day
    c = D.slide('light', 6, 'Показ · кулак', 'Сожмите кулак вполсилы – и держите, пока я говорю', icon='hand-rock', notes=D.man(6, 1, 1, 3))
    D.rows(c, [('hand-rock', 'Вполсилы, не до боли'), ('eye', 'Кому нельзя или не хочется – просто наблюдайте')], w=5.2, y=c.y + 0.45, gap=0.4)
    D.pic(c, 'fist', 7.55, c.y + 0.0, 5.0, 3.6, focus=(0.75, 0.5))

    D.slide('dark', 6, 'Показ · вывод', 'Сила была небольшой – рука устала от времени. Вредит не всплеск, а жизнь без возврата в покой', icon='hand-rock',
            big=True, rings=True, sizes=[42, 38, 34, 30], notes=D.man(6, 1, 4, 7))

    c = D.slide('light', 6, 'Газ и тормоз', 'В нервной системе две части – и обе работают без нашей команды', icon='scale', notes=D.man(6, 2))
    cw = (c.w - 0.36) / 2
    for i, (icon, name, like, items, col) in enumerate((
            ('bolt', 'Симпатическая', 'как педаль газа', ['разгоняет сердце и дыхание', 'напрягает мышцы'], G['amber']),
            ('player-pause', 'Парасимпатическая', 'как педаль тормоза', ['замедляет сердце', 'расслабляет', 'включает восстановление'], G['brand']))):
        x = c.x + i * (cw + 0.36)
        D.panel(c, x, c.y + 0.05, cw, 2.75)
        top = dl.rrect(c.s, x + 0.3, c.y + 0.05, cw - 0.6, 0.075, col, radius=0.5)
        dl.shadow(top, None)
        o = dl.oval(c.s, x + 0.3, c.y + 0.4, 0.8, col)
        c.s.shapes.add_picture(D.icon(icon, 'w'), E(x + 0.3 + 0.18), E(c.y + 0.4 + 0.18), E(0.44), E(0.44))
        D.rich(c, x + 1.3, c.y + 0.36, cw - 1.5, 0.9, [dict(t=name, sz=21, b=True, color=G['ink']), dict(t=like, sz=16, color=G['grey'], bef=2)], an='m')
        D.rich(c, x + 0.34, c.y + 1.45, cw - 0.6, 1.25, [dict(t='· ' + t, sz=17, color=G['text'], lnsp=1.12, bef=3 if k else None, typo=False)
                                                         for k, t in enumerate(items)])
    D.quote(c, c.x, c.y + 3.05, c.w, 0.82, 'Работают обе сразу – вопрос в том, какая нажата сильнее', sz=19)

    c = D.slide('dark', 6, 'Задержите дыхание', 'Спокойно выдохните и задержите дыхание – до первого желания вдохнуть', icon='lungs', tw=7.2, max_lines=3,
                sizes=[30, 28, 26], notes=D.man(6, 3, 12, 13))
    D.rows(c, [('clock', 'Не дольше 30 секунд: я скажу «стоп»'), ('thumb-up', 'Терпеть через силу не нужно – это не соревнование'),
               ('eye', 'Кому нельзя или не хочется – просто наблюдайте')], w=6.9, gap=0.16, sz=17, d=0.54)
    D.timer(c, 'timer_30', 10.35, 3.75, 3.0)

    D.slide('dark', 6, 'Задержите дыхание · что это было', 'Вы сами решили не дышать. А мозг ответил как на настоящую угрозу – включил газ', icon='bolt', big=True,
            rings=True, sizes=[42, 38, 34, 30], sub='Так же и на работе: клиент повысил голос – жизни ничего не угрожает, а газ уже нажат.',
            notes=D.man(6, 3, 14, 15))

    c = D.slide('dark', 6, 'Задержите дыхание', 'Минуту сидим молча и дышим как обычно', icon='lungs', tw=6.6, max_lines=4, notes=D.man(6, 3, 16, 17))
    D.pic(c, 'breath', 0.98, c.y + 0.05, 5.4, 2.75, focus=(0.75, 0.35), ring=False)
    D.timer(c, 'timer_60', 10.35, 3.75, 3.0)

    D.slide('dark', 6, 'Задержите дыхание · вывод', 'Вы просто начали дышать – и включился тормоз: он вернул тело в покой', icon='player-pause', big=True,
            rings=True, sizes=[42, 38, 34, 30], sub='Одна система поднимает тело по тревоге, даже по ложной. Другая возвращает его в покой.',
            notes=D.man(6, 3, 18, 18))

    D.slide('dark', 6, 'Газ и тормоз', 'На работе тревога сама не снимается: клиент ушёл, а газ ещё нажат', icon='repeat', big=True, rings=True,
            sub='Мы ещё час прокручиваем разговор в голове.', notes=D.man(6, 3, 19, 19))

    c = D.slide('dark', 6, 'Соберём, что уже знаем', 'Утро в трёх выводах: стресс нужен, тормоз есть, а вредит езда без остановок', icon='bulb', notes=D.man(6, 4, 21, 21))
    D.cards(c, [dict(icon='bolt', h='Стресс – это мобилизация'), dict(icon='scale', h='У тела есть газ и есть тормоз'),
                dict(icon='repeat', h='Вредит не разгон, а езда без остановок')], y=c.y + 0.1, hsz=21, num=True)

    D.slide('photo', 6, 'Карта дня: автомобиль', 'До конца дня смотрим на себя как на водителя, а на своё состояние – как на автомобиль',
            icon='car', photo='car_view', veil='veil', big=True, tw=6.9, sizes=[36, 34, 32, 30], max_lines=6, notes=D.man(6, 4, 21, 22))

    car_part(D, 6, 'gas', 'Газ – это мобилизация: без газа машина не поедет', 'Стресс нужен, чтобы справляться с трудным. Учиться нажимать на газ не нужно – он нажимается сам.',
             'pedals', (1.3, 0.69, 0.47) + FOCUS, 'bolt', D.man(6, 4, 23, 23, lead='На этом слайде – первый пункт списка: «Газ».'))
    car_part(D, 6, 'brake', 'Тормоз останавливает разгон за минуту – прямо в момент стресса',
             'Минуту назад он включился у вас сам. До обеда научимся нажимать на него сами – четырьмя приёмами.',
             'pedals', (1.72, 0.42, 0.44) + FOCUS, 'player-pause', D.man(6, 4, 23, 23, lead='На этом слайде – второй пункт списка: «Тормоз».'))
    car_part(D, 6, 'tank', 'Бак – это запас сил: с полным баком трудный день проезжаешь спокойнее',
             'Заправка одна и та же – и перед дорогой, и после неё: паузы, сон, движение, умение закончить рабочий день.',
             'fuel', (1.12, 0.815, 0.47) + FOCUS, 'gas-station', D.man(6, 4, 23, 23, lead='На этом слайде – третий пункт списка: «Бак».'))
    car_part(D, 6, 'wheel', 'Руль – это направление: если дорога каждый день ведёт в одну и ту же яму, пора поворачивать',
             'Руль – это работа с причиной стресса: с тревожными мыслями и с тем, что в работе можно изменить.',
             'pothole', (1.25, 0.575, 0.565) + FOCUS, 'steering-wheel', D.man(6, 4, 23, 23, lead='На этом слайде – четвёртый пункт списка: «Руль».'), d=3.0)
    car_part(D, 6, 'panel', 'Приборная панель – это ваши сигналы: число от 0 до 10 и лампочка «Нужен сервис»',
             'Если лампочка горит неделями, это не слабость водителя: значит, пора к специалисту.',
             'cluster', (1.62, 0.51, 0.365) + FOCUS, 'gauge', D.man(6, 4, 23, 23, lead='На этом слайде – пятый пункт списка: «Приборная панель».'), d=2.4)
    car_part(D, 6, 'hazard', 'На дороге мы не одни: у водителя рядом может включиться «аварийка»',
             'В конце дня разберём, как это заметить и как ему помочь.',
             'hazard', (1.2, 0.695, 0.5) + FOCUS, 'alert-triangle', D.man(6, 4, 23, 23, lead='На этом слайде – последний пункт списка: «на дороге мы не одни».'))

    c = D.slide('photo', 6, 'Карта дня: автомобиль', 'Тормоз – до обеда, бак и руль – после, в конце дня – те, кто едет рядом', icon='route', photo='car_view',
                veil='veil_full', tw=11.4, notes=D.man(6, 4, 23, 23, lead='Вся карта целиком: по ней идём до конца дня.'))
    D.minimap(c, 'all', x=0.9, y=4.55, w=11.5, d=1.0, sz=16,
              caps=dict(gas='мобилизация: нажимается сам', brake='в момент стресса · 12:05', tank='запас сил · 14:00', wheel='работа с причиной · 14:45',
                        panel='сигналы: число и лампочка', hazard='стресс у других · 15:50'))

    c = D.slide('light', 6, 'Мой автомобиль', 'Отметьте в тетради, как обстоят дела у вас сейчас', icon='car', badge=('2', 'минуты'),
                notes=D.man(6, 4, 24, 30, concl=True))
    D.cards(c, [dict(icon='gas-station', h='Бак', t='Насколько он полон'), dict(icon='player-pause', h='Тормоз', t='Есть ли приём, который точно срабатывает: да, нет, не уверен'),
                dict(icon='steering-wheel', h='Руль', t='В трудностях чаще рулю сам – или меня везёт'), dict(icon='bulb', h='Лампочка', t='Горит или нет')],
            y=c.y + 0.15, h=3.05, hsz=19, tsz=15)
    D.tx(c, c.x, c.y + 3.45, c.w, 0.36, 'Страница «Мой автомобиль». Это только для вас.', 14.5, G['grey'])
