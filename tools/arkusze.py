#!/usr/bin/env python3
"""Z portretów mp/<id>.webp robi pliki dla gry p/<id>.webp (220x274) i zapisuje foto.js: autorów zdjęć.
usage: python3 arkusze.py <folder gry> <lista.json> <zdjecia.json> <wynik portrety.json> <leg_foto.json>"""
import sys,json,os
from PIL import Image
P,lst,zd,wy,lg=sys.argv[1:6];L=json.load(open(lst));Z=json.load(open(zd));R=json.load(open(wy));W,H=220,274
L.sort(key=lambda c:(c['c'],c['ph']));F={};os.makedirs(P+'/p',exist_ok=True)
for c in L:
    k=str(c['id']);Image.open(f'{P}/mp/{k}.webp').convert('RGBA').resize((W,H),Image.LANCZOS).save(f'{P}/p/{k}.webp',quality=84,method=6,alpha_quality=85)
    if R[k]['z']=='commons':F[k]=[(Z[k]['aut'] or 'Wikimedia Commons').replace('&amp;','&').strip(),Z[k]['lic'],Z[k]['strona']]
F.update({k:[v[0].replace('&amp;','&'),*v[1:]] for k,v in json.load(open(lg)).items()})
open(P+'/foto.js','w').write('window.FOTO='+json.dumps(F,ensure_ascii=False)+';\n')
