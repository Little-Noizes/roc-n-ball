"""All twelve players in four poses side by side (one row each), and a game-size scene on a real background."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from o2.sheet import frames_of
from o2.build import IDS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))


def put(canvas, im, ax, ay, x, y, flip=False):
    if flip:
        im = im[:, ::-1]; ax = im.shape[1] - 1 - ax
    h, w = im.shape[:2]
    for yy in range(h):
        for xx in range(w):
            Y, X = y - ay + yy, x - ax + xx
            if im[yy, xx, 3] and 0 <= Y < canvas.shape[0] and 0 <= X < canvas.shape[1]:
                canvas[Y, X, :3] = im[yy, xx, :3]


def overview(set_dir, out, poses=('idle', 'run2', 'bump', 'set', 'spike', 'dive')):
    cw, ch = 56, 62
    canvas = np.zeros((ch * 2, cw * 6 * 2 // 2 * 1, 4), np.uint8)
    rows = []
    for half in (IDS[:6], IDS[6:]):
        c = np.zeros((ch * len(poses), cw * 6, 3), np.uint8); c[...] = (232, 212, 168)
        for j, cid in enumerate(half):
            fr = frames_of(cid, set_dir)
            for i, p in enumerate(poses):
                im, ax, ay = fr[p]
                put(c, im, ax, ay, j * cw + cw // 2, i * ch + ch - 5)
        rows.append(c)
    img = np.concatenate(rows, axis=1)
    Image.fromarray(img).resize((img.shape[1] * 3, img.shape[0] * 3), Image.NEAREST).save(out)


def scene(set_dir, out, stage='menorca', players=(('roc', 'ready', 70, False), ('teo', 'run2', 118, False),
                                                   ('bep', 'spike', 196, True), ('aina', 'idle', 254, True))):
    bg = np.asarray(Image.open(f'{ROOT}/assets/backgrounds/concept/{stage}.png').convert('RGB'))[:, 16:336].copy()
    # court sand strip and net, roughly as the game draws them
    bg[154:240, :] = (226, 200, 150)
    bg[154, :] = (250, 246, 230); bg[234, :] = (250, 246, 230)
    bg[120:196, 159:161] = (40, 30, 30)
    for cid, pose, x, flip in players:
        fr = frames_of(cid, set_dir)
        im, ax, ay = fr[pose]
        y = 194 if pose not in ('spike', 'jump_hit', 'block', 'celebrate') else 168
        sh = bg[194:197, x - 8:x + 8]; sh[...] = (sh * 0.7).astype(np.uint8)
        put(bg, im, ax, ay, x, y, flip)
    Image.fromarray(bg).resize((960, 720), Image.NEAREST).save(out)


if __name__ == '__main__':
    overview(sys.argv[1], sys.argv[2])
    scene(sys.argv[1], sys.argv[3])
