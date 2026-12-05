# Checks DRC, extracts the netlist for LVS, writes GDS and LEF.
# Run via ./mag/magic.sh export
load dummy_macro
select top cell

drc catchup
puts "DRC (cell, error count): [drc listall count]"

extract do local
extract all
ext2spice lvs
ext2spice
puts "Wrote mag/dummy_macro.spice (extracted netlist)"

gds write ../macro/dummy_macro.gds
lef write ../macro/dummy_macro.lef -hide
puts "Wrote macro/dummy_macro.gds and macro/dummy_macro.lef"
puts "EXPORT DONE"
quit -noprompt
