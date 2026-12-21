#!/usr/bin/env python3
"""Cut Castro's Roc sprite sheet into game-scale frames (prototype for Phase 4).

What it does, in order:
 1. Finds each figure on the black background (connected components after a small closing).
 2. Erases the volleyball drawn into some frames (the game draws its own ball): the ball's centre is
    searched near a hand-given estimate, scoring white and bright-blue pixels in a 41 px disc.
 3. Classifies every source pixel into a label (hair, skin, kit, trim, ink, each with shades) by hue,
    saturation and brightness, measured from the sheet (hair: hue ~33, sat ~0.45; skin: hue ~26, sat ~0.30).
 4. Shrinks to game scale (standing height 317 px -> 48 px) by majority vote per game pixel
    (thin dark lines get 1.5x weight so they survive), keeps pixels at least 42% covered,
    and darkens the outermost opaque pixels to their class's darkest shade (outline).
 5. Writes one label map per frame (8-bit PNG, value = label index, 255 = transparent) and anchors.json
    (ax, ay = the foot point: bottom opaque row, x of the hips' centroid).
Paint the label maps with paint_frames.py, one palette per character.

Usage: python3 tools/sprites/cut_sheet.py SHEET.jpg OUT_DIR
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

SHEET, OUT = sys.argv[1], sys.argv[2]
SCALE = 48.0 / 317.0
# Figures in reading order on the 22 Dec sheet (index -> frame name). 0 = portrait, 17 and 23 = loose balls.
NAMES = {1: 'front', 2: 'idle', 3: 'back', 4: 'idle2', 5: 'run0', 6: 'run1', 7: 'run2', 8: 'run3', 9: 'run4',
         10: 'run5', 11: 'run6', 12: 'run7', 13: 'ready', 14: 'bump', 15: 'set', 16: 'jump_hit', 18: 'windup',
         19: 'spike', 20: 'dive', 21: 'dive_flat', 22: 'celebrate'}
BALL_ESTIMATES = {14: (743, 781), 15: (880, 660), 19: (421, 950), 20: (657, 1105)}
LABELS = ['hair0', 'hair1', 'hair2', 'hair3', 'skin0', 'skin1', 'skin2', 'skin3', 'kit0', 'kit1', 'kit2', 'trim0', 'trim1', 'ink']
EDGE = {'hair': 'hair3', 'skin': 'skin3', 'kit': 'kit2', 'trim': 'trim1', 'ink': 'ink'}

src = np.asarray(Image.open(SHEET).convert('RGB')).astype(float) / 255
raw = ndimage.binary_opening(src.max(axis=2) > 45 / 255, iterations=1)
lab, _ = ndimage.label(ndimage.binary_closing(raw, iterations=3))
items = []
for i, sl in enumerate(ndimage.find_objects(lab)):
    area = (lab[sl] == i + 1).sum()
    if area >= 300:
        items.append((sl[0].start, sl[1].start, sl[0].stop - sl[0].start, sl[1].stop - sl[1].start, i + 1))
items.sort(key=lambda t: (t[0] // 150, t[1]))

yy, xx = np.mgrid[-20:21, -20:21]
disc = (xx ** 2 + yy ** 2) <= 400
def find_ball(ex, ey):
    best = (-1, (ex, ey))
    for cy in range(ey - 30, ey + 31, 2):
        for cx in range(ex - 30, ex + 31, 2):
            win = src[cy - 20:cy + 21, cx - 20:cx + 21]
            if win.shape[:2] != disc.shape:
                continue
            white = win.min(axis=2) > 170 / 255
            blue = (win[..., 2] > 130 / 255) & (win[..., 2] - win[..., 0] > 45 / 255)
            score = (white | blue)[disc].mean() + 0.3 * (win.max(axis=2) > 45 / 255)[disc].mean()
            if score > best[0]:
                best = (score, (cx, cy))
    return best[1]

def classify(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    v = mx
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    out = np.full(r.shape, LABELS.index('ink'))
    kit = (h > 195) & (h < 265) & (s > 0.35) & (v >= 0.2)
    trim = (s < 0.16) & (v > 0.45) & ~kit
    warm = ~kit & ~trim & (v >= 0.25)
    d_hair = ((h - 33) / 8) ** 2 + ((s - 0.45) / 0.1) ** 2 + ((v - 0.77) / 0.12) ** 2
    d_skin = ((h - 26) / 8) ** 2 + ((s - 0.30) / 0.1) ** 2 + ((v - 0.93) / 0.12) ** 2
    hair = warm & (d_hair < d_skin)
    skin = warm & ~hair
    for mask, cuts, base in ((hair, [0.86, 0.72, 0.58], 'hair'), (skin, [0.92, 0.8, 0.62], 'skin')):
        lvl = sum((v < c).astype(int) for c in cuts)
        out = np.where(mask, LABELS.index(base + '0') + lvl, out)
    out = np.where(kit, LABELS.index('kit0') + np.where(v > 0.45, 0, np.where(v > 0.27, 1, 2)), out)
    out = np.where(trim, np.where(v > 0.72, LABELS.index('trim0'), LABELS.index('trim1')), out)
    return np.where(v < 0.25, LABELS.index('ink'), out)

os.makedirs(OUT, exist_ok=True)
anchors = {}
for k, (y, x, h, w, labno) in enumerate(items):
    if k not in NAMES:
        continue
    sl = (slice(y, y + h), slice(x, x + w))
    m = (lab[sl] == labno) & raw[sl]
    if k in BALL_ESTIMATES:
        cx, cy = find_ball(*BALL_ESTIMATES[k])
        gy, gx = np.mgrid[y:y + h, x:x + w]
        m &= ((gx - cx) ** 2 + (gy - cy) ** 2) > 23 ** 2
    cls = classify(src[sl])
    tw, th = max(1, round(w * SCALE)), max(1, round(h * SCALE))
    def shrink(a):
        return np.asarray(Image.fromarray(np.uint8(a * 255)).resize((tw, th), Image.BOX)).astype(float) / 255
    cov = np.stack([shrink((cls == i) & m) for i in range(len(LABELS))], -1)
    cov[..., LABELS.index('ink')] *= 1.5
    alpha = shrink(m) > 0.42
    best = cov.argmax(-1)
    edge = alpha & ~ndimage.binary_erosion(alpha, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    out = np.full((th, tw), 255, np.uint8)
    for py in range(th):
        for px in range(tw):
            if alpha[py, px]:
                i = best[py, px]
                if edge[py, px]:
                    i = LABELS.index(EDGE[LABELS[i].rstrip('0123')])
                out[py, px] = i
    bottom = int(np.where(alpha.any(1))[0].max())
    xs = np.where(alpha[int(th * 0.35):int(th * 0.65)])[1]
    anchors[NAMES[k]] = {'w': tw, 'h': th, 'ax': int(round(xs.mean())) if len(xs) else tw // 2, 'ay': bottom}
    Image.fromarray(out, 'L').save(os.path.join(OUT, f'lab_{NAMES[k]}.png'))
json.dump({'labels': LABELS, 'frames': anchors}, open(os.path.join(OUT, 'anchors.json'), 'w'), indent=1)
print(f'{len(anchors)} frames written to {OUT}')
