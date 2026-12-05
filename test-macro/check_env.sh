#!/usr/bin/env bash
cd "$(dirname "$0")"
source ./env.sh
ok(){ echo "  [ OK ] $1"; }
bad(){ echo "  [FAIL] $1"; FAIL=1; }
FAIL=0
echo "PDK_ROOT = ${PDK_ROOT:-<not found>}"
echo "PDK      = $PDK"
echo "--- tools ---"
for t in magic ngspice netgen-lvs klayout xschem; do
  if command -v $t >/dev/null; then ok "$t -> $(command -v $t)"; else bad "$t not found"; fi
done
echo "--- PDK files ---"
for f in "$MAGICRC" "$NETGEN_SETUP" \
         "$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"; do
  if [ -f "$f" ]; then ok "$f"; else bad "missing: $f"; fi
done
echo "--- display (needed for Magic GUI) ---"
echo "DISPLAY=${DISPLAY:-<empty>}   (WSLg normally sets this to :0)"
[ $FAIL -eq 0 ] && echo "All good." || echo "Fix the [FAIL] items before continuing."
