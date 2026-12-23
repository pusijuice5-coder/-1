# -*- coding: utf-8 -*-
"""Countdown videos for the deck and for the practice rounds.

usage: make_timers.py <out_dir> [name ...]        (no names - all timers)
       PALETTE=bank|teal (environment): bank (default) - the corporate greens on white, teal - the first look

A timer is a list of phases (label, seconds). The picture shows the phase, its countdown and the overall progress;
a short tone marks the end of every phase, a lower double tone - the end of the whole timer.
Frames are drawn with PIL at 1 fps and encoded by ffmpeg to H.264 + AAC (plays in PowerPoint and on a phone).

needs: python3 with Pillow, ffmpeg with libx264 and aac, the font Inter: Inter-Bold.otf and Inter-Regular.otf
in /usr/share/fonts/opentype/inter (the paths are fixed in BOLD and REGULAR)
"""
import math
import os
import struct
import subprocess
import sys
import wave

from PIL import Image, ImageDraw, ImageFont

COLOURS = {     # digits, phase label, background, track of the progress bar, caption, the progress bar
    'teal': ('#0B3C49', '#0F7F8C', '#E6F0F2', '#C9E1E5', '#4C6770', '#0F7F8C'),
    'bank': ('#173F35', '#02691A', '#FFFFFF', '#DEECDD', '#5E7068', '#4CEA4C'),
}
DARK, MAIN, LIGHT, SOFT, MUTED, BAR = COLOURS[os.environ.get('PALETTE', 'bank')]
BOLD = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
REGULAR = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
RATE = 22050

def rounds(n, parts, change, start=None):
    """Phases of n rounds: parts = [(label, seconds)]; change = (seconds for the swap of roles, label of the same pause after the last round
    or None when the timer ends with the last round); `start` seconds for dealing the cards."""
    out = [('Карточки и роли', start)] if start else []
    for r in range(1, n + 1):
        out += [('Раунд %d из %d · %s' % (r, n, lab), secs) for lab, secs in parts]
        if r < n:
            out.append(('Смена ролей', change[0]))
        elif change[1]:
            out.append((change[1], change[0]))
    return out


SCREEN = (1280, 720)
TIMERS = {
    # the break slides 17 and 54: one phase, no label
    'taymer_15': dict(size=(960, 360), phases=[('', 15 * 60)], caption=''),
    # rounds of the two role plays (section 2.3 and 2.6 of the structure). Threes and fours play at the same time and finish together.
    # «Трудный клиент», 14:04-14:20, 16 minutes. Fours: the structure counts 4 rounds x (2,5 + 1 + 0,5); after the fourth round
    # there is nobody to swap with, so its half-minute is shown as «Завершаем» and both timers end at 16:00
    'taymer_klient_troyki': dict(size=SCREEN, caption=['Тройки · «Трудный клиент»', 'три раунда: 3 минуты игра + 2 минуты обратная связь'],
                                 phases=rounds(3, [('игра', 180), ('обратная связь', 120)], (30, None))),
    'taymer_klient_chetvyorki': dict(size=SCREEN, caption=['Четвёрки · «Трудный клиент»', 'четыре раунда: 2,5 минуты игра + 1 минута обратная связь'],
                                     phases=rounds(4, [('игра', 150), ('обратная связь', 60)], (30, 'Завершаем'))),
    # «Коллеге тяжело», 15:48-16:08, 20 minutes: 18 of practice + 2 for the cards and the swaps (how the 2 minutes are split is an assumption)
    'taymer_podderzhka_troyki': dict(size=SCREEN, caption=['Тройки · «Коллеге тяжело»', 'три раунда: 4 минуты разговор + 2 минуты обратная связь'],
                                     phases=rounds(3, [('разговор', 240), ('обратная связь', 120)], (30, None), start=60)),
    'taymer_podderzhka_chetvyorki': dict(size=SCREEN, caption=['Четвёрки · «Коллеге тяжело»', 'четыре раунда: 3 минуты разговор + 1,5 минуты обратная связь'],
                                         phases=rounds(4, [('разговор', 180), ('обратная связь', 90)], (30, None), start=30)),
}


def tone(freq, secs, vol=0.28):
    n = int(RATE * secs)
    out = []
    for i in range(n):
        env = min(1.0, i / (RATE * 0.02)) * min(1.0, (n - i) / (RATE * 0.12))      # soft start and tail
        out.append(vol * env * math.sin(2 * math.pi * freq * i / RATE))
    return out


def audio(path, phases, tail):
    total = sum(s for _, s in phases) + tail
    data = [0.0] * (total * RATE)
    t = 0
    for k, (_, secs) in enumerate(phases):
        t += secs
        last = k == len(phases) - 1
        marks = [(659.25, 0.0), (523.25, 0.45)] if last else [(880.0, 0.0)]       # the end: two falling tones
        for freq, shift in marks:
            start = int((t + shift) * RATE)
            for i, v in enumerate(tone(freq, 0.4)):
                if start + i < len(data):
                    data[start + i] += v
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1.0, min(1.0, v)) * 32767)) for v in data))


def frame(size, phases, sec, caption):
    """Picture for the second `sec` from the start."""
    W, H = size
    im = Image.new('RGB', size, LIGHT)
    d = ImageDraw.Draw(im)
    total = sum(s for _, s in phases)
    t, label, left, k = sec, '', 0, len(phases) - 1
    for i, (lab, secs) in enumerate(phases):
        if t < secs:
            label, left, k = lab, secs - t, i
            break
        t -= secs
    else:
        label, left = phases[-1][0], 0
    digits = '%02d:%02d' % (left // 60, left % 60)
    big = ImageFont.truetype(BOLD, int(H * (0.62 if not label else 0.46)))
    box = d.textbbox((0, 0), digits, font=big)
    y = (H - (box[3] - box[1])) / 2 - box[1] - (0 if not label else -H * 0.06)
    d.text(((W - (box[2] - box[0])) / 2 - box[0], y), digits, font=big, fill=DARK)
    if label:
        small = ImageFont.truetype(BOLD, int(H * 0.1))
        b = d.textbbox((0, 0), label, font=small)
        d.text(((W - (b[2] - b[0])) / 2, H * 0.09), label, font=small, fill=MAIN)
    bar_h = max(8, int(H * 0.035))
    if caption:
        # one or two lines above the progress bar; the font shrinks until the widest line fits the frame
        lines = [caption] if isinstance(caption, str) else list(caption)
        size_px = int(H * 0.052)
        while size_px > 12:
            tiny = ImageFont.truetype(REGULAR, size_px)
            if max(d.textlength(ln, font=tiny) for ln in lines) <= W * 0.92:
                break
            size_px -= 1
        step = int(size_px * 1.35)
        y0 = H - bar_h - int(H * 0.035) - step * len(lines)
        for i, ln in enumerate(lines):
            d.text(((W - d.textlength(ln, font=tiny)) / 2, y0 + i * step), ln, font=tiny, fill=MUTED)
    # overall progress
    d.rectangle([0, H - bar_h, W, H], fill=SOFT)
    d.rectangle([0, H - bar_h, int(W * min(1.0, sec / float(total))), H], fill=BAR)
    return im


def make(out_dir, name, spec):
    size, phases = spec['size'], spec['phases']
    total, tail = sum(s for _, s in phases), 3
    wav = os.path.join(out_dir, name + '.wav')
    mp4 = os.path.join(out_dir, name + '.mp4')
    audio(wav, phases, tail)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % size, '-r', '1', '-i', '-',
           '-i', wav, '-r', '5', '-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-pix_fmt', 'yuv420p', '-profile:v', 'main',
           '-bf', '0', '-g', '150', '-c:a', 'aac', '-b:a', '16k', '-movflags', '+faststart', '-shortest', mp4]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for sec in range(total + tail):
        p.stdin.write(frame(size, phases, sec, spec.get('caption', '')).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit('ffmpeg failed for ' + name)
    os.remove(wav)
    frame(size, phases, 0, spec.get('caption', '')).save(os.path.join(out_dir, name + '_poster.png'))
    print('%s: %d s, %d KB' % (name, total, os.path.getsize(mp4) // 1024))


def main():
    out_dir = sys.argv[1]
    names = sys.argv[2:] or sorted(TIMERS)
    os.makedirs(out_dir, exist_ok=True)
    for name in names:
        make(out_dir, name, TIMERS[name])


if __name__ == '__main__':
    main()
