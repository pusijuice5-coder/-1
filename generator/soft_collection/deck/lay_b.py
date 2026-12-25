# -*- coding: utf-8 -*-
"""Layouts, part 2: numbered tiles, the axes and the 2 x 2 matrix, a phrase taken apart, a chat, a mapping,
a form, vague words against exact fields, a break with a clock face, a takeaway, a statute, a big figure, pay channels."""
from lib import *


class LayoutsB:
    # ------------------------------------------------------------------ numbered tiles and what to do with them
    def tiles(self, kicker, title, n, cols, legend, time=None, lit=(), body=None, notes=''):
        """n numbered tiles in a grid (answers, phrases, test items), under them – a timer and the instruction."""
        x0, y0, x1, y1 = self._open('Плитки с номерами', kicker, title, notes, 'left', body)
        rws = (n + cols - 1) // cols
        gh = 3.7
        tw, th = (x1 - x0 - GAP * (cols - 1)) / cols, (gh - GAP * (rws - 1)) / rws
        sd = self.seed()
        for i in range(n):
            x, y = x0 + (i % cols) * (tw + GAP), y0 + (i // cols) * (th + GAP)
            on = (i + 1) in lit
            sh = (self.lit(x, y, tw, th, sd + i * 7, r=0.16, top=0.0, bottom=0.0, dim=0.2, zoom=0.6, name='tile %d' % (i + 1))
                  if on else [self.glass(x, y, tw, th, r=0.16, name='tile %d' % (i + 1))])
            c = self.num_cap(str(i + 1), 0.6, tw * 0.5)
            sh.append(self.num(str(i + 1), x + tw / 2, y + th / 2 - c / 2, c, outline=not on, align='c', name='numeral %d' % (i + 1)))
            self.fx(sh, 'zoom', gap=55)
        ly = y0 + gh + 0.42
        lx = x0
        self.wait(120)
        if time:
            r = 0.74
            cx, cy = x0 + r + 0.05, ly + (y1 - ly) / 2
            sh = [self.oval(cx, cy, r, line=(WHITE, 20, 1.0), name='timer'), self.arc(cx, cy, r, 0, 270, pt=2.5)]
            c = self.num_cap(time[0], 0.4, r * 1.2)
            sh.append(self.num(time[0], cx, cy - c / 2 - 0.12, c, align='c', name='time'))
            sh.append(self.text(cx - r, cy + c / 2 - 0.02, 2 * r, 0.3, [dict(t=time[1], size=12, color=SOFT, bold=True, align='c')], name='unit'))
            self.fx(sh, 'fade')
            lx = x0 + 2 * r + 0.5
        k = len(legend)
        lw = (x1 - lx - 0.3 * (k - 1)) / k
        for i, it in enumerate(legend):
            x = lx + i * (lw + 0.3)
            sh = [self.line(x, ly, x + lw, ly, alpha=65, name='rule %d' % (i + 1)),
                  self.text(x, ly + 0.2, lw, y1 - ly - 0.2, [dict(t=it[0], size=18, bold=True, after=4), dict(t=it[1], size=14, color=MUTED)], name='legend %d' % (i + 1))]
            self.fx(sh, 'rise', gap=130)

    # ------------------------------------------------------------------ two questions as two axes
    def axes(self, kicker, title, vq, hq, ends, notes=''):
        """vq, hq – (question, text) of the upright and the level axis; ends – (top, bottom, left, right)."""
        x0, y0, x1, y1 = self._open('Две оси', kicker, title, notes, 'left')
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 0.1
        ax0, ax1, ay0, ay1 = x0 + 0.3, x1 - 0.3, y0 + 0.75, y1 - 0.55
        v = [self.line(cx, ay1, cx, ay0 - 0.1, alpha=85, pt=1.5, name='axis v')]
        pw = text_w(vq[0], 22, True) + 0.7
        v += self.pill(cx - pw / 2, ay0 - 0.72, pw, 0.6, vq[0], mode='lime', size=22, name='question v')
        v.append(self.text(cx + pw / 2 + 0.22, ay0 - 0.72, x1 - cx - pw / 2 - 0.3, 0.6, [dict(t=vq[1], size=15, color=SOFT)], anchor='m', name='text v'))
        self.fx(v, 'wipe-d', dur=650, gap=450)
        pw2 = text_w(hq[0], 22, True) + 0.7
        h = [self.line(ax0, cy, ax1 - pw2, cy, alpha=85, pt=1.5, name='axis h')]
        h += self.pill(ax1 - pw2, cy - 0.3, pw2, 0.6, hq[0], mode='lime', size=22, name='question h')
        h.append(self.text(ax1 - 2.9, cy + 0.44, 2.9, 0.6, [dict(t=hq[1], size=15, color=SOFT, align='r')], name='text h'))
        self.fx(h, 'wipe-l', dur=650, gap=450)
        qx, qy = (ax1 - ax0) / 4, (ay1 - ay0) / 4
        marks = []
        for k, (dx, dy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            px, py = cx + dx * (qx - 0.15), cy + dy * qy
            marks.append(self.num('?', px, py - 0.4, 0.8, outline=True, align='c', name='cell %d' % (k + 1)))
        for m in marks:
            self.fx(m, 'zoom', gap=110)
        t, b, l, r = ends
        lab = [self.tag(cx + 0.18, ay0 + 0.1, 2.5, t, name='end top'), self.tag(cx + 0.18, ay1 - 0.2, 2.5, b, name='end bottom'),
               self.tag(ax0, cy - 0.34, 2.5, l, name='end left'), self.tag(ax1 - pw2 - 2.7, cy - 0.34, 2.5, r, align='r', name='end right')]
        self.fx(lab, 'fade')

    # ------------------------------------------------------------------ the matrix 2 x 2
    def matrix(self, kicker, title, cols, rows, cells, active=None, body=None, seed=None, notes='', morph=False, build=False,
               steps=None, sticker=None, photos=None):
        """cells – [[(name, short, detail), …], […]] by rows; active – (row, col) from 1.
        steps – short steps under the matrix, sticker – (row, col, caption): a note stuck onto that cell.
        photos – [[photo, …], […]] by rows: the lit cell shows its photograph instead of silk."""
        x0, y0, x1, y1 = self._open('Матрица 2 × 2', kicker, title, notes, 'left', body, morph, build)
        if steps:
            y1 -= 1.5
        mx, my = x0 + 0.42, y0 + 0.36
        cw, ch = (x1 - mx - GAP) / 2, (y1 - my - GAP) / 2
        sd = seed if seed is not None else self.seed()
        pad = 0.26
        ax = []
        for j, c in enumerate(cols):
            ax.append(self.tag(mx + j * (cw + GAP), y0 + 0.02, cw, c, align='c', name=self.N('axis col %d' % (j + 1))))
        for i, r in enumerate(rows):
            cy = my + i * (ch + GAP) + ch / 2
            ax.append(self.text(x0 + 0.1 - ch / 2, cy - 0.1, ch, 0.2, [dict(t=r.upper(), size=11, color=LIME, bold=True, spc=1.4, align='c')],
                                rot=270, name=self.N('axis row %d' % (i + 1))))
        self.fx(ax, 'fade', gap=150)

        def on_paras(c):
            return [dict(t=c[0], size=21, bold=True, after=7)] + ([dict(t=c[2], size=15, color=SOFT)] if c[2] else [])

        th = max(height(on_paras(c), cw - 2 * pad) for rw in cells for c in rw) + pad
        for i in range(2):
            for j in range(2):
                c = cells[i][j]
                on = active == (i + 1, j + 1)
                x, y = mx + j * (cw + GAP), my + i * (ch + GAP)
                key = '%d%d' % (i + 1, j + 1)
                sh = [self.glass(x, y, cw, ch, name=self.N('glass ' + key))]
                if on:
                    if photos:
                        sh += self.lit(x, y, cw, ch, sd, top=0.0, bottom=0.8, text_h=th, name=self.N('photo %d%d' % (i + 1, j + 1)),
                                       fname=self.N('silk') + ' frame', photo=photos[i][j])
                    else:
                        sh += self.lit(x, y, cw, ch, sd, top=0.25, bottom=0.8, dim=0.1, text_h=th, name=self.N('silk'))
                    sh.append(self.text(x + pad, y + pad, cw - 2 * pad, ch - 2 * pad, on_paras(c), anchor='b', name=self.N('text ' + key)))
                else:
                    paras = [dict(t=c[0], size=20, bold=True, after=6)] + ([dict(t=c[1], size=14.5, color=MUTED)] if c[1] else [])
                    sh.append(self.text(x + pad, y + pad, cw - 2 * pad, ch - 2 * pad, paras, name=self.N('text ' + key)))
                self.fx(sh, 'rise', gap=130)
        if sticker:
            i, j, cap_ = sticker
            sw = 1.3
            sx, sy = mx + (j - 1) * (cw + GAP) + cw - sw - 0.3, my + (i - 1) * (ch + GAP) + ch - sw - 0.22
            g = self.s.shapes.add_group_shape()
            g.name = 'sticker'
            path = self.cache.silk(int(sw * PXIN), int(sw * PXIN), sd, top=0.0, bottom=0.0, dim=0.25, zoom=0.7)
            g.shapes.add_picture(path, E(sx), E(sy), E(sw), E(sw))
            fr = self.shape(sx, sy, sw, sw, geo='rect', sh=g.shapes)
            self._style(fr, '<a:noFill/>', '<a:ln w="12700"><a:solidFill><a:srgbClr val="DFFFE4"><a:alpha val="90000"/></a:srgbClr></a:solidFill></a:ln>',
                        '<a:effectLst><a:glow rad="88900"><a:srgbClr val="4CEA4C"><a:alpha val="38000"/></a:srgbClr></a:glow></a:effectLst>')
            self.text(sx + 0.12, sy + 0.12, sw - 0.24, sw - 0.24, [dict(t=cap_, size=12, bold=True)], anchor='b', sh=g.shapes)
            g._element.grpSpPr.find(qn('a:xfrm')).set('rot', str(int(-6 * 60000)))
            self.fx(g, 'drop', gap=200)
        if steps:
            sy = y1 + 0.42
            k = len(steps)
            lw = (x1 - x0 - 0.3 * (k - 1)) / k
            for i, it in enumerate(steps):
                x = x0 + i * (lw + 0.3)
                sh = [self.line(x, sy, x + lw, sy, alpha=65, name='rule %d' % (i + 1)),
                      self.num('%02d' % (i + 1), x + lw, sy + 0.18, 0.18, outline=True, align='r', name='numeral %d' % (i + 1)),
                      self.text(x, sy + 0.18, lw - 0.5, 1.05, [dict(t=it[0], size=18, bold=True, after=3), dict(t=it[1], size=13.5, color=MUTED)], name='step %d' % (i + 1))]
                self.fx(sh, 'rise', gap=130)

    # ------------------------------------------------------------------ a phrase taken apart into tagged lines
    def script(self, kicker, title, rows, label='Учебный пример', click=True, notes=''):
        """rows – (tag, phrase): the sample phrase line by line, each line with the name of its part."""
        x0, y0, x1, y1 = self._open('Разбор фразы', kicker, title, notes, 'left')
        W, H = x1 - x0, y1 - y0
        self.fx([self.glass(x0, y0, W, H, name='sheet'), self.tag(x0 + 0.42, y0 + 0.34, 4, label, name='label')], 'fade', gap=200)
        tagw = 1.9
        tx = x0 + 0.42 + tagw + 0.4
        tw = x1 - 0.45 - tx
        avail = H - 1.25
        for size in (20, 19, 18, 17, 16, 15):
            hs = [height([dict(t=r[1], size=size)], tw) for r in rows]
            if sum(hs) + 0.3 * (len(rows) - 1) <= avail:
                break
        gap = min(0.62, (avail - sum(hs)) / max(1, len(rows) - 1))
        yy = y0 + 0.98 + (avail - sum(hs) - gap * (len(rows) - 1)) / 2
        for i, (tg, ph) in enumerate(rows):
            sh = [self.tag(x0 + 0.42, yy + size * 0.012, tagw, tg, align='r', name='part %d' % (i + 1)),
                  self.line(tx - 0.2, yy + 0.03, tx - 0.2, yy + hs[i] - 0.03, alpha=90, pt=1.5, name='bar %d' % (i + 1)),
                  self.text(tx, yy, tw, hs[i] + 0.05, [dict(t=ph, size=size)], name='phrase %d' % (i + 1))]
            self.fx(sh, 'wipe-l', click=click and i > 0, gap=260)
            yy += hs[i] + gap

    # ------------------------------------------------------------------ a chat: bubbles one under another
    def chat(self, kicker, title, items, side='r', foot=None, body=None, click=False, notes=''):
        """items – (tag, phrase): replicas as chat bubbles; side 'r' – ours (on the right), 'l' – the client's."""
        x0, y0, x1, y1 = self._open('Чат', kicker, title, notes, 'left', body)
        if foot:
            y1 -= 1.1
        n = len(items)
        bw, pad = 6.2, 0.34
        tw = bw - 2 * pad
        for size in (21, 20, 19, 18, 17):
            hs = [height([dict(t=it[1], size=size, bold=True)], tw) + 0.5 for it in items]
            if sum(hs) + (0.36 + 0.3) * n <= y1 - y0 - 0.1:
                break
        gap = min(0.55, (y1 - y0 - sum(hs) - 0.36 * n - 0.26) / max(1, n - 1))
        yy = y0 + 0.36 + (y1 - y0 - 0.26 - sum(hs) - 0.36 * n - gap * (n - 1)) / 2
        for i, it in enumerate(items):
            shift = 0.55 if i % 2 else 0.0
            x = (x1 - bw - shift) if side == 'r' else (x0 + shift)
            tail = (0.36, 0.5 + 0.22 / hs[i]) if side == 'r' else (-0.36, 0.5 + 0.22 / hs[i])
            sh = [self.tag(x + 0.08, yy - 0.3, bw - 0.16, it[0], align='r' if side == 'r' else 'l', name='tag %d' % (i + 1)),
                  self.glass(x, yy, bw, hs[i], name='bubble %d' % (i + 1), geo='bubble', tail=tail),
                  self.text(x + pad, yy, tw, hs[i], [dict(t=it[1], size=size, bold=True)], anchor='m', name='phrase %d' % (i + 1))]
            self.fx(sh, 'rise', gap=220, click=click and i > 0)
            yy += hs[i] + gap + 0.36
        if foot:
            fy, fh = y1 + 0.2, 0.84
            sh = self.lit(x0, fy, x1 - x0, fh, self.seed(), r=fh / 2, top=0.0, bottom=0.0, dim=0.25, zoom=0.5, xdark=(0.9, 0.8), name='rail')
            nw = text_w(ty(foot[0]), 19, True)
            sh.append(self.text(x0 + 0.42, fy, nw + 0.2, fh, [dict(t=foot[0], size=19, bold=True)], anchor='m', name='rail name'))
            sh.append(self.text(x0 + 0.42 + nw + 0.4, fy, x1 - x0 - nw - 1.2, fh, [dict(t=foot[1], size=14.5, color=SOFT)], anchor='m', name='rail text'))
            self.fx(sh, 'rise', click=click)

    # ------------------------------------------------------------------ a mapping: what goes to whom
    def mapping(self, kicker, title, rows, body=None, click=False, notes=''):
        """rows – (name, for whom): a lit arrow plate on the left points at the text on the right."""
        x0, y0, x1, y1 = self._open('Соответствие', kicker, title, notes, 'left', body)
        n = len(rows)
        rh = min((y1 - y0 - 0.3 * (n - 1)) / n, 1.75)
        y = y0 + (y1 - y0 - n * rh - 0.3 * (n - 1)) / 2
        pw = 3.35
        sd = self.seed()
        for i, (name, whom) in enumerate(rows):
            yy = y + i * (rh + 0.3)
            sh = [self.glass(x0 + pw - 0.2, yy + 0.12, x1 - x0 - pw + 0.2, rh - 0.24, r=0.14, a=(9, 4), la=14, name='strip %d' % (i + 1))]
            sh += self.lit(x0, yy, pw, rh, sd + i * 7, top=0.0, bottom=0.0, dim=0.42 - 0.09 * i, zoom=0.6, xdark=(0.9, 0.85), name='plate %d' % (i + 1), geo='plate', depth=0.45)
            sh.append(self.num('%02d' % (i + 1), x0 + 0.3, yy + 0.24, 0.24, name='numeral %d' % (i + 1)))
            size = fit(name, pw - 1.0, (20, 19, 18, 17), True, max_lines=1)[0]
            sh.append(self.text(x0 + 0.3, yy + rh - 0.82, pw - 0.9, 0.6, [dict(t=name, size=size, bold=True)], anchor='b', name='name %d' % (i + 1)))
            sh.append(self.text(x0 + pw + 0.45, yy + 0.12, x1 - x0 - pw - 0.75, rh - 0.24, [dict(t=whom, size=18)], anchor='m', name='whom %d' % (i + 1)))
            self.fx(sh, 'wipe-l', gap=260, click=click and i > 0)

    # ------------------------------------------------------------------ a form: the card of a debt, a plan to fill in
    def form(self, kicker, title, header, fields, body=None, click=False, blank=False, timer=None, notes=''):
        """fields – (label, text): the rows of a record. blank – a sheet to fill in: a writing line under every row."""
        x0, y0, x1, y1 = self._open('Форма', kicker, title, notes, 'left', body)
        W, H = x1 - x0, y1 - y0
        fr = self.shape(x0, y0, W, H, name='frame')
        self._style(fr, '<a:noFill/>', '<a:ln w="12700"><a:solidFill><a:srgbClr val="DFFFE4"><a:alpha val="70000"/></a:srgbClr></a:solidFill></a:ln>',
                    '<a:effectLst><a:glow rad="101600"><a:srgbClr val="4CEA4C"><a:alpha val="26000"/></a:srgbClr></a:glow></a:effectLst>')
        top = [self.glass(x0, y0, W, H, name='sheet'), fr, self.tag(x0 + 0.42, y0 + 0.32, 5, header, name='header'),
               self.line(x0 + 0.42, y0 + 0.86, x1 - 0.42, y0 + 0.86, color=WHITE, alpha=22, name='header rule')]
        for k in range(3):
            top.append(self.oval(x1 - 0.55 - k * 0.24, y0 + 0.42, 0.06, fill=(LIME if k == 2 else 'FFFFFF', 90 if k == 2 else 30), name='dot %d' % (k + 1)))
        self.fx(top, 'fade', gap=260)
        if timer:
            self.fx([self.text(x1 - 4.6, y0 + 0.28, 3.3, 0.3, [dict(t=timer, size=13, bold=True, color=SOFT, align='r')], name='timer')], 'fade', at=300)
        n = len(fields)
        ry0 = y0 + 0.98
        rh = (y1 - 0.2 - ry0) / n
        lw = 1.95
        for i, (lab, t) in enumerate(fields):
            yy = ry0 + i * rh
            sh = [self.num('%02d' % (i + 1), x1 - 0.42, yy + (rh - 0.3) / 2, 0.3, outline=True, align='r', name='numeral %d' % (i + 1)),
                  self.tag(x0 + 0.42, yy + rh / 2 - 0.1, lw, lab, name='field %d' % (i + 1))]
            if blank:
                sh.append(self.text(x0 + 0.42 + lw, yy + 0.08, W - lw - 2.0, rh * 0.5, [dict(t=t, size=15.5, color=MUTED)], anchor='b', name='hint %d' % (i + 1)))
                sh.append(self.line(x0 + 0.42 + lw, yy + rh * 0.5 + 0.42, x1 - 1.45, yy + rh * 0.5 + 0.42, color=WHITE, alpha=45, dash=True, name='write %d' % (i + 1)))
            else:
                sh.append(self.text(x0 + 0.42 + lw, yy, W - lw - 2.0, rh, [dict(t=t, size=17.5)], anchor='m', name='value %d' % (i + 1)))
            if i + 1 < n:
                sh.append(self.line(x0 + 0.42, yy + rh, x1 - 0.42, yy + rh, color=WHITE, alpha=12, name='rule %d' % (i + 1)))
            self.fx(sh, 'wipe-l', gap=200, click=click and i > 0)

    # ------------------------------------------------------------------ vague words against the exact fields of a promise
    def swap(self, kicker, title, header, rows, body=None, click=False, notes=''):
        """rows – (vague words or None, field, exact): the crossed-out bubble on the left, the line of the lit sheet on the right."""
        x0, y0, x1, y1 = self._open('Размытое → точное', kicker, title, notes, 'left', body)
        sx = x0 + 3.25
        sw = x1 - sx
        sh0 = self.lit(sx, y0, sw, y1 - y0, self.seed(), top=0.85, bottom=0.85, dim=0.42, zoom=0.5, name='sheet')
        sh0.append(self.tag(sx + 0.4, y0 + 0.34, sw - 0.8, header, name='header'))
        self.fx(sh0, 'fade', gap=300)
        n = len(rows)
        ry0 = y0 + 0.95
        rh = (y1 - 0.25 - ry0) / n
        for i, (vague, field, exact) in enumerate(rows):
            yy = ry0 + i * rh
            cy = yy + rh / 2
            sh = [self.tag(sx + 0.4, yy + 0.22, sw - 0.8, field, name='field %d' % (i + 1))]
            size = fit(exact, sw - 0.8, (26, 24, 22, 20, 18), True, max_lines=2)[0]
            sh.append(self.text(sx + 0.4, yy + 0.52, sw - 0.8, rh - 0.62, [dict(t=exact, size=size, bold=True)], name='exact %d' % (i + 1)))
            if i:
                sh.append(self.line(sx + 0.4, yy + 0.04, x1 - 0.4, yy + 0.04, color=WHITE, alpha=26, name='rule %d' % i))
            if vague:
                bw, bh = 2.55, min(rh - 0.5, 1.15)
                sh.append(self.glass(x0, cy - bh / 2, bw, bh, name='vague %d' % (i + 1), geo='bubble', tail=(0.62, 0.0), a=(11, 5)))
                sh.append(self.text(x0 + 0.2, cy - bh / 2, bw - 0.4, bh, [dict(t=vague, size=15.5, color=MUTED, strike=True, align='c')], anchor='m', name='vague text %d' % (i + 1)))
            self.fx(sh, 'rise', gap=240, click=click and i > 0)

    # ------------------------------------------------------------------ a break: the clock face with the interval
    def pause(self, kicker, title, time, a0, a1, label, notes='', side=None):
        """time – when we are back; a0…a1 – the break as an arc of the clock face, degrees from 12 o'clock."""
        x0, y0, x1, y1 = self._open('Циферблат', kicker, title, notes, 'left', side=side)
        cx, cy, R = (x0 + x1) / 2, (y0 + y1) / 2, 2.92
        self.fx(self.blend(cx - 3.55, 0.2, 7.1, 7.1, self.seed(), fade='o', soft=0.8, peak=0.8, dim=0.32, zoom=0.6, name='glow'), 'fade', at=0, dur=900)
        self.fx(self.icon('dial', cx, cy, 2 * R, color=WHITE, alpha=235, name='dial'), 'zoom', dur=700, gap=350)
        self.fx(self.arc(cx, cy, R + 0.17, a0, a1, pt=5.0, name='break'), 'wipe-l' if a1 - a0 > 200 else 'wipe-d', dur=700, gap=300)
        c = self.num_cap(time, 1.0, 4.1)
        sh = [self.tag(cx - 2.0, cy - c / 2 - 0.66, 4.0, 'Возвращаемся в', align='c', color=WHITE, size=12, name='label'),
              self.num(time, cx, cy - c / 2, c, align='c', name='time'),
              self.text(cx - 2.0, cy + c / 2 + 0.3, 4.0, 0.4, [dict(t=label, size=18, bold=True, color=SOFT, align='c')], name='length')]
        self.fx(sh, 'rise')

    # ------------------------------------------------------------------ the takeaway of a block
    def takeaway(self, kicker, title, phrase, caption=None, label='Берём с собой на линию', notes='', photo=None):
        """The conclusion of a block across the slide, under it – a wide lit band with what we take to the line.
        photo – (name, focus, zoom): a photograph at the right side of the band, in its full height."""
        x0, y0, x1, y1 = self._open('Итог: широкая полоса', kicker, title, notes, 'top')
        W, H = x1 - x0, y1 - y0
        pad = 0.5
        tw = W - 2 * pad - 2.6
        size = fit(phrase, tw * 0.97, (34, 32, 30, 28, 26, 24, 22), True, max_h=H - 1.5 - (0.6 if caption else 0))[0]
        paras = [dict(t=balance(phrase, size, tw * 0.97), size=size, bold=True, after=10 if caption else 0)]
        if caption:
            paras.append(dict(t=caption, size=16, color=SOFT))
        if photo:
            ph = (photo,) if isinstance(photo, str) else tuple(photo)
            ph = (ph[0], ph[1] if len(ph) > 1 else (0.5, 0.5), ph[2] if len(ph) > 2 else 1.0, min(1.0, 2.0 * H / W))   # the bands' photographs are 2 : 1
            sh = self.lit(x0, y0, W, H, 0, top=0.0, bottom=0.6, xdark=(0.55, 0.6), xlow=(0.6, 0.84), text_h=height(paras, tw) + pad,
                          name='band', photo=ph)
        else:
            sh = self.lit(x0, y0, W, H, self.seed(), top=0.25, bottom=0.8, dim=0.06, zoom=0.42, xdark=(0.75, 0.7), text_h=height(paras, tw) + pad, name='band')
        self.fx(sh, 'wipe-l', dur=800, gap=450)
        self.fx(self.tag(x0 + pad, y0 + pad - 0.1, 6, label, name='label'), 'fade', gap=120)
        self.fx(self.text(x0 + pad, y0 + pad + 0.3, tw, H - 2 * pad - 0.3, paras, anchor='b', name='phrase'), 'rise', gap=200)
        if not photo:                                       # on a photograph the mark would cover the face
            cx, cy = x1 - 1.25, y0 + 1.1
            self.fx([self.oval(cx, cy, 0.5, fill=('06140D', 55), line=('DFFFE4', 90, 1.25), name='done'), self.icon('check', cx, cy, 0.46, color=WHITE)], 'zoom')

    # ------------------------------------------------------------------ a statute: the number of the article and its words
    def law(self, kicker, title, numeral, quote=None, caption=None, facts=None, notes='', side=None):
        """The big outlined number of the article; under it the quotation with its bar, or two facts side by side."""
        x0, y0, x1, y1 = self._open('Статья закона', kicker, title, notes, 'left', side=side)
        self.fx(self.blend(x0 + 1.6, 0.0, SW - x0 - 1.6, 4.4, self.seed(), fade='lb', soft=0.6, peak=0.75, zoom=0.5, name='glow'), 'fade', at=0, dur=900)
        c = self.num_cap(numeral, 2.05, x1 - x0 - 0.4)
        self.fx(self.num(numeral, x1 - 0.1, y0 + 0.35, c, outline=True, align='r', name='article', color='EAFBEF', alpha=215), 'wipe-l', dur=800, gap=450)
        if quote:
            tw = x1 - x0 - 0.75
            cap_h = (height([dict(t=caption, size=15)], tw) + 0.22) if caption else 0
            room = y1 - (y0 + c + 1.1) - cap_h - 0.1
            size = fit(quote, tw * 0.97, (27, 26, 25, 24, 23, 22, 21, 20), True, max_h=room)[0]
            q = [dict(t=quote, size=size, bold=True)]
            qh = height(q, tw)
            qy = y1 - cap_h - qh - 0.12
            sh = [self.line(x0 + 0.1, qy + 0.04, x0 + 0.1, qy + qh - 0.02, alpha=100, pt=2.5, name='quote bar'),
                  self.text(x0 + 0.5, qy, tw, qh + 0.08, q, name='quote')]
            self.fx(sh, 'rise', gap=300)
            if caption:
                self.fx(self.text(x0 + 0.5, y1 - cap_h + 0.1, tw, cap_h, [dict(t=caption, size=15, color=MUTED)], name='caption'), 'fade')
        if facts:
            k = len(facts)
            fw = (x1 - x0 - 0.4 * (k - 1)) / k
            fy = y0 + c + 1.25
            for i, (t, b) in enumerate(facts):
                x = x0 + i * (fw + 0.4)
                on = i == 0
                sh = [self.line(x, fy, x + fw, fy, alpha=100 if on else 55, pt=2.0 if on else 0.75, name='rule %d' % (i + 1)),
                      self.text(x, fy + 0.3, fw, y1 - fy - 0.3, [dict(t=t, size=24 if on else 21, bold=True, after=7),
                                                                dict(t=b, size=15.5, color=SOFT if on else MUTED)], name='fact %d' % (i + 1))]
                self.fx(sh, 'rise', gap=260)

    # ------------------------------------------------------------------ one figure in a ball and the facts beside it
    def figure(self, kicker, title, fig, caption, side, body=None, notes='', photo=None):
        x0, y0, x1, y1 = self._open('Цифра в шаре', kicker, title, notes, 'left', body, side=photo)
        R = 2.2
        cx, cy = x0 + R + 0.45, (y0 + y1) / 2
        ball = [self.oval(cx, cy, R + 0.24 * (k + 1), line=(LIME, 30 - 12 * k, 0.75), name='ripple %d' % (k + 1)) for k in range(2)]
        ball += self.lit(cx - R, cy - R, 2 * R, 2 * R, self.seed(), top=0.0, bottom=0.0, dim=0.3, zoom=0.5, orb=0.75, name='ball', geo='oval')
        self.fx(ball, 'zoom', dur=650, gap=400)
        c = self.num_cap(fig, 1.05, 2 * R - 1.2)
        self.fx([self.num(fig, cx, cy - c - 0.05, c, align='c', name='figure'),
                 self.text(cx - 1.55, cy + 0.28, 3.1, 1.5, [dict(t=caption, size=15.5, bold=True, align='c')], name='caption')], 'rise', gap=300)
        sx = cx + R + 0.9
        sw = x1 - sx
        hs = [height([dict(t=t, size=19, bold=True, after=5), dict(t=b, size=14.5)], sw) for t, b in side]
        gap = 0.75
        yy = cy - (sum(hs) + 0.28 * len(hs) + gap * (len(hs) - 1)) / 2
        for i, (t, b) in enumerate(side):
            sh = [self.line(sx, yy, sx + sw, yy, alpha=65, name='rule %d' % (i + 1)),
                  self.text(sx, yy + 0.28, sw, hs[i] + 0.06, [dict(t=t, size=19, bold=True, after=5), dict(t=b, size=14.5, color=MUTED)], name='fact %d' % (i + 1))]
            self.fx(sh, 'rise', gap=200)
            yy += hs[i] + 0.28 + gap

    # ------------------------------------------------------------------ where to pay: a phone and two tiles
    def channels(self, kicker, title, items, body=None, notes=''):
        """items – (name, text): the first is shown on the screen of a phone, the others – as tiles beside it."""
        x0, y0, x1, y1 = self._open('Телефон', kicker, title, notes, 'left', body)
        pw, ph = 3.2, y1 - y0
        px = x0 + 0.35
        pad = 0.34
        paras = [dict(t=items[0][0], size=23, bold=True, after=6), dict(t=items[0][1], size=15, color=SOFT)]
        ph_ = [self.shape(px - 0.1, y0 - 0.0, pw + 0.2, ph, r=0.52, name='phone body')]
        self._style(ph_[0], '<a:solidFill><a:srgbClr val="030906"><a:alpha val="80000"/></a:srgbClr></a:solidFill>',
                    '<a:ln w="12700"><a:solidFill><a:srgbClr val="FFFFFF"><a:alpha val="30000"/></a:srgbClr></a:solidFill></a:ln>')
        ph_ += self.lit(px + 0.04, y0 + 0.14, pw - 0.08, ph - 0.28, self.seed(), r=0.42, text_h=height(paras, pw - 2 * pad) + pad, name='screen')
        notch = self.shape(px + pw / 2 - 0.5, y0 + 0.3, 1.0, 0.2, r=0.1, name='notch')
        self._style(notch, '<a:solidFill><a:srgbClr val="030906"/></a:solidFill>', '<a:ln><a:noFill/></a:ln>')
        ph_.append(notch)
        ph_.append(self.num('01', px + pw - pad, y0 + 0.78, 0.5, align='r', name='numeral 1'))
        ph_.append(self.text(px + pad, y0 + 2.0, pw - 2 * pad, ph - 2.0 - pad - 0.1, paras, anchor='b', name='text 1'))
        self.fx(ph_, 'rise', gap=300)
        tx = px + pw + 0.55
        tw = x1 - tx
        k = len(items) - 1
        th = (ph - GAP * (k - 1)) / k
        for i, it in enumerate(items[1:]):
            yy = y0 + i * (th + GAP)
            sh = [self.glass(tx, yy, tw, th, name='tile %d' % (i + 2)),
                  self.num('%02d' % (i + 2), tx + 0.3, yy + th - 0.3 - 0.5, 0.5, outline=True, name='numeral %d' % (i + 2)),
                  self.text(tx + 0.3, yy + 0.3, tw - 0.6, th - 1.3, [dict(t=it[0], size=21, bold=True, after=5), dict(t=it[1], size=15, color=MUTED)], name='text %d' % (i + 2))]
            self.fx(sh, 'rise', gap=180)
