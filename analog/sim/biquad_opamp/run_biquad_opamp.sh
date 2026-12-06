#!/usr/bin/env bash
# Runs the transistor-level biquad for three (f0, Q) cases and compares with the Python model.
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
OPAMP="$(cd ../opamp && pwd)/opamp_2stage.spice"
[ -f "$LIB" ]   || { echo "No sky130.lib.spice at $LIB"; exit 1; }
[ -f "$OPAMP" ] || { echo "No op-amp netlist at $OPAMP"; exit 1; }
mkdir -p out
val () { grep -m1 "^$1 =" "out/$2.log" | sed -E 's/.*= *([-0-9.eE+]+).*/\1/' || true; }
echo "ngspice, transistor-level op-amps"
printf '%5s %10s %9s | %16s %8s %9s %9s\n' case "f0 design" "Q design" "f0 (BP ph=0)" Q "LP@f0/50" "notch dB"
# name  f0(Hz)  R(ohm)    QRA(ohm)  Qdesign
while read -r name f0 R QRA Q; do
  flo=$(awk -v f="$f0" 'BEGIN{printf "%g", f/50}')
  f1=$(awk -v f="$f0" 'BEGIN{printf "%g", f*0.9}')
  f2=$(awk -v f="$f0" 'BEGIN{printf "%g", f*1.1}')
  sed -e "s|@MODELS@|$LIB|" -e "s|@OPAMP@|$OPAMP|" -e "s|@R@|$R|" -e "s|@QRA@|$QRA|" \
      -e "s|@FLO@|$flo|" -e "s|@F1@|$f1|" -e "s|@F2@|$f2|" biquad_opamp.cir > "out/$name.cir"
  ( cd out && ngspice -b -o "$name.log" "$name.cir" >/dev/null 2>&1 || true )
  printf '%5s %10s %9s | %16s %8s %9s %9s\n' "$name" "$f0" "$Q" \
     "$(val f0 $name)" "$(val Q $name)" "$(val LPLO $name)" "$(val NOTCHDB $name)"
done <<CASES
c1 5000  3.1831Meg 200k 1.0
c2 20000 795.77k   500k 2.0
c3 1000  15.915Meg 110k 0.7
CASES
echo
python3 expect.py
