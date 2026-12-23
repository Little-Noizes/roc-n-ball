#!/usr/bin/env python3
"""Cut Castro's 12-headshot grid into game portraits: data/portraits/<id>.json.

Steps (23 Dec 2026):
 1. Find each headshot in its grid cell (transparent background), all bottom-aligned and 300 px tall.
 2. Shrink to 64 px tall (box filter) and place on an 80 x 64 canvas with the ear at x = 30, so the
    face sits in the same place in every portrait (the select screen crops a fixed window).
 3. Quantise each portrait to 40 colours, alpha cut at 50%, so it stays crisp pixel art.
 4. Mark the tank top: kit pixels (3 shades) and stripe pixels (2 shades), using each source kit's colour,
    so the game can repaint the kit (navy for Roc's partner, the stage colours for opponents).
 5. Castro's changes: eye colours (Bep green, Laia blue, Pau light brown) and Laia's ponytail.
Output JSON: {"w","h","rgba": base64 RGBA bytes, "labels": base64 one byte per pixel, 255 = keep the
colour, 0-2 = kit light to dark, 3-4 = stripe light to dark}.

Usage: python3 tools/portraits/cut_grid.py GRID.png   (from the project root)
"""
import base64, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

GRID = sys.argv[1] if len(sys.argv) > 1 else 'assets/reference/characters/headshots/headshots-grid-v1.png'
IDS = ["roc", "teo", "laia", "pau", "riba", "laura", "bep", "aina", "pol", "marta", "bruce", "jess"]
W, H = 80, 64
SCALE = H / 300.0
EAR_X = 30
# Ear position in each source crop (px from the crop's left edge), measured on the grid.
EAR = {'roc': 136, 'teo': 103, 'laia': 129, 'pau': 105, 'riba': 112, 'laura': 120, 'bep': 107,
       'aina': 116, 'pol': 105, 'marta': 125, 'bruce': 115, 'jess': 126}
# Source kit per portrait: which pixels are the tank top (hue range in degrees, min saturation, min value)
# and which are its stripes ('light' = white or cream, 'red' = the red bands on the El Masnou kit).
KITS = {
    'navy': dict(hue=(200, 265), s=0.35, v=0.18, stripes='light'),
    'orange': dict(hue=(10, 36), s=0.74, v=0.70, stripes='light'),
    'masnou': dict(hue=(38, 62), s=0.55, v=0.55, stripes='red'),
    'green': dict(hue=(90, 170), s=0.35, v=0.18, stripes='light'),
    'red': dict(hue=(340, 380), s=0.55, v=0.25, stripes='light'),
}
SOURCE_KIT = {'roc': 'navy', 'teo': 'orange', 'laia': 'orange', 'pau': 'orange', 'riba': 'masnou', 'laura': 'masnou',
              'bep': 'green', 'aina': 'green', 'pol': 'red', 'marta': 'red', 'bruce': 'navy', 'jess': 'navy'}
EYES = {'bep': [(96, 176, 92), (44, 112, 52)], 'laia': [(86, 140, 224), (40, 80, 160)],
        'pau': [(204, 156, 100), (150, 104, 58)]}
KIT_TOP = 44            # rows above this are never kit


def hsv(rgb):
    r, g, b = [rgb[..., i] / 255.0 for i in range(3)]
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b); d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def find_boxes(a):
    bands = [(0, 330), (330, 668), (668, a.shape[0])]
    boxes = {}
    for r in range(3):
        for c in range(4):
            x0, x1 = c * 384, (c + 1) * 384
            y0, y1 = bands[r]
            al = a[y0:y1, x0:x1, 3] > 128
            bottom = y0 + np.where(al.any(1))[0].max() + 1
            top = bottom - 300
            xs = np.where((a[top:bottom, x0:x1, 3] > 128).any(0))[0]
            boxes[IDS[r * 4 + c]] = (x0 + xs.min(), top, x0 + xs.max() + 1, bottom)
    return boxes


def shrink(img, ear):
    w = round(img.width * SCALE)
    small = img.resize((w, H), Image.BOX)
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dx = round(EAR_X - ear * SCALE)
    if dx < 0:
        small = small.crop((-dx, 0, w, H)); dx = 0
    canvas.alpha_composite(small.crop((0, 0, min(small.width, W - dx), H)), (dx, 0))
    a = np.asarray(canvas).copy()
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    raw = a.copy()
    raw[raw[..., 3] == 0] = 0
    rgb = Image.fromarray(a[..., :3]).quantize(40, method=Image.Quantize.MEDIANCUT).convert('RGB')
    out = np.dstack([np.asarray(rgb), a[..., 3]])
    out[out[..., 3] == 0] = 0
    return out, raw


def _palette(px, mask):
    cols = px[mask][:, :3].astype(int)
    if len(cols) == 0:
        return np.zeros((0, 3), int)
    uniq, cnt = np.unique(cols, axis=0, return_counts=True)
    return uniq[cnt >= max(2, cnt.max() * 0.03)]


def _near(px, pal, dist):
    if len(pal) == 0:
        return np.zeros(px.shape[:2], bool)
    d = np.sqrt(((px[..., None, :3].astype(int) - pal[None, None]) ** 2).sum(-1))
    return d.min(-1) <= dist


def tank_masks(px, kit, template_stripes=None):
    """On the unquantised portrait: the tank top by its source colour (KITS), and its stripes: white or
    cream pixels touching it; on the El Masnou kit, the yellow where the other kits have their stripes."""
    k = KITS[kit]
    h, s, v = hsv(px[..., :3].astype(float))
    rows = np.arange(H)[:, None].repeat(W, 1)
    body = (px[..., 3] > 0) & (rows >= KIT_TOP)
    def hue_in(lo, hi):
        hh = np.where(h < 30, h + 360, h) if hi > 360 else h
        return (hh >= lo) & (hh <= hi)
    if kit == 'masnou':
        red = hue_in(340, 380) & (s > 0.5) & (v > 0.3) & (v < 0.9)
        yellow = hue_in(36, 62) & (s > 0.5) & (v > 0.55)
        stripes = body & yellow & (template_stripes if template_stripes is not None else np.zeros_like(body))
        tank = body & (red | yellow)
        return tank, stripes
    kitm = body & hue_in(*k['hue']) & (s >= k['s']) & (v >= k['v'])
    cols = np.arange(W)[None, :].repeat(H, 0)
    face = (px[..., 3] > 0) & (rows >= 22) & (rows <= 40) & (cols >= EAR_X + 4) & (cols <= EAR_X + 26) & (v > 0.4)
    kitm &= ~_near(px, _palette(px, face), 26)          # neck and chest shadows are skin, not kit
    near = ndimage.binary_dilation(kitm, iterations=2)
    light = ((s < 0.25) & (v > 0.78)) | (hue_in(36, 62) & (s < 0.45) & (v > 0.8))
    stripes = _big_parts(body & near & ~kitm & light, 4)
    tank = _big_parts(kitm | stripes, 25, touch_bottom=True)
    return tank, stripes & tank


def _big_parts(mask, min_size, touch_bottom=False):
    """Keep the connected parts of a mask with at least min_size pixels (or touching the bottom edge)."""
    lab, n = ndimage.label(mask)
    keep = np.zeros_like(mask)
    for i in range(1, n + 1):
        part = lab == i
        if part.sum() >= min_size or (touch_bottom and part[-1].any() and part.sum() >= 6):
            keep |= part
    return keep


def kit_labels(px, kit, template_stripes=None):
    h, s, v = hsv(px[..., :3].astype(float))
    tank, stripes = tank_masks(px, kit, template_stripes)
    kitm = tank & ~stripes
    lab = np.full((H, W), 255, np.uint8)
    if kitm.any():         # mostly the middle shade, so the repainted kit reads as flat cloth
        c1, c2 = np.percentile(v[kitm], 85), np.percentile(v[kitm], 20)
        lab[kitm] = np.where(v[kitm] >= c1, 0, np.where(v[kitm] > c2, 1, 2))
    if stripes.any():
        c = np.percentile(v[stripes], 25)
        lab[stripes] = np.where(v[stripes] > c, 3, 4)
    # Fill pinholes inside the tank (texture pixels the colour test missed) from their marked neighbours,
    # so the repainted kit has no specks of the old colour.
    hole = ndimage.binary_closing(lab != 255, iterations=1) & (lab == 255) & (px[..., 3] > 0) & (v >= 0.22)
    for y, x in zip(*np.where(hole)):
        nb = [lab[yy, xx] for yy in (y - 1, y, y + 1) for xx in (x - 1, x, x + 1)
              if 0 <= yy < H and 0 <= xx < W and lab[yy, xx] != 255]
        if len(nb) >= 4:
            stripe_votes = sum(1 for n in nb if n >= 3)
            lab[y, x] = 3 if stripe_votes * 2 >= len(nb) else 1
    return lab


# Eye boxes (x0, y0, x1, y1, inclusive) on the 80 x 64 portrait, read off a zoomed grid: near eye, far eye.
EYE_BOXES = {'pau': [(44, 26, 48, 30), (55, 25, 58, 29)], 'bep': [(43, 24, 48, 29), (55, 24, 58, 28)],
             'laia': [(41, 24, 47, 30), (53, 24, 56, 30)]}


def colour_eyes(px, cols, boxes):
    """Colour the irises: the dark pixels inside each eye box, below its top row (the lash line), lighter
    shade on the lower half; the box edges (outline) and the centre pixel (pupil) stay black."""
    h, s, v = hsv(px[..., :3].astype(float))
    n = 0
    for x0, y0, x1, y1 in boxes:
        cy, cx = (y0 + y1 + 1) // 2, (x0 + x1 + 1) // 2
        for y in range(y0 + 1, y1):
            for x in range(x0 + 1, x1):
                if v[y, x] < 0.32 and (y, x) != (cy, cx):
                    px[y, x, :3] = cols[0] if y > cy else cols[1]
                    n += 1
    return n


def ponytail(laia, base, laia_raw, base_raw):
    """Laia (Castro, 23 Dec): hair tied back in a ponytail. Her own portrait, with the loose hair below the
    ears cut away (behind the head and in front of the shoulder); what it covered is filled from Pau's
    portrait (same pose and kit, short hair); then a tail is drawn hanging from the back of her head, with
    a hair tie. Returns the new portrait and its unquantised twin (for the kit marks)."""
    h, s, v = hsv(laia[..., :3].astype(float))
    rows = np.arange(H)[:, None].repeat(W, 1); cols = np.arange(W)[None, :].repeat(H, 0)
    la = laia[..., 3] > 0
    hair_pal = _palette(laia, la & (rows <= 12) & (v > 0.16))
    hair = la & (_near(laia, hair_pal, 28) | ((v < 0.2) & (rows > 20)))
    zone = ((rows > 27) & (cols < EAR_X - 1)) | ((rows > 29) & (cols > EAR_X + 25)) | ((rows > 40) & (cols < EAR_X + 4))
    cut = hair & zone
    # keep outlines that belong to the face, neck or kit (dark pixels next to skin or kit, not to hair)
    out, raw = laia.copy(), laia_raw.copy()
    out[cut], raw[cut] = base[cut], base_raw[cut]
    # Ponytail behind the head: from the crown back (x ~ EAR_X - 8, y 12) curving down to y ~ 42.
    def centre(y):
        t = (y - 12) / 33.0
        return EAR_X - 10 - 4.5 * np.sin(t * 2.4) + 2.0 * t
    tail = np.zeros((H, W), bool)
    for y in range(12, 46):
        t = (y - 12) / 33.0
        half = 4.2 - 2.6 * t
        tail |= (rows == y) & (np.abs(cols - centre(y)) <= half)
    head = (out[..., 3] > 0) & (cols >= EAR_X - 6) & (rows >= 15)
    behind = tail & ~head
    pal = hair_pal[np.argsort(-hair_pal.sum(1))]
    pick = [pal[0], pal[len(pal) // 3], pal[(2 * len(pal)) // 3], pal[-1]] if len(pal) >= 4 else list(pal)
    for y, x in zip(*np.where(behind)):
        rel = x - centre(y)
        k = 0 if rel > 1.4 else 1 if rel > 0 else 2 if rel > -1.4 else 3
        out[y, x] = raw[y, x] = (*pick[min(k, len(pick) - 1)], 255)
    edge = ndimage.binary_dilation(behind, iterations=1) & ~behind & (out[..., 3] == 0)
    out[edge] = raw[edge] = (26, 16, 16, 255)
    tie_y = min(y for y in range(H) if behind[y].any() and behind[y].sum() >= 3 and y >= 18)
    for x in range(W):                       # hair tie just below where the tail leaves the head
        if behind[tie_y, x]:
            out[tie_y, x] = raw[tie_y, x] = (240, 120, 40, 255)
        if behind[tie_y + 1, x]:
            out[tie_y + 1, x] = raw[tie_y + 1, x] = (175, 70, 25, 255)
    return out, raw


def main():
    a = np.asarray(Image.open(GRID).convert('RGBA'))
    im = Image.fromarray(a)
    boxes = find_boxes(a)
    os.makedirs('data/portraits', exist_ok=True)
    both = {k: shrink(im.crop(boxes[k]), EAR[k]) for k in IDS}
    pxs = {k: both[k][0] for k in IDS}
    raws = {k: both[k][1] for k in IDS}
    pxs['laia'], raws['laia'] = ponytail(pxs['laia'], pxs['pau'], raws['laia'], raws['pau'])
    # Where the stripes run on the white- and cream-striped kits: a template for the El Masnou kit.
    template = np.zeros((H, W), int)
    for k in IDS:
        if KITS[SOURCE_KIT[k]]['stripes'] == 'light':
            template += tank_masks(raws[k], SOURCE_KIT[k])[1]
    template = ndimage.binary_dilation(template >= 3, iterations=1)
    for k in IDS:
        px = pxs[k]
        if k in EYES:
            print(k, 'iris pixels coloured:', colour_eyes(px, EYES[k], EYE_BOXES[k]))
        lab = kit_labels(raws[k], SOURCE_KIT[k], template)
        json.dump({'w': W, 'h': H, 'rgba': base64.b64encode(np.ascontiguousarray(px, np.uint8).tobytes()).decode(),
                   'labels': base64.b64encode(lab.tobytes()).decode()},
                  open(f'data/portraits/{k}.json', 'w'), separators=(',', ':'))
        print(k, 'kit px', int((lab < 3).sum()), 'stripe px', int(((lab == 3) | (lab == 4)).sum()))


if __name__ == '__main__':
    main()
