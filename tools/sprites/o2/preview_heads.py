"""Contact sheet of all twelve heads, side and front, in each character's colours (8x)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from PIL import Image
from sprite_py import ramps_of, ramp_at, INK
from o2 import heads

IDS = ['roc', 'teo', 'laia', 'pau', 'riba', 'laura', 'bep', 'aina', 'pol', 'marta', 'bruce', 'jess']


def colour(lab, r):
    if lab == 'ink':
        return (*INK, 255)
    if lab == 'eye':
        return (250, 248, 240, 255)
    cls, i = lab[:2], int(lab[2:])
    return (*ramp_at(r['hair' if cls == 'hx' else 'skin'], i / 7), 255)


def paint(grid, r):
    a = np.zeros((len(grid), len(grid[0]), 4), np.uint8)
    for y, row in enumerate(grid):
        for x, lab in enumerate(row):
            if lab:
                a[y, x] = colour(lab, r)
    return a


if __name__ == '__main__':
    cells = []
    for cid in IDS:
        r = ramps_of(cid)
        s, _, _ = heads.head(cid, 'side'); f, _, _ = heads.head(cid, 'front')
        cells.append((paint(s, r), paint(f, r)))
    cw, ch = 48, 26
    out = np.zeros((ch * 3, cw * 4, 4), np.uint8); out[...] = (232, 212, 168, 255)
    for k, (s, f) in enumerate(cells):
        x0, y0 = (k % 4) * cw + 2, (k // 4) * ch + 1
        for im, dx in ((s, 0), (f, 24)):
            h, w = im.shape[:2]
            m = im[..., 3] > 0
            out[y0:y0 + h, x0 + dx:x0 + dx + w][m] = im[m]
    Image.fromarray(out).resize((out.shape[1] * 6, out.shape[0] * 6), Image.NEAREST).save(sys.argv[1] if len(sys.argv) > 1 else '/tmp/heads.png')
