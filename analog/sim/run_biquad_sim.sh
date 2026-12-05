#!/usr/bin/env bash
# Runs the biquad netlist twice: near-ideal op-amps, then A0 = 1000 with GBW = 5 MHz.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
run_case () {   # name A0 GBW
  sed -e "s|@A0@|$2|" -e "s|@GBW@|$3|" biquad_ideal_opamp.cir > "out/biquad_$1.cir"
  ( cd out && ngspice -b -o "ngspice_$1.log" "biquad_$1.cir" >/dev/null 2>&1 || true )
  echo "=== case: $1  (A0=$2, GBW=$3 Hz) ==="
  grep -E "f0 \(|Q  \(|low-pass|high-pass|notch minimum|rror" "out/ngspice_$1.log" \
     || echo "no results: read out/ngspice_$1.log"
}
run_case ideal 1e6 1e12
run_case real  1000 5e6
echo
echo "Python model predicts: ideal  Q=1.000 f0~5000 (grid) | real  Q=1.003 f0~4998"
