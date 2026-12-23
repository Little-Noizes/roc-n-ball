# Lettering directions (23 Dec 2026)

Castro: "the fonts do not match the rest of the aesthetics". New original alphabet: bold capitals, 7 px cap height,
2 px strokes, 2 rows for Catalan accents above and 2 for the cedilla below (`glyphs.py`). `render.py` draws text with
the effects the four directions use: outline, hard shadow, colour bands, italic shear, rounded corners, top highlight.
`mocks.py` draws the comparison sheet (needs a match frame from a Movie Maker render at /tmp/r4_4/f00000120.png).

Directions shown to Castro (`assets/reference/fonts/font-directions-v1.png`): A Marcador (plain, outlined),
B Esportiva (italic, two-tone), C Posta de sol (sunset colour bands), D Platja (rounded, cream and orange).
Castro chose **D Platja** (23 Dec 2026). `make_glyph_data.py` bakes the rounded glyphs into `data/fonts/caps7.json`;
`scripts/view/pixel_text.gd` renders each string at its target scale (outline stays 1 px on big text) and caches it.
Styles live in `PixelText.STYLES`: hud, hud_sel, score, banner, banner_rival, banner_cool, title, menu, menu_sel.
After changing glyphs.py, rerun `python3 tools/fonts/caps7/make_glyph_data.py`.
