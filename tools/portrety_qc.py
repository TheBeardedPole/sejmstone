#!/usr/bin/env python3
"""Arkusze kontrolne wycięć: każdy portret na jaskrawym i na ciemnym tle, z numerem posła.
usage: python3 portrety_qc.py <katalog mp> <katalog wynik> [ile na arkusz=24]"""
import sys,os
from PIL import Image,ImageDraw
src,out=sys.argv[1:3];N=int(sys.argv[3]) if len(sys.argv)>3 else 24;os.makedirs(out,exist_ok=True)
ids=sorted((f[:-5] for f in os.listdir(src) if f.endswith('.webp')),key=int);W,H,C=264,329,6
for a in range(0,len(ids),N):
    part=ids[a:a+N];rows=-(-len(part)//C);o=Image.new('RGB',(W*C*2+20,(H+22)*rows),(255,255,255));d=ImageDraw.Draw(o)
    for j,k in enumerate(part):
        im=Image.open(f'{src}/{k}.webp').convert('RGBA');x,y=j%C*W,j//C*(H+22)
        for dx,bg in((0,(235,50,205)),(W*C+20,(22,15,11))):
            o.paste(Image.new('RGB',(W,H),bg),(x+dx,y+22));o.paste(im,(x+dx,y+22),im);d.text((x+dx+6,y+5),'id '+k,fill=(0,0,0))
    o.save(f'{out}/qc-{a//N:02d}.png')
print(len(ids),'portretów,',-(-len(ids)//N),'arkuszy')
