#!/bin/bash
# Wgrywa grę i serwer na VPS i restartuje usługę. Konta i config zostają w /var/lib/sejmstone.
set -euo pipefail
cd "$(dirname "$0")/../.."
rsync -az --delete --include='index.html' --include='data.js' --include='foto.js' --include='glosy.js' --include='*.webp' --include='*.mp3' --include='*.svg' \
  --include='glos/' --include='glos/*.mp3' --include='p/' --include='*.woff2' --include='udostepnij.jpg' --include='ikona-180.png' --include='serwer/' --include='serwer/serwer.mjs' --exclude='*' ./ sejmomat-vps:/opt/sejmstone/
ssh sejmomat-vps 'systemctl restart sejmstone && sleep 1 && systemctl is-active sejmstone && curl -s --retry 8 --retry-connrefused --retry-delay 1 localhost:8791/api/ping'
