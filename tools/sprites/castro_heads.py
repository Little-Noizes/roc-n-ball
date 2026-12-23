#!/usr/bin/env python3
"""Heads from Castro's standing sprites (24 Dec 2026) onto the game's animated bodies (prototype).

Castro's art is one standing pose per player, drawn at about twice the game's size (pixels about 6.4 px
in his image, figure about 94 of his pixels tall). The game needs 17 poses, so only the head is used:
 1. cut each figure from the plain background (largest blob, holes filled, floor shadow cut off),
 2. shrink it to 48 px tall taking, per output pixel, the most common colour in its block (keeps edges
    crisp, unlike averaging), and redraw a 1 px outline,
 3. keep the rows down to the chin and paste them on each side-view frame, the eye on the frame's eye
    anchor (restyle_heads.FRAMES); the old head is erased first with an empty template.
Front view (the set frame) keeps the template head for now.

HEADS: figure columns in the source image and the near eye (x, y) in the 48 px result.
Usage (prototype): python3 tools/sprites/castro_heads.py SOURCE.png OUTDIR
"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage

INK = (26, 16, 16)
# 24 Dec image (assets/reference/characters/castro-sprites-laia-pau-bep.png): Laia, Pau, Bep
HEADS = {'laia': ((24, 238), (8, 8), 14), 'pau': ((331, 553), (9, 7), 14), 'bep': ((638, 851), (9, 7), 14)}


def shrink_figure(a, x0, x1, H=48, floor=612, bg=(206, 185, 138)):
    fg = np.abs(a - np.array(bg)).sum(-1) > 45
    fg[floor:] = False
    m = fg[:, x0:x1]
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(n + 1))
    m = ndimage.binary_fill_holes(lab == np.argmax(sz[1:]) + 1)
    ys, xs = np.where(m)
    y0, y1, xa, xb = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb, mm = a[y0:y1, x0 + xa:x0 + xb], m[y0:y1, xa:xb]
    s = rgb.shape[0] / H
    W = int(round(rgb.shape[1] / s))
    out = np.zeros((H, W + 2, 4), np.uint8)
    for y in range(H):
        for x in range(W):
            blk = rgb[int(y * s):int((y + 1) * s), int(x * s):int((x + 1) * s)].reshape(-1, 3)
            mk = mm[int(y * s):int((y + 1) * s), int(x * s):int((x + 1) * s)].reshape(-1)
            if mk.mean() < 0.5:
                continue
            blk = blk[mk]
            _, inv, cnt = np.unique(blk // 16, axis=0, return_inverse=True, return_counts=True)
            out[y, x + 1, :3] = blk[inv.ravel() == np.argmax(cnt)].mean(0)
            out[y, x + 1, 3] = 255
    al = out[..., 3] > 0
    ring = ndimage.binary_dilation(al) & ~al
    ring[-1] = False
    out[ring] = (*INK, 255)
    return out


if __name__ == '__main__':
    a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int)
    os.makedirs(sys.argv[2], exist_ok=True)
    for name, ((x0, x1), eye, keep) in HEADS.items():
        fig = shrink_figure(a, x0, x1)
        Image.fromarray(fig).save(f'{sys.argv[2]}/{name}_48.png')
        Image.fromarray(fig[:keep]).save(f'{sys.argv[2]}/{name}_head.png')
        print(name, fig.shape, 'eye', eye)
