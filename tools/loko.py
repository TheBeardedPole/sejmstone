#!/usr/bin/env python3
"""Lokomotywy liczone względem własnej listy: głosy posła podzielone przez średnią pozostałych zwycięzców z tej samej listy w okręgu
(gdy był jedynym z listy: przez medianę pozostałych zwycięzców w okręgu). Dopisuje pole lr do data.js.
Lista = komitet z 2023 roku odtworzony z klubu; posłowie, którzy zmienili obóz, mogą trafić do złej listy.
usage: loko.py <data.js> <mp_api.json z api.sejm.gov.pl/sejm/term10/MP>"""
import json,sys,statistics as st
f,api=sys.argv[1:3];raw=open(f).read();pre,js=raw.split('=',1);d=json.loads(js.rstrip().rstrip(';'))
mps=next(v for v in d.values() if isinstance(v,list) and v and isinstance(v[0],dict) and 'rar' in v[0])
A={m['id']:m for m in json.load(open(api))}
KOM={'PiS':'PiS','RozwojPlus':'PiS','Demokracja':'PiS','KO':'KO','PSL-TD':'TD','Polska2050':'TD','Polska2050-TD':'TD','Centrum':'TD','Lewica':'Lew','Razem':'Lew','Konfederacja':'Konf','Konfederacja_KP':'Konf'}
W=[m for m in A.values() if m.get('oathDate')=='2023-11-13' and m.get('numberOfVotes')]
for c in mps:
    a=A.get(c['id']);nv=c.get('nv') or 0
    if not a or not nv:c['lr']=0;continue
    k=KOM.get(a['club']);o=[m['numberOfVotes'] for m in W if m['id']!=a['id'] and m['districtNum']==a['districtNum'] and k and KOM.get(m['club'])==k]
    sam=not o
    if sam:o=[m['numberOfVotes'] for m in W if m['id']!=a['id'] and m['districtNum']==a['districtNum']]
    # jedyny zwycięzca z listy: mediana okręgu, żeby jeden rekordzista (Tusk w Warszawie) nie zaniżał wszystkim
    c['lr']=round(nv/(st.median(o) if sam else st.mean(o)),2) if o else 1
open(f,'w').write(pre+'='+json.dumps(d,ensure_ascii=False,separators=(',',':'))+';\n')
