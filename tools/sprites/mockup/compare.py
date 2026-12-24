import sys, importlib; import os; sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from PIL import Image
from sprite_py import load_set, ramps_of, paint
import heads, opt1
importlib.reload(heads); importlib.reload(opt1)
s = load_set('head_teo'); r = ramps_of('teo')
names = ['ready', 'run1', 'spike', 'set']
rows = [[paint(s, n, r) for n in names], [opt1.paint_grid(s, opt1.polish(s, n, front=(n == 'set')), r) for n in names]]
extra = sys.argv[1:] and __import__('opt2').row(r)
if extra: rows.append(extra)
def sheet(rows, cw=40, ch=56):
    out = np.zeros((ch*len(rows), cw*len(rows[0]), 4), np.uint8); out[...] = (232,212,168,255)
    for ri, row in enumerate(rows):
        for ci, im in enumerate(row):
            h, w = im.shape[:2]; y = ch*(ri+1) - 3 - h; x = cw*ci + (cw - w)//2
            m = im[...,3] > 0; out[y:y+h, x:x+w][m] = im[m]
    return out
o = sheet(rows); Image.fromarray(o).resize((o.shape[1]*6, o.shape[0]*6), Image.NEAREST).save('/tmp/teo-sprite-options-6x.png')
