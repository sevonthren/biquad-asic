#!/usr/bin/env bash
# Supply rejection (PSRR) of opamp2 as a unity-gain follower.
#   ./run_psrr.sh          typical corner (tt, 27 C, 1.8 V): table of signal gain, ripple gain, PSRR+ and PSRR-
#   ./run_psrr.sh all      45 corner/temperature/supply points -> results_psrr.csv + worst cases
#   ./run_psrr.sh one sf 27 1.62      a single corner point with the full per-frequency table
#   ./run_psrr.sh supply sf 27        PSRR versus supply (1.62-1.98 V) at one corner/temperature
#   PAR=1 ./run_psrr.sh all    same, but the 3 simulations of each point run in parallel (needs spare CPU cores)
# PSRR (dB) = signal gain minus ripple gain, both measured in the same circuit; higher is better.
# UNTESTED against real ngspice/sky130 (only the scripting and analysis were tested on synthetic data).
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
OPAMP="$PWD/opamp_2stage.spice"
[ -f "$LIB" ]   || { echo "No sky130.lib.spice at $LIB"; exit 1; }
[ -f "$OPAMP" ] || { echo "No op-amp netlist at $OPAMP"; exit 1; }
mkdir -p out

FREQS="10 100 1000 5000 20000 100000 1000000"
: > out/meas_block.txt; i=0
for f in $FREQS; do
  i=$((i+1))
  echo "  meas ac m$i find vdb(out) at=$f" >> out/meas_block.txt
  echo "  echo \"RES out $f \$&m$i\"" >> out/meas_block.txt
done

fill() {  # template outfile corner temp vdd acin acdd acss
  sed -e "s|@MODELS@|$LIB|g" -e "s|@OPAMP@|$OPAMP|g" -e "s|@CORNER@|$3|g" -e "s|@TEMP@|$4|g" \
      -e "s|@VDD@|$5|g" -e "s|@ACIN@|$6|g" -e "s|@ACDD@|$7|g" -e "s|@ACSS@|$8|g" "$1" |
  awk -v mf=out/meas_block.txt '/^[ \t]*@MEASBLOCK@[ \t]*$/ { while ((getline l < mf) > 0) print l; close(mf); next } 1' > "$2"
}

sim_one() {  # corner temp vdd tag run
  local run=$5 acs ain add ass t0 dt
  case $run in sig) acs="1 0 0";; vdd) acs="0 1 0";; vss) acs="0 0 1";; esac
  read -r ain add ass <<< "$acs"
  rm -f "out/psrr_$4_$run.log"
  fill tb_psrr_opamp.cir "out/psrr_$4_$run.cir" "$1" "$2" "$3" "$ain" "$add" "$ass"
  echo "  [start] $4 ($run)   (watch: tail -f out/psrr_$4_$run.log)" >&2
  t0=$(date +%s)
  ( cd out && ngspice -b -o "psrr_$4_$run.log" "psrr_$4_$run.cir" </dev/null >/dev/null 2>&1 ) \
    || echo "  -> $4 ($run) ended with an error (exit $?); see out/psrr_$4_$run.log" >&2
  dt=$(( $(date +%s) - t0 ))
  echo "  [done ] $4 ($run) in ${dt}s" >&2
}

run_one() {  # corner temp vdd tag   (set PAR=1 to run the three simulations of a point in parallel)
  local run
  for run in sig vdd vss; do
    if [ -n "${PAR:-}" ]; then sim_one "$1" "$2" "$3" "$4" "$run" & else sim_one "$1" "$2" "$3" "$4" "$run"; fi
  done
  wait
}

if [ "${1:-typical}" = "all" ]; then
  CSV=results_psrr.csv
  echo "corner,temp_C,vdd,psrrP_1k,psrrP_20k,psrrP_100k,psrrM_1k,psrrM_20k,psrrM_100k" > "$CSV"
  N=45; k=0; T0=$(date +%s)
  for corner in tt ss ff sf fs; do for temp in -40 27 125; do for vdd in 1.62 1.8 1.98; do
    tag="${corner}_${temp}_${vdd}"
    run_one "$corner" "$temp" "$vdd" "$tag"
    b=$(python3 analyze_psrr.py psrr "$tag" --brief 2>/dev/null || echo "nan nan nan nan nan nan")
    echo "$corner,$temp,$vdd,$(echo $b | tr ' ' ',')" | tee -a "$CSV"
    k=$((k+1)); el=$(( $(date +%s) - T0 ))
    echo "  ==> point $k/$N finished ($tag); elapsed $((el/60))m$((el%60))s, roughly $(( el*(N-k)/k/60 )) min left" >&2
  done; done; done
  echo; echo "== worst (lowest) PSRR over all 45 points, dB =="
  awk -F, 'NR>1 { for (c=4; c<=9; c++) if ($c!="nan" && (m[c]==""||$c+0<m[c]+0)) { m[c]=$c; w[c]=$1" "$2"C "$3"V" } }
    END { split("PSRR+ 1k|PSRR+ 20k|PSRR+ 100k|PSRR- 1k|PSRR- 20k|PSRR- 100k", n, "|");
          for (c=4; c<=9; c++) printf "%-11s %7.2f dB  (%s)\n", n[c-3], m[c], w[c] }' "$CSV"
elif [ "${1:-}" = "one" ]; then
  corner="${2:?usage: ./run_psrr.sh one CORNER TEMP VDD}"; temp="${3:?usage: ./run_psrr.sh one CORNER TEMP VDD}"; vdd="${4:?usage: ./run_psrr.sh one CORNER TEMP VDD}"
  tag="${corner}_${temp}_${vdd}"
  run_one "$corner" "$temp" "$vdd" "$tag"
  python3 analyze_psrr.py psrr "$tag" --detail || { echo "analysis failed; see the logs in out/"; tail -15 "out/psrr_${tag}_sig.log"; }
elif [ "${1:-}" = "supply" ]; then
  corner="${2:-sf}"; temp="${3:-27}"
  printf '%-6s %5s %5s | %8s %8s %8s | %8s %8s %8s\n' corner T_C Vdd "PSRR+ 1k" "20k" "100k" "PSRR- 1k" "20k" "100k"
  for vdd in 1.62 1.68 1.71 1.76 1.8 1.98; do
    tag="${corner}_${temp}_${vdd}"
    run_one "$corner" "$temp" "$vdd" "$tag"
    b=$(python3 analyze_psrr.py psrr "$tag" --brief 2>/dev/null || echo "nan nan nan nan nan nan")
    read -r p1 p2 p3 m1 m2 m3 <<< "$b"
    printf '%-6s %5s %5s | %8s %8s %8s | %8s %8s %8s\n' "$corner" "$temp" "$vdd" "$p1" "$p2" "$p3" "$m1" "$m2" "$m3"
  done
else
  tag="tt_27_1.8"
  run_one tt 27 1.8 "$tag"
  python3 analyze_psrr.py psrr "$tag" --detail || { echo "analysis failed; see the logs in out/"; tail -15 "out/psrr_${tag}_sig.log"; }
fi
