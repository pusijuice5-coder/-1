# -*- coding: utf-8 -*-
"""Pictures for the «Soft Collection» deck: green silk for the lit elements, the dark background, the big
numerals – all drawn here, the same seed gives the same picture – and the photographs from photos/, which are
cut to the shape of a card, a circle or a band and darkened under the text the same way the silk is."""
import os
import hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NUM_FONT = os.path.join(HERE, 'fonts', 'Unbounded.ttf')

# the bank's colours: the dark green and the lime of the logo
INK = (5, 14, 10)
DEEP = (12, 33, 25)
FOREST = (23, 63, 53)          # 173F35
LEAF = (30, 122, 62)
LIME = (76, 234, 76)           # 4CEA4C
MINT = (200, 245, 205)

# seeds whose folds look good in a tall card
SEEDS = [11, 23, 37, 58, 72, 89, 5, 17, 29, 93, 104, 118, 131, 147]


def _ramp(t, stops):
    """t in 0..1 -> rgb by a list of (pos, colour)"""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,), dtype=np.float32)
    for (p0, c0), (p1, c1) in zip(stops[:-1], stops[1:]):
        m = (t >= p0) & (t <= p1)
        k = ((t - p0) / max(p1 - p0, 1e-6))[..., None]
        seg = np.array(c0, dtype=np.float32) + (np.array(c1, dtype=np.float32) - np.array(c0, dtype=np.float32)) * k
        out = np.where(m[..., None], seg, out)
    return out


def _shade(rgb, top=0.0, bottom=0.0, dim=0.0, hold=0.0, xdark=None, xlow=None):
    """Darkens a picture towards the background colour where a text lies on it – see silk().
    xlow=(from, to) – the darkening of the bottom fades out between these shares of the width: the text is on the left."""
    H, W = rgb.shape[:2]
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    if hold > 0:
        a = max(0.02, 1 - hold - 0.24)
        b = max(a + 0.05, 1 - hold - 0.02)
        low = bottom * np.clip((yy - a) / (b - a), 0, 1) ** 1.3
    else:
        low = np.clip(bottom * ((yy - 0.42) / 0.58), 0, 1)
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    if xlow:
        low = low * np.clip((xlow[1] - xx) / (xlow[1] - xlow[0]), 0, 1)
    dark = np.clip(top * (1 - yy / 0.42), 0, 1) + low
    if xdark:
        dark = dark + xdark[0] * np.clip(1 - (xx - xdark[1] * 0.45) / (xdark[1] * 0.55), 0, 1) ** 1.2
    dark = np.clip(dim + (1 - dim) * dark, 0, 0.95)[..., None]
    return rgb * (1 - dark) + np.array(INK, dtype=np.float32) * dark


def silk(w, h, seed, zoom=0.55, top=0.0, bottom=0.0, dim=0.0, waves=3, hold=0.0, orb=0.0, xdark=None):
    """Folds of glossy green silk, w x h px: a height field of a few warped waves, lit from the upper left.
    top / bottom darken the upper 42% / the lower 58% towards the edge (for the text), dim darkens all of it.
    hold – the share of the height at the bottom that the text takes: there the darkening keeps its full strength.
    orb – shades the picture as a ball (for round pictures); xdark=(strength, upto) darkens the left part for a text."""
    rng = np.random.default_rng(seed)
    S = 2                                                  # supersampling
    W, H = w * S, h * S
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    m = max(W, H)
    u = (x - W / 2) / m * zoom
    v = (y - H / 2) / m * zoom
    for _ in range(2):                                     # domain warp: slow, large bends
        a1, a2 = rng.uniform(0.10, 0.20, 2)
        f1, f2 = rng.uniform(0.7, 1.5, 2)
        p1, p2 = rng.uniform(0, 6.283, 2)
        u, v = u + a1 * np.sin(6.283 * f1 * v + p1), v + a2 * np.sin(6.283 * f2 * u + p2)
    hgt = np.zeros_like(u)
    ang0 = rng.uniform(0.5, 1.3)
    for k in range(waves):
        ang = ang0 + rng.uniform(-0.35, 0.35)
        f = rng.uniform(1.5, 2.3) * (1 + 0.8 * k)
        amp = 1.0 / (1 + 1.5 * k)
        ph = rng.uniform(0, 6.283)
        hgt += amp * np.sin(6.283 * f * (u * np.cos(ang) + v * np.sin(ang)) + ph)
    gy, gx = np.gradient(hgt)
    k = 0.040 * m / zoom
    nx, ny, nz = -gx * k, -gy * k, np.ones_like(gx)
    n = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / n, ny / n, nz / n
    L = np.array([-0.45, -0.60, 0.66]); L = L / np.linalg.norm(L)
    diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    Hh = L + np.array([0, 0, 1.0]); Hh = Hh / np.linalg.norm(Hh)
    spec = np.clip(nx * Hh[0] + ny * Hh[1] + nz * Hh[2], 0, 1) ** 38
    rim = (1 - nz) ** 1.6
    t = np.clip(0.06 + 0.84 * diff ** 1.5, 0, 1)
    rgb = _ramp(t, [(0.0, INK), (0.28, DEEP), (0.52, FOREST), (0.78, LEAF), (1.0, LIME)])
    rgb = rgb + spec[..., None] * np.array(MINT, dtype=np.float32) * 0.80
    rgb = rgb + rim[..., None] * np.array(LIME, dtype=np.float32) * 0.08
    rgb = _shade(rgb, top, bottom, dim, hold, xdark)
    if orb:
        rr = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
        ball = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
        rgb = rgb * (1 - orb * (1 - ball) ** 1.1)[..., None]
        glint = np.exp(-(((x - W * 0.34) / (W * 0.20)) ** 2 + ((y - H * 0.27) / (H * 0.15)) ** 2))
        rgb = rgb + (orb * 0.55 * glint)[..., None] * np.array(MINT, dtype=np.float32) * 0.5
        rgb = rgb + (orb * np.clip(rr - 0.80, 0, 0.2) * 2.2 * (y > H * 0.45))[..., None] * np.array(LIME, dtype=np.float32) * 0.45
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
    return img.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.7))


def background(w=1920, h=1080, seed=3):
    """The dark slide background: near-black green, soft glows in the corners, a faint grain against banding."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / w, y / h
    base = np.zeros((h, w, 3), dtype=np.float32) + np.array(INK, dtype=np.float32)

    def blob(cx, cy, rx, ry, col, a):
        d = ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2
        return np.exp(-d * 1.6)[..., None] * np.array(col, dtype=np.float32) * a

    base += blob(0.10, 0.05, 0.55, 0.60, FOREST, 0.55)
    base += blob(0.95, 1.00, 0.60, 0.70, FOREST, 0.50)
    base += blob(0.62, 0.45, 0.50, 0.55, (14, 40, 30), 0.45)
    base += rng.normal(0, 1.1, (h, w, 1)).astype(np.float32)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), 'RGB')


def _melt(art_, box, fade='l', soft=0.45, peak=1.0):
    """A picture (float array) that dissolves into the slide background behind it – art without a frame.
    box = (x, y, w, h) in shares of the slide; fade: the sides where the picture dissolves ('l', 'r', 't', 'b' in any
    combination) or 'o' for an oval spot; soft – the width of the dissolving zone as a share of the picture."""
    h, w = art_.shape[:2]
    bg = background()
    BW, BH = bg.size
    x0, y0, bw, bh = box
    crop = bg.crop((int(round(x0 * BW)), int(round(y0 * BH)), int(round((x0 + bw) * BW)), int(round((y0 + bh) * BH))))
    base = np.asarray(crop.resize((w, h), Image.BICUBIC)).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / max(w - 1, 1), yy / max(h - 1, 1)
    m = np.ones((h, w), dtype=np.float32)

    def ramp(t):
        t = np.clip(t / soft, 0, 1)
        return t * t * (3 - 2 * t)

    if 'o' in fade:
        r = np.sqrt(((u - 0.5) / 0.5) ** 2 + ((v - 0.5) / 0.5) ** 2)
        m *= ramp(1 - r)
    if 'l' in fade:
        m *= ramp(u)
    if 'r' in fade:
        m *= ramp(1 - u)
    if 't' in fade:
        m *= ramp(v)
    if 'b' in fade:
        m *= ramp(1 - v)
    m = (m * peak)[..., None]
    out = base * (1 - m) + art_ * m
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB')


def blend(w, h, seed, box, fade='l', soft=0.45, zoom=0.5, dim=0.0, waves=3, peak=1.0):
    """Silk that melts into the slide background – see _melt()."""
    return _melt(np.asarray(silk(w, h, seed, zoom=zoom, dim=dim, waves=waves)).astype(np.float32), box, fade, soft, peak)


# ---------------------------------------------------------------- photographs
def _cut(path, w, h, focus=(0.5, 0.5), zoom=1.0):
    """The photograph cut to w x h px. It covers the box; `focus` (shares of the photograph) is the middle of the
    window, as far as the edges allow; zoom > 1 takes a smaller window."""
    im = Image.open(path).convert('RGB')
    W, H = im.size
    k = max(w / W, h / H) * zoom
    cw, ch = w / k, h / k
    cx = min(max(focus[0] * W, cw / 2), W - cw / 2)
    cy = min(max(focus[1] * H, ch / 2), H - ch / 2)
    return im.resize((w, h), Image.LANCZOS, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))


def photo(path, w, h, focus=(0.5, 0.5), zoom=1.0, top=0.0, bottom=0.0, dim=0.0, hold=0.0, xdark=None, orb=0.0, right=0.0, xlow=None):
    """A photograph for a lit element, w x h px; top / bottom / dim / hold / xdark darken it for the text as in silk().
    orb – shades the rim of a round picture. right – for a band that is much wider than the photograph: the share of
    the band's width the photograph takes at its right side, in full height; to the left it fades into the dark."""
    if right:
        pw = int(round(w * right))
        rgb = np.zeros((h, w, 3), dtype=np.float32) + np.array(INK, dtype=np.float32)
        ph = np.asarray(_cut(path, pw, h, focus, zoom)).astype(np.float32)
        t = np.clip(np.linspace(0, 1, pw, dtype=np.float32) / 0.35, 0, 1)
        m = (t * t * (3 - 2 * t))[None, :, None]
        rgb[:, w - pw:] = rgb[:, w - pw:] * (1 - m) + ph * m
    else:
        rgb = np.asarray(_cut(path, w, h, focus, zoom)).astype(np.float32)
    rgb = _shade(rgb, top, bottom, dim, hold, xdark, xlow)
    if orb:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        rr = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        rgb = rgb * (1 - orb * np.clip((rr - 0.55) / 0.45, 0, 1) ** 1.6)[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')


def photo_blend(path, w, h, box, fade='l', soft=0.45, dim=0.0, peak=1.0, focus=(0.5, 0.5), zoom=1.0):
    """A photograph without a frame that melts into the slide background – see _melt()."""
    return _melt(np.asarray(photo(path, w, h, focus, zoom, dim=dim)).astype(np.float32), box, fade, soft, peak)


def wave(kind, w, h, color=LIME, alpha=255, bars=26):
    """The picture of a voice: thin upright bars. 'soft' – low and rising to the end like a question,
    'even' – steady with a firm stop, 'sharp' – ragged peaks."""
    S = 3
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng({'soft': 4, 'even': 9, 'sharp': 21}[kind])
    step = w * S / bars
    bw = step * 0.42
    for i in range(bars):
        t = i / (bars - 1)
        if kind == 'soft':
            a = 0.16 + 0.10 * np.sin(t * 9.0) + 0.05 * rng.random() + 0.30 * max(0.0, t - 0.72) / 0.28
        elif kind == 'even':
            a = (0.50 + 0.07 * np.sin(t * 12.0)) * (1.0 if t < 0.90 else 0.45)
        else:
            a = 0.25 + 0.75 * rng.random() ** 0.7
        a = float(np.clip(a, 0.06, 1.0))
        bh = a * h * S * 0.92
        cx = (i + 0.5) * step
        d.rounded_rectangle([cx - bw / 2, (h * S - bh) / 2, cx + bw / 2, (h * S + bh) / 2], radius=bw / 2, fill=tuple(color) + (alpha,))
    return im.resize((w, h), Image.LANCZOS)


def icon(kind, px, color=(255, 255, 255), alpha=255, weight=0.075):
    """Line icons as transparent PNG: 'check', 'cross', 'person', 'dial' (a clock face), 'plus', 'arrow', 'lock'."""
    S = 4
    n = px * S
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = tuple(color) + (alpha,)
    lw = max(2, int(round(n * weight)))

    def stroke(pts):
        d.line([(x * n, y * n) for x, y in pts], fill=c, width=lw, joint='curve')
        for x, y in pts:
            d.ellipse([x * n - lw / 2, y * n - lw / 2, x * n + lw / 2, y * n + lw / 2], fill=c)

    if kind == 'check':
        stroke([(0.16, 0.54), (0.40, 0.76), (0.84, 0.26)])
    elif kind == 'cross':
        stroke([(0.2, 0.2), (0.8, 0.8)])
        stroke([(0.8, 0.2), (0.2, 0.8)])
    elif kind == 'plus':
        stroke([(0.5, 0.14), (0.5, 0.86)])
        stroke([(0.14, 0.5), (0.86, 0.5)])
    elif kind == 'arrow':
        stroke([(0.10, 0.5), (0.88, 0.5)])
        stroke([(0.60, 0.24), (0.88, 0.5), (0.60, 0.76)])
    elif kind == 'person':
        d.ellipse([0.33 * n, 0.08 * n, 0.67 * n, 0.42 * n], outline=c, width=lw)
        d.arc([0.14 * n, 0.52 * n, 0.86 * n, 1.36 * n], 180, 360, fill=c, width=lw)
        stroke([(0.14, 0.94), (0.86, 0.94)])
    elif kind == 'lock':
        d.arc([0.28 * n, 0.10 * n, 0.72 * n, 0.62 * n], 180, 360, fill=c, width=lw)
        stroke([(0.28, 0.36), (0.28, 0.46)])
        stroke([(0.72, 0.36), (0.72, 0.46)])
        d.rounded_rectangle([0.18 * n, 0.46 * n, 0.82 * n, 0.90 * n], radius=0.08 * n, outline=c, width=lw)
    elif kind == 'dial':
        lw2 = max(2, int(round(n * 0.006)))
        d.ellipse([lw2, lw2, n - lw2, n - lw2], outline=tuple(color) + (int(alpha * 0.55),), width=lw2)
        for k in range(60):
            a = k * 6.0 * np.pi / 180
            big = k % 5 == 0
            r0, r1 = (0.855 if big else 0.905), 0.935
            wd = max(2, int(round(n * (0.007 if big else 0.003))))
            d.line([(n / 2 + np.sin(a) * r0 * n / 2, n / 2 - np.cos(a) * r0 * n / 2),
                    (n / 2 + np.sin(a) * r1 * n / 2, n / 2 - np.cos(a) * r1 * n / 2)],
                   fill=tuple(color) + (alpha if big else int(alpha * 0.5),), width=wd)
    return im.resize((px, px), Image.LANCZOS)


_cap = {}


def cap_ratio(weight=300):
    """Height of the digit «0» in the numeral font as a share of the font size."""
    if weight not in _cap:
        f = ImageFont.truetype(NUM_FONT, 1000)
        f.set_variation_by_axes([weight])
        l, t, r, b = f.getbbox('0', anchor='ls')
        _cap[weight] = (b - t) / 1000.0
    return _cap[weight]


PAD = 0.24      # free space above and below the digits in a numeral picture, as a share of the digit height


def numeral(text, cap_px, color=(255, 255, 255), alpha=255, outline=0, weight=300):
    """A numeral in Unbounded as a transparent PNG; outline>0 draws only the contour of that width, px.
    The picture is cap_px * (1 + 2*PAD) high, the digits stand on the same baseline in every picture."""
    size = int(round(cap_px / cap_ratio(weight)))
    f = ImageFont.truetype(NUM_FONT, size)
    f.set_variation_by_axes([weight])
    pad = int(round(cap_px * PAD))
    l, t, r, b = f.getbbox(text, anchor='ls')
    W, H = (r - l) + 2 * pad, cap_px + 2 * pad
    org = (pad - l, pad + cap_px)
    fill = Image.new('L', (W, H), 0)
    ImageDraw.Draw(fill).text(org, text, font=f, fill=255, anchor='ls')
    if outline:
        fat = Image.new('L', (W, H), 0)
        ImageDraw.Draw(fat).text(org, text, font=f, fill=255, anchor='ls', stroke_width=outline, stroke_fill=255)
        a = np.clip(np.asarray(fat).astype(np.int16) - np.asarray(fill).astype(np.int16), 0, 255).astype(np.uint8)
        mask = Image.fromarray(a, 'L')
    else:
        mask = fill
    out = Image.new('RGBA', (W, H), tuple(color) + (0,))
    out.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    return out


def chevrons(w=360, h=420, color=LIME, alpha=120):
    """The thin double arrow of the left column."""
    S = 3
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = tuple(color) + (alpha,)
    for dy in (0.0, 0.36):
        y0 = (0.05 + dy) * h * S
        pts = [(0.04 * w * S, y0), (0.92 * w * S, y0 + 0.27 * h * S), (0.04 * w * S, y0 + 0.54 * h * S)]
        d.line(pts[:2], fill=c, width=int(1.5 * S))
        d.line(pts[1:], fill=c, width=int(1.5 * S))
    return im.resize((w, h), Image.LANCZOS)


class Cache:
    """Pictures on disk by the hash of their parameters: the second build does not draw them again."""

    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self._sha = {}

    def _path(self, kind, ext, *key):
        hsh = hashlib.sha1(repr((kind,) + key).encode('utf-8')).hexdigest()[:16]
        return os.path.join(self.folder, '%s_%s.%s' % (kind, hsh, ext))

    def silk(self, w, h, seed, **kw):
        p = self._path('silk5', 'jpg', w, h, seed, tuple(sorted((k, v) for k, v in kw.items() if v not in (0, 0.0, None))))
        if not os.path.exists(p):
            silk(w, h, seed, **kw).save(p, quality=90, subsampling=0)
        return p

    def blend(self, w, h, seed, box, **kw):
        p = self._path('blend1', 'jpg', w, h, seed, tuple(round(v, 4) for v in box), tuple(sorted(kw.items())))
        if not os.path.exists(p):
            blend(w, h, seed, box, **kw).save(p, quality=90, subsampling=0)
        return p

    def _photo_key(self, path):
        """A photograph is known by its contents: a new file under the old name is drawn again."""
        if path not in self._sha:
            self._sha[path] = hashlib.sha1(open(path, 'rb').read()).hexdigest()[:12]
        return self._sha[path]

    def photo(self, path, w, h, **kw):
        p = self._path('photo1', 'jpg', self._photo_key(path), w, h, tuple(sorted((k, v) for k, v in kw.items() if v not in (0, 0.0, None))))
        if not os.path.exists(p):
            photo(path, w, h, **kw).save(p, quality=88, subsampling=0)
        return p

    def photo_blend(self, path, w, h, box, **kw):
        p = self._path('pblend1', 'jpg', self._photo_key(path), w, h, tuple(round(v, 4) for v in box), tuple(sorted(kw.items())))
        if not os.path.exists(p):
            photo_blend(path, w, h, box, **kw).save(p, quality=88, subsampling=0)
        return p

    def wave(self, kind, w, h, **kw):
        p = self._path('wave1', 'png', kind, w, h, tuple(sorted(kw.items())))
        if not os.path.exists(p):
            wave(kind, w, h, **kw).save(p)
        return p

    def icon(self, kind, px, **kw):
        p = self._path('icon1', 'png', kind, px, tuple(sorted(kw.items())))
        if not os.path.exists(p):
            icon(kind, px, **kw).save(p)
        return p

    def background(self):
        p = self._path('bg2', 'jpg')
        if not os.path.exists(p):
            background().save(p, quality=92, subsampling=0)
        return p

    def numeral(self, text, cap_px, **kw):
        p = self._path('num2', 'png', text, cap_px, tuple(sorted(kw.items())))
        if not os.path.exists(p):
            numeral(text, cap_px, **kw).save(p)
        return p

    def chevrons(self):
        p = self._path('chev2', 'png')
        if not os.path.exists(p):
            chevrons().save(p)
        return p
