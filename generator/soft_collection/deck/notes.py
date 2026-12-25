# -*- coding: utf-8 -*-
"""Speaker notes of the deck: the trainer's words are taken from the manual's blocks word for word,
so the slides and the manual cannot drift apart. A reference is
  (block, step)            – the whole step of the block's flow, both counted from 1 and 0 as in the manual's source;
  (block, step, [i, …])    – only these items of the step;
  'c5' / 'l5'              – the conclusion of block 5 / the link to the next block;
  ('t', 5, [i, …])         – notes «for the trainer» of block 5;
  any other string         – goes to the notes as it is."""
import re


def clean(s):
    return s.replace('**', '').replace('{{', '').replace('}}', '')


class Manual:
    def __init__(self, day):
        self.day = day
        self.steps = []
        for b in day:
            steps = []
            for it in b['flow']:
                if it[0] == 'step':
                    steps.append([it[1], it[2], []])
                else:
                    steps[-1][2].append(it)
            self.steps.append(steps)

    def _item(self, it):
        kind, body = it[0], it[1]
        if kind == 'say':
            return ['Тренер: ' + clean(body)]
        if kind == 'do':
            return ['(' + clean(body) + ')']
        if kind == 'ask':
            return ['Вопросы группе:'] + ['– ' + clean(q) for q in body]
        return ['• ' + clean(x) for x in body]

    def notes(self, *refs):
        out, block = [], None
        for r in refs:
            if isinstance(r, str) and re.fullmatch(r'[cl]\d+', r):
                b = self.day[int(r[1:]) - 1]
                v = b['conclusion'] if r[0] == 'c' else b['link']
                v = ' '.join(v) if isinstance(v, list) else v
                out += ['', ('Вывод блока %s: ' if r[0] == 'c' else 'Связка после блока %s: ') % r[1:] + clean(v)]
            elif isinstance(r, str):
                out += ['', r]
            elif r[0] == 't':
                b = self.day[r[1] - 1]
                out += ['', 'Тренеру:'] + ['• ' + clean(b['forTrainer'][i]) for i in r[2]]
            else:
                bi, si = r[0], r[1]
                b = self.day[bi - 1]
                if block != bi:
                    out += ['', 'Мануал, блок %d (%s–%s) «%s»' % (bi, b['start'], b['end'], b['theme'])]
                    block = bi
                title, minutes, items = self.steps[bi - 1][si]
                out += ['Шаг: %s – %d мин' % (title, minutes)]
                for i, it in enumerate(items):
                    if len(r) < 3 or i in r[2]:
                        out += self._item(it)
        return '\n'.join(out).strip()
