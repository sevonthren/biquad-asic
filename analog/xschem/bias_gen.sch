v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
C {sky130_fd_pr/pfet3_01v8_lvt.sym} -110 -30 0 0 {name=M1
W=32
L=2
body=vdd
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8_lvt
spiceprefix=X
}
C {sky130_fd_pr/pfet3_01v8_lvt.sym} -110 60 0 0 {name=M2
W=32
L=2
body=vdd
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8_lvt
spiceprefix=X
}
C {sky130_fd_pr/pfet3_01v8_lvt.sym} 140 60 0 0 {name=M3a
W=32
L=2
body=vdd
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8_lvt
spiceprefix=X
}
C {sky130_fd_pr/pfet3_01v8_lvt.sym} 150 -30 0 0 {name=M3b
W=32
L=2
body=vdd
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8_lvt
spiceprefix=X
}
C {sky130_fd_pr/pfet3_01v8_lvt.sym} 400 -30 0 0 {name=M3c
W=32
L=2
body=vdd
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8_lvt
spiceprefix=X
}
C {sky130_fd_pr/pfet3_01v8_lvt.sym} 380 60 0 0 {name=M3d
W=32
L=2
body=vdd
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8_lvt
spiceprefix=X
}
C {sky130_fd_pr/nfet_01v8.sym} -100 150 0 0 {name=M4
W=30
L=1
nf=1 
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {sky130_fd_pr/nfet_01v8.sym} 160 150 0 0 {name=M5
W=30
L=1
nf=1 
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {sky130_fd_pr/nfet_01v8.sym} 420 150 0 0 {name=MS2
W=30
L=1
nf=1 
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {sky130_fd_pr/nfet_01v8.sym} 410 220 0 0 {name=MS3
W=1
L=1
nf=1 
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {sky130_fd_pr/pfet3_01v8.sym} -90 240 0 0 {name=MS1
W=0.42
L=8
body=vdd
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {capa.sym} 220 300 0 0 {name=C1
m=1
value=5p
footprint=1206
device="ceramic capacitor"}
C {capa.sym} 280 300 0 0 {name=C2
m=1
value=5p
footprint=1206
device="ceramic capacitor"}
C {capa.sym} 350 300 0 0 {name=C3
m=1
value=5p
footprint=1206
device="ceramic capacitor"}
C {lab_pin.sym} -90 -60 0 1 {name=p2 sig_type=std_logic lab=vdd}
C {lab_pin.sym} -90 30 0 1 {name=p3 sig_type=std_logic lab=vdd}
C {lab_pin.sym} 160 30 0 1 {name=p4 sig_type=std_logic lab=vdd}
C {lab_pin.sym} 170 -60 0 1 {name=p5 sig_type=std_logic lab=vdd}
C {lab_pin.sym} 400 30 0 1 {name=p6 sig_type=std_logic lab=vdd}
C {lab_pin.sym} 420 -60 0 1 {name=p7 sig_type=std_logic lab=vdd}
C {lab_pin.sym} -70 210 0 1 {name=p8 sig_type=std_logic lab=vdd}
C {lab_pin.sym} -130 -30 0 0 {name=p9 sig_type=std_logic lab=cp}
C {lab_pin.sym} 130 -30 0 0 {name=p10 sig_type=std_logic lab=cp}
C {lab_pin.sym} 380 -30 0 0 {name=p11 sig_type=std_logic lab=cp}
C {lab_pin.sym} -130 60 0 0 {name=p12 sig_type=std_logic lab=cp}
C {lab_pin.sym} 120 60 0 0 {name=p13 sig_type=std_logic lab=cp}
C {lab_pin.sym} 360 60 0 0 {name=p14 sig_type=std_logic lab=cp}
C {lab_pin.sym} -90 90 0 0 {name=p15 sig_type=std_logic lab=cp}
C {lab_pin.sym} 180 120 0 1 {name=p16 sig_type=std_logic lab=cp}
C {lab_pin.sym} 430 190 0 1 {name=p17 sig_type=std_logic lab=cp}
C {lab_pin.sym} -90 0 0 0 {name=p18 sig_type=std_logic lab=cg}
C {lab_pin.sym} -80 120 0 1 {name=p19 sig_type=std_logic lab=cg}
C {lab_pin.sym} 140 150 0 0 {name=p20 sig_type=std_logic lab=cg}
C {lab_pin.sym} -120 150 0 0 {name=p21 sig_type=std_logic lab=cs}
C {lab_pin.sym} 400 150 0 0 {name=p22 sig_type=std_logic lab=cs}
C {lab_pin.sym} 180 180 0 0 {name=p23 sig_type=std_logic lab=cs}
C {lab_pin.sym} 430 250 0 0 {name=p24 sig_type=std_logic lab=cs}
C {lab_pin.sym} -80 280 0 0 {name=p25 sig_type=std_logic lab=cs}
C {lab_pin.sym} -70 270 0 1 {name=p26 sig_type=std_logic lab=su}
C {lab_pin.sym} 440 120 0 1 {name=p27 sig_type=std_logic lab=su}
C {lab_pin.sym} 390 220 0 0 {name=p28 sig_type=std_logic lab=su}
C {lab_pin.sym} -80 180 0 0 {name=p29 sig_type=std_logic lab=vss}
C {lab_pin.sym} 440 180 0 0 {name=p30 sig_type=std_logic lab=vss}
C {lab_pin.sym} -80 150 0 1 {name=p31 sig_type=std_logic lab=vss}
C {lab_pin.sym} 180 150 0 1 {name=p32 sig_type=std_logic lab=vss}
C {lab_pin.sym} 440 150 0 1 {name=p33 sig_type=std_logic lab=vss}
C {lab_pin.sym} 430 220 0 1 {name=p34 sig_type=std_logic lab=vss}
C {lab_pin.sym} -110 240 0 0 {name=p35 sig_type=std_logic lab=vss}
C {lab_pin.sym} -80 340 0 0 {name=p36 sig_type=std_logic lab=vss}
C {lab_pin.sym} -100 310 0 0 {name=p37 sig_type=std_logic lab=vss}
C {capa.sym} 410 300 0 0 {name=C4
m=1
value=5p
footprint=1206
device="ceramic capacitor"}
C {lab_pin.sym} 220 330 0 0 {name=p38 sig_type=std_logic lab=vss}
C {lab_pin.sym} 280 330 0 0 {name=p39 sig_type=std_logic lab=vss}
C {lab_pin.sym} 350 330 0 0 {name=p40 sig_type=std_logic lab=vss}
C {lab_pin.sym} 410 330 0 0 {name=p41 sig_type=std_logic lab=vss}
C {lab_pin.sym} 160 90 0 0 {name=p42 sig_type=std_logic lab=iout0
}
C {lab_pin.sym} 220 270 0 0 {name=p43 sig_type=std_logic lab=iout0
}
C {lab_pin.sym} 170 0 0 0 {name=p44 sig_type=std_logic lab=iout1
}
C {lab_pin.sym} 280 270 0 0 {name=p45 sig_type=std_logic lab=iout1
}
C {lab_pin.sym} 350 270 0 0 {name=p46 sig_type=std_logic lab=iout2
}
C {lab_pin.sym} 420 0 0 0 {name=p47 sig_type=std_logic lab=iout2
}
C {lab_pin.sym} 410 270 0 0 {name=p48 sig_type=std_logic lab=iout3
}
C {lab_pin.sym} 400 90 0 0 {name=p49 sig_type=std_logic lab=iout3
}
C {iopin.sym} -150 -110 0 0 {name=p1 lab=vdd}
C {iopin.sym} -80 -110 0 0 {name=p50 lab=vss}
C {iopin.sym} -10 -110 0 0 {name=p51 lab=iout0
}
C {iopin.sym} 80 -110 0 0 {name=p52 lab=iout1
}
C {iopin.sym} 170 -110 0 0 {name=p53 lab=iout2
}
C {iopin.sym} 260 -110 0 0 {name=p54 lab=iout3
}
C {sky130_fd_pr/res_xhigh_po_1p41.sym} -80 310 0 0 {name=R1
L=43.9
model=res_xhigh_po_1p41
spiceprefix=X
mult=1}
C {sky130_fd_pr/pfet3_01v8_lvt.sym} 620 60 0 0 {name=M3e
W=32
L=2
body=vdd
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8_lvt
spiceprefix=X
}
C {lab_pin.sym} 640 30 0 1 {name=p55 sig_type=std_logic lab=vdd}
C {lab_pin.sym} 600 60 0 0 {name=p56 sig_type=std_logic lab=cp}
C {lab_pin.sym} 640 90 0 0 {name=p57 sig_type=std_logic lab=iout4
}
C {capa.sym} 480 300 0 0 {name=C5
m=1
value=5p
footprint=1206
device="ceramic capacitor"}
C {lab_pin.sym} 480 270 0 0 {name=p58 sig_type=std_logic lab=iout4
}
C {lab_pin.sym} 480 330 0 0 {name=p59 sig_type=std_logic lab=vss}
C {iopin.sym} 350 -110 0 0 {name=p60 lab=iout4
}
