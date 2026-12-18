#!/usr/bin/env python3
"""Znaczki klubowe (zn-*.webp) z logotypów Sejmu (api.sejm.gov.pl/sejm/term10/clubs/<id>/logo).
usage: python3 loga.py <folder z <id>.img> <PiS.png> <folder gry>"""
import sys
from PIL import Image,ImageDraw,ImageChops
src,pis,out=sys.argv[1:4]
L=Image.LANCZOS
def op(k,box=None):
    im=Image.open(pis if k=='PiS' else f'{src}/{k}.img');im.seek(0);im=im.convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im);im=bg.convert('RGB')
    if box:w,h=im.size;im=im.crop([int(a*b) for a,b in zip(box,(w,h,w,h))])
    s=360/max(im.size);return im.resize((int(im.width*s),int(im.height*s)),L)
def lo(im):r,g,b=im.split();return ImageChops.darker(ImageChops.darker(r,g),b)
curve=lambda a,x,y:a.point(lambda v:max(0,min(255,int((v-x)*255/(y-x)))))
def mono(im,inv,x=60,y=190,col='white'):
    a=curve(lo(im) if inv else ImageChops.invert(lo(im)),x,y);o=Image.new('RGBA',im.size,col);o.putalpha(a);return o
def kolor(im,x=25,y=90):o=im.convert('RGBA');o.putalpha(curve(ImageChops.invert(lo(im)),x,y));return o
def zalew(im,gora=False):
    m=im.convert('RGB')
    for p in((0,m.height-1),(m.width-1,m.height-1))+(((0,0),(m.width-1,0)) if gora else ()):ImageDraw.floodfill(m,p,(255,0,255),thresh=45)
    r,g,b=m.split();T=lambda c,v:c.point(lambda x:255 if x==v else 0);a=ImageChops.invert(ImageChops.darker(ImageChops.darker(T(r,255),T(g,0)),T(b,255)));o=im.convert('RGBA');o.putalpha(a);return o
def rp():
    o=Image.new('RGBA',(340,300),0);d=ImageDraw.Draw(o);d.polygon([(0,300),(340,0),(340,150)],fill=(255,255,255,255));d.polygon([(20,300),(340,165),(340,300)],fill=(214,33,52,255));return o
K={'KO':('#ee6c1c',mono(op('KO'),0)),'PiS':('#1f4fae',mono(op('PiS'),0,90,200)),'RozwojPlus':('#0f7a58',rp()),
'Polska2050':('#f0b400',mono(op('Polska2050',(0,0,1,.78)),1,120,230)),'PSL-TD':('#1f9a3c',mono(op('PSL-TD',(0,.14,.32,.47)),0)),
'Lewica':('#b3124f',mono(op('Lewica',(.08,.3,.93,.66)),1,110,220)),'Razem':('#7d0c50',mono(op('Razem',(.1,.35,.9,.64)),1,80,200)),
'Konfederacja':('#b7aef6',kolor(op('Konfederacja',(0,0,1,.83)))),'Konfederacja_KP':('#d9a92e',zalew(op('Konfederacja_KP'))),
'Centrum':('#cfe4ff',kolor(op('Centrum',(.18,0,.92,.64)))),'Demokracja':('#bcdbe8',zalew(op('Demokracja',(.24,.06,.78,.535)),True))}
for k,(c,g) in K.items():
    g=g.crop(g.getbbox());pass
    b=Image.new('RGBA',(120,120),c);s=min(92/g.width,78/g.height);m=g.resize((int(g.width*s),int(g.height*s)),L);b.alpha_composite(m,((120-m.width)//2,(120-m.height)//2));b.convert('RGB').save(f'{out}/zn-{k}.webp',quality=86,method=6)
