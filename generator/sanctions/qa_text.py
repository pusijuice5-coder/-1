#!/usr/bin/env python3
"""qa_text.py CONTENT_JSON OUT_UNPACKED — сверка текста: что из исходника не попало в новый слайд и наоборот."""
import json, os, re, sys, collections

content = json.load(open(sys.argv[1], encoding='utf8'))
out = sys.argv[2]
TYPOS = {'Конопки': 'Кнопки', 'ИМЕЕЮТ': 'ИМЕЮТ', 'должен включает': 'должен включать', 'к контакту': 'к контракту',
         'был издан Приказа': 'был издан Приказ'}


def key(t):
    for a, b in TYPOS.items():
        t = t.replace(a, b)
    return re.sub(r'[\W_]+', '', t.lower())


lost, extra, dup = [], [], []
for s in content:
    n = s['n']
    x = open(os.path.join(out, 'ppt', 'slides', 'slide%d.xml' % n), encoding='utf8').read()
    if 'iyb_' not in open(os.path.join(out, 'ppt', 'slides', '_rels', 'slide%d.xml.rels' % n), encoding='utf8').read():
        continue
    paras = re.findall(r'<a:p>(.*?)</a:p>', x, flags=re.S)
    new = [''.join(re.findall(r'<a:t>(.*?)</a:t>', p)) for p in paras]
    new = [t.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>') for t in new]
    newkey = key(''.join(new))
    for b in s['blocks']:
        for p in b['paras']:
            k = key(p['text'])
            if k and k not in newkey:
                # абзац мог быть склеен с соседним — проверим по половинкам
                lost.append((n, b['id'], round(b['pos'][1], 2), p['text'][:110]))
    origkey = key(''.join(b['text'] for b in s['blocks']) + (s['module'] or ''))
    allkey = origkey + key(''.join(b['text'] for ss in content for b in ss['blocks'] if abs(ss['n'] - n) <= 4)) \
        + key(''.join((ss['module'] or '') for ss in content))
    for t in new:
        k = key(t)
        if k and k not in allkey and not re.fullmatch(r'\d+', t.strip()):
            extra.append((n, t[:110]))
    names = re.findall(r'<p:cNvPr id="\d+" name="(!![^"]*)"', x)
    for nm, cnt in collections.Counter(names).items():
        if cnt > 1:
            dup.append((n, nm, cnt))
print('== исходный текст, которого нет на новом слайде ==')
for r in lost:
    print(r)
print('== текст нового слайда, которого нет в исходнике ==')
for r in extra:
    print(r)
print('== повторяющиеся имена !! на одном слайде ==', dup)
