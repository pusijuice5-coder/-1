"""Фоновые градиентные пятна и подготовка фото из исходного курса.
Запуск: python3 -I assets.py <orig_media_dir> <out_dir>"""
import sys, os
import numpy as np
from PIL import Image

def glow(path, rgb, n=560, power=2.2, peak=255):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.sqrt((x - n / 2 + .5) ** 2 + (y - n / 2 + .5) ** 2) / (n / 2)
    a = np.clip(1 - r, 0, 1) ** power * peak
    rng = np.random.default_rng(7)
    a = np.clip(a + rng.uniform(-.5, .5, a.shape), 0, 255)      # дизеринг против полос
    im = np.zeros((n, n, 4), np.uint8)
    im[..., 0], im[..., 1], im[..., 2] = rgb
    im[..., 3] = a.astype(np.uint8)
    Image.fromarray(im, 'RGBA').save(path, optimize=True)

def main(media, out):
    os.makedirs(out, exist_ok=True)
    glow(os.path.join(out, 'glow_g.png'), (76, 234, 76))      # 4CEA4C
    glow(os.path.join(out, 'glow_t.png'), (0, 204, 158))      # 00CC9E
    glow(os.path.join(out, 'glow_d.png'), (2, 105, 26))       # 02691A
    # фото офиса банка (слайд 28/93): тот же кадр, что в исходнике — обрезка по центру и зеркало
    im = Image.open(os.path.join(media, 'image16.jpeg')).convert('RGB')
    w, h = im.size
    l, r = int(w * .17455), int(w * (1 - .14586))
    im = im.crop((l, 0, r, h)).transpose(Image.FLIP_LEFT_RIGHT)
    s = min(im.size); cx, cy = im.size[0] // 2, im.size[1] // 2
    im = im.crop((cx - s // 2, cy - s // 2, cx + s // 2, cy + s // 2)).resize((900, 900), Image.LANCZOS)
    im.save(os.path.join(out, 'photo_office.jpg'), quality=86)
    for name in ('image11.png', 'image21.png'):                # скан Положения (RU / UZ)
        Image.open(os.path.join(media, name)).save(os.path.join(out, 'doc_' + name), optimize=True)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
