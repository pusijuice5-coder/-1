# -*- coding: utf-8 -*-
"""Check a built document of numbered sheets (workbook, forms) against its source.

usage: check_sheets.py <src.json> <out.pdf> <out.docx> [--pages N] [--gates 6,7,8,17] [--final] [--slides] [--skip-slides 15-В] [--last 26]

Hard checks (any failure -> exit code 1):
  1. the PDF has one page per sheet (and --pages N of them);
  2. the title of sheet N stands on PDF page N, the footer of that page says «стр. N» (a cover has no footer);
  3. no text is lost: every string of a sheet is found on its PDF page;
  4. every «стр. X» in the texts points to an existing sheet (1..--last), and not to the sheet it stands on;
  5. sheets from --gates carry the «не печатаем» note, others do not; with --final no sheet carries it;
  6. --slides: the `slides` lists agree with slide_map.MAP in both directions;
  7. typography: no double spaces, straight quotes, three dots, hyphen instead of a dash; «», () and [] are paired;
  8. the docx has one section per sheet and no font other than Inter.
Report (not a failure): the fields in square brackets on every sheet - what the bank still has to fill in.
"""
import json
import os
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decklib import typo   # noqa: E402

SKIP = {'t', 'file', 'tone', 'fill', 'fills', 'dir', 'k', 'align', 'id', 'kind', 'key', 'valign', 'color', 'icon',
        'slides', 'marks', 'tints', 'first', 'n', 'h'}
# slides that use a sheet without printing «Тетрадь: стр. N» on the slide
EXTRA_SLIDES = {('1', 1), ('5', 4)}


def strings(x, key=None, out=None):
    """Every text of a sheet, in the order of the source."""
    if out is None:
        out = []
    if isinstance(x, str):
        if key not in SKIP and x and x != 'fill':
            out.append(x)
    elif isinstance(x, list):
        for v in x:
            strings(v, key, out)
    elif isinstance(x, dict):
        for k, v in x.items():
            strings(v, k, out)
    return out


def norm(s):
    s = s.replace('**', '')
    return re.sub(r'\s+', '', s).casefold()


def clean(s):
    s = s[1:] if s.startswith('~') else s
    return s.replace('**', '')


def pdf_pages(pdf):
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    return [subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), '-enc', 'UTF-8', pdf, '-'], capture_output=True, text=True).stdout
            for i in range(1, n + 1)]


def main():
    args = sys.argv[1:]
    src, pdf, docx = args[:3]
    opt = lambda name, dflt=None: (args[args.index(name) + 1] if name in args else dflt)   # noqa: E731
    final = '--final' in args
    want_pages = opt('--pages')
    gates = {int(x) for x in opt('--gates', '').split(',') if x}
    data = json.load(open(src, encoding='utf-8'))
    pages = data['pages']
    last = int(opt('--last', max(p['n'] for p in pages)))
    texts = pdf_pages(pdf)
    bad = []
    info = []

    # 1
    if len(texts) != len(pages):
        bad.append('PDF pages %d != sheets %d' % (len(texts), len(pages)))
    if want_pages and len(pages) != int(want_pages):
        bad.append('sheets %d != expected %s' % (len(pages), want_pages))

    refs = []
    fields = []
    for i, pg in enumerate(pages):
        n = pg['n']
        raw = texts[i] if i < len(texts) else ''
        body = norm(raw)
        # 2
        if norm(typo(pg['title'])) not in body:
            bad.append('sheet %d: title not on its page' % n)
        if pg.get('kind') != 'cover':
            tail = norm(raw[-200:])
            if not tail.endswith(norm('стр. %d' % n)):
                bad.append('sheet %d: footer does not end with «стр. %d»: %r' % (n, n, raw[-40:]))
        # 3 + 5
        ss = strings({k: v for k, v in pg.items() if k != 'gate'})
        for s in ss:
            if norm(typo(clean(s))) not in body:
                bad.append('sheet %d: text lost: %s' % (n, s[:70]))
        gate = pg.get('gate')
        has_note = bool(gate) and norm(typo(gate)) in body
        if (n in gates) != bool(gate):
            bad.append('sheet %d: gate in the source = %s, expected %s' % (n, bool(gate), n in gates))
        if gate and has_note == final:
            bad.append('sheet %d: gate note %s (final=%s)' % (n, 'printed' if has_note else 'missing', final))
        allss = ss + ([gate] if gate else [])
        # 4
        for s in allss:
            for m in re.finditer(r'стр\.\s(\d+)(?:[–-](\d+))?((?:(?:,| и)\s\d+)*)', s):
                nums = [int(m.group(1))] + ([int(m.group(2))] if m.group(2) else []) + [int(x) for x in re.findall(r'\d+', m.group(3) or '')]
                for x in nums:
                    if not 1 <= x <= last:
                        bad.append('sheet %d: «%s» points outside 1..%d' % (n, m.group(0), last))
                    elif x == n and not m.group(2) and 'Что где' not in ' '.join(ss[:40]):
                        bad.append('sheet %d: «%s» points to the sheet itself' % (n, m.group(0)))
                    else:
                        refs.append((n, x, s[:60]))
            # 7
            t = clean(s)
            for pat, name in ((r'  ', 'double space'), (r'"', 'straight quote'), (r"'", 'apostrophe'), (r'\.\.\.', 'three dots'),
                              (r'\s-\s', 'hyphen as a dash'), (r'\s—\S|\S—\s(?!$)', 'dash without a space')):
                if re.search(pat, t):
                    bad.append('sheet %d: %s: %s' % (n, name, t[:70]))
            for a, b in ('«»', '()', '[]'):
                if t.count(a) != t.count(b):
                    bad.append('sheet %d: unpaired %s%s: %s' % (n, a, b, t[:70]))
            for m in re.finditer(r'\[[^\]]*\]', t):
                fields.append((n, m.group(0)))

    # 6
    if '--slides' in args:
        from slide_map import MAP
        skip = set(opt('--skip-slides', '').split(','))        # slides served by another file (the spare sheet)
        by_page = {pg['n']: set(pg.get('slides') or []) for pg in pages}
        for s, (_, where) in MAP.items():
            if s in skip:
                continue
            for x in (int(v) for v in re.findall(r'\d+', where)):
                if x in by_page and s not in by_page[x]:
                    bad.append('slide %s sends to sheet %d, the sheet does not list it' % (s, x))
        for n, ss in by_page.items():
            for s in sorted(ss):
                if s not in MAP:
                    bad.append('sheet %d lists an unknown slide %s' % (n, s))
                elif n not in [int(v) for v in re.findall(r'\d+', MAP[s][1])]:
                    if (s, n) in EXTRA_SLIDES:
                        info.append('sheet %d serves slide %s, the slide carries no page mark (allowed)' % (n, s))
                    else:
                        bad.append('sheet %d lists slide %s, the slide sends to «%s»' % (n, s, MAP[s][1]))
        info.append('sheets without slides: ' + ', '.join(str(n) for n, ss in sorted(by_page.items()) if not ss))

    # 8
    z = zipfile.ZipFile(docx)
    xml = z.read('word/document.xml').decode('utf-8')
    sect = xml.count('<w:sectPr')
    if sect != len(pages):
        bad.append('docx sections %d != sheets %d' % (sect, len(pages)))
    fonts = set(re.findall(r'w:ascii="([^"]+)"', xml))
    for name in z.namelist():
        if name.startswith('word/footer') or name == 'word/styles.xml':
            fonts |= set(re.findall(r'w:ascii="([^"]+)"', z.read(name).decode('utf-8')))
    if fonts - {'Inter'}:
        bad.append('fonts other than Inter: %s' % sorted(fonts - {'Inter'}))
    if any(x.endswith('/') for x in z.namelist()):
        bad.append('the docx zip holds folder entries')

    print('sheets %d | PDF pages %d | docx sections %d | fonts %s' % (len(pages), len(texts), sect, sorted(fonts)))
    print('references «стр. N»: %d' % len(refs))
    for a, b, s in refs:
        title = next((p['title'] for p in pages if p['n'] == b), '(not in this file)')
        print('   sheet %2d -> стр. %2d  %-46s | %s' % (a, b, title[:46], s))
    print('fields in square brackets: %d' % len(fields))
    cur = None
    for n, f in fields:
        if n != cur:
            cur = n
            print('   sheet %d:' % n)
        print('      ' + f)
    for s in info:
        print('info:', s)
    for s in bad:
        print('FAIL:', s)
    print('RESULT:', 'OK' if not bad else '%d failures' % len(bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
