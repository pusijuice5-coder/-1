# -*- coding: utf-8 -*-
"""Сборка: python3 generator/prodazhi/build.py [папка_вывода]

Создаёт два файла:
  Trening_Aktivnye_prodazhi_scenarij.docx — сценарий тренера с приложениями;
  Trening_Aktivnye_prodazhi_razdatka.docx — раздаточные материалы для печати.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import docx_lib as L          # noqa: E402
import handouts as H          # noqa: E402
import products as P          # noqa: E402
import scenario as S          # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(HERE))
W3 = [2300, 4700, 3100]


def crib(doc, size=10):
    L.para(doc, "Источник: %s. Данные на %s. Перед тренингом сверьте с сайтом и действующими тарифами Банка."
           % (P.SOURCE, P.SOURCE_DATE), italic=True, size=10.5)
    for name, rows in P.SECTIONS:
        L.title(doc, name, size=12, italic=False, after=3, align=L.LEFT)
        L.grid(doc, W3, P.HEADER, rows, size=size)


def appendix(doc, n, name, new_page=True):
    if new_page:
        L.page_break(doc)
    else:
        L.spacer(doc, 10)
    L.title(doc, "Приложение %d. %s" % (n, name), size=13, italic=False, align=L.LEFT)


def build_scenario():
    doc = L.new_document()
    L.title(doc, S.TITLE[0], size=14, after=0)
    L.title(doc, S.TITLE[1], size=14)
    L.title(doc, S.SUBTITLE.format(date=P.SOURCE_DATE), size=12, italic=False, after=10)

    L.kv_table(doc, S.PASSPORT)
    L.title(doc, "План дня", size=12, italic=False, after=3, align=L.LEFT)
    L.grid(doc, [1500, 5500, 3100], S.PLAN_HEADER, S.plan(), size=10.5, first_bold=False)

    L.page_break(doc)
    L.title(doc, "Как читать сценарий", size=12, italic=False, after=3, align=L.LEFT)
    L.markup(doc, doc, S.HOW_TO_READ[0][1])
    L.spacer(doc, 8)
    L.title(doc, "Что изменилось в этой редакции", size=12, italic=False, after=3, align=L.LEFT)
    L.bullets(doc, S.CHANGES)

    L.page_break(doc)
    for i, b in enumerate(S.BLOCKS):
        L.block(doc, b)
        if i in S.PAUSES:
            L.pause(doc, *S.PAUSES[i])

    appendix(doc, 1, "Шпаргалка по продуктам")
    crib(doc)

    appendix(doc, 2, "Ключ к упражнению «Рабочее место Сардора»")
    L.para(doc, S.WORKPLACE_TEXT, italic=True)
    L.para(doc, "Нарушения стандартов — 11:", bold=True, after=2)
    L.bullets(doc, S.WORKPLACE_KEY)

    appendix(doc, 3, "«Два дубля»: тексты сценок", new_page=False)
    L.title(doc, "Контакт (этап 1)", size=12, italic=False, after=3, align=L.LEFT)
    L.cards(doc, S.TAKES_CONTACT, cols=1, size=12)
    L.title(doc, "Презентация (этап 3)", size=12, italic=False, after=3, align=L.LEFT)
    L.para(doc, "Клиентка — Камола Рустамовна. На этапе вопросов она рассказала: стиральная машина нужна сейчас, "
                "зарплата через три недели, переплачивать не хочется.", italic=True)
    L.cards(doc, S.TAKES_PRESENTATION, cols=1, size=12)

    appendix(doc, 4, "Легенда тренера «Клиент-молчун»", new_page=False)
    L.markup(doc, doc, S.SILENT_CLIENT)

    appendix(doc, 5, "Ключи к карточкам клиентов и финальным кейсам")
    L.para(doc, "В кейсах нет единственно верного продукта. Ключ показывает, что должен выяснить сотрудник "
                "и какие решения подходят под задачу клиента.", italic=True)
    L.title(doc, "Карточки «Выясни задачу» (этап 2)", size=12, italic=False, after=3, align=L.LEFT)
    L.grid(doc, [3400, 6700], ["Карточка", "Что выяснить и что подходит"], S.KEYS_NEEDS, size=11)
    L.title(doc, "Финальные кейсы", size=12, italic=False, after=3, align=L.LEFT)
    L.grid(doc, [2300, 7800], ["Кейс", "Что выяснить и что подходит"], S.KEYS_FINAL, size=11)
    L.para(doc, S.KEYS_NOTE, italic=True, size=10.5)

    appendix(doc, 6, "Викторина")
    L.grid(doc, [500, 5400, 4200], ["№", "Вопрос", "Ответ"],
           [(str(i + 1), q, a) for i, (q, a) in enumerate(S.QUIZ)], size=11, first_bold=False)

    appendix(doc, 7, "Что обновить в презентации и рабочей тетради", new_page=False)
    L.para(doc, "Презентация и рабочая тетрадь к этой редакции не обновлялись. Ниже — что в них нужно изменить, "
                "чтобы они совпадали со сценарием.", italic=True)
    for name, items in S.SLIDES_TODO:
        L.title(doc, name, size=12, italic=False, after=3, align=L.LEFT)
        L.bullets(doc, items)

    path = os.path.join(OUT, "Trening_Aktivnye_prodazhi_scenarij.docx")
    doc.save(path)
    return path


def sheet(doc, n, name, note=None, new_page=True):
    if new_page:
        L.page_break(doc)
    L.title(doc, "Лист %d. %s" % (n, name), size=13, italic=False, align=L.LEFT, after=4)
    if note:
        L.para(doc, note, italic=True, size=11)


def case_body(c):
    obj = "\n".join("- " + o for o in c["objections"])
    return ("N: **Первая фраза:** %s\nN: **Если спросят:** %s\nN: **Что для вас важно (прямо не говорите):** %s\n"
            "N: **Ваши возражения:**\n%s\nN: **Согласитесь, если:** %s"
            % (c["first"], c["facts"], c["motive"], obj, c["agree"]))


def build_handouts():
    doc = L.new_document()
    L.title(doc, H.TITLE, size=14)
    L.title(doc, H.SUBTITLE.format(date=P.SOURCE_DATE), size=12, italic=False, after=10)
    L.grid(doc, [700, 3700, 2600, 3100], H.PRINT_HEADER, H.PRINT_LIST, size=11, first_bold=False)

    sheet(doc, 1, "«Базар»: карточки покупателей", H.BAZAAR_NOTE)
    L.cards(doc, H.BAZAAR, cols=2, min_height_mm=36, size=12)

    sheet(doc, 2, "«Рабочее место Сардора»",
          "Задание: найдите все нарушения стандартов рабочего места и составьте памятку «Пять минут до открытия».")
    L.cards(doc, [("Что видит клиент", "N: " + S.WORKPLACE_TEXT)], cols=1, size=13)
    L.grid(doc, [5050, 5050], ["Нарушения стандартов", "Памятка «Пять минут до открытия»"], [("", "")],
           size=12, heights=150)

    sheet(doc, 3, "Карточки клиентов «Выясни задачу»", H.NEEDS_NOTE)
    L.cards(doc, H.NEEDS, cols=2, min_height_mm=62, size=11)

    sheet(doc, 4, "Лист наблюдателя: контакт и выявление потребностей")
    L.grid(doc, [3300, 6800], None, H.OBSERVER_NEEDS_ROWS, size=11.5, heights=H.OBSERVER_NEEDS_HEIGHTS)
    L.para(doc, "Порядок обратной связи — 2 минуты:", bold=True, after=2)
    L.bullets(doc, H.OBSERVER_NEEDS_ORDER)

    sheet(doc, 5, "Задания командам «СПВ на продуктах Банка»", H.SPV_NOTE)
    L.cards(doc, H.SPV_TASKS, cols=2, min_height_mm=48, size=12)

    sheet(doc, 6, "Бланк «Банк ответов»")
    L.grid(doc, [3300, 6800], None, H.BANK_ROWS, size=12, heights=H.BANK_HEIGHTS)

    sheet(doc, 7, "Карточки «Финал за минуту»", H.FINAL_MINUTE_NOTE)
    L.cards(doc, [(a, "N: " + b) for a, b in H.FINAL_MINUTE], cols=3, min_height_mm=30, size=11)

    for i, c in enumerate(H.CASES):
        if i % 2 == 0:
            sheet(doc, 8, "Финальные кейсы — %d и %d из %d" % (c["n"], c["n"] + 1, len(H.CASES)), H.CASE_RULES)
        L.cards(doc, [("Карточка клиента. Кейс %d «%s». %s" % (c["n"], c["name"], c["client"]), case_body(c))],
                cols=1, size=11)
        L.cards(doc, [("Карточка сотрудника. Кейс %d" % c["n"],
                       "N: **Ситуация:** %s\nN: **Задача:** %s" % (c["staff"], H.STAFF_TASK))],
                cols=1, size=11)

    sheet(doc, 9, "Чек-лист наблюдателя: полная встреча")
    L.para(doc, "Сотрудник: ______________________     Кейс: ______     Наблюдатель: ______________________", after=6)
    rows = []
    for stage, items in H.CHECKLIST:
        for k, it in enumerate(items):
            rows.append((stage if k == 0 else "", it, ""))
    L.grid(doc, [2300, 6400, 1400], H.CHECK_HEADER, rows, size=11.5)
    L.para(doc, H.CHECK_SCALE, italic=True, size=11)
    L.grid(doc, [3300, 6800], None, H.CHECK_FOOT, size=11.5, heights=22)

    sheet(doc, 10, "Шпаргалка по продуктам")
    crib(doc)

    path = os.path.join(OUT, "Trening_Aktivnye_prodazhi_razdatka.docx")
    doc.save(path)
    return path


if __name__ == "__main__":
    for p in (build_scenario(), build_handouts()):
        print("OK", p)
