"""Make a sprite frame taller (Laura, 23 Dec 2026: the tallest player). Shared by make_sprite_sets.py and
make_head_sets.py."""
import numpy as np


def _repeat_at(lab, idxs, axis):
    """Repeat each row (axis 0) or column (axis 1) in idxs once; returns the new map."""
    idxs = sorted(set(int(i) for i in idxs))
    parts, last = [], 0
    for i in idxs:
        sl = [slice(None)] * 2
        sl[axis] = slice(last, i + 1); parts.append(lab[tuple(sl)])
        sl[axis] = slice(i, i + 1); parts.append(lab[tuple(sl)])
        last = i + 1
    sl = [slice(None)] * 2; sl[axis] = slice(last, None); parts.append(lab[tuple(sl)])
    return np.concatenate(parts, axis=axis)


def stretch(lab, labels, frame, n):
    """Make a frame n px taller (n = 4: two torso rows, one thigh row, one shin row).
    Returns (map, shift_x, shift_y) where the shifts move the foot anchor."""
    kit = np.isin(lab, [labels.index(k) for k in ('kit0', 'kit1', 'kit2', 'trim0', 'trim1')])
    if frame == 'dive':
        cols = np.where(kit.any(0))[0]
        body = np.where((lab != 255).any(0))[0]
        k0, k1 = cols.min(), cols.max()
        # legs trail on the side away from the head (hair); lengthen the torso and the legs
        hair = np.isin(lab, [i for i, n in enumerate(labels) if n.startswith('hair') or n.startswith('hx')])
        head_right = np.where(hair.any(0))[0].mean() > (k0 + k1) / 2
        legs = (body.min(), k0) if head_right else (k1, body.max())
        idx = [k0 + (k1 - k0) // 3, k0 + 2 * (k1 - k0) // 3, legs[0] + (legs[1] - legs[0]) // 3, legs[0] + 2 * (legs[1] - legs[0]) // 3]
        out = _repeat_at(lab, idx[:n], 1)
        return out, 0, 0
    rows = np.where(kit.any(1))[0]
    k0, k1 = rows.min(), rows.max()            # top of the vest, bottom of the shorts
    foot = lab.shape[0] - 1
    idx = [k0 + (k1 - k0) // 3, k0 + (k1 - k0) // 2, k1 + (foot - k1) // 3, k1 + 2 * (foot - k1) // 3]
    return _repeat_at(lab, idx[:n], 0), 0, n
