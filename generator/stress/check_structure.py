"""Проверка арифметики и связности документа «Структура нового тренинга».

Запуск: python3 -I check_structure.py <путь к Struktura_novogo_treninga.md>
Печатает строки OK / BAD; код возврата 1, если есть хотя бы одна BAD.
"""
import re
import sys

p = sys.argv[1]
t = open(p, encoding='utf-8').read()
bad = 0


def fail(msg):
    global bad
    bad += 1
    print('BAD ', msg)


def mins(a, b):
    h1, m1 = map(int, a.split(':'))
    h2, m2 = map(int, b.split(':'))
    return (h2 * 60 + m2) - (h1 * 60 + m1)


# ---------- 2.3: блоки по шагам ----------
sec = t.split('### 2.3.')[1].split('### 2.4.')[0]
legend = re.search(r'Тип шага: (.+)\.', sec).group(1)
types = re.findall(r'\*\*(.+?)\*\*', legend)
blocks = re.split(r'\n\*\*(.+?)\*\*\n', sec)
tot = {}
grand = 0
per_block = {}
boundaries = set()
plan_numbers = []
for i in range(1, len(blocks), 2):
    title, body = blocks[i], blocks[i + 1]
    m = re.search(r'^(.+?) · (\d\d:\d\d)–(\d\d:\d\d) · (\d+) минут', title)
    if not m:
        continue
    name, bstart, bend, bmin = m.group(1), m.group(2), m.group(3), int(m.group(4))
    rows = re.findall(r'^\| (\d\d:\d\d)–(\d\d:\d\d) \| (\d+) \| (.+?) \| (.+?) \|$', body, re.M)
    s = 0
    prev = bstart
    per = {}
    for a, b, mn, what, typ in rows:
        mn = int(mn)
        boundaries.add(a)
        boundaries.add(b)
        if a != prev:
            fail(f'{name}: разрыв {prev} → {a}')
        if mins(a, b) != mn:
            fail(f'{name}: {a}–{b} = {mins(a, b)}, а записано {mn}')
        prev = b
        s += mn
        pm = re.search(r'[Пп]лан[^|]*?№ (\d+)', what)
        if pm and typ == 'план':
            plan_numbers.append(int(pm.group(1)))
        if typ == 'практика + орг':
            sm = re.search(r'\((\d+) — практика, (\d+) — [^)]+\)', what)
            if not sm or int(sm.group(1)) + int(sm.group(2)) != mn:
                fail(f'{name}: смешанный шаг {a} без верной разбивки')
                continue
            per['практика'] = per.get('практика', 0) + int(sm.group(1))
            per['орг'] = per.get('орг', 0) + int(sm.group(2))
        else:
            if typ not in types:
                fail(f'{name}: неизвестный тип «{typ}» в {a}')
            per[typ] = per.get(typ, 0) + mn
    if prev != bend:
        fail(f'{name}: блок кончается в {prev}, а заявлено {bend}')
    if s != bmin or mins(bstart, bend) != bmin:
        fail(f'{name}: сумма шагов {s}, заявлено {bmin}')
    sam = per.get('практика', 0) + per.get('план', 0) + per.get('самотест', 0)
    per_block[name] = {
        'мин': s, 'сам': sam, 'теория': per.get('теория', 0), 'показ': per.get('показ', 0),
        'орг': per.get('орг', 0), 'резерв': per.get('резерв', 0),
    }
    print(f'OK   {name}: {s} мин; сам {sam}, теория {per.get("теория", 0)}, показ {per.get("показ", 0)}, '
          f'орг {per.get("орг", 0)}, резерв {per.get("резерв", 0)}')
    for k, v in per.items():
        tot[k] = tot.get(k, 0) + v
    grand += s
sam_total = tot.get('практика', 0) + tot.get('план', 0) + tot.get('самотест', 0)
print(f'ИТОГО {grand}: практика {tot.get("практика")}, план {tot.get("план")}, самотест {tot.get("самотест")}, '
      f'сам {sam_total}, теория {tot.get("теория")}, показ {tot.get("показ")}, орг {tot.get("орг")}, '
      f'резерв {tot.get("резерв", 0)}')
if grand != 330:
    fail(f'учебных минут {grand}, а не 330')
if plan_numbers != list(range(1, len(plan_numbers) + 1)):
    fail(f'номера планов в программе идут не подряд: {plan_numbers}')
else:
    print(f'OK   планы «если — то» в программе: {plan_numbers}')

# ---------- 2.1: день одной таблицей ----------
day = t.split('### 2.1.')[1].split('Как считал')[0]
prev = None
allm = 0
for line in day.splitlines():
    cells = [c.strip() for c in line.strip().strip('|').split('|')]
    if len(cells) < 3:
        continue
    tm = re.match(r'(\d\d:\d\d)–(\d\d:\d\d)$', cells[0])
    if tm:
        a, b = tm.group(1), tm.group(2)
        if prev and a != prev:
            fail(f'2.1: разрыв {prev} → {a}')
        prev = b
        allm += mins(a, b)
        if cells[2]:
            name = cells[1]
            vals = [0 if c in ('—', '') else int(c) for c in cells[2:8]]
            got = per_block.get(name)
            if not got:
                fail(f'2.1: блок «{name}» не найден в 2.3')
                continue
            exp = [got['мин'], got['сам'], got['теория'], got['показ'], got['орг'], got['резерв']]
            if vals != exp:
                fail(f'2.1: «{name}» записано {vals}, по шагам {exp}')
            if mins(a, b) != vals[0]:
                fail(f'2.1: «{name}» {a}–{b} не равно {vals[0]}')
    elif 'Итого' in cells[1]:
        vals = [int(re.sub(r'\D', '', c)) for c in cells[2:8]]
        exp = [grand, sam_total, tot.get('теория', 0), tot.get('показ', 0), tot.get('орг', 0), tot.get('резерв', 0)]
        if vals != exp:
            fail(f'2.1: итог записан {vals}, по шагам {exp}')
        else:
            print(f'OK   2.1 итог: {vals}')
if allm != 420:
    fail(f'2.1: день длится {allm} минут, а не 420')
else:
    print('OK   2.1: день 10:00–17:00 без разрывов, 420 минут')

# ---------- 2.2: старый и новый день ----------
s22 = t.split('### 2.2.')[1].split('### 2.3.')[0]
exp22 = {
    'Участник работает сам': tot.get('практика', 0), 'Личный план': tot.get('план', 0),
    'Самотест': tot.get('самотест', 0), 'Участник делает сам — всего': sam_total,
    'Лекции и чтение вслух': tot.get('теория', 0), 'Обсуждения, флипчарты': tot.get('показ', 0),
    'Оргчасть, знакомство': tot.get('орг', 0), 'Резерв': tot.get('резерв', 0),
}
old_sum = 0
for line in s22.splitlines():
    cells = [c.strip().strip('*') for c in line.strip().strip('|').split('|')]
    if len(cells) != 3:
        continue
    for key, val in exp22.items():
        if cells[0].startswith(key):
            m = re.match(r'(\d+) \((\d+) %\)', cells[2])
            if not m:
                fail(f'2.2: не разобрал «{cells[2]}»')
                continue
            n, pct = int(m.group(1)), int(m.group(2))
            if n != val:
                fail(f'2.2: «{key}» записано {n}, по шагам {val}')
            if pct != round(100 * val / grand):
                fail(f'2.2: «{key}» {pct} %, должно быть {round(100 * val / grand)} %')
            mo = re.match(r'(\d+) \((\d+) %\)', cells[1])
            if mo:
                on, op = int(mo.group(1)), int(mo.group(2))
                if op != round(100 * on / 390):
                    fail(f'2.2: старый день «{key}» {op} %, должно быть {round(100 * on / 390)} %')
                if key in ('Участник делает сам — всего', 'Лекции и чтение вслух', 'Обсуждения, флипчарты',
                           'Оргчасть, знакомство'):
                    old_sum += on
if old_sum != 390:
    fail(f'2.2: старый день в сумме {old_sum}, а не 390')
else:
    print('OK   2.2: новый день совпадает с шагами, старый — 390 минут')

# ---------- ключевые числа в тексте ----------
pct_sam = round(100 * sam_total / grand)
pract = tot.get('практика', 0)
for needle in (f'{sam_total} минут', f'{pct_sam} %', f'{tot.get("теория")} минут', f'{tot.get("показ")} минут',
               f'{tot.get("резерв")} минут', f'{pract} минут, {round(100 * pract / grand)} %'):
    if needle not in t:
        fail(f'в тексте нет «{needle}»')
stale = ['230 (', '230 из', 'сам 230', '186 (56', '70 %, было', 'семь черновиков', 'Из семи', 'из семи',
         '№ 7', 'Ритуал завершения', 'ритуал завершения', 'стоп-слово', 'Флаг или нет', '5–10 секунд', '10–15 секунд',
         # вторая версия до проверки внесения правок
         '95 минут', 'записан по памяти', 'съёмка — право', 'по напоминанию № 4', 'ничего не передаёт банку',
         'ничего не передаю банку', 'с согласия группы', 'сначала выдох, потом факты', 'при насилии: 1146',
         # третий круг
         '37 до 40', 'пяти приёмов из восьми', 'число, которое беспокоит', 'шкала состояния',
         'руководители получили памятку', 'явка на встречу и анонимное голосование', 'закрывают каждый следующий блок',
         'закрывает каждый блок', 'берёт карточку своей роли', 'делаю СТОП, записываю факты',
         'сразу после обеда идёт ролевая игра', 'В трудной ситуации работают те же приёмы', 'к слайдам 36 и 38',
         'повторная шкала', 'число по шкале —', 'перевод шкалы', 'общие цифры анонимной анкеты',
         'опоздания с перерыва и затянувшиеся', '@@',
         # четвёртый круг
         'Об ошибке сообщаю сразу', 'Те же приёмы работают', 'выполняется в обоих случаях',
         'самотест «Шкала воспринимаемого стресса»', 'мышцы отпускаем вполсилы', 'Мышцы отпускаем вполсилы',
         'Порядок из отчёта `08` вынесен', '45 минут с отработкой', 'Исключение одно', 'повторная ШВС-10',
         'это связи, а не эксперименты', 'все нестыковки исправлены', 'Напряжение в банке поднимают',
         'За день отработаем четыре навыка', 'Напряжение можно измерить', 'тренер показывает её целиком',
         'Закрепляет не конспект', 'он тоже уходит на практику',
         # пятый проход
         'к паузе нужна схема', 'к паузе добавляю схему', 'проверьте на трёх ситуациях',
         'четыре ситуации — выберите приём', 'Что даёт пауза, проверяем на себе', 'следующий шаг: зову руководителя',
         'Слова о безнадёжности или нежелании жить', 'и ваша просьба', 'просьба самого участника позвать',
         'Нет минуты — один длинный выдох', 'он проверил правки по этим пунктам', 'участник сам видит эффект паузы',
         'сработали, когда звать руководителя', 'сработали и когда звать руководителя',
         'только общие цифры анонимных анкет', 'это названо прямо',
         # шестой проход: слова о нежелании жить — срочный случай, 103 — только при прямой угрозе жизни
         'в том числе слова о нежелании жить', 'считаем угрозой жизни', 'это угроза жизни',
         'Непосредственная угроза', 'непосредственной угрозе', 'три флажка', 'рецензента-тренера',
         'независимые ИИ-рецензенты', 'что изменилось в ответе после паузы |', 'кроме угрозы жизни',
         'повод провериться у специалиста, а не диагноз»', 'из анонимных анкет', 'слова отчёта `10_C`',
         'кроме этих двух случаев']
for s in stale:
    if s in t:
        fail(f'остаток старой версии: «{s}»')

# ---------- счёт шагов и слово «допущение» ----------
self_steps = 0
for a_, b_, mn_, what_, typ_ in re.findall(r'^\| (\d\d:\d\d)–(\d\d:\d\d) \| (\d+) \| (.+?) \| (.+?) \|$', sec, re.M):
    if typ_ in ('практика', 'план', 'самотест', 'практика + орг'):
        self_steps += 1
m = re.search(r'шагов, где участник что-то делает сам, в программе (\d+)', t)
if not m or int(m.group(1)) != self_steps:
    fail(f'2.5: шагов «делает сам» по программе {self_steps}, записано {m.group(1) if m else None}')
else:
    print(f'OK   2.5: шагов, где участник делает сам, — {self_steps}')
allowed = ['«Предложение» и «допущение»', 'Пять моих допущений', 'Слово «допущение» в тексте стоит только у этих пяти решений',
           '10:00–17:00 — допущение', 'время дня — допущение', 'Учебный центр (допущение)',
           'допущение — Учебный центр', 'Встреча группой — допущение', 'на допущении 10:00–17:00']
rest_t = t
for a in allowed:
    rest_t = rest_t.replace(a, '')
extra = [ln.strip()[:80] for ln in rest_t.splitlines() if 'допущени' in ln.lower()]
if extra:
    fail(f'слово «допущение» вне списка пяти допущений: {extra}')
else:
    print('OK   слово «допущение» стоит только у пяти допущений из шапки')

# ---------- запас времени: резерв, клапаны, переходы ----------
s27 = t.split('### 2.7.')[1].split('### 2.8.')[0]
reserve = tot.get('резерв', 0)
m = re.search(r'В расписании (\d+) минут явного резерва: ([^.]+)\.', s27)
if not m:
    fail('2.7: нет фразы о явном резерве')
else:
    parts = [int(x) for x in re.findall(r'(\d+) — ', m.group(2))]
    if int(m.group(1)) != reserve or sum(parts) != reserve:
        fail(f'2.7: резерв записан {m.group(1)} = {parts}, по шагам {reserve}')
valves = [int(x) for x in re.findall(r'^\| \d\d:\d\d \| .+? \| (\d+) \|$', s27, re.M)]
m = re.search(r'\*\*Всего клапанов\*\* \| \*\*(\d+)\*\*', s27)
if not m or sum(valves) != int(m.group(1)):
    fail(f'2.7: клапаны {valves} в сумме {sum(valves)}, записано {m.group(1) if m else None}')
vsum = sum(valves)
m = re.search(r'Резерв и клапаны вместе — (\d+) минут', s27)
if not m or int(m.group(1)) != reserve + vsum:
    fail(f'2.7: «резерв и клапаны вместе» должно быть {reserve + vsum}')
trans = 0
for a_, b_, mn_, what_, typ_ in re.findall(r'^\| (\d\d:\d\d)–(\d\d:\d\d) \| (\d+) \| (.+?) \| (.+?) \|$', sec, re.M):
    if typ_ == 'орг' and what_ in ('Вопросы', 'Переход', 'Переходы и вопросы'):
        trans += int(mn_)
m = re.search(r'Ещё (\d+) минут «переходов и вопросов»', s27)
if not m or int(m.group(1)) != trans:
    fail(f'2.7: переходов и вопросов по шагам {trans}, записано {m.group(1) if m else None}')
full = sam_total + reserve
for needle in (f'{full} минут, {round(100 * full / grand)} %', f'{full} минут из раздела 2.2',
               f'выросли с 20 до {reserve + vsum} минут', f'было 17 минут, стало {trans}'):
    if needle not in t:
        fail(f'в тексте нет «{needle}»')
if not bad:
    print(f'OK   запас: резерв {reserve}, клапаны {vsum}, переходы {trans}; с резервом в практике — {full} минут')

# ---------- планка анализа «отработка — не меньше 60 % дня» ----------
# Из резерва в отработку идут все минуты, кроме трёх перед финалом: они достаются проверке планов (раздел 2.7).
if 'финал начинается на три минуты раньше — они достаются проверке планов' not in s27:
    fail('2.7: нет фразы о трёх минутах резерва, которые уходят в проверку планов')
plan_m = tot.get('план', 0)
pract_res = pract + reserve - 3
need = -(-60 * grand // 100) - pract          # сколько минут отработки не хватает до 60 %
over_m = 0
blk = sec.split('**Трудные ситуации')[1].split('\n**')[0]
for a_, b_, mn_, what_, typ_ in re.findall(r'^\| (\d\d:\d\d)–(\d\d:\d\d) \| (\d+) \| (.+?) \| (.+?) \|$', blk, re.M):
    if a_ >= '14:43':
        over_m += int(mn_)
for needle in (f'отработка приёмов — {pract} минут, {round(100 * pract / grand)} %',
               f'выходит {pract_res} минут, {round(100 * pract_res / grand)} %',
               f'{pract + plan_m} минут, {round(100 * (pract + plan_m) / grand)} %',
               f'не хватает {need} минут отработки',
               f'если день идёт по графику — {need - (reserve - 3)};',
               f'{round(100 * pract / grand)} %, с резервом {round(100 * pract_res / grand)} %',
               f'на перегрузку в блоке {over_m} минут из {per_block["Трудные ситуации"]["мин"]}'):
    if needle not in t:
        fail(f'в тексте нет «{needle}»')
if round(100 * pract / grand) >= 60:
    fail('отработка дошла до 60 % — абзац «Планка анализа не взята» устарел')
if not bad:
    print(f'OK   планка 60 %: отработка {pract} ({round(100 * pract / grand)} %), с резервом {pract_res} '
          f'({round(100 * pract_res / grand)} %), с планами {pract + plan_m}; не хватает {need}; на перегрузку {over_m} мин')

# ---------- время в тексте должно совпадать с границами шагов ----------
rest = t.split('### 2.4.')[1]
known = boundaries | {'10:00', '17:00'}
for tm in sorted(set(re.findall(r'\b(\d\d:\d\d)\b', rest))):
    if tm not in known and tm != '22:30':
        fail(f'время {tm} упомянуто в тексте, но такого шага нет')

# ---------- слайды ----------
body = t.split('## 3. Слайды')[1].split('## 4. Материалы')[0]
heads = re.findall(r'^### (\d+)\. (.+)$', body, re.M)
nums = [int(n) for n, _ in heads]
if nums != list(range(1, 71)):
    fail(f'слайды идут не 1…70: {len(nums)} шт.')
else:
    print('OK   слайды: 70, номера подряд')
app = re.findall(r'^### (П\d)\. ', body, re.M)
print(f'OK   приложение: {app}')
banned = ['Обзор', 'Выводы', 'О курсе', 'Ключевые показатели', 'Спасибо за внимание', 'Содержание', 'Итоги',
          'Главное из', 'Маршрут курса']
for n, h in heads:
    w = len(h.split())
    if w > 22:
        fail(f'слайд {n}: заголовок {w} слов')
    for b in banned:
        if b.lower() in h.lower():
            fail(f'слайд {n}: рубрика в заголовке — {h}')
slide_plans = [int(m) for m in re.findall(r'^### \d+\. .*план «если — то» № (\d+)$', body, re.M)]
if slide_plans != plan_numbers:
    fail(f'планы на слайдах {slide_plans} не совпадают с программой {plan_numbers}')
else:
    print(f'OK   планы на слайдах: {slide_plans}')
entries = re.findall(r'^### (\d+)\. (.+)\nНа слайде: (.+)\nЗаметки: (.+)$', body, re.M)
if len(entries) != 70:
    fail(f'у {70 - len(entries)} слайдов нет строк «На слайде» и «Заметки»')
totals = []
for n, h, on, notes in entries:
    hw = len(re.findall(r'\w+', re.sub(r'\[[^\]]*\]', '', h)))
    bw = len(re.findall(r'\w+', re.sub(r'`[^`]*`', '', on)))
    totals.append((int(n), hw + bw))
over45 = [(n, w) for n, w in totals if w > 45]
mid = [(n, w) for n, w in totals if 36 <= w <= 45]
print(f'INFO слов на слайде вместе с заголовком: больше 45 — {over45}; от 36 до 45 — {len(mid)}: {mid}')
if any(w > 55 for _, w in totals):
    fail('есть слайд длиннее 55 слов')
for n in re.findall(r'[Сс]лайд(?:а|у|е|ом|ы|ов|ах|ам)? (\d+)', t):
    if not 1 <= int(n) <= 70:
        fail(f'ссылка на слайд {n}')

# ---------- заголовки не спорят с клапанами; обещание участнику и порядок согласованы ----------
# Клапаны сокращают число карточек и ситуаций — таких чисел в заголовках быть не должно (слайды 28 и 63).
head_by_n = {int(n): h for n, h in heads}
num_words = r'\b(?:одн\w+|дв[ае]|двух|три|трёх|четыре|четырёх|пять|пяти|\d+)\b'
for n in (28, 63):
    if re.search(num_words + r' (?:ситуаци|карточ|случа)', head_by_n.get(n, '')):
        fail(f'слайд {n}: в заголовке число, которое сокращает клапан, — {head_by_n[n]}')
on_by_n = {int(n): on for n, h, on, notes in entries}
if 'вдох 5' in on_by_n.get(35, ''):
    fail('слайд 35: заголовок говорит «без подсказки», а на слайде стоит ритм дыхания')
# Слова о нежелании жить — срочный случай (не оставляю одного, зову HR или руководителя);
# 103 — только при прямой угрозе жизни. Эти два случая нельзя называть одним словом.
for m_ in re.finditer(r'(?<![Пп]рямой )(?<![Пп]рямая )угроз[аеы](?: жизни)?,? ?[—:] ?(?:сразу )?103', t):
    fail(f'103 без слова «прямая»: «{t[max(0, m_.start() - 40):m_.end()]}»')
s26 = t.split('### 2.6.')[1].split('### 2.7.')[0]
for needle in ('Первое — когда речь идёт о жизни и безопасности: слова о нежелании жить, прямая угроза жизни '
               'или прямая угроза насилия', 'Это срочный случай и первое исключение из обещания',
               'Прямая угроза жизни — 103', 'это то же первое исключение',
               'только в случаях первого исключения'):
    if needle not in s26:
        fail(f'2.6: нет слов «{needle}»')
if 'при прямой угрозе жизни — сразу 103' not in head_by_n.get(60, ''):
    fail('слайд 60: в заголовке нет «при прямой угрозе жизни — сразу 103»')
if 'Прямая угроза жизни: 103' not in on_by_n.get(60, ''):
    fail('слайд 60: на слайде нет строки «Прямая угроза жизни: 103»')
on59 = on_by_n.get(59, '')
for needle in ('четыре флажка', 'слова о безнадёжности', 'Срочно: «Слова о нежелании жить — не оставляю одного, '
               'зову HR или руководителя; прямая угроза жизни — 103»'):
    if needle not in on59:
        fail(f'слайд 59: на слайде нет «{needle}»')
if 'Исключение — слова о нежелании жить и прямая угроза жизни' not in t:
    fail('слайд 56: правило на карточке не называет оба исключения')
if 'четыре флажка и один срочный случай' not in sec:
    fail('2.3: шаг 16:09 не называет четыре флажка и срочный случай')
if 'безнадёжности или нежелании' in body:
    fail('слайды: безнадёжность снова стоит в срочной строке рядом с нежеланием жить')
head_par = t.split('**Проверка.**')[1].split('\n')[0]
for needle in ('Первый круг', 'Второй круг', 'Третий круг', 'Четвёртый круг', 'Пятая, короткая сверка',
               'людей среди рецензентов не было', 'Чего рецензенты не делали'):
    if needle not in head_par:
        fail(f'шапка «Проверка»: нет слов «{needle}»')
if 'живой тренер это не проверял' not in t.split('### 2.2.')[1].split('### 2.3.')[0]:
    fail('2.2: оценка «без резерва день выходит за 17:00» не помечена как оценка ИИ-рецензента')
if not bad:
    print('OK   заголовки 28 и 63 без чисел клапанов; слайд 35 без подсказки; срочный случай и 103 разведены; '
          'шапка называет пять проверок')

# ---------- запасные заголовки и встреча через месяц ----------
notes_by_n = {int(n): notes for n, h, on, notes in entries}
m = re.search(r'запасной заголовок записан заранее — в заметках к слайдам ([\d, и]+)\.', t)
if not m:
    fail('шапка: нет списка слайдов с запасным заголовком')
else:
    listed_b = [int(x) for x in re.findall(r'\d+', m.group(1))]
    for n in listed_b:
        if not re.search(r'[Зз]апасной (?:заголовок|15-В с заголовком)', notes_by_n.get(n, '')):
            fail(f'слайд {n}: в заметках нет запасного заголовка')
    others = [n for n, notes in notes_by_n.items()
              if re.search(r'[Зз]апасной (?:заголовок|15-В с заголовком)', notes) and n not in listed_b]
    if others:
        fail(f'запасной заголовок есть у слайдов {others}, но в шапке они не названы')
    if not bad:
        print(f'OK   запасные заголовки записаны у слайдов {listed_b}')
m = re.search(r'Встреча через месяц, (\d+) минут: (.+?) Правила из раздела', t)
if not m:
    fail('4.5: не нашёл сценарий встречи')
else:
    parts_m = [int(x) for x in re.findall(r'— (\d+)[;.]', m.group(2))]
    if sum(parts_m) != int(m.group(1)):
        fail(f'4.5: встреча {m.group(1)} минут, а части {parts_m} дают {sum(parts_m)}')
    else:
        print(f'OK   4.5: встреча через месяц — {parts_m} = {sum(parts_m)} минут')

# ---------- таблицы: в каждой строке столько же ячеек, сколько в шапке ----------
tables = 0
block = []
for ln in t.splitlines() + ['']:
    if ln.startswith('|'):
        block.append(ln)
        continue
    if block:
        tables += 1
        width = len(block[0].strip().strip('|').split('|'))
        for row in block[1:]:
            cells = row.strip().strip('|').split('|')
            if len(cells) != width:
                fail(f'таблица: в строке {len(cells)} ячеек вместо {width} — {row[:60]}')
        block = []
print(f'OK   таблиц проверено: {tables}')

# ---------- самопроверка ----------
m = re.search(r'Самопроверка: (\d) из 5 — вместе с заголовком на слайд(?:е|ах) ([\d, и]+) выходит больше 45 слов'
              r'.*?ещё на (\d+) слайдах — от 36 до (\d+)', t)
if not m:
    fail('строка самопроверки не называет длинные слайды')
else:
    listed = [int(x) for x in re.findall(r'\d+', m.group(2))]
    if listed != [n for n, _ in over45]:
        fail(f'самопроверка называет {listed}, а длиннее 45 слов — {over45}')
    if int(m.group(3)) != len(mid) or (mid and int(m.group(4)) != max(w for _, w in mid)):
        fail(f'самопроверка: «ещё на {m.group(3)} слайдах — от 36 до {m.group(4)}», а по счёту {len(mid)}, максимум '
             f'{max(w for _, w in mid) if mid else 0}')
    if not bad:
        print('OK   строка самопроверки совпадает со счётом')

print('ИТОГ ПРОВЕРКИ:', 'есть ошибки — %d' % bad if bad else 'ошибок нет')
sys.exit(1 if bad else 0)
