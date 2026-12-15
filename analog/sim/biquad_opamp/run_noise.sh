#!/usr/bin/env bash
# Noise of the transistor-level biquad for cases c1, c2, c3 (one ngspice launch per case).
#   ./run_noise.sh                  typical corner (tt, 27 C, 1.8 V)
#   ./run_noise.sh sf 125 1.62      another corner / temperature / supply
#   LABEL=intx2 P_I1="w1=24" P_I2="w1=24" P_N="w1=24" ./run_noise.sh     op-amp size variant (P_SUM, P_I1, P_I2, P_N are
#                                   instance parameters for the summer, the two integrators and the notch op-amp; LABEL names the run)
#   python3 compare_noise.py base intx2     compare finished runs side by side (typical corner; options: --corner --temp --vdd)
# Each launch takes about as long as any other (about 130 s on the user's machine) plus a little for the noise analyses.
# UNTESTED against real ngspice/sky130 (only the scripting and analysis were tested on synthetic data).
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
OPAMP="$(cd ../opamp && pwd)/opamp_2stage.spice"
[ -f "$LIB" ]   || { echo "No sky130.lib.spice at $LIB"; exit 1; }
[ -f "$OPAMP" ] || { echo "No op-amp netlist at $OPAMP"; exit 1; }
[ -f analyze_noise.py ] && [ -f predict_noise.py ] || { echo "analyze_noise.py and predict_noise.py must be in this folder"; exit 1; }
CORNER="${1:-tt}"; TEMP="${2:-27}"; VDD="${3:-1.8}"
LB=""; [ -n "${LABEL:-}" ] && LB="${LABEL}_"
NODES="hp bp lp notch"
mkdir -p out

fill() {  # template outfile R QRA
  sed -e "s|@MODELS@|$LIB|g" -e "s|@OPAMP@|$OPAMP|g" -e "s|@CORNER@|$CORNER|g" -e "s|@TEMP@|$TEMP|g" \
      -e "s|@VDD@|$VDD|g" -e "s|@R@|$3|g" -e "s|@QRA@|$4|g" \
      -e "s|@PSUM@|${P_SUM:-}|g" -e "s|@PI1@|${P_I1:-}|g" -e "s|@PI2@|${P_I2:-}|g" -e "s|@PN@|${P_N:-}|g" "$1" |
  awk -v nf=out/noise_block.txt '/^[ \t]*@NOISEBLOCK@[ \t]*$/ { while ((getline l < nf) > 0) print l; close(nf); next } 1' > "$2"
}

K=0; TOTAL=3; T00=$(date +%s)
run_case() {  # name f0 R QRA
  local name=$1 f0=$2 R=$3 QRA=$4 tag node i=0 t0
  tag="${name}_${LB}${CORNER}_${TEMP}_${VDD}"
  : > out/noise_block.txt
  for node in $NODES; do
    i=$((i+1))
    {
      echo "  noise v($node) Vin dec 10 1 10Meg"
      echo "  echo \"PLOTS \$plots CURRENT \$curplot\""
      echo "  setplot noise$((2*i-1))"
      echo "  wrdata noise_${tag}_$node.dat onoise_spectrum inoise_spectrum"
      echo "  setplot noise$((2*i))"
      echo "  echo \"RES $node onoise_total \$&onoise_total\""
      echo "  echo \"RES $node inoise_total \$&inoise_total\""
    } >> out/noise_block.txt
  done
  rm -f out/noise_${tag}_*.dat "out/noise_$tag.log"
  fill tb_biquad_noise.cir "out/noise_$tag.cir" "$R" "$QRA"
  echo "  [start] $tag   (watch: tail -f out/noise_$tag.log)" >&2
  t0=$(date +%s)
  ( cd out && ngspice -b -o "noise_$tag.log" "noise_$tag.cir" </dev/null >/dev/null 2>&1 ) \
    || echo "  -> ended with an error (exit $?); see out/noise_$tag.log" >&2
  K=$((K+1))
  echo "  [done ] $tag in $(( $(date +%s) - t0 ))s   (case $K/$TOTAL, elapsed $(( ($(date +%s) - T00) / 60 ))m$(( ($(date +%s) - T00) % 60 ))s)" >&2
  if ! ls out/noise_${tag}_*.dat >/dev/null 2>&1; then
    echo "  no spectrum files written for $tag - last 25 lines of out/noise_$tag.log:" >&2; tail -25 "out/noise_$tag.log" >&2 || true
    return 0
  fi
  echo; echo "######## case $name  ($CORNER, $TEMP C, $VDD V) ${LABEL:+variant $LABEL: summer=[${P_SUM:-}] int1=[${P_I1:-}] int2=[${P_I2:-}] notch=[${P_N:-}]}"
  python3 analyze_noise.py "$tag" --case "$name" --temp "$TEMP" || echo "  analysis failed for $tag (message above)"
}

CASES="c1 5000 3.1831Meg 200k
c2 20000 795.77k 500k
c3 1000 15.915Meg 110k"
while read -r name f0 R QRA; do run_case "$name" "$f0" "$R" "$QRA"; done <<< "$CASES"
