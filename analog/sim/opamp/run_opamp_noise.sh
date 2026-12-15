#!/usr/bin/env bash
# Noise breakdown of opamp2 (follower) for size variants, in ONE ngspice launch.
#   ./run_opamp_noise.sh                  typical corner (tt, 27 C, 1.8 V)
#   ./run_opamp_noise.sh fs -40 1.62      another corner / temperature / supply
# Variants (label: instance parameters) are defined below; the first one must be the baseline.
# UNTESTED against real ngspice/sky130 (only the scripting and analysis were tested on synthetic data).
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
OPAMP="$PWD/opamp_2stage.spice"
[ -f "$LIB" ]   || { echo "No sky130.lib.spice at $LIB"; exit 1; }
[ -f "$OPAMP" ] || { echo "No op-amp netlist at $OPAMP"; exit 1; }
[ -f analyze_opamp_noise.py ] || { echo "analyze_opamp_noise.py must be in this folder"; exit 1; }
CORNER="${1:-tt}"; TEMP="${2:-27}"; VDD="${3:-1.8}"
TAG="${CORNER}_${TEMP}_${VDD}"
mkdir -p out

VARIANTS=("base:" "w1x2:w1=24" "w1x4:w1=48" "m3l2:w3=16 l3=2" "w1x2m3l2:w1=24 w3=16 l3=2")
: > out/onz_instances.txt; : > out/onz_op.txt; : > out/onz_noise.txt; : > out/onz_variants.txt
k=0; n=0
for v in "${VARIANTS[@]}"; do
  k=$((k+1)); label="${v%%:*}"; params="${v#*:}"
  echo "$label|$params" >> out/onz_variants.txt
  {
    echo "Xa$k inp o$k o$k vdd 0 opamp2 $params"
    echo "Cl$k o$k 0 12p"
    echo "Rl$k o$k vcm 100k"
  } >> out/onz_instances.txt
  m5="@m.xa$k.xm5.msky130_fd_pr__nfet_01v8"; m1="@m.xa$k.xm1.msky130_fd_pr__nfet_01v8"
  {
    echo "  let off$k = (v(o$k) - 0.9) * 1000"
    echo "  let m5m$k = (abs(${m5}[vds]) - abs(${m5}[vdsat])) * 1000"
    echo "  let m1m$k = (abs(${m1}[vds]) - abs(${m1}[vdsat])) * 1000"
    echo "  let tl$k = v(xa$k.tail)"
    echo "  let i5$k = ${m5}[id] * 1e6"
    echo "  echo \"OP $label offset_mV \$&off$k\""
    echo "  echo \"OP $label m5_margin_mV \$&m5m$k\""
    echo "  echo \"OP $label m1_margin_mV \$&m1m$k\""
    echo "  echo \"OP $label tail_V \$&tl$k\""
    echo "  echo \"OP $label i_m5_uA \$&i5$k\""
  } >> out/onz_op.txt
  for band in "spec dec 10 1 10Meg" "lo dec 20 10 1k" "mid dec 20 1k 100k"; do
    n=$((n+1)); read -r bname sweep <<< "$band"
    summ=""; [ "$k" = 1 ] && [ "$bname" != spec ] && summ=" 5"      # per-device summaries in the log, baseline bands only
    {
      echo "  noise v(o$k) Vp $sweep$summ"
      if [ "$bname" = spec ]; then
        echo "  setplot noise$((2*n-1))"
        echo "  wrdata onz_${TAG}_${label}_spec.dat onoise_spectrum inoise_spectrum"
        [ "$k" = 1 ] && echo "  write onz_${TAG}_${label}_specplot.raw all" && echo "  echo \"DISPLAY-SPECTRA-PLOT\"" && echo "  display"
      fi
      echo "  setplot noise$((2*n))"
      [ "$k" = 1 ] && [ "$bname" = lo ] && echo "  echo \"DISPLAY-TOTALS-PLOT\"" && echo "  display"
      echo "  echo \"RES $label $bname onoise_total \$&onoise_total\""
      echo "  write onz_${TAG}_${label}_$bname.raw all"
    } >> out/onz_noise.txt
  done
done

rm -f out/onz_${TAG}_*  "out/onz_$TAG.log"
sed -e "s|@MODELS@|$LIB|g" -e "s|@OPAMP@|$OPAMP|g" -e "s|@CORNER@|$CORNER|g" -e "s|@TEMP@|$TEMP|g" -e "s|@VDD@|$VDD|g" tb_noise_opamp.cir |
awk -v i=out/onz_instances.txt -v o=out/onz_op.txt -v z=out/onz_noise.txt '
  /^[ \t]*@INSTANCES@[ \t]*$/ { while ((getline l < i) > 0) print l; close(i); next }
  /^[ \t]*@OPBLOCK@[ \t]*$/   { while ((getline l < o) > 0) print l; close(o); next }
  /^[ \t]*@NOISEBLOCK@[ \t]*$/{ while ((getline l < z) > 0) print l; close(z); next }
  1' > "out/onz_$TAG.cir"
echo "  [start] op-amp noise, ${#VARIANTS[@]} variants ($TAG)   (watch: tail -f out/onz_$TAG.log)" >&2
t0=$(date +%s)
( cd out && ngspice -b -o "onz_$TAG.log" "onz_$TAG.cir" </dev/null >/dev/null 2>&1 ) \
  || echo "  -> ended with an error (exit $?); see out/onz_$TAG.log" >&2
echo "  [done ] in $(( $(date +%s) - t0 ))s" >&2
if ! ls out/onz_${TAG}_*_spec.dat >/dev/null 2>&1; then
  echo "  no spectrum files written - last 30 lines of out/onz_$TAG.log:" >&2; tail -30 "out/onz_$TAG.log" >&2; exit 1
fi
python3 analyze_opamp_noise.py "$TAG" || echo "  analysis failed (message above)"
