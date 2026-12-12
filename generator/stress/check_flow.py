# -*- coding: utf-8 -*-
"""Check a built flowing document (trainer notebook, brief) against its source.

usage: check_flow.py <src.json> <out.pdf> <out.docx> [--pages pages.json] [--final] [--max-pages N] [--workbook 26]

Hard checks (any failure -> exit code 1):
  1. every chapter starts on its own page, in the order of the source; a cover is page 1;
     with --pages: the chapters start exactly on the pages the contents and the cross-references were printed with;
  2. no text is lost: every string of a chapter stands in the section of this chapter in the docx, word for word,
     and on one of the pdf pages of the chapter (the text of the pdf is read in the order of the layout, cell by cell;
     a string that runs over two pages is found by its words: they stand in the same order);
  3. nothing is left of the page tokens: no «{p:», no «стр. 00»; every «стр. N» points to a page that exists
     in this document or in the participant workbook (--workbook, the number of its sheets);
  4. a heading stands on the same page as the first line of the block under it: on a page of the chapter
     the words of the heading are followed by the first words of the next block;
  5. a chapter with `gate` carries its red note; with --final no chapter carries it;
  6. typography: no double spaces, straight quotes, three dots, hyphen instead of a dash; «», () and [] are paired;
  7. the docx has one section per chapter, no font other than Inter and no folder entries; every font of the pdf is embedded;
  8. --max-pages: the document is not longer than N pages.
Warnings (not a failure): a chapter whose last page holds only a few lines.
Report: pages of the chapters and the fields in square brackets - what the bank still has to fill in.
"""
import json
import os
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decklib import typo   # noqa: E402

SKIP = {'t', 'file', 'tone', 'fill', 'fills', 'dir', 'k', 'align', 'id', 'kind', 'key', 'keys', 'valign', 'color', 'icon',
        'slides', 'marks', 'tints', 'first', 'n', 'h'}


def strings(x, key=None, out=None):
    """Every text of a chapter, in the order of the source."""
    if out is None:
        out = []
    if isinstance(x, str):
        if key not in SKIP and x:
            out.append(x)
    elif isinstance(x, list):
        for v in x:
            strings(v, key, out)
    elif isinstance(x, dict):
        for k, v in x.items():
            strings(v, k, out)
    return out


def norm(s):
    # U+2011: the non-breaking hyphen prep_doc.py puts into codes (ШВС-10) is the same hyphen for a reader
    return re.sub(r'\s+', '', s.replace('**', '').replace('\u2011', '-')).casefold()


def clean(s):
    return (s[1:] if s.startswith('~') else s).replace('**', '')


def pdf_pages(pdf):
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    # -raw: the text in the order it was laid out - a cell after a cell, a heading before its block;
    # without it pdftotext mixes the lines of cells that stand side by side and drops the hyphen of a word broken at a line end
    return [subprocess.run(['pdftotext', '-raw', '-f', str(i), '-l', str(i), '-enc', 'UTF-8', pdf, '-'], capture_output=True, text=True).stdout
            for i in range(1, n + 1)]


ATOM = re.compile(r'[^\s–—\-/•]+|[–—\-/]')


def atoms(s):
    """Words of a text; a dash is a word of its own: a line may break after it."""
    return ATOM.findall(s.replace('**', '').replace('\u00a0', ' ').replace('\u202f', ' ').replace('\u2011', '-').casefold())


def follows(words, stream, start=0):
    """Index after the last word if `words` stand in `stream` in this order (other words may stand between them), else None."""
    i = start
    for w in words:
        try:
            i = stream.index(w, i) + 1
        except ValueError:
            return None
    return i


def run_at(words, stream):
    """Indexes where `words` stand in `stream` one after another."""
    n = len(words)
    return [i for i in range(len(stream) - n + 1) if stream[i:i + n] == words]


def docx_sections(xml):
    """Text of every section of the docx: docx-js closes a section with <w:sectPr> after its last paragraph."""
    out = []
    for chunk in xml.split('<w:sectPr')[:-1]:
        t = ''.join(re.findall(r'<w:t(?:\s[^>]*)?>([^<]*)</w:t>', chunk))
        out.append(t.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&apos;', "'").replace('&amp;', '&'))
    return out


def first_text(block):
    """The first line a reader sees in a block: what a heading above it must stay with."""
    ss = strings(block)
    return ss[0] if ss else None


def main():
    args = sys.argv[1:]
    src, pdf, docx = args[:3]
    opt = lambda name, dflt=None: (args[args.index(name) + 1] if name in args else dflt)   # noqa: E731
    final = '--final' in args
    data = json.load(open(src, encoding='utf-8'))
    chapters = data['pages']
    texts = pdf_pages(pdf)
    bodies = [norm(t) for t in texts]
    streams = [atoms(t) for t in texts]
    total = len(texts)
    z = zipfile.ZipFile(docx)
    xml = z.read('word/document.xml').decode('utf-8')
    sections = [norm(t) for t in docx_sections(xml)]
    workbook = int(opt('--workbook', 26))
    bad, warn, fields = [], [], []

    # 1: the first page of every chapter
    start = {}
    k = 0
    for i, body in enumerate(bodies):
        if k == len(chapters):
            break
        c = chapters[k]
        head = norm(typo(c['title']))[:40]
        # a cover has no title band: it is the first page; other chapters open with their title
        if (c.get('kind') == 'cover' and i == 0) or (c.get('kind') != 'cover' and body.startswith(head)):
            start[c['key']] = i + 1
            k += 1
    for c in chapters[k:]:
        bad.append('chapter «%s»: its first page is not found' % c['key'])
    want = opt('--pages')
    if want:
        printed = json.load(open(want, encoding='utf-8'))
        for key, pg in printed.items():
            if start.get(key) != pg:
                bad.append('chapter «%s» starts on page %s, the contents and the references say %s' % (key, start.get(key), pg))
    limit = opt('--max-pages')
    if limit and total > int(limit):
        bad.append('pages %d > allowed %s' % (total, limit))

    order = [c for c in chapters if c['key'] in start]
    for idx, c in enumerate(order):
        a = start[c['key']]
        b = (start[order[idx + 1]['key']] - 1) if idx + 1 < len(order) else total
        rng = range(a - 1, b)
        foot = norm(typo(data.get('footer', '')))
        # the chapter as one text, without the footers: a paragraph or a cell may run over two pages
        whole = ''.join(re.sub(r'%sстр\.\d+$' % re.escape(foot), '', bodies[i]) for i in rng)
        flow = [w for i in rng for w in streams[i]]

        def where(s):
            """The page of a string: where it stands as it is; else the first page of the chapter
            if it stands in the chapter over a page break (a table repeats its header there, so the words are looked up in order)."""
            t = norm(typo(clean(s)))
            for i in rng:
                if t in bodies[i]:
                    return i
            if t in whole or follows(atoms(typo(clean(s))), flow) is not None:
                return a - 1
            return None
        name = c['key']
        sec = sections[chapters.index(c)] if chapters.index(c) < len(sections) else ''
        gate = c.get('gate')
        ss = strings({kk: v for kk, v in c.items() if kk != 'gate'})
        # 2
        for s in ss:
            if norm(typo(clean(s))) not in sec:
                bad.append('%s: text is not in the docx: %s' % (name, s[:80]))
            elif where(s) is None:
                bad.append('%s: text lost in the pdf: %s' % (name, s[:80]))
        # 4
        items = c.get('items') or []
        for i, blk in enumerate(items[:-1]):
            if blk.get('t') != 'h':
                continue
            nxt = first_text(items[i + 1])
            if nxt is None:
                continue
            hw, nw = atoms(typo(clean(blk['text']))), atoms(typo(clean(nxt)))[:4]
            together = False
            for i in rng:
                for at in run_at(hw, streams[i]):
                    j = at + len(hw)
                    if follows(nw, streams[i][j:j + 40]) is not None:
                        together = True
            if not together:
                bad.append('%s: heading «%s» does not stand on one page with the block under it (page %s)'
                           % (name, blk['text'][:50], (where(blk['text']) or 0) + 1))
        # 5
        if gate:
            printed_note = any(norm(typo(gate)) in bodies[i] for i in rng)
            if printed_note == final:
                bad.append('%s: gate note %s (final=%s)' % (name, 'printed' if printed_note else 'missing', final))
        # 3 + 6
        for s in ss + ([gate] if gate else []):
            t = clean(s)
            if '{p:' in t or re.search(r'стр\.\s00\b', t):
                bad.append('%s: a page token is left: %s' % (name, t[:80]))
            for m in re.finditer(r'[Сс]тр\.\s(\d+)(?:[–-](\d+))?((?:(?:,| и)\s\d+)*)', t):
                nums = [int(m.group(1))] + ([int(m.group(2))] if m.group(2) else []) + [int(x) for x in re.findall(r'\d+', m.group(3) or '')]
                for x in nums:
                    if not 1 <= x <= max(total, workbook):
                        bad.append('%s: «%s» points to a page that does not exist' % (name, m.group(0)))
            for pat, what in ((r'  ', 'double space'), (r'"', 'straight quote'), (r"'", 'apostrophe'), (r'\.\.\.', 'three dots'),
                              (r'\s-\s', 'hyphen as a dash'), (r'\s—\S|\S—\s(?!$)', 'dash without a space')):
                if re.search(pat, t):
                    bad.append('%s: %s: %s' % (name, what, t[:80]))
            for x, y in ('«»', '()', '[]'):
                if t.count(x) != t.count(y):
                    bad.append('%s: unpaired %s%s: %s' % (name, x, y, t[:80]))
            for m in re.finditer(r'\[[^\]]*\]', t):
                fields.append((name, m.group(0)))
        # warning: a few lines alone on the last page of a chapter
        if b > a:
            tail = re.sub(r'\s+', ' ', texts[b - 1]).strip()
            tail = re.sub(r'%s\s*стр\.\s*\d+\s*$' % re.escape(typo(data.get('footer', ''))), '', tail).strip()
            if len(tail) < 350:
                warn.append('%s: its last page (%d) holds only %d characters' % (name, b, len(tail)))

    # 7
    sect = xml.count('<w:sectPr')
    if sect != len(chapters):
        bad.append('docx sections %d != chapters %d' % (sect, len(chapters)))
    fonts = set(re.findall(r'w:ascii="([^"]+)"', xml))
    for nm in z.namelist():
        if nm.startswith('word/footer') or nm in ('word/styles.xml', 'word/numbering.xml'):
            fonts |= set(re.findall(r'w:ascii="([^"]+)"', z.read(nm).decode('utf-8')))
    if fonts - {'Inter'}:
        bad.append('fonts other than Inter in the docx: %s' % sorted(fonts - {'Inter'}))
    if any(x.endswith('/') for x in z.namelist()):
        bad.append('the docx zip holds folder entries')
    pf = subprocess.run(['pdffonts', pdf], capture_output=True, text=True).stdout.splitlines()[2:]
    pdf_fonts = set()
    for line in pf:
        cols = line.split()
        if len(cols) < 6:
            continue
        fname = cols[0].split('+')[-1]
        pdf_fonts.add(fname)
        emb = cols[-5]                                   # columns from the right: object ID (2), uni, sub, emb
        if emb != 'yes':
            bad.append('pdf font is not embedded: %s' % line.strip())
        if not fname.startswith('Inter'):
            bad.append('pdf font other than Inter: %s' % fname)

    print('chapters %d | PDF pages %d | docx sections %d | docx fonts %s | pdf fonts %s'
          % (len(chapters), total, sect, sorted(fonts), sorted(pdf_fonts)))
    for c in order:
        print('   стр. %2d  %s' % (start[c['key']], c['title'][:90]))
    print('fields in square brackets: %d' % len(fields))
    cur = None
    for name, f in fields:
        if name != cur:
            cur = name
            print('   %s:' % name)
        print('      ' + f)
    for s in warn:
        print('warn:', s)
    for s in bad:
        print('FAIL:', s)
    print('RESULT:', 'OK' if not bad else '%d failures' % len(bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
