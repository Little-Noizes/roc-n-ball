"""Review sheets: every frame of a character at 4x in their own kit (opponents in their stage kit)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sprite_py import load_set, ramps_of, paint
from o2.build import ORDER, IDS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
STAGE_OF = {'laia': '1_puiggros', 'pau': '1_puiggros', 'riba': '2_masnou', 'laura': '2_masnou', 'bep': '3_menorca',
            'aina': '3_menorca', 'pol': '4_barceloneta', 'marta': '4_barceloneta', 'bruce': '5_melbourne', 'jess': '5_melbourne'}


def stage_kit(cid, r):
    if cid not in STAGE_OF:
        return r
    import re
    t = open(f'{ROOT}/data/stages/{STAGE_OF[cid]}.tres').read()
    for key, name in (('kit', 'opponent_kit'), ('trim', 'opponent_trim')):
        m = re.search(rf'^{name} = PackedColorArray\(([^)]*)\)', t, re.M)
        if m:
            v = [float(x) for x in m.group(1).split(',')]
            r[key] = [tuple(int(round(c * 255)) for c in v[i:i + 3]) for i in range(0, len(v), 4)]
    return r


def frames_of(cid, set_dir):
    s = load_set_from(os.path.join(set_dir, f'o2_{cid}.json'))
    r = stage_kit(cid, ramps_of(cid))
    return {n: (paint(s, n, r), s['frames'][n]['ax'], s['frames'][n]['ay']) for n in ORDER}


def load_set_from(path):
    import base64
    d = json.load(open(path))
    fr = {}
    for n, f in d['frames'].items():
        raw = np.frombuffer(base64.b64decode(f['data']), np.uint8).reshape(f['h'], f['w'])
        fr[n] = dict(w=f['w'], h=f['h'], ax=f['ax'], ay=f['ay'], data=raw.copy())
    return {'labels': d['labels'], 'frames': fr}


def sheet(cid, set_dir, scale=3, cols=11):
    fr = frames_of(cid, set_dir)
    cw, ch = 58, 66
    rows = (len(ORDER) + cols - 1) // cols
    out = np.zeros((ch * rows, cw * cols, 4), np.uint8); out[...] = (232, 212, 168, 255)
    for k, n in enumerate(ORDER):
        im, ax, ay = fr[n]
        x0 = (k % cols) * cw + cw // 2 - ax
        y0 = (k // cols) * ch + ch - 6 - ay
        h, w = im.shape[:2]
        for yy in range(h):
            for xx in range(w):
                Y, X = y0 + yy, x0 + xx
                if im[yy, xx, 3] and 0 <= Y < out.shape[0] and (k % cols) * cw <= X < (k % cols + 1) * cw:
                    out[Y, X] = im[yy, xx]
    img = Image.fromarray(out).resize((out.shape[1] * scale, out.shape[0] * scale), Image.NEAREST).convert('RGB')
    top = 30
    full = Image.new('RGB', (img.width, img.height + top), (40, 34, 52)); full.paste(img, (0, top))
    d = ImageDraw.Draw(full)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
    d.text((8, 5), cid.upper(), fill=(255, 230, 150), font=f)
    for k, n in enumerate(ORDER):
        d.text(((k % cols) * cw * scale + 6, top + (k // cols) * ch * scale + 4), n, fill=(90, 70, 50), font=fs)
    return full


if __name__ == '__main__':
    set_dir, out_dir = sys.argv[1], sys.argv[2]
    ids = sys.argv[3:] or IDS
    for cid in ids:
        sheet(cid, set_dir).save(os.path.join(out_dir, f'sprites-{cid}.png'))
