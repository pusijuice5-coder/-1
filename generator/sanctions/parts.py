"""Содержимое исходного курса → абзацы нового дизайна, плюс общие компоненты слайда
(фон с градиентными пятнами, шапка, кнопки, карточки, плитки с иконками)."""
import re

from ox import (BRIGHT, CW, DARK, GREEN, H, MINT, MUTE, MX, TINT, W, WARN, WHITE, P, R, fit, n_lines,
                text_h, text_w, LH)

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


# ---------------- фон ----------------
GLOWS = [
    ((-2.6, -3.2, 8.6), (8.4, 2.6, 8.0), (3.0, 4.4, 6.0)),
    ((7.2, -3.6, 9.0), (-3.0, 2.2, 8.0), (9.6, 3.6, 6.4)),
    ((-3.2, 2.4, 9.0), (7.6, -3.2, 8.0), (4.0, -2.4, 6.0)),
    ((6.4, 2.2, 9.0), (-2.6, -3.0, 8.0), (-1.2, 4.2, 6.0)),
    ((2.4, -4.2, 9.0), (9.2, 3.0, 7.6), (-3.0, 1.6, 6.4)),
    ((8.6, -1.2, 8.6), (0.8, 3.6, 8.0), (-2.6, -2.6, 6.0)),
]


def bg(sl, k):
    """Три мягких градиентных пятна; от слайда к слайду они переезжают — основа «градиентной трансформации»."""
    g, t, d = GLOWS[k % len(GLOWS)]
    al = (46, 34, 60) if sl.dark else (30, 20, 9)
    for key, (x, y, s), a, nm in (('glow_d', d, al[2], '!!glowC'), ('glow_t', t, al[1], '!!glowB'),
                                  ('glow_g', g, al[0], '!!glowA')):
        sl.pic(key, x, y, s, s, name=nm, alpha=a)


def catcher(sl, hover):
    """Невидимая зона под карточками: уводит курсор с кнопки — возвращает обычное состояние."""
    sl.box(0, 0, W, H, fill=DARK if sl.dark else 'F9F9F9', alpha=1, name='Hover zone', hover=hover)


# ---------------- шапка ----------------
LOGO_W, LOGO_H = 1.378, 0.40
TRACK_X, TRACK_W = 10.33, 2.4


def header(sl, module, progress):
    sl.pic('logo_w' if sl.dark else 'logo', MX, 0.36, LOGO_W, LOGO_H, name='!!logo')
    if module:
        pw = text_w(module, 10.5, True) + 0.44
        if sl.dark:
            sl.box(MX + LOGO_W + 0.32, 0.37, pw, 0.38, fill=WHITE, alpha=10, r=0.19, name='!!modpill',
                   paras=[P(module)], pt=10.5, bold=True, color=WHITE, algn='ctr', anchor='ctr')
        else:
            sl.box(MX + LOGO_W + 0.32, 0.37, pw, 0.38, fill=WHITE, line='DAE4DC', lw=0.75, r=0.19,
                   name='!!modpill', paras=[P(module)], pt=10.5, bold=True, color=DARK, algn='ctr', anchor='ctr')
    if progress is not None:
        if sl.dark:
            sl.box(TRACK_X, 0.515, TRACK_W, 0.09, fill=WHITE, alpha=18, r=0.045, name='!!progtrack')
        else:
            sl.box(TRACK_X, 0.515, TRACK_W, 0.09, fill='DAE4DC', r=0.045, name='!!progtrack')
        sl.box(TRACK_X, 0.515, max(0.09, TRACK_W * progress), 0.09, fill=BRIGHT if sl.dark else GREEN,
               r=0.045, name='!!progfill')


# ---------------- компоненты ----------------
def heading(sl, paras, y=1.2, w=CW, sizes=(28, 26, 24, 22, 20), max_lines=2, name='!!head', algn='l',
            color=None, x=MX):
    pt = sizes[-1]
    for s in sizes:
        if sum(n_lines(p, s, w, True) for p in paras) <= max_lines:
            pt = s
            break
    h = text_h(paras, pt, w, True)
    sl.text(x, y, w, h + 0.08, paras, pt, bold=True, name=name, algn=algn, color=color)
    return y + h


def button(sl, cx, y, label, active=False, click=None, hover=None, name='!!btn', w=None, h=0.62, pt=15):
    w = w or max(2.5, text_w(label, pt, True) + 1.1)
    if active:
        w, h2 = w + 0.28, h + 0.08
        sl.box(cx - w / 2, y - (h2 - h) / 2, w, h2, fill=DARK, r=h2 / 2, name=name, shadow=22,
               paras=[P(label)], pt=pt, bold=True, color=WHITE, algn='ctr', anchor='ctr', click=click, hover=hover)
    else:
        sl.box(cx - w / 2, y, w, h, fill=BRIGHT, r=h / 2, name=name,
               paras=[P(label)], pt=pt, bold=True, color=DARK, algn='ctr', anchor='ctr', click=click, hover=hover)
    return w


def card(sl, x, y, w, h, style='white', name=None, r=0.24, click=None, hover=None):
    if style == 'white':
        return sl.box(x, y, w, h, fill=WHITE, r=r, name=name, shadow=not sl.dark and 8, click=click, hover=hover)
    if style == 'dark':
        return sl.box(x, y, w, h, fill=DARK, r=r, name=name, shadow=14, click=click, hover=hover)
    if style == 'tint':
        return sl.box(x, y, w, h, fill=TINT, r=r, name=name, click=click, hover=hover)
    if style == 'glass':
        return sl.box(x, y, w, h, fill=WHITE, alpha=9, line=WHITE, lalpha=22, lw=0.75, r=r, name=name,
                      click=click, hover=hover)
    if style == 'bright':
        return sl.box(x, y, w, h, fill=BRIGHT, r=r, name=name, click=click, hover=hover)
    raise ValueError(style)


def tile(sl, key, x, y, size=0.64, style='tint', name=None, click=None, hover=None):
    """Скруглённая плитка с линейной иконкой."""
    fill, alpha, ic = {'tint': (TINT, None, 'g'), 'ondark': (BRIGHT, 16, 'b'), 'bright': (BRIGHT, None, 'd'),
                       'dark': (DARK, None, 'b'), 'white': (WHITE, None, 'g'), 'warn': (WARN, None, 'w'),
                       'mute': (WHITE, 10, 'w')}[style]
    sl.box(x, y, size, size, fill=fill, alpha=alpha, r=size * 0.3, name=name, click=click, hover=hover)
    pad = size * 0.24
    sl.pic('ic_%s_%s' % (key, ic), x + pad, y + pad, size - 2 * pad, size - 2 * pad,
           name=(name + ' icon') if name else None, click=click, hover=hover)


def badge(sl, num, x, y, d=0.5, style='bright', name=None):
    fill, col = {'bright': (BRIGHT, DARK), 'dark': (DARK, WHITE), 'tint': (TINT, GREEN)}[style]
    sl.box(x, y, d, d, fill=fill, geom='ellipse', name=name, paras=[P(str(num))], pt=d * 30, bold=True,
           color=col, algn='ctr', anchor='ctr')


ART_SIZE = {}


def art(sl, key, x, y, bw, bh, name='!!art'):
    """Вписывает 3D-иллюстрацию в рамку, сохраняя пропорции."""
    iw, ih = ART_SIZE['art_' + key]
    k = min(bw / iw, bh / ih)
    w, h = iw * k, ih * k
    sl.pic('art_' + key, x + (bw - w) / 2, y + (bh - h) / 2, w, h, name=name)


def row(sl, x, y, w, h, paras, pt, icon=None, num=None, style='white', name=None, tsize=0.56):
    """Строка-карточка: значок слева, текст справа."""
    if style == 'ghost':       # место под пункт, который появится на следующих слайдах серии
        sl.box(x, y, w, h, fill=WHITE, alpha=38, line='C9D8CC', lw=0.75, dash='dash', r=min(0.22, h / 2), name=name)
        sl.box(x + 0.24, y + (h - tsize) / 2, tsize, tsize, fill=TINT, alpha=45, r=tsize * 0.3,
               name=(name + ' t') if name else None)
        return
    card(sl, x, y, w, h, style, name=name, r=min(0.22, h / 2))
    on_dark = style == 'dark'
    if num is not None:
        badge(sl, num, x + 0.24, y + (h - tsize) / 2, tsize, 'bright' if on_dark else 'tint',
              name=(name + ' n') if name else None)
    elif icon:
        tile(sl, icon, x + 0.24, y + (h - tsize) / 2, tsize, 'ondark' if on_dark else 'tint',
             name=(name + ' t') if name else None)
    tx = x + 0.24 + tsize + 0.24
    sl.text(tx, y, w - (tx - x) - 0.3, h, paras, pt, anchor='ctr', color=WHITE if on_dark else DARK,
            name=(name + ' text') if name else None)


def row_text_w(w, tsize=0.56):
    return w - 0.24 - tsize - 0.24 - 0.3


def recolor(paras, accent):
    """Меняет цвет смысловых выделений (для тёмных карточек)."""
    out = []
    for p in paras:
        q = dict(p)
        q['runs'] = [dict(r, c=accent) if r['c'] and not r['link'] else dict(r) for r in p['runs']]
        out.append(q)
    return out


__all__ = [n for n in dir() if not n.startswith('_')]
