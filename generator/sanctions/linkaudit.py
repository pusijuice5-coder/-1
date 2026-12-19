"""linkaudit.py ORIG_X NEW_X — сверка ссылок и переходов по слайдам: исходник против новой сборки."""
import os, re, sys, collections
A, B = sys.argv[1], sys.argv[2]


def links(root, n):
    x = open(os.path.join(root, 'ppt/slides/slide%d.xml' % n), encoding='utf8').read()
    r = open(os.path.join(root, 'ppt/slides/_rels/slide%d.xml.rels' % n), encoding='utf8').read()
    rel = {}
    for m in re.finditer(r'<Relationship\b[^>]*>', r):
        t = m.group(0)
        rid = re.search(r'Id="([^"]+)"', t).group(1)
        rel[rid] = (re.search(r'Type="[^"]*/([^"/]+)"', t).group(1), re.search(r'Target="([^"]+)"', t).group(1))
    out = collections.Counter()
    for m in re.finditer(r'<a:(hlinkClick|hlinkHover)\b([^>]*)>', x):
        kind, attrs = m.group(1), m.group(2)
        rid = re.search(r'r:id="([^"]*)"', attrs)
        act = re.search(r'action="([^"]*)"', attrs)
        tgt = rel.get(rid.group(1), ('', ''))[1] if rid and rid.group(1) else ''
        tgt = tgt.replace('&amp;', '&')
        out[(kind, act.group(1) if act else '', os.path.basename(tgt) if tgt.endswith('.xml') else tgt)] += 1
    tr = re.search(r'<p:transition\b[^>]*>', x)
    adv = bool(tr and 'advClick="0"' in tr.group(0))
    advtm = re.search(r'advTm="(\d+)"', tr.group(0)).group(1) if tr and 'advTm' in tr.group(0) else None
    return out, adv, advtm


bad = 0
tot = collections.Counter()
for n in range(1, 135):
    a, adva, tma = links(A, n)
    b, advb, tmb = links(B, n)
    for k in set(a) | set(b):
        tot[k[0], bool(k[2].startswith('http'))] += b[k]
    if set(a) != set(b):
        bad += 1
        print('слайд', n, '\n  было :', sorted(set(a) - set(b)), '\n  стало:', sorted(set(b) - set(a)))
    if adva != advb or tma != tmb:
        bad += 1
        print('слайд', n, 'advClick/advTm: было', adva, tma, 'стало', advb, tmb)
print('расхождений:', bad, '| всего ссылок в новой сборке:', dict(tot))
