import numpy as np
# Teo's head, drawn by hand at game size. Hair hx1..hx7 (light to dark), skin sx0..sx7, K ink.
SIDE = [  # facing right; crown to chin 12 rows, hair to the shoulders
 "....KKKKKK.....",
 "..KK11222233K..",
 ".K112222333334K",
 "K1222233333444K",
 "K23333334444aaK",
 "K3333344agggaaK",
 "K333344awKaaabK",
 "K33344eaaaaaaaK",
 "K3434eaaaaaabK.",
 "K3434eaaaaggK..",
 "K34345eaaaaK...",
 "K343455eeeK....",
 "K34345KeeK.....",
 "K4545K.KeeK....",
 ".KKKK..KeeK....",
]
FRONT = [
 "....KKKKKKK....",
 "..KK1122211KK..",
 ".K11222222211K.",
 "K1223333333221K",
 "K2334aaaaa4332K",
 "K334gggaggg433K",
 "K34wKaaaaawK43K",
 "K34aaaaaaaaa43K",
 "K34aaaabaaaa43K",
 "K345eagggae543K",
 "K345eeaaaee543K",
 "K3455KeeeK5543K",
 "K45K.KeeeK.K54K",
 ".KK..KeeeK..KK.",
]
MAP = {**{str(i): f'hx{i}' for i in range(8)}, **{c: f'sx{i}' for i, c in enumerate('abcdefgh')}, 'K': 'ink', 'w': 'eye'}

def grid(rows):
    w = max(len(r) for r in rows)
    return [r.ljust(w, '.') for r in rows]
