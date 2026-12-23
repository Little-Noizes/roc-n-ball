#!/usr/bin/env python3
"""Write data/fonts/caps7.json, the glyph data the game draws its lettering from (scripts/view/pixel_text.gd).

Style D "Platja", chosen by Castro on 23 Dec 2026: the glyphs from glyphs.py with rounded stroke corners baked in.
Each glyph is 11 rows: 2 accent rows, 7 cap rows, 2 rows below for the cedilla. Lower case is drawn as capitals
(arcade style) through the alias table. Run from the project root:
    python3 tools/fonts/caps7/make_glyph_data.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glyphs import G, ACCENTED
from render import glyph, round_corners, TOP

NO_ROUND = set("←→↑↓")      # triangles keep their points
out = {"rows": 11, "cap_top": TOP, "cap_h": 7, "spacing": 1, "style": "platja", "glyphs": {}, "alias": {}}
for ch in list(G) + list(ACCENTED):
    m = glyph(ch) if ch in NO_ROUND else round_corners(glyph(ch))
    out["glyphs"][ch] = {"w": int(m.shape[1]), "rows": ["".join("1" if v else "0" for v in row) for row in m]}
for ch in list(out["glyphs"]):
    lo = ch.lower()
    if lo != ch and lo not in out["glyphs"]:
        out["alias"][lo] = ch
out["alias"]["\u2019"] = "'"      # typographic apostrophe, as in ROC N’ BALL
out["alias"]["\u00b4"] = "'"
os.makedirs("data/fonts", exist_ok=True)
json.dump(out, open("data/fonts/caps7.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out["glyphs"]), "glyphs,", len(out["alias"]), "aliases")
