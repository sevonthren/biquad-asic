#!/usr/bin/env bash
# Sweeps process corner x temperature x supply for opamp2. Writes results_corners.csv.
# NOTE: the bias current is an ideal 10 uA source, so these results are optimistic
# compared with a real on-chip bias generator.
set -euo pipefail
cd "$(dirname "$0")"
export PDK="${PDK:-sky130A}"
export PDK_ROOT="${PDK_ROOT:-/usr/local/share/pdk}"
LIB="$PDK_ROOT/$PDK/libs.tech/ngspice/sky130.lib.spice"
[ -f "$LIB" ] || { echo "No sky130.lib.spice at $LIB"; exit 1; }
mkdir -p out
num () { sed -E 's/.*= *([-0-9.eE+]+).*/\1/'; }
CSV=results_corners.csv
echo "corner,temp_C,vdd,vout_V,gain_dB,gbw_MHz,pm_deg" > "$CSV"
for corner in tt ss ff sf fs; do
  for temp in -40 27 125; do
    for vdd in 1.62 1.8 1.98; do
      f="out/tb_${corner}_${temp}_${vdd}"
      sed -e "s|@MODELS@|$LIB|" -e "s|@OPAMP@|$PWD/opamp_2stage.spice|" \
          -e "s|@CORNER@|$corner|" -e "s|@TEMP@|$temp|" -e "s|@VDD@|$vdd|" \
          tb_opamp_corner.cir > "$f.cir"
      ( cd out && ngspice -b -o "$(basename "$f").log" "$(basename "$f").cir" >/dev/null 2>&1 || true )
      vo=$(grep -m1 '^v(out)' "$f.log" | num || true)
      g=$(grep -m1 'DC gain' "$f.log" | num || true)
      gb=$(grep -m1 'GBW' "$f.log" | num || true)
      pm=$(grep -m1 'Phase margin' "$f.log" | num || true)
      gbm=$(awk -v x="${gb:-0}" 'BEGIN{printf "%.3f", x/1e6}')
      echo "$corner,$temp,$vdd,${vo:-nan},${g:-nan},$gbm,${pm:-nan}" | tee -a "$CSV"
    done
  done
done
echo
echo "== worst cases =="
awk -F, 'NR>1 && $5!="nan" {
  if (min_g==""||$5<min_g){min_g=$5;lg=$1" "$2"C "$3"V"}
  if (min_b==""||$6<min_b){min_b=$6;lb=$1" "$2"C "$3"V"}
  if (min_p==""||$7<min_p){min_p=$7;lp=$1" "$2"C "$3"V"}
  if (max_p==""||$7>max_p){max_p=$7;lq=$1" "$2"C "$3"V"}
} END {
  printf "lowest gain : %s dB   at %s\n", min_g, lg
  printf "lowest GBW  : %s MHz  at %s\n", min_b, lb
  printf "lowest PM   : %s deg  at %s\n", min_p, lp
  printf "highest PM  : %s deg  at %s\n", max_p, lq }' "$CSV"
