#!/usr/bin/env python3
"""Compares the netlist xschem made from opamp2.sch with the simulated op-amp (opamp_2stage.spice,
minus the ideal bias source: M8's gate is now the pin ib). Device names do not matter.
Usage: ./check_opamp2.py [netlist]   (default ~/.xschem/simulations/opamp2.spice)"""
import re, sys
from collections import Counter
from pathlib import Path

N, P = "nfet_01v8", "pfet_01v8"


def fet(model, nodes, w, l):
    return f"{model} W={w:g} L={l:g} nf=1, D G S B = {nodes}"


WANT = Counter({
    fet(N, "a inn tail vss", 12, 1): 1,        # M1
    fet(N, "b inp tail vss", 12, 1): 1,        # M2
    fet(P, "a a vdd vdd", 8, 1): 1,            # M3
    fet(P, "b a vdd vdd", 8, 1): 1,            # M4
    fet(N, "tail ib vss vss", 5, 1): 1,        # M5
    fet(P, "out b vdd vdd", 10, 0.5): 10,      # M6
    fet(N, "out ib vss vss", 13, 1): 5,        # M7
    fet(N, "ib ib vss vss", 5, 1): 1,          # M8
    "resistor 1k between b and z": 1,
    "capacitor 2p between out and z": 1,
})

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".xschem/simulations/opamp2.spice"
if not path.exists():
    sys.exit(f"no netlist at {path}: press the Netlist button in xschem first")
got, names = Counter(), {}
for line in re.sub(r"\n\+", " ", path.read_text()).splitlines():
    f = line.split()
    if not f or f[0][0].upper() not in "XRC":
        continue
    if f[0][0].upper() == "X":
        par = {k: re.search(rf"\b{k}=([0-9.]+)", line, re.I) for k in ("W", "L", "nf")}
        model = f[5].replace("sky130_fd_pr__", "")
        if len(f) < 6 or not all(par.values()):
            key = line[:80]
        else:
            w, l, nf = (float(par[k].group(1)) for k in ("W", "L", "nf"))
            key = f"{model} W={w:g} L={l:g} nf={nf:g}, D G S B = {' '.join(f[1:5]).lower()}"
    else:
        kind = "resistor" if f[0][0].upper() == "R" else "capacitor"
        a, b = sorted(x.lower() for x in f[1:3])
        key = f"{kind} {f[3].lower()} between {a} and {b}"
    got[key] += 1
    names.setdefault(key, []).append(f[0])

missing, extra = WANT - got, got - WANT
for key, n in missing.items():
    print(f"MISSING {n} x  {key}")
for key, n in extra.items():
    print(f"EXTRA   {n} x  {key}   ({', '.join(names[key][:3])})")
if not missing and not extra:
    print(f"OK: all {sum(WANT.values())} devices match the simulated op-amp")
sys.exit(1 if missing or extra else 0)
