# -*- coding: utf-8 -*-
"""Собирает фоны сертификата в фирменном стиле Ipak Yuli Bank: «нити» понизу и 3D-объекты в полоску.

Стиль снят с баннеров на сайте банка (ipakyulibank.uz): плотный зелёный #02691A, вертикальные полосы
разной высоты, растущие снизу, и глянцевые объекты в диагональную салатово-зелёную полоску.

    python3 make_assets.py

Фон и полосы рисует сам скрипт — точным цветом и в 300 dpi. Объекты лежат в assets/src/ вырезанными
на прозрачном фоне; они сгенерированы в Magnific (Nano Banana 3) по образцу баннеров банка:
  cap.webp — «академическая шапочка с кистью, большая звезда и шар, глянцевые, в диагональную полоску
             салатового и тёмно-зелёного, как объекты на образцах»;
  ny.webp  — «ёлка из трёх конусов в ту же полоску со звездой, подарок с бантом, два шара на нитях,
             несколько снежинок».
Затем: увеличение 2x (Magnific, ultra-sublime) и удаление фона.
"""
import os, random

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W_MM, H_MM = 10693400 / 36000, 7562850 / 36000      # лист pptx: 297.04 x 210.08 мм
SIZE = (3508, 2481)                                 # 300 dpi
S = SIZE[0] / W_MM                                  # пикселей в миллиметре

GREEN = (2, 105, 26)                                # #02691A — фон баннеров и логотип
BRIGHT = (60, 203, 66)                              # низ полос на баннерах банка
LIME = (76, 234, 76)                                # #4CEA4C
WHITE = (255, 255, 255)

PERIOD, BAR = 5.0, 3.0                              # шаг и ширина полосы, мм

# вариант -> фон, цвет полос внизу, насколько полосы проявляются, тень под объектами (цвет, плотность)
VARIANTS = {
    "green": dict(base=GREEN, bright=BRIGHT, power=1.0, shadow=((1, 52, 13), 0.50)),
    "light": dict(base=WHITE, bright=LIME, power=0.42, shadow=((16, 70, 30), 0.11)),
}
# объект -> файл, ширина на листе (мм), отступ справа (мм), верх (мм; None — по центру cy)
OBJECTS = {
    "thanks": dict(src="cap.webp", width=112.0, right=13.0, top=None, cy=99.0),
    "ny": dict(src="ny.webp", width=101.0, right=14.0, top=0.0, cy=None),      # нити шаров уходят за верхний край
}


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def stripes(seed=7):
    """Сила полос 0..1 для каждой точки листа. Слева, под текстом и подписью, полосы низкие,
    к объекту справа — вырастают: текст остаётся на чистом фоне."""
    w, h = SIZE
    rnd = random.Random(seed)
    k = np.zeros((h, w), np.float32)
    ys = np.arange(h, dtype=np.float32)[:, None]
    n = int(W_MM / PERIOD / 2) + 2
    for i in range(-n, n + 1):
        x0 = (W_MM / 2 - BAR / 2 + i * PERIOD) * S          # полоса по центру листа, остальные — от неё
        x1 = x0 + BAR * S
        if x1 <= 0 or x0 >= w:
            continue
        xc = (x0 + x1) / 2 / w
        top = (0.865 - 0.34 * smoothstep(0.30, 1.0, xc) + rnd.uniform(-0.03, 0.03)) * h
        a, b = max(0, int(np.floor(x0))), min(w, int(np.ceil(x1)))
        cover = np.clip(np.minimum(np.arange(a, b) + 1, x1) - np.maximum(np.arange(a, b), x0), 0, 1)   # сглаженные края
        t = np.clip((ys - top) / (h - top), 0, 1)
        k[:, a:b] = np.maximum(k[:, a:b], (t ** 0.6) * cover[None, :])
    return k


def background(variant, k):
    v = VARIANTS[variant]
    base, bright = np.array(v["base"], np.float32), np.array(v["bright"], np.float32)
    a = base + (bright - base) * (k[..., None] * v["power"])
    return Image.fromarray(a.round().astype(np.uint8), "RGB")


def place(bg, variant, kind):
    o, (col, dens) = OBJECTS[kind], VARIANTS[variant]["shadow"]
    obj = Image.open(os.path.join(HERE, "assets", "src", o["src"])).convert("RGBA")
    w = int(round(o["width"] * S))
    obj = obj.resize((w, int(round(obj.size[1] * w / obj.size[0]))), Image.LANCZOS)
    x = int(round((W_MM - o["right"]) * S)) - w
    y = int(round(o["top"] * S)) if o["top"] is not None else int(round(o["cy"] * S - obj.size[1] / 2))
    # мягкая тень: размытый силуэт, сдвинутый вниз-вправо
    pad = int(8 * S)
    sil = Image.new("L", (obj.size[0] + 2 * pad, obj.size[1] + 2 * pad), 0)
    sil.paste(obj.getchannel("A"), (pad, pad))
    sil = sil.filter(ImageFilter.GaussianBlur(2.6 * S)).point(lambda p: int(p * dens))
    out = bg.convert("RGBA")
    sh = Image.new("RGBA", sil.size, col + (0,))
    sh.putalpha(sil)
    out.alpha_composite(sh, (x - pad + int(1.2 * S), y - pad + int(3.0 * S)),
                        (0, max(0, pad - y - int(3.0 * S))) if y - pad + int(3.0 * S) < 0 else (0, 0))
    out.alpha_composite(obj, (x, y))
    return out.convert("RGB")


def main():
    k = stripes()
    for variant in VARIANTS:
        bg = background(variant, k)
        for kind in OBJECTS:
            name = variant + ("" if kind == "thanks" else "_" + kind) + ".jpg"
            out = os.path.join(HERE, "assets", name)
            place(bg, variant, kind).save(out, quality=92, optimize=True, progressive=True, subsampling=0)
            print("%-14s %5.2f МБ" % (name, os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main()
