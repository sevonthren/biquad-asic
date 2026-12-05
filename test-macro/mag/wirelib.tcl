# Helper procs for the wiring scripts. All coordinates are microns.
# Contact layer names. If Magic says a name is unknown, change it here
# (alternatives: viali=mcon/m1contact, via1=m2contact, via2=m3contact, via3=m4contact).
set VIALI viali
set VIA1  via1
set VIA2  via2
set VIA3  via3

# Metal margin around every via1/via2/via3 tile (the metals must extend past the contact).
set MARGIN 0.1

proc pad {layer x1 y1 x2 y2} {
    global MARGIN
    set a [expr {$x1 - $MARGIN}]
    set b [expr {$y1 - $MARGIN}]
    set c [expr {$x2 + $MARGIN}]
    set d [expr {$y2 + $MARGIN}]
    box values ${a}um ${b}um ${c}um ${d}um
    paint $layer
}

proc r {layer x1 y1 x2 y2} {
    global VIA1 VIA2 VIA3
    box values ${x1}um ${y1}um ${x2}um ${y2}um
    if {[catch {paint $layer} err]} { puts "!!! paint $layer at $x1 $y1 $x2 $y2 failed: $err" }
    # contacts also get metal pads that stick out past the contact on both layers
    if       {$layer eq $VIA1} { pad met1 $x1 $y1 $x2 $y2; pad met2 $x1 $y1 $x2 $y2
    } elseif {$layer eq $VIA2} { pad met2 $x1 $y1 $x2 $y2; pad met3 $x1 $y1 $x2 $y2
    } elseif {$layer eq $VIA3} { pad met3 $x1 $y1 $x2 $y2; pad met4 $x1 $y1 $x2 $y2 }
}

proc drccount {} {
    drc catchup
    puts "=== DRC (cell, count): [drc listall count]"
}
