"""Animated previews: all twelve running, and two players going through every move."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from PIL import Image
from o2.sheet import frames_of
from o2.overview import put
from o2.build import IDS

SAND = (232, 212, 168)


def run_gif(set_dir, out, scale=3):
    fr = {cid: frames_of(cid, set_dir) for cid in IDS}
    cw, ch = 50, 60
    imgs = []
    for k in range(8):
        c = np.zeros((ch * 2, cw * 6, 3), np.uint8); c[...] = SAND
        for j, cid in enumerate(IDS):
            im, ax, ay = fr[cid][f'run{k}']
            put(c, im, ax, ay, (j % 6) * cw + cw // 2, (j // 6) * ch + ch - 5)
        imgs.append(Image.fromarray(c).resize((c.shape[1] * scale, c.shape[0] * scale), Image.NEAREST))
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=90, loop=0)


MOVES = [('idle', 6), ('ready', 6), ('bump', 6), ('ready', 3), ('set', 6), ('serve', 6), ('ready', 3),
         ('jump_hit', 3), ('windup', 3), ('spike', 4), ('land', 4), ('ready', 3), ('dive', 6), ('fall', 4),
         ('block', 6), ('celebrate', 8), ('lose', 8)]
AIR = {'jump_hit': 18, 'windup': 24, 'spike': 22, 'block': 16, 'celebrate': 14}


def moves_gif(set_dir, out, ids=('roc', 'laura', 'bruce'), scale=3):
    fr = {cid: frames_of(cid, set_dir) for cid in ids}
    cw, ch = 64, 84
    imgs = []
    for name, n in MOVES:
        for t in range(n):
            c = np.zeros((ch, cw * len(ids), 3), np.uint8); c[...] = SAND
            for j, cid in enumerate(ids):
                im, ax, ay = fr[cid][name]
                put(c, im, ax, ay, j * cw + cw // 2, ch - 6 - AIR.get(name, 0))
            imgs.append(Image.fromarray(c).resize((c.shape[1] * scale, c.shape[0] * scale), Image.NEAREST))
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=80, loop=0)


if __name__ == '__main__':
    run_gif(sys.argv[1], os.path.join(sys.argv[2], 'RocNBall-sprites-running.gif'))
    moves_gif(sys.argv[1], os.path.join(sys.argv[2], 'RocNBall-sprites-moves.gif'))
