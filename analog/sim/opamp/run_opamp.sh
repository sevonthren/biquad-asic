#!/usr/bin/env bash
# Runs the open-loop testbench for opamp2 at the typical corner.
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
[ -f "$LIB" ] || { echo "No sky130.lib.spice at $LIB"; exit 1; }
mkdir -p out
sed -e "s|@MODELS@|$LIB|" -e "s|@OPAMP@|$PWD/opamp_2stage.spice|" tb_opamp_ac.cir > out/tb_opamp_run.cir
( cd out && ngspice -b -o ngspice_opamp.log tb_opamp_run.cir >/dev/null 2>&1 || true )
grep -E "v\(|@m\.|DC gain|GBW|Phase margin|rror" out/ngspice_opamp.log \
  || { echo "no results - read out/ngspice_opamp.log"; exit 1; }
