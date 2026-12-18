#!/usr/bin/env python3
"""Zdejmuje jasną obwódkę po wycięciu: przy krawędzi ścisza piksele w kolorze tła oryginalnego zdjęcia.
usage: python3 obwodki.py <mps.webp> <surowy mps-cut.webp> <wynik.webp>; potem materialy.py z wynikiem jako 2. argumentem"""
import sys
import numpy as np
from PIL import Image,ImageFilter
O=Image.open(sys.argv[1]).convert('RGB');C=Image.open(sys.argv[2]).convert('RGBA')
if O.size!=C.size:O=O.resize(C.size,Image.LANCZOS)
c,ro=24,20;w,h=C.width//c,C.height//ro;out=Image.new('RGBA',C.size,(0,0,0,0));n=0
for k in range(c*ro):
    x,y=k%c*w,k//c*h;b=(x,y,x+w,y+h);t=C.crop(b);al=t.getchannel('A')
    if not al.getbbox():continue
    a=np.asarray(al,float);o=np.asarray(O.crop(b),float);bg=o[a<8]
    if len(bg)>60:
        yy,xx=np.nonzero(a<8);M=np.c_[np.ones(len(yy)),yy/h,xx/w];cf=np.linalg.lstsq(M,bg,rcond=None)[0]  # tło bywa z przejściem: płaszczyzna
        Y,X=np.mgrid[0:h,0:w];B=np.clip(cf[0]+cf[1]*(Y/h)[...,None]+cf[2]*(X/w)[...,None],0,255)
        d=np.sqrt(((o-B)**2).sum(-1));pad=Image.new('L',(w+30,h+30),0);pad.paste(al,(15,0));pad.paste(al.crop((0,h-1,w,h)).resize((w,30)),(15,h))
        inn=np.asarray(pad.filter(ImageFilter.MinFilter(13)).filter(ImageFilter.GaussianBlur(2)).crop((15,0,15+w,h)),float)/255
        keep=np.clip((d-16)/40,0,1)
        lum=o@np.array([.3,.59,.11]);tl=B@np.array([.3,.59,.11]);L=np.where(a>200,lum,255).astype('uint8')
        sm=np.asarray(Image.fromarray(L).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.MinFilter(11)).filter(ImageFilter.GaussianBlur(1.5)),float)
        wl=np.clip((78-sm)/22,0,1)*np.clip((tl-120)/30,0,1)*np.clip((.60-Y/h)/.08,0,1)  # tylko jasna obwódka przy ciemnych włosach
        skora=(o[...,0]-o[...,2]>26)&(o[...,0]>95);wl=np.where(skora,0,wl)
        m=np.maximum(1-wl*(1-keep),inn);na=a*m;n+=int((a-na).sum()/255>250)
        t.putalpha(Image.fromarray(na.astype('uint8')).filter(ImageFilter.GaussianBlur(.5)))
    out.paste(t,(x,y))
out.save(sys.argv[3],lossless=True);print('mocniej poprawione:',n)
