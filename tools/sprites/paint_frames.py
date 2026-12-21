#!/usr/bin/env python3
"""Paint the label maps from cut_sheet.py with a character's colours (prototype for Phase 4).

Each character is a set of colour ramps: hair and skin (4 shades, light to dark), kit (3), trim (2).
Every player shares Roc's body and moves; Phase 4 gives each character its own head and hair.

Usage: python3 tools/sprites/paint_frames.py LABEL_DIR OUT_DIR [character ...]
"""
import json, os, sys
import numpy as np
from PIL import Image

CHARACTERS = {
    'roc':     {'hair': [(250, 226, 124), (230, 188, 84), (180, 136, 54), (112, 78, 32)],
                'skin': [(250, 212, 176), (234, 172, 128), (196, 126, 86), (128, 76, 50)],
                'kit': [(70, 92, 180), (28, 42, 124), (12, 20, 72)], 'trim': [(244, 244, 244), (170, 172, 188)]},
    'parella': {'hair': [(120, 84, 52), (86, 58, 34), (60, 40, 24), (36, 24, 14)],
                'skin': [(214, 160, 112), (186, 126, 84), (150, 96, 62), (96, 58, 36)],
                'kit': [(70, 92, 180), (28, 42, 124), (12, 20, 72)], 'trim': [(244, 244, 244), (170, 172, 188)]},
    'rival1':  {'hair': [(70, 52, 40), (46, 32, 26), (30, 20, 16), (16, 10, 8)],
                'skin': [(236, 186, 140), (214, 150, 104), (176, 112, 72), (112, 66, 40)],
                'kit': [(236, 86, 70), (196, 42, 38), (118, 20, 22)], 'trim': [(255, 232, 170), (196, 168, 110)]},
    'rival2':  {'hair': [(60, 40, 30), (40, 26, 20), (26, 16, 12), (14, 8, 6)],
                'skin': [(176, 122, 84), (146, 96, 62), (112, 70, 44), (70, 42, 26)],
                'kit': [(236, 86, 70), (196, 42, 38), (118, 20, 22)], 'trim': [(255, 232, 170), (196, 168, 110)]},
}
INK = (26, 16, 16)

def paint(label_dir, frame, char, labels):
    lab = np.asarray(Image.open(os.path.join(label_dir, f'lab_{frame}.png')))
    c = CHARACTERS[char]
    lut = np.zeros((256, 4), np.uint8)
    for i, l in enumerate(labels):
        cl = l.rstrip('0123')
        lut[i, :3] = INK if cl == 'ink' else c[cl][int(l[-1])]
        lut[i, 3] = 255
    return Image.fromarray(lut[lab], 'RGBA')

if __name__ == '__main__':
    label_dir, out_dir = sys.argv[1], sys.argv[2]
    chars = sys.argv[3:] or list(CHARACTERS)
    meta = json.load(open(os.path.join(label_dir, 'anchors.json')))
    os.makedirs(out_dir, exist_ok=True)
    for ch in chars:
        for frame in meta['frames']:
            paint(label_dir, frame, ch, meta['labels']).save(os.path.join(out_dir, f'{ch}_{frame}.png'))
    print(f'{len(chars)} characters x {len(meta["frames"])} frames painted into {out_dir}')
