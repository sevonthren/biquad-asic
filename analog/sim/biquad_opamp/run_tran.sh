#!/usr/bin/env bash
# Large-signal transient + FFT of the transistor-level KHN biquad.
#   ./run_tran.sh            cases c1, c2, c3 at tt, 27 C, 1.8 V (detailed report each)
#   ./run_tran.sh stress     3 cases x 3 stress corners, summary table
#   ./run_tran.sh supply [CORNER TEMP]   c2 at 1.62/1.68/1.71/1.76/1.80 V (default sf, -40 C)
#   AMP=0.2 ./run_tran.sh    other input amplitude in volts (default 0.25 = 0.5 Vpp)
# UNTESTED against real ngspice/sky130 (only the scripting + analysis were tested on synthetic data).
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
OPAMP="$(cd ../opamp && pwd)/opamp_2stage.spice"
AMP="${AMP:-0.25}"
[ -f "$LIB" ]   || { echo "No sky130.lib.spice at $LIB"; exit 1; }
[ -f "$OPAMP" ] || { echo "No op-amp netlist at $OPAMP"; exit 1; }
mkdir -p out

# --- device margin lines: |Vds| - |Vdsat| for 7 devices of each of the 4 op-amps ---
: > out/tr_saves.txt; : > out/tr_lets.txt; MARGVECS=""
for a in sum i1 i2 n; do
  for d in m1:n m2:n m3:p m4:p m5:n m6a:p m7a:n; do
    n=${d%%:*}; t=${d##*:}; dev="@m.x${a}.x${n}.msky130_fd_pr__${t}fet_01v8"
    echo "  save ${dev}[vds] ${dev}[vdsat]" >> out/tr_saves.txt
    echo "  let mg_${a}_${n} = abs(${dev}[vds]) - abs(${dev}[vdsat])" >> out/tr_lets.txt
    MARGVECS="$MARGVECS mg_${a}_${n}"
  done
done

fill() {  # template outfile R QRA corner temp vdd f tstep tstop tag
  sed -e "s|@MODELS@|$LIB|g" -e "s|@OPAMP@|$OPAMP|g" -e "s|@R@|$3|g" -e "s|@QRA@|$4|g" \
      -e "s|@CORNER@|$5|g" -e "s|@TEMP@|$6|g" -e "s|@VDD@|$7|g" -e "s|@F@|$8|g" -e "s|@AMP@|$AMP|g" \
      -e "s|@TSTEP@|$9|g" -e "s|@TSTOP@|${10}|g" -e "s|@TAG@|${11}|g" -e "s|@MARGVECS@|$MARGVECS|g" "$1" |
  awk -v sf=out/tr_saves.txt -v lf=out/tr_lets.txt '
    /^[ \t]*@DEVSAVES@[ \t]*$/ { while ((getline l < sf) > 0) print l; close(sf); next }
    /^[ \t]*@DEVLETS@[ \t]*$/  { while ((getline l < lf) > 0) print l; close(lf); next }
    1' > "$2"
}

run_case() {  # name f0 R QRA Q corner temp vdd mode(verbose|row)
  local name=$1 f0=$2 R=$3 QRA=$4 Q=$5 corner=$6 temp=$7 vdd=$8 mode=$9
  local tag="${name}_${corner}_${temp}_${vdd}"
  local tstep tstop
  tstep=$(awk -v f="$f0" 'BEGIN{printf "%.4g", 1/(f*200)}')
  tstop=$(awk -v f="$f0" -v q="$Q" 'BEGIN{printf "%.6g", 12*q/(3.14159265*f)+10/f}')
  rm -f out/tran_"$tag"_*.dat
  fill tb_biquad_tran.cir "out/tran_$tag.cir" "$R" "$QRA" "$corner" "$temp" "$vdd" "$f0" "$tstep" "$tstop" "$tag"
  echo "  running ngspice: $tag  (tstop $tstop s, step $tstep s; no time limit; watch: tail -f out/tran_$tag.log)" >&2
  ( cd out && ngspice -b -o "tran_$tag.log" "tran_$tag.cir" </dev/null >/dev/null 2>&1 ) \
    || echo "  -> ended with an error (exit $?); see out/tran_$tag.log" >&2
  if [ ! -s "out/tran_${tag}_v.dat" ]; then
    echo "  no data for $tag - last 25 lines of out/tran_$tag.log:" >&2; tail -25 "out/tran_$tag.log" >&2 || true
    return 0
  fi
  if [ "$mode" = verbose ]; then
    python3 analyze_tran.py "$tag" --f0 "$f0" --q "$Q" --amp "$AMP" || echo "  analysis failed for $tag (message above)"; echo
  else
    printf '%-4s %-3s %5s %5s | ' "$name" "$corner" "$temp" "$vdd"
    python3 analyze_tran.py "$tag" --f0 "$f0" --q "$Q" --amp "$AMP" --brief || echo "analysis failed"
  fi
}

CASES="c1 5000 3.1831Meg 200k 1.0
c2 20000 795.77k 500k 2.0
c3 1000 15.915Meg 110k 0.7"

if [ "${1:-typical}" = "stress" ]; then
  printf '%-4s %-3s %5s %5s | %7s %7s %7s | %8s | %-22s | %-13s %-13s\n' case crn T_C Vdd "THDbp%" "THDlp%" "THDhp%" "gain_dB" "worst margin mV (dev)" "bp min..max" "sp min..max"
  for c in "sf -40 1.62" "fs -40 1.62" "sf 125 1.62"; do
    set -- $c
    while read -r name f0 R QRA Q; do run_case "$name" "$f0" "$R" "$QRA" "$Q" "$1" "$2" "$3" row; done <<< "$CASES"
  done
elif [ "${1:-}" = "supply" ]; then
  # THD of the worst-case filter (c2) versus supply, at one corner/temperature (default sf, -40 C)
  corner="${2:-sf}"; temp="${3:--40}"
  printf '%-4s %-3s %5s %5s | %7s %7s %7s | %8s | %-22s | %-13s %-13s\n' case crn T_C Vdd "THDbp%" "THDlp%" "THDhp%" "gain_dB" "worst margin mV (dev)" "bp min..max" "sp min..max"
  for vdd in 1.62 1.68 1.71 1.76 1.80; do
    run_case c2 20000 795.77k 500k 2.0 "$corner" "$temp" "$vdd" row
  done
else
  while read -r name f0 R QRA Q; do run_case "$name" "$f0" "$R" "$QRA" "$Q" tt 27 1.8 verbose; done <<< "$CASES"
fi
