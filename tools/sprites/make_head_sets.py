#!/usr/bin/env python3
"""Per-character sprite sets with Castro's heads (24 Dec 2026): data/sprites/head_<id>.json.

Castro drew Laia, Pau and Bep standing (assets/reference/characters/castro-sprites-laia-pau-bep.png)
and asked to "use the current ones to replicate the rest keeping the colors that have been agreed".
replicate_heads.py turns his three heads into all eleven (shapes and sunglasses in its ROSTER); here
each head becomes labels and is pasted on every side-view frame of the game's body:
 - the body is Roc's cut frame with its head erased (restyle_heads.restyle with an empty template),
 - the head is pasted with its eye on the frame's eye anchor (restyle_heads.FRAMES),
 - hair and skin become hx0-7 / sx0-7: eight steps along the character's own ramps (SpritePainter
   paints them), dark features and the outline become ink,
 - the front view (the set frame) keeps the character's old template head (no front view drawn yet),
 - Laura's body is then made 4 px taller, as curly_tall (make_sprite_sets.stretch).
Characters' .tres files point their sprite_set at head_<id>. Roc keeps his own set.

Usage: python3 tools/sprites/make_head_sets.py   (from the project root)
"""
import base64, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import restyle_heads as R
import replicate_heads as RH
from restyle_heads import FRAMES
from stretch import stretch

CUT = 'assets/reference/characters/cut1'
OUT = 'data/sprites'
EXTRA = [f'hx{i}' for i in range(8)] + [f'sx{i}' for i in range(8)]
OLD_SET = {'teo': 'long', 'laia': 'long', 'pau': 'short', 'riba': 'buzz', 'laura': 'long', 'bep': 'short',
           'aina': 'medium', 'pol': 'buzz', 'marta': 'long', 'bruce': 'short', 'jess': 'long'}
TALL = {'laura': 4}
CAP_CODES = {'H': 'hx0', 'h': 'hx2', 'd': 'hx5', 'D': 'hx7', 'S': 'sx0', 's': 'sx2', 't': 'sx5', 'm': 'sx7'}

R.SIDE['none'] = [(0, 0, 'H')]       # restyle needs a template: one pixel on the eye, removed afterwards
R.FRONT['none'] = [(0, 0, 'H')]


def head_labels(kind, ch, shades):
    """The head as label names (None = transparent), and its eye (x, y)."""
    a, c = RH.variant(kind)
    H, W = a.shape[:2]
    lum = a[..., :3].mean(-1)
    out = np.full((H, W), None, object)
    for mask, cls in ((c['hair'], 'hx'), (c['skin'], 'sx')):
        if not mask.any():
            continue
        lo, hi = np.percentile(lum[mask], 3), np.percentile(lum[mask], 97)
        t = np.clip((lum - lo) / max(hi - lo, 1), 0, 1)
        k = np.rint((1 - t) * 7).astype(int)
        for y, x in zip(*np.where(mask)):
            out[y, x] = f'{cls}{k[y, x]}'
    for y, x in zip(*np.where(c['feat'])):
        out[y, x] = 'ink' if c['v'][y, x] < 0.25 else 'sx7'
    for y, x in zip(*np.where(c['outline'])):
        out[y, x] = 'ink'
    if 'backskin' in c:
        for y, x in zip(*np.where(c['backskin'])):
            out[y, x] = 'sx5' if x <= 3 else 'sx2'
        for (x, y), k in {(6, 7): 'sx7', (6, 8): 'sx5', (5, 8): 'sx5', (7, 8): 'sx5'}.items():
            if c['backskin'][y, x]:
                out[y, x] = k
    if 'forehead' in c:
        for y, x in zip(*np.where(c['forehead'])):
            out[y, x] = 'sx0' if y == 6 else 'sx2'
    if kind == 'buzz':
        CAP = ["....EEEEEEE......", "..EEdDdhdDdEE....", ".EDdDdhdDdhdSE...", ".EdDdDdDdSSSSsE.."]
        for r, row in enumerate(CAP):
            for x, ch_ in enumerate(row):
                out[2 + r, x] = None if ch_ == '.' else 'ink' if ch_ == 'E' else CAP_CODES[ch_]
    if shades:
        eye_row = {'long': 8, 'ponytail': 8, 'spiky': 7, 'buzz': 7, 'mullet': 8}[kind]
        x0 = {'long': 9, 'ponytail': 9, 'spiky': 8, 'buzz': 8, 'mullet': 8}[kind]
        for x in range(x0, x0 + 6):
            if out[eye_row, x] is not None:
                out[eye_row, x] = 'ink'
        for x in range(x0 + 1, x0 + 5):
            if out[eye_row - 1, x] is not None:
                out[eye_row - 1, x] = 'ink'
    # only the head: drop anything not hair, skin or ink (none expected) and keep the rows down to the chin
    eye = {'long': (8, 8), 'ponytail': (8, 8), 'spiky': (9, 7), 'buzz': (9, 7), 'mullet': (9, 7)}[kind]
    return out, eye


def build(ch, labels, meta):
    kind, shades = RH.ROSTER[ch]
    head, (hx, hy) = head_labels(kind, ch, shades)
    L = {n: i for i, n in enumerate(labels)}
    frames = {}
    for f in FRAMES:
        lab = np.asarray(Image.open(os.path.join(CUT, f'lab_{f}.png')))
        view, (ex, ey), _ = FRAMES[f]
        if view != 'side':
            out, (sx, sy) = R.restyle(lab, labels[:len(meta['labels'])], f, OLD_SET[ch], shades)
        else:
            out, (sx, sy) = R.restyle(lab, labels[:len(meta['labels'])], f, 'none', False)
            out = out.copy()
            out[ey + sy, ex + sx] = 255                       # the placeholder pixel
            P = 12
            big = np.full((out.shape[0] + 2 * P, out.shape[1] + 2 * P), 255, np.uint8)
            big[P:P + out.shape[0], P:P + out.shape[1]] = out
            ox, oy = P + ex + sx - hx, P + ey + 1 + sy - hy
            for y in range(head.shape[0]):
                for x in range(head.shape[1]):
                    if head[y, x] is not None:
                        big[oy + y, ox + x] = L[head[y, x]]
            ys, xs = np.where(big != 255)
            y0, x0 = ys.min(), xs.min()
            out = big[y0:ys.max() + 1, x0:xs.max() + 1]
            sx, sy = sx + P - x0, sy + P - y0
        if ch in TALL:
            out, tx, ty = stretch(out, labels, f, TALL[ch])
            sx, sy = sx + tx, sy + ty
        a = meta['frames'][f]
        frames[f] = {'w': int(out.shape[1]), 'h': int(out.shape[0]), 'ax': int(a['ax'] + sx), 'ay': int(a['ay'] + sy),
                     'data': base64.b64encode(np.ascontiguousarray(out, np.uint8).tobytes()).decode()}
    return frames


def main():
    meta = json.load(open(os.path.join(CUT, 'anchors.json')))
    labels = meta['labels'] + EXTRA
    for ch in RH.ROSTER:
        frames = build(ch, labels, meta)
        json.dump({'labels': labels, 'frames': frames}, open(os.path.join(OUT, f'head_{ch}.json'), 'w'), separators=(',', ':'))
        print(f'head_{ch}: {len(frames)} frames, idle {frames["idle"]["w"]} x {frames["idle"]["h"]}')


if __name__ == '__main__':
    main()
