"""Heads v2 (24 Dec 2026, Castro: "Roc's face is better than all the others"): side-view heads for the
other players with Roc's level of detail: his face pattern (both eyes, nose shadow, mouth, chin shading,
taken from his idle frame) inside new hair drawn with highlights and dark strands, one style per
character from the approved roster.

A head is a hair drawing on a canvas around the anchor (restyle_heads.FRAMES, Roc's eye area): hair
codes H h d D (light to dark), F where the face and head skin go, '.' nothing. F cells take Roc's face
pixel at that spot, or plain skin (shaded towards the back and the jaw). EAR adds an ear on short hair.
Rows run from y = -7 to +8 and columns from x = -9 to +5 (the anchor is column 9 of each string).
"""
ROC_FACE = {
    (-2, -2): 'S',
    (-2, -1): 'S', (-1, -1): 'S', (0, -1): 'S', (1, -1): 'S',
    (-2, 0): 's', (-1, 0): 'S', (0, 0): 's', (1, 0): 'S',
    (-3, 1): 's', (-2, 1): 'S', (-1, 1): 's', (0, 1): 'E', (1, 1): 's', (2, 1): 'E',
    (-3, 2): 'S', (-2, 2): 'S', (-1, 2): 'S', (0, 2): 'E', (1, 2): 'm',
    (-4, 3): 's', (-3, 3): 'S', (-2, 3): 'S', (-1, 3): 'S', (0, 3): 'S', (1, 3): 'S', (2, 3): 'm',
    (-3, 4): 'S', (-2, 4): 'S', (-1, 4): 'S', (0, 4): 'S', (1, 4): 'S',
    (-3, 5): 't', (-2, 5): 'S', (-1, 5): 'S', (0, 5): 's',
    (-2, 6): 't', (-1, 6): 's', (0, 6): 't',
    (-2, 7): 's', (-1, 7): 's', (0, 7): 't',
    (-2, 8): 's', (-1, 8): 's', (0, 8): 't',
}
EAR = {(-5, 1): 's', (-4, 1): 't', (-5, 2): 's', (-4, 2): 's', (-5, 3): 't', (-4, 3): 's'}
HIDE = {(2, 4), (1, 5), (1, 6)}    # left empty: the jaw line under the far cheek


def head(rows, ear=False):
    """Hair first, then Roc's face over it, then the ear (short hair only)."""
    g = {}
    for r, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != '.':
                g[(i - 9, r - 7)] = c
    for k in HIDE:
        g.pop(k, None)
    for (x, y), c in list(g.items()):
        if c == 'F':
            g[(x, y)] = 't' if y >= 6 else 's' if (x <= -3 or y >= 5) else 'S'
    g.update(ROC_FACE)
    if ear:
        g.update(EAR)
    return [(x, y, c) for (x, y), c in g.items()]


SIDE_V2 = {
    # Teo: straight hair to the shoulders, fringe swept forward
    'straight': head([
        "......DDDDD....",
        "....DDhHHHhDD..",
        "...DhHHhHHHHhD.",
        "..DhHhHHhHHHHhD",
        "..DhHhHhhHHhhhD",
        ".DhHhHhFFhhhhD.",
        ".DhHhHhFFFFdD..",
        ".DhHhHhFFFFFD..",
        ".DhHhHFFFFFFD..",
        ".DhHhHFFFFFFF..",
        ".DhHhdFFFFFFF..",
        ".DhHhdFFFFFF...",
        ".DhHhd.FFFF....",
        "..DhdD..FF.....",
        "...DD...FF.....",
        "........FF.....",
    ]),
    # Laia: hair pulled back into a high ponytail with a dark tie
    'ponytail': head([
        "...DDD.........",
        "..DhHhDDDDDD...",
        ".DhHhDDhHHHhDD.",
        "DhHhDdhHHhHHHhD",
        "DhHDDdhHhHHHhhD",
        "DhhD.DdhHhhhhD.",
        "DhHD.DdhhFFhdD.",
        "DhhD.DdhFFFFD..",
        ".DhD..DdFFFFD..",
        ".DhD..DFFFFF...",
        ".DdhD.DFFFFFF..",
        "..DdD..FFFFF...",
        "...D...FFFF....",
    ], ear=False),
    # Pau: short spiky black hair
    'spiky': head([
        "....D.D..D.D...",
        "...DhDhDDhDhD.D",
        "..DhHhHhHHhHhDh",
        ".DhHHhHHHhHHHhD",
        ".DhHhhHHhhHhhhD",
        ".DhhHhhhhhhhhD.",
        ".DdhhhhFFFhdD..",
        ".DdhhhFFFFFD...",
        ".DdhFFFFFFF....",
        ".DdhFFFFFFF....",
        "..DdFFFFFFF....",
        "....FFFFFF.....",
        ".....FFFF......",
    ], ear=True),
    # Bep: spiky top with a short mullet down the nape
    'mullet': head([
        "....D.D..D.D...",
        "...DhDhDDhDhD.D",
        "..DhHhHhHHhHhDh",
        ".DhHHhHHHhHHHhD",
        ".DhHhhHHhhHhhhD",
        ".DhhHhhhhhhhhD.",
        ".DdhhhhFFFhdD..",
        ".DdhHhFFFFFD...",
        ".DdhHFFFFFF....",
        ".DdhHFFFFFF....",
        ".DdhHdFFFFF....",
        "..DhHdFFFF.....",
        "..DdhdFFF......",
        "...DdD.........",
        "....D..........",
    ], ear=True),
}
