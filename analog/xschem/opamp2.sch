v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
C {sky130_fd_pr/nfet_01v8.sym} -140 -50 0 0 {name=M1
W=12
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
C {sky130_fd_pr/nfet_01v8.sym} 150 -50 0 0 {name=M2
W=12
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
C {sky130_fd_pr/nfet_01v8.sym} 460 -50 0 0 {name=M5
W=5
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
C {sky130_fd_pr/nfet_01v8.sym} -150 80 0 0 {name=M7[4:0]
W=13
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
C {sky130_fd_pr/nfet_01v8.sym} 150 80 0 0 {name=M8
W=5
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
C {sky130_fd_pr/pfet3_01v8.sym} -170 210 0 0 {name=M3
W=8
L=1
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
C {sky130_fd_pr/pfet3_01v8.sym} 130 210 0 0 {name=M4
W=8
L=1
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
C {sky130_fd_pr/pfet3_01v8.sym} 450 210 0 0 {name=M6[9:0]
W=10
L=0.5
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
C {capa.sym} -160 330 0 0 {name=C1
m=1
value=2p
footprint=1206
device="ceramic capacitor"}
C {res.sym} -30 330 0 0 {name=R1
value=1k
footprint=1206
device=resistor
m=1}
C {ipin.sym} 140 280 0 0 {name=p1 lab=inp
}
C {ipin.sym} 220 280 0 0 {name=p2 lab=inn}
C {iopin.sym} 80 340 0 0 {name=p3 lab=ib}
C {iopin.sym} 160 340 0 0 {name=p4 lab=vdd}
C {iopin.sym} 240 340 0 0 {name=p5 lab=vss}
C {opin.sym} 260 280 0 0 {name=p6 lab=out}
C {lab_pin.sym} -160 300 0 1 {name=p7 sig_type=std_logic lab=z


}
C {lab_pin.sym} -160 -50 0 0 {name=p8 sig_type=std_logic lab=inn
}
C {lab_pin.sym} 130 -50 0 0 {name=p9 sig_type=std_logic lab=inp

}
C {lab_pin.sym} 470 240 0 1 {name=p10 sig_type=std_logic lab=out


}
C {lab_pin.sym} -130 50 0 1 {name=p11 sig_type=std_logic lab=out


}
C {lab_pin.sym} -160 360 0 1 {name=p12 sig_type=std_logic lab=out


}
C {lab_pin.sym} 170 50 0 1 {name=p13 sig_type=std_logic lab=ib


}
C {lab_pin.sym} 130 80 0 0 {name=p14 sig_type=std_logic lab=ib


}
C {lab_pin.sym} -170 80 0 0 {name=p15 sig_type=std_logic lab=ib


}
C {lab_pin.sym} 440 -50 0 0 {name=p16 sig_type=std_logic lab=ib


}
C {lab_pin.sym} -150 180 0 1 {name=p17 sig_type=std_logic lab=vdd


}
C {lab_pin.sym} 150 180 0 1 {name=p18 sig_type=std_logic lab=vdd


}
C {lab_pin.sym} 470 180 0 1 {name=p19 sig_type=std_logic lab=vdd


}
C {lab_pin.sym} 480 -20 0 1 {name=p20 sig_type=std_logic lab=vss


}
C {lab_pin.sym} -130 110 0 1 {name=p21 sig_type=std_logic lab=vss


}
C {lab_pin.sym} 170 110 0 1 {name=p22 sig_type=std_logic lab=vss


}
C {lab_pin.sym} -120 -50 0 1 {name=p23 sig_type=std_logic lab=vss


}
C {lab_pin.sym} 170 -50 0 1 {name=p24 sig_type=std_logic lab=vss


}
C {lab_pin.sym} 480 -50 0 1 {name=p25 sig_type=std_logic lab=vss


}
C {lab_pin.sym} 170 80 0 1 {name=p26 sig_type=std_logic lab=vss


}
C {lab_pin.sym} -130 80 0 1 {name=p27 sig_type=std_logic lab=vss


}
C {lab_pin.sym} -120 -80 0 1 {name=p28 sig_type=std_logic lab=a


}
C {lab_pin.sym} -150 240 0 1 {name=p29 sig_type=std_logic lab=a


}
C {lab_pin.sym} 110 210 0 0 {name=p30 sig_type=std_logic lab=a


}
C {lab_pin.sym} -190 210 0 0 {name=p31 sig_type=std_logic lab=a


}
C {lab_pin.sym} 170 -80 0 1 {name=p32 sig_type=std_logic lab=b


}
C {lab_pin.sym} 150 240 0 1 {name=p33 sig_type=std_logic lab=b


}
C {lab_pin.sym} 430 210 0 0 {name=p34 sig_type=std_logic lab=b


}
C {lab_pin.sym} -30 300 0 1 {name=p35 sig_type=std_logic lab=b


}
C {lab_pin.sym} -120 -20 0 1 {name=p36 sig_type=std_logic lab=tail


}
C {lab_pin.sym} 170 -20 0 1 {name=p37 sig_type=std_logic lab=tail


}
C {lab_pin.sym} 480 -80 0 1 {name=p38 sig_type=std_logic lab=tail


}
C {lab_pin.sym} -30 360 0 1 {name=p39 sig_type=std_logic lab=z


}
