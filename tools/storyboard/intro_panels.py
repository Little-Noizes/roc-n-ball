# Rough intro storyboard panels (23 Dec) from the stand-in backgrounds and sprites. Needs /tmp/r4_3/f00000180.png (a demo frame) for panel 12.
# Usage: python3 tools/storyboard/intro_panels.py  -> writes the panel sheet; see claude/RocNBall-Intro-Storyboard.md
import json, base64, re, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R='/home/claude/RocNBall'
FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
W,H=320,240
def font(s): return ImageFont.truetype(FB,s)
def bg(n): return Image.open(f'{R}/assets/backgrounds/concept/{n}.png').convert('RGB').crop((16,0,336,240))
def bgfull(n): return Image.open(f'{R}/assets/backgrounds/concept/{n}.png').convert('RGB')
def zoom(img,cx,cy,z):
    w,h=W//z,H//z; x0=int(min(max(cx-w//2,0),img.width-w)); y0=int(min(max(cy-h//2,0),img.height-h))
    return img.crop((x0,y0,x0+w,y0+h)).resize((W,H),Image.NEAREST)
def ramp_of(cid):
    t=open(f'{R}/data/characters/{cid}.tres').read(); r={}
    for k in ['hair','skin','kit','trim']:
        v=[float(x) for x in re.search(k+r'_ramp = PackedColorArray\(([^)]*)\)',t).group(1).split(',')]
        r[k]=[tuple(int(round(v[i+j]*255)) for j in range(3)) for i in range(0,len(v),4)]
    m=re.search(r'sprite_set = "(\w+)"',t); return r,m.group(1)
KITS={'navy':None,'orange':[(255,168,72),(236,116,28),(150,66,12)],'yellow':[(255,230,96),(240,190,30),(168,118,10)],
      'green':[(110,210,110),(44,156,64),(18,92,38)],'red':[(236,86,70),(196,42,38),(118,20,22)],'pink':[(255,130,215),(250,64,175),(170,20,115)]}
def sprite(cid,frame,kit='navy',shades=False,flip=False,sil=None):
    r,sset=ramp_of(cid)
    if KITS[kit]: r['kit']=KITS[kit]
    d=json.load(open(f'{R}/data/sprites/{sset}{"_shades" if shades else ""}.json')); L=d['labels']; fr=d['frames'][frame]
    a=np.frombuffer(base64.b64decode(fr['data']),np.uint8).reshape(fr['h'],fr['w'])
    lut=np.zeros((256,4),np.uint8)
    for j,l in enumerate(L):
        c=l.rstrip('0123'); lut[j,:3]=(26,16,16) if c=='ink' else r[c][int(l[-1])]; lut[j,3]=255
    if sil: lut[:len(L),:3]=sil
    im=Image.fromarray(lut[a],'RGBA'); ax,ay=fr['ax'],fr['ay']
    if flip: im=im.transpose(Image.FLIP_LEFT_RIGHT); ax=fr['w']-1-ax
    return im,ax,ay
def put(img,spr,fx,fy,s):
    im,ax,ay=spr; big=im.resize((im.width*s,im.height*s),Image.NEAREST)
    img.paste(big,(int(fx-ax*s),int(fy-(ay+1)*s)),big)
def text(img,t,xy,size,col=(255,255,255),anchor='mm'):
    d=ImageDraw.Draw(img); f=font(size)
    for dx in (-2,-1,0,1,2):
        for dy in (-2,-1,0,1,2):
            if dx or dy: d.text((xy[0]+dx,xy[1]+dy),t,font=f,fill=(10,8,20),anchor=anchor)
    d.text(xy,t,font=f,fill=col,anchor=anchor)
def ball(img,x,y,r=5,col=(251,246,230)):
    d=ImageDraw.Draw(img); d.ellipse([x-r-1,y-r-1,x+r+1,y+r+1],fill=(20,16,16)); d.ellipse([x-r,y-r,x+r,y+r],fill=col)
def lines(img,x0,y0,dx,dy,n=5,col=(255,255,255)):
    d=ImageDraw.Draw(img)
    for i in range(n): d.line([x0,y0+i*7,x0+dx,y0+i*7+dy],fill=col,width=2)
P=[]
# 1
im=Image.new('RGB',(W,H),(6,6,14)); text(im,'ESTIU DE 1987',(160,120),26,(255,214,90)); P.append(im)
# 2
im=zoom(bgfull('puiggros'),150,70,2); text(im,'PUIGGRÒS, LES GARRIGUES',(160,214),16); P.append(im)
# 3
im=zoom(bgfull('puiggros'),120,160,3); put(im,sprite('teo','idle'),205,236,3); put(im,sprite('roc','idle'),120,240,4)
ball(im,250,60,7); text(im,'ROC',(120,30),20,(255,236,112)); text(im,'TEO',(210,60),16,(200,170,140)); P.append(im)
# 4
im=zoom(bgfull('puiggros'),176,40,2); put(im,sprite('roc','spike'),150,250,4); ball(im,236,52,8); lines(im,245,40,40,-6,4); P.append(im)
# 5
im=zoom(bgfull('masnou'),190,100,2); ball(im,120,150,8,(255,79,163)); lines(im,60,140,40,6,3,(255,190,220))
put(im,sprite('riba','ready','yellow',flip=True),240,236,2); put(im,sprite('laura','idle','yellow',flip=True),290,236,2)
text(im,'EL MASNOU',(110,214),18); P.append(im)
# 6
im=zoom(bgfull('menorca'),280,95,2); put(im,sprite('bep','dive','green',flip=True),205,236,3)
ImageDraw.Draw(im).ellipse([150,214,230,236],fill=(240,214,160)); put(im,sprite('bep','dive','green',flip=True),205,236,3)
ball(im,120,206,8); text(im,'MENORCA',(80,30),18); P.append(im)
# 7
im=zoom(bgfull('barceloneta'),70,85,2); put(im,sprite('pol','spike','red',flip=True),250,240,3); ball(im,170,70,8)
text(im,'LA BARCELONETA',(110,214),16); P.append(im)
# 8 map
im=Image.new('RGB',(W,H),(24,70,140)); d=ImageDraw.Draw(im)
land=[(0,0),(320,0),(320,30),(250,60),(215,95),(185,120),(150,150),(120,175),(70,200),(0,215)]
d.polygon(land,fill=(214,176,112),outline=(120,80,40)); d.polygon([(250,150),(290,140),(300,152),(262,162)],fill=(214,176,112),outline=(120,80,40))
pts=[(110,80,'PUIGGRÒS'),(190,112,'EL MASNOU'),(275,150,'MENORCA'),(160,138,'BARCELONETA')]
path=[(110,80),(190,112),(275,150),(160,138),(110,215),(60,236)]
for i in range(len(path)-1):
    (x0,y0),(x1,y1)=path[i],path[i+1]
    for k in range(0,10,2): d.line([x0+(x1-x0)*k/10,y0+(y1-y0)*k/10,x0+(x1-x0)*(k+1)/10,y0+(y1-y0)*(k+1)/10],fill=(255,255,255),width=2)
for x,y,n in pts:
    d.ellipse([x-5,y-5,x+5,y+5],fill=(220,30,30),outline=(255,255,255)); text(im,n,(x,y-13),10)
text(im,'?',(70,222),26,(255,214,90)); text(im,'I DESPRÉS...?',(200,214),16); P.append(im)
# 9
im=bgfull('melbourne').crop((0,0,320,240)); im=Image.eval(im,lambda v:int(v*0.22)); im=Image.blend(im,Image.new('RGB',(W,H),(30,0,40)),0.3)
for cid,x in [('bruce',120),('jess',200)]:
    put(im,sprite(cid,'idle','pink',True,True,sil=(6,4,10)),x,236,3)
    d=ImageDraw.Draw(im); gx=x-6; d.line([gx-10,104,gx+10,104],fill=(255,255,255),width=2); d.line([gx,94,gx,114],fill=(255,255,255),width=2)
text(im,'FINAL SECRETA',(160,30),20,(255,130,215)); P.append(im)
# 10
im=zoom(bgfull('puiggros'),176,30,3); put(im,sprite('roc','jump_hit'),150,300,5); ball(im,250,55,10); lines(im,30,150,-25,0,5); P.append(im)
# 11
im=Image.new('RGB',(W,H),(16,20,60)); d=ImageDraw.Draw(im)
for a in range(0,360,20):
    import math; d.polygon([(160,110),(160+300*math.cos(math.radians(a)),110+300*math.sin(math.radians(a))),(160+300*math.cos(math.radians(a+9)),110+300*math.sin(math.radians(a+9)))],fill=(28,36,96))
text(im,"ROC N' BALL",(160,100),40,(255,214,90)); ball(im,112,58,10); text(im,'PREM ENTER',(160,170),16); text(im,'1987',(160,222),10,(180,180,200)); P.append(im)
# 12
im=Image.open('/tmp/r4_3/f00000180.png').convert('RGB'); text(im,'DEMO',(160,120),26,(255,255,255)); P.append(im)
caps=['1 · 0:00 · ESTIU DE 1987 on black','2 · 0:03 · Puiggròs: step zoom to the church','3 · 0:07 · Ball lands; Roc, then Teo','4 · 0:11 · Roc serves: whoosh, cut',
      '5 · 0:14 · El Masnou: train, pink ball','6 · 0:18 · Menorca: llaüt, a dive','7 · 0:22 · Barceloneta: blue hour, a spike','8 · 0:26 · Map: the route, then "?"',
      '9 · 0:30 · Final secreta: two shadows','10 · 0:34 · Roc jumps, slow zoom, smash','11 · 0:39 · Flash, logo, PREM ENTER','12 · after 20 s idle: demo match']
S=2; cw,ch=W*S//2*1, H*S//2*1
sheet=Image.new('RGB',(3*(W+12)+12,4*(H+34)+12),(18,18,26)); d=ImageDraw.Draw(sheet)
for i,(p,c) in enumerate(zip(P,caps)):
    x=12+(i%3)*(W+12); y=12+(i//3)*(H+34)
    sheet.paste(p,(x,y)); d.text((x,y+H+6),c,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13),fill=(235,235,240))
sheet.save('/home/claude/out/RocNBall-intro-storyboard-panels.png'); print(sheet.size)
