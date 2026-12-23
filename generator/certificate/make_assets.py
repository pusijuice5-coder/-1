# -*- coding: utf-8 -*-
"""Готовит фоны сертификата из картинок, сгенерированных в Magnific: обрезка под A4, белый фон, 300 dpi.

    python3 make_assets.py /папка/с/исходниками

В папке ждёт четыре файла (имена — ключи SOURCES). Исходники в репозитории не лежат — они по 5–14 МБ;
ниже записано, чем и по какому описанию каждый сделан, чтобы фон можно было перегенерировать.
"""
import os, sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = (3508, 2481)                    # A4 альбомный, 300 dpi
RATIO = 10693400 / 7562850             # пропорции листа в pptx

# файл-исходник -> (готовый фон, какую долю лишней ширины срезать слева (остальное — справа),
#                    точка белого или None, качество JPEG)
SOURCES = {
    # Nano Banana 3, 3:2: макет сертификата «гильош, как на банкнотах: розетка справа и лента понизу,
    # тёмно-зелёным #02691A и салатовым #4CEA4C по белому», затем правка «убрать весь текст», 4k.
    "guilloche.png": ("guilloche.jpg", 1.0, 248, 92),
    # Правка фона «гильош»: «вместо розетки — большая шестилучевая снежинка той же гильошной сеткой
    # и три маленькие снежинки в правом верхнем углу; ленту понизу и белый фон не менять», 4k.
    "guilloche_ny.png": ("guilloche_ny.jpg", 0.0, 248, 92),
    # Nano Banana 3, 3:2: макет «стеклянные 3D-арки и кольца #02691A / #4CEA4C на мятном фоне #DEECDD»,
    # затем правка «убрать весь текст, графику не менять», 4k.
    "glass.png": ("glass.jpg", 0.0, None, 90),
    # Правка фона «стекло»: «собрать из тех же стеклянных арок ёлку в пять ярусов со звездой, у основания
    # три стеклянных шара; фон и свет не менять», 4k.
    "glass_ny.png": ("glass_ny.jpg", 0.35, None, 90),
}


def crop_to_sheet(im, cut):
    w, h = im.size
    nw = int(round(h * RATIO))
    x0 = int(round((w - nw) * cut))
    return im.crop((x0, 0, x0 + nw, h))


def whiten(im, white):
    """Серый студийный фон -> чистый белый; насыщенные (зелёные) пиксели не трогаем."""
    a = np.asarray(im).astype(np.float32)
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    k = np.clip((sat - 0.06) / 0.14, 0, 1)[..., None]      # 0 — нейтральный фон, 1 — графика
    out = np.clip(a * 255.0 / white, 0, 255) * (1 - k) + a * k
    return Image.fromarray(out.round().astype(np.uint8))


def main(src_dir):
    os.makedirs(os.path.join(HERE, "assets"), exist_ok=True)
    for src, (dst, cut, white, q) in SOURCES.items():
        path = os.path.join(src_dir, src)
        if not os.path.exists(path):
            print("нет исходника, пропускаю:", src)
            continue
        im = crop_to_sheet(Image.open(path).convert("RGB"), cut)
        if white:
            im = whiten(im, white)
        im = im.resize(SIZE, Image.LANCZOS)
        out = os.path.join(HERE, "assets", dst)
        im.save(out, quality=q, optimize=True, progressive=True, subsampling=0 if white else 2)
        print("%-16s -> %-14s %5.2f МБ" % (src, dst, os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main(sys.argv[1])
