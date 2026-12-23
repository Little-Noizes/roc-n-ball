#!/usr/bin/env python3
"""Cut Castro's 12-headshot grid into game portraits: data/portraits/<id>.json.

Grid v2 (23 Dec 2026, Castro's final): black background, his changes already drawn (Teo in navy,
Laia's ponytail, eye colours, El Masnou yellow with white stripes). Steps:
 1. Find each headshot in its grid cell; the black background is flood-filled from the cell border
    (near-black pixels joined to the edge), which also takes the outer outline, put back in step 3.
 2. Shrink all by the same factor (64 / 315, box filter), bottom-aligned, on an 80 x 64 canvas with
    the ear at x = 30, so the faces line up (the select screen crops a fixed window).
 3. Quantise to 40 colours, alpha cut at 50%, and redraw a 1 px dark outline around the silhouette.
 4. Mark the tank top: kit pixels (3 shades) and stripe pixels (2 shades), by each source kit's colour,
    so the game can repaint it later (VS screens, a stand-in Teo).
 5. Castro's last change: Laia's and Pau's kits repainted Puiggròs orange (they came out navy).
Output JSON: {"w","h","rgba": base64 RGBA bytes, "labels": base64 one byte per pixel, 255 = keep the
colour, 0-2 = kit light to dark, 3-4 = stripe light to dark}.

Usage: python3 tools/portraits/cut_grid.py [GRID.png]   (from the project root)
"""
import base64, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

GRID = sys.argv[1] if len(sys.argv) > 1 else 'assets/reference/characters/headshots/headshots-grid-v2.png'
IDS = ["roc", "teo", "laia", "pau", "riba", "laura", "bep", "aina", "pol", "marta", "bruce", "jess"]
W, H = 80, 64
SCALE = H / 315.0
BG_MAX = 10           # background: pixels this dark (0-255) joined to the cell edge
INK = (26, 16, 16)
EAR_X = 30
# Ear position (game px from the left edge of each shrunk headshot), read off a ruler sheet of grid v2.
EAR = {'roc': 29, 'teo': 20, 'laia': 23, 'pau': 22, 'riba': 23, 'laura': 22, 'bep': 20, 'aina': 24,
       'pol': 21, 'marta': 25, 'bruce': 23, 'jess': 24}
# Source kit per portrait: which pixels are the tank top (hue range in degrees, min saturation, min value)
# and which are its stripes ('light' = white or cream, 'red' = the red bands on the El Masnou kit).
KITS = {
    'navy': dict(hue=(200, 265), s=0.35, v=0.18, stripes='light'),
    'orange': dict(hue=(10, 36), s=0.74, v=0.70, stripes='light'),
    'yellow': dict(hue=(36, 62), s=0.55, v=0.55, stripes='light'),
    'pink': dict(hue=(300, 345), s=0.5, v=0.45, stripes='purple'),
    'green': dict(hue=(90, 170), s=0.35, v=0.18, stripes='light'),
    'red': dict(hue=(340, 380), s=0.55, v=0.25, stripes='light'),
}
SOURCE_KIT = {'roc': 'navy', 'teo': 'navy', 'laia': 'navy', 'pau': 'navy', 'riba': 'yellow', 'laura': 'yellow',
              'bep': 'green', 'aina': 'green', 'pol': 'red', 'marta': 'red', 'bruce': 'pink', 'jess': 'pink'}
# Kits to paint at cut time (Castro, 23 Dec: Laia and Pau in Puiggròs orange): kit ramp light to dark, stripes.
REPAINT = {'laia': 'data/stages/1_puiggros.tres', 'pau': 'data/stages/1_puiggros.tres'}
KIT_TOP = 44            # rows above this are never kit


def hsv(rgb):
    r, g, b = [rgb[..., i] / 255.0 for i in range(3)]
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b); d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def find_boxes(rgb):
    """Each headshot: its cell (4 x 3), background removed by flood fill from the cell edge.
    Returns {id: (RGBA crop of the headshot, (x0, y0) of the crop in the grid)}."""
    cols = [(0, 395), (395, 775), (775, 1150), (1150, rgb.shape[1])]
    rows = [(0, 327), (327, 659), (659, rgb.shape[0])]
    out = {}
    for r in range(3):
        for c in range(4):
            (x0, x1), (y0, y1) = cols[c], rows[r]
            cell = rgb[y0:y1, x0:x1]
            lab, _ = ndimage.label(cell.max(-1) <= BG_MAX)
            edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
            fg = ~np.isin(lab, list(edge))
            ys, xs = np.where(fg)
            crop = np.dstack([cell, np.where(fg, 255, 0)]).astype(np.uint8)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            out[IDS[r * 4 + c]] = (Image.fromarray(crop, 'RGBA'), (x0 + xs.min(), y0 + ys.min()))
    return out


def shrink(img, ear):
    w, h = round(img.width * SCALE), round(img.height * SCALE)
    small = img.resize((w, h), Image.BOX)
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dx, dy = EAR_X - ear, H - h
    src = small.crop((max(0, -dx), max(0, -dy), w, h))
    canvas.alpha_composite(src.crop((0, 0, min(src.width, W - max(dx, 0)), src.height)), (max(dx, 0), max(dy, 0)))
    a = np.asarray(canvas).copy()
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    raw = a.copy()
    raw[raw[..., 3] == 0] = 0
    rgb = Image.fromarray(a[..., :3]).quantize(40, method=Image.Quantize.MEDIANCUT).convert('RGB')
    out = np.dstack([np.asarray(rgb), a[..., 3]])
    out[out[..., 3] == 0] = 0
    # the flood fill took the outer outline: draw it back around the silhouette (not along the bottom edge)
    alpha = out[..., 3] > 0
    ring = ndimage.binary_dilation(alpha, iterations=1) & ~alpha
    ring[-1] = False
    for arr in (out, raw):
        arr[ring] = (*INK, 255)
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
    cream pixels touching it (purple on the Melbourne kit)."""
    k = KITS[kit]
    h, s, v = hsv(px[..., :3].astype(float))
    rows = np.arange(H)[:, None].repeat(W, 1)
    body = (px[..., 3] > 0) & (rows >= KIT_TOP)
    def hue_in(lo, hi):
        hh = np.where(h < 30, h + 360, h) if hi > 360 else h
        return (hh >= lo) & (hh <= hi)
    kitm = body & hue_in(*k['hue']) & (s >= k['s']) & (v >= k['v'])
    cols = np.arange(W)[None, :].repeat(H, 0)
    face = (px[..., 3] > 0) & (rows >= 22) & (rows <= 40) & (cols >= EAR_X + 4) & (cols <= EAR_X + 26) & (v > 0.4)
    kitm &= ~_near(px, _palette(px, face), 26)          # neck and chest shadows are skin, not kit
    near = ndimage.binary_dilation(kitm, iterations=2)
    if k['stripes'] == 'purple':
        light = hue_in(250, 300) & (s > 0.3) & (v > 0.2)
    else:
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


def _tres_ramp(path, key):
    import re
    t = open(path).read()
    vals = [float(x) for x in re.findall(r'[\d.]+', re.search(rf'^{key} = PackedColorArray\((.*)\)$', t, re.M).group(1))]
    return [tuple(int(round(vals[i] * 255)) for i in range(j, j + 3)) for j in range(0, len(vals), 4)]


def main():
    rgb = np.asarray(Image.open(GRID).convert('RGB')).astype(np.uint8)
    heads = find_boxes(rgb)
    os.makedirs('data/portraits', exist_ok=True)
    for k in IDS:
        px, raw = shrink(heads[k][0], EAR[k])
        lab = kit_labels(raw, SOURCE_KIT[k])
        if k in REPAINT:
            kit = _tres_ramp(REPAINT[k], 'opponent_kit')
            trim = _tres_ramp(REPAINT[k], 'opponent_trim')
            for i in range(3):
                px[lab == i, :3] = kit[i]
            for i in range(2):
                px[lab == 3 + i, :3] = trim[i]
        json.dump({'w': W, 'h': H, 'rgba': base64.b64encode(np.ascontiguousarray(px, np.uint8).tobytes()).decode(),
                   'labels': base64.b64encode(lab.tobytes()).decode()},
                  open(f'data/portraits/{k}.json', 'w'), separators=(',', ':'))
        print(k, 'kit px', int((lab < 3).sum()), 'stripe px', int(((lab == 3) | (lab == 4)).sum()))


if __name__ == '__main__':
    main()
