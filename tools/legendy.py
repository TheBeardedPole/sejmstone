#!/usr/bin/env python3
"""Plakaty legend tygodnia z prawdziwych zdjęć: wycięcie (BiRefNet), dwie barwy i raster, tło rysowane. Twarzy ani ubrań nie zmieniamy.
usage: python3 legendy.py <folder zdjęć> <folder gry> [nazwa ...]"""
import sys,math
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageOps,ImageFont
src,out=sys.argv[1:3];TYLKO=sys.argv[3:];W,H=600,750;X=2
hx=lambda c:tuple(int(c[i:i+2],16) for i in(1,3,5))
def grad(a,b):
    m=Image.linear_gradient('L').resize((W,H));return Image.composite(Image.new('RGB',(W,H),hx(b)),Image.new('RGB',(W,H),hx(a)),m)
SES=None;BLASK=False
ZASLON={'terlecki':[[(840,0),(1280,0),(1280,835),(1030,735),(930,690),(955,597),(958,395),(925,283),(850,150)],[(0,0),(300,0),(250,300),(255,560),(370,730),(400,790),(0,940)]]}
def osoba(plik,kadr,lo,mid,hi,step=5,tekst=.26,og=0):
    """kadr: (x0,y0,x1,y1) w pikselach zdjęcia; wynik ma szerokość W"""
    global SES
    from rembg import new_session,remove
    SES=SES or new_session('birefnet-general-lite')
    t=Image.open(f'{src}/{plik}').convert('RGB');
    for w in ZASLON.get(plik,[]):ImageDraw.Draw(t).polygon(w,fill=(120,120,120)) # osoby w tle, przed wycięciem
    t=t.crop((kadr[0],kadr[1],min(kadr[2],t.width),min(kadr[3],t.height)));al=remove(t,session=SES,only_mask=True).convert('L');z=W*2/t.width;sz=(W*2,int(t.height*z))
    g=ImageOps.autocontrast(t.convert('L'),cutoff=1,mask=al.point(lambda v:255 if v>200 else 0)).resize(sz,Image.LANCZOS)
    if og:g=g.point(lambda v:int(255*(v/255)**og))
    al=al.resize(sz,Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.5)).point(lambda v:max(0,min(255,int((v-60)*1.5))))
    # raster liniowy: grubość kreski zależy od jasności, jak w drzeworycie
    p=step*2;L=Image.new('L',(1,p));[L.putpixel((0,y),int(255*abs(y/(p/2)-1))) for y in range(p)];ln=Image.new('L',sz)
    for y in range(0,sz[1],p):ln.paste(L.resize((sz[0],p)),(0,y))
    mix=Image.blend(g,ImageChops.add(g,ImageChops.subtract(ln,Image.new('L',sz,128)),1,-20),tekst)
    c=ImageOps.colorize(mix,hx(lo),hx(hi),hx(mid),blackpoint=14,whitepoint=238,midpoint=118);
    # zielony blask prawdziwego promptera w okularach zostaje w kolorze
    r,gg,b=t.split();bl=ImageChops.subtract(gg,ImageChops.lighter(r,b)).point(lambda v:min(255,max(0,v-28)*6)).resize(sz,Image.LANCZOS).filter(ImageFilter.GaussianBlur(2))
    if BLASK:c=Image.composite(Image.new('RGB',sz,(96,255,140)),c,bl);c=ImageChops.screen(c,Image.composite(Image.new('RGB',sz,(30,150,70)),Image.new('RGB',sz,0),bl.filter(ImageFilter.GaussianBlur(16))))
    c.putalpha(al);return c.resize((W,sz[1]//2),Image.LANCZOS)
def sklad(n,plik,kadr,bg,rys,lo,mid,hi,top=70,sk=1.,dx=0,og=0,przod=None):
    if TYLKO and n not in TYLKO:return
    im=bg.convert('RGBA');ov=Image.new('RGBA',(W*X,H*X),(0,0,0,0));rys(ImageDraw.Draw(ov));im.alpha_composite(ov.resize((W,H),Image.LANCZOS))
    o=osoba(plik,kadr,lo,mid,hi,og=og);o=o.resize((int(o.width*sk),int(o.height*sk)),Image.LANCZOS);x=(W-o.width)//2+dx
    sh=Image.new('RGBA',(W,H),(0,0,0,0));k=Image.new('RGBA',o.size,(0,0,0,150));k.putalpha(o.getchannel('A').point(lambda v:v*150//255));sh.paste(k,(x+12,top+8),k);im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)));l=Image.new('RGBA',(W,H),(0,0,0,0));l.paste(o,(x,top),o);im.alpha_composite(l)
    if przod:ov=Image.new('RGBA',(W*X,H*X),(0,0,0,0));przod(ImageDraw.Draw(ov));im.alpha_composite(ov.resize((W,H),Image.LANCZOS))
    im.convert('RGB').save(f'{out}/leg-{n}.webp',quality=86,method=6)
s=lambda *v:[x*X for x in v]
F=lambda z,b=1:ImageFont.truetype('/usr/share/fonts/'+FONT,z*X)
import subprocess;FONT=subprocess.run(['fc-match','-f','%{file}','sans:bold'],capture_output=True,text=True).stdout.replace('/usr/share/fonts/','')
def weto(d):
    for k in range(15):
        a=math.radians(180+k*180/14);d.polygon([(300*X,330*X),(300*X+900*X*math.cos(a-.045),330*X+900*X*math.sin(a-.045)),(300*X+900*X*math.cos(a+.045),330*X+900*X*math.sin(a+.045))],fill=(255,226,170,38))
    for x in(74,526):d.rounded_rectangle(s(x-11,40,x+11,760),radius=20,fill=(222,178,96,255));[d.rectangle(s(x-17,y,x+17,y+15),fill=(255,226,160,255)) for y in(96,124,330,560)];d.ellipse(s(x-27,8,x+27,62),fill=(255,226,160,255))
sklad('czarzasty','wiki-Czarzasty',(0,0,9999,9999),grad('#8d1226','#2c050c'),weto,'#2c050c','#c8794c','#fff0d2',top=44,sk=.9)
def excel(d):
    for x in range(0,600,75):d.line(s(x,0,x,750),fill=(190,240,210,120),width=3)
    for y in range(0,750,38):d.line(s(0,y,600,y),fill=(190,240,210,120),width=3)
    d.rectangle(s(0,0,600,38),fill=(220,245,230,235))
    for k,c in enumerate('ABCDEFGH'):d.text((k*75*X+26*X,6*X),c,font=F(22),fill=(10,70,40,255))
    import random;r=random.Random(4)
    for y in range(1,19):
        for k in(0,1,6,7):d.text((k*75*X+10*X,(y*38+8)*X),f'{r.randint(1,99)},{r.randint(0,9)}',font=F(19),fill=(225,255,238,170))
    d.rectangle(s(450,114,600,152),outline=(255,255,255,255),width=8);d.rectangle(s(594,146,604,156),fill=(255,255,255,255))
sklad('morawiecki','morawiecki',(0,0,9999,9999),grad('#159a55','#06371f'),excel,'#05301b','#5fb388','#f2fff6',top=44,sk=.9)
def hulaj(d):
    for k,y in enumerate(range(40,740,34)):d.line(s(-20,y,120+(k*97)%200,y-14),fill=(255,255,255,210),width=(5+(k*5)%11)*X);d.line(s(620,y+10,500-(k*61)%150,y+24),fill=(29,44,94,150),width=(4+(k*7)%9)*X)
sklad('mentzen','mentzen-hulajnoga',(230,40,660,900),grad('#ffe95a','#f2a51c'),hulaj,'#0c1230','#4a5aa0','#fff6dc',top=52,sk=.74,dx=-62,og=.75)
def noc(d):
    import random;r=random.Random(7)
    for _ in range(70):x,y,q=r.randint(0,600),r.randint(0,400),r.choice((2,2,3,5));d.ellipse(s(x,y,x+q,y+q),fill=(255,250,220,230))
    d.ellipse(s(420,36,540,156),fill=(255,238,180,255));d.ellipse(s(388,22,508,142),fill=(38,30,84,255))
    for x0,wd,top in((0,120,330),(120,80,400),(400,90,370),(490,110,300)):
        d.rectangle(s(x0,top,x0+wd,750),fill=(14,10,38,255))
        for yy in range(top+18,740,42):
            for xx in range(x0+14,x0+wd-16,30):d.rectangle(s(xx,yy,xx+14,yy+20),fill=(255,206,92,255) if r.random()<.16 else (38,32,78,255))
sklad('holownia','wiki-Hołownia',(0,0,9999,9999),grad('#2a2160','#0d0a26'),noc,'#0d0a26','#7a6cc0','#ffeec2',top=44,sk=.9)
def madera(d):
    d.ellipse(s(120,60,480,420),fill=(255,232,140,255))
    for k,y in enumerate((300,330,356,380)):d.rectangle(s(100,y,500,y+6+k*4),fill=(244,122,70,255))
    d.polygon(s(0,470,90,360,170,420,260,330,360,440,470,350,600,450,600,750,0,750),fill=(20,98,96,255))
    for y in range(500,750,34):[d.arc(s(x,y,x+60,y+34),180,360,fill=(140,226,214,190),width=7) for x in range(-20 if (y//34)%2 else 10,600,60)]
    for bx,dr in((66,1),(546,-1)):
        d.line(s(bx,600,bx+dr*8,430,bx+dr*28,250),fill=(58,28,30,255),width=32)
        for a in(-170,-140,-105,-70,-35,-5,20,200):
            r=math.radians(a);cx,cy=bx+dr*28,250;d.polygon(s(cx,cy,cx+70*math.cos(r)-14*math.sin(r),cy+70*math.sin(r)+14*math.cos(r)-16,cx+128*math.cos(r),cy+128*math.sin(r)+30,cx+64*math.cos(r),cy+64*math.sin(r)-22),fill=(14,74,62,255))
sklad('petru','petru3',(0,0,9999,9999),grad('#ff9c5a','#e4546a'),madera,'#4a1730','#c9685a','#fff3cf')

def topgun(d):
    d.ellipse(s(110,110,490,490),fill=(255,214,110,255))
    for k,y in enumerate((330,362,392,420,446)):d.rectangle(s(90,y,510,y+5+k*4),fill=(214,70,52,255))
    def jet(cx,cy,z,c):
        P=[(0,-60),(7,-34),(9,-10),(48,22),(48,32),(11,24),(9,40),(24,54),(24,62),(0,55)];P+=[(-x,y) for x,y in P[::-1]]
        d.polygon([v*X for x,y in P for v in (cx+x*z,cy+y*z)],fill=c)
    for cx,cy,z in((84,120,.95),(516,120,.95),(300,44,.62)):
        d.polygon(s(cx-5*z,cy+56*z,cx+5*z,cy+56*z,cx+16*z,cy+330*z,cx-16*z,cy+330*z),fill=(255,236,200,90));jet(cx,cy,z,(26,18,34,255))
    d.rectangle(s(0,600,600,750),fill=(24,16,32,255))
    for k in range(7):d.polygon(s(296-k*2,610+k*20,304+k*2,610+k*20,306+k*2,622+k*20,294-k*2,622+k*20),fill=(255,214,110,255))
sklad('kosiniak','kos-4.5.png',(40,215,576,900),grad('#f58a3c','#7a1f3d'),topgun,'#1a1222','#c9713f','#ffe9b0',top=70,sk=.95)

def biurko(d):
    for k in range(13):d.polygon(s(300,420,300+900*math.cos(math.radians(180+k*15)),420+900*math.sin(math.radians(180+k*15)),300+900*math.cos(math.radians(187+k*15)),420+900*math.sin(math.radians(187+k*15))),fill=(255,255,255,46))
def pieczec(d):
    d.rounded_rectangle(s(330,60,590,150),radius=12,outline=(255,255,255,255),width=14);d.text((352*X,64*X),'WETO',font=F(70),fill=(255,255,255,255))
def weta(d):
    biurko(d)
    for x,y,z in((14,70,60),(18,250,50),(402,96,60),(420,270,52),(30,420,46),(410,440,46)):
        d.rounded_rectangle(s(x,y,x+z*2.9,y+z*1.35),radius=10,outline=(255,240,236,170),width=9);d.text(((x+z*.2)*X,(y+z*.08)*X),'WETO',font=F(int(z*.98)),fill=(255,240,236,170))
sklad('nawrocki','nawrocki',(0,0,9999,9999),grad('#d02236','#5c0a14'),weta,'#2b0509','#b8585a','#fff3ee',top=44,sk=.9)
def prompter(d):
    T='panie marszałku|wysoka izbo|[pauza]|szanowni państwo|zwracam się|z wnioskiem|formalnym o|przerwę i|[spójrz w lewo]|zwołanie|konwentu|[ładowanie…]|seniorów'.split('|')
    for k in range(14):d.text((22*X,(16+k*54)*X),T[k%len(T)],font=F(34),fill=(125,240,255,235 if k%3 else 120))
    for k in range(0,750,6):d.rectangle(s(0,k,600,k+1.5),fill=(0,12,18,90))
BLASK=True
sklad('sachajko','sachajko-transmisja.png',(455,14,855,440),grad('#0c4454','#031318'),prompter,'#04161d','#4b98a8','#e8fdff',top=64,sk=1.12)
BLASK=False
def podpisy(d):
    for k,y in enumerate(range(44,740,52)):
        x=-40+(k*83)%160;P=[]
        for t in range(150):P+=[(x+t*3.6)*X,(y+16*math.sin(t*.46+k)+9*math.sin(t*.17))*X]
        d.line(P,fill=(140,178,255,150),width=7,joint='curve')
sklad('duda','wiki-Duda',(0,0,9999,9999),grad('#2a55c4','#0a1533'),podpisy,'#0a1533','#6f8fd6','#f3f7ff',top=44,sk=.9)
def szlaban(d):
    for k in range(-2,12):d.polygon(s(k*90,0,k*90+45,0,k*90-330,750,k*90-375,750),fill=(40,36,28,255))
def tasma(d):
    for y0,y1 in((560,500),):
        d.polygon(s(-10,y0,610,y1,610,y1+74,-10,y0+74),fill=(179,21,42,255))
        d.line(s(-10,y0+6,610,y1+6),fill=(255,255,255,255),width=6);d.line(s(-10,y0+67,610,y1+67),fill=(255,255,255,255),width=6)
sklad('braun','braun',(0,0,9999,9999),grad('#5a5344','#1c1a15'),szlaban,'#15130f','#8d8468','#fff6d6',przod=tasma,top=40,sk=1.3)
def cmentarz(d):
    d.ellipse(s(396,30,566,200),fill=(232,255,196,255));d.ellipse(s(428,70,458,100),fill=(206,236,168,255));d.ellipse(s(490,118,530,158),fill=(206,236,168,255))
    for k,y in enumerate((250,300,350,400)):d.ellipse(s(-120+(k*130)%260,y,420+(k*170)%330,y+34),fill=(150,255,130,34))
    for x,y,w,t in((10,330,130,'MW'),(470,360,130,'MW'),(120,270,80,''),(400,290,74,'')):
        d.rounded_rectangle(s(x,y,x+w,y+420),radius=int(w*.5)*X,fill=(38,74,52,255),outline=(128,200,120,255),width=7)
        if t:f=F(38);d.text(((x+w/2)*X-d.textlength(t,font=f)/2,(y+64)*X),t,font=f,fill=(178,240,150,255))
sklad('giertych','giertych',(60,10,728,833),grad('#1d4a3a','#06120d'),cmentarz,'#07160f','#5f9e6c','#effed8',top=70,sk=1.02)
# --- dzikie karty: dawni posłowie, bez klubu ---
def awantura(d):
    for k in range(24):
        a=math.radians(k*15);d.polygon([(300*X,330*X),(300*X+900*X*math.cos(a-.065),330*X+900*X*math.sin(a-.065)),(300*X+900*X*math.cos(a+.065),330*X+900*X*math.sin(a+.065))],fill=(255,206,74,120))
    for x,y,r in((70,90,50),(530,120,58),(48,300,40),(556,330,44),(100,470,34),(520,500,36)):
        d.ellipse(s(x-r,y-r,x+r,y+r),fill=(255,214,92,255),outline=(120,66,6,255),width=8);f=F(int(r*1.1));d.text((x*X-d.textlength('zł',font=f)/2,(y-r*.72)*X),'zł',font=f,fill=(120,66,6,255))
sklad('ibisz','ibisz',(90,40,930,1162),grad('#e0461f','#4d0c3c'),awantura,'#2a0820','#d47a3c','#fff0c4',top=40,sk=.98)
def prog(d):
    for k,(x,h) in enumerate(((20,250),(110,300),(200,215),(400,290),(490,330))):d.rectangle(s(x,750-h-120,x+70,750),fill=(120,150,214,130))
    for x in range(-10,600,44):d.rectangle(s(x,206,x+28,216),fill=(255,214,60,255))
    d.text((20*X,128*X),'5%',font=F(64),fill=(255,214,60,255));d.text((452*X,228*X),'4,76%',font=F(44),fill=(226,234,255,235))
sklad('korwin','korwin',(60,60,960,1270),grad('#2c4a9c','#0c1636'),prog,'#0a1230','#7c8fc8','#fff7e6',top=74,sk=1.04)
def blokada(d):
    for k in range(13):a=math.radians(180+k*15);d.polygon(s(300,480,300+900*math.cos(a),480+900*math.sin(a),300+900*math.cos(a+.13),480+900*math.sin(a+.13)),fill=(255,236,214,48))
    for x0 in(6,440):
        d.rectangle(s(x0,150,x0+154,760),fill=(74,12,16,255),outline=(255,226,190,255),width=10);d.ellipse(s(x0+122,430,x0+142,450),fill=(255,214,110,255))
        for y,t in((230,-26),(330,24),(520,-20)):d.polygon(s(x0-16,y-t,x0+170,y+t,x0+170,y+t+30,x0-16,y-t+30),fill=(232,186,120,255),outline=(90,40,12,255),width=5)
sklad('ikonowicz','ikonowicz',(150,0,958,1349),grad('#e2352c','#5f0910'),blokada,'#2c0507','#d0604a','#fff2e0',top=14,sk=.68)
def portret(n,plik,kadr,bg,rys,top,sk,dx=0):
    """Hołd: zdjęcie w naturalnych kolorach, bez rastra i bez dwóch barw."""
    global SES
    if TYLKO and n not in TYLKO:return
    from rembg import new_session,remove
    from PIL import ImageEnhance
    SES=SES or new_session('birefnet-general-lite');t=Image.open(f'{src}/{plik}').convert('RGB').crop(kadr);al=remove(t,session=SES,only_mask=True).convert('L').filter(ImageFilter.GaussianBlur(.8))
    t=ImageEnhance.Brightness(ImageOps.autocontrast(t,cutoff=.4,preserve_tone=True)).enhance(1.06);t.putalpha(al);z=W*sk/t.width;o=t.resize((int(t.width*z),int(t.height*z)),Image.LANCZOS)
    im=bg.convert('RGBA');ov=Image.new('RGBA',(W*X,H*X),(0,0,0,0));rys(ImageDraw.Draw(ov));im.alpha_composite(ov.resize((W,H),Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2)))
    x=(W-o.width)//2+dx;a=Image.new('L',(W,H));a.paste(o.getchannel('A'),(x,top));gl=Image.new('RGBA',(W,H),(255,248,220,0));gl.putalpha(a.filter(ImageFilter.GaussianBlur(26)).point(lambda v:int(v*.75)));im.alpha_composite(gl)
    w=Image.new('RGBA',(W,H),(0,0,0,0));w.paste(o,(x,top));im.alpha_composite(w);im.convert('RGB').save(f'{out}/leg-{n}.webp',quality=90,method=6)
def swit(d):
    C=((91,206,250),(245,169,184),(255,255,255),(245,169,184),(91,206,250))
    for k in range(25):a=math.radians(180+k*7.5-3.7);b=a+math.radians(7.5);d.polygon(s(300,560,300+1000*math.cos(a),560+1000*math.sin(a),300+1000*math.cos(b),560+1000*math.sin(b)),fill=C[k%5]+(118 if k%5!=2 else 150,))
    for r,q in((300,90),(236,120)):d.ellipse(s(300-r,330-r,300+r,330+r),outline=(255,236,170,q+90),width=6)
portret('grodzka','grodzka',(0,0,960,1150),grad('#ffe9a8','#d9973a'),swit,top=64,sk=1.0)
def cela(d):
    d.rectangle(s(40,60,560,760),fill=(16,24,36,255));d.rectangle(s(180,110,420,230),fill=(150,190,220,255))
    for x in range(200,420,44):d.rectangle(s(x,110,x+12,230),fill=(40,54,72,255))
    for x in range(48,560,64):d.rectangle(s(x,40,x+20,760),fill=(126,146,168,255));d.rectangle(s(x+3,40,x+8,760),fill=(206,222,236,255))
    for y in(40,330):d.rectangle(s(30,y,570,y+24),fill=(126,146,168,255))
sklad('miller','miller',(40,0,960,1280),grad('#5c7086','#161f2c'),cela,'#0d141f','#8ea0b4','#fffaf0',top=26,sk=.86)
def dyplomy(d):
    for k in range(13):a=math.radians(180+k*15);d.polygon(s(300,430,300+900*math.cos(a),430+900*math.sin(a),300+900*math.cos(a+.13),430+900*math.sin(a+.13)),fill=(255,255,255,30))
    for x,y,w,h in((14,60,150,196),(440,40,150,196),(-30,300,140,184),(496,290,140,184)):
        d.rectangle(s(x,y,x+w,y+h),fill=(255,248,226,255),outline=(176,132,56,255),width=10);f=F(40);d.text(((x+w/2)*X-d.textlength('mgr',font=f)/2,(y+22)*X),'mgr',font=f,fill=(60,40,90,255))
        for q in range(3):d.rectangle(s(x+24,y+82+q*18,x+w-24,y+87+q*18),fill=(170,150,120,255))
        d.ellipse(s(x+w-58,y+h-58,x+w-18,y+h-18),fill=(196,30,52,255))
sklad('kwasniewski','kwasniewski',(0,0,960,1199),grad('#7a3f9c','#24103a'),dyplomy,'#1c0c2c','#a87cae','#fff6ee',top=20,sk=.88)
def teczki(d):
    d.ellipse(s(450,24,560,134),fill=(255,244,200,255))
    for x,y,a in((10,60,-14),(196,14,9),(436,170,16),(-30,300,12),(470,370,-11),(300,90,-20)):
        c,q=math.cos(math.radians(a)),math.sin(math.radians(a));P=lambda u,v:((x+u*c-v*q)*X,(y+u*q+v*c)*X)
        d.polygon([P(0,0),P(56,0),P(68,16),P(160,16),P(160,124),P(0,124)],fill=(214,170,96,255),outline=(92,58,18,255),width=6);d.polygon([P(30,50),P(132,50),P(132,84),P(30,84)],outline=(176,24,38,255),width=7)
        d.line([P(44,67),P(118,67)],fill=(176,24,38,255),width=12)
sklad('walesa','walesa',(230,30,900,1010),grad('#22406e','#080f22'),teczki,'#070d1c','#8aa0c0','#fffbe8',top=60,sk=1.0)
def exitpoll(d):
    for y in range(60,740,58):d.line(s(0,y,600,y),fill=(255,255,255,40),width=3)
    import random;r=random.Random(7)
    for _ in range(70):
        x,y,a=r.randint(0,600),r.randint(0,560),r.random()*3;c,q=math.cos(a),math.sin(a);P=lambda u,v:((x+u*c-v*q)*X,(y+u*q+v*c)*X)
        d.polygon([P(0,0),P(16,0),P(16,8),P(0,8)],fill=r.choice([(255,210,74,255),(255,255,255,255),(213,33,58,255),(120,180,255,255)]))
    for x,y,c,t in((14,196,(255,255,255,235),'50,3'),(446,214,(213,33,58,255),'49,7')):
        d.rectangle(s(x,y,x+140,760),fill=c);d.text(((x+70)*X,(y-44)*X),t,font=F(50),fill=(255,255,255,255),anchor='mm')
    d.text((300*X,34*X),'21:00',font=F(44),fill=(191,224,255,255),anchor='mm')
sklad('trzask','trzask',(0,60,1280,1900),grad('#2b6be0','#071a45'),exitpoll,'#06163a','#7fa6dc','#ffffff',top=84,sk=.92)
def stoper(d):
    d.ellipse(s(20,20,580,580),fill=(255,214,140,40),outline=(240,190,100,255),width=22)
    for k in range(60):
        a=math.radians(k*6-90);z=(224,248) if k%5 else (200,250);d.line([(300+z[0]*math.cos(a))*X,(300+z[0]*math.sin(a))*X,(300+z[1]*math.cos(a))*X,(300+z[1]*math.sin(a))*X],fill=(255,226,170,255),width=(4 if k%5 else 11)*X)
    d.pieslice(s(60,60,540,540),-90,0,fill=(214,60,30,190))
sklad('terlecki','terlecki',(0,40,1280,1640),grad('#a86a22','#1c0f04'),stoper,'#1c0f04','#b98a52','#fff6e2',top=92,sk=.95)
def wykres(d):
    for y in range(40,740,58):d.line(s(0,y,600,y),fill=(255,255,255,44),width=3)
    P=[(0,520),(70,470),(130,490),(200,330),(262,352),(330,150),(392,178),(452,60),(492,96),(520,420),(548,400),(600,700)]
    d.polygon([(x*X,y*X) for x,y in P]+[(600*X,760*X),(0,760*X)],fill=(255,255,255,40));d.line([(x*X,y*X) for x,y in P[:8]],fill=(120,240,150,255),width=20,joint='curve');d.line([(x*X,y*X) for x,y in P[7:]],fill=(255,74,74,255),width=20,joint='curve')
sklad('palikot','palikot',(60,20,960,1230),grad('#a33a86','#2c0d3a'),wykres,'#220a2c','#c27aa6','#fff3e4',top=60,sk=.96)
# ---- legendy stałe: marszałek, premier, ministrowie, Kukiz. Portrety sejmowe z folderu mp/ (uruchom z <folder zdjęć>=mp)
def prom(d,cx,cy,col,n=14,a0=180,a1=360,w=.05):
    for k in range(n):
        a=math.radians(a0+k*(a1-a0)/(n-1));d.polygon([(cx*X,cy*X),(cx*X+1100*X*math.cos(a-w),cy*X+1100*X*math.sin(a-w)),(cx*X+1100*X*math.cos(a+w),cy*X+1100*X*math.sin(a+w))],fill=col)
def laska(d):
    prom(d,300,380,(255,236,170,44))
    for x in(64,536):
        d.rounded_rectangle(s(x-9,150,x+9,770),radius=9,fill=(96,56,20,255));d.rectangle(s(x-5,150,x-1,770),fill=(170,112,50,255))
        d.ellipse(s(x-30,96,x+30,156),fill=(250,214,110,255));d.ellipse(s(x-18,104,x+2,124),fill=(255,246,200,255));d.polygon(s(x-24,96,x-24,56,x-12,78,x,48,x+12,78,x+24,56,x+24,96),fill=(250,214,110,255));d.rectangle(s(x-16,156,x+16,172),fill=(250,214,110,255))
def budzet(d):
    for k,h in enumerate((150,250,200,330,280,400,470)):x=10+k*86;d.rectangle(s(x,760-h,x+62,760),fill=(255,255,255,46));d.rectangle(s(x,760-h,x+62,768-h),fill=(190,255,230,150))
    d.pieslice(s(410,40,570,200),-90,150,fill=(240,255,248,235));d.pieslice(s(410,40,570,200),150,270,fill=(40,190,150,255));d.ellipse(s(458,88,522,152),fill=(24,110,94,255))
    for k in range(5):d.ellipse(s(26,170-k*16,126,206-k*16),fill=(255,214,92,255),outline=(150,104,20,255),width=5)
    f=F(26);d.text((58*X,112*X),'zł',font=f,fill=(120,80,10,255))
def serca(d):
    prom(d,300,420,(255,255,255,34),n=11)
    def h(x,y,r,c):d.ellipse(s(x-r,y-r,x,y),fill=c);d.ellipse(s(x,y-r,x+r,y),fill=c);d.polygon(s(x-r*.96,y-r*.36,x+r*.96,y-r*.36,x,y+r*.95),fill=c)
    for x,y,r,a in((84,120,40,235),(520,96,52,235),(36,330,26,150),(560,330,30,150),(470,230,20,120),(140,250,18,120)):h(x,y,r,(255,240,244,a))
    d.polygon(s(40,640,110,580,180,640),fill=(255,240,244,120));d.rectangle(s(56,640,164,760),fill=(255,240,244,120))
def cyfra(d):
    import random;r=random.Random(11)
    for x in range(14,600,38):
        for y in range(10,760,34):
            if r.random()<.5:d.text((x*X,y*X),r.choice('01'),font=F(22),fill=(190,220,255,r.choice((40,70,110))))
    for x0,y0 in((24,60),(446,40)):
        d.rounded_rectangle(s(x0,y0,x0+130,y0+230),radius=18,fill=(8,16,48,255),outline=(220,236,255,255),width=7)
        for i in range(5):
            for j in range(5):
                if r.random()<.55 or (i<2 and j<2) or (i>2 and j<2) or (i<2 and j>2):d.rectangle(s(x0+22+i*18,y0+50+j*18,x0+36+i*18,y0+64+j*18),fill=(220,236,255,255))
        d.rounded_rectangle(s(x0+44,y0+14,x0+86,y0+22),radius=4,fill=(220,236,255,255));d.rounded_rectangle(s(x0+26,y0+170,x0+104,y0+196),radius=8,fill=(60,200,120,255))
def wiatraki(d):
    d.ellipse(s(40,36,150,146),fill=(255,244,190,255));d.ellipse(s(-200,560,420,900),fill=(40,120,70,255));d.ellipse(s(240,600,860,940),fill=(54,146,84,255))
    for x,y,q,a0 in((92,330,1.0,20),(520,270,1.25,75),(440,470,.7,50)):
        d.polygon(s(x-7*q,y,x+7*q,y,x+12*q,y+430*q,x-12*q,y+430*q),fill=(246,250,252,255))
        for k in range(3):
            a=math.radians(a0+k*120);px,py=x+150*q*math.cos(a),y+150*q*math.sin(a);nx,ny=-math.sin(a)*13*q,math.cos(a)*13*q;d.polygon(s(x+nx,y+ny,px,py,x-nx,y-ny),fill=(246,250,252,255))
        d.ellipse(s(x-13*q,y-13*q,x+13*q,y+13*q),fill=(200,214,222,255))
def droga(d):
    d.polygon(s(300,250,-140,760,740,760),fill=(40,40,50,255));d.polygon(s(300,250,-170,760,-140,760),fill=(255,255,255,230));d.polygon(s(300,250,740,760,770,760),fill=(255,255,255,230))
    for k in range(7):
        t0,t1=k/7+.02,k/7+.09;y0,y1=250+510*t0**1.7,250+510*t1**1.7;w0,w1=2+26*t0**1.7,2+26*t1**1.7;d.polygon(s(300-w0,y0,300+w0,y0,300+w1,y1,300-w1,y1),fill=(255,206,60,255))
    d.ellipse(s(430,40,560,170),fill=(255,236,170,255))
    for x in(60,540):d.rectangle(s(x-5,150,x+5,420),fill=(60,60,70,255));d.rounded_rectangle(s(x-46,90,x+46,160),radius=8,fill=(30,110,60,255),outline=(255,255,255,255),width=5)
    d.text((28*X,108*X),'A1',font=F(34),fill=(255,255,255,255));d.text((506*X,108*X),'S7',font=F(34),fill=(255,255,255,255))
def radar(d):
    for r in(120,230,340,450):d.ellipse(s(300-r,360-r,300+r,360+r),outline=(210,236,150,110),width=5)
    d.line(s(300,-100,300,800),fill=(210,236,150,80),width=4);d.line(s(-100,360,700,360),fill=(210,236,150,80),width=4)
    for k in range(26):a=math.radians(-90+k*2.2);d.line(s(300,360,300+520*math.cos(a),360+520*math.sin(a)),fill=(210,236,150,max(0,120-k*5)),width=10)
    for x,y in((120,150),(480,210),(520,90),(80,300)):d.ellipse(s(x-9,y-9,x+9,y+9),fill=(236,255,170,255));d.ellipse(s(x-20,y-20,x+20,y+20),outline=(236,255,170,150),width=4)
    for k in range(3):y=50+k*26;d.line(s(250,y+22,300,y,350,y+22),fill=(255,226,120,255),width=11,joint='curve')
def pole(d):
    d.ellipse(s(390,30,540,180),fill=(255,250,214,255));prom(d,465,105,(255,250,214,60),n=16,a0=0,a1=337,w=.04)
    for k in range(9):y=470+k*36;d.polygon(s(-20,y,620,y-30+k*4,620,y-8+k*4,-20,y+22),fill=(60,110,30,150 if k%2 else 90))
    for x,h in((40,330),(92,400),(150,300),(470,360),(524,420),(576,310)):
        d.line(s(x,760,x,760-h),fill=(120,86,16,255),width=8)
        for k in range(6):
            y=760-h+k*26
            for sg in(-1,1):d.ellipse(s(x+sg*4-11+sg*12,y-18,x+sg*4+11+sg*12,y+18),fill=(246,200,70,255),outline=(150,104,20,255),width=3)
        d.ellipse(s(x-10,760-h-34,x+10,760-h+6),fill=(246,200,70,255),outline=(150,104,20,255),width=3)
def urna(d):
    for k in range(-8,26):d.polygon(s(k*60,0,k*60+30,0,k*60+30-300,760,k*60-300,760),fill=(0,0,0,60))
    def karta(x,y,a,zn):
        c,q=math.cos(math.radians(a)),math.sin(math.radians(a));P=lambda u,v:((x+u*c-v*q)*X,(y+u*q+v*c)*X)
        d.polygon([P(0,0),P(150,0),P(150,190),P(0,190)],fill=(255,250,236,255),outline=(30,20,20,255),width=6)
        for r in range(4):
            d.polygon([P(18,26+r*40),P(44,26+r*40),P(44,52+r*40),P(18,52+r*40)],outline=(30,20,20,255),width=5);d.line([P(58,39+r*40),P(132,39+r*40)],fill=(120,110,104,255),width=9)
            if r==zn:d.line([P(16,24+r*40),P(46,54+r*40)],fill=(216,16,42,255),width=11);d.line([P(46,24+r*40),P(16,54+r*40)],fill=(216,16,42,255),width=11)
    karta(10,60,-12,1);karta(440,40,10,0);karta(-40,330,8,2);karta(476,320,-9,3)
def atom(d):
    import random;r=random.Random(5)
    for _ in range(60):x,y,q=r.randint(0,600),r.randint(0,460),r.choice((2,3,4));d.ellipse(s(x,y,x+q,y+q),fill=(240,230,255,200))
    L=Image.new('RGBA',(W*X,H*X),(0,0,0,0))
    for a in(0,60,120):
        e=Image.new('RGBA',(W*X,H*X),(0,0,0,0));ImageDraw.Draw(e).ellipse(s(300-330,300-110,300+330,300+110),outline=(226,210,255,190),width=9);L.alpha_composite(e.rotate(a,center=(300*X,300*X)))
    d._image.alpha_composite(L)
    for a,rr in((20,330),(150,330),(265,330)):x,y=300+rr*math.cos(math.radians(a)),300+rr*.34*math.sin(math.radians(a));d.ellipse(s(x-15,y-15,x+15,y+15),fill=(255,214,92,255))
def zeszyt(d):
    for x in range(0,600,30):d.line(s(x,0,x,760),fill=(220,255,236,46),width=3)
    for y in range(0,760,30):d.line(s(0,y,600,y),fill=(220,255,236,46),width=3)
    d.line(s(70,0,70,760),fill=(255,120,120,150),width=5)
    for x,y,a in((14,70,-10),(440,50,9)):
        c,q=math.cos(math.radians(a)),math.sin(math.radians(a));P=lambda u,v:((x+u*c-v*q)*X,(y+u*q+v*c)*X)
        d.polygon([P(0,0),P(150,0),P(150,196),P(0,196)],fill=(255,252,240,255),outline=(20,50,34,255),width=6)
        for r in range(5):d.line([P(20,34+r*30),P(130,34+r*30)],fill=(120,140,128,255),width=7)
        d.line([P(-6,-6),P(156,202)],fill=(226,44,44,255),width=15);d.line([P(156,-6),P(-6,202)],fill=(226,44,44,255),width=15)
    f=F(46);d.text((86*X,300*X),'2+2',font=f,fill=(240,255,246,120));d.text((440*X,330*X),'a²+b²',font=F(34),fill=(240,255,246,120))
def boisko(d):
    for k in range(8):d.rectangle(s(k*80,0,k*80+40,760),fill=(255,255,255,22))
    d.ellipse(s(150,-150,450,150),outline=(255,255,255,220),width=8);d.line(s(0,0,600,0),fill=(255,255,255,220),width=16);d.rectangle(s(-10,430,110,760),outline=(255,255,255,220),width=8);d.rectangle(s(490,430,610,760),outline=(255,255,255,220),width=8)
    def pilka(x,y,r):
        d.ellipse(s(x-r,y-r,x+r,y+r),fill=(255,255,255,255),outline=(20,40,24,255),width=5)
        P=[(x+r*.38*math.cos(math.radians(-90+k*72)),y+r*.38*math.sin(math.radians(-90+k*72))) for k in range(5)];d.polygon([(a*X,b*X) for a,b in P],fill=(20,40,24,255))
        for k in range(5):a=math.radians(-90+k*72);d.line(s(x+r*.38*math.cos(a),y+r*.38*math.sin(a),x+r*.92*math.cos(a),y+r*.92*math.sin(a)),fill=(20,40,24,255),width=5)
    pilka(86,250,58);pilka(530,170,40)
    for x,c in((470,(255,214,92,255)),(520,(214,220,226,255)),(570,(214,140,80,255))):d.line(s(x,300,x,360),fill=(190,30,50,255),width=14);d.ellipse(s(x-26,350,x+26,402),fill=c,outline=(60,40,10,255),width=4)
def zaluzje(d):
    for y in range(0,760,44):d.polygon(s(0,y,600,y-14,600,y+12,0,y+26),fill=(0,0,0,120));d.line(s(0,y+26,600,y+12),fill=(214,226,240,60),width=3)
    for x in(70,530):
        d.ellipse(s(x-44,110,x+44,198),fill=(8,12,18,255),outline=(214,226,240,255),width=6);d.ellipse(s(x-15,128,x+15,158),fill=(214,226,240,255));d.polygon(s(x-9,150,x+9,150,x+15,184,x-15,184),fill=(214,226,240,255))
    f=F(30);tx='ŚCIŚLE TAJNE';st=Image.new('RGBA',(W*X,H*X),(0,0,0,0));q=ImageDraw.Draw(st);w=q.textlength(tx,font=f);q.rectangle((300*X-w/2-14*X,40*X,300*X+w/2+14*X,88*X),outline=(226,50,60,230),width=5*X//2);q.text((300*X-w/2,46*X),tx,font=f,fill=(226,50,60,230));d._image.alpha_composite(st.rotate(-5,center=(300*X,64*X)))
def konkrety(d):
    prom(d,300,400,(255,255,255,30),n=13)
    import random;r=random.Random(3)
    for col,x0 in enumerate((18,470)):
        d.rectangle(s(x0-8,30,x0+120,470),fill=(255,250,238,240))
        for k in range(10):
            y=46+k*42;d.rectangle(s(x0,y,x0+26,y+26),outline=(60,30,10,255),width=5);d.line(s(x0+38,y+13,x0+108,y+13),fill=(150,120,96,255),width=8)
            if r.random()<.32:d.line(s(x0+3,y+12,x0+11,y+22,x0+30,y-6),fill=(30,150,70,255),width=9,joint='curve')
    f=F(60);d.text((238*X,26*X),'100',font=f,fill=(255,246,224,130))
for n,p,bg,fn,lo,mid,hi in(('marszalek','58',('#c9962e','#4a2c08'),laska,'#2a1804','#b98a4a','#fff6da'),('domanski','68',('#1f8f7a','#0a2f2b'),budzet,'#06201d','#5fa898','#f0fff8'),
 ('dziemianowicz','76',('#e0567a','#5a1030'),serca,'#33081b','#c97890','#fff0f0'),('gawkowski','90',('#2f6df0','#0a1640'),cyfra,'#081030','#6f8fe0','#eef4ff'),
 ('hennig','128',('#6ec6e8','#bfe8c8'),wiatraki,'#0e3a2a','#6fae8c','#fbfff0'),('klimczak','162',('#f0a030','#8a5a3a'),droga,'#1c1c24','#9a8a78','#fff4dc'),
 ('mon','174',('#6f7f3f','#1c2410'),radar,'#12180a','#8a9660','#f6f8e0'),('krajewski','183',('#7ec4f0','#f2e08a'),pole,'#2a3a10','#a8a858','#fffbe0'),
 ('kukiz','200',('#e02a3a','#1a0a0c'),urna,'#120608','#b05a5a','#fff0e8'),('kulasek','201',('#7a4ad8','#1a0f40'),atom,'#120a30','#8f7ac8','#f6f0ff'),
 ('nowacka','263',('#2f6f52','#12301f'),zeszyt,'#0c2014','#6fa080','#fbfff0'),('rutnicki','317',('#35a84a','#0f4a22'),boisko,'#082a12','#6fb878','#f4fff0'),
 ('siemoniak','337',('#3a4658','#0a0e16'),zaluzje,'#070a10','#7a8698','#f0f4fa'),('premier','400',('#f58220','#7a2a08'),konkrety,'#3a1404','#d08a50','#fff4e0')):
    sklad(n,p+'.webp',(0,0,9999,9999),grad(*bg),fn,lo,mid,hi,top=96,sk=.84)
def rada(d):
    prom(d,300,420,(255,236,214,26),n=13)
    # puste krzesła po obu stronach stołu, każde z tabliczką resortu
    for x,L in((72,('MF','MON','MEN')),(528,('MZ','MSZ','MKiŚ'))):
        for k,n in enumerate(L):
            y=26+k*134;d.rounded_rectangle(s(x-46,y,x+46,y+104),radius=44,fill=(92,20,24,255),outline=(255,206,150,255),width=7);d.rounded_rectangle(s(x-30,y+16,x+30,y+80),radius=30,fill=(132,34,34,255))
            d.rounded_rectangle(s(x-58,y+82,x+58,y+122),radius=8,fill=(255,248,236,255),outline=(60,16,16,255),width=5);d.text((x*X,(y+102)*X),n,font=F(26),fill=(60,16,16,255),anchor='mm')
sklad('grabiec','grabiec',(0,0,9999,9999),grad('#d9583a','#4a0f16'),rada,'#2a080c','#c2705a','#fff0e0',top=84,sk=.86)
# --- Dynamic Gduo: dwóch posłów na jednym plakacie, a na sali każdy osobno ---
def komiks(d,t=((92,96,'ŁUP!',-1),(508,82,'BUM!',1))):
    for k in range(20):a=math.radians(k*18);d.polygon(s(300,360,300+900*math.cos(a-.08),360+900*math.sin(a-.08),300+900*math.cos(a+.08),360+900*math.sin(a+.08)),fill=(255,232,92,130))
    for y in range(0,750,26):
        for x in range((y//26%2)*13,600,26):r=2+5*y/750;d.ellipse(s(x-r,y-r,x+r,y+r),fill=(122,24,150,150))
    for x,y,n,_ in t:
        P=[]
        for k in range(24):a=math.radians(k*15);r=104 if k%2 else 66;P+=[(x+r*1.05*math.cos(a))*X,(y+r*.8*math.sin(a))*X]
        d.polygon(P,fill=(255,255,255,255));d.line(P+P[:2],fill=(40,8,56,255),width=12,joint='curve');d.text((x*X,y*X),n,font=F(44),fill=(214,30,70,255),anchor='mm')
def duo():
    if TYLKO and 'gduo' not in TYLKO:return
    G,W2=('gdula',(0,40,1280,1775)),('wieczorek',(0,30,1280,1827));im=grad('#ff9a2e','#a3187a').convert('RGBA');ov=Image.new('RGBA',(W*X,H*X),(0,0,0,0));komiks(ImageDraw.Draw(ov));im.alpha_composite(ov.resize((W,H),Image.LANCZOS))
    for (p,k),x,top,sk in((W2,214,96,.74),(G,-62,110,.74)):
        o=osoba(p,k,'#2a0838','#c2557e','#fff6d8');o=o.resize((int(o.width*sk),int(o.height*sk)),Image.LANCZOS);l=Image.new('RGBA',(W,H),(0,0,0,0));m=Image.new('RGBA',o.size,(255,255,255,255));m.putalpha(o.getchannel('A').filter(ImageFilter.MaxFilter(9)));l.paste(m,(x,top),m);im.alpha_composite(l);l=Image.new('RGBA',(W,H),(0,0,0,0));l.paste(o,(x,top),o);im.alpha_composite(l)
    im.convert('RGB').save(f'{out}/leg-gduo.webp',quality=86,method=6)
duo()
sklad('gdula','gdula',(0,40,1280,1775),grad('#ff9a2e','#a3187a'),lambda d:komiks(d,((92,96,'ŁUP!',-1),)),'#2a0838','#c2557e','#fff6d8',top=14,sk=1.04)
sklad('wieczorek','wieczorek',(0,30,1280,1827),grad('#ff9a2e','#a3187a'),lambda d:komiks(d,((508,96,'BUM!',1),)),'#2a0838','#c2557e','#fff6d8',top=14,sk=1.04)
