#!/usr/bin/env python3
"""Lokomotywy liczone względem własnej listy: głosy posła podzielone przez średnią pozostałych zwycięzców z tej samej listy w okręgu.
Gdy był jedynym z listy: przez medianę pozostałych zwycięzców w okręgu, a karta dostaje sam=1, żeby opis mówił o okręgu, nie o liście.
Dopisuje pola lr i sam do data.js. Lista to prawdziwy komitet z 2023 roku (kandydat o tej samej liczbie głosów i nazwisku w okręgu), nie dzisiejszy klub.
usage: loko.py <data.js> <mp_api.json z api.sejm.gov.pl/sejm/term10/MP> <election_2023.json z Sejmomatu>; zwykle uruchamia go tools/przebuduj.py"""
import json,sys,statistics as st
f,api,wyb=sys.argv[1:4];raw=open(f).read();pre,js=raw.split('=',1);d=json.loads(js.rstrip().rstrip(';'))
mps=next(v for v in d.values() if isinstance(v,list) and v and isinstance(v[0],dict) and 'rar' in v[0])
A={m['id']:m for m in json.load(open(api))};KAND=json.load(open(wyb))['candidates']
def lista(m):
    k=[x for x in KAND[str(m['districtNum'])] if x[4]==m.get('numberOfVotes')]
    if len(k)>1:k=[x for x in k if x[2].lower().split('-')[0] in m['firstLastName'].lower()]
    if len(k)!=1:sys.exit(f"loko.py: brak listy z 2023 roku dla {m['firstLastName']} (okręg {m['districtNum']}, {m.get('numberOfVotes')} głosów)")
    return k[0][0]
W=[(m,lista(m)) for m in A.values() if m.get('oathDate')=='2023-11-13' and m.get('numberOfVotes')]
for c in mps:
    a=A.get(c['id']);nv=c.get('nv') or 0
    if not a or not nv:c['lr']=0;continue
    k=lista(a);okr=[(m['numberOfVotes'],l) for m,l in W if m['id']!=a['id'] and m['districtNum']==a['districtNum']];o=[v for v,l in okr if l==k]
    sam=not o
    if sam:o=[v for v,l in okr]
    # jedyny zwycięzca z listy: mediana okręgu, żeby jeden rekordzista (Tusk w Warszawie) nie zaniżał wszystkim
    c['lr']=round(nv/(st.median(o) if sam else st.mean(o)),2) if o else 1
    if sam:c['sam']=1
open(f,'w').write(pre+'='+json.dumps(d,ensure_ascii=False,separators=(',',':'))+';\n')
