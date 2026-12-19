#!/bin/bash
# Szuka wzorców wychodzenia z meczów rankingowych na serwerze gry (kto regularnie oddaje mecze temu samemu rywalowi).
# Użycie: porzucenia.sh [ile dni wstecz, domyślnie 30]. Tylko czyta dziennik; nic nikomu nie odbiera.
set -uo pipefail
cd "$(dirname "$0")/../.."
ssh sejmomat-vps python3 - /var/lib/sejmstone "${1:-30}" < tools/porzucenia.py
