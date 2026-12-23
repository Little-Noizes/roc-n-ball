import sys, numpy as np, math
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import render
from PIL import Image, ImageDraw, ImageFont
R='/home/claude/RocNBall'
def base_match():
    fr=Image.open('/tmp/r4_4/f00000120.png').convert('RGB')
    bg=Image.open(f'{R}/assets/backgrounds/concept/barceloneta.png').convert('RGB').crop((16,0,336,240))
    fr.paste(bg.crop((0,21,320,60)),(0,21))
    d=ImageDraw.Draw(fr); d.rectangle([0,0,319,20],fill=(10,12,34)); d.line([0,20,319,20],fill=(255,206,80))
    return fr
def base_title():
    im=Image.new('RGB',(320,240),(16,20,60)); d=ImageDraw.Draw(im)
    for a in range(0,360,20):
        d.polygon([(160,92),(160+400*math.cos(math.radians(a)),92+400*math.sin(math.radians(a))),(160+400*math.cos(math.radians(a+9)),92+400*math.sin(math.radians(a+9)))],fill=(26,34,92))
    return im
def put(img,t,x,y,align='l'):
    if align=='c': x=x-t.width//2
    elif align=='r': x=x-t.width
    img.paste(t,(int(x),int(y)),t)
STYLES={
 'A':dict(name='A · MARCADOR (scoreboard)',hud=dict(),score=dict(scale=2,face=(255,214,80)),label=dict(),
          banner=dict(scale=2,face=(255,255,255),outline=(16,10,28),shadow=(200,30,40)),
          title=dict(scale=4,face=(255,214,80),shadow=(200,30,40),shadow_off=1),menu=dict(scale=2),menu_sel=dict(scale=2,face=(255,214,80))),
 'B':dict(name='B · ESPORTIVA (sporty italic)',hud=dict(italic=True),score=dict(scale=2,italic=True,bands=[(255,255,255)]*3+[(170,210,255)]*2+[(110,160,240)]*2),label=dict(italic=True),
          banner=dict(scale=2,italic=True,bands=[(255,240,120)]*3+[(255,190,60)]*2+[(255,130,30)]*2,shadow=(20,24,80)),
          title=dict(scale=4,italic=True,bands=[(255,255,255)]*2+[(255,236,120)]*2+[(255,170,50)]*3,shadow=(200,30,40)),
          menu=dict(scale=2,italic=True),menu_sel=dict(scale=2,italic=True,face=(255,214,80))),
 'C':dict(name='C · POSTA DE SOL (sunset bands)',hud=dict(),score=dict(scale=2,bands=[(255,246,150),(255,226,90),(255,190,60),(255,150,50),(255,110,60),(240,70,90),(200,50,120)],outline=(40,10,50)),
          label=dict(bands=[(255,255,255)]*4+[(255,200,120)]*3),
          banner=dict(scale=2,bands=[(255,246,150),(255,226,90),(255,190,60),(255,150,50),(255,110,60),(240,70,90),(200,50,120)],outline=(40,10,50),highlight=(255,255,255)),
          title=dict(scale=4,bands=[(255,246,150),(255,226,90),(255,190,60),(255,150,50),(255,110,60),(240,70,90),(200,50,120)],outline=(40,10,50),shadow=(20,10,40),highlight=(255,255,255)),
          menu=dict(scale=2),menu_sel=dict(scale=2,bands=[(255,246,150),(255,226,90),(255,190,60),(255,150,50),(255,110,60),(240,70,90),(200,50,120)],outline=(40,10,50))),
 'D':dict(name='D · PLATJA (rounded beach)',hud=dict(rounded=True,face=(255,244,214),outline=(70,36,20)),score=dict(scale=2,rounded=True,bands=[(255,244,214)]*4+[(255,180,90)]*3,outline=(70,36,20)),
          label=dict(rounded=True,face=(255,244,214),outline=(70,36,20)),
          banner=dict(scale=2,rounded=True,bands=[(255,244,214)]*4+[(255,180,90)]*3,outline=(70,36,20),shadow=(30,90,170)),
          title=dict(scale=4,rounded=True,bands=[(255,250,230)]*3+[(255,200,110)]*2+[(240,140,60)]*2,outline=(70,36,20),shadow=(30,90,170)),
          menu=dict(scale=2,rounded=True,face=(255,244,214),outline=(70,36,20)),menu_sel=dict(scale=2,rounded=True,face=(255,200,110),outline=(70,36,20))),
}
def mock(st):
    s=STYLES[st]
    m=base_match()
    put(m,render('ROC + TEO',**s['hud']),4,6)
    put(m,render('POL + MARTA',**s['hud']),316,6,'r')
    put(m,render('03 - 01',**s['score']),160,-2,'c')
    put(m,render('PLATJA DE LA BARCELONETA',**s['label']),4,23)
    put(m,render('QUATRE TOCS!',**s['banner']),160,70,'c')
    t=base_title()
    put(t,render("ROC N' BALL",**s['title']),160,50,'c')
    put(t,render('> TORNEIG',**s['menu_sel']),160,118,'c')
    put(t,render('CONTROLS',**s['menu']),160,144,'c')
    put(t,render('CRÈDITS',**s['menu']),160,170,'c')
    put(t,render('PREM ENTER',**s['hud']),160,206,'c')
    put(t,render('1987',**s['hud']),160,224,'c')
    return m,t
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
rows=[]
cur=Image.open('/tmp/r4_4/f00000120.png').convert('RGB').crop((0,0,320,60))
for st in 'ABCD':
    m,t=mock(st)
    row=Image.new('RGB',(1300,520),(14,14,22)); d=ImageDraw.Draw(row); d.text((10,8),STYLES[st]['name'],font=F,fill=(240,240,245))
    row.paste(m.resize((640,480),Image.NEAREST),(0,36)); row.paste(t.resize((640,480),Image.NEAREST),(660,36)); rows.append(row)
head=Image.new('RGB',(1300,170),(14,14,22)); d=ImageDraw.Draw(head); d.text((10,8),'NOW · the current lettering, for comparison',font=F,fill=(240,240,245))
head.paste(cur.resize((640,120),Image.NEAREST),(0,40))
sheet=Image.new('RGB',(1300,170+520*4),(14,14,22)); sheet.paste(head,(0,0))
for i,r in enumerate(rows): sheet.paste(r,(0,170+i*520))
sheet.save('/home/claude/out/RocNBall-font-directions.png'); print(sheet.size)
