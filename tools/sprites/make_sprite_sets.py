#!/usr/bin/env python3
"""Build the game's sprite sets from the cut label maps.

Each set is one JSON file in data/sprites/: the label names, then per frame its size, foot anchor
and its label map (one byte per pixel, 255 = transparent) in base64. The game paints the labels
with each character's colours at load time (scripts/view/sprite_painter.gd).

Sets: roc (Castro's sheet as cut), teo (long, straight), rival_buzz (near-bald), rival_ginger (medium),
and the two rivals with sunglasses for Melbourne.

Usage: python3 tools/sprites/make_sprite_sets.py [CUT_DIR] [OUT_DIR]
"""
import base64, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from restyle_heads import restyle, FRAMES

CUT = sys.argv[1] if len(sys.argv) > 1 else 'assets/reference/characters/cut1'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'data/sprites'
SETS = {'roc': (None, False), 'teo': ('long', False), 'rival_buzz': ('buzz', False),
        'rival_ginger': ('medium', False), 'rival_buzz_shades': ('buzz', True),
        'rival_ginger_shades': ('medium', True)}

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
        a = meta['frames'][f]
        frames[f] = {'w': int(lab.shape[1]), 'h': int(lab.shape[0]), 'ax': int(a['ax'] + sx), 'ay': int(a['ay'] + sy),
                     'data': base64.b64encode(np.ascontiguousarray(lab, np.uint8).tobytes()).decode()}
    json.dump({'labels': labels, 'frames': frames}, open(os.path.join(OUT, f'{name}.json'), 'w'), separators=(',', ':'))
    print(f'{name}: {len(frames)} frames')
