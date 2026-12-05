#!/usr/bin/env bash
# Usage: ./sim/run_sim.sh          batch run, prints PASS/CHECK
#        ./sim/run_sim.sh plot     run and leave ngspice open so you can plot
set -euo pipefail
cd "$(dirname "$0")/.."
source ./env.sh
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
[ -f "$LIB" ] || LIB="$PDK_ROOT/$PDK/libs.tech/combined/sky130.lib.spice"
[ -f "$LIB" ] || { echo "Cannot find sky130.lib.spice under $PDK_ROOT"; exit 1; }
mkdir -p sim/out
sed "s|@MODELS@|$LIB|" sim/tb_dummy.spice > sim/out/tb_run.spice
cd sim/out
if [ "${1:-}" = "plot" ]; then
  echo "At the ngspice prompt try:  plot v(ain) v(aout) v(ctrl)    (then 'quit')"
  ngspice tb_run.spice
else
  ngspice -b -o ngspice.log tb_run.spice || true
  grep -E "pp\(|attenuation|RESULT|Error|error" ngspice.log || { echo "No results found - open sim/out/ngspice.log"; exit 1; }
fi
