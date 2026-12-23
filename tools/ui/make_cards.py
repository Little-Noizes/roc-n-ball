#!/usr/bin/env python3
"""Stage cards for the tournament screens: each stage's animated scene at t = 0 (all layers composed),
cropped to the scenery band (rows 8 to 152) and shrunk to a quarter: 88 x 36. Writes assets/ui/cards/<stage>.png.
Run from the project root: python3 tools/ui/make_cards.py
"""
import json, os
from PIL import Image
SRC = 'assets/backgrounds/animated'
OUT = 'assets/ui/cards'
os.makedirs(OUT, exist_ok=True)
for stage in sorted(os.listdir(SRC)):
    scene = json.load(open(f'{SRC}/{stage}/scene.json'))
    img = Image.new('RGBA', (352, 240), (0, 0, 0, 255))
    for l in scene['layers']:
        sheet = Image.open(f"{SRC}/{stage}/{l['src']}").convert('RGBA')
        frame = int(l['seq'][0]) if 'seq' in l else 0
        part = sheet.crop((0, frame * l['h'], l['w'], (frame + 1) * l['h']))
        dx, dy = (l['path'][0][1], l['path'][0][2]) if 'path' in l else (0, 0)
        img.alpha_composite(part, (int(l['x'] + dx), int(l['y'] + dy))) if 0 <= l['x'] + dx and 0 <= l['y'] + dy else img.paste(part, (int(l['x'] + dx), int(l['y'] + dy)), part)
    img.convert('RGB').crop((0, 8, 352, 152)).resize((88, 36), Image.LANCZOS).save(f'{OUT}/{stage}.png')
    print(stage)
