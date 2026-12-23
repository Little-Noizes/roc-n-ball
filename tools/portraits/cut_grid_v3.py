#!/usr/bin/env python3
"""Cut Castro's approved roster (v3, 24 Dec 2026: white JPEG background, kits already right, Laia and Pau
in orange) into the game portraits data/portraits/<id>.json, same format as cut_grid.py (80 x 64, kit
marked as labels 0-2, stripes 3-4, 255 elsewhere).

 1. Each cell of the 4 x 3 grid is cut with cut_white.cut (white background from the cell edges, flat
    shoulder row kept, pale pockets between curls removed except for pale-haired players).
 2. Shrunk by 64/272 (the v3 heads are a little smaller than v2's), bottom-aligned on 80 x 64.
 3. Aligned to the previous portraits automatically: the horizontal offset that best overlaps the
    face and skin of the v2 portrait already in data/portraits (whose ear sits at x 30), so the select
    screen's crops still frame every face the same way. Run it once over the v2 files.
 4. Kit and stripes marked by each kit's colour (cut_grid.kit_labels). No repaint.

Usage: python3 tools/portraits/cut_grid_v3.py   (from the project root)
"""
import base64, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import cut_grid as C
import cut_white
import roc_brows

GRID = 'assets/reference/characters/headshots/headshots-grid-v3-approved.jpg'
COLS = [(0, 312), (312, 624), (624, 936), (936, 1248)]
ROWS = [(0, 277), (277, 554), (554, 832)]
SCALE = 64 / 272.0
PALE_HAIR = {'riba', 'laura', 'jess'}
SOURCE_KIT = {'roc': 'navy', 'teo': 'navy', 'laia': 'orange', 'pau': 'orange', 'riba': 'yellow', 'laura': 'yellow',
              'bep': 'green', 'aina': 'green', 'pol': 'red', 'marta': 'red', 'bruce': 'pink', 'jess': 'pink'}


def skin(px):
    h, s, v = C.hsv(px[..., :3].astype(float))
    return (px[..., 3] > 0) & (h >= 5) & (h <= 40) & (s > 0.2) & (s < 0.7) & (v > 0.45)


def load_v2(k):
    d = json.load(open(f'data/portraits/{k}.json'))
    return np.frombuffer(base64.b64decode(d['rgba']), np.uint8).reshape(d['h'], d['w'], 4)


def main():
    C.SCALE = SCALE
    g = np.asarray(Image.open(GRID).convert('RGB'))
    old = {k: load_v2(k) for k in C.IDS}
    for i, k in enumerate(C.IDS):
        (x0, x1), (y0, y1) = COLS[i % 4], ROWS[i // 4]
        img = cut_white.cut(g[y0:y1, x0:x1], eyes=(150, 70, x1 - x0, 170), pockets=k not in PALE_HAIR)
        if k == 'roc':
            img = roc_brows.brows(img)      # Castro, 24 Dec: light brown eyebrows, not black
        ref_skin, ref_body = skin(old[k]), old[k][..., 3] > 0
        best = None
        for ear in range(0, 60):
            px, raw = C.shrink(img, ear)
            score = (skin(px) & ref_skin).sum() * 2 + ((px[..., 3] > 0) & ref_body).sum() * 0.25
            if best is None or score > best[0]:
                best = (score, ear, px, raw)
        _, ear, px, raw = best
        lab = C.kit_labels(raw, SOURCE_KIT[k])
        json.dump({'w': C.W, 'h': C.H, 'rgba': base64.b64encode(np.ascontiguousarray(px, np.uint8).tobytes()).decode(),
                   'labels': base64.b64encode(lab.tobytes()).decode()},
                  open(f'data/portraits/{k}.json', 'w'), separators=(',', ':'))
        print(k, 'ear', ear, 'kit px', int((lab < 3).sum()), 'stripe px', int(((lab == 3) | (lab == 4)).sum()))


if __name__ == '__main__':
    main()
