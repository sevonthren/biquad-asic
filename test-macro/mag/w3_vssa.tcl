source wirelib.tcl
# net: VSSA   (XMN source, XMS source, 3 guard rings, left met4 stripe)
r met1 55.895 31.0 95.685 31.3
r $VIALI 56.495 31.05 56.665 31.25
r $VIALI 94.915 31.05 95.085 31.25
r met1 74.85 26.0 75.15 31.3
r met1 40.4 26.0 75.15 26.4
r $VIA1 40.4 26.0 40.8 26.4
r met2  40.4 26.0 41.5 26.4
r $VIA2 41.1 26.0 41.5 26.4
r met3  41.1 26.0 42.2 26.4
r $VIA3 41.8 26.0 42.2 26.4
# resistor guard ring
r met1 40.4 107.9 100.2 108.3
r $VIALI 99.915 108.05 100.085 108.25
r $VIA1 40.4 107.9 40.8 108.3
r met2  40.4 107.9 41.5 108.3
r $VIA2 41.1 107.9 41.5 108.3
r met3  41.1 107.9 42.2 108.3
r $VIA3 41.8 107.9 42.2 108.3
save dummy_macro
drccount
