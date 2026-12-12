# cover_mark.py <frames_in> <frames_out> : paint over the maker's mark on the monitor bezel (scene 2).
# The bezel is a dark horizontal band, so every row of the mark is replaced by the bezel colour taken just left of it,
# with feathered edges; the band is found again in every frame because the camera moves a little.
import sys, glob, os
import numpy as np
from PIL import Image
src, dst = sys.argv[1:3]
X0, X1 = 650, 752            # columns of the mark, with a margin
REF = (636, 646)             # clean bezel columns left of the mark
EDGE_COLS = (606, 640)       # where the lower edge of the screen is looked for
TOP, BOT = 2, 38             # rows of the patch below that edge
F = 6                        # feather, px
edges = []
for f in sorted(glob.glob(os.path.join(src, '*.png'))):
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
    lum = a[:, EDGE_COLS[0]:EDGE_COLS[1], :].mean(axis=(1, 2))
    seg = lum[230:340]
    hi, lo = seg[:25].mean(), seg.min()
    thr = (hi + lo) / 2
    ye = 230 + int(np.argmax(seg < thr))       # first row darker than the midpoint: the bezel starts here
    edges.append(ye)
    y0, y1 = ye + TOP, ye + BOT
    ref = a[y0:y1, REF[0]:REF[1], :].mean(axis=1, keepdims=True)          # one colour per row
    patch = np.repeat(ref, X1 - X0, axis=1)
    h, w = y1 - y0, X1 - X0
    ax = np.minimum(np.arange(w), np.arange(w)[::-1]) / F
    ay = np.minimum(np.arange(h) / 2.0, np.arange(h)[::-1] / F)
    alpha = np.clip(np.minimum.outer(ay, ax), 0, 1)[:, :, None]
    a[y0:y1, X0:X1, :] = a[y0:y1, X0:X1, :] * (1 - alpha) + patch * alpha
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(dst, os.path.basename(f)))
print('frames', len(edges), '| screen edge row min..max', min(edges), max(edges))
