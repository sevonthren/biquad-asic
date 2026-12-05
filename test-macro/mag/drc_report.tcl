# Summarise the DRC errors of the cell being edited, grouped by rule.
# In Magic's console:   :source drc_report.tcl
# Also writes drc_report.txt (next to the .mag files) so you can paste it.
drc catchup
set res [drc listall why]
set out [open drc_report.txt w]
set total 0
foreach {rule boxes} $res {
    set n [llength $boxes]
    incr total $n
    set line "$n tiles : $rule"
    puts $line
    puts $out $line
    set k 0
    foreach b $boxes {
        if {$k >= 4} break
        lassign $b x1 y1 x2 y2
        set s [format "      um: %.3f %.3f  %.3f %.3f" [expr {$x1/200.0}] [expr {$y1/200.0}] [expr {$x2/200.0}] [expr {$y2/200.0}]]
        puts $s
        puts $out $s
        incr k
    }
}
puts "TOTAL error tiles in this cell: $total"
puts $out "TOTAL error tiles in this cell: $total"
close $out
