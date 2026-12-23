"""Match point cut-in: two hands meeting in a high five (3 frames), original pixel art.
Output: assets/ui/hands_clap.png, frames side by side, each 96 x 60 px (drawn at 1x on the 320 x 240 screen)."""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
W, H, S = 96, 60, 6          # frame size and supersampling
SKIN = [(255, 214, 170), (238, 182, 136), (204, 140, 98)]
OUTLINE = (74, 40, 30)
BAND = [(250, 250, 250), (196, 204, 222)]
FLASH = [(255, 246, 170), (255, 206, 60), (255, 255, 255)]

# parts of a right hand, palm towards us, fingers up; units are screen pixels, wrist centre at (0, 0)
PARTS = [('palm', 'rect', -7.5, -17, 7.5, 0, 4.0),
         ('f1', 'rect', -7.4, -29, -3.8, -12, 1.8), ('f2', 'rect', -3.6, -32.5, 0.0, -12, 1.8),
         ('f3', 'rect', 0.2, -31.5, 3.8, -12, 1.8), ('f4', 'rect', 4.0, -27, 7.4, -12, 1.8),
         ('thumb', 'poly', [(-6.5, -11), (-14, -19.5), (-16.5, -17.5), (-10, -5)], None),
         ('wrist', 'rect', -6.5, -1, 6.5, 14, 1.0), ('band', 'rect', -7.2, 1, 7.2, 6, 1.0)]


def hand_parts(cx, cy, angle, mirror):
    """{part: 1x mask} for a hand with its wrist at (cx, cy), tilted by angle towards the centre."""
    out = {}
    u = S
    for name, kind, *g in PARTS:
        canvas = Image.new('L', (70 * u, 70 * u), 0)
        dc = ImageDraw.Draw(canvas)
        ox, oy = 35 * u, 45 * u
        if kind == 'rect':
            x0, y0, x1, y1, r = g
            dc.rounded_rectangle([ox + x0 * u, oy + y0 * u, ox + x1 * u, oy + y1 * u], radius=r * u, fill=255)
        else:
            pts = g[0]
            dc.polygon([(ox + x * u, oy + y * u) for x, y in pts], fill=255)
            dc.ellipse([ox - 18 * u, oy - 21.5 * u, ox - 13.5 * u, oy - 16.5 * u], fill=255)
        if mirror:
            canvas = canvas.transpose(Image.FLIP_LEFT_RIGHT)
        canvas = canvas.rotate(angle, resample=Image.BILINEAR, center=(35 * u, 45 * u))
        big = Image.new('L', (W * S, H * S), 0)
        big.paste(canvas, (int(cx * u - 35 * u), int(cy * u - 45 * u)), canvas)
        a = np.asarray(big, float).reshape(H, S, W, S).mean(axis=(1, 3)) / 255
        out[name] = a > 0.5
    return out


def draw_hand(img, parts, light_from_left):
    order = ['wrist', 'band', 'palm', 'thumb', 'f1', 'f2', 'f3', 'f4']
    ids = np.zeros((H, W), int)
    for k, nm in enumerate(order, 1):
        ids[parts[nm]] = k
    union = ids > 0
    ys, xs = np.nonzero(union)
    mx = xs.mean()
    for k, nm in enumerate(order, 1):
        m = ids == k
        dist = ndimage.distance_transform_edt(m)
        for y, x in zip(*np.nonzero(m)):
            side = (x - mx) * (1 if light_from_left else -1)
            if nm == 'band':
                col = BAND[1] if side > 3 else BAND[0]
            else:
                lvl = 0
                if dist[y, x] <= 1.0 and side > 0:
                    lvl = 2
                elif side > 3 or dist[y, x] <= 1.0 and nm == 'palm' and y > ys.mean():
                    lvl = 1
                col = SKIN[lvl]
            img[y, x] = col + (255,)
    # lines between fingers, thumb and palm
    for k in range(1, len(order) + 1):
        if order[k - 1] not in ('f1', 'f2', 'f3', 'f4', 'thumb', 'band'):
            continue
        m = ids == k
        edge = m & ~ndimage.binary_erosion(m, structure=np.ones((3, 3)), border_value=1)
        touch = ndimage.binary_dilation((ids > 0) & (ids != k), structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
        sel = edge & touch
        if order[k - 1] == 'band':
            sel &= ~ndimage.binary_dilation(ids == order.index('wrist') + 1)
        img[sel] = OUTLINE + (255,)
    ring = ndimage.binary_dilation(union, structure=np.ones((3, 3))) & ~union
    img[ring & (img[..., 3] == 0)] = OUTLINE + (255,)


def frame(gap, burst):
    img = np.zeros((H, W, 4), np.uint8)
    cx = W / 2
    for side in (-1, 1):
        # thumbs on the outside; each hand leans in towards the other
        x = cx + side * (gap + (16 if burst else 14))
        ang = (20 if burst else 26) * side
        layer = np.zeros((H, W, 4), np.uint8)
        draw_hand(layer, hand_parts(x, H - 4, ang, mirror=side > 0), light_from_left=True)
        a = layer[..., 3] > 0
        img[a] = layer[a]
    if burst:
        b = np.zeros((H, W, 4), np.uint8)
        yy, xx = np.mgrid[0:H, 0:W]
        c = (cx, 15)
        ang = np.arctan2(yy - c[1], xx - c[0]); r = np.hypot(xx - c[0], yy - c[1])
        rays = (np.cos(ang * 8) > 0.8) & (r > 7) & (r < 15)
        core = r < 5
        b[rays] = FLASH[1] + (255,)
        b[core] = FLASH[2] + (255,)
        b[(r >= 5) & (r < 7)] = FLASH[0] + (255,)
        free = img[..., 3] == 0
        sel = free & (b[..., 3] > 0)
        img[sel] = b[sel]
    return img


def main():
    frames = [frame(16, False), frame(7, False), frame(0, True)]
    sheet = np.concatenate(frames, axis=1)
    os.makedirs(f'{ROOT}/assets/ui', exist_ok=True)
    Image.fromarray(sheet, 'RGBA').save(f'{ROOT}/assets/ui/hands_clap.png')
    Image.fromarray(sheet, 'RGBA').resize((sheet.shape[1] * 4, sheet.shape[0] * 4), Image.NEAREST).save('/tmp/hands_4x.png')


if __name__ == '__main__':
    main()
