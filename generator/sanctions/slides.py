"""Раскладки слайдов курса «Как уберечь Банк от санкций?» в фирменном стиле.

Содержимое (тексты, ссылки, порядок, логика переходов) берётся из исходного курса без изменений:
каждая функция b_* только раскладывает блоки исходного слайда по новой сетке.
Номера в BUILDERS — слайды русской ветки; узбекская ветка (70–134) зеркальна со сдвигом +65.
"""
import re

from ox import (BRIGHT, CW, DARK, GREEN, H, MINT, MUTE, MX, TINT, W, WARN, WHITE, P, R, fit, n_lines,
                ptext, text_h, text_w)
from parts import (art, badge, bg, blk, body, button, card, catcher, conv, head, header, heading, recolor, row,
                   row_text_w, tile)

BOTTOM = 6.88           # нижняя граница контента
OFF = 65                # сдвиг узбекской ветки


def _pt_for_rows(groups, widths, sizes, avail, min_h, pad, gap, extra=0.0):
    """Кегль, при котором стопка строк-карточек помещается в avail. Возвращает (pt, heights)."""
    for s in sizes:
        hs = [max(min_h, text_h(g, s, w) + pad) for g, w in zip(groups, widths)]
        if sum(hs) + gap * (len(hs) - 1) + extra <= avail:
            return s, hs
    s = sizes[-1]
    return s, [max(min_h, text_h(g, s, w) + pad) for g, w in zip(groups, widths)]


def _first(paras):
    return ptext(paras[0])


# ------------------------------------------------------------------ обложка, язык, навигация
def b_cover(sl, s, X):
    bg(sl, 0)
    sl.pic('logo_w', MX, 0.55, 1.79, 0.52, name='!!logo')
    art(sl, 'hero', 7.7, 0.95, 5.2, 5.8)
    pw = text_w(X.module, 12, True) + 0.5
    sl.box(MX, 1.68, pw, 0.44, fill=WHITE, alpha=10, r=0.22, name='!!modpill', paras=[P(X.module)], pt=12,
           bold=True, color=WHITE, algn='ctr', anchor='ctr')
    t = conv(blk(s, 5), emph=False, split_br=True)
    if len(t) > 1:
        t[1]['color'] = BRIGHT
    sl.text(MX, 2.42, 7.1, 2.05, t, 32, bold=True, ph='ctrTitle', name='Title', gap=0.3)
    label = _first(conv(blk(s, 6))).replace('/', ' / ')
    button(sl, MX + 1.65, 4.9, label, click='next', w=3.3)
    sl.pic('ic_clock_b', MX, 5.93, 0.3, 0.3, name='Clock')
    sl.text(MX + 0.44, 5.88, 6, 0.6, conv(blk(s, 8), emph=False), 12.5, color=MINT, gap=0.2, name='Duration')


def b_lang(state):
    def f(sl, s, X):
        bg(sl, 1)
        if state:
            catcher(sl, 'prev' if state == 1 else 2)   # со слайда 4 возвращаемся сразу к слайду 2
        header(sl, X.module, None)
        art(sl, 'lang', 5.37, 1.0, 2.6, 2.3)
        t = conv(blk(s, 4), emph=False, split_br=True)
        if len(t) > 1:
            t[1]['color'] = BRIGHT
        sl.text(1.6, 3.5, W - 3.2, 1.15, t, 28, bold=True, algn='ctr', ph='title', name='Title', gap=0.2)
        btns = sorted([b for b in body(s) if str(b['id']) != '4'], key=lambda b: b['pos'][0])
        spec = [(0, 4.45, 3 if state == 0 else None, 5 if state == 1 else None, state == 1),
                (1, 8.88, 4 if state == 0 else None, 70 if state == 2 else None, state == 2)]
        for k, cx, hov, clk, act in spec:
            label = _first(conv(btns[k]))
            if act:
                sl.box(cx - 2.07, 5.0, 4.14, 0.92, fill=BRIGHT, r=0.46, name='!!lang%d' % k, shadow=20,
                       paras=[P(label)], pt=17, bold=True, color=DARK, algn='ctr', anchor='ctr', click=clk)
            else:
                sl.box(cx - 1.95, 5.05, 3.9, 0.82, fill=WHITE, alpha=10, line=WHITE, lalpha=45, lw=1, r=0.41,
                       name='!!lang%d' % k, paras=[P(label)], pt=16, bold=True, color=WHITE, algn='ctr',
                       anchor='ctr', hover=hov)
    return f


def _chip(sl, x, y, label, icon, right=False):
    w = text_w(label, 12.5) + 0.98
    if right:
        x = x - w
    sl.box(x, y, w, 0.5, fill=WHITE, alpha=10, line=WHITE, lalpha=28, lw=0.75, r=0.25, name='Chip')
    ix = x + w - 0.42 if right else x + 0.18
    sl.pic('ic_%s_b' % icon, ix, y + 0.13, 0.24, 0.24, name='Chip icon')
    sl.text(x + (0.2 if right else 0.52), y, w - 0.72, 0.5, label, 12.5, color=WHITE, anchor='ctr', name='Chip text')


def b_nav(sl, s, X):
    bg(sl, 2)
    header(sl, X.module, 0.0)
    _chip(sl, MX, 1.02, _first(conv(blk(s, 22))), 'upleft')
    _chip(sl, W - MX, 1.02, _first(conv(blk(s, 24))), 'upright', right=True)
    _chip(sl, W - MX, 6.42, _first(conv(blk(s, 3))), 'downright', right=True)
    art(sl, 'compass', 1.5, 1.95, 3.9, 3.9)
    sl.text(5.9, 2.9, 6.6, 0.4, conv(blk(s, 27)), 17, bold=True, color=BRIGHT, name='Eyebrow')
    sl.text(5.9, 3.35, 6.8, 1.0, conv(blk(s, 28)), 46, bold=True, name='!!head')


# ------------------------------------------------------------------ вводные
def b_cards3(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 15))) + 0.4
    cw = (CW - 0.6) / 3
    ch = BOTTOM - y
    groups = [conv(blk(s, i)) for i in (19, 13, 6)]
    pt = min(fit(g, cw - 0.8, ch - 1.75, [18, 17, 16, 15, 14]) for g in groups)
    for k, (g, ic) in enumerate(zip(groups, ('cap', 'eye', 'trend'))):
        x = MX + k * (cw + 0.3)
        card(sl, x, y, cw, ch, 'white', name='!!c%d' % (k + 1))
        tile(sl, ic, x + 0.4, y + 0.4, 0.78, name='!!c%d t' % (k + 1))
        sl.text(x + 0.4, y + 1.5, cw - 0.8, ch - 1.7, g, pt, color=DARK, name='!!c%d text' % (k + 1))


def b_contents(sl, s, X):
    bg(sl, X.k)
    header(sl, None, X.progress)          # подпись шапки на этом слайде — и есть его заголовок
    y = heading(sl, [P(X.module)]) + 0.4
    cw = (CW - 0.6) / 3
    ch = min(BOTTOM - y, 4.45)
    y += (BOTTOM - y - ch) / 2
    for k, (ni, ti, ak) in enumerate(((20, 19, 'm1_book'), (18, 17, 'm2_folder'), (26, 25, 'm3_clipboard'))):
        x = MX + k * (cw + 0.3)
        card(sl, x, y, cw, ch, 'white', name='!!c%d' % (k + 1))
        art(sl, ak, x + cw - 2.35, y + 0.25, 2.1, 2.1, name='!!art' if k == 0 else 'Art %d' % (k + 1))
        sl.text(x + 0.4, y + 0.35, 1.6, 0.8, _first(conv(blk(s, ni))), 44, bold=True, color=GREEN,
                name='Num %d' % (k + 1))
        t = conv(blk(s, ti), emph=False, join=False)
        tp = fit(t[:1], cw - 0.8, 1.2, [22, 21, 20, 19, 18], bold=True)
        th = text_h(t[:1], tp, cw - 0.8, True)
        sl.text(x + 0.4, y + 2.6, cw - 0.8, th + 0.05, t[:1], tp, bold=True, color=DARK, name='Title %d' % (k + 1))
        sl.text(x + 0.4, y + 2.6 + th + 0.2, cw - 0.8, 0.9, t[1:], 15, color=MUTE, name='Sub %d' % (k + 1))


def b_divider(art_key):
    def f(sl, s, X):
        bg(sl, X.k)
        header(sl, X.module, X.progress)
        m = re.match(r'\s*(\d+)\.\s*(.*)', _first(conv(blk(s, 7), emph=False)))
        num, title = m.group(1), m.group(2)
        sl.text(MX, 1.72, 3.5, 1.5, num, 96, bold=True, color=BRIGHT, name='!!num')
        tp = fit([P(title)], 7.0, 1.55, [46, 42, 38, 34], bold=True)
        th = text_h([P(title)], tp, 7.0, True)
        sl.text(MX, 3.4, 7.0, th + 0.1, title, tp, bold=True, name='!!head')
        sl.text(MX, 3.4 + th + 0.28, 7.0, 0.5, conv(blk(s, 2), emph=False), 19, color=MINT, name='Sub')
        art(sl, art_key, 7.9, 1.25, 4.9, 5.3)
    return f


def b_dialog(art_key, active):
    """Карточка-переход с кнопкой: базовый слайд (наведение → следующий) и слайд-состояние (клик → дальше)."""
    def f(sl, s, X):
        bg(sl, X.k)
        if active:
            catcher(sl, 'prev')
        header(sl, X.module, X.progress)
        bs = body(s)
        text, label = conv(bs[0]), _first(conv(bs[1]))
        cw, cx = 9.0, W / 2
        tw = cw - 1.8
        pt = fit(text, tw, 2.7, [19, 18, 17, 16, 15])
        th = text_h(text, pt, tw)
        ch = 0.78 + th + 0.5 + 0.62 + 0.62
        cy = 1.3 + (5.5 - ch) / 2 + 0.1
        card(sl, cx - cw / 2, cy, cw, ch, 'white', name='!!c1', r=0.36)
        art(sl, art_key, cx - cw / 2 - 1.2, cy - 1.15, 2.15, 2.15)
        sl.text(cx - tw / 2, cy + 0.78, tw, th + 0.05, text, pt, algn='ctr', color=DARK, name='!!c1 text')
        button(sl, cx, cy + 0.78 + th + 0.5, label, active, click='next' if active else None,
               hover=None if active else 'next')
    return f


def b_timeline(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 57))) + 0.42
    items = sorted([b for b in body(s) if str(b['id']) != '57'], key=lambda b: b['pos'][0])
    cw = (CW - 0.9) / 4
    ch = BOTTOM - y
    groups = [conv(b) for b in items]
    pt = min(fit(g, cw - 0.6, ch - 2.85, [16, 15, 14.5, 14, 13.5, 13]) for g in groups)
    for k, (g, ak) in enumerate(zip(groups, ('h1_temple', 'h2_shield', 'h3_ship', 'h4_city'))):
        x = MX + k * (cw + 0.3)
        card(sl, x, y, cw, ch, 'white', name='!!c%d' % (k + 1))
        art(sl, ak, x + 0.4, y + 0.3, cw - 0.8, 2.05, name='!!art' if k == 0 else 'Art %d' % (k + 1))
        sl.text(x + 0.3, y + 2.65, cw - 0.6, ch - 2.8, g, pt, color=DARK, name='!!c%d text' % (k + 1))


def b_icons4(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 9))) + 0.55
    cw = (CW - 0.9) / 4
    groups = [conv(blk(s, i)) for i in (14, 20, 18, 7)]
    pt = min(fit(g, cw - 0.7, 1.9, [18, 17, 16, 15, 14]) for g in groups)
    ch = min(BOTTOM - y, 1.75 + max(text_h(g, pt, cw - 0.7) for g in groups) + 0.45)
    y += (BOTTOM - y - ch) / 2 - 0.1
    for k, (g, ic) in enumerate(zip(groups, ('users', 'landmark', 'truck', 'factory'))):
        x = MX + k * (cw + 0.3)
        card(sl, x, y, cw, ch, 'white', name='!!c%d' % (k + 1))
        tile(sl, ic, x + 0.35, y + 0.4, 0.92, name='!!c%d t' % (k + 1))
        sl.text(x + 0.35, y + 1.7, cw - 0.7, ch - 1.9, g, pt, color=DARK, name='!!c%d text' % (k + 1))


def b_def(art_key, lead_id, body_id):
    """Определение: вводная фраза + карточка с текстом, справа 3D-иллюстрация."""
    def f(sl, s, X):
        bg(sl, X.k)
        header(sl, X.module, X.progress)
        lw, y = 7.6, 1.25
        if lead_id:
            lp = conv(blk(s, lead_id), join='all')
            pt = fit(lp, lw, 1.7, [21, 20, 19, 18, 17], bold=True)
            h = text_h(lp, pt, lw, True)
            sl.text(MX, y, lw, h + 0.05, lp, pt, bold=True, name='!!head')
            y += h + 0.38
        bp = conv(blk(s, body_id))
        tw = lw - 0.9
        avail = BOTTOM - y
        pt = fit(bp, tw, avail - 0.7, [18, 17, 16, 15, 14.5, 14, 13.5, 13])
        ch = min(avail, text_h(bp, pt, tw) + 0.9)
        if not lead_id:
            y = 1.25 + (BOTTOM - 1.25 - ch) / 2
        card(sl, MX, y, lw, ch, 'white', name='!!c1')
        sl.text(MX + 0.45, y, tw, ch, bp, pt, anchor='ctr', color=DARK, name='!!c1 text')
        art(sl, art_key, 8.55, 1.45, 4.25, 5.1)
    return f


def b_twocols(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 21))) + 0.5
    gap = 1.0
    cw = (CW - gap) / 2
    descs = [conv(blk(s, i)) for i in (23, 17)]
    dp = min(fit(d, cw - 0.9, BOTTOM - y - 2.9, [18, 17, 16, 15, 14]) for d in descs)
    ch = min(BOTTOM - y, 2.3 + max(text_h(d, dp, cw - 0.9) for d in descs) + 0.6)
    y += (BOTTOM - y - ch) / 2 - 0.15
    for k, (li, di, ic, st) in enumerate(((20, 23, 'users', 'white'), (26, 17, 'user', 'dark'))):
        x = MX + k * (cw + gap)
        on = st == 'dark'
        card(sl, x, y, cw, ch, st, name='!!c%d' % (k + 1))
        tile(sl, ic, x + 0.45, y + 0.45, 0.9, 'ondark' if on else 'tint', name='!!c%d t' % (k + 1))
        sl.text(x + 0.45, y + 1.6, cw - 0.9, 0.5, conv(blk(s, li), emph=False), 24, bold=True,
                color=WHITE if on else DARK, name='Label %d' % (k + 1))
        d = conv(blk(s, di), accent=BRIGHT if on else GREEN)
        sl.text(x + 0.45, y + 2.3, cw - 0.9, ch - 2.5, d, dp, color=WHITE if on else DARK, name='Desc %d' % (k + 1))
    cx = MX + cw + gap / 2
    sl.box(cx - 0.42, y + ch / 2 - 0.42, 0.84, 0.84, fill=BRIGHT, geom='ellipse', name='Ban', shadow=18)
    sl.pic('ic_ban_d', cx - 0.21, y + ch / 2 - 0.21, 0.42, 0.42, name='Ban icon')


def b_types(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 10))) + 0.38
    lw = 2.85
    rx = MX + lw + 0.22
    rw = W - MX - rx
    tw = row_text_w(rw)
    groups = [conv(blk(s, i)) for i in (14, 3, 18)]
    pt, hs = _pt_for_rows(groups, [tw] * 3, [15, 14.5, 14, 13.5, 13, 12.5, 12], BOTTOM - y, 0.8, 0.36, 0.14,
                          extra=0.2)
    y1 = y
    y2 = y1 + hs[0] + 0.14
    y3 = y2 + hs[1] + 0.34
    for li, ya, hh, nm in ((11, y1, hs[0] + 0.14 + hs[1], '!!l1'), (12, y3, hs[2], '!!l2')):
        lab = head(blk(s, li))
        lp = fit(lab, lw - 0.5, hh - 0.2, [19, 18, 17, 16, 15, 14], bold=True)
        sl.box(MX, ya, lw, hh, fill=DARK, r=0.24, name=nm, paras=lab, pt=lp, bold=True, color=WHITE,
               anchor='ctr', ins=(0.28, 0.05, 0.2, 0.05))
    for g, ya, hh, ic, nm in ((groups[0], y1, hs[0], 'lock', '!!c1'), (groups[1], y2, hs[1], 'layers', '!!c2'),
                              (groups[2], y3, hs[2], 'gavel', '!!c3')):
        row(sl, rx, ya, rw, hh, g, pt, icon=ic, name=nm)


def b_doc(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    key = 'doc_uz' if X.lang == 'uz' else 'doc_ru'
    sl.box(7.75, 1.2, W - MX - 7.75, BOTTOM - 1.2, fill=TINT, r=0.3, name='!!c2')
    iw, ih = X.sizes[key]
    hh = BOTTOM - 1.2 - 0.6
    ww = hh * iw / ih
    sl.pic(key, 7.75 + (W - MX - 7.75 - ww) / 2, 1.5, ww, hh, name='!!art', shadow=True)
    t = conv(blk(s, 3))
    pt = fit(t, 6.6, 3.1, [25, 24, 22, 21, 20, 19, 18], bold=True)
    th = text_h(t, pt, 6.6, True)
    y = 1.2 + (BOTTOM - 1.2 - th - 1.15) / 2
    tile(sl, 'scroll', MX, y, 0.82)
    sl.text(MX, y + 1.1, 6.6, th + 0.05, t, pt, bold=True, name='!!head')


def b_list(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 3))) + 0.38
    items = [[dict(p, bullet=False)] for p in conv(blk(s, 15))]
    tw = row_text_w(CW, 0.5)
    pt, hs = _pt_for_rows(items, [tw] * len(items), [17, 16, 15, 14.5, 14, 13.5, 13], BOTTOM - y, 0.68, 0.3, 0.13)
    extra = min(0.25, (BOTTOM - y - sum(hs) - 0.13 * (len(hs) - 1)) / len(hs))
    for k, (g, hh) in enumerate(zip(items, hs)):
        row(sl, MX, y, CW, hh + extra, g, pt, icon='check', name='!!c%d' % (k + 1), tsize=0.5)
        y += hh + extra + 0.13


def b_callout(icon, style='bright', art_key=None, accent_last=False):
    def f(sl, s, X):
        bg(sl, X.k)
        header(sl, X.module, X.progress)
        text = conv(body(s)[0])
        if accent_last and len(text) > 1:
            text[-1]['color'] = GREEN
        if art_key:
            cw, cx = 7.7, MX + 0.35 + 7.7 / 2
            art(sl, art_key, 9.0, 1.6, 3.8, 4.7)
        else:
            cw, cx = 9.5, W / 2
        tw = cw - 1.5
        pt = fit(text, tw, 3.1, [21, 20, 19, 18, 17, 16, 15, 14], bold=accent_last)
        th = text_h(text, pt, tw, accent_last)
        ch = th + 1.45
        cy = 1.3 + (5.5 - ch) / 2 + 0.15
        card(sl, cx - cw / 2, cy, cw, ch, 'white', name='!!c1', r=0.36)
        sl.text(cx - tw / 2, cy + 0.8, tw, th + 0.05, text, pt, bold=accent_last, algn='ctr', color=DARK,
                name='!!c1 text')
        d = 0.98
        fill = WARN if style == 'warn' else BRIGHT
        sl.box(cx - cw / 2 - 0.34, cy - 0.44, d, d, fill=fill, geom='ellipse', name='!!mark', shadow=22)
        sl.pic('ic_%s_%s' % (icon, 'w' if style == 'warn' else 'd'), cx - cw / 2 - 0.34 + 0.25, cy - 0.44 + 0.25,
               d - 0.5, d - 0.5, name='!!mark icon')
    return f


# ------------------------------------------------------------------ процедуры
def b_steps_photo(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    lw = 4.35
    hp = head(blk(s, 3))
    pt = fit(hp, lw, 1.8, [22, 21, 20, 19, 18, 17], bold=True)
    hh = text_h(hp, pt, lw, True)
    sl.text(MX, 1.25, lw, hh + 0.05, hp, pt, bold=True, name='!!head')
    size = min(lw, BOTTOM - (1.25 + hh + 0.35))
    sl.pic('photo_office', MX, BOTTOM - size, size, size, name='!!art', geom='roundRect', r=0.32)
    rx = MX + lw + 0.4
    rw = W - MX - rx
    tw = row_text_w(rw, 0.52)
    groups = [conv(blk(s, i)) for i in (5, 25, 6, 7)]
    avail = BOTTOM - 1.25
    p2, hs = _pt_for_rows(groups, [tw] * 4, [15, 14.5, 14, 13.5, 13, 12.5, 12], avail, 0.82, 0.34, 0.14)
    extra = max(0.0, (avail - sum(hs) - 0.14 * 3) / 4)
    y = 1.25
    for k, (g, h0) in enumerate(zip(groups, hs)):
        row(sl, rx, y, rw, h0 + extra, g, p2, num=k + 1, name='!!c%d' % (k + 1), tsize=0.52)
        y += h0 + extra + 0.14


def b_steps(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 2)), sizes=(26, 24, 22, 20)) + 0.45
    groups = [conv(blk(s, i)) for i in (5, 25, 12)]
    tw = row_text_w(CW, 0.6)
    avail = BOTTOM - y
    pt, hs = _pt_for_rows(groups, [tw] * 3, [17, 16, 15, 14.5, 14], avail, 0.95, 0.44, 0.2)
    extra = min(0.3, max(0.0, (avail - sum(hs) - 0.4) / 3))
    y += (avail - sum(hs) - 3 * extra - 0.4) / 2
    for k, (g, h0) in enumerate(zip(groups, hs)):
        row(sl, MX, y, CW, h0 + extra, g, pt, num=k + 1, name='!!c%d' % (k + 1), tsize=0.6)
        y += h0 + extra + 0.2


def b_ifthen(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    cw = 8.0
    y = heading(sl, head(blk(s, 3)), w=cw) + 0.38
    p1, p2 = conv(blk(s, 5)), conv(blk(s, 10), accent=BRIGHT)
    tw = row_text_w(cw)
    avail = BOTTOM - y
    pt, hs = _pt_for_rows([p1, p2], [tw, tw], [16, 15, 14.5, 14, 13.5, 13, 12.5], avail, 0.9, 0.5, 0.66)
    y += (avail - sum(hs) - 0.66) / 2
    row(sl, MX, y, cw, hs[0], p1, pt, icon='info', name='!!c1')
    sl.box(MX + cw / 2 - 0.23, y + hs[0] + 0.1, 0.46, 0.46, fill=BRIGHT, geom='ellipse', name='Arrow')
    sl.pic('ic_down_d', MX + cw / 2 - 0.13, y + hs[0] + 0.2, 0.26, 0.26, name='Arrow icon')
    row(sl, MX, y + hs[0] + 0.66, cw, hs[1], p2, pt, icon='send', style='dark', name='!!c2')
    art(sl, 'building', 9.0, 1.6, 3.8, 4.8)


def b_doclist(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    ps = conv(blk(s, 3), emph=False, join=False)
    y = heading(sl, ps[:1]) + 0.35
    items = ps[1:]
    note = conv(blk(s, 7), accent=BRIGHT)
    tw, nw = CW - 0.9, row_text_w(CW)
    avail = BOTTOM - y
    for pt in (17, 16, 15, 14.5, 14, 13.5, 13, 12.5):
        h1 = text_h(items, pt, tw, gap=0.55) + 0.7
        h2 = max(0.9, text_h(note, pt, nw) + 0.44)
        if h1 + 0.24 + h2 <= avail:
            break
    y += (avail - h1 - 0.24 - h2) / 2
    card(sl, MX, y, CW, h1, 'white', name='!!c1')
    sl.text(MX + 0.45, y, tw, h1, items, pt, anchor='ctr', color=DARK, gap=0.55, name='!!c1 text')
    row(sl, MX, y + h1 + 0.24, CW, h2, note, pt, icon='alert', style='dark', name='!!c2')


def _seq_rows(X, first, last, pick, widths_fn, sizes, avail, min_h, pad, gap, extra=0.0):
    """Кегль и высоты строк считаются по финальному слайду серии, чтобы строки не прыгали от слайда к слайду."""
    final = X.c[last + X.off - 1]
    groups = [conv(b, emph=False) for b in pick(final)]
    return _pt_for_rows(groups, [widths_fn()] * len(groups), sizes, avail, min_h, pad, gap, extra)


B7_ICONS = ('filex', 'listx', 'packagex', 'percent', 'flag', 'workflow', 'globe')


def b_build7(k):
    """Семь оснований: на каждом слайде добавляется одно, текущее выделено тёмной карточкой."""
    def f(sl, s, X):
        bg(sl, 37)
        header(sl, X.module, X.progress)
        tw = row_text_w(CW, 0.46)
        pt, hs = _seq_rows(X, 37, 43, lambda fs: body(fs)[:7], lambda: tw, [14.5, 14, 13.5, 13, 12.5, 12, 11.5],
                           BOTTOM - 1.2, 0.62, 0.24, 0.1)
        items = body(s)[:k + 1]
        y = 1.2 + (BOTTOM - 1.2 - sum(hs) - 0.1 * 6) / 2
        for i in range(7):
            if i <= k:
                row(sl, MX, y, CW, hs[i], conv(items[i], emph=False), pt, icon=B7_ICONS[i],
                    style='dark' if i == k else 'white', name='!!r%d' % (i + 1), tsize=0.46)
            else:
                row(sl, MX, y, CW, hs[i], None, pt, style='ghost', name='!!r%d' % (i + 1), tsize=0.46)
            y += hs[i] + 0.1
    return f


def _pill(sl, cx, y, icon, kind, name, click=None, hover=None):
    w, h = 1.56, 0.62
    if kind == 'go':
        sl.box(cx - w / 2, y, w, h, fill=BRIGHT, r=h / 2, name=name, click=click, hover=hover)
        ic, al = 'd', None
    elif kind == 'go_hover':
        w, h, y = w + 0.24, h + 0.08, y - 0.04
        sl.box(cx - w / 2, y, w, h, fill=DARK, r=h / 2, name=name, shadow=24, click=click, hover=hover)
        ic, al = 'b', None
    elif kind == 'done':
        sl.box(cx - w / 2, y, w, h, fill=BRIGHT, alpha=16, line=BRIGHT, lw=1.25, r=h / 2, name=name,
               click=click, hover=hover)
        ic, al = 'b', None
    else:  # lock
        sl.box(cx - w / 2, y, w, h, fill=WHITE, alpha=9, r=h / 2, name=name)
        ic, al = 'w', 55
    sl.pic('ic_%s_%s' % (icon, ic), cx - 0.15, y + h / 2 - 0.15, 0.3, 0.3, name=name + ' icon', alpha=al,
           click=click, hover=hover)


def b_tabs(states, done=None):
    """Три раздела: active — можно открыть, hover — состояние наведения, done — пройден (клик = повтор),
    locked — ещё закрыт. done: {номер вкладки: слайд с содержимым}."""
    done = done or {}

    def f(sl, s, X):
        bg(sl, 44)
        if 'hover' in states:
            catcher(sl, 'prev')
        header(sl, X.module, X.progress)
        hp = head(body(s)[0])
        heading(sl, hp, y=1.4, w=10.6, x=(W - 10.6) / 2, sizes=(28, 26, 24, 22), algn='ctr')
        cw = (CW - 0.6) / 3
        cy, ch = 3.05, 3.3
        for k, (st, tid) in enumerate(zip(states, (24, 28, 32))):
            x = MX + k * (cw + 0.3)
            cx = x + cw / 2
            t = conv(blk(s, tid), emph=False)
            tp = fit(t, cw - 0.8, 1.45, [19, 18, 17, 16, 15], bold=True)
            nm = '!!tab%d' % (k + 1)
            if st in ('active', 'hover'):
                g = 0.08 if st == 'hover' else 0.0
                sl.box(x - g, cy - g, cw + 2 * g, ch + 2 * g, fill=WHITE, r=0.3, name=nm, shadow=26 if g else 12)
                col = DARK
            elif st == 'done':
                sl.box(x, cy, cw, ch, fill=WHITE, alpha=10, line=BRIGHT, lalpha=70, lw=1, r=0.3, name=nm)
                col = WHITE
            else:
                sl.box(x, cy, cw, ch, fill=WHITE, alpha=7, line=WHITE, lalpha=16, lw=0.75, r=0.3, name=nm)
                col = 'A9C2B5'
            sl.text(x + 0.4, cy + 0.45, cw - 0.8, 1.5, t, tp, bold=True, color=col, algn='ctr', anchor='ctr',
                    name=nm + ' title')
            py = cy + ch - 1.12
            if st == 'active':
                _pill(sl, cx, py, 'search', 'go', nm + ' btn', hover='next')
            elif st == 'hover':
                _pill(sl, cx, py, 'search', 'go_hover', nm + ' btn', click='next')
            elif st == 'done':
                _pill(sl, cx, py, 'check', 'done', nm + ' btn', click=done[k] + X.off)
            else:
                _pill(sl, cx, py, 'lock', 'lock', nm + ' btn')
    return f


def b_rights5(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    rw = CW
    y = heading(sl, head(blk(s, 2))) + 0.38
    groups = [conv(blk(s, i)) for i in (5, 14, 10, 16, 3)]
    tw = row_text_w(rw, 0.52)
    avail = BOTTOM - y
    pt, hs = _pt_for_rows(groups, [tw] * 5, [17, 16, 15, 14.5, 14, 13.5, 13], avail, 0.7, 0.32, 0.13)
    extra = min(0.22, max(0.0, (avail - sum(hs) - 0.52) / 5))
    for k, (g, h0) in enumerate(zip(groups, hs)):
        row(sl, MX, y, rw, h0 + extra, g, pt, num=k + 1, name='!!c%d' % (k + 1), tsize=0.52)
        y += h0 + extra + 0.13


def b_resp4(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 2))) + 0.4
    cw = (CW - 0.3) / 2
    ch = (BOTTOM - y - 0.3) / 2
    groups = [conv(blk(s, i)) for i in (10, 11, 12, 14)]
    tw = row_text_w(cw, 0.72)
    pt = min(fit(g, tw, ch - 0.4, [19, 18, 17, 16, 15, 14]) for g in groups)
    for k, g in enumerate(groups):
        row(sl, MX + (k % 2) * (cw + 0.3), y + (k // 2) * (ch + 0.3), cw, ch, g, pt, num=k + 1,
            name='!!c%d' % (k + 1), tsize=0.72)


def b_rights_text(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    cw = 7.95
    y = heading(sl, head(blk(s, 2)), w=cw) + 0.4
    ps = conv(blk(s, 5))
    tw = cw - 0.9
    pt = fit(ps, tw, BOTTOM - y - 1.7, [18, 17, 16, 15, 14.5, 14, 13.5])
    th = text_h(ps, pt, tw)
    ch = th + 1.7
    card(sl, MX, y, cw, ch, 'white', name='!!c1')
    tile(sl, 'shield', MX + 0.45, y + 0.42, 0.66, name='!!c1 t')
    sl.text(MX + 0.45, y + 1.3, tw, th + 0.05, ps, pt, color=DARK, name='!!c1 text')
    art(sl, 'magnifier', 9.0, 1.6, 3.8, 4.8)


B3_ICONS = ('filetext', 'send', 'filesearch')


def b_build3(k):
    """Три шага получения заключения; на последнем слайде серии — два подпункта третьего шага."""
    def f(sl, s, X):
        bg(sl, 55)
        header(sl, X.module, X.progress)
        final = X.c[58 + X.off - 1]
        if k < 3:                 # три крупных шага на весь слайд, следующие — пунктиром
            ts, gp = 0.72, 0.2
            tw = row_text_w(CW, ts)
            hh = (BOTTOM - 1.25 - 2 * gp) / 3
            groups = [conv(b, emph=False) for b in body(final)[:3]]
            pt = min(fit(g, tw, hh - 0.4, [20, 19, 18, 17, 16, 15]) for g in groups)
            y = 1.25
            for i in range(3):
                if i <= k:
                    row(sl, MX, y, CW, hh, conv(body(s)[i], emph=False), pt, icon=B3_ICONS[i],
                        style='dark' if i == k else 'white', name='!!r%d' % (i + 1), tsize=ts)
                else:
                    row(sl, MX, y, CW, hh, None, pt, style='ghost', name='!!r%d' % (i + 1), tsize=ts)
                y += hh + gp
            return
        tw = row_text_w(CW, 0.56)
        pt, hs = _seq_rows(X, 58, 58, lambda fs: body(fs)[:3], lambda: tw, [16, 15, 14.5, 14, 13.5, 13],
                           3.3, 0.84, 0.36, 0.14)
        rows = body(s)[:3]
        y = 1.25
        for i, b in enumerate(rows):
            row(sl, MX, y, CW, hs[i], conv(b, emph=False), pt, icon=B3_ICONS[i],
                style='white', name='!!r%d' % (i + 1))
            y += hs[i] + 0.14
        if k == 3:
            subs = body(s)[3:5]
            cw = (CW - 0.3) / 2
            y2 = y + 0.42
            ch = BOTTOM - y2
            groups = [conv(b, emph=False) for b in subs]
            sp = min(fit(g, row_text_w(cw), ch - 0.4, [15, 14.5, 14, 13.5, 13, 12.5, 12]) for g in groups)
            for i, (g, ic) in enumerate(zip(groups, ('search', 'news'))):
                x = MX + i * (cw + 0.3)
                sl.box(x + cw / 2 - 0.2, y - 0.02, 0.4, 0.4, fill=BRIGHT, geom='ellipse', name='Down %d' % (i + 1))
                sl.pic('ic_down_d', x + cw / 2 - 0.11, y + 0.07, 0.22, 0.22, name='Down %d icon' % (i + 1))
                row(sl, x, y2, cw, ch, g, sp, icon=ic, style='dark', name='!!s%d' % (i + 1))
    return f


def b_conclusion(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    p1, p2 = conv(blk(s, 11)), conv(blk(s, 15), accent=BRIGHT)
    tw = row_text_w(CW, 0.64)
    avail = BOTTOM - 1.3
    pt, hs = _pt_for_rows([p1, p2], [tw, tw], [19, 18, 17, 16, 15, 14], avail, 1.2, 0.7, 0.3)
    y = 1.3 + (avail - sum(hs) - 0.3) / 2
    row(sl, MX, y, CW, hs[0], p1, pt, icon='filecheck', name='!!c1', tsize=0.64)
    row(sl, MX, y + hs[0] + 0.3, CW, hs[1], p2, pt, icon='alert', style='dark', name='!!c2', tsize=0.64)


def b_grid6(sl, s, X):
    bg(sl, X.k)
    header(sl, X.module, X.progress)
    y = heading(sl, head(blk(s, 4)), sizes=(26, 24, 22, 20)) + 0.38
    cw = (CW - 0.3) / 2
    ch = (BOTTOM - y - 0.36) / 3
    groups = [conv(blk(s, i)) for i in (23, 24, 25, 28, 26, 27)]
    tw = row_text_w(cw, 0.6)
    pt = min(fit(g, tw, ch - 0.3, [16, 15, 14.5, 14, 13.5, 13]) for g in groups)
    for k, (g, ic) in enumerate(zip(groups, ('chart', 'cap', 'filesearch', 'monitor', 'book', 'megaphone'))):
        row(sl, MX + (k % 2) * (cw + 0.3), y + (k // 2) * (ch + 0.18), cw, ch, g, pt, icon=ic,
            name='!!c%d' % (k + 1), tsize=0.6)


B4_ICONS = ('calendar', 'usercheck', 'folder', 'briefcase')


def b_build4(k):
    """Первичный инструктаж: четыре положения появляются по одному, на последнем слайде — ссылка и приказ."""
    def f(sl, s, X):
        bg(sl, 63)
        header(sl, X.module, X.progress)
        final = X.c[67 + X.off - 1]
        if k < 4:                 # четыре крупных пункта на весь слайд, следующие — пунктиром
            ts, gp = 0.64, 0.16
            tw = row_text_w(CW, ts)
            hh = (BOTTOM - 1.2 - 3 * gp) / 4
            groups = [conv(b, emph=False) for b in body(final)[:4]]
            pt = min(fit(g, tw, hh - 0.34, [18, 17, 16, 15, 14]) for g in groups)
            y = 1.2
            for i in range(4):
                if i <= k:
                    row(sl, MX, y, CW, hh, conv(body(s)[i], emph=False), pt, icon=B4_ICONS[i],
                        style='dark' if i == k else 'white', name='!!r%d' % (i + 1), tsize=ts)
                else:
                    row(sl, MX, y, CW, hh, None, pt, style='ghost', name='!!r%d' % (i + 1), tsize=ts)
                y += hh + gp
            return
        tw = row_text_w(CW, 0.52)
        note = conv(body(final)[4], emph=False)
        nw = row_text_w(CW, 0.46)
        for pt in (15, 14.5, 14, 13.5, 13, 12.5, 12, 11.5):
            npt = min(pt, 13)
            nh = max(0.7, text_h(note, npt, nw, gap=0.3) + 0.3)
            hs = [max(0.74, text_h(conv(b, emph=False), pt, tw) + 0.3) for b in body(final)[:4]]
            if sum(hs) + 0.12 * 3 + 0.2 + nh <= BOTTOM - 1.2:
                break
        y = 1.2
        for i, b in enumerate(body(s)[:4]):
            row(sl, MX, y, CW, hs[i], conv(b, emph=False), pt, icon=B4_ICONS[i],
                style='white', name='!!r%d' % (i + 1), tsize=0.52)
            y += hs[i] + 0.12
        if k == 4:
            y += 0.08
            card(sl, MX, y, CW, nh, 'tint', name='!!note', r=0.2)
            tile(sl, 'info', MX + 0.27, y + (nh - 0.46) / 2, 0.46, 'white', name='!!note t')
            sl.text(MX + 0.97, y, nw, nh, conv(body(s)[4], emph=False), npt, anchor='ctr', color=DARK, gap=0.3,
                    name='!!note text')
    return f


def b_final(sl, s, X):
    bg(sl, 0)
    header(sl, X.module, 1.0)
    art(sl, 'trophy', 8.0, 1.2, 4.7, 5.4)
    t = conv(blk(s, 2), emph=False, split_br=True)
    t[0]['pt'], t[0]['color'] = 20, BRIGHT
    for p in t[1:]:
        p['pt'] = 38
    th = text_h(t, 38, 7.2, True, gap=0.3)
    y = 1.2 + (H - 1.2 - 0.5 - th - 0.55 - 0.62) / 2
    sl.text(MX, y, 7.2, th + 0.1, t, 38, bold=True, ph='ctrTitle', name='Title', gap=0.3)
    button(sl, MX + 1.5, y + th + 0.55, _first(conv(blk(s, 9))), click='end', w=3.0)


BUILDERS = {
    1: (b_cover, 'dark'), 2: (b_lang(0), 'dark'), 3: (b_lang(1), 'dark'), 4: (b_lang(2), 'dark'),
    5: (b_nav, 'dark'), 6: (b_cards3, 'light'), 7: (b_contents, 'light'), 8: (b_divider('m1_book'), 'dark'),
    9: (b_dialog('m1_book', False), 'dark'), 10: (b_dialog('m1_book', True), 'dark'),
    11: (b_timeline, 'light'), 12: (b_icons4, 'light'), 13: (b_def('globe_lock', 9, 3), 'light'),
    14: (b_def('list_ban', None, 3), 'light'), 15: (b_twocols, 'light'), 16: (b_types, 'light'),
    17: (b_def('embargo', 9, 3), 'light'), 18: (b_def('risk', None, 13), 'light'),
    19: (b_def('scale', None, 13), 'light'), 20: (b_doc, 'light'), 21: (b_list, 'light'),
    23: (b_divider('m2_folder'), 'dark'), 24: (b_callout('clock', accent_last=True), 'dark'),
    26: (b_dialog('person', False), 'dark'), 27: (b_dialog('person', True), 'dark'),
    28: (b_steps_photo, 'light'), 29: (b_steps, 'light'),
    30: (b_dialog('building', False), 'dark'), 31: (b_dialog('building', True), 'dark'),
    32: (b_ifthen, 'light'), 33: (b_doclist, 'light'), 34: (b_callout('mail'), 'dark'),
    35: (b_dialog('stop', False), 'dark'), 36: (b_dialog('stop', True), 'dark'),
    37: (b_build7(0), 'light'), 38: (b_build7(1), 'light'), 39: (b_build7(2), 'light'),
    40: (b_build7(3), 'light'), 41: (b_build7(4), 'light'), 42: (b_build7(5), 'light'),
    43: (b_build7(6), 'light'),
    44: (b_tabs(('active', 'locked', 'locked')), 'dark'), 45: (b_tabs(('hover', 'locked', 'locked')), 'dark'),
    46: (b_rights5, 'light'),
    47: (b_tabs(('done', 'active', 'locked'), {0: 46}), 'dark'),
    48: (b_tabs(('done', 'hover', 'locked'), {0: 46}), 'dark'),
    49: (b_resp4, 'light'),
    50: (b_tabs(('done', 'done', 'active'), {0: 46, 1: 49}), 'dark'),
    51: (b_tabs(('done', 'done', 'hover'), {0: 46, 1: 49}), 'dark'),
    52: (b_rights_text, 'light'),
    53: (b_dialog('handshake', False), 'dark'), 54: (b_dialog('handshake', True), 'dark'),
    55: (b_build3(0), 'light'), 56: (b_build3(1), 'light'), 57: (b_build3(2), 'light'), 58: (b_build3(3), 'light'),
    59: (b_conclusion, 'light'), 60: (b_grid6, 'light'), 61: (b_callout('x', 'warn', 'stop'), 'dark'),
    62: (b_divider('m3_clipboard'), 'dark'),
    63: (b_build4(0), 'light'), 64: (b_build4(1), 'light'), 65: (b_build4(2), 'light'),
    66: (b_build4(3), 'light'), 67: (b_build4(4), 'light'),
    69: (b_final, 'dark'),
}

# Пары «кнопка — состояние наведения»: второй слайд пары наследует фон первого и получает быстрый переход
HOVER_STATE = {3: 2, 4: 2, 10: 9, 27: 26, 31: 30, 36: 35, 45: 44, 48: 47, 51: 50, 54: 53}
HOVER_BASE = set(HOVER_STATE.values())
