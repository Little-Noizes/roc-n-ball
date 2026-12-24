#!/usr/bin/env python3
"""Option 2 sprite sets for all twelve players (Castro chose option 2 on 24 Dec 2026).

    python3 tools/sprites/o2/build.py [OUTDIR]      # writes o2_<id>.json label maps (default data/sprites)

Frames: everything the match draws (idle, run0-7, bump, set, jump_hit, spike, dive, celebrate) plus ready,
windup and the moves still to wire in (serve, block, fall, land, lose). Running: the head sits one pixel in
front of its usual place, to give the impression of running (Castro, 24 Dec).
"""
import base64, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from o2 import heads as H
from o2 import rig

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
IDS = ['roc', 'teo', 'laia', 'pau', 'riba', 'laura', 'bep', 'aina', 'pol', 'marta', 'bruce', 'jess']
BODY = {i: 'man' for i in IDS}
BODY.update({'laia': 'woman', 'aina': 'woman', 'marta': 'woman', 'jess': 'woman', 'laura': 'tall'})

# side poses: lean, legs {near/far: (thigh, knee bend)}, arms {near/far: (upper arm, elbow bend)}
RUN = [  # 8 frames: contact, down, passing, up, then the same with the legs and arms swapped
    dict(near=(42, 12), far=(-28, 45), an=(-50, 80), af=(55, 75), lift=0),
    dict(near=(25, 30), far=(-40, 95), an=(-35, 85), af=(40, 80), lift=0),
    dict(near=(2, 25), far=(15, 115), an=(-5, 85), af=(10, 85), lift=0),
    dict(near=(-25, 30), far=(45, 80), an=(35, 80), af=(-30, 85), lift=1),
]
POSES = {
    'idle': dict(lean=12, legs={'near': (14, 24), 'far': (-2, 16)}, arms={'near': (18, 40), 'far': (6, 46)}),
    'ready': dict(lean=32, legs={'near': (44, 80), 'far': (4, 56)}, arms={'near': (28, 62), 'far': (12, 70)}),
    'bump': dict(lean=28, legs={'near': (36, 70), 'far': (6, 52)}, arms={'near': (58, 0), 'far': (52, 0)}),
    'jump_hit': dict(lean=4, air=True, legs={'near': (12, 40), 'far': (-6, 52)}, arms={'near': (116, 26), 'far': (160, 10)}),
    'windup': dict(lean=-14, air=True, legs={'near': (26, 92), 'far': (4, 76)}, arms={'near': (116, 24), 'far': (205, -80)}),
    'spike': dict(lean=12, air=True, legs={'near': (38, 100), 'far': (12, 84)}, arms={'near': (152, -6), 'far': (-24, 30)}),
    'dive': dict(lean=82, legs={'near': (-92, 8), 'far': (-84, 14)}, arms={'near': (92, -6), 'far': (84, -4)}),
    'celebrate': dict(lean=0, air=True, legs={'near': (16, 50), 'far': (-6, 62)}, arms={'near': (140, 30), 'far': (166, 14)}),
    'serve': dict(lean=4, legs={'near': (14, 10), 'far': (-10, 12)}, arms={'near': (138, 4), 'far': (-55, 75)}),
    'block': dict(lean=0, air=True, legs={'near': (6, 22), 'far': (-6, 26)}, arms={'near': (124, 4), 'far': (160, 4)}),
    'fall': dict(lean=-36, legs={'near': (88, 70), 'far': (80, 60)}, arms={'near': (-38, 0), 'far': (-46, 0)}),
    'land': dict(lean=30, legs={'near': (54, 100), 'far': (24, 84)}, arms={'near': (36, 40), 'far': (16, 50)}),
    'lose': dict(lean=56, legs={'near': (20, 26), 'far': (8, 20)}, arms={'near': (58, 4), 'far': (50, 6)}, head_dy=1, head_dx=1),
}
for k, f in enumerate(RUN * 2):
    swap = k >= 4
    legs = {'near': f['far'] if swap else f['near'], 'far': f['near'] if swap else f['far']}
    arms = {'near': f['af'] if swap else f['an'], 'far': f['an'] if swap else f['af']}
    POSES[f'run{k}'] = dict(lean=20, legs=legs, arms=arms, lift=f['lift'], head_dx=1)
FRONT = {'set': dict(legs_apart=10, arm_up=152, elbow=30)}
ORDER = ['idle', 'ready'] + [f'run{k}' for k in range(8)] + ['bump', 'set', 'jump_hit', 'windup', 'spike', 'dive',
                                                             'celebrate', 'serve', 'block', 'fall', 'land', 'lose']


def frame(cid, name):
    bt = BODY[cid]
    if name in FRONT:
        b, neck = rig.front_body(bt, (32, 40), **FRONT[name])
        lab = b.render(H.head(cid, 'front'), neck, head_depth=4.5)
        air, lift = False, 0
    else:
        p = POSES[name]
        b, neck = rig.side_body(bt, (30, 40), p['lean'], p['legs'], p['arms'])
        neck = neck + np.array([p.get('head_dx', 0), p.get('head_dy', 0)])
        lab = b.render(H.head(cid, 'side'), neck, head_depth=4.5)
        air, lift = p.get('air', False), p.get('lift', 0)
    rows = np.nonzero((lab != rig.CLEAR).any(axis=1))[0]
    cols = np.nonzero((lab != rig.CLEAR).any(axis=0))[0]
    bottom = rows.max()
    # standing frames: feet on the ground row; the 'up' running frames float one pixel
    foot = bottom + lift if not air else bottom
    crop = lab[rows.min():foot + 1, cols.min():cols.max() + 1]
    hipx = 30 - cols.min() if name not in FRONT else 32 - cols.min()
    return crop, int(hipx), int(crop.shape[0] - 1)


def build(cid):
    frames = {}
    for name in ORDER:
        g, ax, ay = frame(cid, name)
        frames[name] = dict(w=int(g.shape[1]), h=int(g.shape[0]), ax=ax, ay=ay,
                            data=base64.b64encode(np.ascontiguousarray(g).tobytes()).decode())
    return {'labels': rig.LABELS, 'frames': frames}


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'sprites')
    os.makedirs(out, exist_ok=True)
    for cid in IDS:
        json.dump(build(cid), open(os.path.join(out, f'o2_{cid}.json'), 'w'))
        print(cid, end=' ', flush=True)
    print()
