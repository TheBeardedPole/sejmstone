#!/bin/bash
# Wgrywa strony gry na sejmomat.pl/sejmstone (same pliki statyczne; serwer gry jest na VPS, adres w strona/serwer.js).
set -euo pipefail
cd "$(dirname "$0")/../.."
set -a; . ~/projects/civic/radamiasta/config.env; set +a
RS="ssh -o BatchMode=yes -o ConnectTimeout=20 -p $SSH_PORT -i ${SSH_KEY/#\~/$HOME}"
CEL="$SSH_USER@$SSH_HOST:domains/sejmomat.pl/public_html/sejmstone/"
rsync -az --delete -e "$RS" --include='index.html' --include='data.js' --include='foto.js' --include='glosy.js' --include='*.webp' --include='*.mp3' --include='*.svg' \
  --include='glos/' --include='glos/*.mp3' --include='p/' --include='*.woff2' --include='udostepnij.jpg' --include='ikona-180.png' --exclude='serwer.js' --exclude='*' ./ "$CEL"
rsync -az -e "$RS" serwer/deploy/strona/serwer.js "$CEL"
