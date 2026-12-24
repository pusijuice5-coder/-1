# -*- coding: utf-8 -*-
"""Drawn assets of the deck: the light background, the bars and rings of the dark slides, the countdown videos.

usage: python3 make_assets.py <assets dir>
needs: Pillow, ffmpeg with libx264 and aac, Liberation Sans (metric twin of Arial)
"""
import math
import os
import struct
import subprocess
import sys
import wave

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]
BOLD = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
W, H = 1920, 1080


def hexa(c, a=255):
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def dashed_ring(d, cx, cy, r, colour, width, dash_deg, gap_deg):
    a = 0.0
    while a < 360:
        d.arc((cx - r, cy - r, cx + r, cy + r), a, min(360, a + dash_deg), fill=colour, width=width)
        a += dash_deg + gap_deg


def bg_light():
    """Pale green paper: a soft vertical gradient, dashed rings in the top right corner, a hatch in the bottom right one."""
    k = 2
    im = Image.new('RGB', (W * k, H * k))
    px = ImageDraw.Draw(im)
    top, bot = hexa('F7FBF6')[:3], hexa('E8F2E6')[:3]
    for y in range(H * k):
        t = y / float(H * k - 1)
        px.line((0, y, W * k, y), fill=tuple(int(round(top[i] + (bot[i] - top[i]) * t)) for i in range(3)))
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx, cy = int(W * k * 0.965), int(H * k * 0.02)
    for r, a, dd, gg in ((300, 150, 3.2, 2.4), (390, 110, 360, 0), (500, 120, 2.2, 2.0), (640, 70, 360, 0), (800, 80, 1.6, 1.6)):
        dashed_ring(d, cx, cy, r * k, hexa('BFD9BC', a), 2 * k, dd, gg)
    for i in range(-40, 60):                                  # hatch: thin diagonals inside a corner triangle
        x0 = W * k - 30 * k * i
        d.line((x0, H * k, x0 + H * k, 0), fill=hexa('C9DFC6', 105), width=k)
    mask = Image.new('L', im.size, 0)
    md = ImageDraw.Draw(mask)
    md.polygon([(W * k, H * k), (W * k - 620 * k, H * k), (W * k, H * k - 430 * k)], fill=255)
    md.ellipse((cx - 820 * k, cy - 820 * k, cx + 820 * k, cy + 820 * k), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(26 * k))
    im.paste(ov, (0, 0), Image.composite(ov.getchannel('A'), Image.new('L', im.size, 0), mask))
    im.resize((W, H), Image.LANCZOS).save(os.path.join(OUT, 'bg_light.jpg'), quality=92)


def bars(name, colour, alpha, height=300):
    """The vertical bars of the certificate: rounded tops, the heights run as a slow wave."""
    k = 2
    im = Image.new('RGBA', (W * k, height * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bw, gap = 20 * k, 13 * k
    n = W * k // (bw + gap) + 1
    for i in range(n):
        t = i / float(n)
        hh = 0.46 + 0.30 * math.sin(t * 9.1 + 0.6) + 0.17 * math.sin(t * 23.0 + 1.9) + 0.07 * math.sin(t * 57.0)
        hh = int(max(0.07, min(1.0, hh)) * height * k * 0.94)
        x = i * (bw + gap)
        a = int(alpha * (0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 14.0 + 2.0))))
        d.rounded_rectangle((x, height * k - hh, x + bw, height * k + bw), radius=bw // 2, fill=hexa(colour, a))
    grad = Image.new('L', (1, height * k))
    for y in range(height * k):
        grad.putpixel((0, y), int(255 * min(1.0, 0.35 + 0.65 * y / float(height * k))))
    im.putalpha(Image.composite(im.getchannel('A'), Image.new('L', im.size, 0), grad.resize(im.size)).point(lambda v: v))
    a = im.getchannel('A')
    im.putalpha(Image.eval(Image.merge('L', [a]), lambda v: v))
    im.resize((W, height), Image.LANCZOS).save(os.path.join(OUT, name))


def rings(name, colour, alpha, size=1100):
    """Concentric dashed circles - the big quiet twin of the stamps."""
    k = 2
    im = Image.new('RGBA', (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size * k // 2
    for r, a, dd, gg, w in ((0.49, 1.0, 2.0, 1.7, 2), (0.42, 0.7, 360, 0, 2), (0.34, 1.0, 2.8, 2.2, 2), (0.26, 0.7, 360, 0, 2), (0.18, 1.0, 4.0, 3.2, 2)):
        dashed_ring(d, c, c, int(r * size * k), hexa(colour, int(alpha * a)), w * k, dd, gg)
    im.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name))


# ------------------------------------------------------------------ countdown videos
RATE = 22050
TIMERS = {      # name: (seconds, sound) - sound: None, 'end' (a soft tone at the end), 'tick' (a tick every second and the end tone)
    'timer_120_silent': (120, None),
    'timer_120_sound': (120, 'tick'),
    'timer_30': (30, 'end'),
    'timer_60': (60, 'end'),
}


def tone(freq, secs, vol):
    n = int(RATE * secs)
    return [vol * math.sin(2 * math.pi * freq * i / RATE) * min(1.0, i / 200.0, (n - i) / 900.0) for i in range(n)]


def audio(path, secs, sound, tail):
    total = int(RATE * (secs + tail))
    buf = [0.0] * total
    if sound == 'tick':
        for s in range(secs):
            last = secs - s <= 30
            for j, v in enumerate(tone(1500 if last else 1100, 0.035, 0.30 if last else 0.20)):
                buf[s * RATE + j] += v
            if secs - s <= 10:                                 # the last ten seconds tick twice
                for j, v in enumerate(tone(1500, 0.035, 0.30)):
                    buf[s * RATE + RATE // 2 + j] += v
    for k, f in enumerate((660, 520)):
        for j, v in enumerate(tone(f, 0.45, 0.30)):
            p = secs * RATE + int(k * 0.5 * RATE) + j
            if p < total:
                buf[p] += v
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(1)
        wv.setsampwidth(2)
        wv.setframerate(RATE)
        wv.writeframes(b''.join(struct.pack('<h', int(max(-1.0, min(1.0, v)) * 32000)) for v in buf))


def timer_frame(secs, left):
    k, n = 2, 720
    im = Image.new('RGB', (n * k, n * k), hexa('0B4416')[:3])
    d = ImageDraw.Draw(im)
    c, r, w = n * k // 2, 290 * k, 30 * k
    d.arc((c - r, c - r, c + r, c + r), 0, 360, fill=hexa('17652A')[:3], width=w)
    if left > 0:
        d.arc((c - r, c - r, c + r, c + r), -90, -90 + 360.0 * left / secs, fill=hexa('6BE64B')[:3], width=w)
    dashed_ring(d, c, c, 345 * k, hexa('6BE64B')[:3], 3 * k, 2.4, 2.0)
    text = '%d:%02d' % (left // 60, left % 60) if left > 0 else 'Стоп'
    f = ImageFont.truetype(BOLD, 170 * k)
    tw = d.textlength(text, font=f)
    box = d.textbbox((0, 0), text, font=f)
    d.text((c - tw / 2, c - (box[1] + box[3]) / 2), text, font=f, fill=hexa('6BE64B')[:3] if left <= 0 else (255, 255, 255))
    return im.resize((n, n), Image.LANCZOS)


def timers():
    tmp = os.path.join(OUT, '_frames')
    for name, (secs, sound) in TIMERS.items():
        os.makedirs(tmp, exist_ok=True)
        tail = 3
        for s in range(secs + tail):
            timer_frame(secs, max(0, secs - s)).save(os.path.join(tmp, 'f%04d.png' % s))
        timer_frame(secs, secs).save(os.path.join(OUT, name + '_poster.png'))
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '1', '-i', os.path.join(tmp, 'f%04d.png')]
        if sound:
            audio(os.path.join(tmp, 'a.wav'), secs, sound, tail)
            cmd += ['-i', os.path.join(tmp, 'a.wav'), '-c:a', 'aac', '-b:a', '96k']
        cmd += ['-c:v', 'libx264', '-preset', 'veryslow', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '10', '-movflags', '+faststart',
                os.path.join(OUT, name + '.mp4')]
        subprocess.run(cmd, check=True)
        for f in os.listdir(tmp):
            os.remove(os.path.join(tmp, f))
        print('%-18s %4d s  %6.0f KB' % (name, secs, os.path.getsize(os.path.join(OUT, name + '.mp4')) / 1024.0))
    os.rmdir(tmp)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    bg_light()
    bars('bars_dark.png', '8CF06E', 58)
    rings('rings_dark.png', 'FFFFFF', 34)
    rings('rings_light.png', '0B5A1E', 30)
    timers()
    print('assets ready in', OUT)
