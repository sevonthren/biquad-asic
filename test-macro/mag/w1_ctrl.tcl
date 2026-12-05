source wirelib.tcl
# net: ctrl   (XMN gate + XMP gate + ctrl pin)
r met1 55.645 31.945 55.935 70.625
r $VIA1 55.59 58.9 55.99 59.3
r met2  55.59 58.9 55.99 60.38
r $VIA2 55.59 59.98 55.99 60.38
r met3  0 59.98 55.99 60.38
save dummy_macro
drccount
