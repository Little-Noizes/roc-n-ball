#!/usr/bin/env python3
"""Builds the animated backgrounds from the stand-ins in assets/backgrounds/concept/.

For each stage it writes assets/backgrounds/animated/<stage>/: PNG layers and vertical sprite
sheets, plus scene.json, the list of layers in drawing order. scripts/view/animated_background.gd plays it.

A layer: src, x, y, w, h (one frame), n (frames, stacked downwards), fps, seq (optional frame order),
path (optional [[t, x, y], ...] offsets, linear between points), period (seconds, path repeats).
Every loop is seamless and nothing is random at run time, so the picture never disturbs the match's seed.

Usage: python3 tools/backgrounds/build_animated.py
"""
import json, os, re
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC, OUT = 'assets/backgrounds/concept', 'assets/backgrounds/animated'
W, H = 352, 240
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
YY, XX = np.mgrid[0:H, 0:W]
A = lambda *c: np.array(c, float)
rng = np.random.default_rng(1987)


def load(n):
    return np.asarray(Image.open(f'{SRC}/{n}.png').convert('RGB')).astype(float)


def rgba(rgb, mask):
    return np.dstack([rgb, np.where(mask, 255, 0)])


class Scene:
    def __init__(s, name):
        s.name, s.dir, s.layers = name, f'{OUT}/{name}', []
        os.makedirs(s.dir, exist_ok=True)
        for f in os.listdir(s.dir):
            if f.endswith('.png'):
                os.remove(f'{s.dir}/{f}')

    def add(s, tag, frames, x=0, y=0, fps=0, seq=None, path=None, period=0):
        frames = [np.asarray(f) for f in (frames if isinstance(frames, list) else [frames])]
        h, w = frames[0].shape[:2]
        f = f'{tag}.png'
        if not os.path.exists(f'{s.dir}/{f}'):
            Image.fromarray(np.clip(np.concatenate(frames), 0, 255).astype(np.uint8)).save(f'{s.dir}/{f}')
        d = dict(src=f, x=int(x), y=int(y), w=w, h=h, n=len(frames), fps=fps)
        if seq: d['seq'] = [int(q) for q in seq]
        if path: d['path'], d['period'] = [[round(float(v), 2) for v in p] for p in path], round(float(period), 2)
        s.layers.append(d)

    def patch(s, tag, frames, mask, fps, seq=None):
        """Full-screen frames cropped to the mask's box; transparent outside the mask."""
        ys, xs = np.where(mask)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        s.add(tag, [rgba(f, mask)[y0:y1, x0:x1] for f in frames], x0, y0, fps, seq)

    def save(s):
        json.dump(dict(stage=s.name, layers=s.layers), open(f'{s.dir}/scene.json', 'w'), indent=1)
        print(s.name, len(s.layers), 'layers')


def box(x0, y0, x1, y1):
    return (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)


def noise(h, w, sy, sx, wrapless=True):
    n = ndi.gaussian_filter(rng.standard_normal((h, w)), (sy, sx))
    return n / n.std()


# ------------------------------------------------------------------ sky and clouds

def split_sky(a, bottom, cloud_r=38):
    """Sky-connected mask, cloud mask and a clean dithered sky without clouds."""
    bright = (a[..., 2] > 208) & (YY < bottom) & (a[..., 2] >= a[..., 0] - 34)
    lab, _ = ndi.label(bright)
    ids = np.unique(lab[0:3]); sky = np.isin(lab, ids[ids > 0])
    blue = sky & (a[..., 2] - a[..., 0] > 120)
    rows, ys = [], []
    for y in range(bottom):
        if blue[y].sum() > 25:
            px = a[y][blue[y]]; rows.append(np.median(px[px[:, 0] <= np.percentile(px[:, 0], 60)], 0)); ys.append(y)
    fit = np.stack([np.interp(np.arange(H), ys, ndi.gaussian_filter1d(np.array(rows)[:, c], 3)) for c in range(3)], 1)
    lum = np.interp(np.arange(H), [0, bottom], [0, 7])              # 8 bands, dithered joins
    lvl = np.floor(lum[:, None] + BAYER[YY % 4, XX % 4] * .3).clip(0, 7).astype(int)
    pal = fit[np.linspace(0, bottom - 1, 8).astype(int)]
    clean = pal[lvl]
    cloud = sky & (a[..., 0] > fit[:, 0][:, None] + cloud_r) & (a[..., 0] > 95)
    solid = ndi.binary_fill_holes(cloud) & (YY < 62)                  # cream highlights inside a cloud
    cloud = cloud | solid; sky = sky | solid
    return sky, cloud, clean


def cloud_layers(s, a, cloud, speeds=(0.5, 0.9), min_px=12):
    """Each cloud becomes a sprite that drifts right and wraps. A cloud cut by the screen edge gets the
    missing side from its own mirrored outline, joined where the column heights match."""
    lab, n = ndi.label(ndi.binary_dilation(cloud, np.ones((3, 5))) )
    pal = kmeans(a[cloud], 5)
    for i in range(1, n + 1):
        m = (lab == i) & cloud
        if m.sum() < min_px: continue
        ys, xs = np.where(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        im = rgba(nearest(a, pal), m)[y0:y1, x0:x1]
        def ext(im):                                                 # complete the left side
            al = im[..., 3] > 0; h, w = al.shape
            def cost(k):                                             # outline and shading both have to meet
                d = (al[:, k] != al[:, 0]).sum() * 3 + np.abs(im[:, k, 0] - im[:, 0, 0]).sum() / 90
                return d + (30 if w - k < 14 else 0)
            c = min(range(6, w), key=cost)
            return im[:, c + 1:][:, ::-1], w - c - 1
        if x0 <= 2:
            im = im[:, 2:]; x0 += 2                                  # square up the cut side
            e, k = ext(im); im = np.concatenate([e, im], 1); x0 -= k
        if x1 >= W - 2:
            im = im[:, :-2]
            e, k = ext(im[:, ::-1]); im = np.concatenate([im, e[:, ::-1]], 1)
        w = im.shape[1]; v = speeds[1] if y1 < 34 else speeds[0]
        span = W + w; t1 = (W - x0) / v; T = span / v
        s.add(f'cloud{i}', im, 0, y0, path=[[0, x0, 0], [t1, W, 0], [t1 + .001, -w, 0], [T, x0, 0]], period=T)


def kmeans(px, k, it=12):
    px = px[rng.choice(len(px), min(len(px), 4000), replace=False)]
    c = px[np.argsort(px.sum(1))][np.linspace(0, len(px) - 1, k).astype(int)]
    for _ in range(it):
        g = ((px[:, None] - c[None]) ** 2).sum(2).argmin(1)
        c = np.array([px[g == j].mean(0) if (g == j).any() else c[j] for j in range(k)])
    return c


def nearest(a, pal):
    return pal[((a[..., None, :] - pal) ** 2).sum(-1).argmin(-1)]


# ------------------------------------------------------------------ leaves

def rustle(a, mask, n=12, amount=1.0, wl=46.0):
    """A breeze crosses the leaves: blocks of leaf pixels step 1 px sideways and catch the light."""
    grain = noise(H, W, 1.1, 1.6); out = []
    for f in range(n):
        v = np.sin(2 * np.pi * (XX / wl + YY / 70 - f / n)) + .55 * grain
        dx = np.where(v > 1.0, 1, np.where(v < -1.15, -1, 0)) if amount else 0
        sx = np.clip(XX + dx, 0, W - 1); ok = mask[YY, sx]
        g = np.where(ok[..., None], a[YY, sx], a)
        lift = np.where(v > 1.25, 1.22, np.where(v < -1.3, .86, 1.0))[..., None]
        out.append(np.clip(g * lift, 0, 255))
    return out


def leaves(a, boxes, min_px=30):
    """Green foliage inside the boxes: greener than it is red or blue, or its dark blue-green shade."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (g > r * 1.02) & (g > b * 1.08) & (g < 215) | (g > r) & (g + 12 > b) & (g < 80)
    inb = np.zeros((H, W), bool)
    for q in boxes: inb |= box(*q)
    m = ndi.binary_opening(m & inb, np.ones((2, 2)))
    lab, k = ndi.label(m); sz = ndi.sum(m, lab, range(k + 1))
    return m & (sz[lab] >= min_px)


GUST = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]


# ------------------------------------------------------------------ water

def water(y0, y1, base, spark, n=48, cycles=3, crests=6.0, chop=1.0, near=.45, hi=.97):
    """Colour-cycled sea: each row steps through four shades of its own colour as crests roll to the
    shore. Returns full-screen frames (only rows y0..y1 are meaningful)."""
    out = []; u = np.clip((YY - y0) / max(1, y1 - y0), 0, 1)
    row = noise(H, W, .01, 7) ; soft = noise(H, W, 1.5, 22); far = noise(H, W, .01, 3.5)
    chopn = np.where(u < .35, far * .5 + row * .6, row)
    ph = crests * u ** .6
    for f in range(n):
        v = np.sin(2 * np.pi * (ph - cycles * f / n) + 1.5 * soft) * .62 + .55 * chop * chopn
        v2 = np.sin(2 * np.pi * (ph * .5 - f / n) + 2 * soft[::-1]) * .25
        v = v + v2
        c = base.copy()
        c = np.where((v < -.75)[..., None], base * A(.82, .86, .92), c)
        c = np.where((v > .55)[..., None], base + (spark - base) * .22, c)
        c = np.where((v > 1.0)[..., None], base + (spark - base) * .45, c)
        c = np.where((v > 1.75 - near * u)[..., None], spark * hi, c)
        out.append(c)
    return out


def row_base(a, mask, y0, y1, k=8):
    """The sea's own colour per row, reduced to k steps with dithered joins."""
    ys = [y for y in range(y0, y1) if mask[y].sum() > 12]
    med = np.array([np.median(a[y][mask[y]], 0) for y in ys])
    med = np.stack([np.interp(np.arange(H), ys, ndi.gaussian_filter1d(med[:, c], 1.6)) for c in range(3)], 1)
    pos = np.clip((YY - y0) / (y1 - y0) * (k - 1), 0, k - 1.001)
    l = np.floor(pos + BAYER[YY % 4, XX % 4] * .3).clip(0, k - 1).astype(int)
    return med[np.linspace(y0, y1 - 1, k).astype(int)][l]


def glitter(frames, cx, y0, y1, w0, w1, cols, dens=.5, hold=3, m=None):
    """Sun path on the water: short dashes that blink through the given colours."""
    n = len(frames); steps = n // hold
    keep = []
    for y in range(y0, y1):
        u = (y - y0) / (y1 - y0); w = w0 + (w1 - w0) * u
        for _ in range(int(max(3, w * dens))):
            x = int(cx + rng.normal() * w * .5); L = int(rng.integers(2, 4 + int(4 * u)))
            keep.append((y, x, L, rng.integers(steps), rng.integers(2, 5), abs(x - cx) / w))
    for f in range(n):
        for y, x, L, p, life, d in keep:
            k = (f // hold - p) % steps
            for rep in (0, steps // 2):                               # each dash lights twice a loop
                q = (k - rep) % steps
                if q < life:
                    c = cols[min(len(cols) - 1, int(d * len(cols) * 1.1) + (0 if 0 < q < life - 1 else 1))]
                    xs = slice(max(0, x - L // 2), max(0, x - L // 2 + L))
                    frames[f][y, xs] = c
    return frames


# ------------------------------------------------------------------ small sprites

def art(txt, pal):
    rows = [r for r in txt.strip('\n').split('\n')]; w = max(map(len, rows))
    im = np.zeros((len(rows), w, 4))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal: im[y, x] = (*pal[ch], 255)
    return im


INK = dict(k=(38, 40, 62))
GULL = [art(t, INK) for t in ("k.....k\n.k...k.\n..kkk..\n.......", ".......\nkk...kk\n..kkk..\n.......",
                              ".......\n..kkk..\n.k...k.\nk.....k", ".......\nkk...kk\n..kkk..\n.......")]
SWALLOW = [art(t, INK) for t in ("k...k\n.k.k.\n..k..", ".....\nkkkkk\n..k..", "..k..\n.k.k.\nk...k")]


def birds(s, tag, frames, pts, period, count, lag, fps, wob=2.5, spread=6, seq=None):
    """A few birds one behind another on a smooth closed or off-screen path through pts."""
    from scipy.interpolate import CubicSpline
    pts = np.array(pts, float); tt = np.linspace(0, 1, len(pts))
    cs = CubicSpline(tt, pts, bc_type='natural')
    for i in range(count):
        ts = np.linspace(0, 1, 81); p = cs(ts)
        p[:, 1] += wob * np.sin(ts * 2 * np.pi * 5 + i * 2.1) + (i % 3 - 1) * spread
        t = ts * (period - count * lag) + i * lag
        path = [[0, *p[0]]] + [[a, b, c] for a, (b, c) in zip(t, p)][0 if i else 1:] + [[period, *p[-1]]]
        s.add(tag, frames, 0, 0, fps + i * .3, seq, path, period)


# ================================================================== stages

def puiggros():
    a = load('puiggros'); s = Scene('puiggros')
    sky, cloud, clean = split_sky(a, 80)
    s.add('sky', clean[:84])
    cloud_layers(s, a, cloud & (YY < 58))
    s_birds = ([-12, 40], [60, 34], [118, 40], [150, 52], [176, 42], [150, 32], [122, 44], [160, 56], [230, 40], [364, 30])
    birds(s, 'swallow', SWALLOW, s_birds, 26, 4, .9, 9, 3, 4, [0, 1, 2, 1, 0, 1, 1, 1])
    s.add('land', rgba(a, ~sky))
    # Wind over the golden stubble: light bands crossing the fields.
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    gold = (r > 165) & (g > 130) & (b < 125) & box(12, 86, 340, 121) & (g > r * .72)
    gold = ndi.binary_opening(gold, np.ones((1, 3)))
    gr = noise(H, W, .6, 2.5); fr = []
    for f in range(16):
        v = np.sin(2 * np.pi * (XX / 88 + YY / 26 - f / 16)) + .35 * gr
        fr.append(np.clip(a * np.where(v > .95, 1.13, np.where(v < -1.0, .92, 1))[..., None], 0, 255))
    s.patch('fields', fr, gold, 6)
    # The tractor drives along the track behind the wall, the trees and the vines. Green with the wheel rims
    # filled in yellow (Castro, 23 Dec); dark hub marks alternate between the two frames so the wheels turn.
    P = dict(k=(40, 30, 40), r=(70, 150, 52), d=(36, 98, 40), w=(236, 226, 200), g=(110, 110, 120), y=(236, 180, 60),
             b=(120, 190, 230), Y=(248, 212, 56), o=(206, 156, 26))
    body = """
......kkkkkk......k...
......kbbbbk......k...
......kbbbbk......k...
......kbbbbkkkkkkkkkk.
......krrrrrrrrrrrrrk.
..kkkkkrrrrrrrrrrrryk.
.kkkkkkkrrddddddddrrk.
kkgkkgkkkdddddddkkkkk.
kkkggkkkkk.....kkggkk.
kkkggkkkkk.....kgkkgk.
kkgkkgkkk......kkggkk.
.kkkkkkk........kkkk.."""
    def wheels(t, rear, front):
        for (r0, c0), txt in (((5, 0), rear), ((7, 15), front)):
            w = art(txt, P)
            put = w[..., 3] > 0
            t[r0:r0 + w.shape[0], c0:c0 + w.shape[1]][put] = w[put]
        return t
    rear = "..kkkkk..\n.kkYYYkk.\n{}\n.kkooookk\n.kkkkkkk."
    t1 = wheels(art(body, P), rear.format("kkYYkYokk\nkkYYkYokk\nkkYYkookk"), "kkkkk.\nkkYYkk\nkYkYok\nkkookk\n.kkkk.")
    t2 = wheels(art(body, P), rear.format("kkYYYYokk\nkkYkkkokk\nkkYYoookk"), "kkkkk.\nkkYYkk\nkYYkok\nkkookk\n.kkkk.")
    dust = []
    for i in range(4):
        im = np.zeros((12, 34, 4)); im[:, 12:] = (t1, t2)[i % 2]
        for j in range(5):
            age = (j * 2 + i) % 10; x = 11 - age; y = 10 - [0, 3, 1, 5, 2][j] * age // 9; z = 2 if age < 6 else 1
            im[y:y + z, max(0, x):x + z] = (*(226, 200, 150), 255)
        dust.append(im)
    s.add('tractor', dust, 0, 108, 6, path=[[0, -40, 0], [4, -40, 0], [40, 360, 0], [58, 360, 0]], period=58)
    lum = a.mean(2)
    fg = (lum < 118) & (g >= b - 6) & box(0, 84, W, 122)
    near = np.zeros((H, W), bool)                                     # only what stands in front of the track
    for q in ((0, 84, 64, 122), (32, 104, 74, 122), (70, 84, 138, 122), (136, 113, 166, 122), (200, 102, 236, 122), (228, 109, 340, 122), (302, 84, 352, 122)):
        near |= box(*q)
    fg &= near
    fg = ndi.binary_closing(ndi.binary_opening(fg, np.ones((2, 2))), np.ones((3, 3)))
    lab, k = ndi.label(fg); sz = ndi.sum(fg, lab, range(k + 1)); fg &= sz[lab] > 25
    wall = box(0, 121, W, 132)
    s.add('front', rgba(a, fg | wall)[84:132], 0, 84)
    tree = leaves(a, [(0, 28, 64, 116), (72, 82, 137, 118), (200, 102, 236, 122), (302, 56, 352, 116), (32, 105, 74, 122)])
    s.patch('leaves', rustle(a, tree), tree, 5, [0]*6 + GUST + [0]*9 + GUST*2)
    s.save()


def masnou():
    a = load('masnou'); s = Scene('masnou')
    # Take out the train: a hedge along the line, in the scene's own leaf colours.
    train = np.zeros((H, W), bool)
    left = [35, 34, 33, 32, 31, 31, 30, 30, 29, 28, 28, 28, 28]
    right = [202, 203, 204, 204, 205, 206, 206, 207, 207, 207, 207, 207, 207]
    for i in range(13): train[90 + i, left[i]:right[i] + 1] = True
    spr = rgba(a, train)[90:103, 28:208]
    p = a.copy()
    gone = box(27, 89, 209, 103)
    for x in range(27, 209):                                          # walls and trees carry on down
        for y in range(89, 103): p[y, x] = a[88 - (y - 89) % 5, x]
    bm = leaves(a, [(46, 106, 96, 126)]); bush = a[107:124, 50:95]; bk = bm[107:124, 50:95]
    for i, x0 in enumerate(range(14, 206, 17)):                       # overlapping bushes, back row then front row
        for row, (dx, up) in enumerate(((0, [13, 12, 14, 12][i % 4]), (9, [9, 10, 8, 10][i % 4]))):
            sp, k = (bush, bk) if (i + row) % 2 else (bush[:, ::-1], bk[:, ::-1])
            for yy in range(17):
                for xx in range(45):
                    X, Y = x0 + dx + xx, 103 - up + yy
                    if k[yy, xx] and 27 <= X < 209 and Y < 102: p[Y, X] = sp[yy, xx]
    p[102, 27:209] = a[102, 330]
    # Take out the flag: wall and rocks from beside it.
    src = a[108:133, 186:208]; p[108:133, 231:253] = src
    p[141, 231:253] = a[141, 231:253]
    s.add('land', p)
    # Birds over the hills.
    birds(s, 'gull', GULL, ([364, 22], [300, 18], [235, 27], [170, 20], [110, 12], [-14, 24]), 38, 3, 1.4, 5, 2, 5, [0, 1, 2, 3, 0, 1, 2, 3, 1, 1, 1, 1])
    church = box(38, 0, 119, 66) & ~((a[..., 2] > 200) & (a[..., 0] < 120))
    s.add('church', rgba(a, church)[0:66, 38:119], 38, 0)
    # Train: passes to the right, a pause, then back to the left.
    s.add('train', spr, 0, 90, path=[[0, -185, 0], [3, -185, 0], [11, 358, 0], [41, 358, 0], [49, -185, 0], [80, -185, 0]], period=80)
    trees = leaves(p, [(0, 32, 28, 98), (18, 76, 54, 92), (24, 24, 36, 56), (70, 56, 96, 68), (112, 38, 150, 68), (152, 64, 176, 78),
                       (168, 68, 210, 88), (128, 74, 160, 90), (212, 76, 246, 97), (260, 84, 292, 98), (276, 46, 312, 60),
                       (304, 36, 346, 56), (338, 86, 352, 100), (50, 106, 96, 128), (282, 118, 308, 131), (134, 116, 160, 130)])
    fr = rustle(p, trees)
    trees &= ~box(0, 90, W, 103)                                       # never over the train
    s.patch('leaves', fr, trees, 5, [0]*4 + GUST + [0]*8 + GUST*2)
    # Senyera: nine stripes, yellow outside, a wave running to the free end.
    Y, R = A(252, 221, 9), A(218, 18, 26); fl = []
    for f in range(8):
        im = np.zeros((26, 21, 4))
        for c in range(21):
            k = 2 * np.pi * (c / 24 - f / 8); amp = min(1, c / 8)
            dy = int(round(1.45 * amp * np.sin(k))) + 3; sh = 1 if np.cos(k) * amp > -.45 else .84
            for r in range(18): im[r + dy, c] = (*((Y if (r // 2) % 2 == 0 else R) * sh), 255)
        fl.append(im)
    s.add('senyera', fl, 231, 109, 8)
    glints(s, [(97, 78), (106, 78), (194, 67), (250, 85), (257, 85), (250, 97), (306, 97), (326, 86), (344, 86), (28, 69), (51, 69), (161, 62)], 9)
    s.save()


def glints(s, pts, every, col=(255, 252, 224)):
    C = dict(o=col, q=tuple(int(c * .86) for c in col))
    f = [art(t, C) for t in ("...\n...\n...", "...\n.o.\n...", ".q.\nqoq\n.q.", ".o.\nooo\n.o.", ".q.\nqoq\n.q.", "...\n.o.\n...")]
    n = len(pts) * every
    for i, (x, y) in enumerate(pts):
        at = (i * 5 % len(pts)) * every
        s.add('glint', f, x - 1, y - 1, 8, [0] * at + [1, 2, 3, 4, 5] + [0] * (n - at - 5))


def menorca():
    a = load('menorca'); s = Scene('menorca')
    ns = {'__name__': 'x'}
    code = open('tools/backgrounds/fix_standins.py').read().split('\nfixes = {')[0]
    exec(code, ns)                                                    # the scene before the boat was moved
    c0 = np.clip(ns['reseam']('menorca'), 0, 255).astype(float)
    sky, cloud, clean = split_sky(a, 82)
    s.add('sky', clean[:86]); s.add('ground', a[130:240], 0, 130)
    cloud_layers(s, a, cloud & (YY < 32))
    birds(s, 'gull', GULL, ([364, 40], [318, 24], [270, 30], [240, 46], [262, 58], [300, 40], [286, 22], [244, 30], [252, 50], [300, 30], [364, 14]),
          40, 3, 2.6, 5, 2, 5, [0, 1, 2, 3, 0, 1, 2, 3, 1, 1, 1, 1, 1, 1])
    land = a.copy(); cl = box(222, 60, W, 96); land[cl] = c0[cl]       # cliff without the mast
    r, g, b = land[..., 0], land[..., 1], land[..., 2]
    # Land outline: the cliffs down to their dark waterline.
    lm = np.zeros((H, W), bool)
    notsky = ~sky & (YY < 82); lm |= notsky & ~(box(130, 78, 240, 90))
    warmdark = (b < r + 45) & (g < 215) | (r + g + b < 150)
    cand = (warmdark & box(0, 78, 146, 101)) | (warmdark & box(222, 78, W, 94)) | notsky & (box(0, 60, 146, 82) | box(222, 60, W, 82))
    lab, k = ndi.label(cand | lm); keep = np.unique(np.concatenate([lab[60, 0:130], lab[70, 240:]])); lm = np.isin(lab, keep[keep > 0])
    lm = ndi.binary_closing(lm, np.ones((3, 3))) | lm
    lm &= YY < 101
    y0, y1 = 82, 135
    openw = box(146, 82, 188, 124)
    base = row_base(a, openw, y0, 124, 9)
    n = 64; spark = A(236, 252, 246)
    fr = water(y0, 122, base, spark, n, 4, 7, near=.3)
    glitter(fr, 190, 84, 112, 14, 40, [A(255, 255, 255), A(214, 246, 255), A(120, 214, 240)], .42, 2)
    # Shore: a breaker rolls in, turns to foam and washes up the sand, then drains back.
    line = 130.5 - np.clip((XX[0] - 200) / 152, 0, 1) * 2.0
    e1, e2 = noise(4, W, .01, 5)[0], noise(4, W, .01, 1.6)[0]
    e3 = noise(4, W, .01, 26)[0]
    grain = noise(H, W, .5, 1.6)
    shallow, wet, wet2, dry = A(128, 184, 186), A(188, 150, 118), A(222, 172, 122), a[137:140].mean((0, 1))
    foamw, foamg = A(255, 250, 240), A(196, 214, 224)
    sand = a.copy()
    for y in range(124, 137): sand[y] = dry * (1 - .035 * (grain[y] > 1.1))[:, None]
    for f in range(n):
        t0 = f / n * 2; c = fr[f]
        front = np.full(W, -99.); breakers = []
        for w in (0, 1):
            q = ((t0 - w) / 2 - .012 * e3) % 1.0                      # 0..1 over the 8 s loop, per column
            cy = 111 + 15 * np.clip(q / .45, 0, 1) + e3 * 1.1; th = np.where(q < .45, .3 + 3.8 * (q / .45) ** 1.3 + .7 * e1, 0)
            breakers.append((cy, th))
            rise = np.clip((q - .43) / .15, 0, 1); fall = np.clip((q - .60) / .40, 0, 1)
            up = np.where(q > .43, np.sin(rise * np.pi / 2) * (1 - fall ** 1.3), 0)
            front = np.maximum(front, line - 5 + up * 7.5 + e1 * .55 + e2 * .35)
        front = np.maximum(front, line - 4.6 + e1 * .5)
        Y = YY
        reach = line + 2.5 + e1 * .55
        for yy, mix in ((119, .16), (122, .34), (125, .56), (128, .78)):   # clearer towards the sand
            c = np.where((Y > yy)[..., None], base[117, 0] * (1 - mix) + shallow * mix, c)
        c = np.where(((Y > 122) & (grain + .5 * np.sin(2 * np.pi * (f / n * 2 + XX / 60)) > 1.35))[..., None], foamg, c)
        for cy, th in breakers:
            d = Y - cy + e2 * .45
            c = np.where(((d <= 0) & (d > -th))[..., None], foamw, c)
            c = np.where(((d <= -th) & (d > -th - 1) & (th > .9) & (grain > 0))[..., None], foamg, c)
            c = np.where(((d > 0) & (d <= 1) & (th > 1.6))[..., None], base[112, 0] * .82, c)
        beach = Y > front
        sc = np.where((Y <= reach)[..., None], np.where((Y <= front + 1.6)[..., None], wet, wet2), sand)
        c = np.where(beach[..., None], sc, c)
        c = np.where((beach & (Y <= front + 1))[..., None], foamw, c)
        c = np.where((~beach & (Y > front - 1.2) & (grain > -.2))[..., None], foamg, c)
        # Foam against the foot of the cliffs.
        foot = ndi.binary_dilation(lm, np.array([[0, 0, 0], [0, 1, 0], [0, 1, 0]], bool).T[::1].T) & ~lm & (YY > 82)
        lap = np.sin(2 * np.pi * (2 * f / n) + XX / 9) + .6 * grain
        c = np.where((foot & (lap > -.3))[..., None], foamw, c)
        fr[f] = c
    s.patch('sea', fr, box(0, y0, W, y1 + 1), 8)
    s.add('land', rgba(land, lm)[:102])
    # The llaüt, lifted from the open-sea version, bobbing 1 px.
    bx0, bx1, by0, by1 = 145, 223, 72, 111
    reg = c0[by0:by1, bx0:bx1]; ref = reg.copy()
    for i, y in enumerate(range(by0, by1)): ref[i] = np.median(c0[y, 228:300] if y >= 93 else reg[i], 0)
    m = np.abs(reg - ref).sum(2) > 95
    seaish = (reg[..., 2] > 120) & (reg[..., 2] > reg[..., 0] + 60) & (reg[..., 1] > 60) & (np.abs(reg - ref).sum(2) < 210)
    m &= ~seaish
    lab, k = ndi.label(m, np.ones((3, 3))); sz = ndi.sum(m, lab, range(k + 1)); m = lab == (1 + sz[1:].argmax())
    hull = ndi.binary_fill_holes(m[18:]); m[18:] = hull
    np.save('/tmp/boatmask.npy', m)
    s.add('llaut', rgba(reg, m), 0, 0, path=[[0, bx0 + 100, by0], [1.6, bx0 + 100, by0], [1.601, bx0 + 100, by0 + 1], [3.2, bx0 + 100, by0 + 1]], period=3.2)
    # Water moving along the hull.
    rip = []
    for f in range(8):
        im = np.zeros((4, 60, 4))
        for x in range(60):
            for yy in range(4):
                v = np.sin(x / 3.1 + yy * 2 - f / 8 * 2 * np.pi) + np.sin(x / 7.0 + f / 8 * 2 * np.pi + yy)
                if yy >= 1 and v > .9 and abs(x - 30) < 29 - yy * 4: im[yy, x] = (*A(226, 246, 246), 255)
                elif v < -.9 and abs(x - 30) < 25 - yy * 4: im[yy, x] = (*A(8, 84, 150), 255)
        rip.append(im)
    s.add('ripple', rip, 252, 108, 5)
    s.save()


def barceloneta():
    a = load('barceloneta'); s = Scene('barceloneta')
    med = np.array([np.median(a[y, 70:225], 0) for y in range(H)])
    # --- sky plate: without ship, cabin, and the front palm's crown
    p = a.copy()
    def fill(m): p[m] = med[YY[m]]
    fill(box(111, 90, 140, 99))
    fill(box(294, 33, 308, 45)); 
    crown = box(283, 63, 321, 92); d = np.abs(a - med[:, None]).sum(2)
    green = crown & (a[..., 2] < 95) & (a[..., 0] < 175) & ~box(319, 63, 321, 92)
    lamp = (XX - 293) ** 2 + (YY - 86.5) ** 2 < 5.2 ** 2
    trunk = box(299, 80, 305, 92)
    edge = ndi.binary_dilation(green) & crown & (d > 70)
    pal = (green | edge) & ~lamp
    fill(pal & (YY < 91))
    s.add('sky', p[:100])
    ship = box(112, 91, 139, 99) & (np.abs(a - med[:, None]).sum(2) > 60)
    s.add('ship', rgba(a, ship)[91:99, 112:139], 0, 91, path=[[0, 150, 0], [404, 352, 0], [404.01, -28, 0], [760, 150, 0]], period=760)
    # --- sea
    b = a[..., 2]; r = a[..., 0]; g = a[..., 1]
    n = 48; y0, y1 = 99, 125
    openw = box(66, 99, 140, 120)
    base = row_base(a, openw, y0, 121, 6)
    fr = water(y0, 122, base, A(150, 190, 255), n, 3, 6, near=.25)
    glitter(fr, 171, 100, 120, 26, 12, [A(255, 176, 132), A(244, 140, 170), A(170, 112, 226), A(96, 92, 232)], .8, 3)
    glitter(fr, 171, 100, 114, 8, 4, [A(255, 214, 150), A(255, 176, 132)], .5, 3)
    for cx, w, L in ((206, 6, 17), (217, 4, 13), (222, 2, 11), (231, 5, 11), (236, 2, 6), (248, 7, 16), (264, 4, 10), (272, 2, 7)):
        ph = rng.random() * 6
        for f in range(n):
            for y in range(101, 101 + L):
                u = (y - 101) / L; k = 2 * np.pi * f / n
                v = np.sin(3 * k + y * 1.9 + ph) + .6 * np.sin(5 * k - y * 2.7 + ph)
                if v < -.35 + u * .5 - .5 * (u < .2): continue
                hw = max(1, w * (1 - .4 * u) * (.75 + .2 * v)); sx = int(round(.8 * np.sin(2 * k + y * .9)))
                x0 = int(round(cx - hw / 2 + sx)); x1 = int(round(cx + hw / 2 + sx))
                fr[f][y, x0:x1 + 1] = A(255, 214, 72) if v > .7 and u < .55 else A(196, 164, 92) if u < .6 else A(120, 136, 150)
    e1, e2 = noise(4, W, .01, 4)[0], noise(4, W, .01, 1.5)[0]; gr = noise(H, W, .4, 1.4)
    for f in range(n):
        k = 2 * np.pi * f / n; c = fr[f]
        crest = 122.4 + 1.3 * np.sin(2 * k + e1 * .5 + XX[0] / 70) + .5 * e2
        c = np.where((YY >= crest - 1.6)[..., None], A(112, 108, 224), c)
        c = np.where(((YY >= crest - .6) & (YY < crest + 1.0))[..., None], A(255, 246, 240), c)
        c = np.where(((YY >= crest + 1.0))[..., None], np.where((gr > .3)[..., None], A(196, 186, 226), A(120, 104, 190)), c)
        c = np.where((YY >= 125)[..., None], a, c)
        fr[f] = c
    # Sea shows wherever the picture is water: blue, foam, or the glitter; not the things in front.
    water_px = (b > 150) & (b > r + 25) & box(0, 99, W, 125)
    glow = box(150, 99, 200, 119) | box(201, 101, 276, 118)
    m = (water_px | glow | box(66, 99, 222, 125) | box(0, 119, 17, 125) | box(245, 118, 256, 125) | box(268, 118, 290, 125) | box(296, 118, 300, 125) | box(306, 118, 330, 125)) & box(0, 99, W, 125)
    m &= ~box(26, 99, 65, 125) & ~box(17, 119, 75, 125)                        # L'Estel Ferit
    m &= ~(box(76, 121, 90, 125) & ((b < 150) | (r > 190) & (b < 170) | (r < 60)))  # people
    m &= ~(box(210, 120, 220, 125) & (b < 170) | box(308, 120, 324, 125) & (b < 170))
    chair = box(224, 108, 246, 125); neutral = (np.abs(r - b) < 62) & (r > 95) & (r + g + b > 330)
    m &= ~(chair & neutral & ~((YY > 118) & (b > r + 30)))
    m &= ~box(256, 119, 268, 125)
    m |= (box(256, 119, 260, 125) | box(264, 119, 268, 125)) & (b > 150) & (np.abs(XX - 261.5) > 1.5 + (YY - 119) * .5)
    m &= ~box(290, 99, 297, 125) & ~box(300, 99, 305, 125) & ~box(329, 99, 334, 125) & ~box(340, 99, 349, 125)
    dark_spit = (b < 165) & box(268, 99, W, 118) & ~box(268, 101, 276, 104)
    m &= ~(dark_spit | (r > 150) & box(276, 99, W, 112))
    m &= ~(box(128, 99, 292, 101) & (b < 150))
    # --- land over the sky, with the crown taken out
    skyish = (np.abs(p - med[:, None]).sum(2) < 60) & (YY < 99)
    s.patch('sea', fr, m, 8)
    s.add('land', rgba(p, ~skyish & ~m & (YY >= 0)))
    # Cable down to the hotel roof, then the cabin, then the hotel in front of it.
    cab = np.zeros((40, 60, 4)); ys = lambda x: 31 + (302 - x) * .40 + ((302 - x) / 34) ** 2 * 1.5
    for x in range(264, 303):
        cab[int(round(ys(x))) - 25, x - 264] = (52, 48, 96, 255)
    s.add('cable', cab, 264, 25)
    cm = box(296, 32, 307, 44) & (np.abs(a - med[:, None]).sum(2) > 75)
    cm |= box(300, 30, 303, 33) & (a.sum(2) < 330)
    cabin = rgba(a, cm)[30:44, 296:307]
    cy = lambda x: ys(x) if x <= 302 else 31 - (x - 302) * (8 / 24) if x <= 326 else 23 - (x - 326) * (13 / 26)
    xs = list(range(256, 361, 4)); T = 34.0
    go = [[2 + i * T / len(xs), x - 6, cy(x) - 31 + 30] for i, x in enumerate(xs)]
    back = [[2 * T + 10 - (q[0] - 2) , q[1], q[2]] for q in go[::-1]]
    path = [[0, *go[0][1:]]] + go + back; per = path[-1][0] + 4
    shift = 12.0                                                       # start with the cabin in view
    s.add('cabin', cabin, 0, 0, path=rot(path + [[per, *go[0][1:]]], shift, per), period=per)
    hotel = box(236, 47, 274, 100) & ~skyish
    s.add('hotel', rgba(p, hotel)[47:100, 236:274], 236, 47)
    # Hotel windows: each light goes on and off on its own.
    win = (r > 165) & (g > 130) & (b < 175) & (r > b + 25) & (box(238, 56, 270, 93) | box(260, 85, 277, 93))
    lab, k = ndi.label(win); f_n = 32; wf = [a.copy() for _ in range(f_n)]
    wm = ndi.binary_dilation(win, np.ones((1, 3))) & (box(238, 56, 270, 93) | box(260, 85, 277, 93))
    for i in range(1, k + 1):
        w = ndi.binary_dilation(lab == i, np.ones((1, 3))) & wm
        kind = rng.random(); st = rng.integers(f_n); L = rng.integers(6, 18)
        for f in range(f_n):
            on = kind > .6 or (f - st) % f_n >= L
            wf[f][w] = a[w] if on else A(38, 84, 176)
            if on and i % 3 == 0: wf[f][lab == i] = A(255, 226, 96)
    s.patch('windows', wf, wm, 2)
    # Lamps along the breakwater and the two big promenade lamps.
    lamps = [(205, 95), (217, 95), (222, 95), (286, 94), (299, 95), (309, 95), (315, 95), (322, 95), (327, 95), (333, 95), (340, 95)]
    lm = np.zeros((H, W), bool); lf = [p.copy() for _ in range(16)]
    for i, (x, y) in enumerate(lamps):
        q = box(x - 2, y - 2, x + 3, y + 3) & (r > 170) & (b < 170) & (np.abs(a - med[:, None]).sum(2) > 60)
        lm |= q
        for f in range(16):
            v = np.sin(2 * np.pi * (f / 16 + i * .37)) + .5 * np.sin(2 * np.pi * (3 * f / 16 + i * .21))
            lf[f][q] = np.clip(a[q] * (1.18 if v > .7 else .72 if v < -.9 else 1), 0, 255)
    s.patch('lamps', lf, lm, 5)
    # Front palm: the fronds dip and lift 1 px, more towards the tips.
    cx, top = 303, 63; y0c, y1c, x0c, x1c = 60, 95, 281, 323; pf = []
    for sw in (-1, 0, 1):
        im = np.zeros((y1c - y0c, x1c - x0c, 4))
        for y in range(y0c + 1, y1c - 1):
            for x in range(x0c + 1, x1c - 1):
                k = np.clip((abs(x - cx) - 4) / 9, 0, 1); side = 1 if x > cx else -1
                dx = int(round(sw * np.clip((82 - y) / 14, 0, 1))); dy = int(round(sw * side * k))
                if pal[y - dy, x - dx]: im[y - y0c, x - x0c] = (*a[y - dy, x - dx], 255)
        pf.append(im)
    s.add('palm', pf, x0c, y0c, 3, [0, 0, 1, 2, 2, 2, 1, 0, 0, 1, 1, 2, 2, 1])
    s.add('trunk', rgba(a, trunk & (b < 95) & (r < 160))[80:95, 298:306], 298, 80)
    gl = [rgba(a, lamp)[80:94, 286:301] for _ in range(2)]; gl[1][..., :3] = np.clip(gl[1][..., :3] * A(1.06, 1.12, 1.25), 0, 255)
    s.add('lamp1', gl, 286, 80, 2, [0, 0, 1, 0, 0, 0, 1, 1])
    back_p = leaves(a, [(332, 68, 352, 96)], 12) & ~((XX - 344) ** 2 + (YY - 85) ** 2 < 36)
    s.patch('palm2', rustle(a, back_p, wl=30), back_p, 5, [0]*5 + GUST + [0]*6 + GUST)
    s.save()


def rot(path, shift, per):
    """The same looped path started `shift` seconds in."""
    P = np.array(path); at = [np.interp(shift, P[:, 0], P[:, i]) for i in (1, 2)]
    later = [[t - shift, x, y] for t, x, y in path if t > shift]; early = [[t + per - shift, x, y] for t, x, y in path if t <= shift]
    return [[0, *at]] + later + early[1:] + [[per, *at]]


def melbourne():
    a = load('melbourne'); s = Scene('melbourne')
    sky, cloud, clean = split_sky(a, 84)
    s.add('sky', clean[:92])
    cloud_layers(s, a, cloud & (YY < 62), (0.6, 1.1))
    birds(s, 'gull', GULL, ([364, 62], [320, 50], [280, 58], [250, 50], [262, 40], [300, 48], [330, 38], [364, 30]), 34, 3, 1.5, 5, 2, 4,
          [0, 1, 2, 3, 0, 1, 2, 3, 1, 1, 1, 1, 1])
    p = a.copy()
    p[70:85, 222:239] = a[70:85, 240:257]                              # skyline behind the flag
    psky = sky.copy(); psky[70:85, 222:239] = sky[70:85, 240:257]
    p[86:91, 309:315] = a[86:91, 319:325]; p[86:91, 334:342] = a[86:91, 324:332]   # tree line behind the masts
    y0, y1 = 91, 113; n = 48
    # Water: from under the skyline to the sloping shoreline.
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    shore = np.interp(np.arange(W), [213, 219, 226, 234, 250, 262, 276, 300, 352], [101, 102, 104.5, 107.5, 109.5, 110.5, 111.8, 112.6, 113])
    m = box(214, y0, W, 114) & (YY < shore + 1) & ~box(219, 70, 222, 114)
    base = row_base(a, box(240, 91, 300, 112), y0, 111, 7)
    fr = water(y0, 111, base, A(150, 236, 250), n, 3, 6, near=.3)
    glitter(fr, 276, 92, 108, 12, 34, [A(255, 255, 255), A(196, 244, 255), A(96, 196, 240)], .4, 2)
    e1, e2 = noise(4, W, .01, 4)[0], noise(4, W, .01, 1.5)[0]; gr = noise(H, W, .4, 1.4); sandc = a[116:120].mean((0, 1))
    for f in range(n):
        k = 2 * np.pi * f / n; c = fr[f]
        reach = shore - 1.2 + 1.5 * np.sin(2 * k + e1 * .5) + .3 * e2
        c = np.where((YY > reach)[..., None], sandc * A(.86, .82, .8), c)
        c = np.where(((YY > reach - 1.7) & (YY <= reach))[..., None], A(255, 252, 246), c)
        out = shore - 6.5 + 3.5 * ((2 * f / n) % 1) + .4 * e1
        th = .5 + 1.1 * ((2 * f / n) % 1)
        c = np.where(((np.abs(YY - out) < th * .6) & (gr > -.2) & (YY > 100))[..., None], A(232, 250, 252), c)
        fr[f] = c
    s.add('land', rgba(p, ~psky & ~m))
    s.patch('sea', fr, m, 8)
    # Yachts on slow opposite tacks.
    def yacht(x0, y0, x1, y1):
        q = a[y0:y1, x0:x1]; k = (q[..., 2] < q[..., 0] + 45) & ((q.sum(2) > 330) | (q.sum(2) < 210)) | (np.abs(q[..., 0] - q[..., 2]) < 60) & (q[..., 0] > 110)
        k &= ~(box(0, 0, W, 91) & ~box(310, 0, 314, 91) & ~box(336, 0, 339, 91))[y0:y1, x0:x1]   # not the far shore
        lab, c = ndi.label(k, np.ones((3, 3))); sz = ndi.sum(k, lab, range(c + 1)); k = lab == 1 + sz[1:].argmax()
        return rgba(q, ndi.binary_fill_holes(k))
    y_big, y_small = yacht(304, 90, 320, 103), yacht(331, 88, 345, 99)
    def tack(xa, xb, T): return [[0, xa, 0], [T * .25, xa, 0], [T * .2501, xa, 1], [T * .5, xb, 1], [T * .5001, xb, 0], [T, xa, 0]]
    def sail(x, lo, hi, T, y):
        ts = np.arange(0, T + .01, 1.5); xs = x + np.interp((ts / T) % 1, [0, .25, .75, 1], [0, lo, hi, 0])
        path = []
        for i, (t, q) in enumerate(zip(ts, xs)): path += [[t, q, i % 2]] + ([[t + 1.499, q + (xs[i + 1] - q), i % 2]] if i + 1 < len(ts) else [])
        return path, T
    pa, T = sail(312, -44, 8, 111, 0); s.add('yacht_small', y_small, 0, 88, path=pa, period=T)
    pa, T = sail(290, -44, 22, 96, 0); s.add('yacht_big', y_big, 0, 90, path=pa, period=T)
    trees = leaves(a, [(0, 48, 214, 88)])
    s.patch('leaves', rustle(a, trees, wl=60), trees, 5, [0]*5 + GUST + [0]*8 + GUST*2)
    # Aboriginal flag: exact design; only the last columns ripple by 1 px.
    fl = a[72:80, 222:238]; ff = []
    for f in range(4):
        im = np.zeros((10, 16, 4))
        for c in range(16):
            dy = 1 + int(c >= [16, 14, 12, 14][f])
            im[dy:dy + 8, c, :3] = fl[:, c]; im[dy:dy + 8, c, 3] = 255
        ff.append(im)
    s.add('flag', ff, 222, 71, 5)
    # Kangaroo hopping along the beach (Castro, 24 Dec 2026; add_kangaroo.py, no shared random numbers)
    import add_kangaroo
    fr, kx, ky, kfps, kseq, kpath, kperiod = add_kangaroo.layer()
    s.add('kangaroo', fr, kx, ky, kfps, kseq, kpath, kperiod)
    s.save()


if __name__ == '__main__':
    for f in (puiggros, masnou, menorca, barceloneta, melbourne): f()
