#!/usr/bin/env bash
# Copy your existing ~/mstest project into test-macro/, leaving out generated files.
# Usage: scripts/import_mstest.sh ~/mstest
set -euo pipefail
SRC="${1:?usage: $0 path/to/mstest}"
DEST="$(cd "$(dirname "$0")/.." && pwd)/test-macro"
mkdir -p "$DEST"
rsync -a \
  --exclude 'sim/out/' --exclude 'drc_flat/' --exclude 'lvs/' \
  --exclude 'mag/*.ext' --exclude 'mag/*.nodes' --exclude 'mag/*.sim' \
  --exclude 'mag/*.res.ext' --exclude 'mag/dummy_macro.spice' \
  --exclude 'drc_report.txt' --exclude '.gitkeep' \
  "$SRC"/ "$DEST"/
echo "Imported into $DEST"
