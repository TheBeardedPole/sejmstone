import sys,time
from PIL import Image
from rembg import new_session,remove
from concurrent.futures import ThreadPoolExecutor
src=Image.open('/home/adamk/projects/games/sejmstone-fable/mps.webp').convert('RGB');W,H=src.size;c,r=24,20;w,h=W//c,H//r
ses=new_session('u2net_human_seg')
from PIL import ImageFilter
def one(k):
    x,y=k%c*w,k//c*h;t=src.crop((x,y,x+w,y+h))
    if max(v for e in t.getextrema() for v in e)-min(v for e in t.getextrema() for v in e)<12:return k,None
    big=t.resize((w*3,h*3),Image.LANCZOS)
    m=remove(big,session=ses,only_mask=True,post_process_mask=False).resize((w,h),Image.LANCZOS)
    o=t.convert('RGBA');o.putalpha(m);return k,o
N=range(c*r) if len(sys.argv)<2 else range(int(sys.argv[1]))
out=Image.new('RGBA',(W,H));t0=time.time()
with ThreadPoolExecutor(8) as ex:
    for k,o in ex.map(one,N):
        if o:out.paste(o,(k%c*w,k//c*h))
out.save('/tmp/claude-1000/s/867020383540/scratchpad/mps-cut.webp',quality=86,method=6,alpha_quality=90);print('gotowe',time.time()-t0)
