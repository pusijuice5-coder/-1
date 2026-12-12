# -*- coding: utf-8 -*-
"""Block helpers shared by the document sources (workbook.py, trainer_book.py): each returns one block of the json
that prep_doc.py prepares and build_sheets.js lays out. The vocabulary of blocks is described in docblocks.js."""

# ---------- blocks ----------
def p(text, **k):
    return dict(t='p', text=text, **k)


def h(text, **k):
    return dict(t='h', text=text, **k)


def note(text, **k):
    return dict(t='note', text=text, **k)


def space(mm):
    return dict(t='space', mm=mm)


def lines(n, label=None, **k):
    d = dict(t='lines', n=n, **k)
    if label:
        d['label'] = label
    return d


def write(hh, label=None, hint=None, **k):
    d = dict(t='write', h=hh, **k)
    if label:
        d['label'] = label
    if hint:
        d['hint'] = hint
    return d


def fields(rows, lw=0.3, **k):
    return dict(t='fields', lw=lw, rows=[dict(label=r[0], lines=r[1] if len(r) > 1 else 1, pre=r[2] if len(r) > 2 else '') for r in rows], **k)


def table(cols, rows=None, **k):
    return dict(t='table', cols=[dict(w=c[0], head=c[1]) for c in cols], rows=rows or [], **k)


def scale(label=None, rows=None, **k):
    d = dict(t='scale', **k)
    if label:
        d['label'] = label
    if rows:
        d['rows'] = rows
    return d


def checks(items, cols=1, **k):
    return dict(t='checks', items=items, cols=cols, **k)


def box(tone, title=None, body=None, **k):
    d = dict(t='box', tone=tone, lines=body or [], **k)
    if title:
        d['title'] = title
    return d


def ifthen(label, if_, then, **k):
    d = dict(t='ifthen', **k)
    if label:
        d['label'] = label
    d['if'] = if_
    d['then'] = then
    return d


def steps(items, dir='col', **k):
    out = []
    for it in items:
        if isinstance(it, str):
            it = (it,)
        d = dict(title=it[0])
        if len(it) > 1 and it[1]:
            d['text'] = it[1]
        if len(it) > 2:
            d['k'] = it[2]
        out.append(d)
    return dict(t='steps', dir=dir, items=out, **k)


def img(file, w, **k):
    return dict(t='img', file=file, w=w, **k)


def cols(*cc, **k):
    return dict(t='cols', cols=[dict(w=c[0], items=c[1]) for c in cc], **k)


def grid(rows, cc, hh=14):
    return dict(t='grid', rows=rows, cols=cc, h=hh)


def page(n, title, tag, items, lead=None, slides=(), **k):
    d = dict(n=n, title=title, tag=tag, items=items, slides=list(slides), **k)
    if lead:
        d['lead'] = lead
    return d
