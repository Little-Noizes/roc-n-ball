"""Replicate Castro's three heads (24 Dec 2026: "use the current ones to replicate the rest keeping the
colors that have been agreed") for every player: his pixels, recoloured to each player's agreed hair and
skin colours (the game's ramps in data/characters/*.tres), with shape edits:
 long  = Laia without the ponytail on top (loose hair down the back): Teo, Laura, Aina, Marta, Jess
 spiky = Pau (Pau, Bruce), mullet = Bep, ponytail = Laia, buzz = Pau cut close (Riba, Pol)
Sunglasses (Bruce, Jess) are an ink band over the eyes. Pixels are sorted into hair, skin, face features
and outline (classes()); hair and skin are mapped by brightness onto the 4-colour ramps (recolour()).
Input: Castro's image, shrunk to 48 px figures by castro_heads.py. Used by make_head_sets.py."""
import os, sys, re, colorsys, numpy as np
from PIL import Image
from scipy import ndimage
ROOT=os.path.join(os.path.dirname(__file__), '..', '..')
sys.path.insert(0, os.path.dirname(__file__))
import castro_heads
SOURCE = os.path.join(ROOT, 'assets/reference/characters/castro-sprites-laia-pau-bep.png')
_FIG = {}
INK=np.array([26,16,16])
def ramp(ch,key):
    t=open(f'{ROOT}/data/characters/{ch}.tres').read()
    v=[float(x) for x in re.findall(r'[\d.]+',re.search(rf'^{key} = PackedColorArray\((.*)\)$',t,re.M).group(1))]
    return np.array([[v[i] for i in range(j,j+3)] for j in range(0,len(v),4)])*255
def load(n, rows=14):
    if n not in _FIG:
        src = np.asarray(Image.open(SOURCE).convert('RGB')).astype(int)
        (x0, x1), _, _ = castro_heads.HEADS[n]
        _FIG[n] = castro_heads.shrink_figure(src, x0, x1)
    return _FIG[n].astype(float)[:rows].copy()
def classes(a):
    H,W=a.shape[:2]; rgb=a[...,:3]/255
    hsv=np.array([[colorsys.rgb_to_hsv(*rgb[y,x]) for x in range(W)] for y in range(H)])
    h,s,v=hsv[...,0]*360,hsv[...,1],hsv[...,2]
    al=a[...,3]>0
    outline=al&(np.abs(a[...,:3]-INK).sum(-1)<4)
    warm=(h>=5)&(h<=40)&(s>0.3)
    dark=al&~outline&(v<0.3)
    warm_hair=np.median(((h[dark]>=5)&(h[dark]<=40)).astype(float))>0.5 if dark.any() else False
    skin=al&~outline&warm&((v>=0.58) if warm_hair else (v>=0.25)&(s>0.4))
    face=ndimage.binary_fill_holes(ndimage.binary_closing(skin,iterations=1))
    feat=al&~outline&~skin&face
    hair=al&~outline&~skin&~feat
    return dict(outline=outline,skin=skin,feat=feat,hair=hair,v=v)
def interp(r, t):
    """t in 0..1 (0 = darkest, 1 = lightest) along a light-to-dark ramp of 4 colours."""
    pos=(1-t)*(len(r)-1); i=np.clip(np.floor(pos).astype(int),0,len(r)-2); f=(pos-i)[...,None]
    return r[i]*(1-f)+r[i+1]*f
def recolour(a, c, hair_r, skin_r, src_hair_range=None, src_skin_range=None):
    out=a.copy(); lum=a[...,:3].mean(-1)
    for m,r,rng in ((c['hair'],hair_r,src_hair_range),(c['skin'],skin_r,src_skin_range)):
        if not m.any(): continue
        lo,hi=rng or (np.percentile(lum[m],3),np.percentile(lum[m],97))
        t=np.clip((lum-lo)/max(hi-lo,1),0,1)
        out[m,:3]=interp(r,t[m])
    return out


def variant(kind):
    """Base pixels and class masks for a head shape: 'ponytail' (Laia), 'spiky' (Pau), 'mullet' (Bep),
    'long' (Laia without the ponytail on top: loose hair down the back), 'buzz' (Pau cut close)."""
    src={'ponytail':'laia','long':'laia','spiky':'pau','mullet':'bep','buzz':'pau'}[kind]
    a=load(src,16); c=classes(a)
    if kind=='long':
        a[0]=0
        for x in range(3,8):
            a[1,x]=(*INK,255)
        c=classes(a)
    if kind=='buzz':
        a[0:2]=0
        a[2]=0
        for x in range(3,13): a[2,x]=(*INK,255)
        a[3,2]=(*INK,255); a[3,13]=(*INK,255)
        c=classes(a)
        skin_mid=None
        # back and side of the head below the hairline become skin (filled later in the player's colours)
        back=np.zeros(a.shape[:2],bool); back[6:10,2:8]=True
        back&=c['hair']
        brow=np.zeros(a.shape[:2],bool); brow[5:7,10:15]=True      # no fringe: forehead skin
        brow&=c['hair']
        c['hair']&=~brow
        c['forehead']=brow
        c['hair']&=~back
        c['backskin']=back
    return a,c


def paint(kind, ch, shades=False):
    a,c=variant(kind)
    hr,sr=ramp(ch,'hair_ramp'),ramp(ch,'skin_ramp')
    out=recolour(a,c,hr,sr)
    if 'backskin' in c:
        m=c['backskin']; ys,xs=np.where(m)
        for y,x in zip(ys,xs):
            out[y,x,:3]=sr[2] if x<=3 else sr[1]
        for (x,y),k in {(6,7):3,(6,8):2,(5,8):2,(7,8):2}.items():   # the ear
            if m[y,x]: out[y,x,:3]=sr[k]
    if kind=='buzz':
        # a clean close-cropped cap (rows 2 to 5), drawn in the player's own colours
        CAP=["....EEEEEEE......",
             "..EEdDdhdDdEE....",
             ".EDdDdhdDdhdSE...",
             ".EdDdDdDdSSSSsE.."]
        for r,row in enumerate(CAP):
            y=2+r
            for x,ch_ in enumerate(row):
                if ch_=='.': out[y,x]=0
                elif ch_=='E': out[y,x]=(*INK,255)
                elif ch_ in 'HhdD': out[y,x]=(*hr['HhdD'.index(ch_)],255)
                else: out[y,x]=(*sr['Sstm'.index(ch_)],255)
    if 'forehead' in c:
        for y,x in zip(*np.where(c['forehead'])):
            out[y,x,:3]=sr[0] if y==6 else sr[1]
    if shades:
        eye_row={'long':8,'ponytail':8,'spiky':7,'buzz':7,'mullet':8}[kind]
        x0={'long':9,'ponytail':9,'spiky':8,'buzz':8,'mullet':8}[kind]
        for x in range(x0,x0+6):
            if out[eye_row,x,3]>0: out[eye_row,x,:3]=INK
        out[eye_row-1,x0+1:x0+5,:3]=np.where(out[eye_row-1,x0+1:x0+5,3:]>0,INK,out[eye_row-1,x0+1:x0+5,:3])
    eye={'long':(8,8),'ponytail':(8,8),'spiky':(9,7),'buzz':(9,7),'mullet':(9,7)}[kind]
    return Image.fromarray(np.clip(out,0,255).astype(np.uint8)), eye


ROSTER={'teo':('long',False),'laia':('ponytail',False),'pau':('spiky',False),'riba':('buzz',False),
        'laura':('long',False),'bep':('mullet',False),'aina':('long',False),'pol':('buzz',False),
        'marta':('long',False),'bruce':('spiky',True),'jess':('long',True)}
