#!/bin/bash
# Ściąga kopie danych gry z serwera na ten komputer (poza repozytorium: są w nich sesje i klucze).
# Użycie: kopia.sh [katalog docelowy, domyślnie ~/kopie/sejmstone]
set -euo pipefail
CEL="${1:-$HOME/kopie/sejmstone}"; mkdir -p "$CEL"; chmod 700 "$CEL"
rsync -az sejmomat-vps:/var/backups/sejmstone/ "$CEL"/
echo "Kopie w $CEL:"; ls "$CEL" | tail -5
