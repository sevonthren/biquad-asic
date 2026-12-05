#!/usr/bin/env bash
# Quick sanity check of the LEF Magic produced.
cd "$(dirname "$0")/.."
F=macro/dummy_macro.lef
[ -f "$F" ] || { echo "$F not found - run ./mag/magic.sh export first"; exit 1; }
echo "--- size / pins / obstruction ---"
grep -nE "^\s*(MACRO|SIZE|ORIGIN|PIN|DIRECTION|USE|OBS)\b" "$F"
echo
echo "Expect: SIZE 200.000 BY 200.000, 5 PINs (VDDA VSSA ain aout ctrl),"
echo "        USE POWER/GROUND on VDDA/VSSA, USE SIGNAL on the others, and an OBS section."
