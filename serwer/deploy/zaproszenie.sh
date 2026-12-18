#!/bin/bash
# Dodaje kod zaproszenia na serwerze gry i go wypisuje. Użycie: zaproszenie.sh "dla kogo"   (bez argumentu: lista kodów)
set -euo pipefail
ssh sejmomat-vps python3 - "${1:-}" <<'PY'
import json,os,secrets,sys
p='/var/lib/sejmstone/zaproszenia.json'
try: z=json.load(open(p))
except Exception: z={}
kto=sys.argv[1] if len(sys.argv)>1 else ''
if not kto:
    for k,v in z.items(): print(k,'-',v)
    sys.exit()
A='ABCDEFGHJKLMNPRSTUWXYZ23456789'
k=''.join(secrets.choice(A) for _ in range(8))
z[k]=kto
json.dump(z,open(p+'.tmp','w'),ensure_ascii=False,indent=1);os.replace(p+'.tmp',p)
import shutil;shutil.chown(p,'sejmstone','sejmstone');os.chmod(p,0o600)
print(k)
PY
