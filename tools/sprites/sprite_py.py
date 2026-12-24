"""Python twin of scripts/view/sprite_painter.gd: load a sprite set's label maps and paint them in a
character's colours, for mock-ups and checks outside Godot.

    from sprite_py import load_set, ramps_of, paint
    s = load_set('head_teo'); img = paint(s, 'ready', ramps_of('teo'))   # RGBA numpy array
"""
import base64, json, os, re
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
INK = (26, 16, 16)


def load_set(name):
    d = json.load(open(f'{ROOT}/data/sprites/{name}.json'))
    frames = {}
    for n, fr in d['frames'].items():
        raw = np.frombuffer(base64.b64decode(fr['data']), np.uint8).reshape(int(fr['h']), int(fr['w']))
        frames[n] = dict(w=int(fr['w']), h=int(fr['h']), ax=int(fr['ax']), ay=int(fr['ay']), data=raw.copy())
    return {'labels': d['labels'], 'frames': frames}


def ramps_of(char_id, stage_kit=None):
    t = open(f'{ROOT}/data/characters/{char_id}.tres').read()
    out = {}
    for key in ('hair', 'skin', 'kit', 'trim'):
        m = re.search(rf'^{key}_ramp = PackedColorArray\(([^)]*)\)', t, re.M)
        v = [float(x) for x in m.group(1).split(',')]
        out[key] = [tuple(int(round(c * 255)) for c in v[i:i + 3]) for i in range(0, len(v), 4)]
    return out


def ramp_at(r, f):
    pos = min(max(f, 0.0), 1.0) * (len(r) - 1)
    i = min(int(np.floor(pos)), len(r) - 2)
    a, b = np.array(r[i], float), np.array(r[i + 1], float)
    return tuple(int(round(x)) for x in a + (b - a) * (pos - i))


def lut(labels, ramps):
    out = np.zeros((256, 4), np.uint8)
    for i, l in enumerate(labels):
        cls = l.rstrip('0123456789'); idx = int(l[len(cls):] or 0)
        if cls == 'ink':
            c = INK
        elif cls == 'eye':
            c = (250, 248, 240)
        elif cls in ('hx', 'sx'):
            c = ramp_at(ramps['hair' if cls == 'hx' else 'skin'], idx / 7.0)
        else:
            c = ramps[cls][idx]
        out[i] = (*c, 255)
    out[255] = 0
    return out


def paint(s, frame, ramps):
    fr = s['frames'][frame]
    L = lut(s['labels'], ramps)
    img = L[fr['data']]
    img[fr['data'] == 255] = 0
    return img
