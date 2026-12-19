"""Содержимое исходного курса → абзацы нового дизайна, плюс общие компоненты слайда
(тёмная градиентная форма, шапка, кнопки, карточки, маркеры)."""
import re

from ox import (BRIGHT, BG, CW, DARK, GREEN, H, LINE, MINT, MUTE, MX, NB, SOFT, W, WARN, WHITE, P, R, fit,
                max_word, n_lines, text_h, text_w, LH, LNSP, LNSP_H)

CORAL = 'FE4F51'            # акцентный цвет исходника — признак смыслового выделения

# Явные опечатки исходника (исправлены, перечислены в отчёте)
TYPOS = {
    'Конопки': 'Кнопки',
    'ИМЕЕЮТ': 'ИМЕЮТ',
    'должен включает': 'должен включать',
    'к контакту': 'к контракту',
    'был издан Приказа': 'был издан Приказ',
}
TYPO_HITS = {}
CASES = set()               # ЗАГЛАВНЫЕ строки исходника и их вид после перевода в обычный регистр

KB_URL = 'https://training.ipakyulibank.uz/knowledgebase/7b2a22ca-6672-11ee-a79b-a28465c99784'
AUTO_LINK = {'Bilimlar bazasi (ipakyulibank.uz)': KB_URL}
LINK_HITS = {}

# Имена собственные и аббревиатуры: возвращаем регистр после перевода ЗАГЛАВНЫХ заголовков в обычные
PROPER = [
    (r'\bбанк', 'Банк'), (r'\bаикб\b', 'АИКБ'), (r'\bcro\b', 'CRO'), (r'\bсша\b', 'США'), (r'\bес\b', 'ЕС'),
    (r'\bоон\b', 'ООН'), (r'\bpdf\b', 'PDF'), (r'\bположени', 'Положени'), (r'\bbank', 'Bank'),
    (r'\baitb\b', 'AITB'), (r'\baqsh\b', 'AQSh'), (r'\bbmt\b', 'BMT'), (r'\bnizom', 'Nizom'),
]


def norm(t):
    t = t.replace('\t', ' ').replace('\x0b', ' ')
    t = re.sub(r' {2,}', ' ', t)
    for a, b in TYPOS.items():
        if a in t:
            TYPO_HITS[a] = TYPO_HITS.get(a, 0) + 1
            t = t.replace(a, b)
    return t


def is_caps(text):
    letters = [ch for ch in text if ch.isalpha()]
    return len(letters) >= 2 and all(ch.isupper() for ch in letters)


def smart_case(text):
    """ЗАГЛАВНЫЙ ТЕКСТ → Обычный: первая буква предложения прописная, имена собственные сохранены."""
    out = list(text.lower())
    start = True
    for k, ch in enumerate(out):
        if ch.isalpha():
            if start:
                out[k] = ch.upper()
            start = False
        elif ch in '.!?/':
            start = True
    s = ''.join(out)
    for pat, rep in PROPER:
        s = re.sub(pat, lambda m: rep, s, flags=re.I)
    assert len(s) == len(text)
    return s


# Короткие слова, которые нельзя оставлять в конце строки: привязываем к следующему слову неразрывным пробелом
SHORT = set(('в во на с со к ко о об от до из за по у и а но не ни да для при под над без или про то что как '
             'их его её ее '
             'va bu u shu ham yo '
             'a an the of on for in to by').split())
ATTACH = {'же', 'ли', 'бы', 'б', 'ж'}          # частицы держатся за предыдущее слово
NB_HITS = [0]


def _short_tail(word):
    """Последнее слово абзаца — предлог или пара букв («…в соответствии с:»): одно на строке оно бы повисло."""
    w = word.strip('.,;:!?)»”"').lower()
    return bool(w) and w.isalpha() and (w in SHORT or len(w) <= 2)


def nbsp(t):
    """Обычный пробел → неразрывный: после предлога/союза/частицы, после числа и знака №,
    перед тире и частицами «же, ли, бы», внутри «и т.д.», перед коротким последним словом абзаца.
    Длина строки не меняется."""
    toks = re.split('( )', t)
    for i in range(1, len(toks) - 1, 2):
        prev, nxt = toks[i - 1], toks[i + 1]
        if not prev or not nxt:
            continue
        pw = prev.lstrip('«"“([').lower()
        tie = (pw in SHORT
               or bool(re.fullmatch(r'[№#]?\d[\d.,/%]*', prev.lstrip('(«')) and nxt[0].isalpha())
               or prev.endswith('№')
               or nxt[0] in '–—'
               or nxt.rstrip('.,;:!?)').lower() in ATTACH
               or (pw.endswith('т.') and nxt.lower()[:2] in ('д.', 'п.'))
               or (i + 1 == len(toks) - 1 and _short_tail(nxt)))
        if tie:
            toks[i] = NB
            NB_HITS[0] += 1
    return ''.join(toks)


def _merge(runs):
    out = []
    for r in runs:
        if out and (out[-1]['b'], out[-1]['c'], out[-1]['link']) == (r['b'], r['c'], r['link']):
            out[-1]['t'] += r['t']
        else:
            out.append(dict(r))
    if out:
        out[0]['t'] = out[0]['t'].lstrip(' :•·')
        out[-1]['t'] = out[-1]['t'].rstrip()
    return [r for r in out if r['t']]


def conv(block, accent=GREEN, emph=True, case=True, split_br=False, join=True):
    """Блок исходника → список абзацев. Жирное/цветное выделение внутри текста сохраняется как акцент,
    размеры, курсив и буквицы исходника не переносятся. split_br: одиночный перенос строки = новый абзац."""
    allr = [r for p in block['paras'] for r in p['runs'] if r['t'].strip()]
    total = sum(len(r['t']) for r in allr) or 1
    nb = sum(len(r['t']) for r in allr if r.get('b'))
    mixed_b = emph and 0 < nb < total
    mixed_c = emph and len({r.get('c') for r in allr}) > 1
    caps = case and is_caps(''.join(r['t'] for r in allr))
    paras = []
    for p in block['paras']:
        if not p['text'].strip():
            continue
        groups = [[]]
        for r in p['runs']:
            if split_br and r['t'] == ' ' and len(r) <= 2 and not r.get('b'):
                groups.append([])
                continue
            groups[-1].append(r)
        for g in groups:
            flags = [bool((mixed_b and r.get('b')) or (mixed_c and r.get('c') == CORAL)) for r in g]
            for k, r in enumerate(g):            # буквица: одиночная буква берёт стиль продолжения слова
                if len(r['t'].strip()) == 1 and r['t'].strip().isalpha():
                    nxt = g[k + 1] if k + 1 < len(g) else None
                    flags[k] = bool(nxt and not nxt['t'].startswith(' ') and flags[k + 1])
            runs = []
            for r, f in zip(g, flags):
                t = norm(r['t'])
                if not t:
                    continue
                link = r['link'].get('url') if r.get('link') else None
                hit = None if link else next((k for k in AUTO_LINK if k in t), None)
                if hit:
                    LINK_HITS[hit] = LINK_HITS.get(hit, 0) + 1
                    pre, post = t.split(hit, 1)
                    for tt, ll in ((pre, None), (hit, AUTO_LINK[hit]), (post, None)):
                        if tt:
                            runs.append(R(tt, b=True if f else None, c=accent if f else None, link=ll))
                    continue
                runs.append(R(t, b=True if f else None, c=accent if f else None, link=link or None))
            runs = _merge(runs)
            if not runs:
                continue
            bullet = bool(p['bullet'] or (block.get('ph') == 'body' and not p.get('nobu')))
            paras.append(P(runs, bullet=bullet))
    if join and not split_br:
        paras = _join(paras, join == 'all')
    if caps:                                     # регистр меняем после склейки, чтобы не было «… xizmat Ko’rsatadigan»
        for q in paras:
            src = ''.join(r['t'] for r in q['runs'])
            joined = smart_case(src)
            CASES.add((src, joined))
            pos = 0
            for r in q['runs']:
                r['t'] = joined[pos:pos + len(r['t'])]
                pos += len(r['t'])
    for q in paras:                              # короткие слова не остаются в конце строки
        src = ''.join(r['t'] for r in q['runs'])
        tied = nbsp(src)
        pos = 0
        for r in q['runs']:
            r['t'] = tied[pos:pos + len(r['t'])]
            pos += len(r['t'])
    return paras


JOINS = set()


def _join(paras, every=False):
    """В исходнике строки часто разорваны абзацем посреди предложения (ручная вёрстка под старую рамку).
    Такие куски склеиваем: предыдущий абзац без точки в конце + следующий со строчной буквы или скобки,
    либо предыдущий обрывается на запятой. every=True (заголовки) — любые куски без точки между ними."""
    out = []
    for p in paras:
        if out and not p['bullet'] and not out[-1]['bullet']:
            a, b = ''.join(r['t'] for r in out[-1]['runs']), ''.join(r['t'] for r in p['runs'])
            if a and b and a[-1] not in '.;:!?…' and (
                    every or b[0].islower() or a[-1] == ','
                    or (b[0] == '(' and a[-1] not in '»”"')):
                JOINS.add((a[-40:], b[:40]))
                runs = [dict(r) for r in out[-1]['runs']]
                nxt = [dict(r) for r in p['runs']]
                if runs[-1]['link']:
                    nxt[0]['t'] = ' ' + nxt[0]['t']
                else:
                    runs[-1]['t'] += ' '
                out[-1] = dict(out[-1], runs=_merge(runs + nxt))
                continue
        out.append(p)
    return out


def plain(block, **kw):
    return conv(block, emph=False, **kw)


def head(block, **kw):
    """Заголовок или подпись: без выделений, куски без точки склеены в одну фразу."""
    return conv(block, emph=False, join='all', **kw)


def blk(s, bid):
    for b in s['blocks']:
        if str(b['id']) == str(bid):
            return b
    raise KeyError('slide %s: no block %s' % (s['n'], bid))


def body(s):
    """Смысловые текстовые блоки слайда в порядке чтения (без шапки и значков-символов)."""
    out = [b for b in s['blocks'] if b['pos'][1] >= 0.4 and b['text'].strip()
           and b['text'].strip() not in ('“', '!', 'Х', 'X')]
    return sorted(out, key=lambda b: (round(b['pos'][1], 1), b['pos'][0]))


# ---------------- тёмная форма ----------------
FORM_STOPS = [(0, '0F2F27'), (50, '173F35'), (100, '1F7A46')]
TOP, BOT = 1.32, 6.92        # верх и низ зоны контента
HEAD_Y = 0.46
LOGO_W, LOGO_H = 1.378, 0.40
TRACK_W = 2.0
TRACK_X = W - MX - TRACK_W


def form(sl, x, y, w, h, r=0.6, ang=35, click=None, hover=None):
    """Главный объект курса: тёмно-зелёная градиентная форма. На каждом слайде она занимает новое место
    и меняет размер — переход «Трансформация» превращает одно состояние в другое."""
    sl.form_rect = (x, y, w, h)
    return sl.box(x, y, w, h, grad=(FORM_STOPS, ang), r=r, name='!!form', click=click, hover=hover)


def f_hero(sl, ang=35):
    return form(sl, -0.8, -0.8, W + 1.6, H + 1.6, r=0.8, ang=ang)


def f_left(sl, wl, ang=60):
    return form(sl, -0.8, 0.3, wl + 0.8, H - 0.6, r=0.6, ang=ang)


def f_right(sl, xr, ang=120, top=1.15):
    """Правая панель. top=None — во всю высоту (шкала прохождения оказывается на панели)."""
    if top is None:
        return form(sl, xr, 0.3, W - xr + 0.8, H - 0.6, r=0.6, ang=ang)
    return form(sl, xr, top, W - xr + 0.8, H - top + 0.8, r=0.7, ang=ang)


def f_top(sl, hb, ang=20):
    return form(sl, 0.3, -0.8, W - 0.6, hb + 0.8, r=0.6, ang=ang)


def f_stage(sl, ys, ang=90):
    return form(sl, 0.3, ys, W - 0.6, H - ys + 0.8, r=0.6, ang=ang)


def catcher(sl, hover):
    """Почти невидимая зона поверх фона и формы: уводит курсор с кнопки — возвращает обычное состояние."""
    sl.box(0, 0, W, H, fill=WHITE, alpha=1, name='Hover zone', hover=hover)


# ---------------- шапка ----------------
def header(sl, module, progress):
    """Логотип, название модуля простым текстом и шкала прохождения. Цвета подстраиваются под форму."""
    on_logo = sl.on_form(MX + LOGO_W / 2, HEAD_Y + LOGO_H / 2)
    sl.pic('logo_w' if on_logo else 'logo', MX, HEAD_Y, LOGO_W, LOGO_H, name='!!logo')
    if module:
        lw = text_w(module, 12, True) + 0.1
        lx = MX + LOGO_W + 0.34
        on_a, on_b = sl.on_form(lx, HEAD_Y + 0.2), sl.on_form(lx + lw, HEAD_Y + 0.2)
        if on_a and not on_b:                    # подпись не помещается на форме — уезжает правее неё
            lx = sl.form_rect[0] + sl.form_rect[2] + 0.45
            on_a = False
        elif on_b and not on_a:                  # форма справа перекрывает хвост подписи
            lw = sl.form_rect[0] - 0.3 - lx
        if progress is not None and lx + lw > TRACK_X - 0.2 and lx + lw - 0.1 > 0:
            print('ВНИМАНИЕ: слайд %d — подпись модуля упирается в шкалу' % sl.n)
        sl.text(lx, HEAD_Y, lw, LOGO_H, [P(module)], 12, bold=True, color=MINT if on_a else MUTE, anchor='ctr',
                name='!!module')
    if progress is not None:
        on = sl.on_form(TRACK_X + TRACK_W / 2, HEAD_Y + 0.2)
        y = HEAD_Y + LOGO_H / 2 - 0.035
        if on:
            sl.box(TRACK_X, y, TRACK_W, 0.07, fill=WHITE, alpha=22, r=0.035, name='!!progtrack')
        else:
            sl.box(TRACK_X, y, TRACK_W, 0.07, fill=LINE, r=0.035, name='!!progtrack')
        sl.box(TRACK_X, y, max(0.07, TRACK_W * progress), 0.07, fill=BRIGHT if on else GREEN, r=0.035,
               name='!!progfill')


# ---------------- компоненты ----------------
def heading(sl, paras, x=MX, y=TOP, w=CW, sizes=(32, 30, 28, 26, 24, 22), max_lines=2, name='!!head',
            color=DARK, algn='l'):
    pt = sizes[-1]
    for s in sizes:
        if sum(n_lines(p, s, w, True) for p in paras) <= max_lines:
            pt = s
            break
    h = text_h(paras, pt, w, True, LNSP_H)
    sid = sl.text(x, y, w, h + 0.1, paras, pt, bold=True, name=name, color=color, algn=algn)
    return y + h, sid


def side_heading(sl, paras, wl, sizes=(32, 30, 28, 26, 24, 22, 20), name='!!head', bottom=BOT - 0.3,
                 max_h=4.6):
    """Заголовок на левой тёмной форме: белый, прижат к низу."""
    w = wl - MX - 0.5
    sizes = [z for z in sizes if max_word(paras, z, True) <= w - 0.05] or [sizes[-1]]
    pt = fit(paras, w - 0.05, max_h, sizes, bold=True, lnsp=LNSP_H)
    h = text_h(paras, pt, w - 0.05, True, LNSP_H)
    return sl.text(MX, bottom - h - 0.05, w, h + 0.1, paras, pt, bold=True, color=WHITE, name=name)


def button(sl, cx, y, label, active=False, click=None, hover=None, name='!!dot', w=None, h=0.72, pt=16):
    """Кнопка-капсула: ярко-зелёная; состояние наведения — белая и крупнее."""
    w = w or max(2.7, text_w(label, pt, True) + 1.3)
    if active:
        w, h2 = w + 0.36, h + 0.12
        return sl.box(cx - w / 2, y - (h2 - h) / 2, w, h2, fill=WHITE, r=h2 / 2, name=name, shadow=30,
                      paras=[P(label)], pt=pt + 1, bold=True, color=DARK, algn='ctr', anchor='ctr',
                      click=click, hover=hover)
    return sl.box(cx - w / 2, y, w, h, fill=BRIGHT, r=h / 2, name=name, paras=[P(label)], pt=pt, bold=True,
                  color=DARK, algn='ctr', anchor='ctr', click=click, hover=hover)


def soft(sl, x, y, w, h, name=None, r=0.32, fill=SOFT, click=None, hover=None, alpha=None, shadow=False):
    return sl.box(x, y, w, h, fill=fill, alpha=alpha, r=r, name=name, click=click, hover=hover, shadow=shadow)


def disc(sl, x, y, d, style='bright', icon=None, num=None, name=None, click=None, hover=None):
    """Кружок-маркер: с номером или линейной иконкой. Возвращает id фигур."""
    fill, alpha, ic, col = {'bright': (BRIGHT, None, 'd', DARK), 'white': (WHITE, None, 'g', GREEN),
                            'ondark': (WHITE, 14, 'b', BRIGHT), 'dark': (DARK, None, 'b', WHITE),
                            'warn': (WARN, None, 'w', WHITE)}[style]
    ids = []
    if num is not None:
        ids.append(sl.box(x, y, d, d, fill=fill, alpha=alpha, r=d / 2, name=name, paras=[P(str(num))], pt=d * 31,
                          bold=True, color=col, algn='ctr', anchor='ctr', click=click, hover=hover))
        return ids
    ids.append(sl.box(x, y, d, d, fill=fill, alpha=alpha, r=d / 2, name=name, click=click, hover=hover))
    if icon:
        pad = d * 0.27
        ids.append(sl.pic('ic_%s_%s' % (icon, ic), x + pad, y + pad, d - 2 * pad, d - 2 * pad,
                          name=(name + ' icon') if name else None, click=click, hover=hover))
    return ids


def row(sl, x, y, w, h, paras, pt, num=None, icon=None, style='soft', name=None, d=0.56, pad=0.28, mk=None):
    """Строка: кружок слева, текст справа. style: soft — светлая карточка; form — текст поверх тёмной формы
    (саму форму рисует вызывающий); white — белая карточка. Возвращает id фигур для анимации."""
    ids = []
    on_dark = style == 'form'
    if style == 'soft':
        ids.append(soft(sl, x, y, w, h, name=name, r=min(0.32, h / 2)))
    elif style == 'white':
        ids.append(soft(sl, x, y, w, h, name=name, r=min(0.32, h / 2), fill=WHITE, shadow=10))
    tx = x + pad
    if num is not None or icon:
        mk = mk or ('bright' if on_dark else 'white')
        ids += disc(sl, x + pad, y + (h - d) / 2, d, mk, icon=icon, num=num, name=(name + ' mark') if name else None)
        tx = x + pad + d + 0.26
    ids.append(sl.text(tx, y, x + w - tx - pad, h, paras, pt, anchor='ctr', color=WHITE if on_dark else DARK,
                       name=(name + ' text') if name else None))
    return ids


def row_text_w(w, d=0.56, pad=0.28, marker=True):
    return w - pad - ((d + 0.26) if marker else 0) - pad


def recolor(paras, accent):
    """Меняет цвет смысловых выделений (для тёмной формы)."""
    out = []
    for p in paras:
        q = dict(p)
        q['runs'] = [dict(r, c=accent) if r['c'] and not r['link'] else dict(r) for r in p['runs']]
        out.append(q)
    return out


PHOTO_SIZE = {}


def photo(sl, key, x, y, w, h, r=0.4, name='!!photo', fx=0.5, fy=0.5, shadow=False):
    """Фото во весь блок с обрезкой по рамке (как object-fit: cover); fx, fy — центр интереса 0…1."""
    iw, ih = PHOTO_SIZE[key]
    ka, kb = w / h, iw / ih
    if kb > ka:                       # картинка шире рамки — режем бока
        cut = 1 - ka / kb
        l = min(max(fx - (1 - cut) / 2, 0), cut)
        crop = (l, 0, cut - l, 0)
    else:                             # выше — режем верх и низ
        cut = 1 - kb / ka
        t = min(max(fy - (1 - cut) / 2, 0), cut)
        crop = (0, t, 0, cut - t)
    return sl.pic(key, x, y, w, h, name=name, geom='roundRect', r=r, crop=crop, shadow=shadow)


__all__ = [n for n in dir() if not n.startswith('_')]
