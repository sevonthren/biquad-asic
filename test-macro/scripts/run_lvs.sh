#!/usr/bin/env bash
# LVS: extracted layout netlist vs. hand-written schematic netlist
set -euo pipefail
cd "$(dirname "$0")/.."
source ./env.sh
[ -f mag/dummy_macro.spice ] || { echo "Run ./mag/magic.sh export first"; exit 1; }
mkdir -p lvs
# Magic does not write a width for the fixed-width res_high_po_1p41, so the LVS
# copy of the schematic must not carry "w=1.41" on the resistor line either.
sed -E '/res_high_po_1p41/ s/ w=1\.41//' macro/dummy_macro_schematic.spice > lvs/schematic_for_lvs.spice
netgen-lvs -batch lvs \
  "mag/dummy_macro.spice dummy_macro" \
  "lvs/schematic_for_lvs.spice dummy_macro" \
  "$NETGEN_SETUP" lvs/comp.out > lvs/netgen_stdout.log 2>&1 || true
echo "--- verdict ---"
grep -E "Circuits match uniquely|do not match|Final result|mismatch|roperty errors|no matching property" lvs/comp.out | head -20 || true
echo "Full report: lvs/comp.out"
