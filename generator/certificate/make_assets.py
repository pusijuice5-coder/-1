# -*- coding: utf-8 -*-
"""Собирает фоны сертификата Учебного центра Ipak Yuli Bank: «нити» понизу и эмблема-награда по центру.

Сертификат — документ, а не открытка: на листе рамка (вектор в образце слайда, см. build_cert.py),
внутри неё понизу — полоса тонких фирменных «нитей», ниже к центру и выше к краям, а в центре
внизу, на месте печати, — небольшая глянцевая эмблема в диагональную салатово-зелёную полоску,
как объекты на баннерах банка (ipakyulibank.uz).

    python3 make_assets.py

Фон и «нити» рисует сам скрипт — точным цветом и в 300 dpi. Эмблемы лежат в assets/src/ вырезанными
на прозрачном фоне; они сгенерированы в Magnific (Nano Banana 3) по образцу баннеров банка:
  rosette.webp — «наградная розетка: круглый плиссированный медальон со звездой в центре и двумя
                 лентами, глянцевая, в диагональную полоску салатового и тёмно-зелёного»;
  bauble.webp  — «ёлочный шар с бантом и двумя еловыми веточками, в ту же полоску»;
  snow1–4.webp — снежинки из прежней новогодней иллюстрации.
Фон у эмблем удалён там же, в Magnific.
"""
import os, random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W_MM, H_MM = 10693400 / 36000, 7562850 / 36000      # лист pptx: 297.04 x 210.08 мм
SIZE = (3508, 2481)                                 # 300 dpi
S = SIZE[0] / W_MM                                  # пикселей в миллиметре

GREEN = (2, 105, 26)                                # #02691A — фон баннеров и логотип
BRIGHT = (60, 203, 66)                              # низ полос на баннерах банка
LIME = (76, 234, 76)                                # #4CEA4C
WHITE = (255, 255, 255)

BAND = 12.0                                         # отступ полосы «нитей» от края листа (рамка — на 9 мм)
BAND_R = 4.0                                        # скругление её углов
PERIOD, BAR = 3.0, 1.5                              # шаг и толщина нити, мм
H_MIN, H_MAX = 8.0, 25.0                            # высота нитей в центре и у краёв, мм

# вариант -> фон, цвет нитей внизу, насколько они проявляются, тень под эмблемой (цвет, плотность)
VARIANTS = {
    "light": dict(base=WHITE, bright=LIME, power=0.50, shadow=((16, 70, 30), 0.16)),
    "green": dict(base=GREEN, bright=BRIGHT, power=1.0, shadow=((1, 52, 13), 0.50)),
}
CX = W_MM / 2
# вид -> что стоит на листе: (файл, центр x, центр y, высота, поворот) в мм и градусах
OBJECTS = {
    "thanks": [("rosette.webp", CX, 169.5, 41.0, 0)],
    "ny": [("bauble.webp", CX, 169.0, 39.0, 0),
           ("snow1.webp", 34.0, 31.0, 11.0, 0), ("snow3.webp", 52.0, 45.5, 6.5, 20), ("snow4.webp", 25.5, 51.0, 5.0, 0),
           ("snow2.webp", W_MM - 35.0, 33.0, 9.5, 15), ("snow4.webp", W_MM - 55.0, 25.0, 5.5, 30),
           ("snow3.webp", W_MM - 26.0, 53.0, 7.0, 0),
           ("snow2.webp", CX - 31.0, 161.0, 6.0, 40), ("snow1.webp", CX + 31.5, 176.0, 5.0, 10)],
}


def threads(seed=7):
    """Сила нитей 0..1 для каждой точки листа: полоса понизу внутри рамки, в центре низкая
    (там стоит эмблема), к краям выше."""
    w, h = SIZE
    rnd = random.Random(seed)
    k = np.zeros((h, w), np.float32)
    ys = np.arange(h, dtype=np.float32)[:, None]
    x_l, x_r, y_b = BAND * S, (W_MM - BAND) * S, (H_MM - BAND) * S
    half = W_MM / 2 - BAND
    n = int(half / PERIOD) + 1
    for i in range(-n, n + 1):
        x0 = (W_MM / 2 - BAR / 2 + i * PERIOD) * S          # нить по центру листа, остальные — от неё
        x1 = x0 + BAR * S
        if x0 < x_l or x1 > x_r:
            continue
        hgt = H_MIN + (H_MAX - H_MIN) * (abs(i * PERIOD) / half) ** 1.5 + rnd.uniform(-2.2, 2.2)
        top = y_b - hgt * S
        a, b = int(np.floor(x0)), int(np.ceil(x1))
        cover = np.clip(np.minimum(np.arange(a, b) + 1, x1) - np.maximum(np.arange(a, b), x0), 0, 1)   # сглаженные края
        t = np.clip((ys - top) / (y_b - top), 0, 1)
        k[:, a:b] = np.maximum(k[:, a:b], (t ** 0.6) * cover[None, :])
    # обрезаем полосу по скруглённому прямоугольнику, вписанному в рамку
    m = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((x_l * 2, BAND * S * 2, x_r * 2, y_b * 2), radius=BAND_R * S * 2, fill=255)
    return k * (np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255.0)


def background(variant, k):
    v = VARIANTS[variant]
    base, bright = np.array(v["base"], np.float32), np.array(v["bright"], np.float32)
    a = base + (bright - base) * (k[..., None] * v["power"])
    return Image.fromarray(a.round().astype(np.uint8), "RGB")


def place(out, variant, src, cx, cy, hgt, rot):
    """Ставит вырезанный объект на лист с мягкой тенью; размер тени — по размеру объекта."""
    col, dens = VARIANTS[variant]["shadow"]
    obj = Image.open(os.path.join(HERE, "assets", "src", src)).convert("RGBA")
    if rot:
        obj = obj.rotate(rot, Image.BICUBIC, expand=True)
    h = int(round(hgt * S))
    obj = obj.resize((int(round(obj.size[0] * h / obj.size[1])), h), Image.LANCZOS)
    x, y = int(round(cx * S - obj.size[0] / 2)), int(round(cy * S - obj.size[1] / 2))
    blur, dx, dy = 0.065 * hgt * S, int(0.03 * hgt * S), int(0.075 * hgt * S)
    pad = int(3 * blur) + 2
    sil = Image.new("L", (obj.size[0] + 2 * pad, obj.size[1] + 2 * pad), 0)
    sil.paste(obj.getchannel("A"), (pad, pad))
    sil = sil.filter(ImageFilter.GaussianBlur(blur)).point(lambda p: int(p * dens))
    sh = Image.new("RGBA", sil.size, col + (0,))
    sh.putalpha(sil)
    out.alpha_composite(sh, (x - pad + dx, y - pad + dy))
    out.alpha_composite(obj, (x, y))


def main():
    k = threads()
    for variant in VARIANTS:
        bg = background(variant, k)
        for kind, objs in OBJECTS.items():
            out = bg.convert("RGBA")
            for o in objs:
                place(out, variant, *o)
            name = variant + ("" if kind == "thanks" else "_" + kind) + ".jpg"
            path = os.path.join(HERE, "assets", name)
            out.convert("RGB").save(path, quality=92, optimize=True, progressive=True, subsampling=0)
            print("%-14s %5.2f МБ" % (name, os.path.getsize(path) / 1e6))


if __name__ == "__main__":
    main()
