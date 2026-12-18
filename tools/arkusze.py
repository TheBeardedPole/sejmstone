#!/usr/bin/env python3
"""Skleja portrety mp/<id>.webp w arkusze portrety-<n>.webp (8x6, klubami) i zapisuje foto.js: kolejność kafli i autorów zdjęć.
usage: python3 arkusze.py <folder gry> <lista.json> <zdjecia.json> <wynik portrety.json> <leg_foto.json>"""
import sys,json
from PIL import Image
P,lst,zd,wy,lg=sys.argv[1:6];L=json.load(open(lst));Z=json.load(open(zd));R=json.load(open(wy));W,H=220,274;C,N=8,48
L.sort(key=lambda c:(c['c'],c['ph']));K={};F={}
for a in range(0,len(L),N):
    im=Image.new('RGBA',(W*C,H*(N//C)),(0,0,0,0))
    for j,c in enumerate(L[a:a+N]):
        k=str(c['id']);im.paste(Image.open(f'{P}/mp/{k}.webp').convert('RGBA').resize((W,H),Image.LANCZOS),(j%C*W,j//C*H));K[k]=a+j
        if R[k]['z']=='commons':F[k]=[(Z[k]['aut'] or 'Wikimedia Commons').replace('&amp;','&').strip(),Z[k]['lic'],Z[k]['strona']]
    im.save(f'{P}/portrety-{a//N}.webp',quality=84,method=5,alpha_quality=85)
F.update({k:[v[0].replace('&amp;','&'),*v[1:]] for k,v in json.load(open(lg)).items()})
open(P+'/foto.js','w').write('window.KAFLE='+json.dumps(K,separators=(',',':'))+';\nwindow.FOTO='+json.dumps(F,ensure_ascii=False)+';\n')
