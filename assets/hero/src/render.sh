#!/usr/bin/env bash
# Renders the README hero banner from hero.html -> ../mozg-outreach.webp
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
google-chrome --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files \
  --virtual-time-budget=3000 --window-size=1600,678 --screenshot="$tmp/h.png" "file://$here/hero.html" 2>/dev/null
python3 -c 'import sys;from PIL import Image;Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2],quality=88,method=6)' "$tmp/h.png" "$here/../mozg-outreach.webp"
echo "rendered $here/../mozg-outreach.webp"
