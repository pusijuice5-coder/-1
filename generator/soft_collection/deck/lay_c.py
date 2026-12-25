# -*- coding: utf-8 -*-
"""Layouts, part 3: the bar of the day, a spectrum between two mistakes, a sentence with its facts marked,
the red lines, voices, a replica with a chain of people, a cloud of answers, the carousel, the triads,
sticky notes, the cover, the key to the test and the appendix list."""
from lib import *


def minutes(hhmm):
    h, m = hhmm.split(':')
    return int(h) * 60 + int(m)


class LayoutsC:
    # ------------------------------------------------------------------ the day as a bar in true proportions
    def daybar(self, kicker, title, day, breaks, notes=''):
        """day – (start, end); breaks – (start, minutes, name, text). The widths are proportional to the time."""
        x0, y0, x1, y1 = self._open('Шкала дня', kicker, title, notes, 'top')
        t0, t1 = minutes(day[0]), minutes(day[1])
        k = (x1 - x0) / (t1 - t0)
        by, bh = y0 + 1.75, 1.0
        sd = self.seed()
        cuts = [t0]
        for b in breaks:
            cuts += [minutes(b[0]), minutes(b[0]) + b[1]]
        cuts.append(t1)
        work = []
        for a, b in zip(cuts[0::2], cuts[1::2]):
            work.append(self.glass(x0 + (a - t0) * k + 0.04, by, (b - a) * k - 0.08, bh, r=0.14, name='work'))
        self.fx(work, 'wipe-l', dur=900, gap=500)
        ticks = [day[0]] + [b[0] for b in breaks] + [day[1]]
        tk = []
        for i, t in enumerate(ticks):
            x = x0 + (minutes(t) - t0) * k
            al = 'l' if i == 0 else ('r' if i == len(ticks) - 1 else 'c')
            tk.append(self.num(t, x, by + bh + 0.3, 0.2, align=al, name='time %d' % (i + 1), color='D6F0DE', alpha=225))
        self.fx(tk, 'fade', gap=250)
        for i, (st, mins, name, txt) in enumerate(breaks):
            x = x0 + (minutes(st) - t0) * k
            w = mins * k
            sh = self.lit(x + 0.04, by, w - 0.08, bh, sd + i * 7, r=0.14, top=0.0, bottom=0.0, dim=0.0, zoom=0.9, name='break %d' % (i + 1))
            cx = x + w / 2
            sh.append(self.line(cx, by - 0.12, cx, by - 0.5, alpha=75, name='leader %d' % (i + 1)))
            sh.append(self.text(cx - 1.6, by - 1.5, 3.2, 0.95, [dict(t=name, size=20, bold=True, align='c', after=3),
                                                                dict(t=txt, size=14.5, color=SOFT, align='c')], anchor='b', name='label %d' % (i + 1)))
            self.fx(sh, 'drop', gap=260)

    # ------------------------------------------------------------------ between two mistakes: not the middle but a point for each
    def spectrum(self, kicker, title, ends, mid, marks, rail, notes=''):
        """ends – the two mistakes; mid – the crossed-out middle; marks – (share of the bar, name, text); rail – the rule."""
        x0, y0, x1, y1 = self._open('Спектр', kicker, title, notes, 'top')
        xa, xb = x0 + 0.35, x1 - 0.35
        yb = y0 + 1.55
        bar = self.glass(xa, yb - 0.07, xb - xa, 0.14, r=0.07, a=(30, 30), la=0, name='bar')
        self.fx(bar, 'wipe-l', dur=800, gap=350)
        e = []
        for k, (t, x, al) in enumerate(((ends[0], xa, 'l'), (ends[1], xb, 'r'))):
            e.append(self.oval(x, yb, 0.16, fill=('2A0E0B', 100), line=(CORAL, 100, 1.5), name='end %d' % (k + 1)))
            e.append(self.icon('cross', x, yb, 0.16, color=CORAL, weight=0.12))
            e.append(self.text(x if al == 'l' else x - 4.0, yb - 0.95, 4.0, 0.5, [dict(t=t, size=22, bold=True, align=al)], anchor='b', name='end name %d' % (k + 1)))
            e.append(self.tag(x if al == 'l' else x - 4.0, yb - 1.32, 4.0, 'Ошибка', align=al, color=CORAL, name='end tag %d' % (k + 1)))
        self.fx(e, 'fade', gap=350)
        mx = (xa + xb) / 2
        m = [self.oval(mx, yb, 0.2, line=(WHITE, 55, 1.0), dash=True, name='middle'),
             self.text(mx - 2.2, yb - 0.82, 4.4, 0.4, [dict(t=mid, size=16, color=MUTED, strike=True, align='c')], anchor='b', name='middle name')]
        self.fx(m, 'fade', gap=350)
        sd = self.seed()
        for k, (p, t, b) in enumerate(marks):
            x = xa + (xb - xa) * p
            sh = self.orb(x, yb, 0.3, True, sd + k * 7, name='point %d' % (k + 1), ripples=1)
            sh.append(self.line(x, yb + 0.5, x, yb + 0.92, alpha=70, name='leader %d' % (k + 1)))
            sh.append(self.text(x - 2.1, yb + 1.05, 4.2, 1.3, [dict(t=t, size=23, bold=True, align='c', after=4), dict(t=b, size=16, color=SOFT, align='c')], name='point text %d' % (k + 1)))
            self.fx(sh, 'rise', click=True, gap=300)
        rw = text_w(ty(rail), 17, True) + 1.0
        self.fx(self.pill(mx - rw / 2, y1 - 0.62, rw, 0.56, rail, mode='line', size=17, name='rule'), 'fade', click=True)

    # ------------------------------------------------------------------ a sentence with its facts marked
    def annot(self, kicker, title, parts, empty, notes=''):
        """parts – (tag, piece of the sentence); empty – (phrase, tag, text): a replica without a single fact."""
        x0, y0, x1, y1 = self._open('Фраза с разметкой', kicker, title, notes, 'top')
        n = len(parts)
        gap = 0.16
        w = (x1 - x0 - gap * (n - 1)) / n
        by, bh = y0 + 0.5, 1.5
        for i, (tg, ph) in enumerate(parts):
            x = x0 + i * (w + gap)
            size = fit(ph, w - 0.6, (24, 22, 21, 20, 19), True, max_lines=2)[0]
            sh = [self.tag(x + 0.04, by - 0.36, w, tg, name='fact %d' % (i + 1)),
                  self.glass(x, by, w, bh, r=0.16, name='piece %d' % (i + 1)),
                  self.line(x + 0.3, by + bh - 0.26, x + w - 0.3, by + bh - 0.26, alpha=100, pt=2.5, name='underline %d' % (i + 1)),
                  self.text(x + 0.3, by + 0.14, w - 0.6, bh - 0.56, [dict(t=ph, size=size, bold=True)], anchor='m', name='words %d' % (i + 1))]
            self.fx(sh, 'rise', click=i > 0, gap=200)
        ey, eh = by + bh + 0.85, y1 - (by + bh + 0.85) - 0.4
        ew = 4.6
        sh = [self.tag(x0 + 0.04, ey - 0.36, ew, empty[1], color=CORAL, name='empty tag'),
              self.glass(x0, ey, ew, eh, name='empty', geo='bubble', tail=(-0.32, 0.72), a=(11, 5)),
              self.text(x0 + 0.34, ey, ew - 0.68, eh, [dict(t=empty[0], size=23, bold=True, color=MUTED)], anchor='m', name='empty words'),
              self.line(x0 + ew + 0.3, ey + eh / 2, x0 + ew + 1.15, ey + eh / 2, alpha=80, pt=1.25, head=True, name='arrow'),
              self.text(x0 + ew + 1.45, ey, x1 - x0 - ew - 1.5, eh, [dict(t=empty[2], size=20, bold=True)], anchor='m', name='what next')]
        self.fx(sh, 'rise', click=True)

    # ------------------------------------------------------------------ three red lines
    def redlines(self, kicker, title, items, active=None, body=None, notes='', morph=False, build=False):
        """items – (name, short, detail): three lines across the slide; the active one glows and shows its detail."""
        x0, y0, x1, y1 = self._open('Красные линии', kicker, title, notes, 'left', body, morph, build)
        n = len(items)
        bh = (y1 - y0) / n
        for i, it in enumerate(items):
            top = y0 + i * bh
            ly = top + 0.98
            on = active == i + 1
            sh = [self.num('%02d' % (i + 1), x0, ly - 0.56, 0.36, outline=not on, name='numeral %s %d' % ('on' if on else 'off', i + 1),
                           color=CORAL if not on else None, alpha=190 if not on else None),
                  self.text(x0 + 1.15, ly - 0.8, x1 - x0 - 1.15, 0.65, [dict(t=it[0], size=24 if on else 22, bold=True, color=WHITE if on else SOFT)],
                            anchor='b', name=self.N('name %d' % (i + 1))),
                  self.line(x0, ly, x1, ly, color=CORAL, alpha=80, pt=1.0, name=self.N('line %d' % (i + 1))),
                  self.oval(x0, ly, 0.06, fill=(CORAL, 100), name=self.N('knot %d' % (i + 1)))]
            if on:
                sh.append(self.line(x0, ly, x1, ly, color=CORAL, alpha=100, pt=2.75, glow=7, name=self.N('hot line')))
            sh.append(self.text(x0 + 1.15, ly + 0.2, x1 - x0 - 1.4, bh - 1.25, [dict(t=it[2] if on else it[1], size=17 if on else 15.5, color=WHITE if on else MUTED)],
                                name=self.N('text %d' % (i + 1))))
            self.fx(sh, 'wipe-l', dur=650, gap=300)

    # ------------------------------------------------------------------ voices
    def voices(self, kicker, title, items, active=None, phrase=None, body=None, notes=''):
        """items – (wave, name, text): 'soft', 'even' or 'sharp'. phrase – the sentence all three voices say."""
        x0, y0, x1, y1 = self._open('Голоса', kicker, title, notes, 'left', body)
        sd = self.seed()
        top = y0
        if phrase:
            ph = 2.05
            size = fit(phrase, x1 - x0 - 1.0, (30, 28, 26, 24), True, max_lines=2)[0]
            sh = [self.tag(x0 + 0.08, y0 + 0.02, 5, 'Одна фраза', name='label')]
            sh += self.lit(x0, y0 + 0.36, x1 - x0, ph - 0.36, sd, top=0.0, bottom=0.0, dim=0.4, zoom=0.5, name='phrase bubble', geo='bubble', tail=(-0.36, 0.66))
            sh.append(self.text(x0 + 0.5, y0 + 0.36, x1 - x0 - 1.0, ph - 0.36, [dict(t=balance(phrase, size, x1 - x0 - 1.0), size=size, bold=True)], anchor='m', name='phrase'))
            self.fx(sh, 'rise', gap=350)
            top = y0 + ph + 0.55
        n = len(items)
        g = 0.16
        rh = (y1 - top - g * (n - 1)) / n
        for i, (wv, name, txt) in enumerate(items):
            yy = top + i * (rh + g)
            on = active == i + 1
            sh = (self.lit(x0, yy, x1 - x0, rh, sd + 7, top=0.0, bottom=0.0, dim=0.5, zoom=0.5, name='voice %d' % (i + 1))
                  if on else [self.glass(x0, yy, x1 - x0, rh, name='voice %d' % (i + 1))])
            lw = 3.5
            paras = [dict(t=name, size=20 if not phrase else 18, bold=True, after=4)] + ([dict(t=txt, size=14.5, color=SOFT if on else MUTED)] if txt else [])
            sh.append(self.text(x0 + 0.36, yy + 0.1, lw, rh - 0.2, paras, anchor='m', name='voice text %d' % (i + 1)))
            self.fx(sh, 'rise', gap=120)
            wh = min(rh - 0.4, 0.95)
            wave = self.wave(wv, x0 + lw + 0.6, yy + (rh - wh) / 2, x1 - x0 - lw - 0.95, wh,
                             color=CORAL if wv == 'sharp' else (WHITE if on else LIME), alpha=255 if (on or wv == 'sharp') else 215, name='wave %d' % (i + 1))
            self.fx(wave, 'wipe-l', dur=900, gap=200)

    # ------------------------------------------------------------------ one replica and the chain that answers it
    def say(self, kicker, title, who, phrase, people, caption, body=None, notes=''):
        """The client's words in a big bubble; under it – the group answering along a chain."""
        x0, y0, x1, y1 = self._open('Реплика и цепочка', kicker, title, notes, 'left', body)
        bw, bh = x1 - x0 - 0.4, 2.6
        t0 = y0 + 0.45
        size = fit(phrase, bw - 0.9, (34, 32, 30, 28, 26, 24), True, max_lines=2)[0]
        sh = [self.tag(x0 + 0.08, t0 + 0.1, 4, who, name='who')]
        sh += self.lit(x0, t0 + 0.46, bw, bh, self.seed(), top=0.0, bottom=0.0, dim=0.48, zoom=0.5, name='bubble', geo='bubble', tail=(-0.36, 0.68))
        sh.append(self.text(x0 + 0.45, t0 + 0.46, bw - 0.9, bh, [dict(t=balance(phrase, size, bw - 0.9), size=size, bold=True)], anchor='m', name='phrase'))
        self.fx(sh, 'rise', gap=450)
        py = t0 + 0.46 + bh + 1.5
        step = 1.25
        px = x0 + 0.5
        for i in range(people):
            cx = px + i * step
            sh = [self.oval(cx, py, 0.42, fill='glass', line=(LIME if i == 0 else WHITE, 80 if i == 0 else 24, 1.0 if i == 0 else 0.75), name='seat %d' % (i + 1)),
                  self.icon('person', cx, py - 0.01, 0.42, color=LIME if i == 0 else WHITE, alpha=255 if i == 0 else 190, name='person %d' % (i + 1), weight=0.085)]
            if i:
                sh.append(self.line(cx - step + 0.5, py, cx - 0.52, py, alpha=70, head=True, name='pass %d' % i))
            self.fx(sh, 'fade', gap=140)
        self.fx(self.text(x0, py + 0.75, x1 - x0 - 0.3, 1.0, [dict(t=caption, size=16.5, color=SOFT)], name='caption'), 'fade')

    # ------------------------------------------------------------------ a question and the answers still to come
    def cloud(self, kicker, title, question, body=None, notes=''):
        """The question in a lit bubble, around it – empty bubbles for what the group will say."""
        x0, y0, x1, y1 = self._open('Облако ответов', kicker, title, notes, 'left', body)
        qx, qy, qw, qh = x0 + 1.55, y0 + 1.95, 4.75, 2.45
        size = fit(question, qw - 0.8, (24, 23, 22, 21, 20, 19), True, max_lines=4)[0]
        sh = self.lit(qx, qy, qw, qh, self.seed(), top=0.0, bottom=0.0, dim=0.42, zoom=0.5, name='question bubble', geo='bubble', tail=(-0.3, 0.66))
        sh.append(self.text(qx + 0.4, qy, qw - 0.8, qh, [dict(t=balance(question, size, qw - 0.8), size=size, bold=True)], anchor='m', name='question'))
        self.fx(sh, 'rise', gap=450)
        ghosts = [(x0 + 0.1, y0 + 0.25, 2.7, 1.1, (0.3, 0.75)), (x0 + 4.45, y0 + 0.1, 3.2, 1.25, (-0.3, 0.72)),
                  (x0 + 6.55, y0 + 2.5, 1.25, 1.0, (-0.34, 0.76)), (x0 - 0.0, y0 + 2.75, 1.2, 0.95, (0.34, 0.76)),
                  (x0 + 0.5, y0 + 5.05, 3.0, 1.1, (0.3, -0.75)), (x0 + 4.5, y0 + 5.15, 3.2, 1.05, (-0.3, -0.75))]
        for k, (gx, gy, gw, gh, tail) in enumerate(ghosts):
            sh = [self.glass(gx, gy, gw, gh, name='answer %d' % (k + 1), geo='bubble', tail=tail, a=(8, 3), la=40, dash=True),
                  self.text(gx, gy, gw, gh, [dict(t='…', size=26, bold=True, color=GREY, align='c')], anchor='m', name='dots %d' % (k + 1), count=False)]
            self.fx(sh, 'zoom', gap=150)

    # ------------------------------------------------------------------ the carousel: two rows, one of them moves
    def carousel(self, kicker, title, rows, move, timer, steps, body=None, notes=''):
        """rows – (label of the still row, label of the moving row); move – the caption of the shift;
        timer – (numeral, unit, caption); steps – what happens in every pair."""
        x0, y0, x1, y1 = self._open('Карусель', kicker, title, notes, 'left', body)
        n, step, r = 4, 1.42, 0.5
        px = x0 + 0.62
        ya, yb = y0 + 1.8, y0 + 3.9
        sd = self.seed()
        top = [self.tag(x0, ya - r - 0.42, 5.6, rows[0], name='row 1 label')]
        bot = [self.tag(x0, yb + r + 0.28, 5.6, rows[1], name='row 2 label')]
        for i in range(n):
            cx = px + i * step
            top.append(self.oval(cx, ya, r, fill='glass', line=(WHITE, 24, 0.75), name='client %d' % (i + 1)))
            top.append(self.icon('person', cx, ya - 0.01, 0.5, color=WHITE, alpha=200, name='client icon %d' % (i + 1), weight=0.085))
            bot += self.orb(cx, yb, r, True, sd + i * 7, name='operator %d' % (i + 1))
            bot.append(self.icon('person', cx, yb - 0.01, 0.5, color=WHITE, name='operator icon %d' % (i + 1), weight=0.085))
            bot.append(self.line(cx, ya + r + 0.12, cx, yb - r - 0.14, alpha=55, dash=True, name='pair %d' % (i + 1)))
        self.fx(top, 'rise', gap=250)
        self.fx(bot, 'rise', gap=350)
        ay = yb + r + 0.95
        mv = [self.line(px - 0.3, ay, px + (n - 1) * step + 0.5, ay, alpha=95, pt=1.75, head=True, name='shift'),
              self.text(px - 0.3, ay + 0.16, 5.4, 0.36, [dict(t=move, size=15, bold=True)], name='shift text')]
        self.fx(mv, 'wipe-l', dur=800, gap=300)
        cx0 = px + (n - 1) * step + r + 0.75
        tw = x1 - cx0
        rr = 0.82
        cx, cy = cx0 + tw / 2, y0 + rr + 0.9
        sh = [self.oval(cx, cy, rr, line=(WHITE, 20, 1.0), name='timer'), self.arc(cx, cy, rr, 0, 270, pt=2.75)]
        c = self.num_cap(timer[0], 0.46, rr * 1.25)
        sh.append(self.num(timer[0], cx, cy - c / 2 - 0.13, c, align='c', name='time'))
        sh.append(self.text(cx - rr, cy + c / 2 - 0.02, 2 * rr, 0.3, [dict(t=timer[1], size=12, color=SOFT, bold=True, align='c')], name='unit'))
        sh.append(self.text(cx0, cy + rr + 0.25, tw, 0.9, [dict(t=timer[2], size=14.5, color=MUTED, align='c')], name='rounds'))
        self.fx(sh, 'zoom', gap=250)
        sy = cy + rr + 1.35
        sh = [self.line(cx0, sy, x1, sy, alpha=65, name='rule'),
              self.text(cx0, sy + 0.2, tw, y1 - sy - 0.2, [dict(t=steps[0], size=17, bold=True, after=4), dict(t=steps[1], size=14, color=MUTED)], name='steps')]
        self.fx(sh, 'rise')

    # ------------------------------------------------------------------ the triads: three roles in a circle and a round by minutes
    def triad(self, kicker, title, roles, rounds, note, body=None, notes=''):
        """roles – three names, the first is lit; rounds – (minutes, name, text): the bar of a round in true proportions."""
        x0, y0, x1, y1 = self._open('Тройка', kicker, title, notes, 'left', body)
        cx, r = x0 + 2.25, 0.72
        pts = [(cx, y0 + 1.05), (cx + 1.5, y0 + 3.75), (cx - 1.5, y0 + 3.75)]
        sd = self.seed()
        tri = []
        for i, (x, y) in enumerate(pts):
            tri += self.orb(x, y, r, i == 0, sd, name='role %d' % (i + 1), ripples=1 if i == 0 else 0)
            tri.append(self.icon('person', x, y - 0.01, 0.66, color=WHITE, alpha=255 if i == 0 else 200, name='role icon %d' % (i + 1), weight=0.08))
            tri.append(self.text(x - 1.5, y + r + 0.22, 3.0, 0.36, [dict(t=roles[i], size=18, bold=True, align='c')], name='role name %d' % (i + 1)))
        self.fx(tri, 'rise', gap=350)
        arr = []
        for i in range(3):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % 3]
            dx, dy = xb - xa, yb - ya
            d = (dx * dx + dy * dy) ** 0.5
            ux, uy = dx / d, dy / d
            o = r + 0.3
            dn = 0.62 if i == 1 else 0.0                    # the lower side runs under the names of the roles
            arr.append(self.line(xa + ux * o, ya + uy * o + dn, xb - ux * o, yb - uy * o + dn, alpha=80, pt=1.25, head=True,
                                 dash=True, name='turn %d' % (i + 1)))
        self.fx(arr, 'fade', gap=300)
        self.fx(self.text(x0, y1 - 1.0, 4.5, 0.95, [dict(t=note, size=14.5, color=MUTED)], anchor='b', name='note'), 'fade', gap=200)
        bx = x0 + 4.9
        bw = x1 - bx
        total = float(sum(m for m, _, _ in rounds))
        H = y1 - y0 - 0.14 * (len(rounds) - 1)
        yy = y0
        for i, (m, name, txt) in enumerate(rounds):
            hh = H * m / total
            on = i == 1
            sh = (self.lit(bx, yy, bw, hh, sd + 7, top=0.0, bottom=0.75, dim=0.12, zoom=0.5, name='round %d' % (i + 1))
                  if on else [self.glass(bx, yy, bw, hh, name='round %d' % (i + 1))])
            lbl = '%d мин' % m
            tall = hh > 1.5
            c = self.num_cap(lbl, 0.32 if tall else 0.24, bw - 0.6)
            sh.append(self.num(lbl, bx + 0.3, yy + 0.24, c, outline=not on, name='minutes %d' % (i + 1)))
            paras = [dict(t=name, size=19 if tall else 16, bold=True, after=3)] + ([dict(t=txt, size=14, color=SOFT if on else MUTED)] if txt and hh > 1.9 else [])
            sh.append(self.text(bx + 0.3, yy + 0.24 + c + 0.14, bw - 0.6, hh - c - 0.62, paras, anchor='b' if tall else 't', name='round text %d' % (i + 1)))
            self.fx(sh, 'wipe-d', gap=260)
            yy += hh + 0.14

    # ------------------------------------------------------------------ sticky notes
    def stickers(self, kicker, title, items, active=None, body=None, notes='', morph=False, build=False):
        """items – (label, name, question, detail): notes stuck at an angle, the active one is lit."""
        x0, y0, x1, y1 = self._open('Стикеры', kicker, title, notes, 'left', body, morph, build)
        sw = 3.86
        spots = [(x0 + 0.04, y0 + 0.3, -4.0), (x0 + 3.94, y0 + 2.3, 3.0)]
        sd = self.seed()
        for i, it in enumerate(items):
            x, y, rot = spots[i]
            on = active == i + 1
            g = self.s.shapes.add_group_shape()
            g.name = self.N('sticker %d' % (i + 1))
            pad = 0.3
            paras = [dict(t=it[1], size=24, bold=True, after=7), dict(t=it[3] if on and len(it) > 3 else it[2], size=16.5, color=SOFT if on else MUTED)]
            if on:
                kw = dict(top=0.3, bottom=0.76, dim=0.08, zoom=0.55, hold=round(min(0.8, (height(paras, sw - 2 * pad) + pad) / sw) * 20 + 0.499) / 20.0)
                g.shapes.add_picture(self.cache.silk(int(sw * PXIN), int(sw * PXIN), sd, **kw), E(x), E(y), E(sw), E(sw))
                fr = self.shape(x, y, sw, sw, geo='round', r=0.06, sh=g.shapes)
                self._style(fr, '<a:noFill/>', '<a:ln w="15875"><a:solidFill><a:srgbClr val="DFFFE4"><a:alpha val="90000"/></a:srgbClr></a:solidFill></a:ln>',
                            '<a:effectLst><a:glow rad="114300"><a:srgbClr val="4CEA4C"><a:alpha val="38000"/></a:srgbClr></a:glow></a:effectLst>')
            else:
                self.glass(x, y, sw, sw, r=0.06, sh=g.shapes)
            self.tag(x + pad, y + pad - 0.04, sw - 2 * pad, it[0], sh=g.shapes)
            self.text(x + pad, y + pad + 0.4, sw - 2 * pad, sw - 2 * pad - 0.4, paras, anchor='b' if on else 't', sh=g.shapes)
            g._element.grpSpPr.find(qn('a:xfrm')).set('rot', str(int(rot * 60000)))
            self.fx(g, 'drop', gap=320)

    # ------------------------------------------------------------------ the cover
    def cover(self, kicker, title, sub, foot, path, notes='', photo=None):
        """The main thought over the art that fills the right side of the slide – silk or a photograph;
        under it – the three steps of a call."""
        self.slide(kicker, title, notes, page=False, kind='Обложка')
        if photo:
            art_ = self.blend(5.3, 0.0, SW - 5.3, SH, 23, fade='l', soft=0.42, px=150, name='art', photo=photo)
        else:
            art_ = self.blend(5.3, 0.0, SW - 5.3, SH, 23, fade='l', soft=0.55, zoom=0.5, px=150, name='art')
        self.fx(art_, 'fade', at=0, dur=1100)
        w = 6.7
        logo = self.pic(self.logo, LX, 0.6, 0.46 * self.logo_ratio, 0.46, 'logo')
        self.fx(logo, 'fade', at=150)
        self.kicker(kicker, LX, 1.62, w)
        size, n = fit(title, w, (48, 46, 44, 42, 40, 38, 36), True, max_lines=3)
        th = n * size * LHF / 72
        self.fx(self.text(LX, 2.16, w + 0.2, th + 0.1, [dict(t=balance(title, size, w), size=size, bold=True)], name='title'), 'rise', at=250, dur=700)
        self.fx(self.text(LX, 2.16 + th + 0.32, w, 1.0, [dict(t=balance(sub, 22, w, False), size=22, color=LIME)], name='subtitle'), 'rise', at=600, dur=700)
        self._t = 1100
        px, py, ph = LX, 5.62, 0.56
        for i, p in enumerate(path):
            pw = text_w(ty(p), 15, True) + 0.62
            sh = self.pill(px, py, pw, ph, p, mode='glass', size=15, name='step %d' % (i + 1))
            if i + 1 < len(path):
                sh.append(self.line(px + pw + 0.1, py + ph / 2, px + pw + 0.42, py + ph / 2, alpha=85, head=True, name='next %d' % (i + 1)))
            self.fx(sh, 'rise', gap=160)
            px += pw + 0.52
        self.fx(self.text(LX, 6.66, w, 0.26, [dict(t=foot, size=13, color=MUTED)], name='foot'), 'fade')

    # ------------------------------------------------------------------ the key to the mini-test
    def key(self, kicker, title, rows, click=True, notes=''):
        """Numbered answers in two columns; they come one by one."""
        x0, y0, x1, y1 = self._open('Ключ к тесту', kicker, title, notes, 'top')
        half = (len(rows) + 1) // 2
        cw = (x1 - x0 - GAP) / 2
        rh = (y1 - y0 - GAP * (half - 1)) / half
        for i, r in enumerate(rows):
            x, y = x0 + (i // half) * (cw + GAP), y0 + (i % half) * (rh + GAP)
            sh = [self.glass(x, y, cw, rh, r=0.16, name='row %d' % (i + 1)),
                  self.num(str(i + 1), x + 0.3, y + (rh - 0.34) / 2, 0.34, name='numeral %d' % (i + 1)),
                  self.text(x + 0.95, y, cw - 1.2, rh, [dict(t=r, size=16, color=SOFT)], anchor='m', name='answer %d' % (i + 1))]
            self.fx(sh, 'wipe-l', click=click and i > 0, gap=150)

    # ------------------------------------------------------------------ an appendix: a plain list
    def listing(self, kicker, title, rows, notes=''):
        x0, y0, x1, y1 = self._open('Приложение: список', kicker, title, notes, 'top')
        half = (len(rows) + 1) // 2
        cw = (x1 - x0 - 0.9) / 2
        cols = [[dict(t=r, size=13.5, color=SOFT, after=7) for r in rows[k * half:(k + 1) * half]] for k in range(2)]
        hh = max(height(c, cw) for c in cols) + 0.5
        if y0 + hh > 6.6:
            self.warn('the list is too long for the slide')
        sh = [self.glass(x0, y0, x1 - x0, hh, name='sheet')]
        for k in range(2):
            sh.append(self.text(x0 + 0.3 + k * (cw + 0.3), y0 + 0.28, cw, hh - 0.4, cols[k], name='list %d' % (k + 1)))
        self.fx(sh, 'fade')
