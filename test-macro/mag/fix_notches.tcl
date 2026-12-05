# Fills the 0.1 um gaps between the via pads in the three stripe via stacks
# with solid met2 / met3 blocks (same net, so no electrical change).
source wirelib.tcl
# left stripe, y = 26 stack
r met2 40.3 25.9 41.6 26.5
r met3 41.0 25.9 42.3 26.5
# left stripe, y = 108 stack
r met2 40.3 107.8 41.6 108.4
r met3 41.0 107.8 42.3 108.4
# right stripe (VDDA) stack
r met2 157.3 71.35 158.6 71.95
r met3 158.0 71.35 159.3 71.95
save dummy_macro
drccount
