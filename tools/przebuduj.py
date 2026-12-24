#!/usr/bin/env python3
"""Buduje data.js i mps.webp od zera i pokazuje, co zmieni się na kartach. Bez --zapisz niczego w grze nie rusza.
usage: python3 tools/przebuduj.py <repo Sejmomatu albo katalog z rozpakowanym wyciągiem> [--zapisz] [--commit=…] [--dzien=RRRR-MM-DD]

Z repo bierze dane przez git archive (repo zostaje nietknięte) z commita "baza" w poprawki.json. Kroki: build_data.py,
augment_v3.py, tools/loko.py. Ręczne poprawki (funkcje w Sejmie, urzędy, zmiany klubu, opisy ustaw) są w poprawki.json.
Nowsze dane: --commit i --dzien na próbę, a gdy wynik jest dobry, wpisz je do "baza". Przedtem odśwież tools/mp_api.json
(api.sejm.gov.pl/sejm/term10/MP) i przejrzyj poprawki.json: skrypt wypisze urzędy, które nie zgadzają się z danymi."""
import sys,os,json,re,glob,shutil,subprocess,tempfile,collections,datetime
GRA=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
arg=[a for a in sys.argv[1:] if not a.startswith('--')];opc=dict((a[2:].split('=',1)+[''])[:2] for a in sys.argv[1:] if a.startswith('--'))
if len(arg)!=1 or set(opc)-{'zapisz','commit','dzien'}:sys.exit(__doc__)
if opc.get('commit') and not opc.get('dzien'):sys.exit('Do --commit podaj też --dzien, czyli dzień tych danych.')
P=json.load(open(GRA+'/poprawki.json'));B=P['baza'];commit=opc.get('commit') or B['commit']
dzien=opc.get('dzien') or B['dzien'];dzien2=opc.get('dzien') or B['dzien_zgodnosci']
PLIKI=['data/mps.json','data/committees.json','data/questions.json','data/votings','data/speeches','data/past_terms.json','data/ai/bills.json','data/election_2023.json','static/foto']
czytaj=lambda p:json.loads((lambda s:s[s.index('=')+1:].rstrip().rstrip(';'))(open(p).read()))

def etykiety(S):
    """Te same progi co na początku index.html: Wagarowicz, Buntownik, mównica, Lokomotywa."""
    C=S['cards'];pc=lambda a,v:sum(x<v for x in a)/len(a)
    A=[c['abs'] for c in C];R=[c['reb'] for c in C if c['c']!='niez.'];M=[c['sp'] for c in C];L=[c.get('lr') or 0 for c in C];o={}
    for c in C:
        a,r,m,l=pc(A,c['abs']),0 if c['c']=='niez.' else pc(R,c['reb']),pc(M,c['sp']),pc(L,c.get('lr') or 0)
        o[c['id']]=[x for x in(('Wagarowicz' if a>=r else 'Buntownik') if max(a,r)>=.85 else '','Polemika' if m>=.95 else 'Ad vocem' if m>=.85 else 'Milczek' if m<.15 else '','Wielka lokomotywa' if l>=.98 else 'Lokomotywa' if l>=.9 else '') if x]
    return o

def urzedy(D,S):
    """Ślady urzędu z ostatniego roku (wystąpienia, stenogram, podpisy pod odpowiedziami) kontra karty."""
    od=(datetime.date.fromisoformat(dzien)-datetime.timedelta(days=365)).isoformat();dawno=(datetime.date.fromisoformat(dzien)-datetime.timedelta(days=60)).isoformat();C={c['id']:c for c in S['cards']};N={};slad={};posel={}
    for c in S['cards']:
        w=c['n'].split()
        for n in{c['n'],w[0]+' '+w[-1]}:N[n]=None if n in N else c['id']   # bez drugiego imienia; dwuznaczne odpada
    N={n:i for n,i in N.items() if i};im='|'.join(sorted(map(re.escape,N),key=len,reverse=True))
    urz=r'(?:Prezes Rady Ministrów|Wiceprezes Rady Ministrów|Minister(?!stw)|Sekretarz Stanu|Podsekretarz Stanu)';okrzyk=re.compile(r'\(('+urz+r'[^():.!?]{0,120}) ('+im+'):')
    def dopisz(i,d,co):
        if d>slad.get(i,('',))[0]:slad[i]=(d,co)
    for f in sorted(glob.glob(D+'/speeches/*.json')):
        s=json.load(open(f))
        if not od<=s['date']<=dzien:continue
        for t in s['statements']:
            fn=t.get('function') or '';i=t.get('mp') or next((i for n,i in N.items() if n in (t.get('name') or '')),None)
            if i in C and re.match(urz,fn):dopisz(i,s['date'],fn)
            elif i in C and fn=='Poseł':posel[i]=s['date']
            for m in okrzyk.finditer(re.sub(r'\s+',' ',t.get('text') or '')):dopisz(N[m[2]],s['date'],m[1])
    q=json.load(open(D+'/questions.json'))
    for x in q if isinstance(q,list) else [x for v in q.values() if isinstance(v,list) for x in v]:
        for r in x.get('replies') or []:
            m=re.match('('+urz+r'.*?)[ -]+('+im+')$',(r.get('from') or '').strip(),re.I)
            if m and od<=(r.get('date') or '')<=dzien and m[2] in N:dopisz(N[m[2]],r['date'],m[1])
    out=[]
    for i,c in C.items():
        rz=c['pw'] in('pm','minister','deputy');s=slad.get(i);wpis=next((u for u in P['urzedy'] if u['id']==i),None)
        if str(i) in P['bez_urzedu']:continue
        if s and not rz:out.append(f"  {c['n']} ({i}): karta bez urzędu, a {s[0]} jako „{s[1]}”; ostatnio jako poseł: {posel.get(i,'nigdy w tym roku')}")
        elif rz and not wpis and (not s or posel.get(i,'')>s[0] and s[0]<dawno):out.append(f"  {c['n']} ({i}): karta ma urząd „{c['off']}”, ostatni ślad: {s[0] if s else 'brak'}; ostatnio jako poseł: {posel.get(i,'nigdy w tym roku')}")
    return out

with tempfile.TemporaryDirectory(prefix='sejmstone-') as T:
    zr=os.path.abspath(os.path.expanduser(arg[0]))
    if subprocess.run(['git','-C',zr,'rev-parse','-q','--verify',commit+'^{commit}'],capture_output=True).returncode==0 and not os.path.exists(zr+'/mps.json') and os.path.exists(zr+'/.git'):
        os.mkdir(T+'/zr');a=subprocess.Popen(['git','-C',zr,'archive',commit,*PLIKI],stdout=subprocess.PIPE);subprocess.run(['tar','-x','-C',T+'/zr'],stdin=a.stdout,check=True)
        if a.wait():sys.exit('git archive się nie udał')
        zr=T+'/zr';print('dane z commita',commit)
    D=zr if os.path.exists(zr+'/mps.json') else zr+'/data';foto=os.path.join(os.path.dirname(D),'static/foto')
    brak=[p for p in PLIKI if not os.path.exists(os.path.join(os.path.dirname(D),p))]
    if brak:sys.exit('W wyciągu brakuje: '+', '.join(brak))
    N=T+'/data.js'
    for k in([GRA+'/build_data.py',D,N,foto,'--dzien='+dzien],[GRA+'/augment_v3.py',D,N,'--dzien='+dzien2],[GRA+'/tools/loko.py',N,GRA+'/tools/mp_api.json',D+'/election_2023.json']):
        r=subprocess.run([sys.executable,*k],capture_output=True,text=True)
        if r.returncode:sys.exit(f'{k[0]} nie przeszedł:\n{r.stderr}')
        for l in r.stdout.splitlines():
            if l.startswith('poprawki:'):print(l)
    S,X=czytaj(N),czytaj(GRA+'/data.js');a={c['id']:c for c in X['cards']};b={c['id']:c for c in S['cards']};E,F=etykiety(X),etykiety(S);pola=collections.Counter()
    for i in{**a,**b}:
        if i not in a or i not in b:print(('nowa karta: ' if i in b else 'znika karta: ')+(b.get(i) or a[i])['n']);continue
        x,y=dict(a[i],etykiety=E[i]),dict(b[i],etykiety=F[i]);z={k:(x.get(k),y.get(k)) for k in{**x,**y} if x.get(k)!=y.get(k)};pola.update(z.keys())
        if z:print(f"{y['n']} ({i}, {y['c']}): "+'; '.join(f'{k} {p} → {n}' for k,(p,n) in z.items()))
    for x in X['bills']:
        y=next((y for y in S['bills'] if y['t']==x['t']),{})
        if x!=y:print('ustawa',x['t'],{k:(x.get(k),y.get(k)) for k in{**x,**y} if x.get(k)!=y.get(k)})
    for k in{**X['meta'],**S['meta']}:
        if X['meta'].get(k)!=S['meta'].get(k):print('meta',k,X['meta'].get(k),'→',S['meta'].get(k))
    ident=lambda p:open(T+'/'+p,'rb').read()==open(GRA+'/'+p,'rb').read()
    print(f"\n{len(b)} posłów, zmienione pola: {dict(pola) or 'żadne'}; data.js {'identyczny co do bajtu' if ident('data.js') else 'inny'}, mps.webp {'identyczny' if ident('mps.webp') else 'inny'}")
    u=urzedy(D,S)
    if u:print('\nUrzędy do sprawdzenia ręcznie (wpisz do poprawki.json: "urzedy" albo "bez_urzedu"):',*u,sep='\n')
    # czego nie wolno zapisać
    rola=collections.Counter(c['role'] for c in b.values());bl=[]
    if rola['marshal']!=1:bl.append(f"marszałków: {rola['marshal']}, a musi być jeden")
    bl+=[f"{o['n']} ({o['id']}) ma funkcję w poprawki.json, ale nie ma karty o tym nazwisku" for o in P['funkcje']['osoby']+P['urzedy'] if b.get(o['id'],{}).get('n')!=o['n']]
    ile=collections.Counter(c['c'] for c in b.values() if c['role']=='chair');bl+=[f'klub {k} ma {n} przewodniczących' for k,n in ile.items() if n>1]
    if any('lr' not in c for c in b.values()):bl.append('brak pola lr (Lokomotywa)')
    if bl:sys.exit('\nNIE ZAPISUJĘ:\n  '+'\n  '.join(bl))
    if 'zapisz' in opc:
        for p in('data.js','mps.webp'):shutil.copyfile(T+'/'+p,GRA+'/'+p)
        print('\nZapisane: data.js, mps.webp')
