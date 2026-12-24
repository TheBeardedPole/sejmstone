#!/usr/bin/env python3
"""Z portretów mp/<id>.webp robi pliki dla gry p/<id>.webp (220x274) i zapisuje foto.js: autorów zdjęć.
usage: python3 arkusze.py <folder gry> <lista.json> <zdjecia.json> <wynik portrety.json> <leg_foto.json> [id ...]
z podanymi id przerabia tylko te portrety, a foto.js zostawia. Pole "karta" w portrety-kadr.json podnosi (gora) i zmniejsza (skala)
portret w kaflu, żeby tabliczka z nazwiskiem nie zasłaniała ust; ułamki wysokości kafla."""
import sys,json,os
from PIL import Image
P,lst,zd,wy,lg=sys.argv[1:6];TYLKO=set(sys.argv[6:]);L=json.load(open(lst));Z=json.load(open(zd));R=json.load(open(wy));W,H=220,274
L.sort(key=lambda c:(c['c'],c['ph']));F={};os.makedirs(P+'/p',exist_ok=True)
KADR=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'portrety-kadr.json')))
def karta(im,k):
    g=KADR.get(k,{}).get('karta')
    if not g:return im
    s=g.get('skala',1);w,h=im.size;m=im.convert('RGBa').resize((round(w*s),round(h*s)),Image.LANCZOS) if s!=1 else im.convert('RGBa')
    o=Image.new('RGBa',(w,h));o.paste(m,((w-m.width)//2,-round(g.get('gora',0)*h)));return o.convert('RGBA')
for c in L:
    k=str(c['id'])
    if TYLKO and k not in TYLKO:continue
    karta(Image.open(f'{P}/mp/{k}.webp').convert('RGBA'),k).resize((W,H),Image.LANCZOS).save(f'{P}/p/{k}.webp',quality=84,method=6,alpha_quality=85)
    if R[k]['z']=='commons':F[k]=[(Z[k]['aut'] or 'Wikimedia Commons').replace('&amp;','&').strip(),Z[k]['lic'],Z[k]['strona']]
if TYLKO:sys.exit()
F.update({k:[v[0].replace('&amp;','&'),*v[1:]] for k,v in json.load(open(lg)).items()})
open(P+'/foto.js','w').write('window.FOTO='+json.dumps(F,ensure_ascii=False)+';\n')
