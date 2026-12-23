# Lettering directions (23 Dec 2026)

Castro: "the fonts do not match the rest of the aesthetics". New original alphabet: bold capitals, 7 px cap height,
2 px strokes, 2 rows for Catalan accents above and 2 for the cedilla below (`glyphs.py`). `render.py` draws text with
the effects the four directions use: outline, hard shadow, colour bands, italic shear, rounded corners, top highlight.
`mocks.py` draws the comparison sheet (needs a match frame from a Movie Maker render at /tmp/r4_4/f00000120.png).

Directions shown to Castro (`assets/reference/fonts/font-directions-v1.png`): A Marcador (plain, outlined),
B Esportiva (italic, two-tone), C Posta de sol (sunset colour bands), D Platja (rounded, cream and orange).
Once one is chosen it becomes the game font (BMFont via tools/make_font.py or a new generator) with the full set.
