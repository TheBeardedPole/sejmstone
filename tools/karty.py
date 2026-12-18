#!/usr/bin/env python3
"""Materiały kart rysowane od zera: tło sali w szarościach (barwi je CSS), papier, szczotkowany metal, ziarno.
usage: python3 karty.py <folder gry>"""
import sys,math
import numpy as np
from PIL import Image,ImageFilter
out=sys.argv[1];R=np.random.default_rng(1791)
def szum(h,w,sy,sx):
    f=np.fft.fft2(R.random((h,w)));y=np.fft.fftfreq(h)[:,None]*sy;x=np.fft.fftfreq(w)[None]*sx
    g=np.real(np.fft.ifft2(f*np.exp(-2*math.pi**2*(x*x+y*y))));g-=g.min();return g/g.max()
def zapis(a,n,q=84):Image.fromarray(np.clip(a,0,255).astype('uint8')).save(f'{out}/{n}',quality=q,method=6)
# tło: łuki ław za posłem, snop światła z góry, pociągnięcia pędzla; 128 = bez zmian koloru
H,W=440,380;Y,X=np.mgrid[0:H,0:W].astype(float)
pedz=szum(H,W,3,26)*.6+szum(H,W,22,5)*.4
wx=X+(pedz-.5)*16;wy=Y+(pedz-.5)*14
r=np.hypot((wx-W/2)/1.5,wy-H*1.02);ph=(r%58)/58
law=np.where(ph<.12,30,np.where(ph<.24,-30,np.where(ph<.6,-9,3)))*np.clip((r-60)/120,0,1)
th=np.degrees(np.arctan2(H*1.02-wy,(wx-W/2)/1.5));seg=(np.abs(th)%34)<1.6;law=np.where(seg,law*.2,law)
L=118+law*np.clip((Y-60)/190,.12,.8)
d=np.abs((X-W*.5)-(Y+90)*.0);sw=np.exp(-((X-W*.5)/(70+Y*.42))**2)*np.clip(1.15-Y/H,0,1);L+=92*sw
for a,s,m in((-.42,24,26),(.36,30,24),(.08,18,16)):L+=m*np.exp(-(((X-W/2)-a*(Y+60))/(s+Y*.1))**2)*np.clip(1-Y/(H*.9),0,1)
L+=(pedz-.5)*54;v=np.hypot((X-W/2)/(W*.62),(Y-H*.4)/(H*.66));L-=92*np.clip(v-.5,0,1.2)**1.3
t=np.clip(L,8,246)[...,None]/255
zapis(np.concatenate([t**.94,t**1.0,t**1.1],-1)*255,'m-tlo.webp',80)
# papier druku sejmowego: ciepły, z przybrudzonym brzegiem
H,W=360,380;Y,X=np.mgrid[0:H,0:W].astype(float);n=szum(H,W,40,50)*.5+szum(H,W,6,9)*.3+szum(H,W,.8,2.4)*.2
e=np.minimum.reduce([X,W-1-X,H-1-Y,Y+40])+(szum(H,W,12,12)-.5)*46;b=np.clip(1-e/58,0,1)**1.6
p=np.array([247,236,208.])*(.9+.15*n[...,None]);p=p*(1-b[...,None]*.62)+np.array([126,78,36.])*b[...,None]*.62
zapis(p,'m-papier.webp',82)
# szczotkowany metal w szarościach, z miękkim odbiciem
H,W=356,380;Y,X=np.mgrid[0:H,0:W].astype(float);s=szum(H,W,.7,60);u=(X/W*.55+Y/H*.9)
o=sum(a*np.exp(-((u-c)/w)**2) for c,w,a in((.16,.1,74),(.62,.16,62),(1.22,.12,66)));m=96+o+(s-.5)*70
zapis(np.repeat(m[...,None],3,-1),'m-metal.webp',80)
# ziarno na zdjęcia
g=128+R.normal(0,30,(160,160))+(szum(160,160,1.4,1.4)-.5)*70;zapis(np.repeat(g[...,None],3,-1),'m-ziarno.webp',70)
