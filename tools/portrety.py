#!/usr/bin/env python3
"""Portrety posłów z Wikimedia Commons: twarz znaleziona i porównana z oficjalnym zdjęciem z Sejmu (inna osoba odpada), jednakowy kadr, wycięte tło.
Bez dobrego zdjęcia zostaje sejmowe. usage: python3 portrety.py <zdj.json> <katalog org> <mps.webp> <data-lista.json> <modele> <wynik>"""
import sys,json,os
import numpy as np,cv2
from PIL import Image,ImageFilter,ImageOps
from rembg import new_session,remove
zd,org,mps,lst,mdl,out=sys.argv[1:7];os.makedirs(out,exist_ok=True)
Z=json.load(open(zd));L=json.load(open(lst));M=Image.open(mps).convert('RGB');w0,h0=M.width//24,M.height//20
det=cv2.FaceDetectorYN.create(mdl+'/face_detection_yunet_2023mar.onnx','',(320,320),.6,.3,50);rec=cv2.FaceRecognizerSF.create(mdl+'/face_recognition_sface_2021dec.onnx','')
ses=new_session('u2net_human_seg');W,H=264,329
def tw(im):
    a=cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR);det.setInputSize((a.shape[1],a.shape[0]));f=det.detect(a)[1];return a,([] if f is None else f)
def wytnij(im,f,tlo=True):
    x,y,w,h=f[:4];cx=x+w/2;k=h/.375;ch=min(k,im.height*1.06);cw=ch*W/H;top=y-ch*.2
    if top+ch>im.height:
        ch=min(ch,(im.height-y)/.80);cw=ch*W/H;top=im.height-ch
    top=max(top,-ch*.1);b=[cx-cw/2,top,cx+cw/2,top+ch]
    # szerszy kontekst dla wycinania, potem właściwy kadr
    m=cw*.25;B=[int(max(0,b[0]-m)),int(max(0,b[1]-m)),int(min(im.width,b[2]+m)),int(min(im.height,b[3]+m))];c=im.crop(B);s=max(1,640/c.height);c=c.resize((int(c.width*s),int(c.height*s)),Image.LANCZOS)
    al=remove(c,session=ses,only_mask=True,post_process_mask=False).convert('L').filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1)).point(lambda v:max(0,min(255,int((v-70)*1.6))))
    # zostaje tylko sylwetka z twarzą
    q=(np.asarray(al)>110).astype('uint8');n,lab=cv2.connectedComponents(q);fy=min(q.shape[0]-1,int((y+h/2-B[1])*s));fx=min(q.shape[1]-1,max(0,int((cx-B[0])*s)));t=lab[fy,fx]
    if t>0:
        kk=cv2.dilate((lab==t).astype('uint8'),np.ones((9,9)));al=Image.fromarray((np.asarray(al)*kk).astype('uint8'))
    r=c.convert('RGBA');r.putalpha(al);o=Image.new('RGBA',(W*2,H*2),(0,0,0,0));z=2*W/(cw*s);r=r.resize((max(1,int(r.width*z)),max(1,int(r.height*z))),Image.LANCZOS);o.paste(r,(int((B[0]-b[0])*2*W/cw),int((B[1]-b[1])*2*H/ch)));return o.resize((W,H),Image.LANCZOS)
POMIN=set(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'portrety-pomin.txt')).read().split())  # zdjęcia z Commons, które źle się wycinają
TYLKO=set(sys.argv[7:]);R=json.load(open(out+'.json')) if TYLKO else {}
for c in L:
    k=str(c['id'])
    if TYLKO and k not in TYLKO:continue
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
    if src is None:
        if not len(f0):r['z']='brak twarzy';R[k]=r;continue
        src=(s,max(f0,key=lambda f:f[2]*f[3]))
    o=wytnij(*src)
    # spokojniejszy, wspólny ton
    rgb=ImageOps.autocontrast(o.convert('RGB'),cutoff=(.4,.4),mask=o.getchannel('A').point(lambda v:255 if v>200 else 0));o2=Image.blend(o.convert('RGB'),rgb,.6);o2.putalpha(o.getchannel('A'));o2.save(f'{out}/{k}.webp',quality=82,method=5,alpha_quality=80);R[k]=r
    if len(R)%40==0:print(len(R),flush=True)
json.dump(R,open(out+'.json','w'),ensure_ascii=False);import collections;print(collections.Counter(r['z'] for r in R.values()))
