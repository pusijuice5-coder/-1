# -*- coding: utf-8 -*-
"""Переводит заголовки сертификата в кривые фирменным шрифтом банка (Suisse Intl).

Шрифт коммерческий и в репозиторий не кладётся: путь к нему передаётся аргументом.
Результат — headlines.json с контурами конкретных фраз, его и читает build_cert.py.

    python3 make_headlines.py /path/to/SuisseIntl-SemiBold.ttf
"""
import json, os, sys

import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))

# ключ = вид сертификата + язык; каждая строка списка — строка заголовка
HEADLINES = {
    "thanks_uz": ["Tashakkurnoma"],
    "thanks_ru": ["Благодарность"],
    "ny_uz": ["Yangi yil bilan!"],
    "ny_ru": ["С Новым годом!"],
}


class Rec(BasePen):
    """Пишет контур глифа командами M/L/Q/C/Z со сдвигом по x (y — вверх, единицы шрифта)."""

    def __init__(self, glyph_set, dx, dy):
        BasePen.__init__(self, glyph_set)
        self.dx, self.dy, self.cmds = dx, dy, []

    def _p(self, pt):
        return [round(pt[0] + self.dx, 2), round(pt[1] + self.dy, 2)]

    def _moveTo(self, pt):
        self.cmds.append(["M"] + self._p(pt))

    def _lineTo(self, pt):
        self.cmds.append(["L"] + self._p(pt))

    def _qCurveToOne(self, p1, p2):
        self.cmds.append(["Q"] + self._p(p1) + self._p(p2))

    def _curveToOne(self, p1, p2, p3):
        self.cmds.append(["C"] + self._p(p1) + self._p(p2) + self._p(p3))

    def _closePath(self):
        self.cmds.append(["Z"])


def main(font_path):
    tt = TTFont(font_path)
    glyph_set = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    with open(font_path, "rb") as fh:
        face = hb.Face(fh.read())
    font = hb.Font(face)
    out = {
        "meta": {
            "upm": tt["head"].unitsPerEm,
            "cap": tt["OS/2"].sCapHeight,
            "xh": tt["OS/2"].sxHeight,
            "weight": tt["OS/2"].usWeightClass,
        }
    }
    for key, lines in HEADLINES.items():
        res = []
        for text in lines:
            buf = hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(font, buf, {"kern": True, "liga": True})
            x = 0.0
            glyphs = []
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
                pen = Rec(glyph_set, x + pos.x_offset, pos.y_offset)
                glyph_set[order[info.codepoint]].draw(pen)
                if pen.cmds:
                    glyphs.append({"ci": info.cluster, "cmds": pen.cmds})
                x += pos.x_advance
            res.append({"text": text, "adv": x, "glyphs": glyphs})
        out[key] = res
    with open(os.path.join(HERE, "headlines.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print("headlines.json:", {k: [(l["text"], l["adv"]) for l in v] for k, v in out.items() if k != "meta"})


if __name__ == "__main__":
    main(sys.argv[1])
