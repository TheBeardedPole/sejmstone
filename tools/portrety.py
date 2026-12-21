#!/usr/bin/env python3
"""Portrety posłów: zdjęcie z Wikimedia Commons (twarz porównana z oficjalnym zdjęciem z Sejmu, inna osoba odpada)
albo zdjęcie z API Sejmu; jednakowy kadr, tło wycięte modelem BiRefNet (portrait), kolory krawędzi oczyszczone z tła.
usage: python3 portrety.py <zdjecia.json> <katalog org> <katalog sejm> <mps.webp> <lista.json> <modele> <wynik> [id ...]
  org/<id>   zdjęcia z Commons (url w zdjecia.json), sejm/<id> zdjęcia z api.sejm.gov.pl/sejm/term10/MP/<id>/photo
  modele     face_detection_yunet_2023mar.onnx i face_recognition_sface_2021dec.onnx (opencv_zoo)
Potrzebne: rembg[cpu], opencv-python-headless, pymatting. Około 10 s na zdjęcie na CPU."""
import sys,json,os
import numpy as np,cv2
from PIL import Image,ImageOps
from rembg import new_session,remove
from pymatting import estimate_foreground_ml
zd,org,sej,mps,lst,mdl,out=sys.argv[1:8];os.makedirs(out,exist_ok=True)
Z=json.load(open(zd));L=json.load(open(lst));M=Image.open(mps).convert('RGB');w0,h0=M.width//24,M.height//20
det=cv2.FaceDetectorYN.create(mdl+'/face_detection_yunet_2023mar.onnx','',(320,320),.6,.3,50);rec=cv2.FaceRecognizerSF.create(mdl+'/face_recognition_sface_2021dec.onnx','')
ses=new_session('birefnet-portrait');W,H=264,329;K=3  # K: nadpróbkowanie przed zmniejszeniem do kafla
def tw(im):
    a=cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR);det.setInputSize((a.shape[1],a.shape[0]));f=det.detect(a)[1];return a,([] if f is None else f)
def wytnij(im,f,gora=0):
    x,y,w,h=f[:4];cx=x+w/2;k=h/.375;ch=min(k,im.height*1.3);cw=ch*W/H;top=y-ch*.2
    if top+ch>im.height:
        # ciasne zdjęcie: głowa może zejść niżej (do 32% kadru), żeby twarz nie wypełniała całej karty
        ch=min(ch,(im.height-y)/.68);cw=ch*W/H;top=im.height-ch
    # zdjęcie kończy się z boku w kadrze: przybliż najwyżej o 15%, resztę wygasi maska brzegu
    bok=2*min(cx,im.width-cx)
    if bok<cw:
        z=max(bok/cw,.87);dol=top+ch;ch*=z;cw*=z;top=min(y-ch*.2,im.height-ch) if dol>=im.height-1 else y-ch*.2
    top=max(top,-ch*.1)-ch*gora;b=[cx-cw/2,top,cx+cw/2,top+ch]   # gora: kadr wyżej, żeby dół (mikrofon, butelka) wypadł poza kartę
    m=cw*.25;B=[int(max(0,b[0]-m)),int(max(0,b[1]-m)),int(min(im.width,b[2]+m)),int(min(im.height,b[3]+m))];c=im.crop(B);s=max(1,900/c.height);c=c.resize((int(c.width*s),int(c.height*s)),Image.LANCZOS)
    al=np.asarray(remove(c,session=ses,only_mask=True,post_process_mask=False).convert('L')).astype('float32')/255
    al=np.clip((al-.06)/.9,0,1)
    # zostaje tylko sylwetka z twarzą
    q=(al>.4).astype('uint8');n,lab=cv2.connectedComponents(q);fy=min(q.shape[0]-1,int((y+h/2-B[1])*s));fx=min(q.shape[1]-1,max(0,int((cx-B[0])*s)));t=lab[fy,fx]
    if t>0:al=al*cv2.dilate((lab==t).astype('uint8'),np.ones((15,15)))
    # brzeg zdjęcia wewnątrz kadru (lewy, prawy): miękkie wygaszenie zamiast ostrej pionowej krawędzi
    g=np.ones(al.shape[1],'float32');d=max(4,int(cw*s*.16));f=np.linspace(0,1,d);f=f*f*(3-2*f)
    if b[0]<0:g[:d]=f
    if b[2]>im.width:g[-d:]=f[::-1]
    al=al*g[None]
    rgb=np.asarray(c).astype('float64')/255;fg=estimate_foreground_ml(rgb,al.astype('float64'))
    r=Image.fromarray(np.dstack([np.clip(fg,0,1)*255,al*255]).astype('uint8'),'RGBA')
    # premultiplied przy skalowaniu, żeby kolor przezroczystych pikseli nie wchodził na krawędź
    o=Image.new('RGBA',(W*K,H*K),(0,0,0,0));z=K*W/(cw*s);r=r.convert('RGBa').resize((max(1,int(r.width*z)),max(1,int(r.height*z))),Image.LANCZOS)
    oo=o.convert('RGBa');oo.paste(r,(int((B[0]-b[0])*K*W/cw),int((B[1]-b[1])*K*H/ch)));return oo.resize((W,H),Image.LANCZOS).convert('RGBA')
# ręczne poprawki kadru: {"id":{"gora":ułamek wysokości, "wytnij":[[x0,y0,x1,y1],...] w ułamkach kafla}}; wycinamy tylko obce przedmioty obok osoby
KADR=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'portrety-kadr.json')))
def gumka(o,pola):
    a=np.asarray(o.getchannel('A')).astype('float32');m=np.ones(a.shape,'float32')
    for x0,y0,x1,y1 in pola:m[int(y0*H):int(y1*H),int(x0*W):int(x1*W)]=0
    m=cv2.GaussianBlur(m,(0,0),4)
    o=o.copy();o.putalpha(Image.fromarray((a*m).astype('uint8')));return o
POMIN=set(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'portrety-pomin.txt')).read().split())  # zdjęcia z Commons, które źle się wycinają
TYLKO=set(sys.argv[8:]);R=json.load(open(out+'.json')) if os.path.exists(out+'.json') else {}
for c in L:
    k=str(c['id'])
    if TYLKO and k not in TYLKO:continue
    if not TYLKO and k in R and os.path.exists(f'{out}/{k}.webp'):continue
    x,y=c['ph']%24*w0,c['ph']//24*h0;s=M.crop((x,y,x+w0,y+h0)).resize((w0*3,h0*3),Image.LANCZOS);a0,f0=tw(s);r={'n':c['n'],'z':'sejm'};src=None
    ft=rec.feature(rec.alignCrop(a0,max(f0,key=lambda f:f[2]*f[3]))) if len(f0) else None
    p=f'{org}/{k}'
    if k in Z and k not in POMIN and os.path.exists(p):
        try:
            im=ImageOps.exif_transpose(Image.open(p)).convert('RGB');a1,f1=tw(im);best=(-1,None)
            for f in f1:
                v=rec.match(ft,rec.feature(rec.alignCrop(a1,f)),cv2.FaceRecognizerSF_FR_COSINE) if ft is not None else 0
                if v>best[0]:best=(v,f)
            r['p']=round(float(best[0]),3)
            if best[1] is not None:
                r['tw']=int(best[1][3])
                if best[0]>=.34 and best[1][3]>=62:src=(im,best[1]);r['z']='commons'
        except Exception as e:r['e']=str(e)[:80]
    if src is None and os.path.exists(f'{sej}/{k}'):
        try:
            im=ImageOps.exif_transpose(Image.open(f'{sej}/{k}')).convert('RGB')
            if im.height<700:im=im.resize((im.width*2,im.height*2),Image.LANCZOS)
            a1,f1=tw(im)
            if len(f1):src=(im,max(f1,key=lambda f:f[2]*f[3]));r['z']='sejm-api'
        except Exception as e:r['e']=str(e)[:80]
    if src is None:
        if not len(f0):r['z']='brak twarzy';R[k]=r;continue
        src=(s,max(f0,key=lambda f:f[2]*f[3]))
    kd=KADR.get(k,{});o=wytnij(*src,gora=kd.get('gora',0))
    if kd.get('wytnij'):o=gumka(o,kd['wytnij'])
    # spokojniejszy, wspólny ton
    rgb=ImageOps.autocontrast(o.convert('RGB'),cutoff=(.4,.4),mask=o.getchannel('A').point(lambda v:255 if v>200 else 0));o2=Image.blend(o.convert('RGB'),rgb,.6);o2.putalpha(o.getchannel('A'));o2.save(f'{out}/{k}.webp',quality=86,method=5,alpha_quality=90);R[k]=r
    if len(R)%20==0:print(len(R),flush=True);json.dump(R,open(out+'.json','w'),ensure_ascii=False)
json.dump(R,open(out+'.json','w'),ensure_ascii=False);import collections;print(collections.Counter(r['z'] for r in R.values()))
