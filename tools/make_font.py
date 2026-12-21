#!/usr/bin/env python3
"""Generate the ROC N' BALL pixel font (assets/fonts/roc_font.png + .fnt, AngelCode BMFont text format).

Original design. Cell is 12 rows:
  rows 0-1  accents on capitals
  rows 3-9  capitals and digits (baseline under row 9)
  rows 5-9  lower-case x-height, rows 2-3 lower-case accents
  rows 10-11 descenders and cedillas
Each glyph is (top_row, [rows]). Advance = width + 1.

Run from the project root:  python3 tools/make_font.py
"""
from PIL import Image
import os

CELL_H = 12
BASE = 10          # pixels from the top of the cell to the baseline
LINE_H = 13

G = {}

def g(ch, top, rows):
    G[ch] = (top, rows)

# ---------- capitals (rows 3-9) ----------
CAPS = {
 'A': [".xxx.", "x...x", "x...x", "xxxxx", "x...x", "x...x", "x...x"],
 'B': ["xxxx.", "x...x", "x...x", "xxxx.", "x...x", "x...x", "xxxx."],
 'C': [".xxx.", "x...x", "x....", "x....", "x....", "x...x", ".xxx."],
 'D': ["xxxx.", "x...x", "x...x", "x...x", "x...x", "x...x", "xxxx."],
 'E': ["xxxxx", "x....", "x....", "xxxx.", "x....", "x....", "xxxxx"],
 'F': ["xxxxx", "x....", "x....", "xxxx.", "x....", "x....", "x...."],
 'G': [".xxx.", "x...x", "x....", "x.xxx", "x...x", "x...x", ".xxxx"],
 'H': ["x...x", "x...x", "x...x", "xxxxx", "x...x", "x...x", "x...x"],
 'I': ["xxx", ".x.", ".x.", ".x.", ".x.", ".x.", "xxx"],
 'J': ["..xxx", "...x.", "...x.", "...x.", "x..x.", "x..x.", ".xx.."],
 'K': ["x...x", "x..x.", "x.x..", "xx...", "x.x..", "x..x.", "x...x"],
 'L': ["x....", "x....", "x....", "x....", "x....", "x....", "xxxxx"],
 'M': ["x...x", "xx.xx", "x.x.x", "x.x.x", "x...x", "x...x", "x...x"],
 'N': ["x...x", "xx..x", "x.x.x", "x..xx", "x...x", "x...x", "x...x"],
 'O': [".xxx.", "x...x", "x...x", "x...x", "x...x", "x...x", ".xxx."],
 'P': ["xxxx.", "x...x", "x...x", "xxxx.", "x....", "x....", "x...."],
 'Q': [".xxx.", "x...x", "x...x", "x...x", "x.x.x", "x..x.", ".xx.x"],
 'R': ["xxxx.", "x...x", "x...x", "xxxx.", "x.x..", "x..x.", "x...x"],
 'S': [".xxx.", "x...x", "x....", ".xxx.", "....x", "x...x", ".xxx."],
 'T': ["xxxxx", "..x..", "..x..", "..x..", "..x..", "..x..", "..x.."],
 'U': ["x...x", "x...x", "x...x", "x...x", "x...x", "x...x", ".xxx."],
 'V': ["x...x", "x...x", "x...x", "x...x", "x...x", ".x.x.", "..x.."],
 'W': ["x...x", "x...x", "x...x", "x.x.x", "x.x.x", "xx.xx", "x...x"],
 'X': ["x...x", "x...x", ".x.x.", "..x..", ".x.x.", "x...x", "x...x"],
 'Y': ["x...x", "x...x", ".x.x.", "..x..", "..x..", "..x..", "..x.."],
 'Z': ["xxxxx", "....x", "...x.", "..x..", ".x...", "x....", "xxxxx"],
 '0': [".xxx.", "x...x", "x..xx", "x.x.x", "xx..x", "x...x", ".xxx."],
 '1': ["..x..", ".xx..", "..x..", "..x..", "..x..", "..x..", ".xxx."],
 '2': [".xxx.", "x...x", "....x", "...x.", "..x..", ".x...", "xxxxx"],
 '3': ["xxxxx", "...x.", "..x..", "...x.", "....x", "x...x", ".xxx."],
 '4': ["...x.", "..xx.", ".x.x.", "x..x.", "xxxxx", "...x.", "...x."],
 '5': ["xxxxx", "x....", "xxxx.", "....x", "....x", "x...x", ".xxx."],
 '6': ["..xx.", ".x...", "x....", "xxxx.", "x...x", "x...x", ".xxx."],
 '7': ["xxxxx", "....x", "...x.", "..x..", ".x...", ".x...", ".x..."],
 '8': [".xxx.", "x...x", "x...x", ".xxx.", "x...x", "x...x", ".xxx."],
 '9': [".xxx.", "x...x", "x...x", ".xxxx", "....x", "...x.", ".xx.."],
}
for ch, rows in CAPS.items():
    g(ch, 3, rows)

# ---------- lower case ----------
LOW_X = {   # x-height only, rows 5-9
 'a': [".xx.", "...x", ".xxx", "x..x", ".xxx"],
 'c': [".xx.", "x..x", "x...", "x..x", ".xx."],
 'e': [".xx.", "x..x", "xxxx", "x...", ".xxx"],
 'm': ["xx.x.", "x.x.x", "x.x.x", "x.x.x", "x.x.x"],
 'n': ["xxx.", "x..x", "x..x", "x..x", "x..x"],
 'o': [".xx.", "x..x", "x..x", "x..x", ".xx."],
 'r': ["x.xx", "xx..", "x...", "x...", "x..."],
 's': [".xxx", "x...", ".xx.", "...x", "xxx."],
 'u': ["x..x", "x..x", "x..x", "x..x", ".xxx"],
 'v': ["x...x", "x...x", "x...x", ".x.x.", "..x.."],
 'w': ["x...x", "x...x", "x.x.x", "x.x.x", ".x.x."],
 'x': ["x..x", "x..x", ".xx.", "x..x", "x..x"],
 'z': ["xxxx", "...x", ".xx.", "x...", "xxxx"],
}
for ch, rows in LOW_X.items():
    g(ch, 5, rows)

LOW_ASC = {  # ascenders, rows 3-9
 'b': ["x...", "x...", "xxx.", "x..x", "x..x", "x..x", "xxx."],
 'd': ["...x", "...x", ".xxx", "x..x", "x..x", "x..x", ".xxx"],
 'f': [".xx", "x..", "xxx", "x..", "x..", "x..", "x.."],
 'h': ["x...", "x...", "xxx.", "x..x", "x..x", "x..x", "x..x"],
 'i': ["x", ".", "x", "x", "x", "x", "x"],
 'k': ["x...", "x...", "x..x", "x.x.", "xx..", "x.x.", "x..x"],
 'l': ["x.", "x.", "x.", "x.", "x.", "x.", ".x"],
}
for ch, rows in LOW_ASC.items():
    g(ch, 3, rows)
g('t', 4, ["x..", "xxx", "x..", "x..", "x..", ".xx"])

LOW_DESC = {  # descenders, rows 5-11
 'g': [".xxx", "x..x", "x..x", "x..x", ".xxx", "...x", ".xx."],
 'p': ["xxx.", "x..x", "x..x", "x..x", "xxx.", "x...", "x..."],
 'q': [".xxx", "x..x", "x..x", "x..x", ".xxx", "...x", "...x"],
 'y': ["x..x", "x..x", "x..x", "x..x", ".xxx", "...x", ".xx."],
}
for ch, rows in LOW_DESC.items():
    g(ch, 5, rows)
g('j', 3, [".x", "..", ".x", ".x", ".x", ".x", ".x", ".x", "x."])

# ---------- punctuation ----------
g(' ', 9, ["..."])
g('!', 3, ["x", "x", "x", "x", "x", ".", "x"])
g('?', 3, [".xxx.", "x...x", "....x", "...x.", "..x..", ".....", "..x.."])
g('.', 9, ["x"])
g(',', 9, [".x", ".x", "x."])
g(':', 5, ["x", ".", ".", ".", "x"])
g(';', 5, [".x", "..", "..", "..", ".x", ".x", "x."])
g("'", 3, ["x", "x"])
g('\u2019', 3, ["x", "x"])           # right single quotation mark, as in ROC N’ BALL
g('"', 3, ["x.x", "x.x"])
g('-', 6, ["xxx"])
g('+', 5, ["..x..", "..x..", "xxxxx", "..x..", "..x.."])
g('=', 6, ["xxxx", "....", "xxxx"])
g('/', 3, ["....x", "...x.", "...x.", "..x..", ".x...", ".x...", "x...."])
g('(', 3, [".x", "x.", "x.", "x.", "x.", "x.", ".x"])
g(')', 3, ["x.", ".x", ".x", ".x", ".x", ".x", "x."])
g('<', 3, ["...x", "..x.", ".x..", "x...", ".x..", "..x.", "...x"])
g('>', 3, ["x...", ".x..", "..x.", "...x", "..x.", ".x..", "x..."])
g('&', 3, [".xx..", "x..x.", "x.x..", ".x...", "x.x.x", "x..x.", ".xx.x"])
g('_', 10, ["xxxx"])
g('%', 3, ["xx..x", "xx..x", "...x.", "..x..", ".x...", "x..xx", "x..xx"])
g('#', 4, [".x.x.", "xxxxx", ".x.x.", "xxxxx", ".x.x."])
g('\u00b7', 6, ["x"])                # middle dot, as in l·l
g('\u2026', 9, ["x.x.x"])           # ellipsis

# ---------- Catalan accented letters ----------
def accented(base, accent_rows, accent_top, new_ch, pad_left=0):
    top, rows = G[base]
    width = max(len(r) for r in rows)
    acc_w = max(len(r) for r in accent_rows)
    width = max(width, acc_w)
    rows = [("." * pad_left + r).ljust(width, ".") for r in rows]
    acc = [r.ljust(width, ".") for r in accent_rows]
    # merge into one block from accent_top to the bottom of the base glyph
    bottom = top + len(rows) - 1
    block = []
    for row in range(accent_top, bottom + 1):
        if accent_top <= row < accent_top + len(acc):
            block.append(acc[row - accent_top])
        elif row >= top:
            block.append(rows[row - top])
        else:
            block.append("." * width)
    G[new_ch] = (accent_top, block)

GRAVE5, ACUTE5 = [".x...", "..x.."], ["...x.", "..x.."]
GRAVE4, ACUTE4 = [".x..", "..x."], ["..x.", ".x.."]
for base, ch in (('A', 'À'), ('E', 'È'), ('O', 'Ò')):
    accented(base, GRAVE5, 0, ch)
for base, ch in (('E', 'É'), ('O', 'Ó'), ('U', 'Ú')):
    accented(base, ACUTE5, 0, ch)
accented('I', ["..x", ".x."], 0, 'Í')
accented('I', ["x.x"], 1, 'Ï')
accented('U', [".x.x."], 1, 'Ü')
for base, ch in (('a', 'à'), ('e', 'è'), ('o', 'ò')):
    accented(base, GRAVE4, 2, ch)
for base, ch in (('e', 'é'), ('o', 'ó'), ('u', 'ú')):
    accented(base, ACUTE4, 2, ch)
G['í'] = (2, [".x", "x.", "..", "x.", "x.", "x.", "x.", "x."])
G['ï'] = (3, ["x.x", "...", ".x.", ".x.", ".x.", ".x.", ".x."])
accented('u', ["x..x"], 3, 'ü')
# cedillas
top, rows = G['C']
G['Ç'] = (3, rows + ["..x..", ".x..."])
top, rows = G['c']
G['ç'] = (5, rows + ["..x.", ".x.."])
# precomposed l with middle dot (U+013F, U+0140), for text that uses them
G['\u013f'] = (3, ["x......", "x......", "x......", "x....x.", "x......", "x......", "xxxxx.."])
G['\u0140'] = (3, ["x...", "x...", "x...", "x..x", "x...", "x...", ".x.."])


def build(out_dir):
    chars = sorted(G.keys(), key=ord)
    widths = {c: max(len(r) for r in G[c][1]) for c in chars}
    total_w = sum(widths[c] + 1 for c in chars) + 1
    img = Image.new("RGBA", (total_w, CELL_H), (0, 0, 0, 0))
    px = img.load()
    entries = []
    x = 1
    for c in chars:
        top, rows = G[c]
        w = widths[c]
        for ry, row in enumerate(rows):
            for rx, v in enumerate(row):
                if v == 'x':
                    px[x + rx, top + ry] = (255, 255, 255, 255)
        adv = w + 1
        entries.append((ord(c), x, w, adv))
        x += w + 1
    png = os.path.join(out_dir, "roc_font.png")
    img.save(png)
    lines = [
        'info face="RocFont" size=%d bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=1 padding=0,0,0,0 spacing=1,1' % CELL_H,
        'common lineHeight=%d base=%d scaleW=%d scaleH=%d pages=1 packed=0' % (LINE_H, BASE, total_w, CELL_H),
        'page id=0 file="roc_font.png"',
        'chars count=%d' % len(entries),
    ]
    for cid, cx, w, adv in entries:
        lines.append('char id=%d x=%d y=0 width=%d height=%d xoffset=0 yoffset=0 xadvance=%d page=0 chnl=15'
                     % (cid, cx, w, CELL_H, adv))
    with open(os.path.join(out_dir, "roc_font.fnt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return chars


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    chars = build(os.path.join(root, "assets", "fonts"))
    print("glyphs:", len(chars))
    print("".join(chars))
