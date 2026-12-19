#!/usr/bin/env python3
"""Упаковка проекта iSpring: презентация + папка ресурсов, как в исходном архиве.

    python3 -I pack.py NEW_PPTX RETINTED_DIR ORIG_PROJECT_DIR OUT_ZIP [EXTRA_DIR]

ORIG_PROJECT_DIR — распакованный исходный архив (в нём .pptx и одноимённая папка ресурсов).
Из него берутся имена и структура; .pptx заменяется на NEW_PPTX, тесты и интерактивности —
на перекрашенные из RETINTED_DIR (если там есть файл с тем же именем).
EXTRA_DIR — необязательная папка, которая кладётся в корень архива как есть (шрифты и памятка).
"""
import os
import sys
import time
import zipfile


def main():
    pptx, res, orig, out = sys.argv[1:5]
    extra = sys.argv[5] if len(sys.argv) > 5 else None
    names = [n for n in os.listdir(orig) if n.lower().endswith('.pptx')]
    assert len(names) == 1, names
    folder = names[0][:-5]
    assert os.path.isdir(os.path.join(orig, folder)), folder
    now = time.localtime()[:6]
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(pptx, names[0], zipfile.ZIP_STORED)
        for root, dirs, files in sorted(os.walk(os.path.join(orig, folder))):
            dirs.sort()
            rel = os.path.relpath(root, orig).replace(os.sep, '/')
            if not files and not dirs:
                zi = zipfile.ZipInfo(rel + '/', now)
                zi.external_attr = 0x10
                z.writestr(zi, b'')
            for fn in sorted(files):
                alt = os.path.join(res, fn)
                src = alt if os.path.exists(alt) else os.path.join(root, fn)
                store = fn.lower().endswith(('.quiz', '.visuals'))
                z.write(src, rel + '/' + fn, zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED)
        if extra:
            base = os.path.basename(os.path.normpath(extra))
            for fn in sorted(os.listdir(extra)):
                z.write(os.path.join(extra, fn), base + '/' + fn, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for i in z.infolist():
            print('%9d  %s' % (i.file_size, i.filename))


if __name__ == '__main__':
    main()
