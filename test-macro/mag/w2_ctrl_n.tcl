source wirelib.tcl
# net: ctrl_n   (XMN drain + XMP drain + XMS gate)
r met1 55.0 31.0 55.685 31.3
r met1 55.0 31.0 55.3 71.3
r met1 55.0 71.0 55.685 71.3
r $VIA1 54.95 33.95 55.35 34.35
r met2  54.95 33.95 95.99 34.35
r $VIA1 95.59 33.95 95.99 34.35
r met1 95.645 32.945 95.935 34.35
save dummy_macro
drccount
