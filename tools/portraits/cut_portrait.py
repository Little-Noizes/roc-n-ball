#!/usr/bin/env python3
"""Cut a headshot from a sheet into a game portrait label map (data/sprites/portrait_<id>.json).

Same method as tools/sprites/cut_sheet.py: every source pixel is classified into hair, skin, kit, trim
or ink (with shades), then shrunk by majority vote to the portrait size (64 px tall), thin dark lines
weighted 1.5x so eyes and outlines survive. The black background becomes transparent. The game paints
the labels with each character's colours (scripts/view/sprite_painter.gd), so one portrait can be
recoloured; until Castro's headshots arrive, the other characters use Roc's portrait recoloured.

Usage: python3 tools/portraits/cut_portrait.py SHEET X0 Y0 X1 Y1 ID [--flip]
  e.g. python3 tools/portraits/cut_portrait.py assets/reference/characters/roc-sheet-castro.jpg 0 0 372 362 roc
"""
import base64, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
sys.argv += [] 
SHEET, X0, Y0, X1, Y1, ID = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6]
FLIP = '--flip' in sys.argv
H = 64
HAIR_HUE = float(os.environ.get('HAIR_HUE', 30.5))
LABELS = ['hair0', 'hair1', 'hair2', 'hair3', 'skin0', 'skin1', 'skin2', 'skin3', 'kit0', 'kit1', 'kit2', 'trim0', 'trim1', 'ink']
INK = LABELS.index('ink')

def classify(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    v = mx
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    out = np.full(r.shape, INK)
    kit = (h > 195) & (h < 265) & (s > 0.35) & (v >= 0.2)
    trim = (s < 0.16) & (v > 0.45) & ~kit
    warm = ~kit & ~trim & (v >= 0.25)
    # Measured on the 22 Dec sheet: hair hue 32-36 degrees, skin and its shadows 18-29.
    hair = warm & (h >= HAIR_HUE) & (s > 0.3)
    skin = warm & ~hair
    for mask, cuts, base in ((hair, [0.86, 0.72, 0.58], 'hair'), (skin, [0.9, 0.78, 0.6], 'skin')):
        lvl = sum((v < c).astype(int) for c in cuts)
        out = np.where(mask, LABELS.index(base + '0') + lvl, out)
    out = np.where(kit, LABELS.index('kit0') + np.where(v > 0.45, 0, np.where(v > 0.27, 1, 2)), out)
    out = np.where(trim, np.where(v > 0.72, LABELS.index('trim0'), LABELS.index('trim1')), out)
    return np.where(v < 0.25, INK, out)

src = np.asarray(Image.open(SHEET).convert('RGB').crop((X0, Y0, X1, Y1))).astype(float) / 255
# background: dark pixels connected to the crop border
dark = src.max(-1) < 0.12
lab, _ = ndimage.label(dark)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
bg = np.isin(lab, list(border))
cls = classify(src)
h, w = cls.shape
scale = H / h
tw, th = max(1, round(w * scale)), H
out = np.full((th, tw), 255, np.uint8)
for ty in range(th):
    for tx in range(tw):
        y0, y1 = int(ty / scale), max(int((ty + 1) / scale), int(ty / scale) + 1)
        x0, x1 = int(tx / scale), max(int((tx + 1) / scale), int(tx / scale) + 1)
        c = cls[y0:y1, x0:x1].ravel(); b = bg[y0:y1, x0:x1].ravel()
        if b.mean() > 0.55:
            continue
        votes = np.bincount(c[~b], minlength=len(LABELS)).astype(float)
        votes[INK] *= 1.5
        out[ty, tx] = int(votes.argmax())
def group(v):
    return 'hair' if v <= 3 else 'skin' if v <= 7 else 'other'
for _ in range(2):
    fixed = out.copy()
    for y in range(1, th - 1):
        for x in range(1, tw - 1):
            g = group(out[y, x]) if out[y, x] != 255 else None
            if g not in ('hair', 'skin'):
                continue
            nb = [out[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx)]
            other = 'skin' if g == 'hair' else 'hair'
            same = sum(1 for n in nb if n != 255 and group(n) == g)
            opp = [n for n in nb if n != 255 and group(n) == other]
            if same <= 1 and len(opp) >= 5:
                fixed[y, x] = np.bincount(opp).argmax()
    out = fixed
if FLIP:
    out = out[:, ::-1]
data = {'labels': LABELS, 'frames': {'portrait': {'w': int(tw), 'h': int(th), 'ax': 0, 'ay': int(th - 1),
        'data': base64.b64encode(np.ascontiguousarray(out).tobytes()).decode()}}}
os.makedirs('data/sprites', exist_ok=True)
json.dump(data, open(f'data/sprites/portrait_{ID}.json', 'w'), separators=(',', ':'))
print(ID, tw, th)
