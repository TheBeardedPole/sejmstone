#!/bin/bash
# Pokazuje opinie graczy zapisane na serwerze gry (najnowsze na końcu). Użycie: opinie.sh [ile ostatnich]
set -euo pipefail
ssh sejmomat-vps "tail -n ${1:-50} /var/lib/sejmstone/opinie.jsonl 2>/dev/null" | python3 -c '
import sys,json
for l in sys.stdin:
    o=json.loads(l)
    print("%s  [%s]  %s / %s\n  %s\n  (%s)\n"%(o["kiedy"][:16],o.get("rodzaj") or "-",o.get("nick") or "(gość)",o.get("zap") or "-",o["tekst"],o.get("gdzie")))'
