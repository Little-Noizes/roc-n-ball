#!/usr/bin/env python3
"""Build the game's sprite sets from the cut label maps.

Each set is one JSON file in data/sprites/: the label names, then per frame its size, foot anchor
and its label map (one byte per pixel, 255 = transparent) in base64. The game paints the labels
with each character's colours at load time (scripts/view/sprite_painter.gd).

Sets: roc (Castro's sheet as cut) and one per hairstyle: long (straight, to the shoulders), short,
buzz (near-bald), medium; each also with sunglasses (_shades) for the Melbourne pair. curly_tall is
Roc's curly head on a body 4 px taller (Laura, 23 Dec 2026: "she should be the tallest player"):
single rows are repeated at four heights (two in the torso, one in the thigh, one in the shin), so
each step is 1 px and the outline stays clean; the dive, which lies flat, is lengthened instead.

Usage: python3 tools/sprites/make_sprite_sets.py [CUT_DIR] [OUT_DIR]
"""
import base64, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from restyle_heads import restyle, mane_to_hair, FRAMES, SIDE, FRONT
from heads_v2 import SIDE_V2

# heads v2 (24 Dec 2026): Roc's face pattern in each character's own hair; front view (the set frame) borrows
# the closest old style for now
SIDE.update(SIDE_V2)
FRONT.update({'straight': FRONT['long'], 'ponytail': FRONT['long'], 'spiky': FRONT['short'], 'mullet': FRONT['short']})

CUT = sys.argv[1] if len(sys.argv) > 1 else 'assets/reference/characters/cut1'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'data/sprites'
SETS = {'roc': (None, False), 'curly_tall': (None, False)}
TALL = {'curly_tall': 4}


def _repeat_at(lab, idxs, axis):
    """Repeat each row (axis 0) or column (axis 1) in idxs once; returns the new map."""
    idxs = sorted(set(int(i) for i in idxs))
    parts, last = [], 0
    for i in idxs:
        sl = [slice(None)] * 2
        sl[axis] = slice(last, i + 1); parts.append(lab[tuple(sl)])
        sl[axis] = slice(i, i + 1); parts.append(lab[tuple(sl)])
        last = i + 1
    sl = [slice(None)] * 2; sl[axis] = slice(last, None); parts.append(lab[tuple(sl)])
    return np.concatenate(parts, axis=axis)


def stretch(lab, labels, frame, n):
    """Make a frame n px taller (n = 4: two torso rows, one thigh row, one shin row).
    Returns (map, shift_x, shift_y) where the shifts move the foot anchor."""
    kit = np.isin(lab, [labels.index(k) for k in ('kit0', 'kit1', 'kit2', 'trim0', 'trim1')])
    if frame == 'dive':
        cols = np.where(kit.any(0))[0]
        body = np.where((lab != 255).any(0))[0]
        k0, k1 = cols.min(), cols.max()
        # legs trail on the side away from the head (hair); lengthen the torso and the legs
        hair = np.isin(lab, [labels.index(f'hair{i}') for i in range(4)])
        head_right = np.where(hair.any(0))[0].mean() > (k0 + k1) / 2
        legs = (body.min(), k0) if head_right else (k1, body.max())
        idx = [k0 + (k1 - k0) // 3, k0 + 2 * (k1 - k0) // 3, legs[0] + (legs[1] - legs[0]) // 3, legs[0] + 2 * (legs[1] - legs[0]) // 3]
        out = _repeat_at(lab, idx[:n], 1)
        return out, 0, 0
    rows = np.where(kit.any(1))[0]
    k0, k1 = rows.min(), rows.max()            # top of the vest, bottom of the shorts
    foot = lab.shape[0] - 1
    idx = [k0 + (k1 - k0) // 3, k0 + (k1 - k0) // 2, k1 + (foot - k1) // 3, k1 + 2 * (foot - k1) // 3]
    return _repeat_at(lab, idx[:n], 0), 0, n

for _style in SIDE_V2:
    SETS[_style] = (_style, False)
for _style in ('long', 'short', 'buzz', 'medium'):
    SETS[_style] = (_style, False)
    SETS[_style + '_shades'] = (_style, True)

meta = json.load(open(os.path.join(CUT, 'anchors.json')))
labels = meta['labels']
os.makedirs(OUT, exist_ok=True)
for name, (style, shades) in SETS.items():
    frames = {}
    for f in FRAMES:
        lab = np.asarray(Image.open(os.path.join(CUT, f'lab_{f}.png')))
        sx = sy = 0
        if style:
            lab, (sx, sy) = restyle(lab, labels, f, style, shades)
        else:
            lab = mane_to_hair(lab, labels, f)
        if name in TALL:
            lab, tx, ty = stretch(lab, labels, f, TALL[name])
            sx += tx; sy += ty
        a = meta['frames'][f]
        frames[f] = {'w': int(lab.shape[1]), 'h': int(lab.shape[0]), 'ax': int(a['ax'] + sx), 'ay': int(a['ay'] + sy),
                     'data': base64.b64encode(np.ascontiguousarray(lab, np.uint8).tobytes()).decode()}
    json.dump({'labels': labels, 'frames': frames}, open(os.path.join(OUT, f'{name}.json'), 'w'), separators=(',', ':'))
    print(f'{name}: {len(frames)} frames')
