"""Cut headshots from Castro's approved roster (v3, white JPEG background, 24 Dec 2026).

Not used by the game yet (Castro's hold: notes only until he asks for the next build). Made for the
title mock-up of 24 Dec; on the next build `make_title.py` and the portrait cut use it.

cut(cell, eyes): background = near-white (min channel >= 235) joined to the cell's top, left or right
edge (not the bottom: the shoulders are cut flat and the tank's white stripes reach it; the cell is first
ended at that flat row). Pale pockets (min >= 200, grey) inside the figure are background too (gaps
between curls) unless they border navy (the stripes) or sit in the eye box (eye whites). Then the JPEG's
pale fringe next to the background is taken off (3 px). Checked on Roc only; light-haired players
(Laura, Jess, Riba) need checking, as their hair is pale too.

Usage: python3 tools/portraits/cut_white.py   (writes Roc's title picture to /tmp/title_roc.png)
"""
import numpy as np
from PIL import Image
from scipy import ndimage

def cut(cell, eyes=None, pockets=True):
    """eyes: (x0, y0, x1, y1) in the cell: pale islands there are eye whites and stay. pockets=False skips
    the pale-pocket rule (grey and platinum hair is pale too: Riba, Laura, Jess)."""
    # the shoulders are cut flat: end the cell at that row, so the tank's white stripes touch the bottom
    # edge instead of joining the white strip under the figure
    solid = (cell.min(-1) < 235).mean(1) > 0.3
    cell = cell[:np.where(solid)[0].max() + 1]
    c = cell.astype(int)
    mn = c.min(-1); mx = c.max(-1); sat = (mx - mn) / np.maximum(mx, 1)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; d = np.maximum(mx - mn, 1)
    hue = np.where(mx == b, (4 + (r - g) / d) * 60, np.where(mx == g, (2 + (b - r) / d) * 60, ((g - b) / d % 6) * 60))
    white = mn >= 235
    lab, n = ndimage.label(white)
    seeds = set(np.unique(np.concatenate([lab[0], lab[:, 0], lab[:, -1]]))) - {0}   # not the bottom edge (stripes)
    bg = np.isin(lab, list(seeds))
    # pockets of background caught between curls: pale islands bordered by blond hair (eye whites and the
    # tank's stripes are bordered by dark lines, navy and skin, so they stay)
    pocket = (mn >= 200) & (sat < 0.15) & ~bg
    skin = (hue >= 8) & (hue <= 28) & (sat > 0.2) & (sat < 0.6) & (mx > 150)
    far = ndimage.distance_transform_edt(~skin) > 12      # eye whites sit inside the face
    plab, pn = ndimage.label(pocket if pockets else np.zeros_like(pocket))
    for i in range(1, pn + 1):
        m = plab == i
        ring = ndimage.binary_dilation(m, iterations=2) & ~m
        blond = (hue[ring] >= 30) & (hue[ring] <= 60) & (sat[ring] > 0.2)
        navy = (hue[ring] >= 200) & (hue[ring] <= 250) & (sat[ring] > 0.25)
        ys_, xs_ = np.where(m)
        in_eyes = eyes is not None and eyes[0] <= xs_.mean() <= eyes[2] and eyes[1] <= ys_.mean() <= eyes[3]
        if navy.mean() < 0.1 and not in_eyes:
            bg |= m
    # JPEG fringe: pale, greyish pixels touching the background
    pale = (mn >= 185) & (sat < 0.18)
    for _ in range(3):
        bg |= ndimage.binary_dilation(bg) & pale
    fg = ~bg
    ys, xs = np.where(fg)
    crop = np.dstack([cell, np.where(fg, 255, 0)]).astype(np.uint8)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return Image.fromarray(crop, 'RGBA')

def shrink(img, H, colours=48, ink=(26, 16, 16)):
    w = round(img.width * H / img.height)
    small = np.asarray(img.resize((w, H), Image.BOX)).copy()
    alpha = small[..., 3] >= 128
    q = np.asarray(Image.fromarray(small[..., :3]).quantize(colours, method=Image.Quantize.MEDIANCUT).convert('RGB'))
    out = np.zeros((H, w + 2, 4), np.uint8); out[:, 1:-1, :3] = q; out[:, 1:-1, 3] = np.where(alpha, 255, 0)
    a = out[..., 3] > 0; ring = ndimage.binary_dilation(a) & ~a; ring[-1] = False
    out[ring] = (*ink, 255); out[out[..., 3] == 0] = 0
    return out

if __name__ == '__main__':
    g = np.asarray(Image.open('assets/reference/characters/headshots/headshots-grid-v3-approved.jpg').convert('RGB'))
    img = cut(g[0:276, 0:312], eyes=(180, 90, 305, 145))
    Image.fromarray(shrink(img, 150)).save('/tmp/title_roc.png')
