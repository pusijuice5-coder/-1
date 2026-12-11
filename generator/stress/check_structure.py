import re, sys
p = sys.argv[1]
t = open(p, encoding='utf-8').read()
sec = t.split('### 2.3.')[1].split('### 2.4.')[0]
blocks = re.split(r'\n\*\*(.+?)\*\*\n', sec)
tot = {}
grand = 0
def mins(a, b):
    h1, m1 = map(int, a.split(':')); h2, m2 = map(int, b.split(':'))
    return (h2*60+m2) - (h1*60+m1)
for i in range(1, len(blocks), 2):
    title = blocks[i]; body = blocks[i+1]
    m = re.search(r'(\d\d:\d\d)–(\d\d:\d\d) · (\d+) минут', title)
    if not m:
        continue
    bstart, bend, bmin = m.group(1), m.group(2), int(m.group(3))
    rows = re.findall(r'^\| (\d\d:\d\d)–(\d\d:\d\d) \| (\d+) \| (.+?) \| (.+?) \|$', body, re.M)
    s = 0; prev = bstart; per = {}
    for a, b, mn, what, typ in rows:
        mn = int(mn)
        if a != prev: print('  GAP', title, prev, a)
        if mins(a, b) != mn: print('  MISMATCH', title, a, b, mn)
        prev = b; s += mn
        if typ == 'практика + орг':
            per['практика'] = per.get('практика', 0) + 18; per['орг'] = per.get('орг', 0) + 2
        else:
            per[typ] = per.get(typ, 0) + mn
    if prev != bend: print('  END MISMATCH', title, prev, bend)
    ok = 'OK' if s == bmin and mins(bstart, bend) == bmin else 'BAD'
    self_ = per.get('практика', 0) + per.get('план', 0) + per.get('самотест', 0)
    print(f'{ok} {title}: sum={s} per={per} сам={self_}')
    for k, v in per.items(): tot[k] = tot.get(k, 0) + v
    grand += s
print('TOTAL', grand, tot, 'сам=', tot['практика'] + tot['план'] + tot['самотест'])
for k, v in tot.items(): print(k, v, round(100*v/grand, 1))
# day table
day = t.split('### 2.1.')[1].split('Как считал')[0]
rows = re.findall(r'^\| (\d\d:\d\d)–(\d\d:\d\d) \| (.+?) \| (\d*) \|', day, re.M)
prev = None; learn = 0; allm = 0
for a, b, name, mn in rows:
    if prev and a != prev: print('DAY GAP', prev, a)
    prev = b; d = mins(a, b); allm += d
    if mn:
        learn += int(mn)
        if int(mn) != d: print('DAY MISMATCH', name, d, mn)
print('day total', allm, 'learning', learn)
# slides
heads = re.findall(r'^### (\d+)\. (.+)$', t.split('## 3. Слайды')[1].split('## 4. Материалы')[0], re.M)
nums = [int(n) for n, _ in heads]
print('slides', len(heads), 'seq ok', nums == list(range(1, len(nums)+1)))
for n, h in heads:
    w = len(h.split())
    if w > 22: print('  long heading', n, w, h)
banned = ['Обзор', 'Выводы', 'О курсе', 'Ключевые показатели', 'Спасибо за внимание', 'Содержание', 'Итоги']
for n, h in heads:
    for b in banned:
        if b.lower() in h.lower(): print('  banned', n, h)
# per-slide "На слайде" word count (rough)
body = t.split('## 3. Слайды')[1].split('## 4. Материалы')[0]
for m in re.finditer(r'^### (\d+)\. .+\nНа слайде: (.+)$', body, re.M):
    w = len(re.findall(r'\w+', m.group(2)))
    if w > 45: print('  slide text long', m.group(1), w)
