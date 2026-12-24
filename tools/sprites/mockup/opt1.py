"""Option 1 mock-up: polish Teo's current frames (new head, front head on the set pose, thicker limbs, clean outline)."""
import sys; import os; sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from scipy import ndimage
from sprite_py import load_set, lut, ramps_of
import heads

CLEAR = 255
N4 = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]


def labels_index(s):
    return {l: i for i, l in enumerate(s['labels'])}


def head_grid(rows, L):
    g = heads.grid(rows)
    a = np.full((len(g), len(g[0])), CLEAR, np.uint8)
    for y, row in enumerate(g):
        for x, ch in enumerate(row):
            if ch != '.':
                a[y, x] = L[heads.MAP[ch]]
    return a


def polish(s, name, front=False):
    L = labels_index(s)
    d = s['frames'][name]['data'].copy()
    lab = np.array(s['labels'] + ['?'] * (256 - len(s['labels'])))[d]
    lab[d == CLEAR] = ''
    is_head = np.char.startswith(lab, 'hx') | np.char.startswith(lab, 'sx')
    # the old head: its pixels plus the ink touching them (not touching the body)
    body = (d != CLEAR) & ~is_head & (lab != 'ink')
    ink = lab == 'ink'
    near_head = ndimage.binary_dilation(is_head, N4)
    near_body = ndimage.binary_dilation(body, N4)
    old_head = is_head | (ink & near_head & ~near_body)
    if not is_head.any():
        # the set frame still has the old front template head (hair* and skin* labels): clear the box
        # from the top of the hair down to the shoulders, between the hair's sides
        hair = np.char.startswith(lab, 'hair')
        hy, hx = np.nonzero(hair)
        kit_top = np.nonzero(np.char.startswith(lab, 'kit').any(axis=1))[0].min()
        box = np.zeros_like(hair)
        box[hy.min():kit_top - 1, hx.min():hx.max()] = True
        old_head = box & (hair | np.char.startswith(lab, 'skin') | ink)
        ys, xs = hy, hx
        bottom = kit_top
    else:
        ys, xs = np.nonzero(is_head)
        bottom = ys.max()
    top, right, cx = ys.min(), xs.max(), int(round(xs.mean()))
    d[old_head] = CLEAR
    # 1. thicker limbs and torso: outline pixels become fill, then a new outline outside
    lab = np.array(s['labels'] + ['?'] * (256 - len(s['labels'])))[d]; lab[d == CLEAR] = ''
    filled = d != CLEAR
    edge = filled & ndimage.binary_dilation(~filled, N4)
    fill_of = {'skin3': 'skin1', 'ink': None, 'kit2': 'kit1'}
    for y, x in zip(*np.nonzero(edge)):
        l = lab[y, x]
        if l in ('skin3', 'ink', 'kit2'):
            # take the most common fill colour among inner neighbours
            nb = [lab[yy, xx] for yy, xx in ((y-1, x), (y+1, x), (y, x-1), (y, x+1))
                  if 0 <= yy < d.shape[0] and 0 <= xx < d.shape[1] and lab[yy, xx] not in ('', 'skin3', 'ink', 'kit2')]
            if nb:
                d[y, x] = L[max(set(nb), key=nb.count)]
    pad = 2
    d = np.pad(d, pad, constant_values=CLEAR)
    lab = np.array(s['labels'] + ['?'] * (256 - len(s['labels'])))[d]; lab[d == CLEAR] = ''
    filled = d != CLEAR
    ring = ndimage.binary_dilation(filled, N4) & ~filled
    for y, x in zip(*np.nonzero(ring)):
        nb = [lab[yy, xx] for yy, xx in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)) if lab[yy, xx]]
        skin = sum(n.startswith('skin') for n in nb)
        d[y, x] = L['skin3'] if skin * 2 >= len(nb) else L['ink']
    # one shade darker on the back edge of skin (a hint of roundness)
    # 2. the new head, front view on the set pose
    hg = head_grid(heads.FRONT if front else heads.SIDE, L)
    hh, hw = hg.shape
    # chin and neck where the old head's neck was; face front where the old face was
    if front:
        y0, x0 = bottom + pad - hh + 1, cx + pad - hw // 2
    else:
        y0, x0 = bottom + pad - hh + 1, right + pad - hw + 1
    big = np.full((max(d.shape[0], y0 + hh) + 2, max(d.shape[1], x0 + hw) + 2), CLEAR, np.uint8)
    oy, ox = max(0, -y0), max(0, -x0)
    big = np.pad(big, ((oy, 0), (ox, 0)), constant_values=CLEAR)
    big[oy:oy + d.shape[0], ox:ox + d.shape[1]] = d
    m = hg != CLEAR
    big[oy + y0:oy + y0 + hh, ox + x0:ox + x0 + hw][m] = hg[m]
    return big


def paint_grid(s, g, ramps):
    L = lut(s['labels'], ramps)
    img = L[g]; img[g == CLEAR] = 0
    return img
