#!/usr/bin/env bash
# Sweeps NMOS and PMOS (W = 10 um) at several channel lengths, then prints a gm/Id table.
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
[ -f "$LIB" ] || { echo "No sky130.lib.spice at $LIB"; exit 1; }
mkdir -p out
for L in 0.5 1 2; do
  sed -e "s|@MODELS@|$LIB|" -e "s|@L@|$L|g" -e "s|@W@|10|g" charz_gmid.cir > out/charz_L$L.cir
  ( cd out && ngspice -b -o "charz_L$L.log" "charz_L$L.cir" >/dev/null 2>&1 || true )
  [ -s "out/char_n_L$L.txt" ] || { echo "No data for L=$L, read out/charz_L$L.log"; exit 1; }
done
python3 gmid_table.py
