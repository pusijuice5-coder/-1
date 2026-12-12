# -*- coding: utf-8 -*-
"""Helpers for decks on the «We build Products» template: palette, text measuring, shapes.

The palette lives in the theme (dk1/dk2, lt2, accent1), so template shapes bound to scheme
colours are recoloured together with the new slides.
"""
import re
from lxml import etree
from PIL import ImageFont, Image
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

EMU = 914400
PALETTES = {
    'green': dict(dark='0F2F1D', main='2E8B3E', light='EAF1EC', bright='4CEA4C', muted='4F6359', soft='CFE3D4', name='Тёмно-зелёная'),
    'teal': dict(dark='0B3C49', main='0F7F8C', light='E6F0F2', bright='5FE0D0', muted='4C6770', soft='C9E1E5', name='Сине-бирюзовая'),
}
ZONE = dict(green='3CD278', yellow='FFC837', orange='FF784B', red='F0323C')
FONT = 'Inter'
FONT_FILES = {
    False: '/usr/share/fonts/opentype/inter/Inter-Regular.otf',
    True: '/usr/share/fonts/opentype/inter/Inter-Bold.otf',
}
SCHEME = ('tx1', 'bg1', 'accent1', 'bg2')
_fc = {}

# slide canvas
SW, SH = 13.333, 7.5
X0, CW = 1.12, 11.08          # left margin and content width of the template
X1 = X0 + CW


def font(sz, bold):
    k = (sz, bool(bold))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONT_FILES[bool(bold)], int(round(sz * 20)))
    return _fc[k]


def text_w(s, sz, bold=False):
    """Width of a string in inches."""
    return font(sz, bold).getlength(s) / 20.0 / 72.0


SHORT = ('в', 'на', 'и', 'а', 'не', 'к', 'с', 'о', 'у', 'за', 'из', 'от', 'по', 'до', 'но', 'то', 'ни', 'во', 'со', 'об',
         'для', 'при', 'без', 'под', 'над', 'про', 'как', 'что', 'или', 'я', 'да', 'ко')
FIELD_MAX = 24      # a field in square brackets of up to three words and this length moves to the next line whole
PARTICLES = ('же', 'ли', 'бы', 'ж', 'б')       # they stay with the word before them


def _typo_line(s):
    s = s.replace(' — ', '\u00a0— ').replace(' → ', '\u00a0→ ').replace(' · ', '\u00a0· ')
    s = s.replace('«если\u00a0— то»', '«если\u00a0—\u00a0то»')
    s = re.sub(r' —$', '\u00a0—', s)
    s = re.sub(r'(№) (\d)', '\\1\u00a0\\2', s)
    s = re.sub(r'(стр\.) (\d)', '\\1\u00a0\\2', s)
    words = s.split(' ')
    out = []
    for i, w in enumerate(words):
        out.append(w)
        if i < len(words) - 1:
            nxt = words[i + 1].strip('«»„“"(),.:;[]?!').lower()
            tight = w.lstrip('«„“"([').lower()           # punctuation after the word ends the bond
            glue = tight in SHORT or re.fullmatch(r'\d+', tight) is not None or nxt in PARTICLES
            if i == len(words) - 2 and 0 < len(nxt) <= 2:     # no one- or two-letter line at the end
                glue = True
            out.append('\u00a0' if glue else ' ')
    s = ''.join(out)
    return re.sub(r'\[[^\[\]]*\]', _glue_field, s)


def _glue_field(m):
    f = m.group(0)
    short = len(f) <= FIELD_MAX and len(re.split('[ \u00a0]', f)) <= 3
    return f.replace(' ', '\u00a0') if short else f


def typo(s):
    """Russian typography: no dash at the start of a line, no short word left at its end."""
    return '\n'.join(_typo_line(x) for x in s.split('\n'))


SLACK = 0.98        # a word or a glued chain may take this share of its box: the renderer measures a little differently


def wrap(s, w_in, sz, bold=False, loose=True):
    """Greedy word wrap -> list of lines (what PowerPoint will roughly do). Breaks only at plain spaces.

    loose: a glued chain wider than the box is loosened the way audit_text will loosen it in the file;
    without it the chain stays one over-wide line, so the caller can try a smaller size first.
    """
    lines = []
    for part in s.split('\n'):
        cur = ''
        for token in part.split(' '):
            if loose and '\u00a0' in token and text_w(token, sz, bold) > w_in * SLACK:
                token = loosen(token, lambda t: text_w(t, sz, bold) <= w_in * SLACK)[0]
            for word in token.split(' '):
                t = (cur + ' ' + word) if cur else word
                if cur and text_w(t, sz, bold) > w_in:
                    lines.append(cur)
                    cur = word
                else:
                    cur = t
        lines.append(cur)
    return lines


def fit(s, w_in, sizes, bold=False, max_lines=2, slack=1.0):
    """Largest size from `sizes` at which the text takes at most max_lines lines and no word overflows.

    slack < 1 also asks every single word to leave that margin (for narrow cards).
    """
    s = typo(s)
    for sz in sizes:
        ls = wrap(s, w_in, sz, bold, loose=False)
        if len(ls) <= max_lines and all(text_w(x, sz, bold) <= w_in for x in ls) \
                and all(text_w(x, sz, bold) <= w_in * slack for line in ls for x in line.split(' ')):
            return sz, ls
    sz = sizes[-1]
    return sz, wrap(s, w_in, sz, bold)


def balance(s, w_in, sz, bold=False, n=None):
    """Lines of nearly equal width instead of a greedy wrap (for headings): returns a list of lines.

    Keeps the number of lines the greedy wrap needs; prefers a break after punctuation.
    """
    s = typo(s)
    greedy = wrap(s, w_in, sz, bold)
    n = n or len(greedy)
    if n <= 1 or '\n' in s:
        return greedy
    words = s.split(' ')
    m = len(words)
    if m <= n:
        return greedy
    from itertools import combinations
    best, best_score = None, None
    for cuts in combinations(range(1, m), n - 1):
        edges = (0,) + cuts + (m,)
        lines = [' '.join(words[edges[i]:edges[i + 1]]) for i in range(n)]
        ws = [text_w(x, sz, bold) for x in lines]
        if max(ws) > w_in * 0.97 or min(ws) < 0.4 * max(ws):
            continue
        score = max(ws) + 0.2 * (max(ws) - min(ws))
        for c in cuts:                      # a break after punctuation reads better than an even one
            end = words[c - 1].rstrip('»"')
            if end.endswith((':', ';', '.', '?', '!')):
                score -= 3.0
            elif end.endswith('—'):
                score -= 1.6
            elif end.endswith(','):
                score -= 0.9
        if best_score is None or score < best_score:
            best, best_score = lines, score
    return best or greedy


def line_h(sz, lnsp=1.0):
    """Height of one text line in inches (Inter: ascent + descent is about 1.21 of the size)."""
    return sz * 1.21 * lnsp / 72.0


def block_h(s, w_in, sz, bold=False, lnsp=1.0):
    return len(wrap(typo(s), w_in, sz, bold)) * line_h(sz, lnsp)


def E(v):
    return Emu(int(round(v * EMU)))


_PUNCT = '«»„“"(),.:;[]?!'


def _bond(left, right):
    """How much a non-breaking space between two words is worth keeping: 3 - never break, 1 - first to go."""
    lw, rw = left.strip(_PUNCT).lower(), right.strip(_PUNCT).lower()
    if rw in PARTICLES or rw in ('—', '→', '·') or lw in ('—', '№', 'стр'):
        return 3
    if re.fullmatch(r'\d+', lw):
        return 2
    return 2 if len(lw) <= 2 else 1


def loosen(token, fits):
    """Release non-breaking spaces in a chain that is wider than its box, the weakest bond first.

    Returns (text, forced): forced is True when a bond of strength 3 had to go as well.
    """
    parts = token.split('\u00a0')
    seps = ['\u00a0'] * (len(parts) - 1)
    forced = False
    while True:
        pieces, cur = [], [0]                      # pieces: lists of part indexes still glued together
        for i, sp in enumerate(seps):
            if sp == '\u00a0':
                cur.append(i + 1)
            else:
                pieces.append(cur)
                cur = [i + 1]
        pieces.append(cur)
        wide = [pc for pc in pieces if len(pc) > 1 and not fits('\u00a0'.join(parts[k] for k in pc))]
        if not wide:
            break
        pc = wide[0]
        bonds = sorted((_bond(parts[k], parts[k + 1]), abs(k - (pc[0] + pc[-1] - 1) / 2.0), k) for k in pc[:-1])
        strength, _, k = bonds[0]
        forced = forced or strength == 3
        seps[k] = ' '
    out = parts[0]
    for sp, part in zip(seps, parts[1:]):
        out += sp + part
    return out, forced


def audit_text(prs, repair=True, slack=SLACK):
    """Find runs with a word or a glued chain wider than the text box (it would be cut in the middle of a word).

    Chains are loosened in place when repair is on. Returns (repaired, wide): lists of (slide name, text).
    """
    repaired, wide = [], []
    for slide in prs.slides:
        name = slide._element.cSld.get('name') or ''
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            tf = sh.text_frame
            if tf.word_wrap is False:
                continue
            inner = (sh.width - tf.margin_left - tf.margin_right) / float(EMU) * slack
            for par in tf.paragraphs:
                for run in par.runs:
                    if run.font.size is None or not run.text.strip():
                        continue
                    sz, bold = run.font.size.pt, bool(run.font.bold)

                    def fits(t, sz=sz, bold=bold, inner=inner):
                        return text_w(t, sz, bold) <= inner
                    words, changed = [], False
                    for tok in run.text.split(' '):
                        if fits(tok):
                            words.append(tok)
                            continue
                        new, forced = loosen(tok, fits)
                        if new != tok and repair:
                            changed = True
                            repaired.append((name, tok.replace('\u00a0', '~') + ' -> ' + new.replace('\u00a0', '~')
                                             + (' (dash or particle bond released)' if forced else '')))
                            tok = new
                        for piece in tok.split(' '):
                            if not fits(piece):
                                wide.append((name, '%s: %.2f in > %.2f in at %g pt' % (piece, text_w(piece, sz, bold), inner, sz)))
                        words.append(tok)
                    if changed:
                        run.text = ' '.join(words)
    return repaired, wide


# ------------------------------------------------------------------ package
def patch_theme(prs, pal):
    done = 0
    for master in prs.slide_masters:
        theme = master.part.part_related_by(RT.THEME)
        x = theme.blob.decode('utf-8')
        y = x
        for a, b in (
            ('<a:dk1><a:srgbClr val="05050F"/></a:dk1>', '<a:dk1><a:srgbClr val="%s"/></a:dk1>' % pal['dark']),
            ('<a:dk2><a:srgbClr val="05050F"/></a:dk2>', '<a:dk2><a:srgbClr val="%s"/></a:dk2>' % pal['dark']),
            ('<a:lt2><a:srgbClr val="EFEFF5"/></a:lt2>', '<a:lt2><a:srgbClr val="%s"/></a:lt2>' % pal['light']),
            ('<a:accent1><a:srgbClr val="0056FB"/></a:accent1>', '<a:accent1><a:srgbClr val="%s"/></a:accent1>' % pal['main']),
        ):
            if a in y:
                y = y.replace(a, b)
                done += 1
        theme._blob = y.encode('utf-8')
    return done


def strip_package(prs, keep_layouts):
    lst = prs.slides._sldIdLst
    for sld in list(lst):
        prs.part.drop_rel(sld.rId)
        lst.remove(sld)
    pres = prs.part._element
    ext_lst = pres.find(qn('p:extLst'))
    if ext_lst is not None:
        for ext in list(ext_lst):
            if 'sectionLst' in etree.tostring(ext).decode('utf-8'):
                ext_lst.remove(ext)
    masters = list(prs.slide_masters)
    for layout in list(masters[0].slide_layouts):
        if layout.name not in keep_layouts:
            masters[0].slide_layouts.remove(layout)
    mlst = pres.find(qn('p:sldMasterIdLst'))
    for mid in list(mlst)[1:]:
        prs.part.drop_rel(mid.get(qn('r:id')))
        mlst.remove(mid)


# ------------------------------------------------------------------- shapes
def no_line(sh):
    sh.line.fill.background()


def set_line(sh, color, width_pt=1.5, dash=None):
    sh.line.color.rgb = RGBColor.from_string(color)
    sh.line.width = Pt(width_pt)
    if dash:
        ln = sh.line._get_or_add_ln()
        for old in ln.findall(qn('a:prstDash')):
            ln.remove(old)
        d = etree.SubElement(ln, qn('a:prstDash'))
        d.set('val', dash)


def set_fill(sh, color, alpha=None):
    if color is None:
        sh.fill.background()
        return
    sh.fill.solid()
    sp_pr = sh._element.spPr
    solid = sp_pr.find(qn('a:solidFill'))
    for c in list(solid):
        solid.remove(c)
    if color in SCHEME:
        c = etree.SubElement(solid, qn('a:schemeClr'))
    else:
        c = etree.SubElement(solid, qn('a:srgbClr'))
    c.set('val', color)
    if alpha is not None:
        etree.SubElement(c, qn('a:alpha')).set('val', str(int(alpha * 1000)))


def shadow(sh, color, alpha=30, blur=0.4, dist=0.1):
    sp_pr = sh._element.spPr
    for old in sp_pr.findall(qn('a:effectLst')):
        sp_pr.remove(old)
    eff = etree.SubElement(sp_pr, qn('a:effectLst'))
    if color is None:
        return
    sh_el = etree.SubElement(eff, qn('a:outerShdw'))
    sh_el.set('blurRad', str(int(blur * EMU)))
    sh_el.set('dist', str(int(dist * EMU)))
    sh_el.set('dir', '5400000')
    sh_el.set('algn', 't')
    sh_el.set('rotWithShape', '0')
    if color in SCHEME:
        c = etree.SubElement(sh_el, qn('a:schemeClr'))
    else:
        c = etree.SubElement(sh_el, qn('a:srgbClr'))
    c.set('val', color)
    etree.SubElement(c, qn('a:alpha')).set('val', str(alpha * 1000))


def rrect(slide, x, y, w, h, fill, radius=0.12568, shadow_color=None, shadow_alpha=30, name=None,
          geom=MSO_SHAPE.ROUNDED_RECTANGLE, alpha=None):
    """Rounded card. `radius` is the adjustment (share of the short side)."""
    sh = slide.shapes.add_shape(geom, E(x), E(y), E(w), E(h))
    if geom == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    set_fill(sh, fill, alpha)
    no_line(sh)
    shadow(sh, shadow_color, shadow_alpha)
    if name:
        sh.name = name
    sh.text_frame.text = ''
    return sh


def card(slide, x, y, w, h, fill='bg2', r_in=0.22, **kw):
    """Card with the same corner radius in inches whatever its size."""
    return rrect(slide, x, y, w, h, fill, radius=min(0.5, r_in / min(w, h)), **kw)


def oval(slide, x, y, d, fill, name=None, glow=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, E(x), E(y), E(d), E(d))
    set_fill(sh, fill)
    no_line(sh)
    shadow(sh, glow, 45, blur=0.3, dist=0.08) if glow else shadow(sh, None)
    sh.text_frame.text = ''
    if name:
        sh.name = name
    return sh


def chevron(slide, x, y, w=0.16, h=0.22, fill='accent1', name=None):
    ar = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, E(x), E(y), E(w), E(h))
    set_fill(ar, fill)
    no_line(ar)
    shadow(ar, None)
    if name:
        ar.name = name
    return ar


def arrow_right(slide, x, y, w=0.55, h=0.34, fill='accent1', name=None):
    ar = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, E(x), E(y), E(w), E(h))
    set_fill(ar, fill)
    no_line(ar)
    shadow(ar, None)
    ar.text_frame.text = ''
    if name:
        ar.name = name
    return ar


def run_color(run, color, alpha=None):
    r_pr = run._r.get_or_add_rPr()
    for old in r_pr.findall(qn('a:solidFill')):
        r_pr.remove(old)
    solid = etree.Element(qn('a:solidFill'))
    if color in SCHEME:
        c = etree.SubElement(solid, qn('a:schemeClr'))
    else:
        c = etree.SubElement(solid, qn('a:srgbClr'))
    c.set('val', color)
    if alpha is not None:
        etree.SubElement(c, qn('a:alpha')).set('val', str(alpha * 1000))
    r_pr.insert(0, solid)


def _style_run(run, sz, bold, color, alpha=None, italic=False):
    f = run.font
    f.name = FONT
    f.size = Pt(sz)
    f.bold = bool(bold)
    f.italic = bool(italic)
    run_color(run, color, alpha)
    r_pr = run._r.get_or_add_rPr()
    r_pr.set('lang', 'ru-RU')
    for tag in ('a:ea', 'a:cs'):
        el = r_pr.find(qn(tag))
        if el is None:
            el = etree.SubElement(r_pr, qn(tag))
        el.set('typeface', FONT)


def put_text(tf, paras, anchor=MSO_ANCHOR.TOP, inset=(0, 0, 0, 0), wrap_text=True):
    """paras: list of dicts {t, sz, b, color, align, lnsp, bef, alpha, i} - one run per paragraph,
    or {runs: [{t, b, color, ...}], sz, ...} for mixed runs."""
    tf.word_wrap = wrap_text
    tf.auto_size = None
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = [E(v) for v in inset]
    tf.vertical_anchor = anchor
    first = True
    for p in paras:
        par = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        par.alignment = p.get('align', PP_ALIGN.LEFT)
        par.line_spacing = p.get('lnsp', 1.0)
        if p.get('bef') is not None:
            par.space_before = Pt(p['bef'])
        runs = p.get('runs') or [p]
        for r in runs:
            text = typo(r['t']) if r.get('typo', True) else r['t']
            sz = r.get('sz', p.get('sz'))
            for k, part in enumerate(text.split('\n')):
                if k:                      # a line break of the same size as the text around it
                    br = par._p.add_br()
                    etree.SubElement(br, qn('a:rPr')).set('sz', str(int(round(sz * 100))))
                run = par.add_run()
                run.text = part
                _style_run(run, sz, r.get('b', p.get('b')), r.get('color', p.get('color', 'tx1')),
                           r.get('alpha', p.get('alpha')), r.get('i', p.get('i')))


def textbox(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, name=None, inset=(0, 0, 0, 0)):
    tb = slide.shapes.add_textbox(E(x), E(y), E(w), E(h))
    put_text(tb.text_frame, paras, anchor, inset)
    if name:
        tb.name = name
    return tb


def label(sh, text, sz, color, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, inset=(0, 0, 0, 0)):
    """Text inside an existing shape."""
    put_text(sh.text_frame, [dict(t=text, sz=sz, b=bold, color=color, align=align)], anchor=anchor, inset=inset)
    return sh


def picture_fill(slide, path, x, y, w, h, r_in=0.22, name=None, focus=(0.5, 0.5)):
    """Picture cropped to fill the box, with rounded corners. focus - the point of the image kept in view."""
    with Image.open(path) as im:
        iw, ih = im.size
    pic = slide.shapes.add_picture(path, E(x), E(y), E(w), E(h))
    box, img = w / h, iw / float(ih)
    if img > box:            # image is wider: crop left and right
        keep = box / img
        left = max(0.0, min(1 - keep, focus[0] - keep / 2))
        pic.crop_left, pic.crop_right = left, 1 - keep - left
    else:                    # image is taller: crop top and bottom
        keep = img / box
        top = max(0.0, min(1 - keep, focus[1] - keep / 2))
        pic.crop_top, pic.crop_bottom = top, 1 - keep - top
    if r_in:
        geom = pic._element.spPr.find(qn('a:prstGeom'))
        geom.set('prst', 'roundRect')
        av = geom.find(qn('a:avLst'))
        if av is None:
            av = etree.SubElement(geom, qn('a:avLst'))
        for old in list(av):
            av.remove(old)
        gd = etree.SubElement(av, qn('a:gd'))
        gd.set('name', 'adj')
        gd.set('fmla', 'val %d' % int(round(min(0.5, r_in / min(w, h)) * 100000)))
    if name:
        pic.name = name
    return pic


def hide_slide(slide):
    slide._element.set('show', '0')
