"""Melbourne: a kangaroo hopping along Brighton beach, behind the court (Castro, 24 Dec 2026).

From Castro's drawing (assets/reference/backgrounds/kangaroo-castro.png, pixel art at 11.25x): read back to
1x, a 1 px outline added so it reads on the sand, and a second pose for the air (body leaning forward,
from the same drawing turned 14 degrees). It crosses the beach left to right in about 14 s, once a minute,
in hops of 0.5 s; the game plays sfx_kangaroo_hop each time it lands (data/audio.json, mode "hops").

    python3 tools/backgrounds/add_kangaroo.py     # writes kangaroo.png and adds the layer to scene.json
build_animated.py calls layer() too, so a full rebuild keeps it.
"""
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
REF = f'{ROOT}/assets/reference/backgrounds/kangaroo-castro.png'
DIR = f'{ROOT}/assets/backgrounds/animated/melbourne'
BLOCK, OX, OY = 11.25, 4, 2
OUTLINE = (78, 44, 26)
GROUND_Y = 138          # feet on the sand, a little behind the court's far line (y 154)
HOP_T, HOP_DX, HOP_H = 0.5, 14, 6
START_X, END_X, PERIOD = -34, 360, 60.0


def sample(img):
    a = np.asarray(img.convert('RGB')).astype(int)
    nx = int((a.shape[1] - OX) // BLOCK); ny = int((a.shape[0] - OY) // BLOCK)
    out = np.zeros((ny, nx, 4), np.uint8)
    for j in range(ny):
        for i in range(nx):
            c = a[int(OY + (j + 0.5) * BLOCK), int(OX + (i + 0.5) * BLOCK)]
            bg = c.min() > 228 and c.max() - c.min() < 14
            if not bg:
                out[j, i] = (*c, 255)
    return out


def tidy(px):
    alpha = px[..., 3] > 0
    lab, n = ndimage.label(alpha, np.ones((3, 3)))
    if n > 1:
        sz = ndimage.sum(alpha, lab, range(1, n + 1))
        alpha = lab == 1 + int(np.argmax(sz))
        px[~alpha] = 0
    ys, xs = np.nonzero(alpha)
    px = px[max(ys.min() - 1, 0):ys.max() + 2, max(xs.min() - 1, 0):xs.max() + 2].copy()
    alpha = px[..., 3] > 0
    ring = ndimage.binary_dilation(alpha, np.ones((3, 3))) & ~alpha
    px[ring] = (*OUTLINE, 255)
    return px


def frames():
    ref = Image.open(REF).convert('RGB')
    ground = tidy(np.pad(sample(ref), ((1, 1), (1, 1), (0, 0))))
    big = Image.new('RGB', (ref.width + 120, ref.height + 120), (245, 245, 245))
    big.paste(ref, (60, 60))
    air = tidy(np.pad(sample(big.rotate(-14, resample=Image.NEAREST, center=(big.width * 0.45, big.height * 0.62),
                                        fillcolor=(245, 245, 245))), ((1, 1), (1, 1), (0, 0))))
    h = max(ground.shape[0], air.shape[0]); w = max(ground.shape[1], air.shape[1])

    def fit(p):     # same canvas, feet on the bottom row, centred
        c = np.zeros((h, w, 4), np.uint8)
        y = h - p.shape[0]; x = (w - p.shape[1]) // 2
        c[y:y + p.shape[0], x:x + p.shape[1]] = p
        return c
    return [fit(ground), fit(air)]


def layer():
    """(frames, x, y, fps, seq, path, period) for Scene.add('kangaroo', ...)."""
    fr = frames()
    h = fr[0].shape[0]
    hops = int(np.ceil((END_X - START_X) / HOP_DX))
    path = [[0.0, START_X, 0.0]]
    for k in range(hops):
        t0 = k * HOP_T
        x0 = START_X + k * HOP_DX
        path.append([t0 + HOP_T / 2, x0 + HOP_DX / 2, -HOP_H])
        path.append([t0 + HOP_T, x0 + HOP_DX, 0.0])
    path.append([PERIOD, path[-1][1], 0.0])
    # frames at 8 fps, 4 per hop: on the ground at take-off and landing, in the air between
    return fr, 0, GROUND_Y - h, 8, [0, 1, 1, 0], path, PERIOD


def main():
    fr, x, y, fps, seq, path, period = layer()
    Image.fromarray(np.concatenate(fr)).save(f'{DIR}/kangaroo.png')
    sc = json.load(open(f'{DIR}/scene.json'))
    sc['layers'] = [l for l in sc['layers'] if l['src'] != 'kangaroo.png']
    h, w = fr[0].shape[:2]
    sc['layers'].append(dict(src='kangaroo.png', x=x, y=y, w=w, h=h, n=len(fr), fps=fps, seq=seq,
                             path=[[round(float(v), 2) for v in p] for p in path], period=period))
    json.dump(sc, open(f'{DIR}/scene.json', 'w'), indent=1)
    Image.fromarray(np.concatenate(fr, axis=1)).resize((w * 2 * 6, h * 6), Image.NEAREST).save('/tmp/kangaroo_6x.png')
    print('kangaroo', w, 'x', h, 'hops', (len(path) - 2) // 2)


if __name__ == '__main__':
    main()
