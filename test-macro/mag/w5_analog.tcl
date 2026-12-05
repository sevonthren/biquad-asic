source wirelib.tcl
# net: aout   (XMS drain + resistor bottom end + aout pin)
r met1 95.895 32.0 97.4 32.4
r $VIA1 97.0 32.0 97.4 32.4
r met2  97.0 32.0 97.4 101.4
r met2  97.0 101.0 103.8 101.4
r $VIA1 100.65 101.0 101.05 101.4
r $VIA2 103.4 101.0 103.8 101.4
r met3  103.4 101.0 103.8 120.32
r met3  103.4 119.92 200 120.32
# net: ain   (resistor top end + ain pin)
r $VIA1 100.7 113.5 101.1 113.9
r met2  100.7 113.5 101.1 120.32
r $VIA2 100.7 119.92 101.1 120.32
r met3  0 119.92 101.1 120.32
save dummy_macro
drccount
