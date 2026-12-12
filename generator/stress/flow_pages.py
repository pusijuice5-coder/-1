# -*- coding: utf-8 -*-
"""Find the page on which every chapter of a flowing document starts.

usage: flow_pages.py <src.json> <document.pdf> <out_pages.json>

A chapter starts on a new page with its title band, so the page of a chapter is the first page (after the page of the
previous chapter) whose text begins with the title. The result {key: page} goes back to trainer_book.py, which prints
the contents and the cross-references «стр. N» with it.
"""
import json
import re
import subprocess
import sys


def norm(s):
    return re.sub(r'\s+', ' ', s.replace('\u00a0', ' ').replace('\u202f', ' ').replace('\u2011', '-')).strip()


def page_texts(pdf):
    out = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    pages = out.split('\f')
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def find(src, pdf):
    data = json.load(open(src, encoding='utf-8'))
    texts = [norm(t) for t in page_texts(pdf)]
    chapters = [c for c in data['pages'] if c.get('kind') != 'cover']
    pages, k = {}, 0
    start = 1 if data['pages'][0].get('kind') == 'cover' else 0
    for i in range(start, len(texts)):
        if k == len(chapters):
            break
        head = norm(chapters[k]['title'])[:24]
        if texts[i].startswith(head):
            pages[chapters[k]['key']] = i + 1
            k += 1
    missing = [c['key'] for c in chapters[k:]]
    return pages, missing, len(texts)


if __name__ == '__main__':
    src, pdf, out = sys.argv[1:4]
    pages, missing, total = find(src, pdf)
    json.dump(pages, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('pages', total, '| chapters found', len(pages), '| not found:', ', '.join(missing) or 'none')
    if missing:
        sys.exit(2)
