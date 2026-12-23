#!/usr/bin/env python3
"""Roc's eyebrows light brown instead of black (Castro, 24 Dec 2026). Not used by the game yet (hold).

Works on Roc's full-size cut from the approved roster (cut_white.cut on cell (0:276, 0:312) of
headshots-grid-v3-approved.jpg, eyes box (150, 70, 312, 170)). Brow pixels: dark (max channel < 0.42)
in the box x 158-246, y 88-110 of the cut, components of 25+ px, then split from the eyelids and the
face outline: near brow y <= 103 (or x >= 198 and y <= 106, its tail), far brow x 215-240, y 92-105.
Recoloured by brightness between (112, 72, 40) and (196, 146, 92). On the build, call it in
make_title.py and in cut_grid_v3.py for Roc before shrinking.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

DARK, LIGHT = np.array([112, 72, 40]), np.array([196, 146, 92])


def brows(img):
    a = np.asarray(img).astype(float).copy()
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    v = a[..., :3].max(-1) / 255
    box = (xx >= 158) & (xx <= 246) & (yy >= 88) & (yy <= 110)
    dark = (v < 0.42) & (a[..., 3] > 0) & box
    lab, n = ndimage.label(dark)
    sz = ndimage.sum(dark, lab, range(n + 1))
    keep = np.isin(lab, [i for i in range(1, n + 1) if sz[i] >= 25])
    brow = keep & (((xx < 215) & ((yy <= 103) | ((xx >= 198) & (yy <= 106)))) |
                   ((xx >= 215) & (yy >= 92) & (yy <= 105) & (xx <= 240)))
    t = np.clip(v / 0.42, 0, 1)[..., None]
    a[brow, :3] = (DARK * (1 - t) + LIGHT * t)[brow]
    return Image.fromarray(a.astype(np.uint8))
