"""Раскладки слайдов курса «Как уберечь Банк от санкций?» — версия 2, «живая форма».

Идея: на каждом слайде есть одна тёмно-зелёная градиентная форма (!!form). От слайда к слайду она меняет
место и размер — обложка во весь экран, панель слева или справа, полоса сверху, карточка, выделенная строка, —
и переход «Трансформация» превращает одно в другое. Яркая зелёная точка (!!dot) — кнопка, стрелка, знак
внимания — тоже переезжает со слайда на слайд. Блоки текста появляются по очереди эффектами из шаблонов.

Содержимое (тексты, ссылки, порядок, логика переходов) берётся из исходного курса без изменений:
каждая функция b_* только раскладывает блоки исходного слайда по новой сетке.
Номера в BUILDERS — слайды русской ветки; узбекская ветка (70–134) зеркальна со сдвигом +65.
"""
import re

from ox import (BG, BRIGHT, CW, DARK, GREEN, H, LNSP, LNSP_H, MINT, MUTE, MX, SOFT, W, WHITE, P, fit, max_word,
                ptext, text_h, text_w)
from parts import (BOT, HEAD_Y, LOGO_H, LOGO_W, TOP, TRACK_W, TRACK_X, blk, body, button, catcher, conv, disc,
                   f_hero, f_left, f_right, f_stage, f_top, form, head, header, nbsp, photo, row, row_text_w,
                   side_heading, soft, smart_case)

OFF = 65                # сдвиг узбекской ветки
FADED = 'A3ADA8'        # текст закрытого раздела
SAFE = 0.06             # запас ширины при расчёте переносов


# ------------------------------------------------------------------ служебное
def A(sl, X, effect, ids, delay=0):
    """Анимация появления; на слайдах-парах «кнопка — наведение» её нет: при возврате она бы проигрывалась заново."""
    if X.anim:
        sl.fx(effect, ids, delay)


def _first(paras):
    return ptext(paras[0])


def fit_b(paras, w, max_h, sizes, gap=0.5):
    """Кегль жирного заголовка: помещается по высоте и не рвёт самое длинное слово."""
    ok = [z for z in sizes if max_word(paras, z, True) <= w - SAFE] or [sizes[-1]]
    pt = fit(paras, w - SAFE, max_h, ok, True, LNSP_H, gap)
    return pt, text_h(paras, pt, w - SAFE, True, LNSP_H, gap)


def fit_t(paras, w, max_h, sizes, gap=0.5):
    sizes = [z for z in sizes if max_word(paras, z, True) <= w - SAFE] or [sizes[-1]]
    pt = fit(paras, w - SAFE, max_h, sizes, False, LNSP, gap)
    return pt, text_h(paras, pt, w - SAFE, False, LNSP, gap)


def stack_fit(groups, tw, sizes, avail, min_h, pad, gap, reserve=0.0):
    """Кегль, при котором стопка строк помещается в avail. Возвращает (pt, высоты строк)."""
    for z in sizes:
        hs = [max(min_h, text_h(g, z, tw - SAFE) + pad) for g in groups]
        if sum(hs) + gap * (len(hs) - 1) + reserve <= avail:
            return z, hs
    return sizes[-1], hs


def top_band(sl, X, hp, sizes=(30, 28, 26, 24, 22), max_h=1.35, module=True):
    """Тёмная полоса сверху с заголовком. Возвращает (нижний край полосы, id заголовка)."""
    pt, hh = fit_b(hp, CW, max_h, sizes)
    hb = TOP + 0.06 + hh + 0.52
    f_top(sl, hb, ang=18)
    header(sl, X.module if module else None, X.progress)
    hid = sl.text(MX, TOP + 0.06, CW, hh + 0.1, hp, pt, bold=True, color=WHITE, name='!!head')
    A(sl, X, 'rise', hid, 0)
    return hb, hid


def light_heading(sl, X, hp, w=CW, sizes=(32, 30, 28, 26, 24, 22), max_h=1.15, x=MX, y=TOP):
    pt, hh = fit_b(hp, w, max_h, sizes)
    hid = sl.text(x, y, w, hh + 0.1, hp, pt, bold=True, name='!!head')
    A(sl, X, 'rise', hid, 0)
    return y + hh, hid


def quote(sl, x, y, size=112):
    """Крупная кавычка — в исходнике она стоит у определений. y — верх самого знака."""
    em = size / 72.0
    return sl.text(x, y - 0.36 * em, 1.5 * em * 0.62, 0.9 * em, '“', size, bold=True, color=BRIGHT, name='Quote')


# ------------------------------------------------------------------ обложка, язык, навигация
PHOTO_BOX = (6.85, 1.32, W - 6.85 + 0.55, H - 1.32 + 0.55)


def b_cover(sl, s, X):
    f_hero(sl, ang=38)
    px, py, pw, ph = PHOTO_BOX
    pid = photo(sl, 'photo_cover', px, py, pw, ph, r=0.8, name='!!photo', fx=0.6)
    sl.pic('logo_w', MX, HEAD_Y, LOGO_W, LOGO_H, name='!!logo')
    sl.text(MX + LOGO_W + 0.34, HEAD_Y, 10.2, LOGO_H, [P(X.module)], 12, bold=True, color=MINT, anchor='ctr',
            name='!!module')
    t = conv(blk(s, 5), emph=False, split_br=True)
    if len(t) > 1:
        t[1]['color'] = BRIGHT
    w = 5.85
    pt, hh = fit_b(t, w, 3.3, [40, 38, 36, 34, 32, 30, 28], gap=0.4)
    y = 1.5
    tid = sl.text(MX, y, w, hh + 0.1, t, pt, bold=True, color=WHITE, ph='ctrTitle', name='Title', gap=0.4)
    label = _first(conv(blk(s, 6))).replace('/', ' / ')
    by = y + hh + 0.45
    btn = button(sl, MX + 1.75, by, label, click='next', w=3.5, h=0.78)
    did = sl.text(MX, by + 0.78 + 0.32, 5.4, 0.62, conv(blk(s, 8), emph=False), 13, color=MINT, gap=0.25,
                  name='Duration')
    A(sl, X, 'rise', tid, 0)
    A(sl, X, 'fly_r', pid, 150)
    A(sl, X, 'zoom', btn, 700)
    A(sl, X, 'fade', did, 900)
    A(sl, X, 'pulse', btn, 1600)


def b_lang(state):
    def f(sl, s, X):
        form(sl, 1.7, 1.5, W - 3.4, 5.15, r=0.85, ang=55)
        if state:
            catcher(sl, 'prev' if state == 1 else 2)   # со слайда 4 возвращаемся сразу к слайду 2
        header(sl, X.module, None)
        if state == 0:                                 # фото обложки уезжает за правый край
            px, py, pw, ph = PHOTO_BOX
            photo(sl, 'photo_cover', W + 0.5, py, pw, ph, r=0.8, name='!!photo', fx=0.6)
        t = conv(blk(s, 4), emph=False, split_br=True)
        if len(t) > 1:
            t[1]['color'] = BRIGHT
        pt, hh = fit_b(t, W - 5.0, 1.7, [34, 32, 30, 28, 26], gap=0.3)
        sl.text(2.5, 2.45, W - 5.0, hh + 0.1, t, pt, bold=True, color=WHITE, algn='ctr', ph='title', name='Title',
                gap=0.3)
        btns = sorted([b for b in body(s) if str(b['id']) != '4'], key=lambda b: b['pos'][0])
        spec = [(0, W / 2 - 2.25, 3 if state == 0 else None, 5 if state == 1 else None, state == 1),
                (1, W / 2 + 2.25, 4 if state == 0 else None, 70 if state == 2 else None, state == 2)]
        for k, cx, hov, clk, act in spec:
            label = _first(conv(btns[k]))
            if act:
                sl.box(cx - 2.12, 4.63, 4.24, 0.98, fill=BRIGHT, r=0.49, name='!!lang%d' % k, shadow=30,
                       paras=[P(label)], pt=18, bold=True, color=DARK, algn='ctr', anchor='ctr', click=clk)
            else:
                sl.box(cx - 1.98, 4.7, 3.96, 0.84, fill=WHITE, alpha=10, line=WHITE, lalpha=50, lw=1, r=0.42,
                       name='!!lang%d' % k, paras=[P(label)], pt=17, bold=True, color=WHITE, algn='ctr',
                       anchor='ctr', hover=hov)
    return f


def b_nav(sl, s, X):
    form(sl, -0.8, 2.75, 9.6, H - 2.75 + 0.8, r=0.9, ang=30)
    header(sl, X.module, 0.0)
    eid = sl.text(MX, 4.22, 7.6, 0.5, conv(blk(s, 27)), 20, color=MINT, name='Eyebrow')
    tp = [z for z in (66, 60, 54, 48) if text_w(_first(conv(blk(s, 28))), z, True) <= 7.6][0]
    tid = sl.text(MX, 4.78, 7.9, 1.4, conv(blk(s, 28)), tp, bold=True, color=WHITE, name='!!head')
    A(sl, X, 'rise', tid, 0)
    A(sl, X, 'fade', eid, 200)
    # Три указателя: на название модуля, на шкалу прохождения и на кнопки плеера под слайдом
    x1 = MX + LOGO_W + 0.34 + 0.09
    x2 = TRACK_X + TRACK_W / 2
    x3 = W - MX - 0.09
    for k, (x, bid, up) in enumerate(((x1, 22, True), (x2, 24, True), (x3, 3, False))):
        label = conv(blk(s, bid), emph=False)
        if up:
            dot = sl.box(x - 0.09, 0.98, 0.18, 0.18, fill=BRIGHT, r=0.09, name='Pointer dot %d' % (k + 1))
            ln = sl.line(x, 1.56, x, 1.2, color=DARK, lw=1.25, name='Pointer line %d' % (k + 1))
            if k == 0:
                lid = sl.text(x - 0.09, 1.64, 4.4, 0.7, label, 15, bold=True, name='Pointer %d' % (k + 1))
            else:
                lid = sl.text(W - MX - 3.6, 1.64, 3.6, 0.7, label, 15, bold=True, algn='r',
                              name='Pointer %d' % (k + 1))
        else:
            lid = sl.text(W - MX - 3.3, 5.6, 3.3, 0.8, label, 15, bold=True, algn='r', anchor='b',
                          name='Pointer %d' % (k + 1))
            dot = sl.box(x - 0.09, 6.52, 0.18, 0.18, fill=BRIGHT, r=0.09, name='Pointer dot %d' % (k + 1))
            ln = sl.line(x, 6.74, x, 7.36, color=DARK, lw=1.25, head=True, name='Pointer line %d' % (k + 1))
        t0 = 500 + k * 350
        A(sl, X, 'zoom', dot, t0)
        A(sl, X, 'wipe_down' if up else 'wipe_up', ln, t0 + 150)
        A(sl, X, 'rise', lid, t0 + 250)


# ------------------------------------------------------------------ вводные
def b_cards3(sl, s, X):
    groups = [conv(blk(s, i)) for i in (19, 13, 6)]
    _grid(sl, s, X, head(blk(s, 15)), groups, ('cap', 'eye', 'trend'), 1, [21, 20, 19, 18, 17, 16, 15], d=0.74,
          sizes_h=(30, 28, 26, 24, 22), mk='bright', pad=0.34)


CONTENTS_Y = [0.0]      # верх карточек содержания — туда же ставим «уезжающие» карточки на обложке модуля 1


def b_contents(sl, s, X):
    hp = [P(nbsp(X.module))]
    pt, hh = fit_b(hp, CW, 1.2, [32, 30, 28, 26, 24])
    cw = (CW - 0.6) / 3
    y0 = TOP + hh + 0.5
    ch = BOT - y0
    CONTENTS_Y[0] = y0
    form(sl, MX, y0, cw, ch, r=0.5, ang=65)
    header(sl, None, X.progress)          # подпись шапки на этом слайде — и есть его заголовок
    hid = sl.text(MX, TOP, CW, hh + 0.1, hp, pt, bold=True, name='!!head')
    A(sl, X, 'rise', hid, 0)
    for k, (ni, ti) in enumerate(((20, 19), (18, 17), (26, 25))):
        x = MX + k * (cw + 0.3)
        ids = []
        if k:
            ids.append(soft(sl, x, y0, cw, ch, name='!!m%d' % (k + 1), r=0.5))
        ids.append(sl.text(x + 0.45, y0 + 0.3, cw - 0.9, 1.3, _first(conv(blk(s, ni))), 66, bold=True,
                           color=BRIGHT if k == 0 else GREEN, name='!!num' if k == 0 else 'Num %d' % (k + 1)))
        t = conv(blk(s, ti), emph=False, join=False)
        tp = [z for z in (24, 22, 20, 19, 18) if max_word(t[:1], z, True) <= cw - 0.9 - SAFE][0]
        t[0]['pt'], t[0]['bold'] = tp, True
        for p in t[1:]:
            p['pt'], p['color'], p['before'] = 15, (MINT if k == 0 else MUTE), 10
        ids.append(sl.text(x + 0.45, y0 + 1.7, cw - 0.9, ch - 1.7 - 0.45, t, tp, color=WHITE if k == 0 else DARK,
                           anchor='b', lnsp=LNSP_H, name='Title %d' % (k + 1)))
        A(sl, X, 'rise', ids, 150 + k * 170)


def b_divider(sl, s, X):
    f_hero(sl, ang=32)
    header(sl, X.module, X.progress)
    m = re.match(r'\s*(\d+)\.\s*(.*)', _first(conv(blk(s, 7), emph=False)))
    num, title = m.group(1), m.group(2)
    nw = text_w(num, 300, True) + 0.4
    nid = sl.text(W - 0.5 - nw, 0.95, nw, 5.9, num, 300, bold=True, color=BRIGHT, algn='r', name='!!num')
    tw = W - 0.5 - nw - MX - 0.2
    tp, th = fit_b([P(title)], tw, 2.6, [50, 46, 42, 38, 34, 30])
    sub = conv(blk(s, 2), emph=False)
    ty = 6.62 - 0.42 - 0.28 - th
    tid = sl.text(MX, ty, tw, th + 0.1, title, tp, bold=True, color=WHITE, name='!!head')
    sid = sl.text(MX, ty + th + 0.28, tw, 0.45, sub, 20, color=MINT, name='Sub')
    if X.base == 8:                       # карточки модулей 2 и 3 с предыдущего слайда уезжают вправо
        cw = (CW - 0.6) / 3
        y0 = CONTENTS_Y[0] or 2.4
        for k in (1, 2):
            soft(sl, W + 0.5 + (k - 1) * (cw + 0.3), y0, cw, BOT - y0, name='!!m%d' % (k + 1), r=0.5)
        A(sl, X, 'rise', tid, 200)
        A(sl, X, 'rise', sid, 380)
    else:
        A(sl, X, 'zoom', nid, 0)
        A(sl, X, 'rise', tid, 300)
        A(sl, X, 'rise', sid, 480)


def b_dialog(side, active):
    """Переход с кнопкой: базовый слайд (наведение → следующий) и слайд-состояние (клик → дальше)."""
    def f(sl, s, X):
        if side == 'L':
            form(sl, -0.8, 1.7, 11.6 + 0.8, H - 1.7 + 0.8, r=0.9, ang=28)
            tx = MX
        else:
            form(sl, 1.75, 1.7, W - 1.75 + 0.8, H - 1.7 + 0.8, r=0.9, ang=152)
            tx = 1.75 + 0.8
        if active:
            catcher(sl, 'prev')
        header(sl, X.module, X.progress)
        bs = body(s)
        text, label = conv(bs[0], accent=BRIGHT), _first(conv(bs[1]))
        tw = 9.5
        pt, hh = fit_t(text, tw, 3.1, [27, 26, 24, 22, 20, 19, 18, 17])
        total = hh + 0.55 + 0.74
        y = 2.3 + (4.5 - total) / 2
        sl.text(tx, y, tw, hh + 0.05, text, pt, color=WHITE, name='!!dtext')
        bw = max(3.0, text_w(label, 16, True) + 1.4)
        btn = button(sl, tx + bw / 2, y + hh + 0.55, label, active, click='next' if active else None,
                     hover=None if active else 'next', w=bw)
        if not active:
            sl.fx('pulse', btn, 400)
    return f


def b_timeline(sl, s, X):
    """Четыре эпохи зигзагом вокруг оси времени; последняя («сейчас») — на тёмной форме."""
    hp = head(blk(s, 57))
    items = sorted([b for b in body(s) if str(b['id']) != '57'], key=lambda b: b['pos'][0])
    n = len(items)
    pt, hh = fit_b(hp, CW, 1.15, [32, 30, 28, 26, 24, 22])
    z0 = TOP + hh + 0.42
    ay = (z0 + BOT) / 2
    off = 0.44                                   # от оси до карточки
    cw = (CW - 0.3) / 2
    ch = ay - off - z0
    spots = [(MX + (k // 2) * (cw + 0.3), z0 if k % 2 == 0 else ay + off) for k in range(n)]
    form(sl, spots[-1][0], spots[-1][1], cw, ch, r=0.45, ang=70)
    header(sl, X.module, X.progress)
    hid = sl.text(MX, TOP, CW, hh + 0.1, hp, pt, bold=True, name='!!head')
    A(sl, X, 'rise', hid, 0)
    ax = sl.line(MX, ay, W - MX, ay, color=DARK, lw=1.5, head=True, name='Axis')
    A(sl, X, 'wipe', ax, 200)
    groups = [conv(b, accent=BRIGHT if k == n - 1 else GREEN) for k, b in enumerate(items)]
    tp = min(fit_t(g, cw - 1.1, ch - 0.5, [23, 22, 21, 20, 19, 18, 17, 16])[0] for g in groups)
    for k, g in enumerate(groups):
        x, y = spots[k]
        dx = MX + 0.9 + k * (CW - 1.8) / (n - 1)
        ids = []
        if k < n - 1:
            ids.append(soft(sl, x, y, cw, ch, name='Era %d' % (k + 1), r=0.45))
        ids.append(sl.line(dx, ay, dx, ay - off if k % 2 == 0 else ay + off, color=DARK, lw=1.5,
                           name='Era link %d' % (k + 1)))
        dot = sl.box(dx - 0.18, ay - 0.18, 0.36, 0.36, fill=BRIGHT, line=BG, lw=4, r=0.18, name='Era dot %d' % (k + 1))
        ids.append(sl.text(x + 0.55, y, cw - 1.1, ch, g, tp, color=WHITE if k == n - 1 else DARK, anchor='ctr',
                           name='Era text %d' % (k + 1)))
        A(sl, X, 'zoom', dot, 350 + k * 260)
        A(sl, X, 'rise', ids, 430 + k * 260)


def _rows(sl, X, rx, groups, marks, sizes, min_h, pad, gap, d, mk=None, t0=200):
    """Стопка светлых строк справа от панели: приезжают по одной."""
    rw = W - MX - rx
    tw = row_text_w(rw, d)
    avail = BOT - TOP
    pt, hs = stack_fit(groups, tw, sizes, avail, min_h, pad, gap)
    n = len(groups)
    extra = min(0.4, max(0.0, (avail - sum(hs) - gap * (n - 1)) / n))
    spread = (avail - sum(hs) - n * extra - gap * (n - 1)) / max(1, n - 1)
    y = TOP
    for k, (g, m) in enumerate(zip(groups, marks)):
        kw = dict(num=m) if isinstance(m, int) else dict(icon=m)
        ids = row(sl, rx, y, rw, hs[k] + extra, g, pt, style='soft', d=d, mk=mk, name='Row %d' % (k + 1), **kw)
        A(sl, X, 'shift_r', ids, t0 + k * 120)
        y += hs[k] + extra + gap + spread
    return t0 + n * 120


def _side_list(sl, s, X, hp, groups, marks, wl=4.9, sizes=(19, 18, 17, 16, 15, 14.5, 14, 13.5, 13), min_h=0.84,
               pad=0.4, gap=0.15, d=0.56, mk=None):
    """Слева тёмная панель с заголовком, справа — строки. marks — иконки или номера."""
    f_left(sl, wl, ang=62)
    header(sl, X.module, X.progress)
    hid = side_heading(sl, hp, wl)
    A(sl, X, 'rise', hid, 0)
    _rows(sl, X, wl + 0.42, groups, marks, sizes, min_h, pad, gap, d, mk)


def b_icons4(sl, s, X):
    groups = [conv(blk(s, i)) for i in (14, 20, 18, 7)]
    _side_list(sl, s, X, head(blk(s, 9)), groups, ('users', 'landmark', 'truck', 'factory'), wl=4.9,
               sizes=(20, 19, 18, 17, 16, 15), min_h=1.0, pad=0.5, d=0.7, mk='bright')


def b_def_stage(sl, s, X):
    """Вводная фраза сверху, определение — на тёмной сцене снизу."""
    lp = conv(blk(s, 9), join='all')
    pt, hh = fit_b(lp, CW, 1.6, [26, 24, 22, 21, 20])
    ys = TOP + hh + 0.42
    f_stage(sl, ys, ang=95)
    header(sl, X.module, X.progress)
    lid = sl.text(MX, TOP, CW, hh + 0.1, lp, pt, bold=True, name='!!head')
    bp = conv(blk(s, 3), accent=BRIGHT)
    bx = MX + 1.5
    bw = W - MX - 0.4 - bx
    avail = 7.05 - (ys + 0.45)
    bpt, bh = fit_t(bp, bw, avail, [21, 20, 19, 18, 17, 16, 15, 14.5, 14, 13.5, 13], gap=0.42)
    ty = ys + max(0.45, (H - ys - bh) / 2 - 0.08)
    q = quote(sl, MX + 0.2, ty + 0.05)
    bid = sl.text(bx, ty, bw, bh + 0.1, bp, bpt, color=WHITE, gap=0.42, name='Body')
    A(sl, X, 'rise', lid, 0)
    A(sl, X, 'zoom', q, 350)
    A(sl, X, 'rise', bid, 450)


def b_def_list(sl, s, X):
    """Определение-перечень: фраза слева, пункты — на тёмной панели справа."""
    ps = conv(blk(s, 3), accent=GREEN)
    lead, items = ps[:1], [[dict(p, bullet=False)] for p in ps[1:]]
    xr = 5.95
    f_right(sl, xr, ang=118)
    header(sl, X.module, X.progress)
    lw = xr - MX - 0.55
    lpt, lh = fit_b(lead, lw, 3.9, [32, 30, 28, 26, 24, 22, 20])
    q = quote(sl, MX - 0.04, TOP + 0.35)
    lid = sl.text(MX, TOP + 1.45, lw, lh + 0.1, lead, lpt, bold=True, name='!!head')
    A(sl, X, 'zoom', q, 0)
    A(sl, X, 'rise', lid, 100)
    ix = xr + 0.6
    iw = W - MX - ix
    d = 0.44
    tw = iw - d - 0.3
    zone = 7.0 - 1.55
    pt, hs = stack_fit(items, tw, [19, 18, 17, 16, 15, 14], zone, 0.66, 0.34, 0.0)
    y = 1.55 + (zone - sum(hs)) / 2
    for k, g in enumerate(items):
        ids = disc(sl, ix, y + (hs[k] - d) / 2, d, 'bright', icon='check', name='Item mark %d' % (k + 1))
        ids.append(sl.text(ix + d + 0.3, y, tw, hs[k], g, pt, color=WHITE, anchor='ctr', name='Item %d' % (k + 1)))
        if k < len(items) - 1:
            ids.append(sl.line(ix, y + hs[k], W - MX, y + hs[k], color=WHITE, alpha=16, lw=0.75,
                               name='Item line %d' % (k + 1)))
        A(sl, X, 'shift_r', ids, 250 + k * 110)
        y += hs[k]


def b_twocols(sl, s, X):
    hp = head(blk(s, 21))
    pt, hh = fit_b(hp, CW, 1.15, [32, 30, 28, 26, 24])
    y0 = TOP + hh + 0.48
    gap = 0.9
    cw = (CW - gap) / 2
    ch = BOT - y0
    x2 = MX + cw + gap
    form(sl, x2, y0, cw, ch, r=0.5, ang=115)
    header(sl, X.module, X.progress)
    hid = sl.text(MX, TOP, CW, hh + 0.1, hp, pt, bold=True, name='!!head')
    A(sl, X, 'rise', hid, 0)
    descs = [conv(blk(s, 23)), conv(blk(s, 17), accent=BRIGHT)]
    dp = min(fit_t(d, cw - 1.0, ch - 2.2, [22, 21, 20, 19, 18, 17, 16])[0] for d in descs)
    for k, (li, ic) in enumerate(((20, 'users'), (26, 'user'))):
        x = MX + k * (cw + gap)
        on = k == 1
        ids = []
        if not on:
            ids.append(soft(sl, x, y0, cw, ch, name='Side 1', r=0.5))
        ids.append(sl.text(x + 0.5, y0 + 0.5, cw - 2.1, 0.8, conv(blk(s, li), emph=False), 34, bold=True,
                           color=WHITE if on else DARK, name='Label %d' % (k + 1)))
        ids += disc(sl, x + cw - 0.5 - 0.9, y0 + 0.5, 0.9, 'ondark' if on else 'white', icon=ic,
                    name='Mark %d' % (k + 1))
        ids.append(sl.text(x + 0.5, y0 + 1.7, cw - 1.0, ch - 1.7 - 0.5, descs[k], dp, color=WHITE if on else DARK,
                           anchor='b', name='Desc %d' % (k + 1)))
        A(sl, X, 'rise', ids[1:] if on else ids, 200 + k * 250)
    cx, cy = MX + cw + gap / 2, y0 + ch / 2
    sl.box(cx - 0.55, cy - 0.55, 1.1, 1.1, fill=BRIGHT, line=BG, lw=7, r=0.55, name='!!dot')
    sl.pic('ic_ban_d', cx - 0.25, cy - 0.25, 0.5, 0.5, name='!!dot icon')


def b_types(sl, s, X):
    hp = head(blk(s, 10))
    pt, hh = fit_b(hp, CW, 1.15, [32, 30, 28, 26, 24])
    y0 = TOP + hh + 0.34
    lw = 2.5
    tx = MX + lw + 0.05
    tw = W - MX - 0.4 - tx
    ga = [conv(blk(s, 14), accent=BRIGHT), conv(blk(s, 3), accent=BRIGHT)]
    gb = conv(blk(s, 18))
    for z in (16, 15, 14.5, 14, 13.5, 13, 12.5):
        h1, h2, h3 = (text_h(g, z, tw - SAFE) for g in (ga[0], ga[1], gb))
        ha = 0.28 + h1 + 0.4 + h2 + 0.28
        hb_ = max(1.0, 0.26 + h3 + 0.26)
        if ha + 0.2 + hb_ <= BOT - y0:
            break
    free = BOT - y0 - ha - 0.2 - hb_
    ha += free * 0.6
    hb_ += free * 0.4
    form(sl, MX, y0, CW, ha, r=0.45, ang=12)
    header(sl, X.module, X.progress)
    hid = sl.text(MX, TOP, CW, hh + 0.1, hp, pt, bold=True, name='!!head')
    A(sl, X, 'rise', hid, 0)
    la, lb = head(blk(s, 11)), head(blk(s, 12))
    lp = min(fit_b(l, lw - 0.6, 1.6, [24, 22, 20, 19, 18, 17])[0] for l in (la, lb))
    pad = (ha - h1 - h2 - 0.4) / 2
    a1 = sl.text(MX + 0.45, y0 + pad, lw - 0.6, 1.6, la, lp, bold=True, color=WHITE, name='Label 1')
    r1 = sl.text(tx, y0 + pad, tw, h1 + 0.05, ga[0], z, color=WHITE, name='Type 1')
    ln = sl.line(tx, y0 + pad + h1 + 0.2, W - MX - 0.4, y0 + pad + h1 + 0.2, color=WHITE, alpha=18, lw=0.75,
                 name='Type line')
    r2 = sl.text(tx, y0 + pad + h1 + 0.4, tw, h2 + 0.05, ga[1], z, color=WHITE, name='Type 2')
    yb = y0 + ha + 0.2
    c2 = soft(sl, MX, yb, CW, hb_, name='Block 2', r=0.45)
    a2 = sl.text(MX + 0.45, yb, lw - 0.6, hb_, lb, lp, bold=True, anchor='ctr', name='Label 2')
    r3 = sl.text(tx, yb, tw, hb_, gb, z, anchor='ctr', name='Type 3')
    A(sl, X, 'rise', a1, 150)
    A(sl, X, 'rise', r1, 280)
    A(sl, X, 'rise', [ln, r2], 430)
    A(sl, X, 'rise', [c2, a2, r3], 620)


def b_def_right(sl, s, X):
    """Вводная фраза слева, определение — на тёмной панели справа."""
    xr = 5.7
    f_right(sl, xr, ang=118)
    header(sl, X.module, X.progress)
    lp = conv(blk(s, 9), join='all')
    lw = xr - MX - 0.55
    lpt, lh = fit_b(lp, lw, 4.6, [30, 28, 26, 24, 22, 20])
    lid = sl.text(MX, TOP + 0.3, lw, lh + 0.1, lp, lpt, bold=True, name='!!head')
    bx = xr + 0.65
    bw = W - MX - bx
    q = quote(sl, bx - 0.05, 1.15 + 0.55, 96)
    bp = conv(blk(s, 3), accent=BRIGHT)
    y = 1.15 + 1.55
    avail = 7.0 - y
    bpt, bh = fit_t(bp, bw, avail, [19, 18, 17, 16, 15, 14.5, 14, 13.5, 13])
    bid = sl.text(bx, y, bw, avail, bp, bpt, color=WHITE, name='Body')
    A(sl, X, 'rise', lid, 0)
    A(sl, X, 'zoom', q, 300)
    A(sl, X, 'rise', bid, 400)


def b_def_top(sl, s, X):
    """Первая мысль — на тёмной полосе сверху, пояснение — в светлой карточке."""
    lead = conv(blk(s, 13), accent=BRIGHT)[:1]
    rest = conv(blk(s, 13))[1:]
    hb, _ = top_band(sl, X, lead, sizes=(28, 26, 24, 22, 20), max_h=1.7)
    if not rest:
        return
    y0 = hb + 0.32
    ch = BOT - y0
    cid = soft(sl, MX, y0, CW, ch, name='Card', r=0.45)
    tw = CW - 1.3
    pt, _ = fit_t(rest, tw, ch - 0.7, [23, 22, 21, 20, 19, 18, 17, 16, 15])
    tid = sl.text(MX + 0.65, y0, tw, ch, rest, pt, anchor='ctr', name='Body')
    A(sl, X, 'rise', [cid, tid], 300)


def b_def_left(sl, s, X):
    """Первая мысль — на тёмной панели слева, пояснение — в светлой карточке справа."""
    lead = conv(blk(s, 13), accent=BRIGHT)[:1]
    rest = conv(blk(s, 13))[1:]
    wl = 5.75
    f_left(sl, wl, ang=62)
    header(sl, X.module, X.progress)
    hid = side_heading(sl, lead, wl, sizes=(28, 26, 24, 22, 21, 20, 19, 18))
    A(sl, X, 'rise', hid, 0)
    if not rest:
        return
    rx = wl + 0.42
    rw = W - MX - rx
    cid = soft(sl, rx, TOP, rw, BOT - TOP, name='Card', r=0.45)
    tw = rw - 1.1
    pt, _ = fit_t(rest, tw, BOT - TOP - 0.8, [22, 21, 20, 19, 18, 17, 16, 15])
    tid = sl.text(rx + 0.55, TOP, tw, BOT - TOP, rest, pt, anchor='ctr', name='Body')
    A(sl, X, 'shift_r', [cid, tid], 250)


def b_doc(sl, s, X):
    xr = 7.35
    f_right(sl, xr, ang=120, top=None)
    header(sl, X.module, X.progress)
    key = 'doc_uz' if X.lang == 'uz' else 'doc_ru'
    iw, ih = X.sizes[key]
    hh = 5.5
    ww = hh * iw / ih
    did = sl.pic(key, xr + (W - xr - ww) / 2, 1.3, ww, hh, name='Document', shadow=True, rot=4)
    t = conv(blk(s, 3))
    tw = xr - MX - 0.65
    pt, th = fit_b(t, tw, 4.6, [32, 30, 28, 26, 24, 22, 20])
    tid = sl.text(MX, TOP + (BOT - TOP - th) / 2, tw, th + 0.1, t, pt, bold=True, name='!!head')
    A(sl, X, 'rise', tid, 0)
    A(sl, X, 'fly_b', did, 250)


def b_list(sl, s, X):
    items = [[dict(p, bullet=False)] for p in conv(blk(s, 15))]
    _side_list(sl, s, X, head(blk(s, 3)), items, ['check'] * len(items), wl=4.25,
               sizes=(17, 16, 15, 14.5, 14, 13.5, 13), min_h=0.78, pad=0.34, gap=0.13, d=0.5)


# ------------------------------------------------------------------ процедуры
def b_callout(sl, s, X):
    """Вывод: пояснение слева, главная фраза — крупно на тёмной форме."""
    ps = conv(body(s)[0], accent=GREEN)
    lead, main = ps[:-1], ps[-1:]
    fx_, fy_ = 6.2, 1.85
    form(sl, fx_, fy_, W - fx_ + 0.8, H - fy_ + 0.8, r=0.9, ang=140)
    header(sl, X.module, X.progress)
    disc(sl, MX, TOP + 0.5, 0.95, 'bright', num='!', name='!!dot')
    lw = fx_ - MX - 0.6
    pt, lh = fit_t(lead, lw, 3.6, [24, 23, 22, 21, 20, 19, 18])
    lid = sl.text(MX, TOP + 1.85, lw, lh + 0.05, lead, pt, name='Lead')
    mw = W - MX - fx_ - 0.75
    for p in main:
        p['color'] = WHITE
    mpt, mh = fit_b(main, mw, 3.6, [44, 40, 38, 36, 34, 32, 30, 28])
    mid = sl.text(fx_ + 0.75, fy_ + (H - fy_ - 0.3 - mh) / 2, mw, mh + 0.1, main, mpt, bold=True, color=WHITE,
                  name='Main')
    A(sl, X, 'rise', lid, 100)
    A(sl, X, 'rise', mid, 450)


def b_steps_photo(sl, s, X):
    """Обращение нерезидента: фото и условие — на тёмной панели, шаги приезжают справа."""
    wl = 5.3
    f_left(sl, wl, ang=62)
    header(sl, X.module, X.progress)
    px = 0.42
    pw = wl - 2 * px
    hp = head(blk(s, 3))
    hw = pw - 0.1
    hpt, hh = fit_b(hp, hw, 2.3, [22, 21, 20, 19, 18, 17, 16])
    ph = 6.82 - 1.18 - hh - 0.36
    pid = photo(sl, 'photo_client', px, 1.18, pw, ph, r=0.45, name='!!photo')
    hid = sl.text(px + 0.05, 1.18 + ph + 0.34, hw, hh + 0.1, hp, hpt, bold=True, color=WHITE, name='!!head')
    A(sl, X, 'zoom', pid, 0)
    A(sl, X, 'rise', hid, 250)
    rx = wl + 0.38
    rw = W - MX - rx
    d, pad, gap = 0.5, 0.24, 0.12
    tw = row_text_w(rw, d, pad)
    groups = [conv(blk(s, i)) for i in (5, 25, 6, 7)]
    y = 1.22
    avail = BOT - y
    pt, hs = stack_fit(groups, tw, [16, 15, 14.5, 14, 13.5, 13, 12.5], avail, 0.9, 0.26, gap)
    extra = max(0.0, (avail - sum(hs) - gap * 3) / 4)
    for k, g in enumerate(groups):
        ids = row(sl, rx, y, rw, hs[k] + extra, g, pt, num=k + 1, style='soft', d=d, pad=pad, mk='bright',
                  name='Step %d' % (k + 1))
        A(sl, X, 'shift_r', ids, 400 + k * 140)
        y += hs[k] + extra + gap


def b_steps(sl, s, X):
    """Три шага лесенкой под тёмной полосой с условием."""
    hb, _ = top_band(sl, X, head(blk(s, 2)), sizes=(28, 26, 24, 22, 20))
    y0 = hb + 0.3
    groups = [conv(blk(s, i)) for i in (5, 25, 12)]
    step = 0.42                                  # каждая следующая ступень сдвинута вправо
    d, gap = 0.66, 0.16
    rw = CW - 2 * step
    tw = row_text_w(rw, d, 0.3)
    pt, hs = stack_fit(groups, tw, [18, 17, 16, 15, 14.5, 14, 13.5, 13], BOT - y0, 0.9, 0.34, gap)
    extra = max(0.0, (BOT - y0 - sum(hs) - 2 * gap) / 3)
    y = y0
    for k, g in enumerate(groups):
        ids = row(sl, MX + k * step, y, rw, hs[k] + extra, g, pt, num=k + 1, style='soft', d=d, pad=0.3,
                  mk='bright', name='Step %d' % (k + 1))
        A(sl, X, 'shift_l', ids, 250 + k * 220)
        y += hs[k] + extra + gap


def b_ifthen(sl, s, X):
    """Условие → действие: светлая карточка, стрелка, тёмная форма."""
    hp = head(blk(s, 3))
    pt, hh = fit_b(hp, CW, 1.15, [32, 30, 28, 26, 24])
    y0 = TOP + hh + 0.48
    ch = BOT - y0
    gap = 0.9
    w1 = 6.15
    w2 = CW - gap - w1
    x2 = MX + w1 + gap
    form(sl, x2, y0, w2, ch, r=0.5, ang=115)
    header(sl, X.module, X.progress)
    hid = sl.text(MX, TOP, CW, hh + 0.1, hp, pt, bold=True, name='!!head')
    A(sl, X, 'rise', hid, 0)
    p1, p2 = conv(blk(s, 5)), conv(blk(s, 10), accent=BRIGHT)
    c1 = soft(sl, MX, y0, w1, ch, name='If', r=0.5)
    m1 = disc(sl, MX + 0.5, y0 + 0.5, 0.74, 'white', icon='filetext', name='If mark')
    z1, _ = fit_t(p1, w1 - 1.0, ch - 1.75 - 0.45, [19, 18, 17, 16, 15, 14.5, 14, 13.5])
    t1 = sl.text(MX + 0.5, y0 + 1.6, w1 - 1.0, ch - 1.6 - 0.45, p1, z1, anchor='b', name='If text')
    m2 = disc(sl, x2 + 0.5, y0 + 0.5, 0.74, 'ondark', icon='send', name='Then mark')
    z2, _ = fit_b(p2, w2 - 1.0, ch - 1.75 - 0.45, [24, 22, 21, 20, 19, 18, 17, 16])
    t2 = sl.text(x2 + 0.5, y0 + 1.6, w2 - 1.0, ch - 1.6 - 0.45, p2, z2, bold=True, color=WHITE, anchor='b',
                 name='Then text')
    cx, cy = MX + w1 + gap / 2, y0 + ch / 2
    sl.box(cx - 0.55, cy - 0.55, 1.1, 1.1, fill=BRIGHT, line=BG, lw=7, r=0.55, name='!!dot')
    sl.pic('ic_arrow_d', cx - 0.25, cy - 0.25, 0.5, 0.5, name='!!dot icon')
    A(sl, X, 'rise', [c1] + m1 + [t1], 200)
    A(sl, X, 'rise', m2 + [t2], 550)


def b_doclist(sl, s, X):
    """Состав запроса: заголовок и примечание — на тёмной панели, документы — строками справа."""
    ps = conv(blk(s, 3), emph=False, join=False)
    hp = [dict(ps[0], bullet=False)]
    items = [[dict(p, bullet=False)] for p in ps[1:]]
    note = conv(blk(s, 7), accent=BRIGHT)
    wl = 4.9
    f_left(sl, wl, ang=62)
    header(sl, X.module, X.progress)
    w = wl - MX - 0.5
    hpt, hh = fit_b(hp, w, 2.7, [28, 26, 24, 22, 20, 19, 18])
    hid = sl.text(MX, TOP + 0.08, w, hh + 0.1, hp, hpt, bold=True, color=WHITE, name='!!head')
    npt, nh = fit_t(note, w, 6.78 - (TOP + 0.08 + hh + 0.35 + 0.56 + 0.2), [15, 14.5, 14, 13.5, 13, 12.5])
    ny = 6.78 - nh
    disc(sl, MX, ny - 0.2 - 0.56, 0.56, 'bright', num='!', name='!!dot')
    nid = sl.text(MX, ny, w, nh + 0.05, note, npt, color=WHITE, name='Note')
    A(sl, X, 'rise', hid, 0)
    t1 = _rows(sl, X, wl + 0.42, items, ['filetext'] * len(items), (18, 17, 16, 15, 14.5, 14, 13.5, 13), 0.8,
               0.38, 0.14, 0.52)
    A(sl, X, 'rise', nid, t1 + 100)


def b_statement(mark, variant):
    """Одно утверждение на тёмной форме со знаком внимания."""
    def f(sl, s, X):
        text = conv(body(s)[0], accent=BRIGHT)
        bold = variant == 'card'
        if bold:
            form(sl, MX, TOP, CW, BOT - TOP, r=0.8, ang=40)
            x0, tw, z0, z1 = MX + 0.8, CW - 1.6 - 1.0, TOP + 0.55, BOT - 0.55
        else:
            form(sl, -0.8, 1.5, 12.2 + 0.8, H - 1.5 + 0.8, r=0.9, ang=30)
            x0, tw, z0, z1 = MX, 10.6, 1.5 + 0.55, 7.05
        header(sl, X.module, X.progress)
        d = 0.95
        sizes = [32, 30, 28, 26, 24, 22, 21, 20, 19, 18, 17, 16, 15]
        avail = z1 - z0 - d - 0.45
        pt, hh = (fit_b if bold else fit_t)(text, tw, avail, sizes)
        y = z0 + (z1 - z0 - d - 0.45 - hh) / 2
        if mark == '!':
            disc(sl, x0, y, d, 'bright', num='!', name='!!dot')
        else:
            disc(sl, x0, y, d, 'warn', icon='x', name='!!dot')
        tid = sl.text(x0, y + d + 0.45, tw, hh + 0.1, text, pt, bold=bold, color=WHITE, name='Statement')
        A(sl, X, 'rise', tid, 200)
    return f


# ------------------------------------------------------------------ серии: текущий пункт крупно, пройденные — стопкой
def _series(sl, s, X, fi, now, final, icons, subs=None, show_subs=True, y0=1.25):
    """fi — номер строки в фокусе; now — блоки строк 0…fi с текущего слайда; final — блоки всех строк с последнего
    слайда серии (по ним считается сетка, чтобы строки не прыгали). subs — подпункты внутри формы;
    show_subs=False — место под них учтено в сетке, но сами они ещё не показаны."""
    d_c, pad_c, gap = 0.4, 0.17, 0.08
    tw_c = CW - 0.24 - d_c - 0.22 - 0.3
    fin = [conv(b, emph=False) for b in final]
    tw_f = CW - 0.5 - 0.9 - 0.4 - 0.6
    if subs:
        sw = (CW - 1.0 - 0.3) / 2
        sub_g = [conv(b, emph=False, accent=BRIGHT) for b in subs]
        sub_h = max(text_h(g, 13.5, sw - 0.6 - SAFE) for g in sub_g) + 0.5
        reserve = 0.35 + text_h(fin[-1], 15, tw_f - SAFE) + 0.3 + sub_h + 0.4
    else:
        reserve = max(0.74, text_h(fin[-1], 14.5, tw_f - SAFE) + 0.4)
    pt_c, hs = stack_fit(fin[:-1], tw_c, [14.5, 14, 13.5, 13, 12.5, 12], BOT - y0 + gap, 0.56, pad_c, gap,
                         reserve + gap)
    fy = y0 + sum(hs[:fi]) + gap * fi
    fh = BOT - fy
    form(sl, MX, fy, CW, fh, r=min(0.5, fh / 2), ang=20)
    header(sl, X.module, X.progress)
    y = y0
    for i in range(fi):                                   # пройденные пункты — компактные светлые строки
        g = conv(now[i], emph=False)
        soft(sl, MX, y, CW, hs[i], name='!!r%d' % (i + 1), r=min(0.3, hs[i] / 2))
        disc(sl, MX + 0.24, y + (hs[i] - d_c) / 2, d_c, 'white', icon=icons[i], name='!!r%d mark' % (i + 1))
        sl.text(MX + 0.24 + d_c + 0.22, y, tw_c, hs[i], g, pt_c, anchor='ctr', name='!!r%d text' % (i + 1))
        y += hs[i] + gap
    g = conv(now[fi], emph=False, accent=BRIGHT)
    if subs and show_subs:
        tp, th = fit_t(g, tw_f, 1.6, [18, 17, 16, 15, 14.5, 14])
        d_f = 0.74
        ty = fy + 0.35
        m = disc(sl, MX + 0.5, ty + max(0.0, (th - d_f) / 2), d_f, 'bright', icon=icons[fi],
                 name='!!r%d mark' % (fi + 1))
        sl.text(MX + 0.5 + d_f + 0.4, ty, tw_f, max(th, d_f), g, tp, color=WHITE, anchor='ctr',
                name='!!r%d text' % (fi + 1))
        sy = ty + max(th, d_f) + 0.3
        sh = BOT - 0.4 - sy
        sp, _ = fit_t(sub_g[0] if text_h(sub_g[0], 14, sw) > text_h(sub_g[1], 14, sw) else sub_g[1], sw - 0.6,
                      sh - 0.36, [16, 15, 14.5, 14, 13.5, 13, 12.5])
        for i, sg in enumerate(sub_g):
            x = MX + 0.5 + i * (sw + 0.3)
            ids = [sl.box(x, sy, sw, sh, fill=WHITE, alpha=11, r=0.3, name='Sub %d' % (i + 1)),
                   sl.text(x + 0.3, sy, sw - 0.6, sh, sg, sp, color=WHITE, anchor='ctr', name='Sub text %d' % (i + 1))]
            A(sl, X, 'rise', ids, 250 + i * 220)
        return
    d_f = min(1.0, max(0.5, fh - 0.3))
    tp, th = fit_t(g, tw_f, fh - 0.4, [30, 28, 26, 24, 22, 20, 19, 18, 17, 16, 15, 14.5, 14, 13.5, 13], gap=0.4)
    m = disc(sl, MX + 0.5, fy + (fh - d_f) / 2, d_f, 'bright', icon=icons[fi], name='!!r%d mark' % (fi + 1))
    tid = sl.text(MX + 0.5 + 0.9 + 0.4, fy, tw_f, fh, g, tp, color=WHITE, anchor='ctr', gap=0.4,
                  name='!!r%d text' % (fi + 1))
    A(sl, X, 'zoom', m, 100)
    A(sl, X, 'rise', tid, 200)


B7_ICONS = ('filex', 'listx', 'packagex', 'percent', 'flag', 'workflow', 'globe')
B3_ICONS = ('filetext', 'send', 'filesearch')
B4_ICONS = ('calendar', 'usercheck', 'folder', 'briefcase', 'info')


def b_build7(k):
    """Семь оснований для отказа: новое основание — крупно на форме, изученные уходят в стопку."""
    def f(sl, s, X):
        final = body(X.c[43 + X.off - 1])[:7]
        _series(sl, s, X, k, body(s)[:k + 1], final, B7_ICONS)
    return f


def b_build3(k):
    """Три шага получения заключения; на последнем слайде серии — два подпункта третьего шага."""
    def f(sl, s, X):
        fs = body(X.c[58 + X.off - 1])
        fi = min(k, 2)
        _series(sl, s, X, fi, body(s)[:fi + 1], fs[:3], B3_ICONS, subs=fs[3:5], show_subs=(k == 3))
    return f


def b_build4(k):
    """Первичный инструктаж: четыре положения по одному, на последнем слайде — ссылка и приказ."""
    def f(sl, s, X):
        final = body(X.c[67 + X.off - 1])[:5]
        _series(sl, s, X, k, body(s)[:k + 1], final, B4_ICONS)
    return f


# ------------------------------------------------------------------ три раздела с кнопками
def b_tabs(states, done=None):
    """active — раздел можно открыть (наведение на кнопку → состояние hover, клик → содержимое),
    done — пройден (клик = повтор), locked — ещё закрыт. done: {номер вкладки: слайд с содержимым}."""
    done = done or {}

    def f(sl, s, X):
        hov = 'hover' in states
        ai = states.index('hover' if hov else 'active')
        cw = (CW - 0.6) / 3
        hp = head(body(s)[0])
        pt, hh = fit_b(hp, CW, 1.15, [30, 28, 26, 24, 22])
        y0 = TOP + hh + 0.55
        ch = BOT - y0
        g = 0.09 if hov else 0.0
        xa = MX + ai * (cw + 0.3)
        form(sl, xa - g, y0 - g, cw + 2 * g, ch + 2 * g, r=0.5, ang=70)
        if hov:
            catcher(sl, 'prev')
        header(sl, X.module, X.progress)
        sl.text(MX, TOP, CW, hh + 0.1, hp, pt, bold=True, name='!!head')
        titles = [conv(blk(s, tid), emph=False) for tid in (24, 28, 32)]
        tp = min(fit_b(t, cw - 0.9, ch - 2.1, [24, 23, 22, 21, 20, 19, 18, 17])[0] for t in titles)
        for k, (st, t) in enumerate(zip(states, titles)):
            x = MX + k * (cw + 0.3)
            nm = '!!tab%d' % (k + 1)
            bx, by, d = x + 0.45, y0 + ch - 0.45 - 0.9, 0.9
            if st in ('active', 'hover'):
                col = WHITE
            else:
                sl.box(x, y0, cw, ch, fill=SOFT, r=0.5, name=nm)
                col = DARK if st == 'done' else FADED
            sl.text(x + 0.45, y0 + 0.45, cw - 0.9, ch - 2.0, t, tp, bold=True, color=col, name=nm + ' title')
            if st == 'active':
                btn = sl.box(bx, by, d, d, fill=BRIGHT, r=d / 2, name='!!dot', hover='next')
                sl.pic('ic_arrow_d', bx + 0.26, by + 0.26, d - 0.52, d - 0.52, name='!!dot icon', hover='next')
                sl.fx('pulse', btn, 400)
            elif st == 'hover':
                e = 0.09
                sl.box(bx - e, by - e, d + 2 * e, d + 2 * e, fill=WHITE, r=d / 2 + e, name='!!dot', shadow=30,
                       click='next')
                sl.pic('ic_arrow_g', bx + 0.24, by + 0.24, d - 0.48, d - 0.48, name='!!dot icon', click='next')
            elif st == 'done':
                tgt = done[k] + X.off
                sl.box(bx, by, d, d, fill=WHITE, r=d / 2, name=nm + ' btn', click=tgt)
                sl.pic('ic_check_g', bx + 0.26, by + 0.26, d - 0.52, d - 0.52, name=nm + ' btn icon', click=tgt)
            else:
                sl.box(bx, by, d, d, fill=WHITE, alpha=55, r=d / 2, name=nm + ' btn')
                sl.pic('ic_lock_g', bx + 0.27, by + 0.27, d - 0.54, d - 0.54, name=nm + ' btn icon', alpha=38)
    return f


def b_rights5(sl, s, X):
    groups = [conv(blk(s, i)) for i in (5, 14, 10, 16, 3)]
    _side_list(sl, s, X, head(blk(s, 2)), groups, [1, 2, 3, 4, 5], wl=3.95,
               sizes=(17, 16, 15, 14.5, 14, 13.5, 13), min_h=0.72, pad=0.3, gap=0.12, d=0.5, mk='bright')


def _grid(sl, s, X, hp, groups, marks, cols, sizes, d=0.66, sizes_h=(28, 26, 24, 22, 20), mk=None, pad=0.24,
          gap=0.22, vpad=0.22):
    """Тёмная полоса с заголовком и сетка светлых карточек под ней."""
    hb, _ = top_band(sl, X, hp, sizes=sizes_h)
    y0 = hb + min(0.3, gap + 0.08)
    rows_n = (len(groups) + cols - 1) // cols
    cw = (CW - gap * (cols - 1)) / cols
    ch = (BOT - y0 - gap * (rows_n - 1)) / rows_n
    tw = row_text_w(cw, d, pad)
    tp = min(fit_t(g, tw, ch - vpad, sizes)[0] for g in groups)
    for k, (g, m) in enumerate(zip(groups, marks)):
        kw = dict(num=m) if isinstance(m, int) else dict(icon=m)
        ids = row(sl, MX + (k % cols) * (cw + gap), y0 + (k // cols) * (ch + gap), cw, ch, g, tp, style='soft',
                  d=d, pad=pad, mk=mk or ('bright' if isinstance(m, int) else None), name='Cell %d' % (k + 1),
                  **kw)
        A(sl, X, 'rise', ids, 250 + k * 130)


def b_resp4(sl, s, X):
    groups = [conv(blk(s, i)) for i in (10, 11, 12, 14)]
    _grid(sl, s, X, head(blk(s, 2)), groups, [1, 2, 3, 4], 2, [20, 19, 18, 17, 16, 15, 14], d=0.74)


def b_grid6(sl, s, X):
    groups = [conv(blk(s, i)) for i in (23, 24, 25, 28, 26, 27)]
    _grid(sl, s, X, head(blk(s, 4)), groups, ('chart', 'cap', 'filesearch', 'monitor', 'book', 'megaphone'), 2,
          [18, 17, 16, 15, 14.5, 14, 13.5, 13], d=0.52, sizes_h=(26, 24, 22, 20), pad=0.22, gap=0.15, vpad=0.16)


def b_rights_text(sl, s, X):
    xr = 5.45
    f_right(sl, xr, ang=118)
    header(sl, X.module, X.progress)
    hp = head(blk(s, 2))
    lw = xr - MX - 0.55
    disc(sl, MX, TOP + 0.45, 0.95, 'bright', icon='shield', name='!!dot')
    hpt, hh = fit_b(hp, lw, 3.4, [36, 34, 32, 30, 28, 26, 24])
    hid = sl.text(MX, TOP + 1.8, lw, hh + 0.1, hp, hpt, bold=True, name='!!head')
    ps = conv(blk(s, 5), accent=BRIGHT)
    bx = xr + 0.65
    bw = W - MX - bx
    z0, z1 = 1.15 + 0.6, 7.0
    pt, th = fit_t(ps, bw, z1 - z0, [20, 19, 18, 17, 16, 15, 14.5, 14, 13.5])
    tid = sl.text(bx, z0 + (z1 - z0 - th) / 2, bw, th + 0.1, ps, pt, color=WHITE, name='Body')
    A(sl, X, 'rise', hid, 0)
    A(sl, X, 'rise', tid, 300)


def b_conclusion(sl, s, X):
    """Итог процедуры — в светлой карточке, оговорка — на тёмной сцене со знаком внимания."""
    p1, p2 = conv(blk(s, 11)), conv(blk(s, 15), accent=BRIGHT)
    d = 0.8
    tw = CW - 0.55 - d - 0.4 - 0.6
    for z in (21, 20, 19, 18, 17, 16, 15, 14):
        h1 = max(1.5, text_h(p1, z, tw - SAFE) + 0.8)
        h2 = text_h(p2, z, tw - SAFE)
        if TOP + h1 + 0.32 + 0.55 + h2 + 0.5 <= 7.1:
            break
    free = 7.1 - (TOP + h1 + 0.32 + 0.55 + h2 + 0.5)
    h1 += free * 0.45
    ys = TOP + h1 + 0.32
    f_stage(sl, ys, ang=95)
    header(sl, X.module, X.progress)
    ids = [soft(sl, MX, TOP, CW, h1, name='Card', r=0.45)]
    ids += disc(sl, MX + 0.55, TOP + (h1 - d) / 2, d, 'white', icon='filecheck', name='Card mark')
    ids.append(sl.text(MX + 0.55 + d + 0.4, TOP, tw, h1, p1, z, anchor='ctr', name='Card text'))
    A(sl, X, 'rise', ids, 0)
    zy = ys + (7.2 - ys - h2) / 2
    disc(sl, MX + 0.55, zy + (h2 - d) / 2, d, 'bright', num='!', name='!!dot')
    tid = sl.text(MX + 0.55 + d + 0.4, zy, tw, h2 + 0.1, p2, z, color=WHITE, name='Stage text')
    A(sl, X, 'rise', tid, 400)


def b_final(sl, s, X):
    f_hero(sl, ang=142)
    pw = 6.25 + 0.55
    pid = photo(sl, 'photo_cover', -0.55, 1.32, pw, H - 1.32 + 0.55, r=0.8, name='!!photo', fx=0.5)
    header(sl, X.module, 1.0)
    tx = 6.25 + 0.75
    w = W - MX - tx
    t = conv(blk(s, 2), emph=False, split_br=True)
    for r in t[0]['runs']:
        r['t'] = smart_case(r['t'])
    t[0]['pt'], t[0]['color'] = 22, BRIGHT
    pt = [z for z in (40, 38, 36, 34, 32, 30) if max_word(t[1:], z, True) <= w - SAFE][0]
    for p in t[1:]:
        p['pt'] = pt
    th = text_h(t, pt, w - SAFE, True, LNSP_H, 0.35)
    y = 1.6 + (5.3 - th - 0.55 - 0.78) / 2
    tid = sl.text(tx, y, w, th + 0.1, t, pt, bold=True, color=WHITE, ph='ctrTitle', name='Title', gap=0.35)
    btn = button(sl, tx + 1.6, y + th + 0.55, _first(conv(blk(s, 9))), click='end', w=3.2, h=0.78)
    A(sl, X, 'fly_l', pid, 0)
    A(sl, X, 'rise', tid, 250)
    A(sl, X, 'zoom', btn, 700)
    A(sl, X, 'pulse', btn, 1500)


BUILDERS = {
    1: b_cover, 2: b_lang(0), 3: b_lang(1), 4: b_lang(2), 5: b_nav, 6: b_cards3, 7: b_contents, 8: b_divider,
    9: b_dialog('L', False), 10: b_dialog('L', True), 11: b_timeline, 12: b_icons4, 13: b_def_stage,
    14: b_def_list, 15: b_twocols, 16: b_types, 17: b_def_right, 18: b_def_top, 19: b_def_left, 20: b_doc,
    21: b_list,
    23: b_divider, 24: b_callout, 26: b_dialog('R', False), 27: b_dialog('R', True), 28: b_steps_photo,
    29: b_steps, 30: b_dialog('L', False), 31: b_dialog('L', True), 32: b_ifthen, 33: b_doclist,
    34: b_statement('!', 'card'), 35: b_dialog('R', False), 36: b_dialog('R', True),
    37: b_build7(0), 38: b_build7(1), 39: b_build7(2), 40: b_build7(3), 41: b_build7(4), 42: b_build7(5),
    43: b_build7(6),
    44: b_tabs(('active', 'locked', 'locked')), 45: b_tabs(('hover', 'locked', 'locked')), 46: b_rights5,
    47: b_tabs(('done', 'active', 'locked'), {0: 46}), 48: b_tabs(('done', 'hover', 'locked'), {0: 46}),
    49: b_resp4,
    50: b_tabs(('done', 'done', 'active'), {0: 46, 1: 49}), 51: b_tabs(('done', 'done', 'hover'), {0: 46, 1: 49}),
    52: b_rights_text, 53: b_dialog('L', False), 54: b_dialog('L', True),
    55: b_build3(0), 56: b_build3(1), 57: b_build3(2), 58: b_build3(3), 59: b_conclusion, 60: b_grid6,
    61: b_statement('x', 'block'),
    62: b_divider, 63: b_build4(0), 64: b_build4(1), 65: b_build4(2), 66: b_build4(3), 67: b_build4(4),
    69: b_final,
}

# Пары «кнопка — состояние наведения»: второй слайд пары получает быстрый переход
HOVER_STATE = {3: 2, 4: 2, 10: 9, 27: 26, 31: 30, 36: 35, 45: 44, 48: 47, 51: 50, 54: 53}
HOVER_BASE = set(HOVER_STATE.values())
