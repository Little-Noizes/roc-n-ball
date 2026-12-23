#!/usr/bin/env python3
"""Title screen art (Castro, 23 Dec: "Roc and ball"): Roc's headshot from his final grid at a larger size,
and an original pixel volleyball that spins.

 - assets/ui/title/roc.png: Roc cut from Castro's approved roster (24 Dec, "the best Roc version"),
   assets/reference/characters/headshots/headshots-grid-v3-approved.jpg, by tools/portraits/cut_white.py
   (white JPEG background, hair gaps and fringe cleaned), box-filtered to HEIGHT px, 48 colours, outline.
 - assets/ui/title/ball.png: FRAMES frames of BALL px stacked downwards; a white beach volleyball
   (6 faces of 3 panels, seams, light from the top left, 1 px outline), turning half a turn per loop:
   the panels look the same after half a turn, so the loop is seamless (checked).

Usage: python3 tools/ui/make_title.py   (from the project root)
"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'portraits'))
import cut_grid
import cut_white
import roc_brows
V3 = 'assets/reference/characters/headshots/headshots-grid-v3-approved.jpg'

HEIGHT = 150
BALL, FRAMES = 40, 24
INK = (26, 16, 16)
OUT = 'assets/ui/title'


def roc():
    g = np.asarray(Image.open(V3).convert('RGB'))
    img = cut_white.cut(g[0:276, 0:312], eyes=(180, 90, 305, 145))
    img = roc_brows.brows(img)          # Castro, 24 Dec: light brown eyebrows, not black
    out = cut_white.shrink(img, HEIGHT)
    Image.fromarray(out).save(f'{OUT}/roc.png')
    return out.shape


def rot(axis, ang):
    c, s = np.cos(ang), np.sin(ang)
    x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def ball_frame(spin):
    n = BALL
    r = n / 2 - 0.5
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    x = (xx - n / 2) / r
    y = (yy - n / 2) / r
    inside = x * x + y * y <= 1.0
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    p = np.stack([x, -y, z], -1)                         # view space, y up, z to the viewer
    tilt = rot(np.array([1, 0, 0]), 0.5) @ rot(np.array([0, 0, 1]), 0.35)
    m = tilt @ rot(np.array([0, 1, 0]), spin)
    q = p @ m                                            # ball space
    ax = np.argmax(np.abs(q), -1)                        # which of the 6 faces
    # each face has 3 strips; the strips run one way on x faces, another on y, another on z
    u = np.take_along_axis(q, ((ax + 1) % 3)[..., None], -1)[..., 0] / np.max(np.abs(q), -1)
    t = (u + 1) * 1.5
    seam = (np.abs(t - np.round(t)) < 0.17) & (np.round(t) > 0) & (np.round(t) < 3)
    srt = np.sort(np.abs(q), -1)
    edge = (srt[..., 2] - srt[..., 1]) < 0.06            # face borders
    light = np.clip(p @ np.array([-0.45, 0.6, 0.66]), 0, 1)
    tone = np.digitize(light, [0.28, 0.55, 0.8])         # 0 dark .. 3 light
    face_tint = np.array([(255, 252, 240), (250, 244, 226), (255, 248, 232)])[ax % 3]
    shade = np.array([0.62, 0.78, 0.9, 1.0])[tone][..., None]
    col = face_tint * shade
    col = np.where((seam | edge)[..., None], np.array([150, 160, 190]) * (0.7 + 0.3 * shade), col)
    out = np.zeros((n, n, 4))
    out[..., :3] = col
    out[..., 3] = np.where(inside, 255, 0)
    a = out[..., 3] > 0
    rim = a & ~ndimage.binary_erosion(a)
    out[rim] = (*INK, 255)
    hi = inside & (np.hypot(x + 0.38, y + 0.42) < 0.16)  # small shine
    out[hi & ~rim, :3] = (255, 255, 255)
    return out.astype(np.uint8)


def ball():
    frames = [ball_frame(np.pi * f / FRAMES) for f in range(FRAMES)]   # half a turn: the panels repeat
    Image.fromarray(np.concatenate(frames, 0)).save(f'{OUT}/ball.png')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    print('roc', roc())
    ball()
