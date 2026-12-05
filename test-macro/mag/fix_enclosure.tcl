# Re-issues every via1/via2/via3 contact so wirelib.tcl adds metal pads around it.
# Safe to run on the existing layout: repainting a contact changes nothing else.
source wirelib.tcl
# via1
r $VIA1 55.59 58.9 55.99 59.3
r $VIA1 54.95 33.95 55.35 34.35
r $VIA1 95.59 33.95 95.99 34.35
r $VIA1 40.4 26.0 40.8 26.4
r $VIA1 40.4 107.9 40.8 108.3
r $VIA1 157.4 71.45 157.8 71.85
r $VIA1 97.0 32.0 97.4 32.4
r $VIA1 100.65 101.0 101.05 101.4
r $VIA1 100.7 113.5 101.1 113.9
# via2
r $VIA2 55.59 59.98 55.99 60.38
r $VIA2 41.1 26.0 41.5 26.4
r $VIA2 41.1 107.9 41.5 108.3
r $VIA2 158.1 71.45 158.5 71.85
r $VIA2 103.4 101.0 103.8 101.4
r $VIA2 100.7 119.92 101.1 120.32
# via3
r $VIA3 41.8 26.0 42.2 26.4
r $VIA3 41.8 107.9 42.2 108.3
r $VIA3 158.8 71.45 159.2 71.85
save dummy_macro
drccount
