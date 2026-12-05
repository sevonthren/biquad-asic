source wirelib.tcl
# Unused gate pads are too small for the met1.6 area rule; enlarge them.
# net: ctrl
r met1 55.595 30.2 55.985 30.625
# net: ctrl_n
r met1 95.595 30.2 95.985 30.625
# net: ctrl
r met1 55.595 73.035 55.985 73.47
save dummy_macro
drccount
