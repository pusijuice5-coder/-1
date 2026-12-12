# -*- coding: utf-8 -*-
"""Карточки и памятки тренинга: содержание (JSON) -> листы А4 в HTML для печати в PDF.

    python3 cards.py <content_dir> <out_dir> [--final]

Содержание лежит в <content_dir>/*.json: {"group": "...", "cards": [карточка, ...]}.
Состав файлов для печати и раскладка по листам — в <content_dir>/files.json:
    {"files": [{"file": имя PDF, "title": ..., "layout": a6 | a7 | a5 | a4, "dir": папка комплекта,
                "grow": до какого масштаба текст растёт, "uniform": один масштаб на часть,
                "parts": [{"mode": "same" | "seq", "cards": ["группа:код", "группа:*", "группа:начало*"]}]}]}
    same — лист из одинаковых карточек (тираж), seq — карточки подряд (набор); каждая часть начинается с нового листа.
На каждый файл пишется <out_dir>/<имя>.html и общий <out_dir>/manifest.json:
его читают cards_render.js (HTML -> PDF) и cards_check.py (сверка PDF с содержанием).

Карточка:
    id      — уникальный код, печатается в углу (по нему наборы собирают после резки);
    band    — подпись в цветной полосе (вид карточки);
    title, lead — заголовок и строка под ним;
    level   — 1..3: уровень трудности, рисуется точками;
    blocks  — список блоков (см. BLOCKS);
    foot    — строка внизу; example: true — плашка «пример, замените своими»;
    gate    — красная строка «черновик до согласования»: при --final не печатается;
    back    — оборот: такая же карточка без id (код берётся с лица);
    tone    — цвет полосы: dark | main | urgent | warn | ok.
Текст: **полужирный**; поля в квадратных скобках подсвечиваются.
"""
import html
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decklib import typo  # noqa: E402

PAL = dict(dark='0B3C49', main='0F7F8C', light='E6F0F2', soft='C9E1E5', muted='4C6770', text='1D2B30', rule='9FB6BC',
           bright='5FE0D0', red='F0323C', redTint='FDE8E9', yellowTint='FFF6D9', yellow='E0A800', greenTint='E3F6EA',
           green='2AA35C')

EXAMPLE = 'пример, замените своими'
FOOT = 'Стресс-менеджмент: тренинг навыков'

# раскладки листа А4: имя -> (столбцов, строк, ширина ячейки мм, высота ячейки мм, книжный ли лист)
LAYOUTS = {
    'a6': (2, 2, 105.0, 148.5, True),       # 4 карточки А6 на листе
    'a7': (2, 4, 105.0, 74.25, True),       # 8 карточек А7 (альбомных) на листе
    'a5': (1, 2, 210.0, 148.5, True),       # 2 листа А5 (альбомных) на листе
    'a4': (1, 1, 210.0, 297.0, True),       # лист целиком
}

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts')

CSS = """
@font-face { font-family: 'InterCard'; font-weight: 400; src: url('file://%(fonts)s/Inter-Regular.ttf') format('truetype'); }
@font-face { font-family: 'InterCard'; font-weight: 700; src: url('file://%(fonts)s/Inter-Bold.ttf') format('truetype'); }
@page { size: 210mm 297mm; margin: 0; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; }
body { font-family: 'InterCard', 'Inter', sans-serif; color: #%(text)s; font-size: 10pt; line-height: 1.3; }
.page { width: 210mm; height: 297mm; position: relative; display: grid; break-after: page; overflow: hidden; }
.page.a6 { grid-template-columns: repeat(2, 105mm); grid-template-rows: repeat(2, 148.5mm); }
.page.a7 { grid-template-columns: repeat(2, 105mm); grid-template-rows: repeat(4, 74.25mm); }
.page.a5 { grid-template-columns: 210mm; grid-template-rows: repeat(2, 148.5mm); }
.page.a4 { grid-template-columns: 210mm; grid-template-rows: 297mm; }
.slot { padding: 6mm; overflow: hidden; }
.a7 .slot { padding: 5mm; }
.a5 .slot { padding: 8mm 10mm; }
.a4 .slot { padding: 12mm 14mm; }
.cut { position: absolute; z-index: 5; }
.cut.v { top: 0; bottom: 0; width: 0; border-left: 0.2mm dashed #%(rule)s; }
.cut.h { left: 0; right: 0; height: 0; border-top: 0.2mm dashed #%(rule)s; }
.card { --k: 1; height: 100%%; display: flex; flex-direction: column; border: 0.3mm solid #%(rule)s; border-radius: 3mm;
        overflow: hidden; background: #fff; }
.band { flex: none; display: flex; justify-content: space-between; align-items: center; gap: 3mm; padding: 2mm 4.5mm;
        background: #%(dark)s; color: #fff; font-weight: 700; font-size: 7pt; letter-spacing: .05em; }
.band .code { flex: none; font-size: 7pt; letter-spacing: 0; padding: .3mm 1.6mm; border-radius: 1.2mm;
              background: rgba(255,255,255,.18); }
.card.tone-main .band { background: #%(main)s; }
.card.tone-urgent .band { background: #%(red)s; }
.card.tone-warn .band { background: #%(yellow)s; color: #%(text)s; }
.card.tone-warn .band .code { background: rgba(0,0,0,.1); }
.card.tone-ok .band { background: #%(green)s; }
.body { flex: 1 1 auto; min-height: 0; overflow: hidden; padding: 4mm 5mm 1.5mm; font-size: calc(var(--k) * 9.6pt);
        display: flex; flex-direction: column; }
.a7 .body { padding: 3mm 4.5mm 1mm; }
.a5 .body { padding: 5mm 7mm 2mm; font-size: calc(var(--k) * 10pt); }
.a4 .body { padding: 7mm 9mm 3mm; font-size: calc(var(--k) * 10.5pt); }
.body.center { justify-content: center; }
.foot { flex: none; display: flex; justify-content: space-between; align-items: flex-end; gap: 3mm;
        padding: 0 5mm 2.2mm; font-size: 6.2pt; color: #%(muted)s; }
.a7 .foot { padding: 0 4.5mm 1.8mm; }
.foot .ex { flex: none; padding: .3mm 1.6mm; border-radius: 1.2mm; background: #%(yellowTint)s; color: #%(text)s;
            border: 0.2mm solid #%(yellow)s; }
.gate { flex: none; margin: 0 5mm 1.5mm; padding: .8mm 2mm; border-radius: 1.2mm; background: #%(redTint)s;
        color: #%(red)s; font-size: 6.4pt; font-weight: 700; }
h1 { margin: 0 0 .17em; font-size: 1.75em; line-height: 1.12; font-weight: 700; color: #%(dark)s; }
.a7 h1 { font-size: 1.25em; }
.lead { margin: 0 0 .65em; color: #%(muted)s; font-size: .98em; }
.level { margin: 0 0 .55em; font-size: .86em; font-weight: 700; color: #%(main)s; display: flex; align-items: center; gap: .55em; }
.level i { display: inline-block; width: .82em; height: .82em; border-radius: 50%%; border: 0.3mm solid #%(main)s; }
.level i.on { background: #%(main)s; }
p { margin: 0 0 .53em; }
.h { margin: .43em 0 .43em; font-size: .82em; font-weight: 700; letter-spacing: .04em; color: #%(main)s; }
ul, ol { margin: 0 0 .53em; padding: 0; list-style: none; }
ul li { position: relative; padding-left: 1.06em; margin-bottom: .27em; }
ul li::before { content: ''; position: absolute; left: .18em; top: .5em; width: .38em; height: .38em; border-radius: 50%%;
                background: #%(main)s; }
ol.steps { counter-reset: n; }
ol.steps li { counter-increment: n; position: relative; padding-left: 2.2em; margin-bottom: .44em; min-height: 1.6em; }
ol.steps li::before { content: counter(n); position: absolute; left: 0; top: -.07em; width: 1.8em; height: 1.8em;
                      border-radius: 50%%; background: #%(main)s; color: #fff; font-weight: 700; font-size: .86em;
                      display: flex; align-items: center; justify-content: center; }
ol.steps li b.sh { display: block; color: #%(dark)s; }
ol.steps li span.sd { display: block; color: #%(text)s; font-size: .93em; }
ol.say { counter-reset: n; }
ol.say li { counter-increment: n; position: relative; margin-bottom: .38em; padding: .32em .65em .32em 2.05em;
            background: #%(light)s; border-radius: 1.6mm; }
ol.say li::before { content: counter(n); position: absolute; left: .65em; top: .32em; font-weight: 700; color: #%(main)s; }
.box { margin: 0 0 .53em; padding: .47em .77em; border-radius: 1.6mm; background: #%(light)s; border-left: 0.9mm solid #%(main)s; }
.box.warn { background: #%(yellowTint)s; border-left-color: #%(yellow)s; }
.box.urgent { background: #%(redTint)s; border-left-color: #%(red)s; }
.box.ok { background: #%(greenTint)s; border-left-color: #%(green)s; }
.box.plain { background: none; border: 0.3mm solid #%(soft)s; border-left: 0.9mm solid #%(main)s; }
.box .bt { font-weight: 700; color: #%(dark)s; margin-bottom: .18em; }
.box p { margin: 0 0 .24em; }
.box p:last-child { margin-bottom: 0; }
.quote { margin: .17em 0 .55em; padding: .5em .83em; border-radius: 1.6mm; background: #%(dark)s; color: #fff; font-weight: 700;
         font-size: 1.06em; line-height: 1.25; }
.big { margin: 0; text-align: center; font-weight: 700; font-size: 2.05em; line-height: 1.16; color: #%(dark)s; }
.a6 .big { font-size: 1.6em; }
table.kv { width: 100%%; border-collapse: collapse; margin: 0 0 .53em; }
table.kv td { vertical-align: top; padding: .3em .41em; border-top: 0.2mm solid #%(soft)s; }
table.kv tr:first-child td { border-top: none; }
table.kv td.k { width: var(--kw, 34%%); font-weight: 700; color: #%(dark)s; }
table.kv.grid td { border: 0.25mm solid #%(rule)s; }
table.kv i.cb { display: inline-block; width: .95em; height: .95em; margin: 0 .47em -.12em 0; border: 0.3mm solid #%(main)s;
                border-radius: .6mm; background: #fff; }
table.kv.head tr:first-child td { font-size: .82em; font-weight: 700; color: #%(main)s; letter-spacing: .03em;
                                  border-bottom: 0.3mm solid #%(main)s; }
table.kv.wide td.k { width: var(--kw, 50%%); }
ul.checks li { padding-left: 1.77em; margin-bottom: .41em; }
ul.checks li::before { left: 0; top: .12em; width: 1em; height: 1em; border-radius: .6mm; background: #fff;
                       border: 0.3mm solid #%(main)s; }
.lines { margin: 0 0 .53em; }
.lines .ll { font-size: .86em; color: #%(muted)s; margin-bottom: .1em; }
.lines .ln { height: 6.6mm; border-bottom: 0.25mm solid #%(rule)s; }
.fields { margin: 0 0 .53em; }
.fields .fr { display: flex; align-items: flex-end; gap: 2mm; min-height: 7.4mm; margin-bottom: .8mm; }
.fields .fl { flex: none; max-width: 62%%; font-weight: 700; color: #%(dark)s; }
.fields .fv { flex: 1; border-bottom: 0.25mm solid #%(rule)s; height: 5.6mm; }
.scale { display: flex; gap: 1mm; margin: .17em 0 .6em; }
.scale span { flex: 1; text-align: center; padding: .32em 0; border: 0.3mm solid #%(rule)s; border-radius: 1.2mm;
              font-weight: 700; color: #%(dark)s; font-size: .92em; }
.cols { display: flex; gap: .9em; margin: 0 0 .53em; }
.cols > div { flex: 1; min-width: 0; }
.nb { white-space: nowrap; }
.fld { background: #%(yellowTint)s; border-bottom: 0.25mm dotted #%(yellow)s; padding: 0 .5mm; }
.fld.fp { padding-right: 0; }
.small { font-size: .86em; color: #%(muted)s; }
.spacer { flex: 1; }
""" % dict(PAL, fonts=FONTS)


def esc(s):
    """Типографика + экранирование; **полужирный**; [поля] подсвечены."""
    s = typo(str(s))
    out = []
    for i, part in enumerate(s.split('**')):
        t = html.escape(part, quote=False)
        t = re.sub(r'\[([^\[\]]+)\](?=[.,;:!?»)])', r'<span class="fld fp">[\1]</span>', t)      # знак препинания стоит вплотную к полю
        t = re.sub(r'(?<!">)\[([^\[\]]+)\]', r'<span class="fld">[\1]</span>', t)
        t = re.sub(r'(\d+(?::\d+)?–\d+(?::\d+)?)', r'<span class="nb">\1</span>', t)      # «20–30», «14:27–14:42» не рвутся по строкам
        out.append('<b>%s</b>' % t if i % 2 else t)
    return ''.join(out)


def strings_of(card):
    """Все строки карточки — для сверки с PDF."""
    res = []
    for k in ('band', 'title', 'lead', 'foot', 'gate'):
        if card.get(k):
            res.append(card[k])
    for b in card.get('blocks', []):
        t = b.get('t')
        for k in ('text', 'title', 'label'):
            if b.get(k):
                res.append(b[k])
        if t in ('list', 'say', 'checks'):
            res += list(b.get('items', []))
        elif t == 'steps':
            for it in b.get('items', []):
                if isinstance(it, dict):
                    res.append(it['h'])
                    if it.get('d'):
                        res.append(it['d'])
                else:
                    res.append(it)
        elif t == 'box':
            res += list(b.get('lines', []))
        elif t == 'kv':
            for row in b.get('rows', []):
                res += [c for c in row if c]
        elif t == 'fields':
            res += list(b.get('rows', []))
        elif t == 'scale':
            res += [str(x) for x in b.get('items', [])]
        elif t == 'cols':
            for col in b.get('cols', []):
                res += strings_of({'blocks': col})
    return [x for x in res if str(x).strip()]


def block_html(b):
    t = b.get('t')
    if t == 'p':
        cls = ' class="small"' if b.get('small') else ''
        return '<p%s>%s</p>' % (cls, esc(b['text']))
    if t == 'h':
        return '<div class="h">%s</div>' % esc(b['text'].upper())
    if t == 'list':
        return '<ul>%s</ul>' % ''.join('<li>%s</li>' % esc(x) for x in b['items'])
    if t == 'steps':
        li = []
        for it in b['items']:
            if isinstance(it, dict):
                d = '<span class="sd">%s</span>' % esc(it['d']) if it.get('d') else ''
                li.append('<li><b class="sh">%s</b>%s</li>' % (esc(it['h']), d))
            else:
                li.append('<li><b class="sh">%s</b></li>' % esc(it))
        return '<ol class="steps">%s</ol>' % ''.join(li)
    if t == 'say':
        head = '<div class="h">%s</div>' % esc(b['label'].upper()) if b.get('label') else ''
        return head + '<ol class="say">%s</ol>' % ''.join('<li>%s</li>' % esc(x) for x in b['items'])
    if t == 'box':
        bt = '<div class="bt">%s</div>' % esc(b['title']) if b.get('title') else ''
        return '<div class="box %s">%s%s</div>' % (b.get('tone', 'info'), bt, ''.join('<p>%s</p>' % esc(x) for x in b['lines']))
    if t == 'quote':
        return '<div class="quote">%s</div>' % esc(b['text'])
    if t == 'big':
        return '<p class="big">%s</p>' % esc(b['text'])
    if t == 'kv':
        cls = 'kv' + (' head' if b.get('head') else '') + (' wide' if b.get('wide') else '') + (' grid' if b.get('grid') else '')
        rows = []
        for i, row in enumerate(b['rows']):
            body = not (b.get('head') and i == 0)
            box = '<i class="cb"></i>' if (b.get('check') and body) else ''
            st = ' style="height:%smm"' % b['rowh'] if (b.get('rowh') and body) else ''
            rows.append('<tr%s><td class="k">%s%s</td>%s</tr>' % (st, box, esc(row[0]), ''.join('<td>%s</td>' % esc(c) for c in row[1:])))
        kw = ' style="--kw:%s%%"' % b['kw'] if b.get('kw') else ''
        return '<table class="%s"%s>%s</table>' % (cls, kw, ''.join(rows))
    if t == 'checks':
        return '<ul class="checks">%s</ul>' % ''.join('<li>%s</li>' % esc(x) for x in b['items'])
    if t == 'lines':
        lab = '<div class="ll">%s</div>' % esc(b['label']) if b.get('label') else ''
        ln = '<div class="ln"%s></div>' % (' style="height:%smm"' % b['h'] if b.get('h') else '')      # h — шаг линеек, мм
        return '<div class="lines">%s%s</div>' % (lab, ln * int(b.get('n', 2)))
    if t == 'fields':
        return '<div class="fields">%s</div>' % ''.join(
            '<div class="fr"><span class="fl">%s</span><span class="fv"></span></div>' % esc(x) for x in b['rows'])
    if t == 'scale':
        return '<div class="scale">%s</div>' % ''.join('<span>%s</span>' % esc(x) for x in b['items'])
    if t == 'cols':
        return '<div class="cols">%s</div>' % ''.join('<div>%s</div>' % ''.join(block_html(x) for x in col) for col in b['cols'])
    if t == 'spacer':
        return '<div class="spacer"></div>'
    raise ValueError('неизвестный блок: %r' % t)


def card_html(card, code, final, side='лицо', grow=1.0, uni=''):
    parts = ['<div class="card tone-%s" data-id="%s" data-side="%s" data-grow="%s" data-uni="%s">' % (
        card.get('tone', 'dark'), html.escape(code), side, card.get('grow', grow), html.escape(uni))]
    parts.append('<div class="band"><span>%s</span><span class="code">%s</span></div>' % (esc(card['band'].upper()), esc(code)))
    body = []
    if card.get('level'):
        dots = ''.join('<i class="%s"></i>' % ('on' if i < card['level'] else '') for i in range(3))
        body.append('<div class="level">%s<span>%s</span></div>' % (dots, esc('Уровень %d из 3' % card['level'])))
    if card.get('title'):
        body.append('<h1>%s</h1>' % esc(card['title']))
    if card.get('lead'):
        body.append('<p class="lead">%s</p>' % esc(card['lead']))
    body += [block_html(b) for b in card.get('blocks', [])]
    parts.append('<div class="body%s">%s</div>' % (' center' if card.get('center') else '', ''.join(body)))
    if card.get('gate') and not final:
        parts.append('<div class="gate">%s</div>' % esc(card['gate']))
    ex = '<span class="ex">%s</span>' % esc(EXAMPLE) if card.get('example') else ''
    parts.append('<div class="foot"><span>%s</span>%s</div>' % (esc(card.get('foot') or FOOT), ex))
    parts.append('</div>')
    return ''.join(parts)


def level_text(card):
    return ['Уровень %d из 3' % card['level']] if card.get('level') else []


def page_html(layout, slots, final, side, grow=1.0, uni=''):
    cols, rows, w, h, _ = LAYOUTS[layout]
    out = ['<div class="page %s">' % layout]
    for s in slots:
        if s is None:
            out.append('<div class="slot"></div>')
        else:
            card, code = s
            out.append('<div class="slot">%s</div>' % card_html(card, code, final, side, grow, uni + ('|' + side if uni else '')))
    for c in range(1, cols):
        out.append('<div class="cut v" style="left:%.2fmm"></div>' % (c * w))
    for r in range(1, rows):
        out.append('<div class="cut h" style="top:%.2fmm"></div>' % (r * h))
    out.append('</div>')
    return ''.join(out)


def mirror(slots, cols):
    """Оборот листа при двусторонней печати: ряд читается справа налево."""
    res = []
    for r in range(0, len(slots), cols):
        res += list(reversed(slots[r:r + cols]))
    return res


def plan(spec, groups):
    """Раскладка карточек файла по листам: список листов dict(side, slots, grow, uni).

    slots — карточки листа по ячейкам, слева направо и сверху вниз: (карточка, код) или None для пустой ячейки.
    По этому же плану собираются макеты в Figma (cards_figma.py).
    """
    layout = spec['layout']
    cols, rows = LAYOUTS[layout][0], LAYOUTS[layout][1]
    per = cols * rows
    pages = []
    state = dict(grow=1.0, uni='')

    def add(slots, side):
        pages.append(dict(side=side, slots=slots + [None] * (per - len(slots)), grow=state['grow'], uni=state['uni']))

    def add_sheet(cards):
        faces = [(c, c['id']) for c in cards]
        add(faces, 'лицо')
        if any(c.get('back') for c in cards):
            backs = [((c['back'], c['id']) if c.get('back') else None) for c in cards]
            backs = backs + [None] * (per - len(backs))
            add(mirror(backs, cols), 'оборот')

    for pi, part in enumerate(spec['parts']):
        # grow — до какого масштаба текст может вырасти, чтобы заполнить карточку;
        # uniform — у всех карточек части один масштаб (наименьший из подобранных)
        state['grow'] = part.get('grow', spec.get('grow', 1.0))
        state['uni'] = ('%s#%d' % (spec['file'], pi)) if part.get('uniform', spec.get('uniform', False)) else ''
        cards = []
        for ref in part['cards']:
            g, _, cid = ref.partition(':')
            pool = groups[g]
            found = [c for c in pool if (not cid or cid == '*' or c['id'] == cid or (cid.endswith('*') and c['id'].startswith(cid[:-1])))]
            if not found:
                raise SystemExit('нет карточки %s' % ref)
            cards += found
        mode = part.get('mode', 'seq')
        if mode == 'same':          # лист из одинаковых карточек: печатают столько листов, сколько нужно копий / на лист
            for c in cards:
                add_sheet([c] * per)
        elif mode == 'seq':         # подряд, по `per` на лист
            for i in range(0, len(cards), per):
                add_sheet(cards[i:i + per])
        else:
            raise SystemExit('неизвестный режим %r' % mode)
    return pages


def compose(spec, groups, final):
    """HTML листов файла и список листов для manifest."""
    pages_html, pages_meta = [], []
    for pg in plan(spec, groups):
        pages_html.append(page_html(spec['layout'], pg['slots'], final, pg['side'], pg['grow'], pg['uni']))
        meta = []
        for s in pg['slots']:
            if s is None:
                continue
            card, code = s
            strs = strings_of(card) + level_text(card)
            if final and card.get('gate'):
                strs = [x for x in strs if x != card['gate']]
            if card.get('example'):
                strs.append(EXAMPLE)
            if not card.get('foot'):
                strs.append(FOOT)
            meta.append(dict(id=code, side=pg['side'], strings=strs))
        pages_meta.append(dict(side=pg['side'], cards=meta))
    return pages_html, pages_meta


def load_groups(content_dir):
    groups = {}
    ids = {}
    for name in sorted(os.listdir(content_dir)):
        if not name.endswith('.json') or name == 'files.json':
            continue
        data = json.load(io.open(os.path.join(content_dir, name), encoding='utf-8'))
        for g in (data if isinstance(data, list) else [data]):
            groups.setdefault(g['group'], [])
            for c in g['cards']:
                if c['id'] in ids:
                    raise SystemExit('код %s повторяется: %s и %s' % (c['id'], ids[c['id']], name))
                ids[c['id']] = name
                groups[g['group']].append(c)
    return groups


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    final = '--final' in sys.argv
    content_dir, out_dir = args[0], args[1]
    os.makedirs(out_dir, exist_ok=True)
    groups = load_groups(content_dir)
    files = json.load(io.open(os.path.join(content_dir, 'files.json'), encoding='utf-8')) if os.path.exists(
        os.path.join(content_dir, 'files.json')) else None
    if files is None:
        raise SystemExit('нет files.json: список файлов для печати')
    manifest = dict(final=final, files=[])
    for spec in files['files']:
        pages_html, pages_meta = compose(spec, groups, final)
        doc = ('<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>%s</title><style>%s</style></head>'
               '<body>%s</body></html>') % (html.escape(spec['title']), CSS, ''.join(pages_html))
        io.open(os.path.join(out_dir, spec['file'] + '.html'), 'w', encoding='utf-8').write(doc)
        manifest['files'].append(dict(file=spec['file'], title=spec['title'], layout=spec['layout'], dir=spec.get('dir', ''),
                                      print=spec.get('print', ''), pages=pages_meta))
        print('%s: листов %d, карточек на листах %d' % (spec['file'], len(pages_meta), sum(len(p['cards']) for p in pages_meta)))
    io.open(os.path.join(out_dir, 'manifest.json'), 'w', encoding='utf-8').write(
        json.dumps(manifest, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
