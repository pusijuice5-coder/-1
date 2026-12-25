# -*- coding: utf-8 -*-
"""Layouts, part 1: the reference cards, the call circles, the chevron map of the day, rows, chains of nodes,
paired blocks, speech bubbles and the exercise slide with a timer."""
from lib import *


class LayoutsA:
    def _open(self, kind, kicker, title, notes='', head='left', body=None, morph=False, build=False, chev=True, side=None):
        """Starts a slide and its header; returns the free area (x0, y0, x1, y1).
        side – a photograph under the title of the left column, see head_left()."""
        self.slide(kicker, title, notes, morph, build=build, kind=kind)
        if head == 'left':
            self.head_left(kicker, title, body, chev, side)
            return CX0, CY0, CX1, CY1
        return LX, self.head_top(kicker, title), CX1, TY1

    # ------------------------------------------------------------------ the reference: tall cards, one is lit
    def _card_paras(self, it, on, tsize, bsize):
        body = it[1] if len(it) > 1 else None
        if on and len(it) > 2 and it[2]:
            body = it[2]
        if on:
            return [dict(t=it[0], size=tsize + 1, bold=True, after=6)] + ([dict(t=body, size=bsize + 0.5, color=SOFT)] if body else [])
        return [dict(t=it[0], size=tsize, bold=True, after=6)] + ([dict(t=body, size=bsize, color=MUTED)] if body else [])

    def card(self, x, y, w, h, it, num=None, on=False, seed=0, tsize=18, bsize=14, cap=0.62, key='1', th=None, single=True, photo=None):
        pad = 0.24 if w >= 2.2 else 0.19
        tw = w - 2 * pad
        words = ty(plain(it[0])).replace('\v', ' ').split(' ')
        while tsize > 14 and max(text_w(g, tsize + (1 if on else 0), True) for g in words) > tw:
            tsize -= 0.5
        paras = self._card_paras(it, on, tsize, bsize)
        out = [self.glass(x, y, w, h, name=self.N('glass ' + key))]
        if on:
            nm = self.N('silk' if single else 'silk ' + key)
            out += self.lit(x, y, w, h, seed, text_h=th or (height(paras, tw) + pad), name=self.N('photo ' + key) if photo else nm,
                            fname=nm + ' frame', photo=photo, **(dict(top=0.22) if photo else {}))
            top = y + pad
            if num:
                c = self.num_cap(num, cap, tw)
                out.append(self.num(num, x + w - pad, y + pad + 0.04, c, align='r', name='numeral on ' + key))
                top += c + 0.3
            out.append(self.text(x + pad, top, tw, y + h - pad - top, paras, anchor='b', name=self.N('text ' + key)))
        else:
            bottom = y + h - pad
            if num:
                c = self.num_cap(num, cap, tw)
                out.append(self.num(num, x + pad, y + h - pad - c, c, outline=True, name='numeral off ' + key))
                bottom -= c + 0.3
            out.append(self.text(x + pad, y + pad, tw, bottom - (y + pad), paras, name=self.N('text ' + key)))
        return out

    def cards(self, kicker, title, items, body=None, active=None, nums=None, stairs=False, seed=None, notes='', morph=False, build=False,
              photos=None):
        """The layout of the reference: the title column and 2–3 tall cards; with stairs the cards climb.
        photos – a photograph for every card: the lit card shows its own one instead of silk."""
        x0, y0, x1, y1 = self._open('Лестница' if stairs else 'Три карточки', kicker, title, notes, 'left', body, morph, build)
        n = len(items)
        ts, bs, cap = {2: (22, 16, 0.74), 3: (18, 14, 0.62)}[n]
        w = (x1 - x0 - GAP * (n - 1)) / n
        act = list(active) if isinstance(active, (list, tuple, set)) else ([active] if active else [])
        sd = seed if seed is not None else self.seed()
        th = None
        if self._build and not stairs:                      # one picture for every step of the series
            th = max(height(self._card_paras(it, True, ts, bs), w - 0.48) for it in items) + 0.24
        for i, it in enumerate(items):
            top = y0 + ((n - 1 - i) * 0.95 if stairs else 0)
            num = None if nums is False else (nums[i] if nums else '%02d' % (i + 1))
            sh = self.card(x0 + i * (w + GAP), top, w, y1 - top, it, num, (i + 1) in act, (sd + i * 7) if len(act) > 1 else sd,
                           ts, bs, cap, key=str(i + 1), th=th, single=len(act) == 1, photo=photos[i] if photos else None)
            self.fx(sh, 'rise', gap=140)

    # ------------------------------------------------------------------ three calls: circles with ripples
    def calls(self, kicker, title, items, active=None, body=None, answers=None, marks=None, seed=None, notes='',
              morph=False, build=False, click=False, photos=None):
        """Round «incoming calls»; items – (name, text); marks – 'check' / 'cross' inside the circles instead of numbers.
        photos – portraits in the circles: the number or the mark then sits in a badge on the rim."""
        x0, y0, x1, y1 = self._open('Круги-звонки', kicker, title, notes, 'left', body, morph, build)
        n = len(items)
        step = (x1 - x0) / n
        r = 1.05
        texts = any(len(it) > 1 and it[1] for it in items)
        block = 2 * r + 0.6 + 0.4 + (0.95 if texts else 0) + (1.3 if answers else 0)
        cy = y0 + (y1 - y0 - block) / 2 + r
        sd = seed if seed is not None else self.seed()
        for i, it in enumerate(items):
            cx = x0 + step * (i + 0.5)
            on = active == i + 1
            sh = self.orb(cx, cy, r, on, sd, name=self.N('orb') if on else self.N('disc %d' % (i + 1)), ripples=2 if on else 0,
                          dim=0.45 if marks else 0.06, photo=photos[i] if photos else None, pname=self.N('face %d' % (i + 1)))
            if photos:
                bx, by, br = cx + r * 0.707, cy + r * 0.707, 0.3
                bad = bool(marks) and marks[i] == 'cross'
                sh.append(self.oval(bx, by, br, fill=('06140D', 94), line=(CORAL if bad else (LIME if (on or marks) else WHITE), 95 if (on or marks) else 45, 1.25),
                                    name=self.N('badge %d' % (i + 1))))
                if marks:
                    sh.append(self.icon(marks[i], bx, by, 0.34, color=CORAL if bad else WHITE, name='mark %d' % (i + 1), weight=0.12))
                else:
                    sh.append(self.num(str(i + 1), bx, by - 0.11, 0.22, align='c', name='numeral %s %d' % ('on' if on else 'off', i + 1),
                                       **({} if on else dict(color='D6F0DE', alpha=200))))
            elif marks:
                sh.append(self.icon(marks[i], cx, cy, 0.86, color=WHITE if marks[i] == 'check' else CORAL, name='mark %d' % (i + 1), weight=0.1))
            else:
                c = 0.52
                sh.append(self.num(str(i + 1), cx, cy - c / 2, c, outline=not on, align='c', name='numeral %s %d' % ('on' if on else 'off', i + 1)))
            paras = [dict(t=it[0], size=20, bold=True, align='c', after=5)]
            if len(it) > 1 and it[1]:
                paras.append(dict(t=it[1], size=15, color=SOFT if on else MUTED, align='c'))
            sh.append(self.text(cx - step / 2 + 0.16, cy + r + 0.6, step - 0.32, 1.9, paras, name=self.N('text %d' % (i + 1))))
            self.fx(sh, 'rise', gap=160, click=click and i > 0)
        if answers:
            pw, ph, pg = 1.75, 0.52, 0.22
            px = (x0 + x1) / 2 - (len(answers) * pw + (len(answers) - 1) * pg) / 2
            for k, a in enumerate(answers):
                self.fx(self.pill(px + k * (pw + pg), cy + r + 0.6 + 0.4 + 0.78, pw, ph, a, mode='line', size=15, name=self.N('answer %d' % (k + 1))), 'fade', gap=90)

    # ------------------------------------------------------------------ the map of the day: chevrons and a rail under them
    def path(self, kicker, title, items, rail, active=None, body=None, notes='', side=None):
        """«Приём у врача»: three chevrons in a row and the rule under them; active – 1..3, 'rail' or 'all'."""
        x0, y0, x1, y1 = self._open('Шевроны «Приём у врача»', kicker, title, notes, 'left', body, side=side)
        depth, lap = 0.55, 0.1
        w = ((x1 - x0) + 2 * depth - 2 * lap) / 3
        ry, rh = y1 - 1.18, 0.92
        top = y0 + 0.3
        h = ry - 0.36 - top
        sd = self.seed()
        size = min(fit(it[0], w - depth - 0.45, (21, 20, 19, 18, 17, 16), True, max_lines=1)[0] for it in items)
        for i, it in enumerate(items):
            x = x0 + i * (w - depth + lap)
            on = active in (i + 1, 'all')
            geo = 'plate' if i == 0 else 'chevron'
            sh = (self.lit(x, top, w, h, sd + i * 7, top=0.0, bottom=0.8, dim=0.14, zoom=0.5, text_h=1.45, name='chevron %d' % (i + 1), geo=geo, depth=depth)
                  if on else [self.glass(x, top, w, h, name='chevron %d' % (i + 1), geo=geo, depth=depth)])
            tx = x + (0.3 if i == 0 else 0.5)                # at the top and at the bottom the notch of a chevron is shallow
            tw = x + w - depth + 0.05 - tx
            sh.append(self.num('%02d' % (i + 1), tx, top + 0.34, 0.44, outline=not on, name='numeral %d' % (i + 1)))
            paras = [dict(t=it[0], size=size, bold=True, after=5), dict(t=it[1], size=14.5, color=SOFT if on else MUTED)]
            sh.append(self.text(tx, top + h - 1.65, tw, 1.35, paras, anchor='b', name='text %d' % (i + 1)))
            self.fx(sh, 'wipe-l', gap=220)
        on = active in ('rail', 'all')
        sh = (self.lit(x0, ry, x1 - x0, rh, sd + 3, r=rh / 2, top=0.0, bottom=0.0, dim=0.2, zoom=0.5, xdark=(0.9, 0.7), name='rail')
              if on else [self.glass(x0, ry, x1 - x0, rh, r=rh / 2, name='rail')])
        nw = text_w(ty(rail[0]), 20, True)
        sh.append(self.text(x0 + 0.42, ry, nw + 0.2, rh, [dict(t=rail[0], size=20, bold=True)], anchor='m', name='rail name'))
        sh.append(self.text(x0 + 0.42 + nw + 0.4, ry, x1 - x0 - nw - 1.3, rh, [dict(t=rail[1], size=15, color=SOFT if on else MUTED)], anchor='m', name='rail text'))
        self.fx(sh, 'rise')

    # ------------------------------------------------------------------ rows: wide strips one under another
    def rows(self, kicker, title, items, active=None, body=None, nums=None, click=False, notes=''):
        x0, y0, x1, y1 = self._open('Строки', kicker, title, notes, 'left', body)
        n = len(items)
        rh = min((y1 - y0 - GAP * (n - 1)) / n, 2.15)
        y = y0 + (y1 - y0 - (n * rh + GAP * (n - 1))) / 2
        sd = self.seed()
        W = x1 - x0
        for i, it in enumerate(items):
            yy = y + i * (rh + GAP)
            on = active == i + 1
            sh = (self.lit(x0, yy, W, rh, sd, top=0.0, bottom=0.0, dim=0.14, zoom=0.5, xdark=(0.96, 0.95), name='row %d' % (i + 1))
                  if on else [self.glass(x0, yy, W, rh, name='row %d' % (i + 1))])
            num = nums[i] if nums else '%02d' % (i + 1)
            c = self.num_cap(num, 0.5, 1.15)
            sh.append(self.num(num, x0 + 0.4, yy + (rh - c) / 2, c, outline=not on, name='numeral %d' % (i + 1)))
            paras = [dict(t=it[0], size=20, bold=True, after=5)]
            if len(it) > 1 and it[1]:
                paras.append(dict(t=it[1], size=15, color=SOFT if on else MUTED))
            sh.append(self.text(x0 + 1.85, yy + 0.14, 5.35, rh - 0.28, paras, anchor='m', name='text %d' % (i + 1)))
            self.fx(sh, 'rise', gap=150, click=click and i > 0)

    # ------------------------------------------------------------------ chains: nodes on a line
    def chain(self, kicker, title, items, active=None, nums=None, style='rings', head='top', body=None, click=False, notes=''):
        """style: 'line' – a timeline with times over the dots, 'rings' – numbered rings with arrows,
        'zig' – a spine with the labels above and below by turns, 'climb' – steps going up."""
        kind = {'line': 'Лента времени', 'rings': 'Кольца со стрелками', 'zig': 'Скелет со сносками', 'climb': 'Подъём'}[style]
        x0, y0, x1, y1 = self._open(kind, kicker, title, notes, head, body)
        n = len(items)
        act = [1 + k for k in range(n)] if active == 'all' else (list(active) if isinstance(active, (list, tuple)) else [active])
        sd = self.seed()

        def label(i, x, y, w, anchor='t', h=1.6, ts=18, bs=14, align='c'):
            it = items[i]
            paras = [dict(t=it[0], size=ts, bold=True, align=align, after=4)]
            if len(it) > 1 and it[1]:
                paras.append(dict(t=it[1], size=bs, color=SOFT if (i + 1) in act else MUTED, align=align))
            return self.text(x, y if anchor == 't' else y - h, w, h, paras, anchor=anchor, name='label %d' % (i + 1))

        if style == 'line':
            xa, xb = x0 + 0.95, x1 - 0.95
            sp = (xb - xa) / (n - 1)
            yl = (y0 + y1) / 2 + 0.1
            self.fx(self.line(x0, yl, x1, yl, alpha=55, pt=1.0, name='axis'), 'wipe-l', dur=800, gap=200)
            for i in range(n):
                x = xa + i * sp
                on = (i + 1) in act
                sh = (self.orb(x, yl, 0.5, True, sd, ripples=1) if on
                      else [self.oval(x, yl, 0.11, fill=('06140D', 100), line=(LIME, 95, 1.5), name='dot %d' % (i + 1))])
                if nums:
                    sh.append(self.num(nums[i], x, yl - 1.2, 0.3, align='c', name='time %d' % (i + 1), color=WHITE if on else 'D6F0DE', alpha=255 if on else 215))
                sh.append(label(i, x - sp / 2 + 0.1, yl + 0.85, sp - 0.2, ts=20, bs=15))
                self.fx(sh, 'rise', gap=150, click=click and i > 0)
        elif style == 'rings':
            sp = (x1 - x0) / n
            r = {3: 0.86, 4: 0.8, 5: 0.7}.get(n, 0.62)
            if head == 'left':
                r = min(1.0, sp * 0.36)
            ts, bs = (19, 14.5) if n <= 4 else (18, 14)
            lab_h = max(height([dict(t=it[0], size=ts, bold=True, after=4)] + ([dict(t=it[1], size=bs)] if len(it) > 1 and it[1] else []), sp - 0.28)
                        for it in items)
            cy = y0 + max(0.3, (y1 - y0 - (2 * r + 0.42 + lab_h)) / 2) + r
            for i in range(n):
                cx = x0 + sp * (i + 0.5)
                on = (i + 1) in act
                sh = self.orb(cx, cy, r, on, sd + i * 7, name='ring %d' % (i + 1))
                num = nums[i] if nums else '%02d' % (i + 1)
                c = self.num_cap(num, r * 0.56, r * 1.25)
                sh.append(self.num(num, cx, cy - c / 2, c, outline=not on, align='c', name='numeral %d' % (i + 1)))
                sh.append(label(i, cx - sp / 2 + 0.14, cy + r + 0.42, sp - 0.28, ts=ts, bs=bs, h=lab_h + 0.1))
                if i:
                    sh.append(self.line(cx - sp + r + 0.16, cy, cx - r - 0.2, cy, alpha=75, pt=1.0, head=True, name='arrow %d' % i))
                self.fx(sh, 'rise', gap=170, click=click and i > 0)
        elif style == 'zig':
            xa, xb = x0 + 1.05, x1 - 1.05
            sp = (xb - xa) / (n - 1)
            yl = (y0 + y1) / 2
            self.fx(self.line(x0, yl, x1, yl, alpha=55, pt=1.0, name='spine'), 'wipe-l', dur=800, gap=200)
            for i in range(n):
                x = xa + i * sp
                on = (i + 1) in act
                r = 0.5 if on else 0.3
                sh = self.orb(x, yl, r, on, sd, name='node %d' % (i + 1), ripples=1 if on else 0)
                c = 0.24 if on else 0.16
                sh.append(self.num('%02d' % (i + 1), x, yl - c / 2, c, align='c', name='numeral %d' % (i + 1), color=WHITE, alpha=255 if on else 200))
                up = i % 2 == 0
                lw = min(2 * sp - 0.3, 2.9)
                if up:
                    sh.append(self.line(x, yl - r - 0.08, x, yl - 0.95, alpha=50, name='leader %d' % (i + 1)))
                    sh.append(label(i, x - lw / 2, yl - 1.08, lw, anchor='b', h=1.2, ts=19, bs=14.5))
                else:
                    sh.append(self.line(x, yl + r + 0.08, x, yl + 0.95, alpha=50, name='leader %d' % (i + 1)))
                    sh.append(label(i, x - lw / 2, yl + 1.08, lw, h=1.2, ts=19, bs=14.5))
                self.fx(sh, 'rise' if not up else 'drop', gap=160, click=click and i > 0)
        else:                                               # climb
            dx, dy = 2.6, 1.45
            px, py = x0 + 0.5, y1 - 2.1
            pts = [(px + i * dx, py - i * dy) for i in range(n)]
            for i, (x, y) in enumerate(pts):
                on = (i + 1) in act
                sh = []
                nx, nyy = (pts[i + 1] if i + 1 < n else (x + 1.55, y - 1.55 * dy / dx))
                sh.append(self.line(x, y, nx, nyy, alpha=70, pt=1.25, head=i + 1 == n, name='slope %d' % (i + 1)))
                sh += (self.orb(x, y, 0.36, True, sd, ripples=1) if on else [self.oval(x, y, 0.13, fill=(LIME, 100), name='dot %d' % (i + 1))])
                sh.append(self.num('%02d' % (i + 1), x + 0.02, y + 0.55, 0.26, outline=True, name='numeral %d' % (i + 1)))
                sh.append(label(i, x, y + 1.02, min(dx - 0.25, x1 - x), ts=19, bs=14.5, align='l', h=1.45))
                self.fx(sh, 'rise', gap=220, click=click and i > 0)

    # ------------------------------------------------------------------ two blocks side by side with a link between them
    def _block(self, x, y, w, h, it, seed, key):
        on = it.get('on')
        pad = 0.34
        tw = w - 2 * pad
        marks = it.get('marks')
        col = CORAL if it.get('bad') else LIME
        if marks:
            out = self.panel(x, y, w, h, on, seed, top=0.92, bottom=0.0, dim=0.45, zoom=0.5, name='block ' + key)
        else:
            size = fit(it['t'], tw * 0.97, (32, 30, 28, 26, 24, 22, 20), True, max_lines=it.get('lines', 3))[0]
            paras = [dict(t=it['t'], size=size, bold=True, after=8, strike=bool(it.get('strike')), color=WHITE if not it.get('strike') else MUTED)]
            if it.get('b'):
                paras.append(dict(t=it['b'], size=15.5, color=SOFT if on else MUTED))
            out = self.panel(x, y, w, h, on, seed, top=0.3, bottom=0.82, dim=0.1, zoom=0.5, text_h=height(paras, tw) + pad, name='block ' + key)
        if it.get('k'):
            out.append(self.tag(x + pad, y + pad - 0.03, tw, it['k'], color=col, name='label ' + key))
        if it.get('n'):
            out.append(self.num(it['n'], x + w - pad, y + pad, 0.5, outline=not on, align='r', name='numeral ' + key))
        if marks:
            yy = y + pad + 0.55
            for j, (mk, t) in enumerate(marks):
                ps = [dict(t=t, size=18, color=WHITE if on else SOFT)]
                hh = height(ps, tw - 0.55)
                out.append(self.icon(mk, x + pad + 0.15, yy + 0.16, 0.3, color=LIME if mk == 'check' else CORAL, name='mark %s %d' % (key, j + 1)))
                out.append(self.text(x + pad + 0.55, yy, tw - 0.55, hh + 0.05, ps, name='item %s %d' % (key, j + 1)))
                yy += hh + 0.26
            if yy > y + h - 0.1:
                self.warn('the list is too long for its block')
            if it.get('note'):
                out.append(self.text(x + pad, y + h - pad - 0.6, tw, 0.6, [dict(t=it['note'], size=15, bold=True, color=CORAL if it.get('bad') else WHITE)],
                                     anchor='b', name='note ' + key))
        else:
            out.append(self.text(x + pad, y + pad + 0.5, tw, h - 2 * pad - 0.5, paras, anchor='b', name='text ' + key))
        return out

    def two(self, kicker, title, a, b, link='arrow', foot=None, head='top', body=None, click=False, notes='', kind='Два блока'):
        """a, b – dict(k=label, t=big text, b=text, on, strike, bad, n=numeral, marks=[('check'|'cross', text)]);
        link – an icon between the blocks ('arrow', 'plus') or (numeral, unit) for a timer."""
        x0, y0, x1, y1 = self._open(kind, kicker, title, notes, head, body)
        if foot:
            y1 -= 0.72
        gap = 1.0
        w = (x1 - x0 - gap) / 2
        h = y1 - y0
        sd = self.seed()
        first = self._block(x0, y0, w, h, a, sd, 'a')
        self.fx(first, 'rise', gap=200)
        cx, cy = x0 + w + gap / 2, y0 + h / 2
        if isinstance(link, tuple):
            r = 0.78
            mid = [self.oval(cx, cy, r, fill=('07170F', 100), line=(WHITE, 22, 1.0), name='timer'), self.arc(cx, cy, r, 0, 270, pt=2.5)]
            c = self.num_cap(link[0], 0.42, r * 1.2)
            mid.append(self.num(link[0], cx, cy - c / 2 - 0.12, c, align='c', name='time'))
            mid.append(self.text(cx - r, cy + c / 2 - 0.02, 2 * r, 0.3, [dict(t=link[1], size=12, color=SOFT, bold=True, align='c')], name='unit'))
        else:
            mid = [self.oval(cx, cy, 0.34, fill=('07170F', 100), line=(LIME, 85, 1.0), name='link'), self.icon(link, cx, cy, 0.3, color=LIME)]
        second = self._block(x0 + w + gap, y0, w, h, b, sd + 7, 'b')
        if click:
            self.fx(mid + second, 'rise', click=True)
        else:
            self.fx(mid, 'zoom', gap=150)
            self.fx(second, 'rise')
        if foot:
            self.fx(self.text(x0, y1 + 0.22, x1 - x0, 0.5, [dict(t=foot, size=15, color=MUTED, align='c')], anchor='m', name='foot'), 'fade')

    # ------------------------------------------------------------------ what was said and what was heard: two bubbles
    def heard(self, kicker, title, a, b, timer=None, foot=None, body=None, click=True, notes='', kind='Две реплики'):
        """a, b – dict(k=label, t=phrase, b=text, strike); the second bubble is lit and comes on a click.
        timer – (numeral, unit, caption) for an exercise."""
        x0, y0, x1, y1 = self._open(kind, kicker, title, notes, 'left', body)
        sd = self.seed()

        def bub(it, x, y, w, h, on, tail, key):
            pad = 0.36
            tw = w - 2 * pad
            size = fit(it['t'], tw * 0.97, (28, 26, 24, 22, 20, 19), True, max_lines=2 if it.get('b') else 3)[0]
            paras = [dict(t=it['t'], size=size, bold=True, after=7, strike=bool(it.get('strike')), color=MUTED if it.get('strike') else WHITE)]
            if it.get('b'):
                paras.append(dict(t=it['b'], size=15, color=SOFT if on else MUTED))
            sh = [self.tag(x + 0.08, y - 0.36, w, it['k'], color=LIME, name='label ' + key)]
            sh += (self.lit(x, y, w, h, sd, top=0.0, bottom=0.0, dim=0.52, zoom=0.5, name='bubble ' + key, geo='bubble', tail=tail)
                   if on else [self.glass(x, y, w, h, name='bubble ' + key, geo='bubble', tail=tail)])
            sh.append(self.text(x + pad, y + 0.2, tw, h - 0.4, paras, anchor='m', name='phrase ' + key))
            return sh

        aw, ah, bw, bh = 4.55, 2.0, 4.95, 2.3
        ax, ay = x0, y0 + 0.5
        bx, by = x1 - bw, y0 + 3.45
        self.fx(bub(a, ax, ay, aw, ah, False, (-0.3, 0.74), 'a'), 'rise', gap=250)
        arrow = self.line(ax + aw + 0.3, ay + ah * 0.55, bx + bw * 0.62, by - 0.62, alpha=85, pt=1.25, head=True, name='arrow')
        self.fx([arrow] + bub(b, bx, by, bw, bh, True, (0.3, 0.74), 'b'), 'rise', click=click)
        if timer:
            r = 0.8
            cx, cy = x0 + r + 0.1, by + bh / 2 + 0.1
            sh = [self.oval(cx, cy, r, line=(WHITE, 20, 1.0), name='timer'), self.arc(cx, cy, r, 0, 270, pt=2.5)]
            c = self.num_cap(timer[0], 0.44, r * 1.2)
            sh.append(self.num(timer[0], cx, cy - c / 2 - 0.13, c, align='c', name='time'))
            sh.append(self.text(cx - r, cy + c / 2 - 0.02, 2 * r, 0.3, [dict(t=timer[1], size=12, color=SOFT, bold=True, align='c')], name='unit'))
            if len(timer) > 2:
                sh.append(self.text(x0, cy + r + 0.2, bx - x0 - 0.3, 0.9, [dict(t=timer[2], size=14, color=MUTED)], name='how'))
            self.fx(sh, 'fade', at=700)
        if foot:
            self.fx(self.text(x0, y1 - 0.5, bx - x0 - 0.3, 0.5, [dict(t=foot, size=14, color=MUTED)], anchor='b', name='foot'), 'fade', at=700)

    # ------------------------------------------------------------------ an exercise: a timer and the steps
    def task(self, kicker, title, steps, time, unit, fmt=None, body=None, notes=''):
        """steps – (title, text); time, unit – the numeral in the ring and the word under it; fmt – (people, caption)."""
        x0, y0, x1, y1 = self._open('Задание с таймером', kicker, title, notes, 'left', body)
        sd = self.seed()
        R = 1.45
        cx, cy = x0 + R + 0.15, y0 + (y1 - y0 - (2 * R + 0.9)) / 2 + R
        ring = [self.oval(cx, cy, R, line=(WHITE, 18, 1.0), name='track'), self.arc(cx, cy, R, 0, 270, pt=3.0)]
        ring += self.lit(cx - R + 0.3, cy - R + 0.3, 2 * R - 0.6, 2 * R - 0.6, sd, top=0.0, bottom=0.0, dim=0.38, zoom=0.5, orb=0.7, name='timer', geo='oval', glow=False)
        c = self.num_cap(time, 0.8, 1.75)
        low = 0.2 * c if ',' in time else 0.0               # a comma hangs under the digits
        ring.append(self.num(time, cx, cy - c / 2 - 0.26 - low / 2, c, align='c', name='time'))
        ring.append(self.text(cx - 1.2, cy + c / 2 + low / 2 + 0.0, 2.4, 0.36, [dict(t=unit, size=16, bold=True, color=SOFT, align='c')], name='unit'))
        self.fx(ring, 'zoom', gap=250)
        if fmt:
            k, cap_ = fmt
            fw = k * 0.42 + 0.18 + text_w(ty(cap_), 16, True) + 0.1
            fx0 = cx - fw / 2
            sh = [self.icon('person', fx0 + 0.19 + j * 0.42, cy + R + 0.62, 0.36, color=LIME, name='person %d' % (j + 1), weight=0.085) for j in range(k)]
            sh.append(self.text(fx0 + k * 0.42 + 0.18, cy + R + 0.44, fw, 0.36, [dict(t=cap_, size=16, bold=True)], anchor='m', name='format'))
            self.fx(sh, 'fade')
        sx = cx + R + 0.6
        sw = x1 - sx
        blocks = []
        for i, it in enumerate(steps):
            paras = [dict(t=it[0], size=20, bold=True, after=4)] + ([dict(t=it[1], size=15, color=MUTED)] if len(it) > 1 and it[1] else [])
            blocks.append((paras, height(paras, sw - 0.6)))
        total = sum(b[1] for b in blocks) + 0.5 * len(blocks)
        gap = min(0.75, (y1 - y0 - 0.4 - total) / max(1, len(blocks) - 1)) if len(blocks) > 1 else 0
        yy = y0 + (y1 - y0 - total - gap * (len(blocks) - 1)) / 2
        for i, (paras, hh) in enumerate(blocks):
            sh = [self.line(sx, yy, sx + sw, yy, alpha=60, name='rule %d' % (i + 1)),
                  self.num('%02d' % (i + 1), sx + sw, yy + 0.2, 0.2, outline=True, align='r', name='numeral %d' % (i + 1)),
                  self.text(sx, yy + 0.22, sw - 0.6, hh + 0.08, paras, name='step %d' % (i + 1))]
            self.fx(sh, 'rise', gap=170)
            yy += hh + 0.5 + gap
