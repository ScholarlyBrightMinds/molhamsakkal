#!/bin/bash
# Print about.html to Molham-Sakkal-CV.pdf. Run after build_site.py whenever the CV page changes.
# Set CHROME if Chrome is somewhere else.
set -euo pipefail
cd "$(dirname "$0")"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=4000 \
  --user-data-dir="$(mktemp -d)" --print-to-pdf="$PWD/Molham-Sakkal-CV.pdf" "file://$PWD/about.html" 2>/dev/null
echo "wrote Molham-Sakkal-CV.pdf"
