v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
C {/home/gowkatme/biquad-asic/analog/xschem/bias_gen.sym} -820 -300 0 0 {name=XB}
C {/home/gowkatme/biquad-asic/analog/xschem/opamp2.sym} -340 -300 0 0 {name=X0
}
C {/home/gowkatme/biquad-asic/analog/xschem/opamp2.sym} -340 -140 0 0 {name=X1
}
C {/home/gowkatme/biquad-asic/analog/xschem/opamp2.sym} 60 -140 0 0 {name=X3
}
C {/home/gowkatme/biquad-asic/analog/xschem/opamp2.sym} 60 -300 0 0 {name=X2
}
C {lab_pin.sym} -190 -330 0 1 {name=p1 sig_type=std_logic lab=hp

}
C {lab_pin.sym} -670 -240 0 1 {name=p2 sig_type=std_logic lab=vdd}
C {lab_pin.sym} -190 -290 0 1 {name=p3 sig_type=std_logic lab=vdd}
C {lab_pin.sym} -190 -130 0 1 {name=p4 sig_type=std_logic lab=vdd}
C {lab_pin.sym} 210 -130 0 1 {name=p5 sig_type=std_logic lab=vdd}
C {lab_pin.sym} 210 -290 0 1 {name=p6 sig_type=std_logic lab=vdd}
C {lab_pin.sym} -670 -360 0 1 {name=p7 sig_type=std_logic lab=vss}
C {lab_pin.sym} -190 -310 0 1 {name=p8 sig_type=std_logic lab=vss}
C {lab_pin.sym} -190 -150 0 1 {name=p9 sig_type=std_logic lab=vss}
C {lab_pin.sym} 210 -150 0 1 {name=p10 sig_type=std_logic lab=vss}
C {lab_pin.sym} 210 -310 0 1 {name=p11 sig_type=std_logic lab=vss}
C {lab_pin.sym} -670 -340 0 1 {name=p12 sig_type=std_logic lab=ib0
}
C {lab_pin.sym} -190 -270 0 1 {name=p13 sig_type=std_logic lab=ib0
}
C {lab_pin.sym} -670 -320 0 1 {name=p14 sig_type=std_logic lab=ib1
}
C {lab_pin.sym} -190 -110 0 1 {name=p15 sig_type=std_logic lab=ib1
}
C {lab_pin.sym} -670 -300 0 1 {name=p16 sig_type=std_logic lab=ib2
}
C {lab_pin.sym} 210 -110 0 1 {name=p17 sig_type=std_logic lab=ib2
}
C {lab_pin.sym} -670 -280 0 1 {name=p18 sig_type=std_logic lab=ib3
}
C {lab_pin.sym} 210 -270 0 1 {name=p19 sig_type=std_logic lab=ib3
}
C {lab_pin.sym} -190 -170 0 1 {name=p20 sig_type=std_logic lab=bp

}
C {lab_pin.sym} 210 -170 0 1 {name=p21 sig_type=std_logic lab=notch


}
C {lab_pin.sym} 210 -330 0 1 {name=p22 sig_type=std_logic lab=lp

}
C {lab_pin.sym} -490 -330 0 0 {name=p23 sig_type=std_logic lab=sp}
C {lab_pin.sym} -490 -170 0 0 {name=p24 sig_type=std_logic lab=vcm}
C {lab_pin.sym} -90 -170 0 0 {name=p25 sig_type=std_logic lab=vcm}
C {lab_pin.sym} -90 -330 0 0 {name=p26 sig_type=std_logic lab=vcm}
C {lab_pin.sym} -490 -310 0 0 {name=p27 sig_type=std_logic lab=sm}
C {lab_pin.sym} -490 -150 0 0 {name=p28 sig_type=std_logic lab=i1}
C {lab_pin.sym} -90 -150 0 0 {name=p29 sig_type=std_logic lab=nm}
C {lab_pin.sym} -90 -310 0 0 {name=p30 sig_type=std_logic lab=i2}
C {iopin.sym} -920 -210 0 0 {name=p39 lab=vdd}
C {iopin.sym} -840 -210 0 0 {name=p44 lab=vss}
C {lab_pin.sym} -670 -260 0 1 {name=p45 sig_type=std_logic lab=ib4
}
C {/home/gowkatme/biquad-asic/analog/xschem/opamp2.sym} -220 -450 0 0 {name=X4
}
C {lab_pin.sym} -70 -440 0 1 {name=p46 sig_type=std_logic lab=vdd}
C {lab_pin.sym} -70 -460 0 1 {name=p47 sig_type=std_logic lab=vss}
C {lab_pin.sym} -70 -420 0 1 {name=p48 sig_type=std_logic lab=ib4
}
C {lab_pin.sym} -370 -480 0 0 {name=p49 sig_type=std_logic lab=vref}
C {lab_pin.sym} -70 -480 0 1 {name=p50 sig_type=std_logic lab=vcm

}
C {lab_pin.sym} -370 -460 0 0 {name=p51 sig_type=std_logic lab=vcm

}
C {ipin.sym} -690 -210 0 0 {name=p52 lab=vref}
C {ipin.sym} -620 -210 0 0 {name=p31 lab=vin}
C {opin.sym} -920 -170 0 0 {name=p32 lab=hp}
C {opin.sym} -840 -170 0 0 {name=p33 lab=lp}
C {opin.sym} -750 -170 0 0 {name=p34 lab=bp}
C {opin.sym} -670 -170 0 0 {name=p35 lab=notch}
C {res.sym} -890 -20 0 0 {name=R1
value=100k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -890 -50 0 1 {name=p36 sig_type=std_logic lab=vin}
C {lab_pin.sym} -890 10 0 1 {name=p37 sig_type=std_logic lab=sm}
C {res.sym} -790 -20 0 0 {name=R2
value=100k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -790 -50 0 1 {name=p38 sig_type=std_logic lab=lp}
C {lab_pin.sym} -790 10 0 1 {name=p40 sig_type=std_logic lab=sm}
C {res.sym} -690 -20 0 0 {name=R3
value=100k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -690 -50 0 1 {name=p41 sig_type=std_logic lab=hp}
C {lab_pin.sym} -690 10 0 1 {name=p42 sig_type=std_logic lab=sm}
C {res.sym} -590 -20 0 0 {name=R4
value=500k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -590 10 0 1 {name=p43 sig_type=std_logic lab=sp}
C {lab_pin.sym} -590 -50 0 1 {name=p53 sig_type=std_logic lab=bp

}
C {res.sym} -490 -20 0 0 {name=R5
value=100k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -490 -50 0 1 {name=p54 sig_type=std_logic lab=sp}
C {lab_pin.sym} -490 10 0 1 {name=p55 sig_type=std_logic lab=vcm

}
C {res.sym} -890 80 0 0 {name=R6
value=795.77k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -890 50 0 1 {name=p56 sig_type=std_logic lab=hp

}
C {lab_pin.sym} -890 110 0 1 {name=p57 sig_type=std_logic lab=i1

}
C {res.sym} -790 80 0 0 {name=R7
value=795.77k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -790 50 0 1 {name=p58 sig_type=std_logic lab=bp

}
C {lab_pin.sym} -790 110 0 1 {name=p59 sig_type=std_logic lab=i2

}
C {res.sym} -690 80 0 0 {name=R8
value=100k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -690 50 0 1 {name=p60 sig_type=std_logic lab=hp}
C {lab_pin.sym} -690 110 0 1 {name=p61 sig_type=std_logic lab=nm}
C {res.sym} -590 80 0 0 {name=R9
value=100k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -590 50 0 1 {name=p62 sig_type=std_logic lab=lp}
C {lab_pin.sym} -590 110 0 1 {name=p63 sig_type=std_logic lab=nm}
C {res.sym} -490 80 0 0 {name=R10
value=100k
footprint=1206
device=resistor
m=1}
C {lab_pin.sym} -490 50 0 1 {name=p64 sig_type=std_logic lab=notch}
C {lab_pin.sym} -490 110 0 1 {name=p65 sig_type=std_logic lab=nm}
C {capa.sym} -310 -20 0 0 {name=C1
m=1
value=10p
footprint=1206
device="ceramic capacitor"}
C {lab_pin.sym} -310 -50 0 1 {name=p66 sig_type=std_logic lab=i1

}
C {lab_pin.sym} -310 10 0 1 {name=p67 sig_type=std_logic lab=bp

}
C {capa.sym} -310 80 0 0 {name=C2
m=1
value=10p
footprint=1206
device="ceramic capacitor"}
C {lab_pin.sym} -310 110 0 1 {name=p68 sig_type=std_logic lab=lp

}
C {lab_pin.sym} -310 50 0 1 {name=p69 sig_type=std_logic lab=i2}
