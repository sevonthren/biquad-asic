# Sets the macro boundary to 200 x 200 um.
# Magic's "property" command takes units of 0.01 um here, but writes the file in
# units of 0.005 um, so 20000 here becomes 40000 in the .mag file (= 200 um).
property FIXED_BBOX {0 0 20000 20000}
save dummy_macro
puts "FIXED_BBOX now: [property FIXED_BBOX]   (expect 0 0 40000 40000)"
