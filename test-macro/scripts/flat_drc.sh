#!/usr/bin/env bash
# DRC on the exported GDS, flattened (this is closer to what the chip-level checks see).
set -euo pipefail
cd "$(dirname "$0")/.."
source ./env.sh
rm -rf drc_flat && mkdir drc_flat && cd drc_flat
magic -dnull -noconsole -rcfile "$MAGICRC" <<TCL
gds read ../macro/dummy_macro.gds
load dummy_macro
flatten dummy_flat
load dummy_flat
select top cell
drc catchup
puts "FLAT DRC (cell, count): [drc listall count]"
puts "FLAT DRC reasons: [drc listall why]"
quit -noprompt
TCL
