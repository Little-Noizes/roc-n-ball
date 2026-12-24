"""Option 2 mock-up: Teo's body rebuilt as pixel art at game size from a simple skeleton.

Each body part is a tapered capsule (or the torso polygon) rasterised at 1x from an 8x mask, shaded in
three steps from a light at the front-top, outlined (skin parts in the darkest skin, kit in ink), with a
contour line where a limb passes in front of another part. Output is a label map, like the game's sprites,
so the same frames can be painted in any character's colours and any stage kit.
"""
import sys
import os; sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
import heads
from sprite_py import lut, INK

W, H, S = 46, 56, 8
BASE = 53                        # feet on this row
LABELS = ['hair0', 'hair1', 'hair2', 'hair3', 'skin0', 'skin1', 'skin2', 'skin3', 'kit0', 'kit1', 'kit2',
          'trim0', 'trim1', 'ink'] + [f'hx{i}' for i in range(8)] + [f'sx{i}' for i in range(8)]
L = {l: i for i, l in enumerate(LABELS)}
CLEAR = 255
LIGHT = np.array([0.55, -0.83])   # from the front (right) and above

# proportions (pixels)
THIGH, SHIN, TORSO, UARM, FARM = 9.5, 9.5, 11.0, 8.3, 7.3
R = dict(hip=2.7, knee=2.2, ankle=1.6, sh=1.9, elb=1.6, wr=1.3, hand=1.8)


def vec(deg):
    """Unit vector for an angle measured from straight down, positive towards the front (+x)."""
    a = np.radians(deg)
    return np.array([np.sin(a), np.cos(a)])


class Body:
    def __init__(self):
        self.parts = []          # (name, group, kind, depth, mask, axis(a, b))

    def _mask(self, draw_fn):
        img = Image.new('L', (W * S, H * S), 0)
        draw_fn(ImageDraw.Draw(img))
        a = np.asarray(img, float).reshape(H, S, W, S).mean(axis=(1, 3)) / 255
        return a > 0.5

    def capsule(self, name, group, kind, depth, a, b, ra, rb):
        def fn(d):
            pa, pb = np.array(a) * S, np.array(b) * S
            v = pb - pa
            n = np.array([-v[1], v[0]]) / (np.linalg.norm(v) + 1e-9)
            poly = [tuple(pa + n * ra * S), tuple(pb + n * rb * S), tuple(pb - n * rb * S), tuple(pa - n * ra * S)]
            d.polygon(poly, fill=255)
            for p, r in ((pa, ra), (pb, rb)):
                d.ellipse([p[0] - r * S, p[1] - r * S, p[0] + r * S, p[1] + r * S], fill=255)
        self.parts.append((name, group, kind, depth, self._mask(fn), (np.array(a), np.array(b)), max(ra, rb)))

    def poly(self, name, group, kind, depth, pts, axis, r):
        def fn(d):
            d.polygon([(x * S, y * S) for x, y in pts], fill=255)
        self.parts.append((name, group, kind, depth, self._mask(fn), axis, r))

    def render(self, head=None, head_at=None, head_depth=3.5):
        lab = np.full((H, W), CLEAR, np.uint8)
        part = np.zeros((H, W), int)
        group_of = {0: None}
        order = sorted(range(len(self.parts)), key=lambda i: self.parts[i][3])
        pid = 0
        head_done = head is None
        for i in order:
            name, group, kind, depth, m, (a, b), r = self.parts[i]
            if not head_done and depth > head_depth:
                self._head(lab, part, head, head_at, group_of)
                head_done = True
            pid += 1
            group_of[pid] = group
            # shading from the light: which side of the part's axis, and how close to its edge
            ys, xs = np.nonzero(m)
            ax = b - a
            ln = np.linalg.norm(ax) + 1e-9
            nrm = np.array([-ax[1], ax[0]]) / ln
            if nrm @ LIGHT < 0:
                nrm = -nrm
            dist = ndimage.distance_transform_edt(m)
            for y, x in zip(ys, xs):
                p = np.array([x + 0.5, y + 0.5])
                t = np.clip((p - a) @ ax / ln ** 2, 0, 1)
                off = (p - (a + ax * t)) @ nrm
                shade = 0 if off > (0.4 * r if kind == 'kit' else -0.35 * r) else 1
                if shade == 1 and dist[y, x] <= 1.0:
                    shade = 2
                if kind == 'skin':
                    lab[y, x] = L[f'skin{min(shade + (1 if group.startswith("far") else 0), 2)}']
                elif kind == 'kit':
                    lab[y, x] = L[f'kit{min(shade, 2)}']
                elif kind == 'line':
                    lab[y, x] = L['ink']
                else:
                    lab[y, x] = L['trim0' if shade == 0 else 'trim1']
                part[y, x] = pid
            # contour where this part passes in front of another limb (not its own group)
            edge = m & ~ndimage.binary_erosion(m, border_value=0)
            behind = ndimage.binary_dilation((part != pid) & (part > 0) & np.vectorize(
                lambda q: group_of.get(q) != group and group_of.get(q) not in (None,))(part), [[0, 1, 0], [1, 1, 1], [0, 1, 0]])
            sel = edge & behind & (part == pid)
            lab[sel] = L['skin3' if kind == 'skin' else 'ink']
        if not head_done:
            self._head(lab, part, head, head_at, group_of)
        # outline round the whole figure
        filled = lab != CLEAR
        ring = ndimage.binary_dilation(filled, [[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & ~filled
        for y, x in zip(*np.nonzero(ring)):
            nb = [LABELS[lab[yy, xx]] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                  if 0 <= yy < H and 0 <= xx < W and lab[yy, xx] != CLEAR]
            lab[y, x] = L['skin3'] if sum(n.startswith('skin') for n in nb) * 2 > len(nb) else L['ink']
        return lab

    def _head(self, lab, part, rows, at, group_of):
        g = heads.grid(rows)
        hh, hw = len(g), len(g[0])
        # neck anchor in the head grid: middle of the 'e' cells on the last row
        last = g[-1]
        cols = [i for i, ch in enumerate(last) if ch == 'e']
        ax_, ay_ = (cols[0] + cols[-1]) / 2, hh - 1
        x0, y0 = int(round(at[0] - ax_)), int(round(at[1] - ay_))
        for y in range(hh):
            for x in range(hw):
                ch = g[y][x]
                if ch == '.' or not (0 <= y0 + y < H and 0 <= x0 + x < W):
                    continue
                lab[y0 + y, x0 + x] = L[heads.MAP[ch]]
                part[y0 + y, x0 + x] = 999
        group_of[999] = 'head'


def side_pose(hip, lean, legs, arms, ground=True):
    """hip (x, y); lean: torso angle from upright (+ forward); legs/arms: {'near'|'far': (a1, a2)} with
    thigh/upper-arm angle from straight down (+ forward) and knee/elbow bend."""
    b = Body()
    hip = np.array(hip, float)
    up = -vec(180 - lean) * -1   # direction from hip to shoulder
    up = np.array([np.sin(np.radians(lean)), -np.cos(np.radians(lean))])
    sh = hip + up * TORSO
    fwd = np.array([-up[1], up[0]]) * -1
    fwd = np.array([np.cos(np.radians(lean)), np.sin(np.radians(lean))])
    feet = []
    for side, depth in (('far', 1), ('near', 4)):
        th, kn = legs[side]
        h_ = hip + fwd * (0.8 if side == 'near' else -0.4)
        k_ = h_ + vec(th) * THIGH
        a_ = k_ + vec(th - kn) * SHIN
        toe_dir = vec(th - kn + 90 if th - kn > -60 else th - kn + 90)
        toe = a_ + np.array([4.2, 0.6]) if abs(th - kn) < 50 else a_ + vec(th - kn + 100) * 4.2
        b.capsule(f'thigh_{side}', f'{side}_leg', 'skin', depth, h_, k_, R['hip'], R['knee'])
        b.capsule(f'shin_{side}', f'{side}_leg', 'skin', depth + 0.01, k_, a_, R['knee'] - 0.2, R['ankle'])
        b.capsule(f'foot_{side}', f'{side}_leg', 'skin', depth + 0.02, a_ + np.array([-0.6, 0.4]), toe, 1.3, 1.0)
        # shorts over the top of the thigh
        b.capsule(f'shorts_{side}', f'{side}_leg', 'kit', depth + 0.03, h_ - up * 0.5, h_ + vec(th) * THIGH * 0.48,
                  R['hip'] + 0.6, R['hip'] + 0.35)
        if side == 'near':
            b.capsule('stripe_leg', 'near_leg', 'trim', depth + 0.04, h_ - up * 0.2, h_ + vec(th) * THIGH * 0.45, 0.45, 0.45)
        feet += [a_[1] + 1.6, toe[1] + 1.2]
    # torso: tank top from hips to shoulders, a little wider at the chest
    pts = []
    for t, wf, wb in ((0.0, 3.4, 3.6), (0.4, 3.0, 3.2), (0.8, 4.2, 3.4), (1.0, 3.6, 2.8)):
        c = hip + up * TORSO * t
        pts.append((c + fwd * wf, c - fwd * wb))
    poly = [tuple(p[0]) for p in pts] + [tuple(p[1]) for p in reversed(pts)]
    b.poly('torso', 'torso', 'kit', 2, poly, (hip, sh), 4.0)
    b.capsule('waist', 'torso', 'line', 2.02, hip + up * 1.2 + fwd * 3.4, hip + up * 1.2 - fwd * 3.6, 0.4, 0.4)
    b.capsule('stripe_torso', 'torso', 'trim', 2.01, hip + up * 2.2 - fwd * 0.6, sh - up * 2.8 - fwd * 0.4, 0.45, 0.45)
    for side, depth in (('far', 0), ('near', 5)):
        sa, el = arms[side]
        s_ = sh - up * 1.3 + fwd * (0.4 if side == 'near' else -0.6)
        e_ = s_ + vec(sa) * UARM
        w_ = e_ + vec(sa + el) * FARM
        b.capsule(f'uarm_{side}', f'{side}_arm', 'skin', depth, s_, e_, R['sh'], R['elb'])
        b.capsule(f'farm_{side}', f'{side}_arm', 'skin', depth + 0.01, e_, w_, R['elb'] - 0.1, R['wr'])
        b.capsule(f'hand_{side}', f'{side}_arm', 'skin', depth + 0.02, w_, w_ + vec(sa + el) * 1.2, R['hand'], R['hand'] - 0.2)
    neck = sh + up * 0.6 + fwd * 0.9
    return b, neck, max(feet)


def front_pose(hip, legs_apart, arm_up):
    b = Body()
    hip = np.array(hip, float)
    sh = hip + np.array([0, -TORSO])
    for side, sx, depth in (('left', -1, 1), ('right', 1, 1.1)):
        h_ = hip + np.array([sx * 2.6, 0])
        k_ = h_ + vec(sx * legs_apart) * THIGH
        a_ = k_ + vec(sx * legs_apart * 0.4) * SHIN
        b.capsule(f'thigh_{side}', f'{side}_leg', 'skin', depth, h_, k_, R['hip'], R['knee'])
        b.capsule(f'shin_{side}', f'{side}_leg', 'skin', depth + 0.01, k_, a_, R['knee'] - 0.2, R['ankle'])
        b.capsule(f'foot_{side}', f'{side}_leg', 'skin', depth + 0.02, a_, a_ + np.array([sx * 1.6, 1.4]), 1.4, 1.2)
        b.capsule(f'shorts_{side}', f'{side}_leg', 'kit', depth + 0.03, h_ - np.array([0, 1.0]), h_ + vec(sx * legs_apart) * THIGH * 0.45,
                  R['hip'] + 0.3, R['hip'] + 0.2)
        b.capsule(f'stripe_{side}', f'{side}_leg', 'trim', depth + 0.04, h_ + np.array([sx * 2.6, -0.8]),
                  h_ + vec(sx * legs_apart) * THIGH * 0.42 + np.array([sx * 2.4, 0]), 0.45, 0.45)
    pts = [(-4.6, 0), (-3.7, -5.0), (-4.8, -9.4), (-3.9, -11.2), (3.9, -11.2), (4.8, -9.4), (3.7, -5.0), (4.6, 0)]
    b.poly('torso', 'torso', 'kit', 2, [tuple(hip + np.array(p)) for p in pts], (hip, sh), 4.5)
    b.capsule('waist', 'torso', 'line', 2.02, hip + np.array([-4.4, -1.4]), hip + np.array([4.4, -1.4]), 0.4, 0.4)
    for sx in (-1, 1):
        b.capsule(f'stripe_t{sx}', 'torso', 'trim', 2.01, hip + np.array([sx * 3.4, -2.4]), hip + np.array([sx * 4.1, -8.8]), 0.45, 0.45)
    for side, sx in (('left', -1), ('right', 1)):
        s_ = sh + np.array([sx * 4.4, 1.6])
        e_ = s_ + vec(sx * arm_up) * UARM
        w_ = e_ + vec(sx * (arm_up + 30)) * FARM
        b.capsule(f'uarm_{side}', f'{side}_arm', 'skin', 5, s_, e_, R['sh'], R['elb'])
        b.capsule(f'farm_{side}', f'{side}_arm', 'skin', 5.01, e_, w_, R['elb'] - 0.1, R['wr'])
        b.capsule(f'hand_{side}', f'{side}_arm', 'skin', 5.02, w_, w_ + vec(sx * (arm_up + 38)) * 1.0, R['hand'], R['hand'] - 0.2)
    return b, sh + np.array([0, 0.4])


def drop(lab, foot_y):
    """Shift the frame so the lowest foot pixel sits on BASE."""
    rows = np.nonzero((lab != CLEAR).any(axis=1))[0]
    dy = BASE - rows.max()
    return np.roll(lab, dy, axis=0) if dy else lab


POSES = {
    'ready': dict(hip=(19, 34), lean=30, legs={'near': (36, 66), 'far': (-2, 44)}, arms={'near': (8, 66), 'far': (-4, 74)}),
    'run1': dict(hip=(20, 32), lean=20, legs={'near': (44, 40), 'far': (-36, 86)}, arms={'near': (-48, 88), 'far': (52, 78)}),
    'spike': dict(hip=(18, 33), lean=-10, legs={'near': (38, 100), 'far': (14, 86)}, arms={'near': (55, 30), 'far': (172, -4)}),
}


def frame(name):
    if name == 'set':
        b, neck = front_pose((22, 33), 10, 152)
        lab = b.render(heads.FRONT, neck, head_depth=4.5)
    else:
        b, neck, _ = side_pose(**POSES[name])
        lab = b.render(heads.SIDE, neck, head_depth=4.5)
    lab = drop(lab, 0)
    rows = np.nonzero((lab != CLEAR).any(axis=1))[0]; cols = np.nonzero((lab != CLEAR).any(axis=0))[0]
    return lab[rows.min():rows.max() + 1, cols.min():cols.max() + 1]


def row(ramps, names=('ready', 'run1', 'spike', 'set')):
    LUT = lut(LABELS, ramps)
    out = []
    for n in names:
        g = frame(n)
        img = LUT[g]; img[g == CLEAR] = 0
        out.append(img)
    return out
