#!/usr/bin/env python3
"""Materiały sali plenarnej rysowane od zera (kolory ze zdjęć sali): mahon, piaskowiec, posadzka z ławami.
Plus cień i czystsze krawędzie wyciętych posłów. usage: python3 materialy.py <folder gry> [surowy mps-cut.webp]"""
import sys,math
import numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageChops
out=sys.argv[1];R=np.random.default_rng(1918)
def szum(h,w,sy,sx):
    a=R.random((h,w));f=np.fft.fft2(a);y=np.fft.fftfreq(h)[:,None]*sy;x=np.fft.fftfreq(w)[None]*sx
    g=np.real(np.fft.ifft2(f*np.exp(-2*(math.pi**2)*(x*x+y*y))));g-=g.min();return g/g.max()
def kolor(t,stops):
    t=np.clip(t,0,1);xs=[s[0] for s in stops];return np.stack([np.interp(t,xs,[s[1][c] for s in stops]) for c in range(3)],-1)
def zapis(a,n,q=82):Image.fromarray(np.clip(a,0,255).astype('uint8')).save(f'{out}/{n}',quality=q,method=6)
def mahon(h,w):
    n=szum(h,w,9,150);y=np.arange(h)[:,None]/h
    sl=.5+.5*np.sin(2*math.pi*(y*6+n*5));wl=szum(h,w,.8,55);por=szum(h,w,.5,14)
    t=.45*sl+.35*wl+.2*n;a=kolor(t,[(0,(44,15,9)),(.45,(84,32,19)),(.8,(116,50,29)),(1,(142,68,40))]);return a*(.86+.28*por[...,None])
zapis(mahon(360,900),'m-mahon.webp')
def piask(h,w):
    a=kolor(.5*szum(h,w,30,60)+.3*szum(h,w,5,9)+.2*szum(h,w,1,1),[(0,(150,112,92)),(.5,(190,150,126)),(1,(221,188,163))]);bh,bw=h//4,w//4
    for r in range(4):
        for k in range(4):
            x0=(k*bw+(bw//2 if r%2 else 0));v=R.uniform(.9,1.07);tint=np.array([1,R.uniform(.97,1.01),R.uniform(.94,1.03)])*v
            xs=(np.arange(x0,x0+bw)%w);b=np.ix_(range(r*bh,r*bh+bh),xs);a[b]*=tint
            a[np.ix_(range(r*bh,r*bh+2),xs)]*=.66;a[np.ix_(range(r*bh+2,r*bh+3),xs)]*=1.1;a[np.ix_(range(r*bh,r*bh+bh),xs[:2])]*=.7
    return a
zapis(piask(640,1120),'m-piaskowiec.webp',78)
# posadzka: zielona wykładzina i koncentryczne ławy z zielonymi oparciami, przejścia promieniście od środka
W,H=1800,1150;Y,X=np.mgrid[0:H,0:W];cx,cy=W/2,H/2;dx=(X-cx)/1.42;dy=(Y-cy);r=np.hypot(dx,dy);th=np.degrees(np.arctan2(dy,dx))
dyw=kolor(.6*szum(H,W,1,1)+.4*szum(H,W,40,40),[(0,(20,74,62)),(.5,(30,96,80)),(1,(46,122,102))])
wood=np.tile(mahon(360,900),(4,2,1))[:H,:W]
P=96;R0=205;nr=np.floor((r-R0)/P);f=(r-R0-nr*P)*66/P;ring=(r>R0)
przej=np.zeros_like(r,bool)
for a in(0,180,52,-52,128,-128):
    d=np.abs((th-a+180)%360-180);przej|=(np.radians(d)*r<24)
law=ring&~przej
a=dyw.copy()
blat=law&(f<21);a[blat]=wood[blat]*1.02
kr=law&(f>=19)&(f<22);a[kr]=wood[kr]*1.75
cien=law&(f>=22)&(f<31);a[cien]*=.5
opar=law&(f>=36)&(f<52);seg=(np.radians(th)*(R0+nr*P+P*.6))%58;zi=kolor(.5+.5*np.sin((f-36)/16*math.pi),[(0,(8,58,42)),(1,(24,112,82))]);a[opar]=zi[opar];g=opar&(seg<4);a[g]=wood[g]*.75
dr=law&(f>=52)&(f<56);a[dr]=wood[dr]*.8
c2=law&(f>=56)&(f<63);a[c2]*=.62
sw=np.clip(1.42-r/1150,.8,1.3)[...,None];a=a*sw
im=Image.fromarray(np.clip(a,0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.3));im.save(f'{out}/m-sala.webp',quality=72,method=6)
if len(sys.argv)>2:
    s=Image.open(sys.argv[2]).convert('RGBA');c,ro=24,20;w,h=s.width//c,s.height//ro;o=Image.new('RGBA',s.size,(0,0,0,0))
    for k in range(c*ro):
        x,y=k%c*w,k//c*h;t=s.crop((x,y,x+w,y+h));al=t.getchannel('A')
        if not al.getbbox():continue
        big=Image.new('L',(w+40,h+40),0);big.paste(al,(20,20));big.paste(al.crop((0,h-2,w,h)).resize((w,22)),(20,h+18))
        sh=ImageChops.offset(big,5,3).filter(ImageFilter.GaussianBlur(8)).crop((20,20,20+w,20+h)).point(lambda v:int(v*.55))
        ed=al.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.6));t.putalpha(ed)
        cell=Image.new('RGBA',(w,h),(0,0,0,0));cell.putalpha(sh);cell.alpha_composite(t);o.paste(cell,(x,y))
    o.save(f'{out}/mps-cut.webp',quality=84,method=6,alpha_quality=85)
