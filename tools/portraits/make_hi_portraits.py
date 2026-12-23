"""Select-screen panel portraits at twice the detail (Castro chose option B, 24 Dec 2026).

The big panels used to show the 80 x 64 headshot's crop (54 x 56) doubled, so each portrait pixel was 2 x 2
game pixels. Here the same crop comes straight from the full-size cut of Castro's approved roster at
108 x 112 game pixels, drawn at 1x: twice the detail, still pixel art (64 colours, 1 px outline).
The framing matches the old crop exactly (same scale x2, same ear alignment, same bottom edge).
Roc gets his light brown eyebrows (roc_brows.py). Output: assets/portraits/hi/<id>.png.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__))
import cut_grid as C
import cut_white
import roc_brows
import cut_grid_v3 as V3

CROP = (12, 7, 54, 56)         # PORTRAIT_CROP in scripts/view/menu_screens.gd (80 x 64 portrait pixels)
K = 2                          # detail factor
OUT = 'assets/portraits/hi'


def main():
    os.makedirs(OUT, exist_ok=True)
    C.SCALE = V3.SCALE
    g = np.asarray(Image.open(V3.GRID).convert('RGB'))
    old = {k: V3.load_v2(k) for k in C.IDS}
    for i, k in enumerate(C.IDS):
        (x0, x1), (y0, y1) = V3.COLS[i % 4], V3.ROWS[i // 4]
        img = cut_white.cut(g[y0:y1, x0:x1], eyes=(150, 70, x1 - x0, 170), pockets=k not in V3.PALE_HAIR)
        if k == 'roc':
            img = roc_brows.brows(img)
        # same ear alignment as the 80 x 64 portrait (cut_grid_v3.py)
        ref_skin, ref_body = V3.skin(old[k]), old[k][..., 3] > 0
        best = None
        for ear in range(0, 60):
            px, _ = C.shrink(img, ear)
            score = (V3.skin(px) & ref_skin).sum() * 2 + ((px[..., 3] > 0) & ref_body).sum() * 0.25
            if best is None or score > best[0]:
                best = (score, ear)
        ear = best[1]
        # place the cut at twice the scale on a 160 x 128 canvas, as shrink() does at 1x
        w1, h1 = round(img.width * C.SCALE), round(img.height * C.SCALE)
        w2, h2 = round(img.width * C.SCALE * K), round(img.height * C.SCALE * K)
        big = img.resize((w2, h2), Image.BOX)
        canvas = Image.new('RGBA', (C.W * K, C.H * K), (0, 0, 0, 0))
        dx, dy = (C.EAR_X - ear) * K, C.H * K - h2
        canvas.alpha_composite(big.crop((max(0, -dx), max(0, -dy), w2, h2)), (max(dx, 0), max(dy, 0)))
        cx, cy, cw, ch = (v * K for v in CROP)
        a = np.asarray(canvas.crop((cx, cy, cx + cw, cy + ch))).copy()
        a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
        rgb = Image.fromarray(a[..., :3]).quantize(64, method=Image.Quantize.MEDIANCUT).convert('RGB')
        out = np.dstack([np.asarray(rgb), a[..., 3]])
        out[out[..., 3] == 0] = 0
        alpha = out[..., 3] > 0
        ring = ndimage.binary_dilation(alpha, iterations=1) & ~alpha
        ring[-1] = False
        out[ring] = (*C.INK, 255)
        Image.fromarray(out.astype(np.uint8), 'RGBA').save(f'{OUT}/{k}.png')
        print(k, 'ear', ear, out.shape[1], 'x', out.shape[0])


if __name__ == '__main__':
    main()
