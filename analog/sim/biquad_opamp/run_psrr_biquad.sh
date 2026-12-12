#!/usr/bin/env bash
# Supply rejection of the transistor-level biquad (typical corner: tt, 27 C, 1.8 V).
#   ./run_psrr_biquad.sh                 cases c1, c2, c3 x VCM {ideal, tracking}
#   ./run_psrr_biquad.sh filtered        VCM = divider + capacitor  (VCM_R, VCM_C; default 500k, 1n)
#   ./run_psrr_biquad.sh buffered        VCM = quiet 0.9 V reference + opamp2 unity buffer
#   ./run_psrr_biquad.sh all             all four VCM modes
#   add the word 'detail' for per-node tables with absolute ripple gains
#   example: VCM_R=1Meg VCM_C=2n ./run_psrr_biquad.sh filtered detail
# Needs ../opamp/analyze_psrr.py and ../opamp/opamp_2stage.spice.
# UNTESTED against real ngspice/sky130 (only the scripting and analysis were tested on synthetic data).
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
OPAMP="$(cd ../opamp && pwd)/opamp_2stage.spice"
ANALYZE="$(cd ../opamp && pwd)/analyze_psrr.py"
[ -f "$LIB" ] && [ -f "$OPAMP" ] && [ -f "$ANALYZE" ] || { echo "missing sky130 lib, op-amp netlist or analyze_psrr.py"; exit 1; }
mkdir -p out
NODES="hp bp lp notch"
CORNER=tt; TEMP=27; VDD=1.8
VCM_R="${VCM_R:-500k}"; VCM_C="${VCM_C:-1n}"

DETAIL=""; MODES=""
for a in "$@"; do
  case $a in
    detail) DETAIL=1;;
    ideal|tracking|filtered|buffered) MODES="$MODES $a";;
    all) MODES="ideal tracking filtered buffered";;
    *) echo "unknown argument: $a"; exit 1;;
  esac
done
[ -n "$MODES" ] || MODES="ideal tracking"

fill() {  # template outfile R QRA acin acdd acss
  sed -e "s|@MODELS@|$LIB|g" -e "s|@OPAMP@|$OPAMP|g" -e "s|@CORNER@|$CORNER|g" -e "s|@TEMP@|$TEMP|g" \
      -e "s|@VDD@|$VDD|g" -e "s|@R@|$3|g" -e "s|@QRA@|$4|g" \
      -e "s|@ACIN@|$5|g" -e "s|@ACDD@|$6|g" -e "s|@ACSS@|$7|g" "$1" |
  awk -v mf=out/meas_block.txt -v vf=out/vcm_block.txt '
    /^[ \t]*@MEASBLOCK@[ \t]*$/ { while ((getline l < mf) > 0) print l; close(mf); next }
    /^[ \t]*@VCMLINE@[ \t]*$/   { while ((getline l < vf) > 0) print l; close(vf); next }
    1' > "$2"
}

run_case() {  # name f0 R QRA mode
  local name=$1 f0=$2 R=$3 QRA=$4 mode=$5 label tag run acs ain add ass t0
  label=$mode
  case $mode in
    ideal)    echo "Vcm vcm 0 0.9" > out/vcm_block.txt;;
    tracking) echo "Evcm vcm vss vdd vss 0.5" > out/vcm_block.txt;;
    filtered) printf '%s\n' "Rvt vdd vcm $VCM_R" "Rvb vcm vss $VCM_R" "Cvc vcm vss $VCM_C" ".nodeset v(vcm)=0.9" > out/vcm_block.txt
              label="filtered-R${VCM_R}-C${VCM_C}";;
    buffered) printf '%s\n' "Vref vref 0 DC 0.9" "Xvcm vref vcm vcm vdd vss opamp2" ".nodeset v(vcm)=0.9" > out/vcm_block.txt;;
  esac
  tag="${name}_${label}_${CORNER}_${TEMP}_${VDD}"
  # frequencies: a fixed list plus f0/2, f0 and 2 f0 of this case
  local freqs
  freqs=$( { echo 100 1000 5000 20000 100000 1000000; awk -v f="$f0" 'BEGIN{printf "%d\n%d\n%d\n", f/2, f, 2*f}'; } | sort -n | uniq )
  : > out/meas_block.txt; local i=0 n f
  for n in $NODES; do for f in $freqs; do
    i=$((i+1))
    echo "  meas ac m$i find vdb($n) at=$f" >> out/meas_block.txt
    echo "  echo \"RES $n $f \$&m$i\"" >> out/meas_block.txt
  done; done
  for run in sig vdd vss; do
    case $run in sig) acs="1 0 0";; vdd) acs="0 1 0";; vss) acs="0 0 1";; esac
    read -r ain add ass <<< "$acs"
    rm -f "out/bpsrr_${tag}_$run.log"
    fill tb_biquad_psrr.cir "out/bpsrr_${tag}_$run.cir" "$R" "$QRA" "$ain" "$add" "$ass"
    echo "  [start] $tag ($run)   (watch: tail -f out/bpsrr_${tag}_$run.log)" >&2
    t0=$(date +%s)
    ( cd out && ngspice -b -o "bpsrr_${tag}_$run.log" "bpsrr_${tag}_$run.cir" </dev/null >/dev/null 2>&1 ) \
      || echo "  -> ended with an error (exit $?); see out/bpsrr_${tag}_$run.log" >&2
    echo "  [done ] $tag ($run) in $(( $(date +%s) - t0 ))s" >&2
  done
  K=$((K+1)); echo "  ==> case $K/$TOTAL simulated ($tag); elapsed $(( ($(date +%s) - T0) / 60 ))m$(( ($(date +%s) - T0) % 60 ))s" >&2
  echo; echo "######## case $name (f0 = $f0 Hz), VCM = $label"
  python3 "$ANALYZE" bpsrr "$tag" ${DETAIL:+--detail} || { echo "analysis failed; tail of the signal log:"; tail -12 "out/bpsrr_${tag}_sig.log"; }
}

CASES="c1 5000 3.1831Meg 200k
c2 20000 795.77k 500k
c3 1000 15.915Meg 110k"
TOTAL=$(( $(echo $MODES | wc -w) * 3 )); K=0; T0=$(date +%s)
for mode in $MODES; do
  while read -r name f0 R QRA; do run_case "$name" "$f0" "$R" "$QRA" "$mode"; done <<< "$CASES"
done
