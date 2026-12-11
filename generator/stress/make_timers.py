# -*- coding: utf-8 -*-
"""Countdown videos for the deck and for the practice rounds.

usage: make_timers.py <out_dir> [name ...]        (no names - all timers)

A timer is a list of phases (label, seconds). The picture shows the phase, its countdown and the overall progress;
a short tone marks the end of every phase, a lower double tone - the end of the whole timer.
Frames are drawn with PIL at 1 fps and encoded by ffmpeg to H.264 + AAC (plays in PowerPoint and on a phone).
"""
import math
import os
import struct
import subprocess
import sys
import wave

from PIL import Image, ImageDraw, ImageFont

DARK, MAIN, LIGHT, SOFT, MUTED, WHITE = '#0B3C49', '#0F7F8C', '#E6F0F2', '#C9E1E5', '#4C6770', '#FFFFFF'
BOLD = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
REGULAR = '/usr/share/fonts/opentype/inter/Inter-Regular.otf'
RATE = 22050

TIMERS = {
    # the break slides 17 and 54: one phase, no label
    'taymer_15': dict(size=(960, 360), phases=[('', 15 * 60)], caption=''),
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
    if caption:
        tiny = ImageFont.truetype(REGULAR, int(H * 0.065))
        b = d.textbbox((0, 0), caption, font=tiny)
        d.text(((W - (b[2] - b[0])) / 2, H * 0.82), caption, font=tiny, fill=MUTED)
    # overall progress
    bar_h = max(8, int(H * 0.035))
    d.rectangle([0, H - bar_h, W, H], fill=SOFT)
    d.rectangle([0, H - bar_h, int(W * min(1.0, sec / float(total))), H], fill=MAIN)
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
