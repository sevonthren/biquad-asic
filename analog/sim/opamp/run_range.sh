#!/usr/bin/env bash
# Input-range (follower) and output-swing (inverting) tests for opamp2.
#   ./run_range.sh          typical corner (tt, 27 C, 1.8 V), detailed report
#   ./run_range.sh all      5 corners x 3 temperatures x 3 supplies, writes results_range.csv
# UNTESTED against real ngspice/sky130 (only the scripting was tested with a fake ngspice).
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
OPAMP="$PWD/opamp_2stage.spice"
[ -f "$LIB" ]   || { echo "No sky130.lib.spice at $LIB"; exit 1; }
[ -f "$OPAMP" ] || { echo "No op-amp netlist at $OPAMP"; exit 1; }
mkdir -p out

# --- generate the device-quantity lines (same order as DEVS in analyze_range.py) ---
DEVS="m1:n m2:n m3:p m4:p m5:n m6a:p m7a:n"
: > out/devsaves.txt; : > out/devlets.txt; DEVVECS=""
for d in $DEVS; do
  n=${d%%:*}; t=${d##*:}; mdl="sky130_fd_pr__${t}fet_01v8"
  echo "  save @m.xop.x${n}.m${mdl}[id] @m.xop.x${n}.m${mdl}[vds] @m.xop.x${n}.m${mdl}[vdsat]" >> out/devsaves.txt
  for q in id vds vdsat; do
    echo "  let ${n}_${q} = @m.xop.x${n}.m${mdl}[${q}]" >> out/devlets.txt
    DEVVECS="$DEVVECS ${n}_${q}"
  done
done

fill() {  # template outfile corner temp vdd tag
  sed -e "s|@MODELS@|$LIB|" -e "s|@OPAMP@|$OPAMP|" -e "s|@CORNER@|$3|" \
      -e "s|@TEMP@|$4|" -e "s|@VDD@|$5|" -e "s|@TAG@|$6|" -e "s|@DEVVECS@|$DEVVECS|" "$1" |
  awk -v sf=out/devsaves.txt -v lf=out/devlets.txt '
    /^[ \t]*@DEVSAVES@[ \t]*$/ { while ((getline l < sf) > 0) print l; close(sf); next }
    /^[ \t]*@DEVLETS@[ \t]*$/ { while ((getline l < lf) > 0) print l; close(lf); next }
    1' > "$2"
}

run_one() {  # corner temp vdd tag
  rm -f out/follower_"$4"_*.dat out/swing_"$4"_*.dat
  fill tb_range_follower.cir  "out/follower_$4.cir" "$1" "$2" "$3" "$4"
  fill tb_swing_inverting.cir "out/swing_$4.cir"    "$1" "$2" "$3" "$4"
  for k in follower swing; do
    echo "  running ngspice: $k  ($4) - no time limit; to watch it: tail -f out/${k}_$4.log" >&2
    ( cd out && ngspice -b -o "${k}_$4.log" "${k}_$4.cir" >/dev/null 2>&1 ) \
      || echo "  -> $k ended with an error (exit $?); see out/${k}_$4.log" >&2
  done
}

if [ "${1:-typical}" = "all" ]; then
  CSV=results_range.csv
  echo "corner,temp_C,vdd,in_lo_V,in_hi_V,in_ok,out_lo_V,out_hi_V,out_ok" > "$CSV"
  for corner in tt ss ff sf fs; do for temp in -40 27 125; do for vdd in 1.62 1.8 1.98; do
    tag="${corner}_${temp}_${vdd}"
    run_one "$corner" "$temp" "$vdd" "$tag"
    f=$(python3 analyze_range.py follower "$tag" --brief 2>/dev/null || echo "nan nan nan")
    s=$(python3 analyze_range.py swing    "$tag" --brief 2>/dev/null || echo "nan nan nan")
    echo "$corner,$temp,$vdd,$(echo $f | tr ' ' ','),$(echo $s | tr ' ' ',')" | tee -a "$CSV"
  done; done; done
  echo; echo "== worst cases over all 45 points =="
  awk -F, 'NR>1 && $4!="nan" { if(l==""||$4>l){l=$4;nl=$1" "$2"C "$3"V"}
      if(h==""||$5<h){h=$5;nh=$1" "$2"C "$3"V"} }
    NR>1 && $7!="nan" { if(sl==""||$7>sl){sl=$7;nsl=$1" "$2"C "$3"V"}
      if(sh==""||$8<sh){sh=$8;nsh=$1" "$2"C "$3"V"} }
    NR>1 && $6=="FAIL" {f++} NR>1 && $9=="FAIL" {g++}
    END { printf "input range, worst low edge  : %s V  (%s)\n", l, nl
          printf "input range, worst high edge : %s V  (%s)\n", h, nh
          printf "output swing, worst low edge : %s V  (%s)\n", sl, nsl
          printf "output swing, worst high edge: %s V  (%s)\n", sh, nsh
          printf "points failing the input-range need: %d, output-swing need: %d\n", f+0, g+0 }' "$CSV"
else
  tag="tt_27_1.8"
  run_one tt 27 1.8 "$tag"
  if ! ls out/follower_${tag}_*_v.dat >/dev/null 2>&1; then
    echo "no data written - look at out/follower_${tag}.log:"; grep -iE "error|no such|singular|converge" out/follower_${tag}.log | head -20 || true; exit 1
  fi
  python3 analyze_range.py follower "$tag"
  echo
  python3 analyze_range.py swing "$tag"
fi