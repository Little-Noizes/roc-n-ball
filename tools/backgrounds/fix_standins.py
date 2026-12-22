#!/usr/bin/env python3
"""Castro's 22 Dec feedback on the stand-in backgrounds (Phase 4 redraws them; these notes go into the art prompts).

Reads the first stand-ins from assets/reference/backgrounds/standin_v1/ and writes assets/backgrounds/concept/:
 - masnou, menorca, barceloneta, melbourne: scenery moved up SHIFT px so a strip of clear sand lies behind
   the court's far line (it was right against the wall, shoreline, tower and bathing boxes). The top rows
   lost sit under the scoreboard; the bottom rows are refilled with the same sand.
 - masnou: the senyera on the wall redrawn with yellow on both outer edges and four red stripes.
 - menorca: the llaüt moved from the middle (behind the net) to the right-hand side.
Puiggròs is unchanged. Melbourne's senyera bathing box already has yellow edges and four red stripes.

Usage: python3 tools/backgrounds/fix_standins.py
"""
import numpy as np
from PIL import Image

SRC = 'assets/reference/backgrounds/standin_v1'
OUT = 'assets/backgrounds/concept'
SHIFT = 19                      # scenery ground line from about y 131 to about y 112
YELLOW, RED = np.array([252, 221, 9]), np.array([218, 18, 26])


def load(n):
    return np.asarray(Image.open(f'{SRC}/{n}.png').convert('RGB')).astype(np.int32)


def shift_up(a):
    out = a.copy()
    out[:-SHIFT] = a[SHIFT:]
    out[-SHIFT:] = a[-2 * SHIFT:-SHIFT]   # more of the same clean sand
    return out


def senyera(a, x0, y0, w=20, h=18):
    """Waving flag beside the pole: nine stripes, yellow outermost, gentle wave and shading."""
    for c in range(w):
        wave = int(round(1.2 * np.sin(c / w * 2 * np.pi)))
        shade = 1.0 - 0.18 * (0.5 + 0.5 * np.cos(c / w * 2 * np.pi))
        for r in range(h):
            col = YELLOW if (r // 2) % 2 == 0 else RED
            a[y0 + r + wave, x0 + c] = (col * shade).astype(np.int32)
    return a


def move_boat(a, x0=145, x1=223, y0=72, y1=111, dx=100):
    region = a[y0:y1, x0:x1].copy()
    clean = region.copy()
    for r in range(y1 - y0):
        y = y0 + r
        if y < 93:
            # Sky and horizon: near uniform per row; replace odd pixels with the row's median.
            row = region[r]
            med = np.median(row, axis=0)
            odd = np.abs(row - med).sum(1) > 60
            clean[r, odd] = med.astype(np.int32)
        else:
            clean[r] = a[y, x0 + 80:x1 + 80]     # the same sea row further right
    mask = np.abs(region - clean).sum(2) > 70
    a[y0:y1, x0:x1] = clean
    tgt = a[y0:y1, x0 + dx:x1 + dx]
    tgt[mask] = region[mask]
    return a


fixes = {
    'masnou': lambda a: shift_up(senyera(a, 232, 112)),
    'menorca': lambda a: shift_up(move_boat(a)),
    'barceloneta': shift_up,
    'melbourne': shift_up,
}
for name, fix in fixes.items():
    a = fix(load(name))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{OUT}/{name}.png')
    print('fixed', name)
