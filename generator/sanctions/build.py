#!/usr/bin/env python3
"""Пересборка курса «Как уберечь Банк от санкций?» в фирменном стиле Ipak Yuli Bank (версия 2, «живая форма»).

    python3 -I build.py SRC_UNPACKED CONTENT_JSON ASSETS_DIR OUT_UNPACKED OUT_PPTX

SRC_UNPACKED  — распакованный исходный .pptx (не меняется);
CONTENT_JSON  — тексты и ссылки исходных слайдов (extract.py);
ASSETS_DIR    — логотип, иконки, фотографии, сканы документа;
OUT_UNPACKED  — куда положить распакованный результат; OUT_PPTX — готовый файл.

Что сохраняется как есть: 134 слайда, их номера и идентификаторы, заметки, привязки iSpring
(теги слайдов, тесты, интерактивы), макеты. Меняются: фигуры слайдов, тема (цвета, шрифт Manrope),
фон образцов, переходы и анимация появления.
"""
import json
import os
import re
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image  # noqa: E402

import parts  # noqa: E402
from ox import Slide  # noqa: E402
from slides import BUILDERS, HOVER_BASE, HOVER_STATE, OFF  # noqa: E402

FILES = {'photo_cover': 'photo_cover.jpg', 'photo_client': 'photo_client.jpg',
         'doc_ru': 'doc_image11.png', 'doc_uz': 'doc_image21.png'}
SEQ_NEXT = set(range(38, 44)) | {56, 57, 58} | set(range(64, 68))      # продолжения пошаговых серий
RU_LAST = 69


class Media(dict):
    """key → имя файла в ppt/media; файл копируется при первом обращении."""

    def __init__(self, assets, out_media):
        super().__init__()
        self.assets, self.out = assets, out_media

    def __missing__(self, key):
        fn = FILES.get(key, key + '.png')
        src = os.path.join(self.assets, fn)
        if not os.path.exists(src):
            raise KeyError('нет файла для %s: %s' % (key, src))
        target = 'iyb_' + fn.replace('.jpg', '.jpeg')
        shutil.copyfile(src, os.path.join(self.out, target))
        self[key] = target
        return target


class Ctx:
    pass


def rd(p):
    with open(p, encoding='utf8') as f:
        return f.read()


def wr(p, s):
    with open(p, 'w', encoding='utf8') as f:
        f.write(s)


def build_slides(src, out, content, assets):
    media = Media(assets, os.path.join(out, 'ppt', 'media'))
    sizes = {}
    for key, fn in FILES.items():
        sizes[key] = Image.open(os.path.join(assets, fn)).size
        if key.startswith('photo_'):
            parts.PHOTO_SIZE[key] = sizes[key]
    module = None
    done, small = [], []
    stats = {'fx': 0, 'fx_slides': 0, 'morphed': 0}
    prev_bang, prev_n = set(), 0
    for s in content:
        n = s['n']
        base = n if n <= RU_LAST else n - OFF
        head = [b['text'].strip() for b in s['blocks'] if b['pos'][1] < 0.5 and b['text'].strip()]
        module = s['module'] or (head[0] if head and s['kind'] == 'normal' else module)
        if s['kind'] != 'normal' or base not in BUILDERS:
            continue
        if n > RU_LAST and base < 5:
            continue
        fn = BUILDERS[base]
        X = Ctx()
        X.module = parts.nbsp(module.replace('/', ' / ') if base in (1, 2, 3, 4) else module)
        X.progress = (base - 4) / 65 if base >= 5 else None
        X.base = base
        X.anim = base not in HOVER_STATE and base not in HOVER_BASE   # на парах «кнопка — наведение» без появлений
        X.lang = 'ru' if n <= RU_LAST else 'uz'
        X.off = 0 if n <= RU_LAST else OFF
        X.c = content
        X.sizes = sizes
        sl = Slide(n, lang=X.lang, media=media)
        fn(sl, s, X)
        # Фигура, у которой на предыдущем слайде есть пара с тем же именем «!!…», приходит трансформацией:
        # анимацию появления с неё снимаем, иначе в PowerPoint она бы сначала исчезла и появилась заново.
        by_id = dict(re.findall(r'<p:cNvPr id="(\d+)" name="([^"]*)"', ''.join(sl.sp)))
        carried = prev_bang if prev_n == n - 1 else set()
        before = len(sl.fx_list)
        sl.fx_list = [f for f in sl.fx_list if f[0] == 'pulse' or by_id.get(str(f[1]), '') not in carried]
        stats['morphed'] += before - len(sl.fx_list)
        prev_bang, prev_n = {v for v in by_id.values() if v.startswith('!!')}, n

        path = os.path.join(src, 'ppt', 'slides', 'slide%d.xml' % n)
        orig = rd(path)
        tail = orig[orig.index('</p:spTree>') + len('</p:spTree>'):orig.index('</p:cSld>')]
        after = orig[orig.index('</p:clrMapOvr>'):]
        adv = '0' if re.search(r'<p:transition[^>]*advClick="0"', after) else None
        dur = 350 if base in HOVER_STATE else 600 if base in HOVER_BASE else 900 if base in SEQ_NEXT else 1150
        wr(os.path.join(out, 'ppt', 'slides', 'slide%d.xml' % n), sl.xml(tail, dur=dur, adv=adv))

        rpath = os.path.join(src, 'ppt', 'slides', '_rels', 'slide%d.xml.rels' % n)
        keep_ids = set(re.findall(r'r:id="(rId\d+)"', tail))
        rels = []
        for m in re.finditer(r'<Relationship [^>]*/>', rd(rpath)):
            r = m.group(0)
            rid = re.search(r'Id="([^"]*)"', r).group(1)
            typ = re.search(r'Type="[^"]*/([^"/]*)"', r).group(1)
            if typ in ('slideLayout', 'notesSlide') or (typ == 'tags' and rid in keep_ids):
                rels.append(r)
        for rid, typ, target, ext in sl.rels:
            rels.append('<Relationship Id="%s" Type="%s" Target="%s"%s/>'
                        % (rid, typ, target.replace('&', '&amp;'), ' TargetMode="External"' if ext else ''))
        wr(os.path.join(out, 'ppt', 'slides', '_rels', 'slide%d.xml.rels' % n),
           '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
           + ''.join(rels) + '</Relationships>')
        done.append(n)
        names = re.findall(r'<p:cNvPr id="\d+" name="(!![^"]*)"', ''.join(sl.sp))
        dup = sorted({x for x in names if names.count(x) > 1})
        assert not dup, 'слайд %d: повтор имён %s' % (n, dup)
        ids = set(sl.kind)
        assert all(i in ids for _, i, _ in sl.fx_list), 'слайд %d: анимация без фигуры' % n
        stats['fx'] += len(sl.fx_list)
        stats['fx_slides'] += 1 if sl.fx_list else 0
        long = [pt for pt, ln in sl.pts if ln >= 40 and pt != 12]      # 12 пт — только подпись модуля в шапке
        if long and min(long) < 15:
            small.append((n, min(long)))
    print('текст мельче 15 пт:', small)
    print('эффектов появления: %(fx)d на %(fx_slides)d слайдах; снято с фигур, приходящих трансформацией: %(morphed)d' % stats)
    return done


SCHEME = ('<a:clrScheme name="Ipak Yuli Bank"><a:dk1><a:srgbClr val="173F35"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/>'
          '</a:lt1><a:dk2><a:srgbClr val="02691A"/></a:dk2><a:lt2><a:srgbClr val="F9F9F9"/></a:lt2>'
          '<a:accent1><a:srgbClr val="4CEA4C"/></a:accent1><a:accent2><a:srgbClr val="02691A"/></a:accent2>'
          '<a:accent3><a:srgbClr val="00CC9E"/></a:accent3><a:accent4><a:srgbClr val="C1DFC4"/></a:accent4>'
          '<a:accent5><a:srgbClr val="DEECDD"/></a:accent5><a:accent6><a:srgbClr val="F8485E"/></a:accent6>'
          '<a:hlink><a:srgbClr val="02691A"/></a:hlink><a:folHlink><a:srgbClr val="02691A"/></a:folHlink>'
          '</a:clrScheme>')


def restyle_theme(out):
    """Тема: цвета банка, Manrope в заголовках и тексте; фон образцов — светлый."""
    tdir = os.path.join(out, 'ppt', 'theme')
    for fn in sorted(os.listdir(tdir)):
        p = os.path.join(tdir, fn)
        x = rd(p)
        x = re.sub(r'<a:clrScheme .*?</a:clrScheme>', SCHEME, x, count=1, flags=re.S)
        x = re.sub(r'(<a:majorFont><a:latin typeface=")[^"]*("[^>]*/>)', r'\1Manrope"/>', x, count=1)
        x = re.sub(r'(<a:minorFont><a:latin typeface=")[^"]*("[^>]*/>)', r'\1Manrope"/>', x, count=1)
        x = re.sub(r'(<a:fontScheme name=")[^"]*(")', r'\1Ipak Yuli Bank\2', x, count=1)
        if fn != 'theme3.xml':
            x = re.sub(r'(<a:theme [^>]*name=")[^"]*(")', r'\1Ipak Yuli Bank\2', x, count=1)
        wr(p, x)
    mdir = os.path.join(out, 'ppt', 'slideMasters')
    for fn in os.listdir(mdir):
        if fn.endswith('.xml'):
            p = os.path.join(mdir, fn)
            x = rd(p)
            x = re.sub(r'(<p:bg><p:bgPr><a:solidFill><a:srgbClr val=")0B0A50(")', r'\1F9F9F9\2', x, count=1)
            wr(p, x)


PLAYER = {'#0D0D51': '#173F35', '#1F1F98': '#02691A', '#D7D7D7': '#EDEFEE'}   # шрифт плеера не трогаем


def restyle_player(out):
    """Плеер iSpring (настройки лежат в теге презентации): кнопки и фон страницы — в цвета банка."""
    p = os.path.join(out, 'ppt', 'tags', 'tag1.xml')
    x = rd(p)
    assert 'ISPRING_PLAYERS_CUSTOMIZATION' in x
    hits = {}
    for a, b in PLAYER.items():
        hits[a[-24:]] = x.count(a)
        x = x.replace(a, b)
    wr(p, x)
    return hits


def prune(out):
    """Удаляет части пакета, на которые больше никто не ссылается (старые картинки, теги старых фигур)."""
    seen, todo = set(), ['']

    def rels_of(part):
        d, b = os.path.split(part)
        return os.path.join(d, '_rels', b + '.rels') if part else '_rels/.rels'

    while todo:
        part = todo.pop()
        rp = os.path.join(out, rels_of(part))
        if not os.path.exists(rp):
            continue
        for m in re.finditer(r'<Relationship [^>]*/>', rd(rp)):
            r = m.group(0)
            if 'TargetMode="External"' in r:
                continue
            t = re.search(r'Target="([^"]*)"', r).group(1)
            tp = t.lstrip('/') if t.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(part), t))
            if tp not in seen:
                seen.add(tp)
                todo.append(tp)
    removed = []
    for d in ('ppt/media', 'ppt/tags'):
        for fn in sorted(os.listdir(os.path.join(out, d))):
            rel = d + '/' + fn
            if os.path.isfile(os.path.join(out, rel)) and rel not in seen:
                os.remove(os.path.join(out, rel))
                removed.append(rel)
    ct = os.path.join(out, '[Content_Types].xml')
    x = rd(ct)
    for rel in removed:
        x = x.replace('<Override PartName="/%s" ContentType="application/vnd.openxmlformats-officedocument.'
                      'presentationml.tags+xml"/>' % rel, '')
    wr(ct, x)
    left = [r for r in removed if '"/%s"' % r in x]
    assert not left, left
    return removed


def pack(out, pptx):
    if os.path.exists(pptx):
        os.remove(pptx)
    names = []
    for root, _, files in os.walk(out):
        for fn in files:
            names.append(os.path.relpath(os.path.join(root, fn), out).replace(os.sep, '/'))
    names.sort(key=lambda n: (n != '[Content_Types].xml', not n.startswith('_rels/'), n))
    with zipfile.ZipFile(pptx, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n in names:
            store = n.lower().endswith(('.png', '.jpeg', '.jpg'))
            z.write(os.path.join(out, n), n, zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED)


def retint_placeholders(src, out, slides):
    """Заставки тестов и интерактивностей (картинка-снимок на нетронутом слайде): синий → зелёный банка.
    Меняются только синие пиксели картинки; сам тест iSpring хранит отдельно, его перекрашивает retint.py."""
    import numpy as np
    from PIL import Image
    seen = []
    for n in slides:
        rels = rd(os.path.join(src, 'ppt', 'slides', '_rels', 'slide%d.xml.rels' % n))
        for t in re.findall(r'Target="\.\./media/([^"]+)"', rels):
            f = os.path.join(out, 'ppt', 'media', t)
            if t in seen or not os.path.exists(f):
                continue
            im = Image.open(os.path.join(src, 'ppt', 'media', t))
            if im.size[0] < 200:
                continue
            a = np.asarray(im.convert('HSV')).astype('float32')
            hue = a[..., 0] * 360 / 255
            blue = (hue > 195) & (hue < 285) & (a[..., 1] > 50)
            a[..., 0] = np.where(blue, 163 * 255 / 360, a[..., 0])
            a[..., 2] = np.where(blue & (a[..., 2] < 140), a[..., 2] * 0.72, a[..., 2])
            Image.fromarray(a.clip(0, 255).astype('uint8'), 'HSV').convert('RGB').save(f, optimize=True)
            seen.append(t)
    return seen


def main():
    src, cjson, assets, out, pptx = sys.argv[1:6]
    with open(cjson, encoding='utf8') as f:
        content = json.load(f)
    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(src, out)
    done = build_slides(src, out, content, assets)
    restyle_theme(out)
    print('плеер iSpring, замен:', restyle_player(out))
    untouched = [s['n'] for s in content if s['n'] not in done]
    print('заставки тестов перекрашены:', retint_placeholders(src, out, untouched))
    removed = prune(out)
    thumb = os.path.join(assets, 'thumbnail.jpeg')
    if os.path.exists(thumb):
        shutil.copyfile(thumb, os.path.join(out, 'docProps', 'thumbnail.jpeg'))
    pack(out, pptx)
    print('слайдов пересобрано: %d из %d; не тронуты: %s' % (
        len(done), len(content), [s['n'] for s in content if s['n'] not in done]))
    print('удалено осиротевших частей: %d' % len(removed))
    print('исправленные опечатки:', parts.TYPO_HITS)
    print('восстановленные ссылки:', parts.LINK_HITS)
    print('неразрывных пробелов поставлено:', parts.NB_HITS[0])
    print('ЗАГЛАВНЫЕ → обычный регистр:')
    for a, b in sorted(parts.CASES):
        print('   %s → %s' % (a, b))
    print('склеенные абзацы:')
    for a, b in sorted(parts.JOINS):
        print('   …%s ⏎ %s…' % (a, b))


if __name__ == '__main__':
    main()
