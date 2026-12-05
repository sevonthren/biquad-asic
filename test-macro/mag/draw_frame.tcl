# Creates mag/dummy_macro.mag containing ONLY the frame:
#   - fixed 200 x 200 um boundary
#   - VSSA / VDDA power stripes on met4
#   - ctrl / ain / aout signal pins on met3
# You add the devices and wiring by hand in the Magic GUI afterwards.
# (All coordinates in microns.)

load dummy_macro

proc rect {layer x1 y1 x2 y2} {
    box values ${x1}um ${y1}um ${x2}um ${y2}um
    paint $layer
}

proc make_pin {name layer x1 y1 x2 y2 use class} {
    rect $layer $x1 $y1 $x2 $y2
    label $name
    select area labels
    port make
    port use $use
    port class $class
    select clear
}

# --- pins -------------------------------------------------------------
make_pin VSSA met4  40    2      43    198    ground bidirectional
make_pin VDDA met4  157   2      160   198    power  bidirectional
make_pin ctrl met3  0     59.68  1     60.68  signal input
make_pin ain  met3  0     119.62 1     120.62 signal bidirectional
make_pin aout met3  199   119.62 200   120.62 signal bidirectional

# --- fixed boundary (this becomes the LEF SIZE) ------------------------

property FIXED_BBOX {0 0 40000 40000}

save dummy_macro
puts "FRAME DONE: wrote dummy_macro.mag"
quit -noprompt
