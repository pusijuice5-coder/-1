#!/usr/bin/env python3
"""Перекраска тестов (.quiz) и интерактивностей (.visuals) iSpring в цвета банка.

    python3 -I retint.py SRC_FILE DST_FILE

Файл iSpring — zip-архив; внутри document.json с цветами в виде чисел (0xRRGGBB).
Меняются только значения цветов по таблице ниже. Вопросы, ответы, баллы, логика, картинки,
порядок и имена файлов в архиве остаются байт-в-байт прежними.
"""
import json
import re
import sys
import zipfile

# исходный цвет → цвет банка
MAP = {
    0x141458: 0x173F35,  # тёмно-синий текст вопросов → тёмно-зелёный
    0x282860: 0x173F35,  # тёмно-синий фон титульного/итогового слайда и текст → тёмно-зелёный
    0x0D0D51: 0x173F35,  # кнопки плеера
    0x1F1F98: 0x02691A,  # кнопки при наведении
    0xDA7A6F: 0x4CEA4C,  # коралловое выделение на тёмном фоне → ярко-зелёное
    0x4D83EC: 0x02691A,  # акцент: выбранный ответ, фокус поля
    0x5C93E7: 0x2FB344,  # градиент кнопок на итоговом слайде
    0x437ED0: 0x1E9E3A,
    0x3674C5: 0x4CEA4C,  # обводка этих кнопок
    0x5B86D4: 0x02691A,
    0x5F8BD9: 0x02691A,
    0x5890CE: 0x02691A,
    0x8FB1D5: 0x2FB344,
    0x6497D5: 0x2FB344,
    0x3C7CCA: 0x1E9E3A,
    0x0000FF: 0x02691A,  # цвет ссылок
    0x528BDF: 0x02691A,
    0x0C0C31: 0x0F2B24,  # этапы интерактивности «процесс»: от тёмного к светлому
    0x17177F: 0x0A5224,
}
KEYS = r'"(c|C|cl|color)":(\d+)(?=[,}\]])'


def recolor(text):
    hits = {}

    def sub(m):
        v = int(m.group(2))
        if v in MAP:
            hits[v] = hits.get(v, 0) + 1
            return '"%s":%d' % (m.group(1), MAP[v])
        return m.group(0)

    return re.sub(KEYS, sub, text), hits


def strip_colors(o):
    if isinstance(o, dict):
        return {k: ('#' if k in ('c', 'C', 'cl', 'color') and isinstance(v, int) else strip_colors(v))
                for k, v in o.items()}
    if isinstance(o, list):
        return [strip_colors(v) for v in o]
    return o


def main():
    src, dst = sys.argv[1:3]
    zin = zipfile.ZipFile(src)
    total = {}
    with zipfile.ZipFile(dst, 'w') as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == 'document.json':
                text = data.decode('utf-8')
                new, total = recolor(text)
                # проверка: после перекраски документ отличается от исходного только цветами
                assert strip_colors(json.loads(new)) == strip_colors(json.loads(text))
                assert len(new.splitlines()) == len(text.splitlines())
                data = new.encode('utf-8')
            zi = zipfile.ZipInfo(info.filename, info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zi.create_system = info.create_system
            zout.writestr(zi, data)
    zcheck = zipfile.ZipFile(dst)
    assert zcheck.testzip() is None
    assert [i.filename for i in zcheck.infolist()] == [i.filename for i in zin.infolist()]
    for info in zin.infolist():
        if info.filename != 'document.json':
            assert zcheck.read(info.filename) == zin.read(info.filename), info.filename
    print('%s: заменено цветов %d (%s)' % (src.rsplit('/', 1)[-1], sum(total.values()),
                                           ', '.join('%06X×%d' % (k, n) for k, n in sorted(total.items()))))


if __name__ == '__main__':
    main()
