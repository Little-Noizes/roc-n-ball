import sys, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glyphs import G, ACC, ACCENTED
from PIL import Image
TOP=2   # accent rows above the cap
def glyph(ch):
    """Mask rows: 2 accent rows + 7 cap rows + 2 descender rows = 11."""
    base, acc = (ACCENTED[ch] if ch in ACCENTED else (ch, None))
    rows = G[base.upper()] if base.upper() in G else G['?']
    w = len(rows[0]); m = np.zeros((11, w), bool)
    for r, s in enumerate(rows):
        for c, k in enumerate(s): m[TOP + r, c] = k == '#'
    if acc == 'cedil':
        c0 = w // 2 - 1; m[9, c0:c0 + 2] = True; m[10, c0 - 1:c0 + 1] = True
    elif acc:
        a = ACC[acc]; aw = len(a[-1]); c0 = (w - aw) // 2
        for r, s in enumerate(a):
            for c, k in enumerate(s):
                if k == '#': m[r, c0 + c] = True
    return m
def text_mask(s, spacing=1, italic=False, rounded=False):
    gl = [glyph(c) for c in s]
    w = sum(g.shape[1] for g in gl) + spacing * (len(gl) - 1) + (4 if italic else 0)
    m = np.zeros((11, w), bool); x = 0
    for g in gl:
        g = g.copy()
        if rounded:
            g = round_corners(g)
        m[:, x:x + g.shape[1]] |= g; x += g.shape[1] + spacing
    if italic:
        out = np.zeros_like(m)
        for r in range(11):
            sh = max(0, (8 - r) // 3)
            out[r, sh:] = m[r, :w - sh]
        m = out
    return m
def round_corners(g):
    """Round the outer corners of thick strokes only: a pixel goes if it is the outside corner of a
    solid 2x2 block that continues for at least 3 px along the row or the column (keeps diagonals and
    thin features intact)."""
    h, w = g.shape; out = g.copy()
    def f(y, x): return 0 <= y < h and 0 <= x < w and g[y, x]
    for y in range(h):
        for x in range(w):
            if not g[y, x]: continue
            for dy, dx in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                if f(y - dy, x) or f(y, x - dx):
                    continue          # not an outside corner in this direction
                if not (f(y + dy, x) and f(y, x + dx) and f(y + dy, x + dx)):
                    continue          # not the corner of a solid 2x2 block
                if f(y, x + 2 * dx) and f(y + 2 * dy, x):
                    out[y, x] = False
    return out
def dilate(m, n=1):
    out = m.copy()
    for _ in range(n):
        o = out.copy()
        o[1:, :] |= out[:-1, :]; o[:-1, :] |= out[1:, :]; o[:, 1:] |= out[:, :-1]; o[:, :-1] |= out[:, 1:]
        o[1:, 1:] |= out[:-1, :-1]; o[:-1, :-1] |= out[1:, 1:]; o[1:, :-1] |= out[:-1, 1:]; o[:-1, 1:] |= out[1:, :-1]
        out = o
    return out
def render(s, scale=1, face=(255,255,255), bands=None, outline=(16,10,28), shadow=None, shadow_off=1, italic=False, rounded=False, highlight=None):
    m = text_mask(s, italic=italic, rounded=rounded)
    if scale > 1: m = np.kron(m, np.ones((scale, scale), bool))
    pad = 2 + shadow_off * scale
    M = np.pad(m, pad); H, W = M.shape
    img = np.zeros((H, W, 4), np.uint8)
    if shadow is not None:
        sm = np.zeros_like(M); o = shadow_off * scale; sm[o:, o:] = M[:-o, :-o]
        sm = dilate(sm, 1) if outline is not None else sm
        img[sm] = (*shadow, 255)
    if outline is not None:
        img[dilate(M, 1)] = (*outline, 255)
    if bands:
        rows = np.arange(H)[:, None].repeat(W, 1)
        cap_top = pad + TOP * scale; cap_h = 7 * scale
        idx = np.clip(((rows - cap_top) * len(bands)) // cap_h, 0, len(bands) - 1)
        for i, col in enumerate(bands):
            img[M & (idx == i)] = (*col, 255)
    else:
        img[M] = (*face, 255)
    if highlight is not None:
        hm = M & ~np.roll(M, 1, axis=0)   # top edge of each stroke
        img[hm] = (*highlight, 255)
    return Image.fromarray(img, 'RGBA')
