"""Replace Roc's mane with other hairstyles on the cut label maps (made by cut_sheet.py).

Prototype for Phase 4: every player shares Roc's body and moves; this gives each one their own head.
How it works, per frame:
 1. The mane is found (hair pixels down to the shoulders, curls joined, holes filled) and erased,
    except inside "keep" boxes, where only hair is erased so raised arms survive.
    Below the shoulders only hair is erased, never arms.
 2. Nothing of the old mane may stick out above the new head; isolated specks are removed.
 3. A new head is drawn from a small template placed on the eye (side view) or left eye (front view),
    only into empty pixels, so arms in front of the head stay in front.
 4. Neck and shoulders are rebuilt as a trapezoid from the neck down to the torso width.
 5. Arm pieces left detached (they were hidden under the mane) are joined to the body with a 2 px arm.
 6. Hair-labelled pixels left on limbs are shading from the cut: they become skin shades.
 7. Edges near the changes get the darkest shade of their class (outline).
The eye positions and keep boxes per frame were read off the full-resolution sheet; see FRAMES.
Head templates are drawn relative to the eye pixel (side view, facing right) or the left eye (front view).
Chars: H hair0 (light)  h hair1  d hair2  D hair3 (dark)  S skin0  s skin1  t skin2  E ink (eye)  m skin3 (mouth)  . nothing
"""
import json, numpy as np
from PIL import Image
from scipy import ndimage

def parse(rows, ox, oy):
    """rows: list of strings; (ox, oy) = column/row of the anchor (eye) inside the strings."""
    out = []
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != '.':
                out.append((x - ox, y - oy, c))
    return out

CODES = {'H': 'hair0', 'h': 'hair1', 'd': 'hair2', 'D': 'hair3', 'S': 'skin0', 's': 'skin1', 't': 'skin2', 'm': 'skin3', 'E': 'ink'}

# ---- side view, facing right; anchor = eye ('E'); neck rows included ----
SIDE = {
 'short': parse([
  "....hHHHh....",
  "...hHHHHHh...",
  "..dhHHHHHHh..",
  ".ddhhHHHHHhh.",
  ".ddhhhhhhhSS.",
  ".dddhhhSSSSSS",
  ".dddhSSSSESSS",
  "..ddhsSSSSSSS",
  "..ddssSSSSSm.",
  "...dssSSSSs..",
  "....sssSSs...",
  ".....sss.....",
  ".....sss.....",
  ".....sss.....",
 ], 9, 6),
 'buzz': parse([
  "....DDDDD....",
  "...DddddSS...",
  "..DddddSSSS..",
  "..DdddSSSSSS.",
  ".DddSSSSSSSSS",
  ".DdSSSSSSESSS",
  ".DdsSSSSSSSSS",
  "..dsssSSSSSm.",
  "...sssSSSSs..",
  "....sssSSs...",
  ".....sss.....",
  ".....sss.....",
  ".....sss.....",
 ], 9, 5),
 'medium': parse([
  "....hHH.hH.....",
  "..hhHHHHHHHh...",
  ".hHHhHHHHHHHh..",
  "dhHhhHHHHHHHHh.",
  "dhhHhhHHHHHHh..",
  "dhHhhhhhhHHSS..",
  "ddhHhhhhSSSSSS.",
  "dhhHhhhSSSSESSS",
  "ddhhHhhsSSSSSSS",
  "dhhHhhhssSSSSm.",
  ".dhhHhdssSSSs..",
  "dd.hhd.sssSs...",
  ".d..d..sss.....",
  ".......sss.....",
  ".......sss.....",
 ], 11, 7),
 'long': parse([
  "......hHHHHh...",
  "....hHHHHHHHh..",
  "...dhHhHHHHHHh.",
  "..dhHhHhHHHHHh.",
  "..dhHhHhHhhhSS.",
  "..dhHhHhhSSSSSS",
  "..dhHhHhSSSESSS",
  "..dhHhHhsSSSSSS",
  "..dhHhHhssSSSm.",
  "..dhHhHhsSSSs..",
  "..dhHhHhssSs...",
  "..dhHhHsss.....",
  "..dhHhHsss.....",
  "...dhhdsss.....",
 ], 11, 6),
}
# ---- front view; anchor = left eye ----
FRONT = {
 'short': parse([
  "..hHHHHh..",
  ".hHHHHHHh.",
  "dhHHHHHHhd",
  "dhhhhhhhhd",
  "dhSSSSSShd",
  "dSESSSSESd",
  "dsSSSSSSsd",
  ".sSSSSSSs.",
  ".ssSmmSss.",
  "..ssSSss..",
  "...ssss...",
  "...ssss...",
 ], 2, 5),
 'buzz': parse([
  "...DDDD...",
  "..DddddD..",
  ".DdSSSSdD.",
  ".dSSSSSSd.",
  ".sSSSSSSs.",
  "sSESSSSESs",
  "sSSSSSSSSs",
  ".sSSSSSSs.",
  ".ssSmmSss.",
  "..ssSSss..",
  "...ssss...",
  "...ssss...",
 ], 2, 5),
 'medium': parse([
  "...hHHHHh...",
  "..hHHHHHHh..",
  ".hHHHHHHHHh.",
  "dhhHHHHHHhhd",
  "dhhhhhhhhhhd",
  "dhhSSSSSShhd",
  "dhSESSSSEShd",
  "dhsSSSSSSshd",
  "dh.sSSSSs.hd",
  "dd.ssmmss.dd",
  ".d..sSSs..d.",
  "....ssss....",
  "....ssss....",
 ], 3, 6),
 'long': parse([
  "...hHHHHh...",
  "..hHHhHHHh..",
  ".dhHHhHHHhd.",
  ".dhhhhhhhhd.",
  "dhhSSSSSShhd",
  "dhSESSSSEShd",
  "dhsSSSSSSshd",
  "dhsSSSSSSshd",
  "dhssSmmSsshd",
  "dh.ssSSss.hd",
  "dh..ssss..hd",
  "dh..ssss..hd",
  ".d........d.",
 ], 3, 5),
}

# per frame: view, anchor (eye), keep boxes [x0,y0,x1,y1] for arm pixels inside the mane (inclusive)
FRAMES = {
 'idle': ('side', (13, 7), []), 'run0': ('side', (21, 7), []), 'run1': ('side', (23, 7), []),
 'run2': ('side', (22, 7), []), 'run3': ('side', (20, 7), []), 'run4': ('side', (19, 7), []),
 'run5': ('side', (17, 7), []), 'run6': ('side', (18, 7), []), 'run7': ('side', (19, 7), []),
 'bump': ('side', (15, 6), []), 'set': ('front', (8, 12), [(0, 0, 5, 20), (14, 0, 18, 20), (4, 0, 15, 5)]), 'jump_hit': ('side', (13, 7), [(0, 7, 8, 12)]),
 'spike': ('side', (11, 8), [(15, 0, 30, 12)]), 'windup': ('side', (16, 8), [(0, 3, 9, 11)]), 'ready': ('side', (13, 8), []),
 'celebrate': ('side', (15, 8), [(0, 0, 5, 11), (0, 8, 10, 11)]),
 'dive': ('side', (28, 6), [(18, 10, 41, 20)]),
}

def restyle(lab, labels, frame, style, sunglasses=False):
    view, (ex, ey), keeps = FRAMES[frame]
    L = {n: i for i, n in enumerate(labels)}
    name = np.array(labels + [''] * (256 - len(labels)), object)[lab]
    cls = np.array([n.rstrip('0123') for n in name.ravel()], object).reshape(lab.shape)
    h, w = lab.shape
    hair = cls == 'hair'
    body = np.isin(cls, ['kit', 'trim'])
    ky, kx = np.where(body)
    kit_top = ky.min()
    yy = np.arange(h)[:, None] + np.zeros((1, w), int)
    chin = ey + 4 if view == 'side' else ey + 4
    # the mane hull: hair down to the shoulders, curls joined, holes filled
    upper = hair & (yy <= max(kit_top, chin + 3))
    hull = ndimage.binary_fill_holes(ndimage.binary_closing(upper, iterations=2, border_value=0) | upper)
    hull = ndimage.binary_dilation(hull, iterations=1)
    keep = np.zeros_like(hull)
    for x0, y0, x1, y1 in keeps:
        keep[y0:y1 + 1, x0:x1 + 1] = True
    erase = hull & ~body & (lab != 255) & (yy <= max(kit_top + 1, chin + 3)) & (~keep | hair) & ((yy <= kit_top + 1) | hair)
    out = lab.copy()
    out[erase] = 255
    # nothing of the old mane may stick out above the new head
    tpl0 = (SIDE if view == 'side' else FRONT)[style]
    top = ey + min(dy for _, dy, _ in tpl0)
    for y in range(0, max(0, top)):
        for x in range(max(0, ex - 10), min(w, ex + 6)):
            if lab[y, x] != 255 and cls[y, x] in ('hair', 'skin', 'ink') and not keep[y, x]:
                out[y, x] = 255; erase[y, x] = True
    alive = out != 255
    comp, k = ndimage.label(alive, structure=np.ones((3, 3)))
    if k > 1:
        sizes = ndimage.sum(alive, comp, range(1, k + 1))
        for ci, sz in enumerate(sizes, 1):
            if sz <= 3:
                out[comp == ci] = 255; erase |= comp == ci
    # stray hair pixels on limbs are shading: make them skin
    conv = {'hair0': 'skin1', 'hair1': 'skin2', 'hair2': 'skin2', 'hair3': 'skin3'}
    for hn, sn in conv.items():
        out[(out == L[hn])] = L[sn]
    P = 6
    out = np.pad(out, P, constant_values=255)
    erase_p = np.pad(erase, P)
    tpl = (SIDE if view == 'side' else FRONT)[style]
    drawn = np.zeros(out.shape, bool)
    for dx, dy, c in tpl:
        x, y = ex + dx + P, ey + dy + P
        if out[y, x] == 255:
            out[y, x] = L[CODES[c]]
            drawn[y, x] = True
    if sunglasses:
        span = range(ex - 3, ex + 2) if view == 'side' else range(ex - 1, ex + 5)
        for x in span:
            out[ey + P, x + P] = L['ink']; drawn[ey + P, x + P] = True
    # shoulders: trapezoid from the neck down to the torso width at the kit top, into empty pixels only
    row = np.where(body[kit_top:kit_top + 2].any(0))[0]
    t0, t1 = row.min() - 1, row.max() + 1
    n0, n1 = (ex - 3, ex - 1) if view == 'side' else (ex, ex + 3)
    for y in range(chin + 1, kit_top + 1):
        f = (y - chin) / max(1, kit_top - chin)
        a = int(round(n0 + (t0 - n0) * f)); b = int(round(n1 + (t1 - n1) * f))
        for x in range(a, b + 1):
            if 0 <= x < w and out[y + P, x + P] == 255 and erase_p[y + P, x + P]:
                out[y + P, x + P] = L['skin1']; drawn[y + P, x + P] = True
    # limbs cut off where the mane hid them: join each detached piece to the body with a 2 px arm
    alive = out != 255
    comp, k = ndimage.label(alive, structure=np.ones((3, 3)))
    if k > 1:
        sizes = ndimage.sum(alive, comp, range(1, k + 1))
        main = int(np.argmax(sizes)) + 1
        mp = np.argwhere(comp == main)
        for ci in range(1, k + 1):
            if ci == main:
                continue
            cp = np.argwhere(comp == ci)
            d2 = ((cp[:, None, :] - mp[None, :, :]) ** 2).sum(-1)
            i, j = np.unravel_index(np.argmin(d2), d2.shape)
            (y0, x0), (y1, x1) = cp[i], mp[j]
            n = int(max(abs(y1 - y0), abs(x1 - x0)))
            for s_ in range(n + 1):
                yy_ = int(round(y0 + (y1 - y0) * s_ / max(n, 1))); xx_ = int(round(x0 + (x1 - x0) * s_ / max(n, 1)))
                for oy, ox in ((0, 0), (1, 0), (0, 1)):
                    if 0 <= yy_ + oy < out.shape[0] and 0 <= xx_ + ox < out.shape[1] and out[yy_ + oy, xx_ + ox] == 255:
                        out[yy_ + oy, xx_ + ox] = L['skin1']; drawn[yy_ + oy, xx_ + ox] = True
    alpha = out != 255
    edge = alpha & ~ndimage.binary_erosion(alpha, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]], border_value=0)
    near = ndimage.binary_dilation(erase_p | drawn, iterations=1)
    dark = {'hair': 'hair3', 'skin': 'skin3', 'kit': 'kit2', 'trim': 'trim1', 'ink': 'ink'}
    for y, x in zip(*np.where(edge & near)):
        c = labels[out[y, x]].rstrip('0123')
        out[y, x] = L[dark[c]]
    ys, xs = np.where(out != 255)
    y0, x0 = min(ys.min(), P), min(xs.min(), P)
    y1, x1 = max(ys.max() + 1, P + h), max(xs.max() + 1, P + w)
    return out[y0:y1, x0:x1], (P - x0, P - y0)


def mane_to_hair(lab, labels, frame):
    """Roc keeps his own curls, but the cut sorted many of their highlights as skin, which made the hair
    read pale. Inside the mane (as found by restyle), skin pixels away from the face and outside the
    keep boxes become hair of the same shade (Castro, 22 Dec: Roc's hair more yellow)."""
    view, (ex, ey), keeps = FRAMES[frame]
    L = {n: i for i, n in enumerate(labels)}
    name = np.array(labels + [''] * (256 - len(labels)), object)[lab]
    cls = np.array([n.rstrip('0123') for n in name.ravel()], object).reshape(lab.shape)
    h, w = lab.shape
    hair = cls == 'hair'
    body = np.isin(cls, ['kit', 'trim'])
    kit_top = np.where(body)[0].min()
    yy = np.arange(h)[:, None] + np.zeros((1, w), int)
    xx = np.zeros((h, 1), int) + np.arange(w)[None, :]
    chin = ey + 4
    upper = hair & (yy <= max(kit_top, chin + 3))
    hull = ndimage.binary_fill_holes(ndimage.binary_closing(upper, iterations=2, border_value=0) | upper)
    face = (xx >= ex - 2) & (xx <= ex + 5) & (yy >= ey - 2) & (yy <= ey + 5) if view == 'side' else \
           (xx >= ex - 1) & (xx <= ex + 6) & (yy >= ey - 2) & (yy <= ey + 5)
    keep = np.zeros_like(hull)
    for x0, y0, x1, y1 in keeps:
        keep[y0:y1 + 1, x0:x1 + 1] = True
    out = lab.copy()
    turn = hull & (cls == 'skin') & ~face & ~keep
    for s in '0123':
        out[turn & (lab == L['skin' + s])] = L['hair' + s]
    return out
