#!/usr/bin/env python3
"""Plakat karty Karaluchy, Niesporczaki: karaluch Razem na jasnym kole, rój sylwetek dookoła. usage: karaluch_plakat.py <folder gry>"""
import sys,math,random
from PIL import Image,ImageDraw,ImageFilter,ImageOps
out=sys.argv[1];W,H=600,750;X=2
k=Image.open(f'{out}/karaluch.webp').convert('RGBA')
bg=Image.new('RGB',(W*X,H*X));d=ImageDraw.Draw(bg)
for y in range(H*X):
    t=y/(H*X);d.line((0,y,W*X,y),fill=tuple(int(a+(b-a)*t) for a,b in zip((150,22,98),(36,4,24))))
ov=Image.new('RGBA',(W*X,H*X),(0,0,0,0));o=ImageDraw.Draw(ov);cx,cy=300*X,300*X
for i in range(18):
    a=math.radians(i*20+6);o.polygon([(cx,cy),(cx+1500*math.cos(a-.07),cy+1500*math.sin(a-.07)),(cx+1500*math.cos(a+.07),cy+1500*math.sin(a+.07))],fill=(255,214,236,26))
bg=bg.convert('RGBA');bg.alpha_composite(ov)
# rój: sylwetki w kolorze kremowym, różne rozmiary i kąty, idą ku środkowi
syl=Image.new('RGBA',k.size,(255,236,214,255));syl.putalpha(k.getchannel('A'))
r=random.Random(12)
for n in range(26):
    a=r.uniform(0,6.283);dist=r.uniform(300,520);x,y=300+dist*math.cos(a)*.95,330+dist*math.sin(a)*1.1
    if 150<x<450 and 120<y<470:continue
    sz=r.randint(70,150);t=syl.resize((sz*X,int(sz*X*k.height/k.width)),Image.LANCZOS).rotate(-math.degrees(a)+200+r.uniform(-25,25),expand=True,resample=Image.BICUBIC)
    t.putalpha(t.getchannel('A').point(lambda v:v*r.choice((70,110,150))//255));bg.alpha_composite(t,(int(x*X-t.width/2),int(y*X-t.height/2)))
# niesporczaki: fasolka z ośmioma nóżkami
def nies(x,y,s,a,al):
    im=Image.new('RGBA',(200,140),(0,0,0,0));q=ImageDraw.Draw(im);c=(255,236,214,al)
    for i in range(4):q.rounded_rectangle((36+i*34,84,52+i*34,122),radius=8,fill=c);q.line((38+i*34,124,34+i*34,134),fill=c,width=4);q.line((50+i*34,124,54+i*34,134),fill=c,width=4)
    q.rounded_rectangle((18,34,182,100),radius=34,fill=c);q.ellipse((150,40,196,86),fill=c)
    for i in range(1,5):q.line((30+i*30,38,30+i*30,96),fill=(120,20,80,al//2),width=4)
    im=im.resize((int(200*s),int(140*s)),Image.LANCZOS).rotate(a,expand=True,resample=Image.BICUBIC);bg.alpha_composite(im,(int(x*X-im.width/2),int(y*X-im.height/2)))
for x,y,s,a,al in((70,560,1.5,14,200),(520,590,1.9,-12,220),(300,650,1.3,4,170),(560,60,1.1,-30,130),(40,70,1.0,24,130)):nies(x,y,s,a,al)
# jasne koło i główny karaluch
gl=Image.new('RGBA',(W*X,H*X),(0,0,0,0));g=ImageDraw.Draw(gl);g.ellipse((cx-250*X,cy-250*X,cx+250*X,cy+250*X),fill=(255,222,240,90));bg.alpha_composite(gl.filter(ImageFilter.GaussianBlur(40)))
g=ImageDraw.Draw(bg);g.ellipse((cx-214*X,cy-214*X,cx+214*X,cy+214*X),fill=(253,242,222,255),outline=(92,10,59,255),width=7*X);g.ellipse((cx-196*X,cy-196*X,cx+196*X,cy+196*X),outline=(206,150,180,255),width=2*X)
m=k.resize((int(470*X),int(470*X*k.height/k.width)),Image.LANCZOS).rotate(6,expand=True,resample=Image.BICUBIC)
sh=Image.new('RGBA',bg.size,(0,0,0,0));s2=Image.new('RGBA',m.size,(40,0,24,255));s2.putalpha(m.getchannel('A').point(lambda v:v*110//255));sh.alpha_composite(s2,(cx-m.width//2+14*X,cy-m.height//2+18*X));bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
bg.alpha_composite(m,(cx-m.width//2,cy-m.height//2))
bg.convert('RGB').resize((W,H),Image.LANCZOS).save(f'{out}/leg-karaluch.webp',quality=88,method=6)
