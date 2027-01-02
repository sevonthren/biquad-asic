#!/usr/bin/env python3
"""biquad.sch, stage 1 (ideal R and C, f0 = 20 kHz, Q = 2): checks the wiring, then simulates it.
Usage: ./check_biquad.py [netlist]   (default ~/.xschem/simulations/biquad.spice)
       ./check_biquad.py --wiring    only the instant wiring check"""
import re, subprocess, sys, time
from collections import Counter
from pathlib import Path
from run_check_sim import LIB, OUT, junctions

args = [a for a in sys.argv[1:] if a != "--wiring"]
NET = Path(args[0]) if args else Path.home() / ".xschem/simulations/biquad.spice"
POINTS = [("tt", 27, 1.8), ("sf", -40, 1.62), ("ss", 125, 1.62)]
if not NET.exists():
    sys.exit(f"no netlist at {NET}: press the Netlist button in xschem first")

R = [("100k", "vin sm"), ("100k", "lp sm"), ("100k", "hp sm"), ("500k", "bp sp"), ("100k", "sp vcm"),
     ("795.77k", "hp i1"), ("795.77k", "bp i2"), ("100k", "hp nm"), ("100k", "lp nm"), ("100k", "notch nm")]
C = [("10p", "i1 bp"), ("10p", "i2 lp")]
OPAMPS = {"summer": ("sp", "sm", "hp"), "integrator 1": ("vcm", "i1", "bp"),
          "integrator 2": ("vcm", "i2", "lp"), "notch summer": ("vcm", "nm", "notch"),
          "VCM buffer": ("vref", "vcm", "vcm")}


def key(kind, value, a, b):
    return f"{kind} {value.lower()} between {' and '.join(sorted([a.lower(), b.lower()]))}"


body, passives, insts, subckts, inside = [], Counter(), [], {}, None
for line in re.sub(r"\n\+", " ", NET.read_text()).splitlines():
    f = line.split()
    if not f or line.startswith("*"):
        continue
    low = f[0].lower()
    if low == ".subckt":
        inside = f[1]
        subckts[inside] = [x.lower() for x in f[2:]]
        body.append(line)
    elif low == ".ends":
        inside = None
        body.append(line)
    elif inside:
        body.append(junctions(line) if low[0] in "xrc" else line)
    elif low[0] in "rc":
        passives[key("resistor" if low[0] == "r" else "capacitor", f[3], f[1], f[2])] += 1
        body.append(line)
    elif low[0] == "x":
        insts.append((f[-1], [x.lower() for x in f[1:-1]]))
        body.append(line)

errors = []
want = Counter([key("resistor", v, *n.split()) for v, n in R] + [key("capacitor", v, *n.split()) for v, n in C])
errors += [f"MISSING {n} x {k}" for k, n in (want - passives).items()]
errors += [f"EXTRA   {n} x {k}" for k, n in (passives - want).items()]
amps = [dict(zip(subckts.get(b, []), nets)) for b, nets in insts if b == "opamp2"]
bias = [dict(zip(subckts.get(b, []), nets)) for b, nets in insts if b == "bias_gen"]
if len(bias) != 1 or len(amps) != 5:
    errors.append(f"expected 1 bias_gen and 5 opamp2, found {len(bias)} and {len(amps)}")
else:
    have = {(a["inp"], a["inn"], a["out"]): a for a in amps}
    for name, pins in OPAMPS.items():
        if pins not in have:
            errors.append(f"{name}: no op-amp with inp={pins[0]} inn={pins[1]} out={pins[2]}")
    for k, a in have.items():
        if k not in OPAMPS.values():
            errors.append(f"unexpected op-amp: inp={k[0]} inn={k[1]} out={k[2]}")
        if (a["vdd"], a["vss"]) != ("vdd", "vss"):
            errors.append(f"op-amp with out={a['out']}: supply pins on {a['vdd']}, {a['vss']}")
    b = bias[0]
    outs = [b[f"iout{i}"] for i in range(5)]
    if sorted(a["ib"] for a in amps) != sorted(outs) or len(set(outs)) != 5:
        errors.append(f"each iout must feed one ib: outputs {outs}, ib pins {[a['ib'] for a in amps]}")
    if (b["vdd"], b["vss"]) != ("vdd", "vss"):
        errors.append(f"bias_gen supply pins on {b['vdd']}, {b['vss']}")
if errors:
    sys.exit("\n".join(errors))
print("wiring OK: 10 resistors, 2 capacitors, 5 op-amps and the bias generator")
if "--wiring" in sys.argv:
    sys.exit(0)
if not LIB.exists():
    sys.exit(f"not found: {LIB}")

OUT.mkdir(parents=True, exist_ok=True)
print("\nideal model: f0 20000 Hz, Q 2.000, gains LP 1.000, HP 1.000, BP at f0 2.000, notch 1.000")
for k, (c, t, v) in enumerate(POINTS, 1):
    n = [f"* biquad stage 1 {c} {t} C {v} V", f".lib {LIB} {c}", f".temp {t}", ".option klu", *body,
         f"Vdd vdd 0 DC {v}", "Vss vss 0 0", "Vref vref 0 0.89", "Vin vin 0 DC 0.89 AC 1",
         ".nodeset v(vcm)=0.89 v(hp)=0.89 v(bp)=0.89 v(lp)=0.89 v(notch)=0.89",
         ".control", "op", "echo DC $&v(vcm) $&v(hp) $&v(bp) $&v(lp) $&v(notch)",
         "ac dec 400 100 2meg", "let d = vdb(hp) - vdb(lp)", "meas ac f0 when d=0"]
    for name, node in (("lp0", "lp"), ("hp0", "hp"), ("nt0", "notch")):
        freq = "200k" if node == "hp" else "100"
        n.append(f"meas ac {name} find vm({node}) at={freq}")
    n += ["let a = vm(lp)", "meas ac lpf find a at=$&f0", "let b = vm(bp)", "meas ac bpf find b at=$&f0",
          "let e = vm(notch)", "meas ac dip min e from=10k to=40k",
          "echo AC $&f0 $&lp0 $&hp0 $&nt0 $&lpf $&bpf $&dip", ".endc", ".end", ""]
    cir, log = OUT / f"biq_{c}_{t}.cir", OUT / f"biq_{c}_{t}.log"
    cir.write_text("\n".join(n))
    log.unlink(missing_ok=True)
    print(f"\n[{k}/{len(POINTS)}] {c} {t} C {v} V running ...", flush=True)
    t0 = time.time()
    subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=OUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = log.read_text(errors="replace") if log.exists() else ""
    got = {l.split()[0]: [float(x) for x in l.split()[1:]] for l in out.splitlines()
           if l.startswith(("DC ", "AC "))}
    if len(got.get("AC", [])) != 7 or len(got.get("DC", [])) != 5:
        sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(out.splitlines()[-30:]))
    f0, lp0, hp0, nt0, lpf, bpf, dip = got["AC"]
    print(f"      done in {time.time() - t0:.0f} s")
    print("      DC: VCM %.4f  HP %.4f  BP %.4f  LP %.4f  notch %.4f V" % tuple(got["DC"]))
    print(f"      f0 {f0:.0f} Hz ({100 * (f0 / 20000 - 1):+.2f} %)   Q {lpf / lp0:.3f} "
          f"({100 * (lpf / lp0 / 2 - 1):+.2f} %)")
    print(f"      gains: LP {lp0:.4f}  HP {hp0:.4f}  BP at f0 {bpf:.3f}  notch {nt0:.4f}   "
          f"notch dip {dip:.4f}")
