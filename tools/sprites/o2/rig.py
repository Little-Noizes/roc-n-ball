"""Option 2 bodies: pixel-art players built from a simple skeleton at game size (Castro, 24 Dec 2026).

Every body part is a tapered capsule (the torso a polygon), rasterised at 1x from an 8x mask, in two tones
lit from the front and above, with a black outline round the figure and a black contour where a limb passes
in front of another part. The result is a label map (skin0.., kit0.., trim0.., ink, eye, hx.., sx..), the
same format as data/sprites/*.json, so the game repaints kits per stage as before.

Angles: limbs are measured from straight down, positive towards the front (the way the player faces, +x);
knee and elbow bends are subtracted from (legs) or added to (arms) the upper limb's angle. Torso lean is
from upright, positive forward.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from o2 import heads as H

W, HGT, S = 64, 64, 8
BASE = 60
LABELS = ['hair0', 'hair1', 'hair2', 'hair3', 'skin0', 'skin1', 'skin2', 'skin3', 'kit0', 'kit1', 'kit2',
          'trim0', 'trim1', 'ink'] + [f'hx{i}' for i in range(8)] + [f'sx{i}' for i in range(8)] + ['eye']
L = {l: i for i, l in enumerate(LABELS)}
CLEAR = 255
LIGHT = np.array([0.55, -0.83])
N4 = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]

BODIES = {
    'man': dict(thigh=9.5, shin=9.5, torso=11.0, uarm=9.6, farm=8.6, k=1.0,
                chest=(4.2, 3.4), waist=(3.0, 3.2), hips=(3.4, 3.6), shoulder=(3.6, 2.8), front_w=(4.6, 3.7, 4.8, 3.9)),
    'woman': dict(thigh=9.2, shin=9.2, torso=10.4, uarm=9.2, farm=8.2, k=0.92,
                  chest=(4.0, 3.0), waist=(2.6, 2.9), hips=(3.5, 3.9), shoulder=(3.3, 2.6), front_w=(4.7, 3.2, 4.4, 3.6)),
}
BODIES['tall'] = dict(BODIES['woman'], thigh=11.0, shin=11.0, torso=11.2, uarm=10.0, farm=9.0)
R0 = dict(hip=3.0, knee=2.5, ankle=1.9, sh=2.2, elb=1.9, wr=1.7, hand=2.3)


def vec(deg):
    a = np.radians(deg)
    return np.array([np.sin(a), np.cos(a)])


class Body:
    def __init__(self):
        self.parts = []

    def _mask(self, fn):
        img = Image.new('L', (W * S, HGT * S), 0)
        fn(ImageDraw.Draw(img))
        a = np.asarray(img, float).reshape(HGT, S, W, S).mean(axis=(1, 3)) / 255
        return a > 0.5

    def capsule(self, name, group, kind, depth, a, b, ra, rb):
        a, b = np.array(a, float), np.array(b, float)

        def fn(d):
            pa, pb = a * S, b * S
            v = pb - pa
            n = np.array([-v[1], v[0]]) / (np.linalg.norm(v) + 1e-9)
            d.polygon([tuple(pa + n * ra * S), tuple(pb + n * rb * S), tuple(pb - n * rb * S), tuple(pa - n * ra * S)], fill=255)
            for p, r in ((pa, ra), (pb, rb)):
                d.ellipse([p[0] - r * S, p[1] - r * S, p[0] + r * S, p[1] + r * S], fill=255)
        self.parts.append((name, group, kind, depth, self._mask(fn), (a, b), max(ra, rb)))

    def poly(self, name, group, kind, depth, pts, axis, r):
        def fn(d):
            d.polygon([(x * S, y * S) for x, y in pts], fill=255)
        self.parts.append((name, group, kind, depth, self._mask(fn), axis, r))

    def render(self, head, neck, head_depth):
        lab = np.full((HGT, W), CLEAR, np.uint8)
        part = np.zeros((HGT, W), int)
        groups = {}
        order = sorted(range(len(self.parts)), key=lambda i: self.parts[i][3])
        head_done = False
        for pid, i in enumerate(order, 1):
            name, group, kind, depth, m, (a, b), r = self.parts[i]
            if not head_done and depth > head_depth:
                self._head(lab, part, groups, head, neck)
                head_done = True
            groups[pid] = group
            ax = b - a
            ln = np.linalg.norm(ax) + 1e-9
            nrm = np.array([-ax[1], ax[0]]) / ln
            if nrm @ LIGHT < 0:
                nrm = -nrm
            for y, x in zip(*np.nonzero(m)):
                p = np.array([x + 0.5, y + 0.5])
                t = np.clip((p - a) @ ax / ln ** 2, 0, 1)
                off = (p - (a + ax * t)) @ nrm
                lit = off > (0.4 * r if kind == 'kit' else -0.35 * r)
                far = group.startswith('far')
                if kind == 'skin':
                    lab[y, x] = L['skin0' if lit and not far else 'skin1' if lit or not far else 'skin2']
                elif kind == 'kit':
                    lab[y, x] = L['kit0' if lit and not far else 'kit1']
                elif kind == 'line':
                    lab[y, x] = L['ink']
                else:
                    lab[y, x] = L['trim0' if lit else 'trim1']
                part[y, x] = pid
            # black contour where this part passes in front of another group
            edge = m & ~ndimage.binary_erosion(m, border_value=0)
            other = np.zeros_like(m)
            for q, g in groups.items():
                if g != group:
                    other |= part == q
            other |= part == 999
            sel = edge & ndimage.binary_dilation(other, N4) & (part == pid)
            lab[sel] = L['ink']
        if not head_done:
            self._head(lab, part, groups, head, neck)
        filled = lab != CLEAR
        ring = ndimage.binary_dilation(filled, N4) & ~filled
        lab[ring] = L['ink']
        return lab

    def _head(self, lab, part, groups, grid, at):
        g, nx, ny = grid
        x0, y0 = int(round(at[0] - nx)), int(round(at[1] - ny))
        for y, row in enumerate(g):
            for x, l in enumerate(row):
                if l and 0 <= y0 + y < HGT and 0 <= x0 + x < W:
                    lab[y0 + y, x0 + x] = L[l]
                    part[y0 + y, x0 + x] = 999
        groups[999] = 'head'


def side_body(bt, hip, lean, legs, arms):
    B = BODIES[bt]
    k = B['k']
    R = {n: v * (1 if n in ('hip', 'knee') else k) for n, v in R0.items()}
    b = Body()
    hip = np.array(hip, float)
    up = np.array([np.sin(np.radians(lean)), -np.cos(np.radians(lean))])
    fwd = np.array([np.cos(np.radians(lean)), np.sin(np.radians(lean))])
    sh = hip + up * B['torso']
    for side, depth in (('far', 1), ('near', 4)):
        th, kn = legs[side]
        h_ = hip + fwd * (0.8 if side == 'near' else -0.4)
        k_ = h_ + vec(th) * B['thigh']
        a_ = k_ + vec(th - kn) * B['shin']
        shin_ang = th - kn
        toe = a_ + (np.array([4.0, 0.6]) if abs(shin_ang) < 45 else vec(shin_ang + 95) * 4.0)
        b.capsule(f'thigh_{side}', f'{side}_leg', 'skin', depth, h_, k_, R['hip'], R['knee'])
        b.capsule(f'shin_{side}', f'{side}_leg', 'skin', depth + .01, k_, a_, R['knee'] - .2, R['ankle'])
        b.capsule(f'foot_{side}', f'{side}_leg', 'skin', depth + .02, a_ + np.array([-0.8, 0.5]), toe, 1.7, 1.4)
        b.capsule(f'shorts_{side}', f'{side}_leg', 'kit', depth + .03, h_ - up * 0.5, h_ + vec(th) * B['thigh'] * 0.46,
                  R['hip'] + 0.6, R['hip'] + 0.35)
        if side == 'near':
            b.capsule('stripe_leg', 'near_leg', 'trim', depth + .04, h_ - up * 0.2, h_ + vec(th) * B['thigh'] * 0.43, 0.45, 0.45)
    pts = []
    for t, (wf, wb) in ((0.0, B['hips']), (0.4, B['waist']), (0.8, B['chest']), (1.0, B['shoulder'])):
        c = hip + up * B['torso'] * t
        pts.append((c + fwd * wf, c - fwd * wb))
    b.poly('torso', 'torso', 'kit', 2, [tuple(p[0]) for p in pts] + [tuple(p[1]) for p in reversed(pts)], (hip, sh), 4.0)
    b.capsule('waist', 'torso', 'line', 2.02, hip + up * 1.2 + fwd * (B['hips'][0]), hip + up * 1.2 - fwd * (B['hips'][1]), 0.4, 0.4)
    b.capsule('stripe_torso', 'torso', 'trim', 2.01, hip + up * 2.2 - fwd * 0.6, sh - up * 2.8 - fwd * 0.4, 0.45, 0.45)
    for side, depth in (('far', 0), ('near', 5)):
        sa, el = arms[side]
        s_ = sh - up * 0.6 + fwd * (0.4 if side == 'near' else -0.6)
        e_ = s_ + vec(sa) * B['uarm']
        w_ = e_ + vec(sa + el) * B['farm']
        b.capsule(f'uarm_{side}', f'{side}_arm', 'skin', depth, s_, e_, R['sh'], R['elb'])
        b.capsule(f'farm_{side}', f'{side}_arm', 'skin', depth + .01, e_, w_, R['elb'] - .1, R['wr'])
        b.capsule(f'hand_{side}', f'{side}_arm', 'skin', depth + .02, w_, w_ + vec(sa + el) * 1.2, R['hand'], R['hand'] - .2)
    neck = sh + up * 0.6 + fwd * 0.9
    return b, neck


def front_body(bt, hip, legs_apart, arm_up, elbow=30):
    B = BODIES[bt]
    k = B['k']
    R = {n: v * (1 if n in ('hip', 'knee') else k) for n, v in R0.items()}
    b = Body()
    hip = np.array(hip, float)
    sh = hip + np.array([0, -B['torso']])
    fw = B['front_w']
    for side, sx, depth in (('left', -1, 1), ('right', 1, 1.1)):
        h_ = hip + np.array([sx * 2.6, 0])
        k_ = h_ + vec(sx * legs_apart) * B['thigh']
        a_ = k_ + vec(sx * legs_apart * 0.4) * B['shin']
        b.capsule(f'thigh_{side}', f'{side}_leg', 'skin', depth, h_, k_, R['hip'], R['knee'])
        b.capsule(f'shin_{side}', f'{side}_leg', 'skin', depth + .01, k_, a_, R['knee'] - .2, R['ankle'])
        b.capsule(f'foot_{side}', f'{side}_leg', 'skin', depth + .02, a_, a_ + np.array([sx * 1.6, 1.4]), 1.7, 1.4)
        b.capsule(f'shorts_{side}', f'{side}_leg', 'kit', depth + .03, h_ - np.array([0, 1.0]), h_ + vec(sx * legs_apart) * B['thigh'] * 0.45,
                  R['hip'] + 0.3, R['hip'] + 0.2)
        b.capsule(f'stripe_{side}', f'{side}_leg', 'trim', depth + .04, h_ + np.array([sx * 2.6, -0.8]),
                  h_ + vec(sx * legs_apart) * B['thigh'] * 0.42 + np.array([sx * 2.4, 0]), 0.45, 0.45)
    hw, ww, cw, sw = fw
    T = B['torso']
    pts = [(-hw, 0), (-ww, -T * 0.45), (-cw, -T * 0.85), (-sw, -T), (sw, -T), (cw, -T * 0.85), (ww, -T * 0.45), (hw, 0)]
    b.poly('torso', 'torso', 'kit', 2, [tuple(hip + np.array(p)) for p in pts], (hip, sh), 4.5)
    b.capsule('waist', 'torso', 'line', 2.02, hip + np.array([-hw + 0.2, -1.4]), hip + np.array([hw - 0.2, -1.4]), 0.4, 0.4)
    for sx in (-1, 1):
        b.capsule(f'stripe_t{sx}', 'torso', 'trim', 2.01, hip + np.array([sx * (ww + 0.3), -2.4]), hip + np.array([sx * (cw - 0.6), -T * 0.8]), 0.45, 0.45)
    for side, sx in (('left', -1), ('right', 1)):
        s_ = sh + np.array([sx * (sw + 0.6), 1.6])
        e_ = s_ + vec(sx * arm_up) * B['uarm']
        w_ = e_ + vec(sx * (arm_up + elbow)) * B['farm']
        b.capsule(f'uarm_{side}', f'{side}_arm', 'skin', 5, s_, e_, R['sh'], R['elb'])
        b.capsule(f'farm_{side}', f'{side}_arm', 'skin', 5.01, e_, w_, R['elb'] - .1, R['wr'])
        b.capsule(f'hand_{side}', f'{side}_arm', 'skin', 5.02, w_, w_ + vec(sx * (arm_up + elbow)) * 1.0, R['hand'], R['hand'] - .2)
    return b, sh + np.array([0, 0.4])
